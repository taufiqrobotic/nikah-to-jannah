# Put Nikah To Jannah online (free, ~20 minutes)

When you're done you'll have a private link like `https://nikahtojannah.streamlit.app`
that works on your phone anywhere (mobile data or Wi-Fi), even when your PC is off.
Only people you invite can open it.

You need 3 free accounts. Sign up with the **same Google account** for all three to keep it simple.

| Service | What it does |
|---|---|
| GitHub | Holds the app's code |
| Supabase | Online database that holds your wedding data |
| Streamlit Community Cloud | Runs the app and gives you the link |

> If a site is blocked on the office network, do these steps at home or from your phone's hotspot.

---

## Step 1 — Create the online database (Supabase)

1. Go to **supabase.com** → **Start your project** → sign in with Google/GitHub.
2. **New project**:
   - Name: `nikah-to-jannah`
   - Database password: click **Generate a password** and **copy it somewhere safe** (you need it in Step 3)
   - Region: **Southeast Asia (Singapore)** (closest to Malaysia)
3. Wait ~2 minutes for it to finish setting up.
4. Click **Connect** (top of the page) → find **Session pooler** → copy the connection string.
   It looks like:
   `postgresql://postgres.abcdefgh:[YOUR-PASSWORD]@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres`
5. Delete the `:[YOUR-PASSWORD]` part, so it becomes
   `postgresql://postgres.abcdefgh@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres`.
   The password goes in a separate secret (Step 3), so special characters need no escaping.

You don't need to create any tables — the app creates them automatically the first time it runs.

## Step 2 — Put the code on GitHub

1. Go to **github.com** → sign up / sign in.
2. Top-right **+** → **New repository**:
   - Name: `nikah-to-jannah`
   - **Public** is simplest: Streamlit Cloud could not see a private repo during setup. The code
     holds no passwords or wedding data (those live in Streamlit secrets and Supabase).
   - Tick **Add a README file**
   - **Create repository**
3. On the new repository page: **Add file** → **Upload files**.
4. Open the `Nikah To Jannah` folder on your Desktop and drag in **only these**:
   - `app.py`
   - `db.py`
   - `templates.py`
   - `requirements.txt`
   - the **`.streamlit`** folder (drag the whole folder — it holds the green & gold theme)
   - `copy_to_online.py`, `secrets.example.toml`, `.gitignore` (optional)

   **Do NOT upload** `.venv`, `data`, `.claude`, `.agents` or `__pycache__`.
5. Click **Commit changes**.

## Step 3 — Launch the app (Streamlit Community Cloud)

1. Go to **share.streamlit.io** → **Continue with GitHub** → allow access.
2. **Create app** → **Deploy a public app from GitHub** (we make it private in Step 4):
   - Repository: `your-username/nikah-to-jannah`
   - Branch: `main`
   - Main file path: `app.py`
   - App URL: choose something like `nikahtojannah`
3. Click **Advanced settings**:
   - Python version: **3.12**
   - **Save** (leave Secrets empty for now)
4. Click **Deploy**. The first start takes 2–3 minutes.
5. On share.streamlit.io, next to the app click **⋮** → **Settings** → **Secrets**, paste these two lines
   (your string from Step 1, and your password inside single quotes), **Save changes**, then ⋮ → **Reboot**:
   ```toml
   database_url = "postgresql://postgres.abcdefgh@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres"
   database_password = 'YourRealPassword'
   ```
6. When it opens, look at the bottom of the sidebar: it should say **☁️ Data disimpan dalam talian**.
   If it says 💻 instead, the secret wasn't saved — see "Problems" below.

## Step 4 — Make it private

1. On share.streamlit.io, next to your app click **⋮** → **Settings** → **Sharing**.
2. **Who can view this app** → **Only specific people can view this app**.
3. Add your own email and your partner's email → **Save**.

Now anyone else who opens the link sees a sign-in page and can't get in.
You and your partner sign in once with that email, and your phone stays signed in.

## Step 5 — Add it to your phone's home screen

Open the link on your phone and sign in, then:
- **iPhone (Safari):** Share button → **Add to Home Screen**
- **Android (Chrome):** ⋮ menu → **Add to Home screen**

It now opens like an app, in the phone layout.

---

## Good to know

- **Sleeping:** if nobody opens the app for a while, Streamlit puts it to sleep. The next visit shows
  "This app has gone to sleep" — tap **Yes, get this app back up** and wait ~30 seconds. Your data is safe.
- **Supabase pause:** free Supabase projects pause after about **1 week with no activity**. If the app
  shows a database error after a quiet week, log in to supabase.com and click **Restore project**.
  Opening the app regularly prevents this.
- **Two people editing at once:** changes save instantly, but if you and your partner edit the *same list*
  at the exact same moment, the last save wins. Normal use (ticking items, RSVPs) is fine.
- **Backups:** on the Tetamu page, use **Muat turun senarai tetamu (CSV)** now and then.
- **Updating the app later:** push the change to GitHub and the app updates itself within a minute.

## Problems?

| What you see | Fix |
|---|---|
| Sidebar says 💻 instead of ☁️ | share.streamlit.io → ⋮ → Settings → **Secrets**: check both lines (`database_url = "..."` and `database_password = '...'`). Save, then ⋮ → **Reboot**. A secret added after the app started needs a reboot |
| "password authentication failed" | The `database_password` secret is wrong. In Supabase: Project Settings → Database → **Reset database password**, then update the secret |
| "could not translate host name" / timeout | You used the "Direct connection" string. Use the **Session pooler** one (host ends in `pooler.supabase.com`) |
| "Tenant or user not found" | The username must be `postgres.yourprojectid` (copied exactly from the Session pooler string) |
| App error after a quiet week | Supabase paused — open supabase.com → your project → **Restore** |

## Already typed data into the app on your PC?

Copy it to the online database once (in PowerShell, inside the `Nikah To Jannah` folder):

```powershell
$env:DATABASE_URL = "postgresql://...your string from Step 1..."
$env:DATABASE_PASSWORD = 'YourRealPassword'
.\.venv\Scripts\python.exe copy_to_online.py
```

Then reboot the app on share.streamlit.io (⋮ → Reboot app).
