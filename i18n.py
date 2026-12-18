"""Bahasa Melayu / English switch.

UI text is written inline as ``L("Bahasa Melayu", "English")``. Data stays as typed
(table columns and option values are stored in Malay and only *displayed* in English).
"""
from __future__ import annotations

import streamlit as st

LANGS = {"bm": "BM", "en": "EN"}


def lang() -> str:
    return st.session_state.get("lang") or "bm"


def en() -> bool:
    return lang() == "en"


def L(bm: str, en_text: str) -> str:
    return en_text if en() else bm


# Column names (stored in Malay) -> English label
COL_EN = {
    "Fasa": "Phase", "Tugasan": "Task", "Pihak": "Side", "Tarikh Sasaran": "Target date",
    "Siap": "Done", "Catatan": "Notes", "Pautan": "Link",
    "Kategori": "Category", "Perkara": "Item", "Anggaran (RM)": "Estimate (RM)",
    "Sebenar (RM)": "Actual (RM)", "Dibayar (RM)": "Paid (RM)",
    "Nama": "Name", "Telefon": "Phone", "Pax": "Pax", "Majlis": "Event", "RSVP": "RSVP",
    "Meja": "Table", "Kad Dihantar": "Card sent",
    "Nama Vendor": "Vendor name", "Pakej": "Package", "Harga (RM)": "Price (RM)",
    "Deposit (RM)": "Deposit (RM)", "Tarikh Bayaran": "Balance due date", "Status": "Status",
    "Halal / Patuh Syariah": "Halal / Syariah-compliant",
    "Bil": "No.", "Barang / Dulang": "Item / Tray", "Sudah Dibeli": "Bought", "Sudah Digubah": "Decorated",
    "Masa": "Time", "Acara": "Event", "PIC": "Person in charge", "Dokumen": "Document",
    "Bulan": "Month", "Jumlah (RM)": "Amount (RM)", "Tarikh": "Date", "Bahagian": "Section",
    "Nama Fail": "File name", "Fail": "File", "Kehadiran": "Attendance", "Ucapan": "Message",
}

# Option values (stored in Malay) -> English
VAL_EN = {
    "Lelaki": "Groom's side", "Perempuan": "Bride's side", "Bersama": "Both",
    "Belum": "Not started", "Dalam Proses": "In progress",
    "Mencari": "Searching", "Dihubungi": "Contacted", "Ditempah": "Booked", "Selesai": "Done",
    "Belum Jawab": "No reply", "Hadir": "Attending", "Tidak Hadir": "Not attending", "Mungkin": "Maybe",
    "Keluarga": "Family", "Saudara-mara": "Relatives", "Kawan": "Friends", "Rakan Sekerja": "Colleagues",
    "Jiran": "Neighbours", "VIP / Kenamaan": "VIP", "Lain-lain": "Others",
    "Akad Nikah": "Solemnisation", "Resepsi": "Reception", "Nikah & Resepsi": "Nikah & Reception",
    "Bertandang": "Groom's reception",
    "12+ bulan": "12+ months", "9-12 bulan": "9-12 months", "6-9 bulan": "6-9 months",
    "3-6 bulan": "3-6 months", "1-3 bulan": "1-3 months", "2-4 minggu": "2-4 weeks",
    "Minggu Majlis": "Wedding week", "Selepas Majlis": "After the wedding",
    "Nikah": "Nikah", "Hantaran": "Hantaran", "Pengantin": "Bride & groom", "Media": "Media",
    "Jemputan": "Invitations", "Bajet": "Budget", "Vendor": "Vendor",
}


def col(name: str) -> str:
    return COL_EN.get(name, name) if en() else name


def val(v) -> str:
    if v is None:
        return ""
    return VAL_EN.get(v, str(v)) if en() else str(v)
