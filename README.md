# 🕌 Nikah To Jannah — Perancang Perkahwinan Muslim Malaysia

A Python (Streamlit) wedding planner for Malaysian Muslim weddings (Walimatulurus).
Saves to Supabase (Postgres) online, or to `data/wedding.db` (SQLite) on your PC.
Bahasa Melayu / English, light / dark mode, phone and desktop layouts.

## Run

Double-click **`run.bat`**, or in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The app opens at http://localhost:8501.

## Use it on your phone (online)

Follow **[DEPLOY.md](DEPLOY.md)** to put it online for free (Supabase database +
Streamlit Community Cloud), private to you and your partner. With a `database_url`
secret set, the app saves online; without one, it saves to `data/wedding.db` on this PC.

## Pages

| Page | What it does |
|---|---|
| 🏠 Utama | Countdown to nikah / resepsi / bertandang, progress, next tasks, doa |
| 💍 Maklumat Majlis | Names, wali, dates, venues, state, budget, mas kahwin, hantaran |
| ✅ Senarai Semak | ~45 tasks by phase: merisik, bertunang, kursus pra-perkahwinan, HIV test, PAID application, berinai, bertandang… |
| 💰 Bajet | Budget per item (RM), by side (lelaki/perempuan), monthly savings calculator |
| 👥 Tetamu & RSVP | Guest list, pax, RSVP, table, CSV import/export, catering pax estimate |
| 🏪 Vendor | Caterer (halal JAKIM), mak andam, pelamin, photographer…, deposits & balance due dates |
| 🎁 Hantaran | Dulang lists for both sides, odd-number check, purchase/gubahan status |
| 📋 Aturcara | Program for akad nikah & resepsi, downloadable |
| 📄 Dokumen Nikah | Marriage registration documents & procedure |
| 💌 Kad Jemputan | Auto-filled e-kad (HTML download) + WhatsApp invitation text |
| 🤲 Lafaz & Doa | Ijab & qabul with your names filled in, practice mode, doa for the couple |
| 🐷 Simpanan | Fixed monthly savings per person, one-tap monthly record, projection to the wedding date |
| 🧾 Resit & Invois | Upload receipt / invoice photos or PDFs (Supabase Storage) |
| 🕌 Majlis · ✉️ RSVP | **Guest view**: reception details, map, programme, and RSVP form. Replies land in Tetamu & RSVP |

Guests see only Majlis and RSVP. The couple log in with `admin_password` (sidebar → 🔐) for everything else.
QR code for the guest link is on the Kad Jemputan & QR page.

> Procedures, fees and minimum mas kahwin differ by state. Always confirm with your
> Pejabat Agama Islam Daerah. Follow the lafaz taught by your jurunikah on the day.
