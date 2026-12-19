"""Nikah To Jannah — Perancang Perkahwinan Muslim Malaysia.

Run with:  streamlit run app.py

* Guests (anyone with the link / QR code) see only the reception details and the RSVP form.
* The couple log in with the admin password (Streamlit secret `admin_password`) to see everything.
* Two layouts: phone (cards, tick boxes) and desktop (spreadsheet tables).
* Bahasa Melayu / English, light / dark (follows the phone, or ⋮ → Settings).
"""
from __future__ import annotations

import hashlib
import hmac
import html
import io
import json
import os
import re
import uuid
from datetime import date, datetime
from urllib.parse import quote, urlsplit, urlunsplit

import pandas as pd
import segno
import streamlit as st

import db
import storage
import templates as T
from i18n import L, col, en, lang, val

st.set_page_config(page_title="Nikah To Jannah", page_icon="🕌", layout="wide",
                   initial_sidebar_state="auto")
db.init_db()

HARI = {"bm": ["Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Sabtu", "Ahad"],
        "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]}
BULAN = {"bm": ["Januari", "Februari", "Mac", "April", "Mei", "Jun", "Julai", "Ogos",
                "September", "Oktober", "November", "Disember"],
         "en": ["January", "February", "March", "April", "May", "June", "July", "August",
                "September", "October", "November", "December"]}
RSVP_ICON = {"Hadir": "✅", "Tidak Hadir": "❌", "Mungkin": "🤔"}
VENDOR_ICON = {"Mencari": "🔍", "Dihubungi": "📞", "Ditempah": "📌", "Selesai": "✅"}
BUDGET_CATS = ["Nikah", "Hantaran", "Majlis", "Pengantin", "Media", "Jemputan", "Lain-lain"]


# ------------------------------------------------------------------ access
def _admin_password() -> str | None:
    return db._secret("admin_password") or os.environ.get("ADMIN_PASSWORD")


def _token(pw: str) -> str:
    return hmac.new(pw.encode(), b"nikah-to-jannah-admin", hashlib.sha256).hexdigest()[:24]


def is_admin() -> bool:
    pw = _admin_password()
    if not pw:
        # No password set: open on your own PC, locked when online
        return not db.is_online()
    if not st.session_state.get("admin") and hmac.compare_digest(str(st.query_params.get("k", "")), _token(pw)):
        st.session_state["admin"] = True
        st.session_state["_remember"] = True
    if st.session_state.get("admin"):
        # Page changes drop unbound query params: put the remember-key back so reloads stay logged in
        if st.session_state.get("_remember") and st.query_params.get("k") != _token(pw):
            st.query_params["k"] = _token(pw)
        return True
    return False


def login_box() -> None:
    pw = _admin_password()
    with st.expander(L("🔐 Log masuk pemilik", "🔐 Owner login")):
        if not pw:
            st.caption(L("Kata laluan admin belum ditetapkan dalam Secrets.",
                         "Admin password is not set in Secrets yet."))
            return
        if st.session_state.get("_fails", 0) >= 5:
            st.error(L("Terlalu banyak cubaan. Muat semula halaman dan cuba lagi.",
                       "Too many attempts. Reload the page and try again."))
            return
        with st.form("login", border=False):
            entered = st.text_input(L("Kata laluan", "Password"), type="password")
            remember = st.checkbox(L("Ingat peranti ini", "Remember this device"), value=True,
                                   help=L("Simpan kunci dalam pautan. Tambah ke skrin utama selepas log masuk. "
                                          "Jangan kongsi pautan itu.",
                                          "Keeps a key in the link. Add to home screen after logging in. "
                                          "Don't share that link."))
            ok = st.form_submit_button(L("Log masuk", "Log in"), width="stretch")
        if ok:
            if hmac.compare_digest(entered.encode(), pw.encode()):
                st.session_state["admin"] = True
                st.session_state.pop("_fails", None)
                st.session_state["_owner"] = True  # after logging out, stay on the owner view (login box)
                if remember:
                    st.session_state["_remember"] = True
                    st.query_params["k"] = _token(pw)
                st.rerun()
            else:
                st.session_state["_fails"] = st.session_state.get("_fails", 0) + 1
                st.error(L("Kata laluan salah.", "Wrong password."))


def logout() -> None:
    st.session_state.pop("admin", None)
    st.session_state.pop("_remember", None)
    st.query_params.pop("k", None)
    st.session_state["_owner"] = True  # stay on the owner view (login box), not the guest view


# ------------------------------------------------------------------ styling
def inject_css() -> None:
    # Rose & blush design. Both palettes go to the browser; CSS light-dark() picks one from the colour scheme
    # Streamlit sets on .stApp, so the colours follow a theme change at once (no reload needed).
    LIGHT = {"card": "#FFFFFF", "border": "#F0D5D1", "muted": "#6E5559", "value": "#8E3B4A",
             "sub": "#9C4A55", "head": "#7A2F3D", "link": "#8E3B4A", "linkbg": "#FFFFFF", "accent": "#C98B86",
             "bn_bg": "#F3D9D6", "bn_text": "#6E2F3A", "bn_soft": "#9C4A55"}
    DARK = {"card": "#2A1B1F", "border": "#4A2F36", "muted": "#C9B4B7", "value": "#F4B6C0",
            "sub": "#E8A3AE", "head": "#F6C9D0", "link": "#F0A8B5", "linkbg": "#2A1B1F", "accent": "#C98B86",
            "bn_bg": "#4A2630", "bn_text": "#FBE3E6", "bn_soft": "#F4B6C0"}
    now = DARK if st.context.theme.type == "dark" else LIGHT   # for browsers without light-dark()
    fallback = " ".join(f"--ntj-{k}:{v};" for k, v in now.items())
    both = " ".join(f"--ntj-{k}:light-dark({LIGHT[k]}, {DARK[k]});" for k in LIGHT)
    p = {k: f"var(--ntj-{k})" for k in LIGHT}
    p["bn_star"] = "%23D99AA3"   # inside an SVG data URI (can't use a CSS variable); shown at 18% opacity
    st.html(f"""<style>
    @import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Cormorant+Garamond:wght@500;700&display=swap');
    .stApp {{ {fallback} }}
    @supports (color: light-dark(#000, #fff)) {{ .stApp {{ {both} }} }}
    h1, h2, h3 {{ font-family: 'Cormorant Garamond', Georgia, serif !important; color: {p['head']}; }}
    .ntj-banner {{
        background: {p['bn_bg']};
        border: 1.5px solid {p['accent']}; border-radius: 18px; padding: 22px 28px; color: {p['bn_text']};
        text-align: center; margin-bottom: 14px; position: relative; overflow: hidden;
    }}
    .ntj-banner::before {{
        content: ""; position: absolute; inset: 0; opacity: .18;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='60' height='60' viewBox='0 0 60 60'%3E%3Cpath fill='{p['bn_star']}' d='M30 0l8.8 21.2L60 30l-21.2 8.8L30 60l-8.8-21.2L0 30l21.2-8.8z'/%3E%3C/svg%3E");
    }}
    .ntj-banner > div {{ position: relative; }}
    .ntj-banner .arab {{ font-family: 'Amiri', serif; font-size: 1.7rem; color: {p['bn_soft']}; }}
    .ntj-banner .names {{ font-family: 'Cormorant Garamond', serif; font-size: 2.4rem; font-weight: 700; line-height: 1.2; }}
    .ntj-banner .sub {{ letter-spacing: .25em; text-transform: uppercase; font-size: .8rem; color: {p['bn_soft']}; }}
    .ntj-stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin: 6px 0 14px; }}
    .ntj-stat {{ background: {p['card']}; border: 1px solid {p['border']}; border-radius: 12px; padding: 10px 14px; min-width: 0; }}
    .ntj-stat .l {{ font-size: .8rem; color: {p['muted']}; }}
    .ntj-stat .v {{ font-size: clamp(1.15rem, 2.4vw, 1.7rem); font-weight: 700; color: {p['value']}; overflow-wrap: anywhere; line-height: 1.25; }}
    .ntj-stat .s {{ font-size: .75rem; color: {p['sub']}; }}
    .ntj-card {{ background: {p['card']}; border: 1px solid {p['border']}; border-left: 5px solid {p['accent']};
                 border-radius: 12px; padding: 12px 16px; margin-bottom: 10px; }}
    .ntj-arab {{ font-family: 'Amiri', serif; font-size: 1.8rem; direction: rtl; text-align: center; color: {p['value']}; line-height: 1.8; }}
    .ntj-links {{ display: flex; gap: 8px; flex-wrap: wrap; margin: 2px 0 10px; }}
    .ntj-links a {{ flex: 1 1 120px; text-align: center; text-decoration: none !important; padding: 9px 12px;
                    border-radius: 10px; font-weight: 600; border: 1px solid {p['link']}; color: {p['link']} !important; background: {p['linkbg']}; }}
    .ntj-links a.wa {{ background: #25D366; border-color: #25D366; color: #fff !important; }}
    .ntj-tl {{ border-left: 3px solid {p['accent']}; margin-left: 6px; padding-left: 14px; }}
    .ntj-tl div {{ margin-bottom: 10px; }}
    .ntj-tl b {{ color: {p['link']}; display: inline-block; min-width: 56px; }}
    @media (max-width: 640px) {{
        h1 {{ font-size: 1.7rem !important; }} h2 {{ font-size: 1.45rem !important; }} h3 {{ font-size: 1.2rem !important; }}
        .ntj-banner {{ padding: 14px 12px; border-radius: 14px; }}
        .ntj-banner .arab {{ font-size: 1.3rem; }}
        .ntj-banner .names {{ font-size: 1.75rem; }}
        .ntj-stats {{ gap: 8px; grid-template-columns: repeat(2, minmax(0, 1fr)); }}
        .ntj-stat {{ padding: 8px 10px; }}
        .ntj-arab {{ font-size: 1.4rem; }}
    }}
    </style>""")


# ------------------------------------------------------------------ helpers
def rm(x: float) -> str:
    return f"RM {x:,.2f}"


def rm0(x: float) -> str:
    return f"RM{x:,.0f}"


def to_date(v) -> date | None:
    if v is None or v == "" or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return datetime.fromisoformat(str(v)).date()
    except ValueError:
        return None


def fmt_d(v) -> str:
    d = to_date(v)
    return d.strftime("%d/%m/%Y") if d else ""


def tarikh_penuh(d: date | None) -> str:
    if not d:
        return L("(tarikh belum ditetapkan)", "(date not set)")
    return f"{HARI[lang()][d.weekday()]}, {d.day} {BULAN[lang()][d.month - 1]} {d.year}"


def first_name(name: str | None, fallback: str) -> str:
    parts = (name or "").split()
    return parts[0] if parts else fallback


def nama_pasangan(s: dict) -> str:
    return (f"{first_name(s['pengantin_lelaki'], L('Pengantin Lelaki', 'Groom'))} & "
            f"{first_name(s['pengantin_perempuan'], L('Pengantin Perempuan', 'Bride'))}")


def num(v, default: float = 0.0) -> float:
    try:
        return float(v) if v not in (None, "") else default
    except (TypeError, ValueError):
        return default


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
    st.markdown(f"<div class='ntj-links'><a href='tel:+{n}'>📞 {L('Telefon', 'Call')}</a>"
                f"<a class='wa' href='{html.escape(wa)}' target='_blank'>💬 WhatsApp</a></div>",
                unsafe_allow_html=True)


def safe_url(u) -> str:
    u = str(u or "").strip()
    if not u:
        return ""
    if not re.match(r"^https?://", u, re.I):
        u = "https://" + u
    return u


def link_button(label: str, url, key: str | None = None) -> None:
    u = safe_url(url)
    if u:
        st.link_button(label, u, icon=":material/open_in_new:", width="stretch", key=key)


def app_url(s: dict) -> str:
    return safe_url(s.get("app_url")) or "https://nikahtojannah.streamlit.app"


def theme_url(mode: str) -> str:
    """This page's address with the embed theme forced to light or dark (embed mode hides ⋮ → Settings)."""
    parts = urlsplit(st.context.url or "/")
    path = parts.path or "/"
    # Community Cloud runs the app in a frame at /~/+/ inside its wrapper page. Reload only that frame,
    # or the wrapper would load inside itself (two "Built with Streamlit" bars).
    if (parts.hostname or "").endswith(".streamlit.app") and not path.startswith("/~/+"):
        path = "/~/+" + path
    query = [(k, v) for k, v in st.query_params.items() if k not in ("embed", "embed_options")]
    query += [("embed", "true"), ("embed_options", f"{mode}_theme")]
    return path + "?" + "&".join(f"{quote(k)}={quote(v)}" for k, v in query)


# Fixed scripts, no user input. On Community Cloud's embed link: hide only the "Fullscreen" link in Cloud's
# bottom bar (it opens the plain link, which shows Fork / GitHub / menu), and colour that bar to match the
# app's light/dark theme. The "Built with Streamlit" branding stays visible. The code runs in Cloud's own
# page (so it survives the app frame reloading) and checks the theme often enough to follow a switch.
# Unofficial: if Streamlit changes its page, this stops matching and the bar returns to normal.
_CLOUD_BAR_JS = r"""(function () {
  if (window.__ntjBar) return; window.__ntjBar = true;
  var css = document.createElement("style"); document.head.appendChild(css);
  var last = null;
  function theme() {
    try {
      var f = document.querySelector('iframe[src*="/~/+/"]');
      var app = f && f.contentDocument && f.contentDocument.querySelector(".stApp");
      return app ? getComputedStyle(app).colorScheme : null;
    } catch (e) { return null; }
  }
  function tick() {
    document.querySelectorAll('a[href*="utm_medium=oembed"]').forEach(function (a) {
      if (!/fullscreen/i.test(a.textContent || "")) return;
      a.style.display = "none";
      var bar = a;
      while (bar && bar !== document.body && getComputedStyle(bar).backgroundColor === "rgba(0, 0, 0, 0)") bar = bar.parentElement;
      if (bar && bar !== document.body) bar.classList.add("ntj-bar");
    });
    var t = theme();
    if (t && t !== last) {
      last = t;
      var dark = t.indexOf("dark") >= 0;
      css.textContent = ".ntj-bar{background:" + (dark ? "#2A1B1F" : "#F8E6E2") + " !important;" +
        "border-top:1px solid " + (dark ? "#4A2F36" : "#F0D5D1") + " !important}" +
        ".ntj-bar,.ntj-bar *{color:" + (dark ? "#F3E6E6" : "#3A2328") + " !important}";
    }
  }
  tick(); setInterval(tick, 700);
})();"""


def inject_cloud_bar():
    """Runs first thing in each run, so Cloud's bottom bar is restyled as early as possible (see _CLOUD_BAR_JS)."""
    st.html("<script>(function () { if (!/[?&]embed=true(&|$)/.test(location.search)) return;"
            " try { var w = window.parent; if (!w || w === window || w.__ntjBar) return;"
            " var s = w.document.createElement('script'); s.textContent = " + json.dumps(_CLOUD_BAR_JS) + ";"
            " w.document.head.appendChild(s); } catch (e) {} })();</script>", unsafe_allow_javascript=True)


def theme_controls():
    """Sidebar theme controls. On the embed (guest) link Streamlit hides its ⋮ → Settings theme menu, so show a
    Light / Dark switch there and restyle Cloud's bottom bar; otherwise show a short note. The browser decides
    which (from its own address): st.context.is_embedded isn't always sent on the first run on Community Cloud."""
    def link(mode, label):
        return (f'<a class="ntj-m-{mode}" href="{html.escape(theme_url(mode))}" style="flex:1;text-align:center;'
                f'padding:.35rem .5rem;border-radius:999px;color:inherit;text-decoration:none">{label}</a>')
    st.html(
        '<div class="ntj-theme">'
        '<div class="ntj-switch" role="group" aria-label="' + L("Mod paparan", "Display mode") + '" style="display:none;'
        'gap:.4rem;padding:.2rem;border:1px solid rgba(255,255,255,.35);border-radius:999px;font-size:.9rem">'
        + link("light", L("☀️ Cerah", "☀️ Light")) + link("dark", L("🌙 Gelap", "🌙 Dark")) + '</div>'
        '<div class="ntj-note" style="font-size:.85rem;opacity:.75">'
        + L("🌗 Mod gelap: ikut tetapan telefon, atau ⋮ → Settings.", "🌗 Dark mode: follows your phone, or ⋮ → Settings.")
        + '</div></div>'
        "<script>(function () {"
        " var emb = /[?&]embed=true(&|$)/.test(location.search);"
        " function paint() {"
        "  var app = document.querySelector('.stApp');"
        "  var dark = !!app && getComputedStyle(app).colorScheme.indexOf('dark') >= 0;"
        "  document.querySelectorAll('.ntj-theme').forEach(function (t) {"
        "   t.querySelector('.ntj-switch').style.display = emb ? 'flex' : 'none';"
        "   t.querySelector('.ntj-note').style.display = emb ? 'none' : 'block';"
        "   document.querySelectorAll('.st-key-ntj-login').forEach(function (e) { e.style.display = emb ? 'none' : ''; });"
        "   [['light', !dark], ['dark', dark]].forEach(function (m) {"
        "    var a = t.querySelector('.ntj-m-' + m[0]); if (!a) return;"
        "    a.style.background = m[1] ? 'rgba(255,255,255,.22)' : 'transparent';"
        "    a.style.fontWeight = m[1] ? '700' : '400'; a.style.opacity = m[1] ? '1' : '.8'; });"
        "  });"
        " }"
        " paint(); if (!window.__ntjPaint) window.__ntjPaint = setInterval(paint, 1000);"
        "})();</script>",
        unsafe_allow_javascript=True)


def owner_view() -> bool:
    """True on the owner link (?owner=1): it shows the login box instead of sending visitors to the guest view.
    Page changes drop unbound query params, so the flag is kept in the session and put back in the address."""
    if st.query_params.get("owner") == "1":
        st.session_state["_owner"] = True
    if st.session_state.get("_owner"):
        if st.query_params.get("owner") != "1":
            st.query_params["owner"] = "1"
        return True
    return False


def bounce_to_guest_view() -> None:
    """Visitors on the plain link (for example from Cloud's Fullscreen button) go to the guest (embed) link,
    which has no Cloud toolbar or login. Owners use ?owner=1 or their remembered link instead. The browser
    checks its own address: st.context.is_embedded isn't always sent on the first run on Community Cloud."""
    st.html("<script>(function () { if (/[?&]embed=true(&|$)/.test(location.search)) return;"
            " var q = new URLSearchParams(location.search);"
            " ['k', 'embed', 'embed_options'].forEach(function (k) { q.delete(k); });"
            " Array.from(q.keys()).forEach(function (k) { if (k.indexOf('utm_') === 0) q.delete(k); });"
            " q.set('embed', 'true');"
            " var path = location.pathname.replace(/^\\/~\\/\\+/, '') || '/';"
            " var url = path + '?' + q.toString();"
            # Cloud's frame may not navigate the top page itself (sandbox), so the wrapper page runs the redirect
            " var w = window.parent;"
            " if (w && w !== window) { try { var s = w.document.createElement('script');"
            "  s.textContent = 'location.replace(' + JSON.stringify(url) + ')'; w.document.head.appendChild(s); return; }"
            "  catch (e) {} }"
            " location.replace(url); })();</script>",
            unsafe_allow_javascript=True)


def guest_url(s: dict) -> str:
    """Link handed to guests (QR, WhatsApp). On Streamlit Community Cloud, ?embed=true hides the
    Cloud toolbar (Fork / Share / star / GitHub / ⋮ menu) so guests only see the invitation."""
    url = app_url(s)
    parts = urlsplit(url)
    if (parts.hostname or "").endswith(".streamlit.app") and "embed=" not in parts.query:
        query = (parts.query + "&" if parts.query else "") + "embed=true"
        url = urlunsplit((parts.scheme, parts.netloc, parts.path or "/", query, parts.fragment))
    return url


def qr_png(url: str) -> bytes:
    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="png", scale=10, border=3, dark="#6E2F3A")
    return buf.getvalue()


def qr_svg(url: str) -> str:
    # omitsize -> viewBox, so the code scales down whole instead of being cropped when drawn smaller
    return segno.make(url, error="m").svg_inline(scale=4, border=3, dark="#6E2F3A", omitsize=True)


def map_block(address: str | None, link: str | None, key: str) -> None:
    """Embedded Google map of an address, plus Google Maps / Waze buttons."""
    address = (address or "").strip()
    if not address and not link:
        st.caption(L("Lokasi belum ditetapkan.", "Location not set yet."))
        return
    if address:
        st.iframe(f"https://maps.google.com/maps?q={quote(address)}&z=15&output=embed", height=300,
                  alt=L(f"Peta lokasi: {address}", f"Map of {address}"))
    gmaps = safe_url(link) or f"https://www.google.com/maps/search/?api=1&query={quote(address)}"
    waze = (safe_url(link) if link and "waze" in str(link).lower()
            else f"https://waze.com/ul?q={quote(address)}&navigate=yes")
    a, b = st.columns(2)
    a.link_button("Google Maps", gmaps, icon=":material/map:", width="stretch", key=f"{key}_gm")
    b.link_button("Waze", waze, icon=":material/navigation:", width="stretch", key=f"{key}_wz")


def wa_invite_text(s: dict, ucapan: str = "Assalamualaikum warahmatullahi wabarakatuh") -> str:
    tr = to_date(s["tarikh_resepsi"])
    tel = " / ".join(x for x in (s["telefon_1"], s["telefon_2"]) if x) or "-"
    if en():
        body = (f"With great pleasure we invite you and your family to the *Wedding Reception* of\n\n"
                f"*{s['pengantin_perempuan'] or 'Bride'}*\n&\n*{s['pengantin_lelaki'] or 'Groom'}*\n\n"
                f"📅 {tarikh_penuh(tr)}\n🕚 {s['masa_resepsi']}\n📍 {s['lokasi_resepsi'] or '-'}\n\n"
                f"Your presence and prayers mean a lot to us.\nRSVP: {guest_url(s)}\n📞 {tel}\n{s['hashtag']}")
    else:
        body = (f"Dengan segala hormatnya kami menjemput Tuan/Puan sekeluarga ke *Majlis Perkahwinan*\n\n"
                f"*{s['pengantin_perempuan'] or 'Pengantin Perempuan'}*\n&\n*{s['pengantin_lelaki'] or 'Pengantin Lelaki'}*\n\n"
                f"📅 {tarikh_penuh(tr)}\n🕚 {s['masa_resepsi']}\n📍 {s['lokasi_resepsi'] or '-'}\n\n"
                f"Kehadiran dan doa restu Tuan/Puan amat kami hargai.\nRSVP: {guest_url(s)}\n📞 {tel}\n{s['hashtag']}")
    return f"{T.BASMALAH}\n\n{ucapan}\n\n{body}"


def row_key(name: str, idx, row: pd.Series) -> str:
    """Widget key that changes whenever the row's data changes (avoids stale widget state)."""
    return f"{name}_{idx}_{abs(hash(tuple(str(v) for v in row.values))) % 10**8}"


def _set_cell(name: str, idx, column: str, key: str) -> None:
    v = st.session_state.get(key)
    if v is not None:
        db.update_row(name, idx, {column: v})


def _field(c, column: str, spec, v):
    kind = spec if isinstance(spec, str) else spec[0]
    label = col(column)
    if kind == "text":
        return c.text_input(label, v or "")
    if kind == "link":
        return c.text_input(label, v or "", placeholder="https://…")
    if kind == "area":
        return c.text_area(label, v or "", height=68)
    if kind == "num":
        return c.number_input(label, min_value=0.0, value=num(v), step=50.0)
    if kind == "int":
        return c.number_input(label, min_value=0, value=int(num(v)), step=1)
    if kind == "date":
        return c.date_input(label, to_date(v), format="DD/MM/YYYY")
    if kind == "bool":
        return c.checkbox(label, bool(v))
    if kind == "select":
        opts = spec[1]
        return c.selectbox(label, opts, index=opts.index(v) if v in opts else 0, format_func=val)
    raise ValueError(kind)


def field_grid(fields: dict, values) -> dict:
    """Two fields per row on desktop; rows stack in reading order on phones."""
    items, vals = list(fields.items()), {}
    for i in range(0, len(items), 2):
        cols = st.columns(2)
        for c, (column, spec) in zip(cols, items[i:i + 2]):
            vals[column] = _field(c, column, spec, values.get(column))
    return vals


def row_form(name: str, idx, row: pd.Series, fields: dict) -> None:
    """Small edit form for one record, with Save and (confirmed) Delete."""
    key = row_key(name, idx, row)
    if "Pautan" in row.index and row.get("Pautan"):
        link_button(L("Buka pautan rujukan", "Open reference link"), row["Pautan"], key=f"lnk_{key}")
    if st.session_state.get("_del") == (name, idx):
        st.warning(L("Padam rekod ini?", "Delete this record?"))
        a, b = st.columns(2)
        if a.button(L("Ya, padam", "Yes, delete"), key=f"y_{key}", type="primary", width="stretch"):
            db.delete_row(name, idx)
            st.session_state.pop("_del", None)
            flash(L("Rekod dipadam", "Record deleted"))
            st.rerun()
        if b.button(L("Batal", "Cancel"), key=f"n_{key}", width="stretch"):
            st.session_state.pop("_del", None)
            st.rerun()
        return
    with st.form(f"f_{key}", border=False):
        vals = field_grid(fields, row)
        a, b = st.columns(2)
        save = a.form_submit_button(L("💾 Simpan", "💾 Save"), type="primary", width="stretch")
        dele = b.form_submit_button(L("🗑️ Padam", "🗑️ Delete"), width="stretch")
    if save:
        db.update_row(name, idx, vals)
        flash(L("Disimpan", "Saved"))
        st.rerun()
    if dele:
        st.session_state["_del"] = (name, idx)
        st.rerun()


def add_form(name: str, fields: dict, title: str, defaults: dict | None = None, expanded: bool = False,
             required: str | None = None) -> None:
    with st.expander(title, expanded=expanded):
        with st.form(f"add_{name}", clear_on_submit=True, border=False):
            vals = field_grid(fields, defaults or {})
            if st.form_submit_button(L("➕ Tambah", "➕ Add"), type="primary", width="stretch"):
                if required and not str(vals.get(required) or "").strip():
                    st.error(L(f"Sila isi {col(required)}.", f"Please fill in {col(required)}."))
                else:
                    db.append_row(name, {**(defaults or {}), **vals})
                    flash(L("Ditambah", "Added"))
                    st.rerun()


def table_editor(name: str, column_config: dict, key: str, df: pd.DataFrame | None = None,
                 merge_with: pd.DataFrame | None = None, allow_reset: bool = True) -> pd.DataFrame:
    """Spreadsheet-style editor with Save and Reset buttons.

    Columns are shown in the chosen language. If ``merge_with`` is given, ``df`` is a
    filtered subset of it; saving puts the edited subset back into the full table.
    """
    if df is None:
        df = db.load(name)
    if "Pautan" in df.columns and "Pautan" not in column_config:
        column_config = {**column_config, "Pautan": st.column_config.LinkColumn(
            display_text=L("Buka", "Open"), validate=r"^https?://.*", width="small")}
    labels = {c: col(c) for c in df.columns}
    back = {v: k for k, v in labels.items()}
    key = f"{key}_{lang()}"
    edited = st.data_editor(df.rename(columns=labels), num_rows="dynamic", hide_index=True, key=key,
                            column_config={labels.get(k, k): v for k, v in column_config.items()})
    edited = edited.rename(columns=back)
    c1, c2, _ = st.columns([1.3, 1.9, 3])
    if c1.button(L("💾 Simpan", "💾 Save"), key=f"{key}_save", type="primary"):
        if merge_with is not None:
            edited = pd.concat([merge_with.drop(index=df.index), edited], ignore_index=True)
        db.save(name, edited)
        st.session_state.pop(key, None)
        flash(L("Perubahan disimpan", "Changes saved"))
        st.rerun()
    if allow_reset:
        with c2.popover(L("↺ Set semula templat", "↺ Reset to template")):
            st.write(L("Padam semua data dalam jadual ini dan kembali ke templat asal?",
                       "Delete all data in this table and go back to the original template?"))
            if st.button(L("Ya, set semula", "Yes, reset"), key=f"{key}_reset"):
                db.reset(name)
                st.session_state.pop(key, None)
                flash(L("Jadual diset semula", "Table reset"))
                st.rerun()
    st.caption(L("Klik sel untuk ubah · tambah baris di bawah jadual · tekan **Simpan** selepas mengubah.",
                 "Click a cell to edit · add rows at the bottom · press **Save** after changes."))
    return edited


def sel_col(options: list, **kw):
    return st.column_config.SelectboxColumn(options=options, format_func=val, **kw)


def doa_card() -> None:
    makna = ("May Allah bless you, shower His blessings upon you, and unite you both in goodness. "
             "(Abu Dawud & at-Tirmidhi)") if en() else T.DOA_PENGANTIN_MAKNA
    st.markdown(f"<div class='ntj-card'><div class='ntj-arab'>{T.DOA_PENGANTIN_AR}</div>"
                f"<p><i>{T.DOA_PENGANTIN_RUMI}</i></p><small>{makna}</small></div>",
                unsafe_allow_html=True)


def banner(s: dict) -> None:
    st.markdown(
        f"""<div class="ntj-banner">
            <div class="arab">{T.BASMALAH}</div>
            <div class="sub">Walimatulurus</div>
            <div class="names">{html.escape(nama_pasangan(s))}</div>
            <div class="sub">{html.escape(s.get('hashtag') or '')}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def countdown(d: date | None) -> str:
    if not d:
        return "—"
    delta = (d - date.today()).days
    if delta > 0:
        return L(f"{delta} hari lagi", f"{delta} days to go")
    return L("Hari ini! 🎉", "Today! 🎉") if delta == 0 else L("Selesai", "Done")


def timeline(df: pd.DataFrame) -> None:
    rows = "".join(f"<div><b>{html.escape(str(r.Masa or ''))}</b> {html.escape(str(r.Acara or ''))}"
                   + (f"<br><small>👤 {html.escape(str(r.PIC))}</small>" if r.PIC else "") + "</div>"
                   for r in df.itertuples())
    st.markdown(f"<div class='ntj-tl'>{rows}</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ guest pages
def page_guest_majlis(s: dict) -> None:
    banner(s)
    tr = to_date(s["tarikh_resepsi"])
    st.markdown(f"<p style='text-align:center'>{L('Dengan penuh kesyukuran, kami menjemput anda ke majlis perkahwinan',
                'With gratitude, we invite you to the wedding reception of')}<br><b>"
                f"{html.escape(s['pengantin_perempuan'] or L('Pengantin Perempuan', 'Bride'))} &amp; "
                f"{html.escape(s['pengantin_lelaki'] or L('Pengantin Lelaki', 'Groom'))}</b></p>",
                unsafe_allow_html=True)
    stat_grid([(L("Tarikh", "Date"), tarikh_penuh(tr) if tr else "—", countdown(tr) if tr else ""),
               (L("Masa", "Time"), s["masa_resepsi"] or "—")])
    st.subheader(L("📍 Lokasi", "📍 Venue"))
    if s["lokasi_resepsi"]:
        st.markdown(f"<div class='ntj-card'>{html.escape(s['lokasi_resepsi']).replace(chr(10), '<br>')}</div>",
                    unsafe_allow_html=True)
    map_block(s["lokasi_resepsi"], s["pautan_resepsi"], "g_resepsi")

    st.page_link(PAGE_OBJ["rsvp"], label=L("Sahkan kehadiran (RSVP) →", "Confirm attendance (RSVP) →"))
    ac = db.load("aturcara_resepsi")
    if not ac.empty:
        st.subheader(L("📋 Aturcara", "📋 Programme"))
        timeline(ac)
    st.subheader(L("🤲 Doa untuk pengantin", "🤲 Prayer for the couple"))
    doa_card()
    tel = [x for x in (s["telefon_1"], s["telefon_2"]) if x]
    if tel:
        st.subheader(L("📞 Hubungi", "📞 Contact"))
        for t in tel:
            contact_links(t)


def page_guest_rsvp(s: dict) -> None:
    st.header(L("✉️ RSVP", "✉️ RSVP"))
    tr = to_date(s["tarikh_resepsi"])
    st.caption(f"{nama_pasangan(s)} · {tarikh_penuh(tr)} · {s['masa_resepsi']}")
    if st.session_state.get("_rsvp_done"):
        st.success(L("Terima kasih! Jawapan anda telah diterima. 🤲", "Thank you! Your reply has been received. 🤲"))
        if st.button(L("Hantar jawapan lain", "Send another reply")):
            st.session_state.pop("_rsvp_done")
            st.rerun()
        return
    with st.form("rsvp_form"):
        nama = st.text_input(L("Nama", "Name") + " *", max_chars=80)
        tel = st.text_input(L("No. telefon", "Phone number"), max_chars=20)
        hadir = st.segmented_control(L("Kehadiran", "Attendance") + " *", T.KEHADIRAN, default="Hadir",
                                     format_func=val, width="stretch")
        pax = st.number_input(L("Bilangan orang (termasuk anda)", "Number of people (including you)"),
                              1, 20, 1)
        ucapan = st.text_area(L("Ucapan / doa untuk pengantin (pilihan)", "Message / wishes for the couple (optional)"),
                              max_chars=500, height=90)
        sent = st.form_submit_button(L("Hantar", "Send"), type="primary", width="stretch")
    if sent:
        if not nama.strip() or not hadir:
            st.error(L("Sila isi nama dan kehadiran.", "Please fill in your name and attendance."))
            return
        db.insert_row("rsvp", {"ID": uuid.uuid4().hex, "Masa": datetime.now().isoformat(timespec="seconds"),
                               "Nama": nama.strip(), "Telefon": tel.strip(),
                               "Pax": int(pax) if hadir != "Tidak Hadir" else 0,
                               "Kehadiran": hadir, "Ucapan": ucapan.strip(), "Diproses": False})
        st.session_state["_rsvp_done"] = True
        st.rerun()


# ------------------------------------------------------------------ owner pages
def page_dashboard(s: dict) -> None:
    banner(s)
    tiles = []
    for label, key in [(L("Akad Nikah", "Solemnisation"), "tarikh_nikah"), (L("Resepsi", "Reception"), "tarikh_resepsi"),
                       (L("Bertandang", "Groom's reception"), "tarikh_bertandang")]:
        d = to_date(s.get(key))
        tiles.append((label, countdown(d), tarikh_penuh(d)) if d else
                     (label, "—", L("Tetapkan di Maklumat Majlis", "Set in Event Details")))
    stat_grid(tiles)

    checklist, budget, guests = db.load("checklist"), db.load("budget"), db.load("guests")
    vendors, docs, savings, rsvp = db.load("vendors"), db.load("documents"), db.load("savings"), db.load("rsvp")

    done, total = int(checklist["Siap"].sum()), len(checklist)
    bajet = num(s["bajet"])
    anggaran, sebenar = budget["Anggaran (RM)"].sum(), budget["Sebenar (RM)"].sum()
    hadir = guests.loc[guests["RSVP"] == "Hadir", "Pax"].sum()
    booked = vendors["Status"].isin(["Ditempah", "Selesai"]).sum()
    baru = int((~rsvp["Diproses"]).sum())
    stat_grid([
        (L("Senarai Semak", "Checklist"), f"{done}/{total}", L(f"{(done / total * 100 if total else 0):.0f}% siap",
                                                                 f"{(done / total * 100 if total else 0):.0f}% done")),
        (L("Anggaran kos", "Estimated cost"), rm0(anggaran), L(f"bajet {rm0(bajet)}", f"budget {rm0(bajet)}")),
        (L("Kos sebenar", "Actual cost"), rm0(sebenar), L(f"{rm0(bajet - sebenar)} baki bajet", f"{rm0(bajet - sebenar)} budget left")),
        (L("Simpanan", "Savings"), rm0(savings["Jumlah (RM)"].sum()), ""),
        (L("Tetamu hadir", "Guests attending"), f"{int(hadir)} pax",
         L(f"{baru} RSVP baru" if baru else f"{int(guests['Pax'].sum())} pax dijemput",
           f"{baru} new RSVPs" if baru else f"{int(guests['Pax'].sum())} pax invited")),
        (L("Vendor ditempah", "Vendors booked"), f"{booked}/{len(vendors)}", ""),
        (L("Dokumen nikah", "Nikah documents"), f"{(docs['Status'] == 'Siap').sum()}/{len(docs)}", L("siap", "done")),
    ])
    st.progress(done / total if total else 0.0, text=L("Kemajuan persiapan keseluruhan", "Overall progress"))
    if baru:
        st.info(L(f"📨 {baru} jawapan RSVP baru dari tetamu.", f"📨 {baru} new RSVP replies from guests."))
        st.page_link(PAGE_OBJ["tetamu"], label=L("Lihat di Tetamu & RSVP →", "See in Guests & RSVP →"))

    left, right = st.columns([3, 2])
    with left:
        st.subheader(L("Tugasan seterusnya", "Next tasks"))
        pending = checklist[~checklist["Siap"]].copy()
        pending["_fasa"] = pending["Fasa"].map({f: i for i, f in enumerate(T.FASA)})
        pending = pending.sort_values(["_fasa"]).head(5 if compact() else 8)
        if pending.empty:
            st.success(L("Semua tugasan selesai. Alhamdulillah! 🤲", "All tasks done. Alhamdulillah! 🤲"))
        for idx, r in pending.iterrows():
            k = f"dash_{row_key('checklist', idx, r)}"
            meta = " · ".join(x for x in (val(r["Fasa"]), val(r["Pihak"]), fmt_d(r["Tarikh Sasaran"])) if x)
            st.checkbox(f"{r['Tugasan']}  \n:gray[{meta}]", value=False, key=k,
                        on_change=_set_cell, args=("checklist", idx, "Siap", k))
        st.page_link(PAGE_OBJ["checklist"], label=L("Lihat semua tugasan →", "See all tasks →"))
    with right:
        st.subheader(L("Doa untuk pengantin", "Prayer for the couple"))
        doa_card()
        if not compact():
            st.subheader(L("Bajet ikut kategori", "Budget by category"))
            by_cat = budget.groupby("Kategori")[["Anggaran (RM)", "Sebenar (RM)"]].sum()
            st.bar_chart(by_cat.rename(index=val, columns=col), color=["#E8B4B8", "#8E3B4A"])


def page_settings(s: dict) -> None:
    st.header(L("💍 Maklumat Majlis", "💍 Event Details"))
    with st.form("settings"):
        st.subheader(L("Pengantin", "Bride & groom"))
        a, b = st.columns(2)
        v = {}
        v["pengantin_lelaki"] = a.text_input(L("Nama penuh pengantin lelaki", "Groom's full name"), s["pengantin_lelaki"])
        v["bapa_lelaki"] = a.text_input(L("Nama bapa pengantin lelaki (bin ...)", "Groom's father (bin ...)"), s["bapa_lelaki"])
        v["pengantin_perempuan"] = b.text_input(L("Nama penuh pengantin perempuan", "Bride's full name"), s["pengantin_perempuan"])
        v["bapa_perempuan"] = b.text_input(L("Nama bapa / wali pengantin perempuan (binti ...)", "Bride's father / wali (binti ...)"),
                                           s["bapa_perempuan"])
        v["ibu_perempuan"] = b.text_input(L("Nama ibu pengantin perempuan", "Bride's mother"), s["ibu_perempuan"])

        st.subheader(L("Akad Nikah", "Solemnisation (akad nikah)"))
        a, b, c = st.columns(3)
        v["tarikh_nikah"] = a.date_input(L("Tarikh", "Date"), to_date(s["tarikh_nikah"]), format="DD/MM/YYYY", key="tn")
        v["masa_nikah"] = b.text_input(L("Masa", "Time"), s["masa_nikah"])
        v["negeri"] = c.selectbox(L("Negeri (pendaftaran nikah)", "State (marriage registration)"), T.NEGERI,
                                  T.NEGERI.index(s["negeri"]) if s["negeri"] in T.NEGERI else 0)
        a, b = st.columns(2)
        v["lokasi_nikah"] = a.text_input(L("Lokasi akad nikah (masjid / rumah / dewan)", "Nikah venue (mosque / home / hall)"),
                                         s["lokasi_nikah"])
        v["pautan_nikah"] = b.text_input(L("Pautan lokasi nikah (Google Maps / Waze)", "Nikah venue link (Google Maps / Waze)"),
                                         s["pautan_nikah"], placeholder="https://maps.app.goo.gl/…")

        st.subheader(L("Resepsi & Bertandang", "Reception & groom's reception"))
        a, b = st.columns(2)
        v["tarikh_resepsi"] = a.date_input(L("Tarikh resepsi", "Reception date"), to_date(s["tarikh_resepsi"]),
                                           format="DD/MM/YYYY", key="tr")
        v["masa_resepsi"] = b.text_input(L("Masa resepsi", "Reception time"), s["masa_resepsi"])
        v["lokasi_resepsi"] = st.text_area(L("Alamat resepsi", "Reception address"), s["lokasi_resepsi"], height=80)
        v["pautan_resepsi"] = st.text_input(L("Pautan lokasi resepsi (Google Maps / Waze)", "Reception venue link (Google Maps / Waze)"),
                                            s["pautan_resepsi"], placeholder="https://maps.app.goo.gl/…")
        a, b = st.columns(2)
        v["tarikh_bertandang"] = a.date_input(L("Tarikh majlis bertandang", "Groom's reception date"),
                                              to_date(s["tarikh_bertandang"]), format="DD/MM/YYYY", key="tb")
        v["lokasi_bertandang"] = b.text_input(L("Lokasi bertandang", "Groom's reception venue"), s["lokasi_bertandang"])
        v["pautan_bertandang"] = st.text_input(L("Pautan lokasi bertandang", "Groom's reception venue link"),
                                               s["pautan_bertandang"], placeholder="https://…")

        st.subheader(L("Kewangan & Hubungan", "Money & contacts"))
        a, b, c = st.columns(3)
        v["bajet"] = a.number_input(L("Jumlah bajet (RM)", "Total budget (RM)"), 0.0, value=num(s["bajet"]), step=500.0)
        v["mas_kahwin"] = b.number_input(L("Mas kahwin (RM)", "Mas kahwin / mahr (RM)"), 0.0, value=num(s["mas_kahwin"]), step=10.0,
                                         help=L("Kadar minimum mas kahwin berbeza mengikut negeri. Semak dengan Pejabat Agama Islam negeri anda.",
                                                "The minimum mas kahwin differs by state. Check with your state religious office."))
        v["wang_hantaran"] = c.number_input(L("Wang hantaran (RM)", "Hantaran money (RM)"), 0.0, value=num(s["wang_hantaran"]), step=500.0)
        a, b = st.columns(2)
        v["pautan_mas_kahwin"] = a.text_input(L("Pautan rujukan mas kahwin", "Mas kahwin reference link"), s["pautan_mas_kahwin"],
                                              placeholder="https://…")
        v["pautan_hantaran"] = b.text_input(L("Pautan rujukan hantaran", "Hantaran reference link"), s["pautan_hantaran"],
                                            placeholder="https://…")
        a, b, c = st.columns(3)
        v["telefon_1"] = a.text_input(L("No. telefon untuk RSVP (1)", "RSVP phone (1)"), s["telefon_1"])
        v["telefon_2"] = b.text_input(L("No. telefon untuk RSVP (2)", "RSVP phone (2)"), s["telefon_2"])
        v["hashtag"] = c.text_input(L("Hashtag majlis", "Wedding hashtag"), s["hashtag"])
        v["app_url"] = st.text_input(L("Alamat app (untuk kod QR)", "App address (for the QR code)"), s["app_url"])

        if st.form_submit_button(L("💾 Simpan maklumat", "💾 Save details"), type="primary", width="stretch"):
            for k in ("tarikh_nikah", "tarikh_resepsi", "tarikh_bertandang"):
                v[k] = v[k].isoformat() if v[k] else None
            db.save_settings(v)
            flash(L("Maklumat majlis disimpan", "Event details saved"))
            st.rerun()

    st.subheader(L("🗺️ Peta lokasi", "🗺️ Venue maps"))
    tabs = st.tabs([L("Akad Nikah", "Nikah"), L("Resepsi", "Reception"), L("Bertandang", "Groom's reception")])
    for tab, (addr, link, k) in zip(tabs, [("lokasi_nikah", "pautan_nikah", "m_n"),
                                           ("lokasi_resepsi", "pautan_resepsi", "m_r"),
                                           ("lokasi_bertandang", "pautan_bertandang", "m_b")]):
        with tab:
            map_block(s[addr], s[link], k)


CHECKLIST_FIELDS = {"Tugasan": "text", "Fasa": ("select", T.FASA), "Pihak": ("select", T.PIHAK),
                    "Tarikh Sasaran": "date", "Catatan": "text", "Pautan": "link"}


def checklist_cfg():
    return {
        "Fasa": sel_col(T.FASA, required=True, width="small"),
        "Tugasan": st.column_config.TextColumn(width="large", required=True),
        "Pihak": sel_col(T.PIHAK, width="small"),
        "Tarikh Sasaran": st.column_config.DateColumn(format="DD/MM/YYYY"),
        "Siap": st.column_config.CheckboxColumn(width="small"),
    }


def page_checklist(s: dict) -> None:
    st.header(L("✅ Senarai Semak", "✅ Checklist"))
    full = db.load("checklist")
    done, total = int(full["Siap"].sum()), len(full)
    phases = [f for f in T.FASA if f in set(full["Fasa"])] + sorted(set(full["Fasa"].dropna()) - set(T.FASA))

    if compact():
        st.progress(done / total if total else 0.0, text=L(f"{done}/{total} tugasan siap", f"{done}/{total} tasks done"))
        first_open = next((f for f in phases if not full.loc[full["Fasa"] == f, "Siap"].all()), None)
        for fasa in phases:
            sub = full[full["Fasa"] == fasa]
            n_done = int(sub["Siap"].sum())
            icon = "✅" if n_done == len(sub) else "🕒"
            with st.expander(f"{icon} {val(fasa)} · {n_done}/{len(sub)}", expanded=(fasa == first_open), key=f"exp_ck_{fasa}"):
                for idx, r in sub.iterrows():
                    k = f"ck_{row_key('checklist', idx, r)}"
                    meta = " · ".join(x for x in (val(r["Pihak"]), fmt_d(r["Tarikh Sasaran"]), r["Catatan"]) if x)
                    st.checkbox(f"{r['Tugasan']}" + (f"  \n:gray[{meta}]" if meta else ""), value=bool(r["Siap"]),
                                key=k, on_change=_set_cell, args=("checklist", idx, "Siap", k))
                    if r["Pautan"]:
                        st.markdown(f"<small>🔗 <a href='{html.escape(safe_url(r['Pautan']))}' target='_blank'>"
                                    f"{L('pautan', 'link')}</a></small>", unsafe_allow_html=True)
        add_form("checklist", CHECKLIST_FIELDS, L("➕ Tambah tugasan", "➕ Add task"),
                 defaults={"Siap": False, "Pihak": "Bersama"}, required="Tugasan")
        with st.expander(L("✏️ Edit / padam tugasan (jadual)", "✏️ Edit / delete tasks (table)")):
            table_editor("checklist", checklist_cfg(), key="ed_checklist_m", df=full)
        return

    st.caption(L("Disusun mengikut adat Melayu & keperluan pendaftaran nikah di Malaysia. Tambah atau buang tugasan ikut keperluan anda.",
                 "Arranged by Malay custom and Malaysian marriage registration steps. Add or remove tasks as you need."))
    stat_grid([(val(f), f"{int(full.loc[full['Fasa'] == f, 'Siap'].sum())}/{int((full['Fasa'] == f).sum())}") for f in phases])
    a, b = st.columns(2)
    f_fasa = a.multiselect(L("Tapis fasa", "Filter phase"), T.FASA, format_func=val)
    f_pihak = b.multiselect(L("Tapis pihak", "Filter side"), T.PIHAK, format_func=val)
    view = full
    if f_fasa:
        view = view[view["Fasa"].isin(f_fasa)]
    if f_pihak:
        view = view[view["Pihak"].isin(f_pihak)]
    table_editor("checklist", checklist_cfg(), key=f"ed_checklist_{'-'.join(f_fasa)}_{'-'.join(f_pihak)}",
                 df=view, merge_with=full)


BUDGET_FIELDS = {"Perkara": "text", "Kategori": ("select", BUDGET_CATS), "Anggaran (RM)": "num",
                 "Sebenar (RM)": "num", "Dibayar (RM)": "num", "Pihak": ("select", T.PIHAK), "Catatan": "text",
                 "Pautan": "link"}


def page_budget(s: dict) -> None:
    st.header(L("💰 Bajet", "💰 Budget"))
    df = db.load("budget")
    total_budget = num(s["bajet"])
    anggaran, sebenar, dibayar = df["Anggaran (RM)"].sum(), df["Sebenar (RM)"].sum(), df["Dibayar (RM)"].sum()
    stat_grid([
        (L("Jumlah bajet", "Total budget"), rm0(total_budget)),
        (L("Anggaran", "Estimate"), rm0(anggaran), L(f"{rm0(total_budget - anggaran)} baki", f"{rm0(total_budget - anggaran)} left")),
        (L("Kos sebenar", "Actual cost"), rm0(sebenar)),
        (L("Sudah dibayar", "Paid"), rm0(dibayar), L(f"{rm0(max(sebenar - dibayar, 0))} tertunggak",
                                                      f"{rm0(max(sebenar - dibayar, 0))} outstanding")),
    ])
    if anggaran > total_budget:
        st.warning(L(f"Anggaran melebihi bajet sebanyak {rm(anggaran - total_budget)}. Majlis yang sederhana tetap berkat.",
                     f"The estimate is {rm(anggaran - total_budget)} over budget. A simple wedding is still blessed."))

    if compact():
        add_form("budget", BUDGET_FIELDS, L("➕ Tambah perkara", "➕ Add item"), defaults={"Pihak": "Bersama"}, required="Perkara")
        for kat in [k for k in BUDGET_CATS if k in set(df["Kategori"])] + sorted(set(df["Kategori"].dropna()) - set(BUDGET_CATS)):
            sub = df[df["Kategori"] == kat]
            st.markdown(f"**{val(kat)}** · {rm0(sub['Anggaran (RM)'].sum())}")
            for idx, r in sub.iterrows():
                actual = f" → {rm0(r['Sebenar (RM)'])}" if r["Sebenar (RM)"] else ""
                paid = " ✅" if r["Sebenar (RM)"] and r["Dibayar (RM)"] >= r["Sebenar (RM)"] else ""
                with st.expander(f"{r['Perkara']} · {rm0(r['Anggaran (RM)'])}{actual}{paid}", key=f"exp_b_{idx}"):
                    row_form("budget", idx, r, BUDGET_FIELDS)
    else:
        table_editor(
            "budget",
            {
                "Kategori": sel_col(BUDGET_CATS, required=True),
                "Perkara": st.column_config.TextColumn(width="medium", required=True),
                "Pihak": sel_col(T.PIHAK),
                "Anggaran (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0),
                "Sebenar (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0),
                "Dibayar (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0),
            },
            key="ed_budget", df=df,
        )
        st.subheader(L("Ikut pihak", "By side"))
        st.bar_chart(df.groupby("Pihak")[["Anggaran (RM)", "Sebenar (RM)"]].sum().rename(index=val, columns=col),
                     color=["#E8B4B8", "#8E3B4A"])
    st.page_link(PAGE_OBJ["simpanan"], label=L("Pelan simpanan bulanan →", "Monthly savings plan →"))
    st.page_link(PAGE_OBJ["resit"], label=L("Resit & invois →", "Receipts & invoices →"))


def months_between(a: date, b: date) -> int:
    return (b.year - a.year) * 12 + b.month - a.month


def page_savings(s: dict) -> None:
    st.header(L("🐷 Simpanan", "🐷 Savings"))
    df = db.load("savings")
    lelaki, perempuan = num(s["simpanan_lelaki"]), num(s["simpanan_perempuan"])
    today = date.today()
    target = to_date(s["tarikh_nikah"]) or to_date(s["tarikh_resepsi"])
    saved = df["Jumlah (RM)"].sum()
    by_side = df.groupby("Pihak")["Jumlah (RM)"].sum()
    budget = db.load("budget")
    need = max(budget["Anggaran (RM)"].sum(), budget["Sebenar (RM)"].sum())
    left_months = max(months_between(today, target), 0) if target and target > today else 0
    projected = saved + left_months * (lelaki + perempuan)
    stat_grid([
        (L("Jumlah disimpan", "Total saved"), rm0(saved)),
        (val("Lelaki"), rm0(by_side.get("Lelaki", 0)), L(f"{rm0(lelaki)}/bulan", f"{rm0(lelaki)}/month")),
        (val("Perempuan"), rm0(by_side.get("Perempuan", 0)), L(f"{rm0(perempuan)}/bulan", f"{rm0(perempuan)}/month")),
        (L("Unjuran pada hari majlis", "Projected by the wedding"), rm0(projected),
         L(f"{left_months} bulan lagi", f"{left_months} months left") if target else L("tetapkan tarikh nikah", "set the nikah date")),
        (L("Keperluan bajet", "Budget needed"), rm0(need),
         L(f"kurang {rm0(need - projected)}", f"short {rm0(need - projected)}") if projected < need else L("cukup ✓", "enough ✓")),
    ])

    with st.expander(L("⚙️ Jumlah tetap sebulan", "⚙️ Fixed monthly amounts"), expanded=df.empty):
        with st.form("plan", border=False):
            a, b = st.columns(2)
            nl = a.number_input(L("Lelaki (RM sebulan)", "Groom (RM per month)"), 0.0, value=lelaki, step=50.0)
            np_ = b.number_input(L("Perempuan (RM sebulan)", "Bride (RM per month)"), 0.0, value=perempuan, step=50.0)
            if st.form_submit_button(L("💾 Simpan pelan", "💾 Save plan"), type="primary", width="stretch"):
                db.save_settings({"simpanan_lelaki": nl, "simpanan_perempuan": np_})
                flash(L("Pelan simpanan disimpan", "Savings plan saved"))
                st.rerun()

    month = today.replace(day=1)
    in_month = df["Bulan"].map(lambda d: (to_date(d) or date.min).replace(day=1) == month).astype(bool)
    this_month = df.loc[in_month]
    st.subheader(L(f"Bulan ini ({BULAN['bm'][month.month - 1]} {month.year})",
                   f"This month ({BULAN['en'][month.month - 1]} {month.year})"))
    a, b = st.columns(2)
    for c, side, amount in ((a, "Lelaki", lelaki), (b, "Perempuan", perempuan)):
        done = this_month[this_month["Pihak"] == side]["Jumlah (RM)"].sum()
        with c.container(border=True):
            st.markdown(f"**{val(side)}** · {rm0(done)} / {rm0(amount)}")
            if done >= amount and amount:
                st.success(L("Sudah disimpan bulan ini ✓", "Saved this month ✓"))
            elif st.button(L(f"✅ Rekod {rm0(amount - done)}", f"✅ Record {rm0(amount - done)}"), key=f"rec_{side}",
                           type="primary", width="stretch", disabled=amount - done <= 0):
                db.append_row("savings", {"Bulan": month, "Pihak": side, "Jumlah (RM)": amount - done,
                                          "Catatan": L("Simpanan bulanan", "Monthly saving")})
                flash(L("Simpanan direkod", "Saving recorded"))
                st.rerun()

    add_form("savings", {"Bulan": "date", "Pihak": ("select", T.PIHAK), "Jumlah (RM)": "num", "Catatan": "text"},
             L("➕ Rekod jumlah lain", "➕ Record another amount"), defaults={"Bulan": month, "Pihak": "Lelaki"},
             required="Pihak")
    if not df.empty:
        st.subheader(L("Rekod simpanan", "Savings record"))
        chart = df.assign(_m=df["Bulan"].map(lambda d: d.strftime("%Y-%m") if (d := to_date(d)) else "?")).pivot_table(
            index="_m", columns="Pihak", values="Jumlah (RM)", aggfunc="sum", fill_value=0)
        if not compact():
            st.bar_chart(chart.rename(columns=val), stack=True)
        table_editor("savings", {"Bulan": st.column_config.DateColumn(format="MM/YYYY"),
                                 "Pihak": sel_col(T.PIHAK),
                                 "Jumlah (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0)},
                     key="ed_savings", df=df, allow_reset=False)


GUEST_FIELDS = {"Nama": "text", "Telefon": "text", "Pax": "int", "Pihak": ("select", T.PIHAK),
                "Kategori": ("select", T.KATEGORI_TETAMU), "Majlis": ("select", T.MAJLIS),
                "Meja": "text", "Kad Dihantar": "bool", "Catatan": "text"}


def merge_rsvp(row: pd.Series) -> None:
    """Put one online RSVP reply into the guest list (match by phone, then by name)."""
    guests = db.load("guests")
    n = wa_number(row["Telefon"])
    match = guests.index[guests["Telefon"].map(wa_number) == n] if n else []
    if not len(match):
        match = guests.index[guests["Nama"].fillna("").str.strip().str.casefold() == str(row["Nama"]).strip().casefold()]
    note = f"RSVP: {row['Ucapan']}" if row["Ucapan"] else "RSVP online"
    if len(match):
        i = match[0]
        guests.at[i, "RSVP"] = row["Kehadiran"]
        if row["Kehadiran"] != "Tidak Hadir":
            guests.at[i, "Pax"] = int(row["Pax"]) or guests.at[i, "Pax"]
        if not guests.at[i, "Telefon"] and row["Telefon"]:
            guests.at[i, "Telefon"] = row["Telefon"]
        db.save("guests", guests)
    else:
        db.append_row("guests", {"Nama": row["Nama"], "Telefon": row["Telefon"], "Pax": max(int(row["Pax"]), 1),
                                 "Pihak": "Bersama", "Kategori": "Lain-lain", "Majlis": "Resepsi",
                                 "RSVP": row["Kehadiran"], "Kad Dihantar": False, "Catatan": note})
    db.set_by_id("rsvp", row["ID"], "Diproses", True)


def rsvp_inbox() -> None:
    replies = db.load("rsvp")
    new = replies[~replies["Diproses"]].sort_values("Masa", ascending=False)
    with st.expander(L(f"📨 Jawapan RSVP dalam talian ({len(new)} baru)", f"📨 Online RSVP replies ({len(new)} new)"),
                     expanded=bool(len(new))):
        st.caption(L("Tetamu menjawab melalui pautan / kod QR. Tekan ➕ untuk masukkan ke senarai tetamu "
                     "(dipadankan ikut no. telefon atau nama).",
                     "Guests reply through the link / QR code. Press ➕ to put a reply into the guest list "
                     "(matched by phone number or name)."))
        if new.empty:
            st.write(L("Tiada jawapan baru.", "No new replies."))
        elif st.button(L(f"➕ Masukkan semua ({len(new)})", f"➕ Add all ({len(new)})"), type="primary"):
            for _, r in new.iterrows():
                merge_rsvp(r)
            flash(L("Senarai tetamu dikemas kini", "Guest list updated"))
            st.rerun()
        for _, r in new.iterrows():
            with st.container(border=True):
                st.markdown(f"{RSVP_ICON.get(r['Kehadiran'], '⏳')} **{html.escape(str(r['Nama']))}** · "
                            f"{int(r['Pax'])} pax · {val(r['Kehadiran'])}  \n:gray[{r['Telefon'] or ''} · {str(r['Masa'])[:16].replace('T', ' ')}]")
                if r["Ucapan"]:
                    st.markdown(f"> {r['Ucapan']}")
                a, b = st.columns(2)
                if a.button(L("➕ Masuk senarai", "➕ Add to list"), key=f"m_{r['ID']}", width="stretch"):
                    merge_rsvp(r)
                    flash(L("Dimasukkan", "Added"))
                    st.rerun()
                if b.button(L("🗑️ Padam", "🗑️ Delete"), key=f"d_{r['ID']}", width="stretch"):
                    db.delete_by_id("rsvp", r["ID"])
                    st.rerun()
        wishes = replies[replies["Ucapan"].fillna("").str.strip() != ""]
        if not wishes.empty:
            st.markdown(L("**💐 Ucapan tetamu**", "**💐 Wishes from guests**"))
            for _, r in wishes.sort_values("Masa", ascending=False).head(30).iterrows():
                st.markdown(f"<div class='ntj-card'>{html.escape(str(r['Ucapan']))}<br><small>— "
                            f"{html.escape(str(r['Nama']))}</small></div>", unsafe_allow_html=True)


def page_guests(s: dict) -> None:
    st.header(L("👥 Tetamu & RSVP", "👥 Guests & RSVP"))
    df = db.load("guests")
    stat_grid([
        (L("Jemputan", "Invitations"), len(df)),
        (L("Jumlah pax", "Total pax"), int(df["Pax"].sum())),
        (L("Hadir", "Attending"), f"{int(df.loc[df['RSVP'] == 'Hadir', 'Pax'].sum())} pax"),
        (L("Belum jawab", "No reply"), f"{int(df.loc[~df['RSVP'].isin(['Hadir', 'Tidak Hadir', 'Mungkin']), 'Pax'].sum())} pax"),
        (L("Kad dihantar", "Cards sent"), int(df["Kad Dihantar"].sum())),
    ])
    rsvp_inbox()

    if compact():
        add_form("guests", {"Nama": "text", "Telefon": "text", "Pax": "int", "Pihak": ("select", T.PIHAK),
                            "Kategori": ("select", T.KATEGORI_TETAMU), "Majlis": ("select", T.MAJLIS)},
                 L("➕ Tambah tetamu", "➕ Add guest"), expanded=df.empty, required="Nama",
                 defaults={"Pax": 1, "Pihak": "Bersama", "Kategori": "Kawan", "Majlis": "Resepsi",
                           "RSVP": "Belum Jawab", "Kad Dihantar": False})
        q = st.text_input(L("🔎 Cari nama", "🔎 Search name"), placeholder=L("Taip nama tetamu…", "Type a guest's name…"))
        f_rsvp = st.pills(L("Tapis RSVP", "Filter RSVP"), T.RSVP, selection_mode="multi", format_func=val)
        view = df
        if q:
            view = view[view["Nama"].fillna("").str.contains(q, case=False, regex=False)]
        if f_rsvp:
            view = view[view["RSVP"].fillna("Belum Jawab").isin(f_rsvp)]
        invite = wa_invite_text(s)
        for idx, r in view.head(60).iterrows():
            icon = RSVP_ICON.get(r["RSVP"], "⏳")
            with st.expander(f"{icon} {r['Nama']} · {int(r['Pax'])} pax" + (f" · {val(r['Pihak'])}" if r['Pihak'] else ""),
                             key=f"exp_g_{idx}"):
                k = f"rs_{row_key('guests', idx, r)}"
                st.segmented_control("RSVP", T.RSVP, default=r["RSVP"] if r["RSVP"] in T.RSVP else "Belum Jawab",
                                     key=k, on_change=_set_cell, args=("guests", idx, "RSVP", k), width="stretch",
                                     format_func=val)
                contact_links(r["Telefon"], invite)
                row_form("guests", idx, r, GUEST_FIELDS)
        if len(view) > 60:
            st.caption(L(f"Menunjukkan 60 daripada {len(view)} — gunakan carian untuk cari tetamu lain.",
                         f"Showing 60 of {len(view)} — use search to find others."))
        if df.empty:
            st.info(L("Belum ada tetamu. Tambah di atas.", "No guests yet. Add them above."))
    else:
        q = st.text_input(L("🔎 Cari nama", "🔎 Search name"), placeholder=L("Taip nama tetamu…", "Type a guest's name…"))
        view = df[df["Nama"].fillna("").str.contains(q, case=False, regex=False)] if q else df
        table_editor(
            "guests",
            {
                "Nama": st.column_config.TextColumn(width="medium", required=True),
                "Pihak": sel_col(T.PIHAK, default="Bersama"),
                "Kategori": sel_col(T.KATEGORI_TETAMU, default="Kawan"),
                "Pax": st.column_config.NumberColumn(min_value=1, max_value=50, step=1, default=1),
                "Majlis": sel_col(T.MAJLIS, default="Resepsi"),
                "RSVP": sel_col(T.RSVP, default="Belum Jawab"),
                "Kad Dihantar": st.column_config.CheckboxColumn(default=False),
            },
            key=f"ed_guests_{q}", df=view, merge_with=df, allow_reset=False,
        )
        if not df.empty:
            a, b = st.columns(2)
            with a:
                st.subheader(L("Pax ikut pihak & RSVP", "Pax by side & RSVP"))
                st.bar_chart(df.pivot_table(index="Pihak", columns="RSVP", values="Pax", aggfunc="sum", fill_value=0)
                             .rename(index=val, columns=val))
            with b:
                st.subheader(L("Pax ikut kategori", "Pax by category"))
                st.bar_chart(df.groupby("Kategori")["Pax"].sum().rename(index=val), color="#8E3B4A")

    st.divider()
    a, b = st.columns(2)
    with a:
        st.subheader(L("🍛 Anggaran katering", "🍛 Catering estimate"))
        hadir = int(df.loc[df["RSVP"] == "Hadir", "Pax"].sum())
        belum = int(df.loc[~df["RSVP"].isin(["Hadir", "Tidak Hadir"]), "Pax"].sum())
        pct = st.slider(L("% tetamu belum jawab yang dijangka hadir", "% of no-reply guests expected to come"), 0, 100, 70)
        lebihan = st.slider(L("Lebihan keselamatan (%)", "Safety margin (%)"), 0, 30, 10)
        harga = st.number_input(L("Harga sekepala (RM)", "Price per head (RM)"), 0.0, value=15.0, step=0.5)
        pax = int(round((hadir + belum * pct / 100) * (1 + lebihan / 100)))
        stat_grid([(L("Cadangan pax katering", "Suggested catering pax"), pax), (L("Anggaran kos", "Estimated cost"), rm0(pax * harga))])
    with b:
        st.subheader(L("📥 Import / Eksport", "📥 Import / Export"))
        st.download_button(L("Muat turun senarai tetamu (CSV)", "Download guest list (CSV)"),
                           df.to_csv(index=False).encode("utf-8-sig"), "senarai_tetamu.csv", "text/csv", width="stretch")
        up = st.file_uploader(L("Import dari CSV (lajur: Nama, Pihak, Kategori, Telefon, Pax, ...)",
                                "Import from CSV (columns: Nama, Pihak, Kategori, Telefon, Pax, ...)"), type="csv",
                              key=f"csv_{st.session_state.get('_csv_n', 0)}")
        if up is not None and st.button(L("Tambah tetamu dari CSV", "Add guests from CSV")):
            new = pd.read_csv(up)
            if "Nama" not in new.columns:
                st.error(L("Fail CSV mesti ada lajur 'Nama'.", "The CSV file must have a 'Nama' column."))
            else:
                for c in T.GUEST_COLS:
                    if c not in new.columns:
                        new[c] = {"Pax": 1, "RSVP": "Belum Jawab", "Kad Dihantar": False,
                                  "Pihak": "Bersama", "Majlis": "Resepsi"}.get(c)
                db.save("guests", pd.concat([df, new[T.GUEST_COLS]], ignore_index=True))
                st.session_state["_csv_n"] = st.session_state.get("_csv_n", 0) + 1  # clears the uploader
                flash(L(f"{len(new)} tetamu ditambah", f"{len(new)} guests added"))
                st.rerun()


VENDOR_FIELDS = {"Nama Vendor": "text", "Telefon": "text", "Status": ("select", T.STATUS_VENDOR),
                 "Pakej": "text", "Harga (RM)": "num", "Deposit (RM)": "num", "Tarikh Bayaran": "date",
                 "Halal / Patuh Syariah": "bool", "Kategori": "text", "Catatan": "text", "Pautan": "link"}


def page_vendors(s: dict) -> None:
    st.header("🏪 Vendor")
    df = db.load("vendors")
    harga, deposit = df["Harga (RM)"].sum(), df["Deposit (RM)"].sum()
    stat_grid([
        (L("Jumlah harga", "Total price"), rm0(harga)),
        (L("Deposit dibayar", "Deposits paid"), rm0(deposit)),
        (L("Baki perlu dibayar", "Balance to pay"), rm0(harga - deposit)),
        (L("Ditempah", "Booked"), f"{df['Status'].isin(['Ditempah', 'Selesai']).sum()}/{len(df)}"),
    ])
    st.info(L("💡 Katering: pastikan ada **sijil halal JAKIM / JAIN** yang sah. Hiburan: pilih yang patuh syariah (nasyid, kompang, marhaban).",
              "💡 Catering: make sure they have a valid **JAKIM / JAIN halal certificate**. Entertainment: choose syariah-compliant options (nasyid, kompang, marhaban)."))

    if compact():
        add_form("vendors", {"Kategori": "text", "Nama Vendor": "text", "Telefon": "text", "Harga (RM)": "num", "Pautan": "link"},
                 L("➕ Tambah vendor", "➕ Add vendor"), defaults={"Status": "Mencari", "Halal / Patuh Syariah": False},
                 required="Kategori")
        for idx, r in df.iterrows():
            icon = VENDOR_ICON.get(r["Status"], "🔍")
            name = r["Nama Vendor"] or L("belum dipilih", "not chosen")
            baki = r["Harga (RM)"] - r["Deposit (RM)"]
            extra = L(f" · baki {rm0(baki)}", f" · balance {rm0(baki)}") if r["Harga (RM)"] else ""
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
                "Tarikh Bayaran": st.column_config.DateColumn(format="DD/MM/YYYY"),
                "Status": sel_col(T.STATUS_VENDOR, default="Mencari"),
                "Halal / Patuh Syariah": st.column_config.CheckboxColumn(default=False),
            },
            key="ed_vendors", df=df,
        )

    due = df[df["Tarikh Bayaran"].notna() & (df["Harga (RM)"] > df["Deposit (RM)"])].copy()
    if not due.empty:
        st.subheader(L("📅 Jadual bayaran baki", "📅 Balance payment schedule"))
        due["_d"] = due["Tarikh Bayaran"].map(to_date)
        for _, r in due.sort_values("_d").iterrows():
            st.markdown(f"<div class='ntj-card'><b>{fmt_d(r['_d'])}</b> · {html.escape(str(r['Kategori']))} — "
                        f"{html.escape(str(r['Nama Vendor'] or ''))}<br>{L('Baki', 'Balance')}: "
                        f"<b>{rm(r['Harga (RM)'] - r['Deposit (RM)'])}</b></div>", unsafe_allow_html=True)


HANTARAN_FIELDS = {"Barang / Dulang": "text", "Anggaran (RM)": "num", "Sudah Dibeli": "bool",
                   "Sudah Digubah": "bool", "Bil": "int", "Catatan": "text", "Pautan": "link"}


def page_hantaran(s: dict) -> None:
    st.header(L("🎁 Hantaran & Mas Kahwin", "🎁 Hantaran & Mas Kahwin"))
    stat_grid([(L("Mas kahwin", "Mas kahwin"), rm(num(s["mas_kahwin"]))), (L("Wang hantaran", "Hantaran money"),
               rm0(num(s["wang_hantaran"]))), (L("Negeri", "State"), s["negeri"])])
    a, b = st.columns(2)
    with a:
        link_button(L("Rujukan mas kahwin", "Mas kahwin reference"), s["pautan_mas_kahwin"], key="lnk_mas")
    with b:
        link_button(L("Rujukan hantaran", "Hantaran reference"), s["pautan_hantaran"], key="lnk_hantaran")
    st.caption(L("Ubah nilai & pautan di **Maklumat Majlis**. Kadar minimum mas kahwin ditetapkan oleh Majlis Agama Islam setiap negeri — "
                 "sila semak kadar semasa dengan Pejabat Agama Islam Daerah.",
                 "Change amounts & links in **Event Details**. The minimum mas kahwin is set by each state's Islamic Religious Council — "
                 "check the current rate with your district religious office."))
    with st.expander(L("ℹ️ Adat dulang hantaran", "ℹ️ Hantaran tray custom")):
        st.write(L("Kebiasaannya bilangan dulang **ganjil** (cth. 5, 7, 9, 11), dan pihak perempuan membalas dengan "
                   "bilangan yang lebih (cth. lelaki 7, perempuan 9). Ini adat, bukan syarat sah nikah — ikut persetujuan keluarga.",
                   "Trays are usually an **odd** number (e.g. 5, 7, 9, 11), and the bride's side replies with more "
                   "(e.g. groom 7, bride 9). This is custom, not a condition of a valid nikah — follow what the families agree."))

    t1, t2 = st.tabs([L("Pihak lelaki", "Groom's side"), L("Balasan perempuan", "Bride's reply")])
    for tab, name in ((t1, "hantaran_lelaki"), (t2, "hantaran_perempuan")):
        with tab:
            df = db.load(name)
            n = len(df)
            stat_grid([(L("Dulang", "Trays"), n, L("ganjil ✓", "odd ✓") if n % 2 else L("genap — tambah/kurang satu?", "even — add or remove one?")),
                       (L("Anggaran", "Estimate"), rm0(df["Anggaran (RM)"].sum())),
                       (L("Siap digubah", "Decorated"), f"{int(df['Sudah Digubah'].sum())}/{n}")])
            if compact():
                for idx, r in df.iterrows():
                    icon = "✅" if r["Sudah Digubah"] else ("🛍️" if r["Sudah Dibeli"] else "⬜")
                    with st.expander(f"{icon} {int(r['Bil'])}. {r['Barang / Dulang']}", key=f"exp_{name}_{idx}"):
                        row_form(name, idx, r, HANTARAN_FIELDS)
                add_form(name, {"Barang / Dulang": "text", "Anggaran (RM)": "num", "Pautan": "link"},
                         L("➕ Tambah dulang", "➕ Add tray"),
                         defaults={"Bil": n + 1, "Sudah Dibeli": False, "Sudah Digubah": False}, required="Barang / Dulang")
                st.caption(L("🛍️ = sudah dibeli · ✅ = sudah digubah", "🛍️ = bought · ✅ = decorated"))
            else:
                table_editor(name, {
                    "Bil": st.column_config.NumberColumn(width="small", step=1),
                    "Barang / Dulang": st.column_config.TextColumn(width="large", required=True),
                    "Anggaran (RM)": st.column_config.NumberColumn(format="%.2f", min_value=0),
                }, key=f"ed_{name}", df=df)


ATURCARA_CFG = {"Masa": st.column_config.TextColumn(width="small"),
                "Acara": st.column_config.TextColumn(width="large", required=True)}


def page_aturcara(s: dict) -> None:
    st.header(L("📋 Aturcara Majlis", "📋 Programme"))
    t1, t2 = st.tabs([L("Akad Nikah", "Nikah"), L("Resepsi", "Reception")])
    dfs = {}
    for tab, name, dkey, lkey in ((t1, "aturcara_nikah", "tarikh_nikah", "lokasi_nikah"),
                                  (t2, "aturcara_resepsi", "tarikh_resepsi", "lokasi_resepsi")):
        with tab:
            st.caption(f"{tarikh_penuh(to_date(s[dkey]))} · {s[lkey] or L('lokasi belum ditetapkan', 'venue not set')}")
            df = db.load(name)
            dfs[name] = df
            if name == "aturcara_resepsi":
                st.caption(L("Aturcara resepsi juga dipaparkan kepada tetamu.", "The reception programme is also shown to guests."))
            if compact():
                timeline(df)
                with st.expander(L("✏️ Edit aturcara", "✏️ Edit programme")):
                    table_editor(name, ATURCARA_CFG, key=f"ed_{name}", df=df)
            else:
                table_editor(name, ATURCARA_CFG, key=f"ed_{name}", df=df)

    def lines(df):
        return "\n".join(f"{r.Masa or ''}  {r.Acara or ''}" for r in df.itertuples())
    txt = (f"{L('ATURCARA AKAD NIKAH', 'NIKAH PROGRAMME')}\n{lines(dfs['aturcara_nikah'])}\n\n"
           f"{L('ATURCARA RESEPSI', 'RECEPTION PROGRAMME')}\n{lines(dfs['aturcara_resepsi'])}")
    st.download_button(L("📄 Muat turun aturcara (teks)", "📄 Download programme (text)"), txt, "aturcara_majlis.txt",
                       width="stretch")


def page_documents(s: dict) -> None:
    st.header(L("📄 Dokumen Nikah", "📄 Nikah Documents"))
    with st.expander(L("ℹ️ Aliran pendaftaran nikah di Malaysia", "ℹ️ Marriage registration steps in Malaysia"),
                     expanded=not compact()):
        st.markdown(L(
            "1. Hadiri **Kursus Pra-Perkahwinan Islam** (kedua-dua pihak)\n"
            "2. Buat **ujian saringan HIV** di Klinik Kesihatan\n"
            "3. Dapatkan **pengesahan pemastautin**\n"
            "4. Hantar **permohonan kebenaran berkahwin** ke Pejabat Agama Islam Daerah (PAID), "
            "termasuk kebenaran **rentas negeri** jika perlu\n"
            "5. Dapatkan surat kebenaran & tetapkan **jurunikah**\n"
            "6. **Akad nikah** dengan wali & 2 saksi lelaki\n"
            "7. Pendaftaran & ambil **sijil / kad nikah**\n\n"
            ":gray[Prosedur, borang, yuran dan tempoh sah laku dokumen berbeza mengikut negeri — "
            "sentiasa rujuk Jabatan Agama Islam negeri anda.]",
            "1. Attend the **Islamic pre-marriage course** (both of you)\n"
            "2. Do the **HIV screening test** at a government clinic\n"
            "3. Get **proof of residence**\n"
            "4. Submit the **marriage application** to the district religious office (PAID), "
            "including **cross-state** permission if needed\n"
            "5. Get the approval letter & book the **jurunikah**\n"
            "6. **Akad nikah** with the wali & 2 male witnesses\n"
            "7. Registration & collect the **marriage certificate / card**\n\n"
            ":gray[Procedures, forms, fees and document validity differ by state — "
            "always check with your state Islamic Religious Department.]"))
    df = db.load("documents")
    st.progress((df["Status"] == "Siap").mean() if len(df) else 0.0,
                text=L(f"{(df['Status'] == 'Siap').sum()}/{len(df)} dokumen siap", f"{(df['Status'] == 'Siap').sum()}/{len(df)} documents done"))
    for idx, r in df.iterrows():
        k = f"doc_{row_key('documents', idx, r)}"
        with st.container(border=True):
            meta = " · ".join(x for x in (val(r["Pihak"]), r["Catatan"]) if x)
            st.markdown(f"**{r['Dokumen']}**" + (f"  \n:gray[{meta}]" if meta else ""))
            st.segmented_control("Status", T.STATUS_TUGASAN, default=r["Status"] if r["Status"] in T.STATUS_TUGASAN else "Belum",
                                 key=k, on_change=_set_cell, args=("documents", idx, "Status", k), format_func=val,
                                 label_visibility="collapsed", width="stretch")
            if r["Pautan"]:
                st.markdown(f"<small>🔗 <a href='{html.escape(safe_url(r['Pautan']))}' target='_blank'>"
                            f"{L('pautan / borang', 'link / form')}</a></small>", unsafe_allow_html=True)
    with st.expander(L("✏️ Tambah / edit dokumen (jadual)", "✏️ Add / edit documents (table)")):
        table_editor("documents",
                     {"Dokumen": st.column_config.TextColumn(width="large", required=True),
                      "Pihak": sel_col(T.PIHAK),
                      "Status": sel_col(T.STATUS_TUGASAN, default="Belum")},
                     key="ed_docs", df=df)


def page_receipts(s: dict) -> None:
    st.header(L("🧾 Resit & Invois", "🧾 Receipts & Invoices"))
    b = storage.backend()
    if b == "none":
        st.warning(L("Storan fail belum disediakan. Tambah `supabase_url` dan `supabase_key` dalam Secrets app "
                     "(lihat DEPLOY.md).", "File storage isn't set up yet. Add `supabase_url` and `supabase_key` "
                     "to the app's Secrets (see DEPLOY.md)."))
    df = db.load("receipts")
    stat_grid([(L("Bilangan", "Count"), len(df)), (L("Jumlah", "Total"), rm0(df["Jumlah (RM)"].sum()))])

    with st.expander(L("➕ Muat naik resit / invois", "➕ Upload receipt / invoice"), expanded=df.empty and b != "none"):
        budget, vendors = db.load("budget"), db.load("vendors")
        with st.form("receipt", clear_on_submit=True, border=False):
            a, c = st.columns(2)
            bahagian = a.selectbox(col("Bahagian"), T.RECEIPT_SECTIONS, format_func=val)
            items = sorted(set(budget["Perkara"].dropna()) | set(
                (vendors["Kategori"].fillna("") + " — " + vendors["Nama Vendor"].fillna("")).str.strip(" —")) - {""})
            perkara = c.selectbox(col("Perkara"), items, index=None, accept_new_options=True,
                                  placeholder=L("Pilih atau taip…", "Choose or type…"))
            a, c = st.columns(2)
            jumlah = a.number_input(col("Jumlah (RM)"), 0.0, step=10.0)
            tarikh = c.date_input(col("Tarikh"), date.today(), format="DD/MM/YYYY")
            fail = st.file_uploader(L("Gambar atau PDF (maks 10 MB)", "Photo or PDF (max 10 MB)"),
                                    type=["jpg", "jpeg", "png", "webp", "heic", "pdf"])
            catatan = st.text_input(col("Catatan"))
            ok = st.form_submit_button(L("⬆️ Muat naik", "⬆️ Upload"), type="primary", width="stretch", disabled=b == "none")
        if ok:
            if fail is None:
                st.error(L("Sila pilih fail.", "Please choose a file."))
            else:
                try:
                    path = storage.save(fail.getvalue(), fail.name, fail.type)
                except Exception as e:  # network / storage errors
                    st.error(L(f"Gagal muat naik: {e}", f"Upload failed: {e}"))
                else:
                    db.append_row("receipts", {"Tarikh": tarikh, "Bahagian": bahagian, "Perkara": perkara or "",
                                               "Jumlah (RM)": jumlah, "Nama Fail": fail.name, "Fail": path,
                                               "Catatan": catatan})
                    flash(L("Resit dimuat naik", "Receipt uploaded"))
                    st.rerun()

    if df.empty:
        st.info(L("Belum ada resit.", "No receipts yet."))
        return
    df = df.assign(_d=df["Tarikh"].map(lambda d: to_date(d) or date.min)).sort_values("_d", ascending=False)
    for idx, r in df.iterrows():
        title = f"🧾 {fmt_d(r['Tarikh'])} · {r['Perkara'] or val(r['Bahagian'])} · {rm0(r['Jumlah (RM)'])}"
        with st.expander(title, key=f"exp_r_{idx}"):
            st.caption(" · ".join(x for x in (val(r["Bahagian"]), r["Nama Fail"], r["Catatan"]) if x))
            if r["Fail"] and st.toggle(L("Papar fail", "Show file"), key=f"show_r_{idx}"):
                try:
                    data = storage.load(r["Fail"])
                    if str(r["Nama Fail"]).lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                        st.image(data, alt=f"{r['Perkara']} receipt")
                    st.download_button(L("⬇️ Muat turun", "⬇️ Download"), data, r["Nama Fail"] or "resit",
                                       key=f"dl_r_{idx}", width="stretch")
                except Exception as e:
                    st.error(L(f"Tidak dapat buka fail: {e}", f"Couldn't open the file: {e}"))
            if st.session_state.get("_del") == ("receipts", idx):
                a, c = st.columns(2)
                if a.button(L("Ya, padam", "Yes, delete"), key=f"y_r_{idx}", type="primary", width="stretch"):
                    if r["Fail"]:
                        storage.delete(r["Fail"])
                    db.delete_row("receipts", idx)
                    st.session_state.pop("_del", None)
                    st.rerun()
                if c.button(L("Batal", "Cancel"), key=f"n_r_{idx}", width="stretch"):
                    st.session_state.pop("_del", None)
                    st.rerun()
            elif st.button(L("🗑️ Padam", "🗑️ Delete"), key=f"del_r_{idx}"):
                st.session_state["_del"] = ("receipts", idx)
                st.rerun()


@st.cache_data(show_spinner=False)
def ekad_background() -> str:
    """Tulip & lace background from the couple's own design, text removed (assets/ekad_tulip.webp)."""
    import base64
    path = os.path.join(os.path.dirname(os.path.abspath(globals().get("__file__", "app.py"))), "assets", "ekad_tulip.webp")
    try:
        with open(path, "rb") as f:
            return "data:image/webp;base64," + base64.b64encode(f.read()).decode()
    except OSError:
        return ""


_PATRONYMIC = re.compile(r"\s+(?=(?:bin|binti|bt|b\.|a/l|a/p)\s)", re.IGNORECASE)


def split_name(name: str) -> tuple[str, str]:
    """'Siti Nur Ain binti Zuraimi' -> ('Siti Nur Ain', 'binti Zuraimi'). No bin/binti -> (name, '')."""
    parts = _PATRONYMIC.split((name or "").strip(), maxsplit=1)
    return parts[0], (parts[1] if len(parts) > 1 else "")


def build_invitation(s: dict, ucapan: str, qr_url: str | None) -> str:
    def e(x):
        return html.escape(x or "")
    tr = to_date(s["tarikh_resepsi"])
    tn = to_date(s["tarikh_nikah"])
    tel = " / ".join(x for x in (s["telefon_1"], s["telefon_2"]) if x)

    def couple_name(full: str | None, fallback: str) -> str:
        given, rest = split_name(full or fallback)
        return f"<div class='given'>{e(given)}</div>" + (f"<div class='patr'>{e(rest)}</div>" if rest else "")
    nikah = (f"<p class='small'>{L('Akad nikah', 'Solemnisation')}: {tarikh_penuh(tn)}, {e(s['masa_nikah'])}"
             f"{' · ' + e(s['lokasi_nikah']) if s['lokasi_nikah'] else ''}</p>") if tn else ""
    qr = (f"<div class='qr'>{qr_svg(qr_url)}<span>{L('Imbas untuk lokasi & RSVP', 'Scan for venue & RSVP')}</span></div>"
          if qr_url else "")
    invite = (L("Dengan segala hormatnya kami", "We"),
              L("mempersilakan Dato' / Datin / Tuan / Puan / Encik / Cik<br>seisi keluarga ke majlis perkahwinan puteri kami",
                "cordially invite you and your family<br>to the wedding reception of our daughter"))
    bg = ekad_background()
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Pinyon+Script&family=Bodoni+Moda:ital,opsz,wght@0,6..96,400;0,6..96,600;1,6..96,400&display=swap" rel="stylesheet">
<style>
html, body {{ margin:0; background:#3A0811; }}
/* .card is the size container; everything inside is measured from the card's width (cqw), never the window's.
   The card always keeps the design's proportions: a small script shrinks the text (--k) until it fits inside
   the oval. Only if it still can't fit at 70% (very long text on a small phone) does the card grow taller. */
.card {{ width:min(100%, 620px); margin:0 auto; container-type:inline-size;
        background:#4A0E17 url('{bg}') center / 100% 100% no-repeat; color:#FFFFFF; text-align:center;
        font-family:'Bodoni Moda',Didot,Georgia,serif; }}
.inner {{ --k:1; box-sizing:border-box; height:141cqw; padding:19cqw 21cqw 20cqw;
         display:flex; flex-direction:column; justify-content:center; align-items:center; }}
.inner.grow {{ height:auto; min-height:141cqw; }}
.fit {{ display:flex; flex-direction:column; align-items:center; width:100%; }}
.arab {{ font-family:'Amiri',serif; font-weight:700; font-size:calc(5.6cqw * var(--k)); line-height:1.4; }}
.title {{ letter-spacing:.35em; font-size:max(8px, calc(2cqw * var(--k))); color:#EFE3C8; margin:calc(1.2cqw * var(--k)) 0 calc(.6cqw * var(--k)); }}
p {{ font-size:max(9px, calc(2.15cqw * var(--k))); line-height:1.4; margin:calc(.6cqw * var(--k)) 0; text-wrap:balance; max-width:92%; }}
.small {{ font-size:max(8px, calc(1.85cqw * var(--k))); color:#F3EEDD; }}
.names {{ margin:calc(1.4cqw * var(--k)) 0; }}
.given {{ font-family:'Pinyon Script',cursive; font-size:calc(7.4cqw * var(--k)); line-height:1.1; text-wrap:balance;
         text-shadow:0 calc(.3cqw * var(--k)) calc(.8cqw * var(--k)) rgba(0,0,0,.18); }}
.patr {{ font-size:max(8.5px, calc(2.2cqw * var(--k))); letter-spacing:.08em; color:#EFE3C8; margin-top:calc(.2cqw * var(--k)); }}
.amp {{ font-family:'Bodoni Moda',serif; font-size:max(9px, calc(2.3cqw * var(--k))); letter-spacing:.2em; color:#EFE3C8; margin:calc(2cqw * var(--k)) 0 calc(1.4cqw * var(--k)); }}
.date {{ font-size:max(10px, calc(2.8cqw * var(--k))); font-weight:600; margin-top:calc(.6cqw * var(--k)); }}
hr {{ border:none; border-top:1px solid #EFE3C8; opacity:.6; width:30%; margin:calc(1.3cqw * var(--k)) auto; }}
.doa {{ font-family:'Amiri',serif; font-size:max(10px, calc(2.7cqw * var(--k))); line-height:1.5; }}
.qr {{ background:#F8F1E4; border-radius:calc(1.2cqw * var(--k)); padding:calc(.6cqw * var(--k)) calc(.6cqw * var(--k)) calc(.5cqw * var(--k)); margin-top:calc(1.2cqw * var(--k)); }}
.qr svg {{ width:max(64px, 13cqw); height:max(64px, 13cqw); display:block; margin:auto; }}
.qr span {{ display:block; font-size:max(7px, calc(1.4cqw * var(--k))); color:#4A0E17; margin-top:calc(.3cqw * var(--k)); }}
</style></head><body><div class="card"><div class="inner"><div class="fit">
<div class="arab">{T.BASMALAH}</div>
<div class="title">WALIMATULURUS</div>
<p>{e(ucapan)}</p>
<p class="small">{invite[0]}</p>
<p><b>{e(s['bapa_perempuan']) or L('(Nama Bapa)', '(Father’s name)')}{' &amp; ' + e(s['ibu_perempuan']) if s['ibu_perempuan'] else ''}</b></p>
<p class="small">{invite[1]}</p>
<div class="names">{couple_name(s['pengantin_perempuan'], L('Pengantin Perempuan', 'Bride'))}<div class="amp">{L('DAN', 'AND')}</div>{couple_name(s['pengantin_lelaki'], L('Pengantin Lelaki', 'Groom'))}</div>
<hr>
<div class="date">{tarikh_penuh(tr)}</div>
<p>{e(s['masa_resepsi'])}</p>
<p class="small">{e(s['lokasi_resepsi']) or L('(Alamat majlis)', '(Venue address)')}</p>
{nikah}
<hr>
<div class="doa">{T.DOA_PENGANTIN_AR}</div>
<p class="small">{L('Semoga kehadiran anda memeriahkan majlis dan doa anda memberkati kami.',
                    'Your presence will brighten our day and your prayers will bless us.')}</p>
{qr}
{f'<p class="small">RSVP: {e(tel)}</p>' if tel else ''}
<p class="small">{e(s['hashtag'])}</p>
</div></div></div>
<script>
(function () {{
  var inner = document.querySelector('.inner'), fit = document.querySelector('.fit');
  function size() {{
    inner.classList.remove('grow');
    var k = 1; inner.style.setProperty('--k', k);
    var cs = getComputedStyle(inner);
    var room = function () {{ return inner.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom); }};
    while (fit.offsetHeight > room() + 1 && k > 0.7) {{ k = Math.round((k - 0.02) * 100) / 100; inner.style.setProperty('--k', k); }}
    if (fit.offsetHeight > room() + 1) inner.classList.add('grow');
  }}
  size();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(size);
  window.addEventListener('resize', size);
}})();
</script>
</body></html>"""


def page_invitation(s: dict) -> None:
    st.header(L("💌 Kad Jemputan & Kod QR", "💌 Invitation & QR code"))
    url = guest_url(s)
    st.caption(L("Diisi automatik dari Maklumat Majlis. Tetamu yang buka pautan / imbas QR hanya nampak maklumat resepsi & borang RSVP.",
                 "Filled in from Event Details. Guests who open the link / scan the QR only see the reception details & RSVP form."))

    a, b = st.columns([1, 2])
    with a:
        png = qr_png(url)
        st.image(png, width=220, alt=L(f"Kod QR ke {url}", f"QR code to {url}"))
    with b:
        st.subheader(L("🔳 Kod QR", "🔳 QR code"))
        st.code(url, language=None)
        st.download_button(L("⬇️ Muat turun QR (PNG)", "⬇️ Download QR (PNG)"), png, "qr_nikahtojannah.png", "image/png",
                           width="stretch")
        st.caption(L("Cetak pada kad, banner atau meja tetamu. Tukar alamat di Maklumat Majlis.",
                     "Print it on cards, banners or the guest table. Change the address in Event Details."))

    st.subheader(L("💌 E-kad", "💌 E-card"))
    ucapan = st.text_input(L("Ucapan pembuka", "Opening greeting"), "Assalamualaikum warahmatullahi wabarakatuh")
    with_qr = st.toggle(L("Sertakan kod QR dalam e-kad", "Include the QR code on the e-card"), value=True)
    card = build_invitation(s, ucapan, url if with_qr else None)
    st.download_button(L("⬇️ Muat turun e-kad (HTML)", "⬇️ Download e-card (HTML)"), card, "ekad_walimatulurus.html",
                       "text/html", type="primary", width="stretch")
    preview = card.replace("html, body { margin:0; background:#3A0811; }", "html, body { margin:0; background:transparent; }", 1)
    st.iframe(preview, height="content",  # all user values in `card` are html-escaped
              alt=L("Pratonton e-kad jemputan perkahwinan", "Wedding invitation e-card preview"))

    st.subheader(L("Teks WhatsApp", "WhatsApp text"))
    wa = wa_invite_text(s, ucapan)
    st.markdown(f"<div class='ntj-links'><a class='wa' href='https://wa.me/?text={quote(wa)}' target='_blank'>"
                f"💬 {L('Kongsi di WhatsApp', 'Share on WhatsApp')}</a></div>", unsafe_allow_html=True)
    st.code(wa, language=None, wrap_lines=True)


def page_lafaz(s: dict) -> None:
    st.header(L("🤲 Lafaz Akad & Doa", "🤲 Akad Wording & Prayers"))
    lelaki = html.escape(s["pengantin_lelaki"] or L("[Nama Pengantin Lelaki]", "[Groom's name]"))
    bapa_l = html.escape(s["bapa_lelaki"] or L("[Nama Bapa]", "[Father's name]"))
    perempuan = html.escape(s["pengantin_perempuan"] or L("[Nama Pengantin Perempuan]", "[Bride's name]"))
    bapa_p = html.escape(s["bapa_perempuan"] or L("[Nama Bapa]", "[Father's name]"))
    mas = f"RM{num(s['mas_kahwin']):,.2f}".replace(".00", "") if num(s["mas_kahwin"]) else "RM[jumlah]"

    st.warning(L("Ini contoh lafaz yang lazim digunakan. **Ikut lafaz sebenar yang diajar oleh jurunikah / wali hakim** "
                 "anda pada hari akad, kerana susunan ayat mungkin berbeza (cth. jika wali berwakil).",
                 "This is a commonly used example. **Follow the exact wording your jurunikah / wali hakim teaches** "
                 "on the day, as it may differ (e.g. when the wali appoints a representative). The wording stays in Malay."))
    st.subheader(L("Ijab (oleh wali / jurunikah)", "Ijab (by the wali / jurunikah)"))
    st.markdown(f"<div class='ntj-card' style='font-size:1.2rem'>“{lelaki} bin {bapa_l}, "
                f"aku nikahkan dikau dengan anakku <b>{perempuan} binti {bapa_p}</b> "
                f"dengan mas kahwinnya <b>{mas} tunai</b>.”</div>", unsafe_allow_html=True)
    st.subheader(L("Qabul (oleh pengantin lelaki)", "Qabul (by the groom)"))
    st.caption(L("Dilafazkan segera selepas ijab, tanpa jeda yang panjang.", "Said right after the ijab, without a long pause."))
    st.markdown(f"<div class='ntj-card' style='font-size:1.35rem'>“Aku terima nikahnya <b>{perempuan} binti "
                f"{bapa_p}</b> dengan mas kahwinnya <b>{mas} tunai</b>.”</div>", unsafe_allow_html=True)

    with st.expander(L("Rukun nikah (mazhab Syafi'i)", "Pillars of nikah (Shafi'i school)")):
        st.markdown(L("1. Pengantin lelaki\n2. Pengantin perempuan\n3. Wali\n4. Dua orang saksi lelaki\n5. Ijab dan qabul (sighah)",
                      "1. The groom\n2. The bride\n3. The wali (guardian)\n4. Two male witnesses\n5. Ijab and qabul (offer & acceptance)"))

    st.subheader(L("Doa untuk pengantin", "Prayer for the couple"))
    doa_card()

    st.subheader(L("🎙️ Latihan lafaz qabul", "🎙️ Qabul practice"))
    if st.toggle(L("Mod latihan (tulisan besar, untuk dihafal)", "Practice mode (large text, to memorise)")):
        st.markdown(f"<div style='text-align:center;font-size:clamp(1.6rem,6vw,2.6rem);font-weight:700;"
                    f"line-height:1.4;padding:20px 0'>Aku terima nikahnya {perempuan} binti "
                    f"{bapa_p} dengan mas kahwinnya {mas} tunai.</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ navigation
def _wrap(fn):
    def run():
        show_flash()
        fn(db.get_settings())
    return run


if "compact" not in st.session_state:
    st.session_state["compact"] = is_phone()

inject_cloud_bar()
with st.sidebar:
    st.segmented_control("Bahasa / Language", ["bm", "en"], format_func={"bm": "Bahasa Melayu", "en": "English"}.get,
                         default="bm", required=True, key="lang", bind="query-params", width="stretch")

inject_css()
ADMIN = is_admin()
if not ADMIN and not owner_view():
    bounce_to_guest_view()

GUEST_DEFS = [
    ("majlis-tetamu" if ADMIN else "majlis", L("Majlis", "Reception"), "🕌", page_guest_majlis),
    ("rsvp", "RSVP", "✉️", page_guest_rsvp),
]
OWNER_DEFS = [
    ("home", L("Utama", "Home"), "🏠", page_dashboard),
    ("maklumat", L("Maklumat Majlis", "Event Details"), "💍", page_settings),
    ("checklist", L("Senarai Semak", "Checklist"), "✅", page_checklist),
    ("bajet", L("Bajet", "Budget"), "💰", page_budget),
    ("simpanan", L("Simpanan", "Savings"), "🐷", page_savings),
    ("tetamu", L("Tetamu & RSVP", "Guests & RSVP"), "👥", page_guests),
    ("vendor", "Vendor", "🏪", page_vendors),
    ("hantaran", "Hantaran", "🎁", page_hantaran),
    ("resit", L("Resit & Invois", "Receipts"), "🧾", page_receipts),
    ("aturcara", L("Aturcara", "Programme"), "📋", page_aturcara),
    ("dokumen", L("Dokumen Nikah", "Nikah Documents"), "📄", page_documents),
    ("kad", L("Kad Jemputan & QR", "Invitation & QR"), "💌", page_invitation),
    ("lafaz", L("Lafaz & Doa", "Akad & Prayers"), "🤲", page_lafaz),
]

PAGE_OBJ = {}
for slug, title, icon, fn in (OWNER_DEFS if ADMIN else []) + GUEST_DEFS:
    default = slug == ("home" if ADMIN else "majlis")
    PAGE_OBJ[slug] = st.Page(_wrap(fn), title=title, icon=icon, url_path=slug, default=default)

if ADMIN:
    nav = {L("Perancang", "Planner"): [PAGE_OBJ[d[0]] for d in OWNER_DEFS],
           L("Paparan tetamu", "Guest view"): [PAGE_OBJ[d[0]] for d in GUEST_DEFS]}
else:
    nav = [PAGE_OBJ[d[0]] for d in GUEST_DEFS]
pg = st.navigation(nav)

with st.sidebar:
    st.divider()
    st.markdown("<div style='text-align:center;font-size:1.8rem'>🕌</div>"
                "<h3 style='text-align:center;margin:0'>Nikah To Jannah</h3>"
                f"<p style='text-align:center'>{html.escape(nama_pasangan(db.get_settings()))}</p>",
                unsafe_allow_html=True)
    if ADMIN:
        st.toggle(L("📱 Paparan telefon", "📱 Phone layout"), key="compact",
                  help=L("Kad & butang besar untuk telefon. Matikan untuk paparan jadual (desktop).",
                         "Cards & big buttons for phones. Turn off for the table layout (desktop)."))
        st.caption(L("☁️ Data disimpan dalam talian", "☁️ Data saved online") if db.is_online()
                   else L("💻 Data disimpan dalam data/wedding.db", "💻 Data saved in data/wedding.db"))
        if _admin_password() and st.button(L("Log keluar", "Log out"), icon=":material/logout:", width="stretch"):
            logout()
            st.rerun()
    elif not st.context.is_embedded:
        # Owners log in from the plain link; the guest (embed) link has no login. is_embedded isn't always
        # sent on the first run on Community Cloud, so theme_controls()' script also hides this container.
        with st.container(key="ntj-login"):
            login_box()
    theme_controls()
pg.run()
