"""Keep the free Supabase database and the Streamlit app awake.

Run by .github/workflows/keepalive.yml on a schedule:
    python keepalive.py db    # small query so Supabase sees activity (it pauses after ~1 week idle)
    python keepalive.py app   # opens the app in a headless browser and wakes it if it is asleep
"""
import os
import sys


def ping_db() -> None:
    import psycopg
    url = os.environ.get("DATABASE_URL", "").strip().replace("postgresql+psycopg://", "postgresql://")
    if not url.startswith(("postgres://", "postgresql://")):
        sys.exit("DATABASE_URL secret is missing: add it in GitHub → Settings → Secrets and variables → "
                 "Actions → Repository secrets")
    with psycopg.connect(url, password=os.environ.get("DATABASE_PASSWORD") or None,
                         prepare_threshold=None, connect_timeout=30) as conn:
        n = conn.execute("SELECT count(*) FROM settings").fetchone()[0]
    print(f"Database awake ({n} settings rows)")


def wake_app() -> None:
    from playwright.sync_api import sync_playwright
    url = os.environ.get("APP_URL", "https://nikahtojannah.streamlit.app")
    with sync_playwright() as p:
        page = p.chromium.launch().new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=90_000)
        page.wait_for_timeout(8_000)
        wake = page.get_by_role("button", name="Yes, get this app back up")
        if wake.count():
            wake.first.click()
            print("App was asleep: wake-up clicked")
            page.wait_for_timeout(60_000)
        else:
            print("App is awake")


if __name__ == "__main__":
    {"db": ping_db, "app": wake_app}[sys.argv[1]]()
