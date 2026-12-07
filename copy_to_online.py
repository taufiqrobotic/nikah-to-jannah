"""Copy everything from the local SQLite file (data/wedding.db) to the online database.

Only needed if you typed data into the app on your PC before going online.

Usage (PowerShell), with the same URL you put in Streamlit secrets:
    $env:DATABASE_URL = "postgresql://..."
    $env:DATABASE_PASSWORD = 'your-password'   # if the URL has no password in it
    .\\.venv\\Scripts\\python.exe copy_to_online.py
"""
import os
import sys
from pathlib import Path

import pandas as pd
import sqlalchemy as sa

LOCAL = Path(__file__).parent / "data" / "wedding.db"
url = os.environ.get("DATABASE_URL", "")
if not url.startswith(("postgres://", "postgresql://")):
    sys.exit("Set DATABASE_URL to your Supabase connection string first.")
if not LOCAL.exists():
    sys.exit(f"No local data found at {LOCAL}")

url = sa.make_url("postgresql+psycopg://" + url.split("://", 1)[1])
if os.environ.get("DATABASE_PASSWORD"):
    url = url.set(password=os.environ["DATABASE_PASSWORD"])
src = sa.create_engine(f"sqlite:///{LOCAL.as_posix()}")
dst = sa.create_engine(url, connect_args={"prepare_threshold": None})

tables = sa.inspect(src).get_table_names()
with src.connect() as s, dst.begin() as d:
    for t in tables:
        df = pd.read_sql(sa.text(f'SELECT * FROM "{t}"'), s)
        if t == "settings":
            d.execute(sa.text("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)"))
            d.execute(sa.text("DELETE FROM settings"))
            df.to_sql(t, d, index=False, if_exists="append")
        else:
            df.to_sql(t, d, index=False, if_exists="replace")
        print(f"copied {t}: {len(df)} rows")
print("Done. Reboot the app on Streamlit Cloud (⋮ → Reboot) to see the data.")
