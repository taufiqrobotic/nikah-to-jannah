"""Nikah To Jannah — Perancang Perkahwinan Muslim Malaysia.

Run with:  streamlit run app.py

Two layouts:
* Phone view  — cards, tick boxes and quick-add forms (default on phones)
* Desktop view — editable spreadsheet-style tables
Switch with the "📱 Paparan telefon" toggle in the sidebar.
"""
from __future__ import annotations

import html
import re
from datetime import date, datetime
from urllib.parse import quote

import pandas as pd
import streamlit as st

import db
import templates as T

st.set_page_config(page_title="Nikah To Jannah", page_icon="🕌", layout="wide",
                   initial_sidebar_state="auto")
db.init_db()

HARI = ["Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Sabtu", "Ahad"]
BULAN = ["Januari", "Februari", "Mac", "April", "Mei", "Jun", "Julai", "Ogos",
         "September", "Oktober", "November", "Disember"]
RSVP_ICON = {"Hadir": "✅", "Tidak Hadir": "❌", "Mungkin": "🤔"}
VENDOR_ICON = {"Mencari": "🔍", "Dihubungi": "📞", "Ditempah": "📌", "Selesai": "✅"}

# ------------------------------------------------------------------ styling
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Cormorant+Garamond:wght@500;700&display=swap');
    h1, h2, h3 { font-family: 'Cormorant Garamond', Georgia, serif !important; color: #0B4F3A; }
    .ntj-banner {
        background: linear-gradient(135deg, #0B4F3A 0%, #0B6E4F 60%, #12805C 100%);
        border: 2px solid #C9A227; border-radius: 18px; padding: 22px 28px; color: #FFF8E1;
        text-align: center; margin-bottom: 14px; position: relative; overflow: hidden;
    }
    .ntj-banner::before {
        content: ""; position: absolute; inset: 0; opacity: .12;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='60' height='60' viewBox='0 0 60 60'%3E%3Cpath fill='%23FFD700' d='M30 0l8.8 21.2L60 30l-21.2 8.8L30 60l-8.8-21.2L0 30l21.2-8.8z'/%3E%3C/svg%3E");
    }
    .ntj-banner > div { position: relative; }
    .ntj-banner .arab { font-family: 'Amiri', serif; font-size: 1.7rem; color: #F5D77A; }
    .ntj-banner .names { font-family: 'Cormorant Garamond', serif; font-size: 2.4rem; font-weight: 700; line-height: 1.2; }
    .ntj-banner .sub { letter-spacing: .25em; text-transform: uppercase; font-size: .8rem; color: #F5D77A; }

    /* Stat tiles: auto-fit grid -> 2 per row on phones, all in one row on desktop */
    .ntj-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin: 6px 0 14px; }
    .ntj-stat { background: #FFFFFF; border: 1px solid #E6D8B5; border-radius: 12px; padding: 10px 14px; min-width: 0; }
    .ntj-stat .l { font-size: .8rem; color: #6B6B5E; }
    .ntj-stat .v { font-size: clamp(1.15rem, 2.4vw, 1.7rem); font-weight: 700; color: #0B4F3A; overflow-wrap: anywhere; line-height: 1.25; }
    .ntj-stat .s { font-size: .75rem; color: #8a6d1d; }

    .ntj-card { background: #FFFFFF; border: 1px solid #E6D8B5; border-left: 5px solid #C9A227;
                border-radius: 12px; padding: 12px 16px; margin-bottom: 10px; }
    .ntj-arab { font-family: 'Amiri', serif; font-size: 1.8rem; direction: rtl; text-align: center; color: #0B4F3A; line-height: 1.8; }
    .ntj-links { display: flex; gap: 8px; flex-wrap: wrap; margin: 2px 0 10px; }
    .ntj-links a { flex: 1 1 120px; text-align: center; text-decoration: none !important; padding: 9px 12px;
                   border-radius: 10px; font-weight: 600; border: 1px solid #0B6E4F; color: #0B6E4F !important; background: #fff; }
    .ntj-links a.wa { background: #25D366; border-color: #25D366; color: #fff !important; }
    .ntj-tl { border-left: 3px solid #C9A227; margin-left: 6px; padding-left: 14px; }
    .ntj-tl div { margin-bottom: 10px; }
    .ntj-tl b { color: #0B6E4F; display: inline-block; min-width: 56px; }

    section[data-testid="stSidebar"] { background: #0B4F3A; }
    section[data-testid="stSidebar"] * { color: #FFF8E1 !important; }

    @media (max-width: 640px) {
        .block-container { padding: 3.2rem .75rem 4rem !important; }
        h1 { font-size: 1.7rem !important; } h2 { font-size: 1.45rem !important; } h3 { font-size: 1.2rem !important; }
        .ntj-banner { padding: 14px 12px; border-radius: 14px; }
        .ntj-banner .arab { font-size: 1.3rem; }
        .ntj-banner .names { font-size: 1.75rem; }
        .ntj-stats { gap: 8px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
        .ntj-stat { padding: 8px 10px; }
        .ntj-arab { font-size: 1.4rem; }
        /* bigger touch targets */
        div[data-testid="stCheckbox"] label { padding: 6px 0; }
        div[data-testid="stExpander"] summary { padding-top: .7rem; padding-bottom: .7rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------------------------------------------ helpers
def rm(x: float) -> str:
    return f"RM {x:,.2f}"


def rm0(x: float) -> str:
    return f"RM{x:,.0f}"


def to_date(v) -> date | None:
    if v is None or v == "" or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, date):
        return v
    try:
        return datetime.fromisoformat(str(v)).date()
    except ValueError:
        return None


def fmt_d(v) -> str:
    d = to_date(v)
    return d.strftime("%d/%m/%Y") if d else ""


def tarikh_melayu(d: date | None) -> str:
    if not d:
        return "(tarikh belum ditetapkan)"
    return f"{HARI[d.weekday()]}, {d.day} {BULAN[d.month - 1]} {d.year}"


def nama_pasangan(s: dict) -> str:
    l = (s["pengantin_lelaki"] or "Pengantin Lelaki").split()[0]
    p = (s["pengantin_perempuan"] or "Pengantin Perempuan").split()[0]
    return f"{l} & {p}"


def flash(msg: str) -> None:
    st.session_state["_flash"] = msg


def show_flash() -> None:
    msg = st.session_state.pop("_flash", None)
    if msg:
        st.toast(msg, icon="✅")


def is_phone() -> bool:
    ua = st.context.headers.get("User-Agent", "") or ""
    return any(k in ua for k in ("Mobi", "Android", "iPhone", "iPad"))


def compact() -> bool:
    return bool(st.session_state.get("compact", False))


def stat_grid(items: list[tuple]) -> None:
    cells = []
    for item in items:
        label, value, sub = (list(item) + [""])[:3]
        sub_html = f"<div class='s'>{html.escape(str(sub))}</div>" if sub else ""
        cells.append(f"<div class='ntj-stat'><div class='l'>{html.escape(str(label))}</div>"
                     f"<div class='v'>{html.escape(str(value))}</div>{sub_html}</div>")
    st.markdown(f"<div class='ntj-stats'>{''.join(cells)}</div>", unsafe_allow_html=True)


def wa_number(tel) -> str:
    d = re.sub(r"\D", "", str(tel or ""))
    if not d:
        return ""
    if d.startswith("0"):
        return "6" + d
    if d.startswith("1"):
        return "60" + d
    return d


def contact_links(tel, text: str = "") -> None:
    n = wa_number(tel)
    if not n:
        return
    wa = f"https://wa.me/{n}" + (f"?text={quote(text)}" if text else "")
    st.markdown(f"<div class='ntj-links'><a href='tel:+{n}'>📞 Telefon</a>"
                f"<a class='wa' href='{wa}' target='_blank'>💬 WhatsApp</a></div>", unsafe_allow_html=True)


def wa_invite_text(s: dict, ucapan: str = "Assalamualaikum warahmatullahi wabarakatuh") -> str:
    tr = to_date(s["tarikh_resepsi"])
    tel = " / ".join(x for x in (s["telefon_1"], s["telefon_2"]) if x) or "-"
    return (f"{T.BASMALAH}\n\n{ucapan}\n\n"
            f"Dengan segala hormatnya kami menjemput Tuan/Puan sekeluarga ke *Majlis Perkahwinan*\n\n"
            f"*{s['pengantin_perempuan'] or 'Pengantin Perempuan'}*\n&\n*{s['pengantin_lelaki'] or 'Pengantin Lelaki'}*\n\n"
            f"📅 {tarikh_melayu(tr)}\n🕚 {s['masa_resepsi']}\n📍 {s['lokasi_resepsi'] or '-'}\n\n"
            f"Kehadiran dan doa restu Tuan/Puan amat kami hargai.\nRSVP: {tel}\n{s['hashtag']}")


def row_key(name: str, idx, row: pd.Series) -> str:
    """Widget key that changes whenever the row's data changes (avoids stale widget state)."""
    return f"{name}_{idx}_{abs(hash(tuple(str(v) for v in row.values))) % 10**8}"


def _set_cell(name: str, idx, col: str, key: str) -> None:
    val = st.session_state.get(key)
    if val is not None:
        db.update_row(name, idx, {col: val})


def _field(c, col: str, spec, val):
    kind = spec if isinstance(spec, str) else spec[0]
    if kind == "text":
        return c.text_input(col, val or "")
    if kind == "area":
        return c.text_area(col, val or "", height=68)
    if kind == "num":
        return c.number_input(col, min_value=0.0, value=float(val or 0), step=50.0)
    if kind == "int":
        return c.number_input(col, min_value=0, value=int(val or 0), step=1)
    if kind == "date":
        return c.date_input(col, to_date(val), format="DD/MM/YYYY")
    if kind == "bool":
        return c.checkbox(col, bool(val))
    if kind == "select":
        opts = spec[1]
        return c.selectbox(col, opts, index=opts.index(val) if val in opts else 0)
    raise ValueError(kind)


def field_grid(fields: dict, values) -> dict:
    """Two fields per row on desktop; rows stack in reading order on phones."""
    items, vals = list(fields.items()), {}
    for i in range(0, len(items), 2):
        cols = st.columns(2)
        for c, (col, spec) in zip(cols, items[i:i + 2]):
            vals[col] = _field(c, col, spec, values.get(col))
    return vals


def row_form(name: str, idx, row: pd.Series, fields: dict) -> None:
    """Small edit form for one record, with Save and (confirmed) Delete."""
    key = row_key(name, idx, row)
    if st.session_state.get("_del") == (name, idx):
        st.warning("Padam rekod ini?")
        a, b = st.columns(2)
        if a.button("Ya, padam", key=f"y_{key}", type="primary", width="stretch"):
            db.delete_row(name, idx)
            st.session_state.pop("_del", None)
            flash("Rekod dipadam")
            st.rerun()
        if b.button("Batal", key=f"n_{key}", width="stretch"):
            st.session_state.pop("_del", None)
            st.rerun()
        return
    with st.form(f"f_{key}", border=False):
        vals = field_grid(fields, row)
        a, b = st.columns(2)
        save = a.form_submit_button("💾 Simpan", type="primary", width="stretch")
        dele = b.form_submit_button("🗑️ Padam", width="stretch")
    if save:
        db.update_row(name, idx, vals)
        flash("Disimpan")
        st.rerun()
    if dele:
        st.session_state["_del"] = (name, idx)
        st.rerun()


def add_form(name: str, fields: dict, title: str, defaults: dict | None = None, expanded: bool = False,
             required: str | None = None) -> None:
    with st.expander(title, expanded=expanded):
        with st.form(f"add_{name}", clear_on_submit=True, border=False):
            vals = field_grid(fields, defaults or {})
            if st.form_submit_button("➕ Tambah", type="primary", width="stretch"):
                if required and not str(vals.get(required) or "").strip():
                    st.error(f"Sila isi {required}.")
                else:
                    db.append_row(name, {**(defaults or {}), **vals})
                    flash("Ditambah")
                    st.rerun()


def table_editor(name: str, column_config: dict, key: str, df: pd.DataFrame | None = None,
                 merge_with: pd.DataFrame | None = None) -> pd.DataFrame:
    """Spreadsheet-style editor with Save and Reset buttons.

    If ``merge_with`` is given, ``df`` is a filtered subset of it; saving puts the
    edited subset back into the full table.
    """
    if df is None:
        df = db.load(name)
    edited = st.data_editor(df, column_config=column_config, num_rows="dynamic", hide_index=True, key=key)
    c1, c2, _ = st.columns([1.3, 1.9, 3])
    if c1.button("💾 Simpan", key=f"{key}_save", type="primary"):
        if merge_with is not None:
            edited = pd.concat([merge_with.drop(index=df.index), edited], ignore_index=True)
        db.save(name, edited)
        st.session_state.pop(key, None)
        flash("Perubahan disimpan")
        st.rerun()
    with c2.popover("↺ Set semula templat"):
        st.write("Padam semua data dalam jadual ini dan kembali ke templat asal?")
        if st.button("Ya, set semula", key=f"{key}_reset"):
            db.reset(name)
            st.session_state.pop(key, None)
            flash("Jadual diset semula")
            st.rerun()
    st.caption("Klik sel untuk ubah · tambah baris di bawah jadual · tekan **Simpan** selepas mengubah.")
    return edited


def doa_card() -> None:
    st.markdown(f"<div class='ntj-card'><div class='ntj-arab'>{T.DOA_PENGANTIN_AR}</div>"
                f"<p><i>{T.DOA_PENGANTIN_RUMI}</i></p><small>{T.DOA_PENGANTIN_MAKNA}</small></div>",
                unsafe_allow_html=True)


# ------------------------------------------------------------------ pages
def page_dashboard(s: dict) -> None:
    st.markdown(
        f"""<div class="ntj-banner">
            <div class="arab">{T.BASMALAH}</div>
            <div class="sub">Walimatulurus</div>
            <div class="names">{html.escape(nama_pasangan(s))}</div>
            <div class="sub">{html.escape(s.get('hashtag') or '')}</div>
        </div>""",
        unsafe_allow_html=True,
    )

    today = date.today()
    tiles = []
    for label, key in [("Akad Nikah", "tarikh_nikah"), ("Resepsi", "tarikh_resepsi"), ("Bertandang", "tarikh_bertandang")]:
        d = to_date(s.get(key))
        if d:
            delta = (d - today).days
            txt = f"{delta} hari lagi" if delta > 0 else ("Hari ini! 🎉" if delta == 0 else "Selesai")
            tiles.append((label, txt, tarikh_melayu(d)))
        else:
            tiles.append((label, "—", "Tetapkan di Maklumat Majlis"))
    stat_grid(tiles)

    checklist = db.load("checklist")
    budget = db.load("budget")
    guests = db.load("guests")
    vendors = db.load("vendors")
    docs = db.load("documents")

    done, total = int(checklist["Siap"].sum()), len(checklist)
    spent = budget["Sebenar (RM)"].sum() or budget["Anggaran (RM)"].sum()
    hadir = guests.loc[guests["RSVP"] == "Hadir", "Pax"].sum()
    booked = vendors["Status"].isin(["Ditempah", "Selesai"]).sum()
    stat_grid([
        ("Senarai Semak", f"{done}/{total}", f"{(done / total * 100 if total else 0):.0f}% siap"),
        ("Bajet Digunakan", rm0(spent), f"daripada {rm0(float(s['bajet']))}"),
        ("Tetamu Hadir", f"{int(hadir)} pax", f"{int(guests['Pax'].sum())} pax dijemput"),
        ("Vendor Ditempah", f"{booked}/{len(vendors)}", ""),
        ("Dokumen Nikah", f"{(docs['Status'] == 'Siap').sum()}/{len(docs)}", "siap"),
    ])
    st.progress(done / total if total else 0.0, text="Kemajuan persiapan keseluruhan")

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Tugasan seterusnya")
        pending = checklist[~checklist["Siap"]].copy()
        pending["_fasa"] = pending["Fasa"].map({f: i for i, f in enumerate(T.FASA)})
        pending = pending.sort_values(["_fasa"]).head(5 if compact() else 8)
        if pending.empty:
            st.success("Semua tugasan selesai. Alhamdulillah! 🤲")
        for idx, r in pending.iterrows():
            k = f"dash_{row_key('checklist', idx, r)}"
            meta = " · ".join(x for x in (r["Fasa"], r["Pihak"], fmt_d(r["Tarikh Sasaran"])) if x)
            st.checkbox(f"{r['Tugasan']}  \n:gray[{meta}]", value=False, key=k,
                        on_change=_set_cell, args=("checklist", idx, "Siap", k))
        st.page_link(PAGE_OBJ["checklist"], label="Lihat semua tugasan →")
    with right:
        st.subheader("Doa untuk pengantin")
        doa_card()
        if not compact():
            st.subheader("Bajet ikut kategori")
            by_cat = budget.groupby("Kategori")[["Anggaran (RM)", "Sebenar (RM)"]].sum()
            st.bar_chart(by_cat, color=["#C9A227", "#0B6E4F"])


def page_settings(s: dict) -> None:
    st.header("💍 Maklumat Majlis")
    with st.form("settings"):
        st.subheader("Pengantin")
        a, b = st.columns(2)
        v = {}
        v["pengantin_lelaki"] = a.text_input("Nama penuh pengantin lelaki", s["pengantin_lelaki"])
        v["bapa_lelaki"] = a.text_input("Nama bapa pengantin lelaki (bin ...)", s["bapa_lelaki"])
        v["pengantin_perempuan"] = b.text_input("Nama penuh pengantin perempuan", s["pengantin_perempuan"])
        v["bapa_perempuan"] = b.text_input("Nama bapa / wali pengantin perempuan (binti ...)", s["bapa_perempuan"])
        v["ibu_perempuan"] = b.text_input("Nama ibu pengantin perempuan", s["ibu_perempuan"])

        st.subheader("Akad Nikah")
        a, b, c = st.columns(3)
        v["tarikh_nikah"] = a.date_input("Tarikh", to_date(s["tarikh_nikah"]), format="DD/MM/YYYY", key="tn")
        v["masa_nikah"] = b.text_input("Masa", s["masa_nikah"])
        v["negeri"] = c.selectbox("Negeri (pendaftaran nikah)", T.NEGERI,
                                  T.NEGERI.index(s["negeri"]) if s["negeri"] in T.NEGERI else 0)
        v["lokasi_nikah"] = st.text_input("Lokasi akad nikah (masjid / rumah / dewan)", s["lokasi_nikah"])

        st.subheader("Resepsi & Bertandang")
        a, b = st.columns(2)
        v["tarikh_resepsi"] = a.date_input("Tarikh resepsi", to_date(s["tarikh_resepsi"]), format="DD/MM/YYYY", key="tr")
        v["masa_resepsi"] = b.text_input("Masa resepsi", s["masa_resepsi"])
        v["lokasi_resepsi"] = st.text_area("Alamat resepsi", s["lokasi_resepsi"], height=80)
        a, b = st.columns(2)
        v["tarikh_bertandang"] = a.date_input("Tarikh majlis bertandang", to_date(s["tarikh_bertandang"]),
                                              format="DD/MM/YYYY", key="tb")
        v["lokasi_bertandang"] = b.text_input("Lokasi bertandang", s["lokasi_bertandang"])

        st.subheader("Kewangan & Hubungan")
        a, b, c = st.columns(3)
        v["bajet"] = a.number_input("Jumlah bajet (RM)", 0.0, value=float(s["bajet"]), step=500.0)
        v["mas_kahwin"] = b.number_input("Mas kahwin (RM)", 0.0, value=float(s["mas_kahwin"]), step=10.0,
                                         help="Kadar minimum mas kahwin berbeza mengikut negeri. Semak dengan Pejabat Agama Islam negeri anda.")
        v["wang_hantaran"] = c.number_input("Wang hantaran (RM)", 0.0, value=float(s["wang_hantaran"]), step=500.0)
        a, b, c = st.columns(3)
        v["telefon_1"] = a.text_input("No. telefon untuk RSVP (1)", s["telefon_1"])
        v["telefon_2"] = b.text_input("No. telefon untuk RSVP (2)", s["telefon_2"])
        v["hashtag"] = c.text_input("Hashtag majlis", s["hashtag"])

        if st.form_submit_button("💾 Simpan maklumat", type="primary", width="stretch"):
            for k in ("tarikh_nikah", "tarikh_resepsi", "tarikh_bertandang"):
                v[k] = v[k].isoformat() if v[k] else None
            db.save_settings(v)
            flash("Maklumat majlis disimpan")
            st.rerun()


CHECKLIST_CFG = {
    "Fasa": st.column_config.SelectboxColumn(options=T.FASA, required=True, width="small"),
    "Tugasan": st.column_config.TextColumn(width="large", required=True),
    "Pihak": st.column_config.SelectboxColumn(options=T.PIHAK, width="small"),
    "Tarikh Sasaran": st.column_config.DateColumn(format="DD/MM/YYYY"),
    "Siap": st.column_config.CheckboxColumn(width="small"),
}


def page_checklist(s: dict) -> None:
    st.header("✅ Senarai Semak")
    full = db.load("checklist")
    done, total = int(full["Siap"].sum()), len(full)
    phases = [f for f in T.FASA if f in set(full["Fasa"])] + sorted(set(full["Fasa"].dropna()) - set(T.FASA))

    if compact():
        st.progress(done / total if total else 0.0, text=f"{done}/{total} tugasan siap")
        first_open = next((f for f in phases if not full.loc[full["Fasa"] == f, "Siap"].all()), None)
        for fasa in phases:
            sub = full[full["Fasa"] == fasa]
            n_done = int(sub["Siap"].sum())
            icon = "✅" if n_done == len(sub) else "🕒"
            with st.expander(f"{icon} {fasa} · {n_done}/{len(sub)}", expanded=(fasa == first_open), key=f"exp_ck_{fasa}"):
                for idx, r in sub.iterrows():
                    k = f"ck_{row_key('checklist', idx, r)}"
                    meta = " · ".join(x for x in (r["Pihak"], fmt_d(r["Tarikh Sasaran"]), r["Catatan"]) if x)
                    st.checkbox(f"{r['Tugasan']}" + (f"  \n:gray[{meta}]" if meta else ""), value=bool(r["Siap"]),
                                key=k, on_change=_set_cell, args=("checklist", idx, "Siap", k))
        add_form("checklist", {"Tugasan": "text", "Fasa": ("select", T.FASA), "Pihak": ("select", T.PIHAK),
                               "Tarikh Sasaran": "date"},
                 "➕ Tambah tugasan", defaults={"Siap": False, "Pihak": "Bersama"}, required="Tugasan")
        with st.expander("✏️ Edit / padam tugasan (jadual)"):
            table_editor("checklist", CHECKLIST_CFG, key="ed_checklist_m", df=full)
        return

    st.caption("Disusun mengikut adat Melayu & keperluan pendaftaran nikah di Malaysia. Tambah atau buang tugasan ikut keperluan anda.")
    stat_grid([(f, f"{int(full.loc[full['Fasa'] == f, 'Siap'].sum())}/{int((full['Fasa'] == f).sum())}") for f in phases])
    a, b = st.columns(2)
    f_fasa = a.multiselect("Tapis fasa", T.FASA)
    f_pihak = b.multiselect("Tapis pihak", T.PIHAK)
    view = full
    if f_fasa:
        view = view[view["Fasa"].isin(f_fasa)]
    if f_pihak:
        view = view[view["Pihak"].isin(f_pihak)]
    table_editor("checklist", CHECKLIST_CFG, key=f"ed_checklist_{'-'.join(f_fasa)}_{'-'.join(f_pihak)}",
                 df=view, merge_with=full)


BUDGET_CATS = ["Nikah", "Hantaran", "Majlis", "Pengantin", "Media", "Jemputan", "Lain-lain"]
BUDGET_FIELDS = {"Perkara": "text", "Kategori": ("select", BUDGET_CATS), "Anggaran (RM)": "num",
                 "Sebenar (RM)": "num", "Dibayar (RM)": "num", "Pihak": ("select", T.PIHAK), "Catatan": "text"}


def page_budget(s: dict) -> None:
    st.header("💰 Bajet")
    df = db.load("budget")
    total_budget = float(s["bajet"])
    anggaran, sebenar, dibayar = df["Anggaran (RM)"].sum(), df["Sebenar (RM)"].sum(), df["Dibayar (RM)"].sum()
    stat_grid([
        ("Jumlah Bajet", rm0(total_budget)),
        ("Anggaran", rm0(anggaran), f"{rm0(total_budget - anggaran)} baki"),
        ("Kos Sebenar", rm0(sebenar)),
        ("Sudah Dibayar", rm0(dibayar), f"{rm0(max(sebenar - dibayar, 0))} tertunggak"),
    ])
    if anggaran > total_budget:
        st.warning(f"Anggaran melebihi bajet sebanyak {rm(anggaran - total_budget)}. Majlis yang sederhana tetap berkat.")

    if compact():
        add_form("budget", BUDGET_FIELDS, "➕ Tambah perkara", defaults={"Pihak": "Bersama"}, required="Perkara")
        for kat in [k for k in BUDGET_CATS if k in set(df["Kategori"])] + sorted(set(df["Kategori"].dropna()) - set(BUDGET_CATS)):
            sub = df[df["Kategori"] == kat]
            st.markdown(f"**{kat}** · {rm0(sub['Anggaran (RM)'].sum())}")
            for idx, r in sub.iterrows():
                actual = f" → {rm0(r['Sebenar (RM)'])}" if r["Sebenar (RM)"] else ""
                paid = " ✅" if r["Sebenar (RM)"] and r["Dibayar (RM)"] >= r["Sebenar (RM)"] else ""
                with st.expander(f"{r['Perkara']} · {rm0(r['Anggaran (RM)'])}{actual}{paid}", key=f"exp_b_{idx}"):
                    row_form("budget", idx, r, BUDGET_FIELDS)
    else:
        table_editor(
            "budget",
            {
                "Kategori": st.column_config.SelectboxColumn(options=BUDGET_CATS, required=True),
                "Perkara": st.column_config.TextColumn(width="medium", required=True),
                "Pihak": st.column_config.SelectboxColumn(options=T.PIHAK),
                "Anggaran (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0),
                "Sebenar (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0),
                "Dibayar (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0),
            },
            key="ed_budget", df=df,
        )

    st.divider()
    a, b = st.columns(2)
    with a:
        st.subheader("Ikut pihak")
        st.bar_chart(df.groupby("Pihak")[["Anggaran (RM)", "Sebenar (RM)"]].sum(), color=["#C9A227", "#0B6E4F"])
    with b:
        st.subheader("🐷 Kalkulator simpanan")
        target = to_date(s["tarikh_nikah"]) or to_date(s["tarikh_resepsi"])
        today = date.today()
        months = max((target.year - today.year) * 12 + target.month - today.month, 1) if target and target > today else 12
        months = st.number_input("Bulan sebelum majlis", 1, 120, months)
        sudah = st.number_input("Simpanan sedia ada (RM)", 0.0, step=500.0)
        bulanan = max(max(anggaran, sebenar) - dibayar - sudah, 0) / months
        stat_grid([("Simpan sebulan (berdua)", rm0(bulanan)), ("Seorang", rm0(bulanan / 2))])


GUEST_FIELDS = {"Nama": "text", "Telefon": "text", "Pax": "int", "Pihak": ("select", T.PIHAK),
                "Kategori": ("select", T.KATEGORI_TETAMU), "Majlis": ("select", T.MAJLIS),
                "Meja": "text", "Kad Dihantar": "bool", "Catatan": "text"}


def page_guests(s: dict) -> None:
    st.header("👥 Tetamu & RSVP")
    df = db.load("guests")
    stat_grid([
        ("Jemputan", len(df)),
        ("Jumlah pax", int(df["Pax"].sum())),
        ("Hadir", f"{int(df.loc[df['RSVP'] == 'Hadir', 'Pax'].sum())} pax"),
        ("Belum jawab", f"{int(df.loc[~df['RSVP'].isin(['Hadir', 'Tidak Hadir', 'Mungkin']), 'Pax'].sum())} pax"),
        ("Kad dihantar", int(df["Kad Dihantar"].sum())),
    ])

    if compact():
        add_form("guests", {"Nama": "text", "Telefon": "text", "Pax": "int", "Pihak": ("select", T.PIHAK),
                            "Kategori": ("select", T.KATEGORI_TETAMU), "Majlis": ("select", T.MAJLIS)},
                 "➕ Tambah tetamu", expanded=df.empty, required="Nama",
                 defaults={"Pax": 1, "Pihak": "Bersama", "Kategori": "Kawan", "Majlis": "Resepsi",
                           "RSVP": "Belum Jawab", "Kad Dihantar": False})
        q = st.text_input("🔎 Cari nama", placeholder="Taip nama tetamu…")
        f_rsvp = st.pills("Tapis RSVP", T.RSVP, selection_mode="multi")
        view = df
        if q:
            view = view[view["Nama"].fillna("").str.contains(q, case=False, regex=False)]
        if f_rsvp:
            view = view[view["RSVP"].fillna("Belum Jawab").isin(f_rsvp)]
        invite = wa_invite_text(s)
        for idx, r in view.head(60).iterrows():
            icon = RSVP_ICON.get(r["RSVP"], "⏳")
            with st.expander(f"{icon} {r['Nama']} · {int(r['Pax'])} pax" + (f" · {r['Pihak']}" if r['Pihak'] else ""), key=f"exp_g_{idx}"):
                k = f"rs_{row_key('guests', idx, r)}"
                st.segmented_control("RSVP", T.RSVP, default=r["RSVP"] if r["RSVP"] in T.RSVP else "Belum Jawab",
                                     key=k, on_change=_set_cell, args=("guests", idx, "RSVP", k), width="stretch")
                contact_links(r["Telefon"], invite)
                row_form("guests", idx, r, GUEST_FIELDS)
        if len(view) > 60:
            st.caption(f"Menunjukkan 60 daripada {len(view)} — gunakan carian untuk cari tetamu lain.")
        if df.empty:
            st.info("Belum ada tetamu. Tambah di atas.")
    else:
        q = st.text_input("🔎 Cari nama", placeholder="Taip nama tetamu…")
        view = df[df["Nama"].fillna("").str.contains(q, case=False, regex=False)] if q else df
        table_editor(
            "guests",
            {
                "Nama": st.column_config.TextColumn(width="medium", required=True),
                "Pihak": st.column_config.SelectboxColumn(options=T.PIHAK, default="Bersama"),
                "Kategori": st.column_config.SelectboxColumn(options=T.KATEGORI_TETAMU, default="Kawan"),
                "Pax": st.column_config.NumberColumn(min_value=1, max_value=50, step=1, default=1),
                "Majlis": st.column_config.SelectboxColumn(options=T.MAJLIS, default="Resepsi"),
                "RSVP": st.column_config.SelectboxColumn(options=T.RSVP, default="Belum Jawab"),
                "Kad Dihantar": st.column_config.CheckboxColumn(default=False),
            },
            key=f"ed_guests_{q}", df=view, merge_with=df,
        )
        if not df.empty:
            a, b = st.columns(2)
            with a:
                st.subheader("Pax ikut pihak & RSVP")
                st.bar_chart(df.pivot_table(index="Pihak", columns="RSVP", values="Pax", aggfunc="sum", fill_value=0))
            with b:
                st.subheader("Pax ikut kategori")
                st.bar_chart(df.groupby("Kategori")["Pax"].sum(), color="#0B6E4F")

    st.divider()
    a, b = st.columns(2)
    with a:
        st.subheader("🍛 Anggaran katering")
        hadir = int(df.loc[df["RSVP"] == "Hadir", "Pax"].sum())
        belum = int(df.loc[~df["RSVP"].isin(["Hadir", "Tidak Hadir"]), "Pax"].sum())
        pct = st.slider("% tetamu belum jawab yang dijangka hadir", 0, 100, 70)
        lebihan = st.slider("Lebihan keselamatan (%)", 0, 30, 10)
        harga = st.number_input("Harga sekepala (RM)", 0.0, value=15.0, step=0.5)
        pax = int(round((hadir + belum * pct / 100) * (1 + lebihan / 100)))
        stat_grid([("Cadangan pax katering", pax), ("Anggaran kos", rm0(pax * harga))])
    with b:
        st.subheader("📥 Import / Eksport")
        st.download_button("Muat turun senarai tetamu (CSV)", df.to_csv(index=False).encode("utf-8-sig"),
                           "senarai_tetamu.csv", "text/csv", width="stretch")
        up = st.file_uploader("Import dari CSV (lajur: Nama, Pihak, Kategori, Telefon, Pax, ...)", type="csv")
        if up is not None and st.button("Tambah tetamu dari CSV"):
            new = pd.read_csv(up)
            if "Nama" not in new.columns:
                st.error("Fail CSV mesti ada lajur 'Nama'.")
            else:
                for col in T.GUEST_COLS:
                    if col not in new.columns:
                        new[col] = {"Pax": 1, "RSVP": "Belum Jawab", "Kad Dihantar": False,
                                    "Pihak": "Bersama", "Majlis": "Resepsi"}.get(col)
                db.save("guests", pd.concat([df, new[T.GUEST_COLS]], ignore_index=True))
                flash(f"{len(new)} tetamu ditambah")
                st.rerun()


VENDOR_FIELDS = {"Nama Vendor": "text", "Telefon": "text", "Status": ("select", T.STATUS_VENDOR),
                 "Pakej": "text", "Harga (RM)": "num", "Deposit (RM)": "num", "Tarikh Bayaran": "date",
                 "Halal / Patuh Syariah": "bool", "Kategori": "text", "Catatan": "text"}


def page_vendors(s: dict) -> None:
    st.header("🏪 Vendor")
    df = db.load("vendors")
    harga, deposit = df["Harga (RM)"].sum(), df["Deposit (RM)"].sum()
    stat_grid([
        ("Jumlah harga", rm0(harga)),
        ("Deposit dibayar", rm0(deposit)),
        ("Baki perlu dibayar", rm0(harga - deposit)),
        ("Ditempah", f"{df['Status'].isin(['Ditempah', 'Selesai']).sum()}/{len(df)}"),
    ])
    st.info("💡 Katering: pastikan ada **sijil halal JAKIM / JAIN** yang sah. Hiburan: pilih yang patuh syariah (nasyid, kompang, marhaban).")

    if compact():
        add_form("vendors", {"Kategori": "text", "Nama Vendor": "text", "Telefon": "text", "Harga (RM)": "num"},
                 "➕ Tambah vendor", defaults={"Status": "Mencari", "Halal / Patuh Syariah": False}, required="Kategori")
        for idx, r in df.iterrows():
            icon = VENDOR_ICON.get(r["Status"], "🔍")
            name = r["Nama Vendor"] or "belum dipilih"
            baki = r["Harga (RM)"] - r["Deposit (RM)"]
            extra = f" · baki {rm0(baki)}" if r["Harga (RM)"] else ""
            with st.expander(f"{icon} {r['Kategori']} — {name}{extra}", key=f"exp_v_{idx}"):
                contact_links(r["Telefon"])
                row_form("vendors", idx, r, VENDOR_FIELDS)
    else:
        table_editor(
            "vendors",
            {
                "Kategori": st.column_config.TextColumn(required=True),
                "Nama Vendor": st.column_config.TextColumn(width="medium"),
                "Harga (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0),
                "Deposit (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0),
                "Tarikh Bayaran": st.column_config.DateColumn("Tarikh Bayaran Baki", format="DD/MM/YYYY"),
                "Status": st.column_config.SelectboxColumn(options=T.STATUS_VENDOR, default="Mencari"),
                "Halal / Patuh Syariah": st.column_config.CheckboxColumn(default=False),
            },
            key="ed_vendors", df=df,
        )

    due = df[df["Tarikh Bayaran"].notna() & (df["Harga (RM)"] > df["Deposit (RM)"])].copy()
    if not due.empty:
        st.subheader("📅 Jadual bayaran baki")
        due["_d"] = due["Tarikh Bayaran"].map(to_date)
        for _, r in due.sort_values("_d").iterrows():
            st.markdown(f"<div class='ntj-card'><b>{fmt_d(r['_d'])}</b> · {html.escape(str(r['Kategori']))} — "
                        f"{html.escape(str(r['Nama Vendor'] or ''))}<br>Baki: <b>{rm(r['Harga (RM)'] - r['Deposit (RM)'])}</b></div>",
                        unsafe_allow_html=True)


HANTARAN_FIELDS = {"Barang / Dulang": "text", "Anggaran (RM)": "num", "Sudah Dibeli": "bool",
                   "Sudah Digubah": "bool", "Bil": "int", "Catatan": "text"}


def page_hantaran(s: dict) -> None:
    st.header("🎁 Hantaran & Mas Kahwin")
    stat_grid([("Mas kahwin", rm(float(s["mas_kahwin"]))), ("Wang hantaran", rm0(float(s["wang_hantaran"]))),
               ("Negeri", s["negeri"])])
    st.caption("Ubah nilai di **Maklumat Majlis**. Kadar minimum mas kahwin ditetapkan oleh Majlis Agama Islam setiap negeri — "
               "sila semak kadar semasa dengan Pejabat Agama Islam Daerah.")
    with st.expander("ℹ️ Adat dulang hantaran"):
        st.write("Kebiasaannya bilangan dulang **ganjil** (cth. 5, 7, 9, 11), dan pihak perempuan membalas dengan "
                 "bilangan yang lebih (cth. lelaki 7, perempuan 9). Ini adat, bukan syarat sah nikah — ikut persetujuan keluarga.")

    t1, t2 = st.tabs(["Pihak lelaki", "Balasan perempuan"])
    for tab, name in ((t1, "hantaran_lelaki"), (t2, "hantaran_perempuan")):
        with tab:
            df = db.load(name)
            n = len(df)
            stat_grid([("Dulang", n, "ganjil ✓" if n % 2 else "genap — tambah/kurang satu?"),
                       ("Anggaran", rm0(df["Anggaran (RM)"].sum())),
                       ("Siap digubah", f"{int(df['Sudah Digubah'].sum())}/{n}")])
            if compact():
                for idx, r in df.iterrows():
                    icon = "✅" if r["Sudah Digubah"] else ("🛍️" if r["Sudah Dibeli"] else "⬜")
                    with st.expander(f"{icon} {int(r['Bil'])}. {r['Barang / Dulang']}", key=f"exp_{name}_{idx}"):
                        row_form(name, idx, r, HANTARAN_FIELDS)
                add_form(name, {"Barang / Dulang": "text", "Anggaran (RM)": "num"}, "➕ Tambah dulang",
                         defaults={"Bil": n + 1, "Sudah Dibeli": False, "Sudah Digubah": False}, required="Barang / Dulang")
                st.caption("🛍️ = sudah dibeli · ✅ = sudah digubah")
            else:
                table_editor(name, {
                    "Bil": st.column_config.NumberColumn(width="small", step=1),
                    "Barang / Dulang": st.column_config.TextColumn(width="large", required=True),
                    "Anggaran (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0),
                }, key=f"ed_{name}", df=df)


ATURCARA_CFG = {"Masa": st.column_config.TextColumn(width="small"),
                "Acara": st.column_config.TextColumn(width="large", required=True),
                "PIC": st.column_config.TextColumn("Petugas (PIC)")}


def timeline(df: pd.DataFrame) -> None:
    rows = "".join(f"<div><b>{html.escape(str(r.Masa or ''))}</b> {html.escape(str(r.Acara or ''))}"
                   + (f"<br><small>👤 {html.escape(str(r.PIC))}</small>" if r.PIC else "") + "</div>"
                   for r in df.itertuples())
    st.markdown(f"<div class='ntj-tl'>{rows}</div>", unsafe_allow_html=True)


def page_aturcara(s: dict) -> None:
    st.header("📋 Aturcara Majlis")
    t1, t2 = st.tabs(["Akad Nikah", "Resepsi"])
    dfs = {}
    for tab, name, dkey, lkey in ((t1, "aturcara_nikah", "tarikh_nikah", "lokasi_nikah"),
                                  (t2, "aturcara_resepsi", "tarikh_resepsi", "lokasi_resepsi")):
        with tab:
            st.caption(f"{tarikh_melayu(to_date(s[dkey]))} · {s[lkey] or 'lokasi belum ditetapkan'}")
            df = db.load(name)
            dfs[name] = df
            if compact():
                timeline(df)
                with st.expander("✏️ Edit aturcara"):
                    table_editor(name, ATURCARA_CFG, key=f"ed_{name}", df=df)
            else:
                table_editor(name, ATURCARA_CFG, key=f"ed_{name}", df=df)
    txt = "ATURCARA AKAD NIKAH\n" + "\n".join(f"{r.Masa}  {r.Acara}" for r in dfs["aturcara_nikah"].itertuples()) + \
          "\n\nATURCARA RESEPSI\n" + "\n".join(f"{r.Masa}  {r.Acara}" for r in dfs["aturcara_resepsi"].itertuples())
    st.download_button("📄 Muat turun aturcara (teks)", txt, "aturcara_majlis.txt", width="stretch")


def page_documents(s: dict) -> None:
    st.header("📄 Dokumen Nikah")
    with st.expander("ℹ️ Aliran pendaftaran nikah di Malaysia", expanded=not compact()):
        st.markdown(
            "1. Hadiri **Kursus Pra-Perkahwinan Islam** (kedua-dua pihak)\n"
            "2. Buat **ujian saringan HIV** di Klinik Kesihatan\n"
            "3. Dapatkan **pengesahan pemastautin**\n"
            "4. Hantar **permohonan kebenaran berkahwin** ke Pejabat Agama Islam Daerah (PAID), "
            "termasuk kebenaran **rentas negeri** jika perlu\n"
            "5. Dapatkan surat kebenaran & tetapkan **jurunikah**\n"
            "6. **Akad nikah** dengan wali & 2 saksi lelaki\n"
            "7. Pendaftaran & ambil **sijil / kad nikah**\n\n"
            ":gray[Prosedur, borang, yuran dan tempoh sah laku dokumen berbeza mengikut negeri — "
            "sentiasa rujuk Jabatan Agama Islam negeri anda.]"
        )
    df = db.load("documents")
    st.progress((df["Status"] == "Siap").mean() if len(df) else 0.0,
                text=f"{(df['Status'] == 'Siap').sum()}/{len(df)} dokumen siap")
    for idx, r in df.iterrows():
        k = f"doc_{row_key('documents', idx, r)}"
        with st.container(border=True):
            st.markdown(f"**{r['Dokumen']}**" + (f"  \n:gray[{r['Pihak']}{' · ' + r['Catatan'] if r['Catatan'] else ''}]"))
            st.segmented_control("Status", T.STATUS_TUGASAN, default=r["Status"] if r["Status"] in T.STATUS_TUGASAN else "Belum",
                                 key=k, on_change=_set_cell, args=("documents", idx, "Status", k),
                                 label_visibility="collapsed", width="stretch")
    with st.expander("✏️ Tambah / edit dokumen (jadual)"):
        table_editor("documents",
                     {"Dokumen": st.column_config.TextColumn(width="large", required=True),
                      "Pihak": st.column_config.SelectboxColumn(options=T.PIHAK),
                      "Status": st.column_config.SelectboxColumn(options=T.STATUS_TUGASAN, default="Belum")},
                     key="ed_docs", df=df)


def build_invitation(s: dict, ucapan: str, warna: str) -> str:
    def e(x):
        return html.escape(x or "")
    tr = to_date(s["tarikh_resepsi"])
    tn = to_date(s["tarikh_nikah"])
    tel = " / ".join(x for x in (s["telefon_1"], s["telefon_2"]) if x)
    nikah = (f"<p class='small'>Akad nikah: {tarikh_melayu(tn)}, {e(s['masa_nikah'])}"
             f"{' · ' + e(s['lokasi_nikah']) if s['lokasi_nikah'] else ''}</p>") if tn else ""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Great+Vibes&family=Cormorant+Garamond:wght@500;700&display=swap" rel="stylesheet">
<style>
body {{ margin:0; background:#f5efe0; font-family:'Cormorant Garamond',Georgia,serif; }}
.card {{ max-width:520px; margin:16px auto; background:#FFFDF7; padding:40px 30px; text-align:center;
        border:2px solid {warna}; outline:8px double {warna}; outline-offset:-18px; color:#2b2b2b; }}
.arab {{ font-family:'Amiri',serif; font-size:30px; color:{warna}; }}
.title {{ letter-spacing:.35em; font-size:14px; color:#8a6d1d; margin-top:10px; }}
.names {{ font-family:'Great Vibes',cursive; font-size:46px; color:{warna}; line-height:1.15; margin:14px 0; }}
.amp {{ font-size:30px; color:#C9A227; }}
p {{ font-size:18px; line-height:1.55; margin:8px 0; }}
.small {{ font-size:15px; color:#555; }}
.date {{ font-size:22px; font-weight:700; color:{warna}; margin-top:18px; }}
hr {{ border:none; border-top:1px solid #C9A227; width:40%; margin:18px auto; }}
.doa {{ font-family:'Amiri',serif; font-size:20px; color:{warna}; }}
@media (max-width: 480px) {{
  .card {{ margin:8px; padding:30px 18px; outline-width:6px; outline-offset:-14px; }}
  .arab {{ font-size:24px; }} .names {{ font-size:36px; }} p {{ font-size:16px; }}
}}
</style></head><body><div class="card">
<div class="arab">{T.BASMALAH}</div>
<div class="title">WALIMATULURUS</div>
<p>{e(ucapan)}</p>
<p class="small">Dengan segala hormatnya kami</p>
<p><b>{e(s['bapa_perempuan']) or '(Nama Bapa)'}{' &amp; ' + e(s['ibu_perempuan']) if s['ibu_perempuan'] else ''}</b></p>
<p class="small">mempersilakan Dato' / Datin / Tuan / Puan / Encik / Cik<br>seisi keluarga ke majlis perkahwinan puteri kami</p>
<div class="names">{e(s['pengantin_perempuan']) or 'Pengantin Perempuan'}<br><span class="amp">&amp;</span><br>{e(s['pengantin_lelaki']) or 'Pengantin Lelaki'}</div>
<hr>
<div class="date">{tarikh_melayu(tr)}</div>
<p>{e(s['masa_resepsi'])}</p>
<p class="small">{e(s['lokasi_resepsi']) or '(Alamat majlis)'}</p>
{nikah}
<hr>
<div class="doa">{T.DOA_PENGANTIN_AR}</div>
<p class="small">Semoga kehadiran anda memeriahkan majlis dan doa anda memberkati kami.</p>
{f'<p class="small">RSVP: {e(tel)}</p>' if tel else ''}
<p class="small">{e(s['hashtag'])}</p>
</div></body></html>"""


def page_invitation(s: dict) -> None:
    st.header("💌 Kad Jemputan")
    st.caption("Diisi automatik dari Maklumat Majlis. Muat turun e-kad, atau salin teks untuk WhatsApp.")
    a, b = st.columns(2)
    ucapan = a.text_input("Ucapan pembuka", "Assalamualaikum warahmatullahi wabarakatuh")
    warna = b.selectbox("Tema warna", ["#0B4F3A — Hijau Zamrud", "#7A1E3A — Maroon", "#1F3A68 — Biru Diraja",
                                       "#6B4E2E — Coklat Emas", "#5E4B8B — Ungu Lavender"])
    card = build_invitation(s, ucapan, warna.split(" ")[0])
    st.download_button("⬇️ Muat turun e-kad (HTML)", card, "ekad_walimatulurus.html", "text/html",
                       type="primary", width="stretch")
    st.iframe(card, height=1100 if compact() else 980)  # all user values in `card` are html-escaped

    wa = wa_invite_text(s, ucapan)
    st.subheader("Teks WhatsApp")
    st.markdown(f"<div class='ntj-links'><a class='wa' href='https://wa.me/?text={quote(wa)}' target='_blank'>"
                f"💬 Kongsi di WhatsApp</a></div>", unsafe_allow_html=True)
    st.code(wa, language=None, wrap_lines=True)


def page_lafaz(s: dict) -> None:
    st.header("🤲 Lafaz Akad & Doa")
    lelaki = html.escape(s["pengantin_lelaki"] or "[Nama Pengantin Lelaki]")
    bapa_l = html.escape(s["bapa_lelaki"] or "[Nama Bapa]")
    perempuan = html.escape(s["pengantin_perempuan"] or "[Nama Pengantin Perempuan]")
    bapa_p = html.escape(s["bapa_perempuan"] or "[Nama Bapa]")
    mas = f"RM{float(s['mas_kahwin']):,.2f}".replace(".00", "") if s["mas_kahwin"] else "RM[jumlah]"

    st.warning("Ini contoh lafaz yang lazim digunakan. **Ikut lafaz sebenar yang diajar oleh jurunikah / wali hakim** "
               "anda pada hari akad, kerana susunan ayat mungkin berbeza (cth. jika wali berwakil).")
    st.subheader("Ijab (oleh wali / jurunikah)")
    st.markdown(f"<div class='ntj-card' style='font-size:1.2rem'>“{lelaki} bin {bapa_l}, "
                f"aku nikahkan dikau dengan anakku <b>{perempuan} binti {bapa_p}</b> "
                f"dengan mas kahwinnya <b>{mas} tunai</b>.”</div>", unsafe_allow_html=True)
    st.subheader("Qabul (oleh pengantin lelaki)")
    st.caption("Dilafazkan segera selepas ijab, tanpa jeda yang panjang.")
    st.markdown(f"<div class='ntj-card' style='font-size:1.35rem'>“Aku terima nikahnya <b>{perempuan} binti "
                f"{bapa_p}</b> dengan mas kahwinnya <b>{mas} tunai</b>.”</div>", unsafe_allow_html=True)

    with st.expander("Rukun nikah (mazhab Syafi'i)"):
        st.markdown("1. Pengantin lelaki\n2. Pengantin perempuan\n3. Wali\n4. Dua orang saksi lelaki\n5. Ijab dan qabul (sighah)")

    st.subheader("Doa untuk pengantin")
    doa_card()

    st.subheader("🎙️ Latihan lafaz qabul")
    if st.toggle("Mod latihan (tulisan besar, untuk dihafal)"):
        st.markdown(f"<div style='text-align:center;font-size:clamp(1.6rem,6vw,2.6rem);font-weight:700;"
                    f"color:#0B4F3A;line-height:1.4;padding:20px 0'>Aku terima nikahnya {perempuan} binti "
                    f"{bapa_p} dengan mas kahwinnya {mas} tunai.</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ navigation
PAGE_DEFS = [
    ("home", "Utama", "🏠", page_dashboard),
    ("majlis", "Maklumat Majlis", "💍", page_settings),
    ("checklist", "Senarai Semak", "✅", page_checklist),
    ("bajet", "Bajet", "💰", page_budget),
    ("tetamu", "Tetamu & RSVP", "👥", page_guests),
    ("vendor", "Vendor", "🏪", page_vendors),
    ("hantaran", "Hantaran", "🎁", page_hantaran),
    ("aturcara", "Aturcara", "📋", page_aturcara),
    ("dokumen", "Dokumen Nikah", "📄", page_documents),
    ("kad", "Kad Jemputan", "💌", page_invitation),
    ("lafaz", "Lafaz & Doa", "🤲", page_lafaz),
]


def _wrap(fn):
    def run():
        show_flash()
        fn(db.get_settings())
    return run


PAGE_OBJ = {slug: st.Page(_wrap(fn), title=title, icon=icon, url_path=slug, default=(slug == "home"))
            for slug, title, icon, fn in PAGE_DEFS}

if "compact" not in st.session_state:
    st.session_state["compact"] = is_phone()

pg = st.navigation(list(PAGE_OBJ.values()))
with st.sidebar:
    st.divider()
    st.markdown("<div style='text-align:center;font-size:1.8rem'>🕌</div>"
                "<h3 style='text-align:center;margin:0;color:#F5D77A !important'>Nikah To Jannah</h3>"
                f"<p style='text-align:center'>{html.escape(nama_pasangan(db.get_settings()))}</p>",
                unsafe_allow_html=True)
    st.toggle("📱 Paparan telefon", key="compact",
              help="Kad & butang besar untuk telefon. Matikan untuk paparan jadual (desktop).")
    st.caption("☁️ Data disimpan dalam talian" if db.is_online() else "💻 Data disimpan dalam data/wedding.db")
pg.run()
