"""Default content for a Malaysian Muslim wedding (Walimatulurus).

Everything here is a starting template only; the couple edits it in the app.
Official requirements differ between states, so always confirm with the
Pejabat Agama Islam Daerah (PAID) / Majlis Agama Islam of the relevant state.
"""
from __future__ import annotations

import pandas as pd

NEGERI = [
    "Johor", "Kedah", "Kelantan", "Melaka", "Negeri Sembilan", "Pahang",
    "Perak", "Perlis", "Pulau Pinang", "Sabah", "Sarawak", "Selangor",
    "Terengganu", "W.P. Kuala Lumpur", "W.P. Labuan", "W.P. Putrajaya",
]

PIHAK = ["Lelaki", "Perempuan", "Bersama"]
STATUS_TUGASAN = ["Belum", "Dalam Proses", "Siap"]
STATUS_VENDOR = ["Mencari", "Dihubungi", "Ditempah", "Selesai"]
RSVP = ["Belum Jawab", "Hadir", "Tidak Hadir", "Mungkin"]
KATEGORI_TETAMU = ["Keluarga", "Saudara-mara", "Kawan", "Rakan Sekerja", "Jiran", "VIP / Kenamaan", "Lain-lain"]
MAJLIS = ["Akad Nikah", "Resepsi", "Nikah & Resepsi", "Bertandang"]
FASA = [
    "12+ bulan", "9-12 bulan", "6-9 bulan", "3-6 bulan",
    "1-3 bulan", "2-4 minggu", "Minggu Majlis", "Selepas Majlis",
]

# Columns that hold dates (stored as ISO text in SQLite)
DATE_COLS = {
    "checklist": ["Tarikh Sasaran"],
    "vendors": ["Tarikh Bayaran"],
    "documents": [],
    "savings": ["Bulan"],
    "receipts": ["Tarikh"],
}

DEFAULT_SETTINGS = {
    "pengantin_lelaki": "",
    "bapa_lelaki": "",
    "pengantin_perempuan": "",
    "bapa_perempuan": "",
    "ibu_perempuan": "",
    "tarikh_nikah": None,
    "masa_nikah": "09:00",
    "lokasi_nikah": "",
    "tarikh_resepsi": None,
    "masa_resepsi": "11:00 pagi - 4:00 petang",
    "lokasi_resepsi": "",
    "tarikh_bertandang": None,
    "lokasi_bertandang": "",
    "negeri": "Selangor",
    "bajet": 30000.0,
    "mas_kahwin": 0.0,
    "wang_hantaran": 0.0,
    "hashtag": "#NikahToJannah",
    "telefon_1": "",
    "telefon_2": "",
    # Links (Google Maps / Waze / reference pages)
    "pautan_nikah": "",
    "pautan_resepsi": "",
    "pautan_bertandang": "",
    "pautan_mas_kahwin": "",
    "pautan_hantaran": "",
    # Monthly savings plan (RM per month)
    "simpanan_lelaki": 1167.0,
    "simpanan_perempuan": 500.0,
    "simpanan_mula": None,
    # Address of the online app (for the QR code)
    "app_url": "https://nikahtojannah.streamlit.app",
}


def _df(rows: list[tuple], cols: list[str]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=cols)


# ---------------------------------------------------------------- checklist
CHECKLIST_COLS = ["Fasa", "Tugasan", "Pihak", "Tarikh Sasaran", "Siap", "Catatan", "Pautan"]

_CHECKLIST = [
    # 12+ bulan
    ("12+ bulan", "Istikharah & berbincang dengan keluarga", "Bersama", ""),
    ("12+ bulan", "Merisik (wakil keluarga lelaki bertanya khabar)", "Lelaki", "Bawa buah tangan"),
    ("12+ bulan", "Majlis meminang & bertunang (cincin tanda)", "Bersama", "Bincang tempoh bertunang"),
    ("12+ bulan", "Persetujuan wang hantaran, mas kahwin & bilangan dulang", "Bersama", "Ikut persetujuan kedua keluarga"),
    ("12+ bulan", "Tetapkan tarikh akad nikah, resepsi & bertandang", "Bersama", ""),
    ("12+ bulan", "Tetapkan bajet keseluruhan & mula menabung", "Bersama", ""),
    # 9-12 bulan
    ("9-12 bulan", "Tempah dewan / lokasi majlis", "Bersama", ""),
    ("9-12 bulan", "Tempah katering (pastikan sijil halal JAKIM/JAIN)", "Bersama", ""),
    ("9-12 bulan", "Tempah jurugambar & videografi", "Bersama", ""),
    ("9-12 bulan", "Tempah mak andam & pelamin", "Perempuan", ""),
    ("9-12 bulan", "Sediakan senarai tetamu awal", "Bersama", ""),
    # 6-9 bulan
    ("6-9 bulan", "Hadiri Kursus Pra-Perkahwinan Islam (wajib, kedua-dua)", "Bersama", "Simpan sijil kursus"),
    ("6-9 bulan", "Tempah / jahit baju nikah & baju resepsi", "Bersama", "Tema warna sedondon"),
    ("6-9 bulan", "Tempah kompang / silat pengantin / nasyid", "Bersama", "Pilihan"),
    ("6-9 bulan", "Pilih tema & warna majlis", "Bersama", ""),
    # 3-6 bulan
    ("3-6 bulan", "Ujian saringan HIV di Klinik Kesihatan (wajib, kedua-dua)", "Bersama", "Semak tempoh sah laku ikut negeri"),
    ("3-6 bulan", "Dapatkan pengesahan pemastautin (Imam / Penghulu / Ketua Kampung)", "Bersama", ""),
    ("3-6 bulan", "Hantar permohonan kebenaran berkahwin ke Pejabat Agama Islam Daerah", "Bersama", "Online jika disediakan negeri"),
    ("3-6 bulan", "Permohonan rentas negeri (jika pengantin dari negeri berlainan)", "Bersama", ""),
    ("3-6 bulan", "Tempah jurunikah / tetapkan tarikh nikah dengan PAID", "Bersama", ""),
    ("3-6 bulan", "Reka & tempah kad jemputan / e-kad", "Bersama", ""),
    ("3-6 bulan", "Tempah doorgift / bunga telur / cenderahati", "Bersama", ""),
    ("3-6 bulan", "Beli cincin nikah", "Lelaki", ""),
    # 1-3 bulan
    ("1-3 bulan", "Edar kad jemputan & e-kad", "Bersama", "Rekod dalam senarai tetamu"),
    ("1-3 bulan", "Beli barang hantaran & tempah gubahan dulang", "Bersama", "Bilangan dulang ganjil"),
    ("1-3 bulan", "Sahkan wali (wali nasab) & dua orang saksi lelaki", "Perempuan", "Wali hakim jika tiada wali nasab"),
    ("1-3 bulan", "Hafal & latih lafaz qabul", "Lelaki", "Rujuk tab Lafaz & Doa"),
    ("1-3 bulan", "Mohon cuti kahwin", "Bersama", ""),
    ("1-3 bulan", "Rancang bulan madu", "Bersama", ""),
    ("1-3 bulan", "Fitting baju pengantin", "Bersama", ""),
    # 2-4 minggu
    ("2-4 minggu", "Sahkan RSVP & jumlah pax dengan katering", "Bersama", ""),
    ("2-4 minggu", "Sediakan aturcara majlis & taklimat ahli keluarga", "Bersama", ""),
    ("2-4 minggu", "Sediakan wang mas kahwin & wang hantaran", "Lelaki", ""),
    ("2-4 minggu", "Lantik pengurus majlis / PIC setiap bahagian", "Bersama", ""),
    ("2-4 minggu", "Sediakan sampul duit / tetamu (salam kaut)", "Bersama", "Pilihan"),
    # Minggu Majlis
    ("Minggu Majlis", "Majlis doa selamat / tahlil / khatam Al-Quran", "Bersama", "Pilihan"),
    ("Minggu Majlis", "Malam berinai", "Bersama", "Pilihan"),
    ("Minggu Majlis", "Semak dokumen nikah (IC, sijil kursus, HIV, borang)", "Bersama", ""),
    ("Minggu Majlis", "Bayar baki vendor", "Bersama", ""),
    ("Minggu Majlis", "Akad nikah", "Bersama", ""),
    ("Minggu Majlis", "Majlis resepsi / bersanding", "Bersama", ""),
    # Selepas
    ("Selepas Majlis", "Ambil sijil & kad nikah dari Pejabat Agama", "Bersama", ""),
    ("Selepas Majlis", "Majlis bertandang (menyambut menantu)", "Lelaki", ""),
    ("Selepas Majlis", "Ucapan terima kasih kepada tetamu & petugas", "Bersama", ""),
    ("Selepas Majlis", "Kemas kini penama KWSP / Tabung Haji / insurans", "Bersama", ""),
    ("Selepas Majlis", "Kemas kini status perkahwinan (majikan, LHDN)", "Bersama", ""),
]


def default_checklist() -> pd.DataFrame:
    return _df([(f, t, p, None, False, c, "") for f, t, p, c in _CHECKLIST], CHECKLIST_COLS)


# ---------------------------------------------------------------- budget
BUDGET_COLS = ["Kategori", "Perkara", "Pihak", "Anggaran (RM)", "Sebenar (RM)", "Dibayar (RM)", "Catatan", "Pautan"]

_BUDGET = [
    ("Nikah", "Yuran pendaftaran & jurunikah", "Lelaki", 100),
    ("Nikah", "Kursus pra-perkahwinan (2 orang)", "Bersama", 400),
    ("Nikah", "Mas kahwin", "Lelaki", 300),
    ("Hantaran", "Wang hantaran", "Lelaki", 10000),
    ("Hantaran", "Barang & gubahan dulang", "Bersama", 2000),
    ("Hantaran", "Cincin nikah", "Lelaki", 1500),
    ("Majlis", "Dewan / lokasi", "Bersama", 3000),
    ("Majlis", "Katering", "Bersama", 12000),
    ("Majlis", "Pelamin & dekorasi", "Perempuan", 3500),
    ("Majlis", "PA sistem / kompang / nasyid", "Bersama", 800),
    ("Pengantin", "Mak andam & solekan", "Perempuan", 2500),
    ("Pengantin", "Baju nikah & resepsi", "Bersama", 2500),
    ("Media", "Jurugambar & videografi", "Bersama", 3500),
    ("Jemputan", "Kad jemputan / e-kad", "Bersama", 600),
    ("Jemputan", "Doorgift / bunga telur", "Bersama", 1500),
    ("Lain-lain", "Bulan madu", "Bersama", 4000),
    ("Lain-lain", "Kontingensi (5-10%)", "Bersama", 2000),
]


def default_budget() -> pd.DataFrame:
    return _df([(k, p, s, float(a), 0.0, 0.0, "", "") for k, p, s, a in _BUDGET], BUDGET_COLS)


# ---------------------------------------------------------------- guests
GUEST_COLS = ["Nama", "Pihak", "Kategori", "Telefon", "Pax", "Majlis", "RSVP", "Meja", "Kad Dihantar", "Catatan"]


def default_guests() -> pd.DataFrame:
    return pd.DataFrame({
        "Nama": pd.Series(dtype=object), "Pihak": pd.Series(dtype=object),
        "Kategori": pd.Series(dtype=object), "Telefon": pd.Series(dtype=object),
        "Pax": pd.Series(dtype="int64"), "Majlis": pd.Series(dtype=object),
        "RSVP": pd.Series(dtype=object), "Meja": pd.Series(dtype=object),
        "Kad Dihantar": pd.Series(dtype=bool), "Catatan": pd.Series(dtype=object),
    })


# ---------------------------------------------------------------- vendors
VENDOR_COLS = ["Kategori", "Nama Vendor", "Telefon", "Pakej", "Harga (RM)", "Deposit (RM)",
               "Tarikh Bayaran", "Status", "Halal / Patuh Syariah", "Catatan", "Pautan"]

_VENDOR_CATS = [
    "Dewan / Lokasi", "Katering", "Mak Andam", "Pelamin & Dekorasi", "Jurugambar",
    "Videografi", "Baju Pengantin", "Kad Jemputan", "Doorgift", "Gubahan Hantaran",
    "Kompang / Silat", "PA Sistem / Nasyid", "Kek Pengantin",
]


def default_vendors() -> pd.DataFrame:
    return _df([(c, "", "", "", 0.0, 0.0, None, "Mencari", False, "", "") for c in _VENDOR_CATS], VENDOR_COLS)


# ---------------------------------------------------------------- hantaran
HANTARAN_COLS = ["Bil", "Barang / Dulang", "Anggaran (RM)", "Sudah Dibeli", "Sudah Digubah", "Catatan", "Pautan"]

_HANTARAN = {
    "lelaki": [
        "Mas kahwin", "Wang hantaran", "Sirih junjung", "Cincin", "Set telekung & sejadah",
        "Al-Quran", "Kasut & beg tangan", "Set pakaian / kain", "Minyak wangi & kosmetik",
    ],
    "perempuan": [
        "Sirih junjung", "Baju Melayu / kain pelikat", "Sejadah & songkok", "Kasut",
        "Jam tangan", "Minyak wangi", "Kek", "Buah-buahan", "Kuih tradisional (wajik / dodol)",
        "Coklat", "Set penjagaan diri",
    ],
}


def default_hantaran(side: str) -> pd.DataFrame:
    return _df([(i + 1, b, 0.0, False, False, "", "") for i, b in enumerate(_HANTARAN[side])], HANTARAN_COLS)


# ---------------------------------------------------------------- aturcara
ATURCARA_COLS = ["Masa", "Acara", "PIC", "Catatan"]

_ATURCARA = {
    "nikah": [
        ("08:30", "Ketibaan rombongan pengantin lelaki"),
        ("08:45", "Penyerahan dulang hantaran"),
        ("09:00", "Semakan dokumen & taklimat oleh jurunikah"),
        ("09:10", "Bacaan khutbah nikah"),
        ("09:20", "Lafaz ijab & qabul"),
        ("09:25", "Lafaz ta'liq & menandatangani dokumen"),
        ("09:35", "Bacaan doa"),
        ("09:45", "Upacara membatalkan air sembahyang (sarung cincin)"),
        ("10:00", "Sesi bergambar & jamuan"),
    ],
    "resepsi": [
        ("11:00", "Majlis bermula / ketibaan tetamu"),
        ("12:30", "Ketibaan pengantin (paluan kompang)"),
        ("12:40", "Persembahan silat pengantin (pilihan)"),
        ("12:50", "Pengantin di pelamin"),
        ("13:00", "Bacaan doa selamat"),
        ("13:10", "Makan beradab"),
        ("14:00", "Sesi bergambar bersama keluarga & tetamu"),
        ("16:00", "Majlis bersurai"),
    ],
}


def default_aturcara(kind: str) -> pd.DataFrame:
    return _df([(m, a, "", "") for m, a in _ATURCARA[kind]], ATURCARA_COLS)


# ---------------------------------------------------------------- documents
DOC_COLS = ["Dokumen", "Pihak", "Status", "Catatan", "Pautan"]

_DOCS = [
    ("Borang permohonan kebenaran berkahwin", "Bersama", ""),
    ("Salinan kad pengenalan (pengantin, wali & saksi)", "Bersama", ""),
    ("Gambar berukuran passport", "Bersama", "Bilangan ikut keperluan negeri"),
    ("Sijil Kursus Pra-Perkahwinan Islam", "Bersama", ""),
    ("Keputusan ujian saringan HIV", "Bersama", ""),
    ("Pengesahan pemastautin", "Bersama", "Imam / Penghulu / Ketua Kampung"),
    ("Surat kebenaran rentas negeri", "Bersama", "Jika berlainan negeri"),
    ("Surat akuan bujang / sijil cerai / sijil kematian pasangan", "Bersama", "Jika berkaitan"),
    ("Surat kebenaran majikan (anggota keselamatan)", "Lelaki", "Jika berkaitan"),
    ("Salinan sijil kelahiran / dokumen wali", "Perempuan", ""),
]


def default_documents() -> pd.DataFrame:
    return _df([(d, p, "Belum", c, "") for d, p, c in _DOCS], DOC_COLS)


# ---------------------------------------------------------------- savings
SAVINGS_COLS = ["Bulan", "Pihak", "Jumlah (RM)", "Catatan"]


def default_savings() -> pd.DataFrame:
    return pd.DataFrame({"Bulan": pd.Series(dtype=object), "Pihak": pd.Series(dtype=object),
                         "Jumlah (RM)": pd.Series(dtype=float), "Catatan": pd.Series(dtype=object)})


# ---------------------------------------------------------------- receipts / invoices
RECEIPT_SECTIONS = ["Bajet", "Vendor", "Hantaran", "Lain-lain"]
RECEIPT_COLS = ["Tarikh", "Bahagian", "Perkara", "Jumlah (RM)", "Nama Fail", "Fail", "Catatan"]


def default_receipts() -> pd.DataFrame:
    return pd.DataFrame({"Tarikh": pd.Series(dtype=object), "Bahagian": pd.Series(dtype=object),
                         "Perkara": pd.Series(dtype=object), "Jumlah (RM)": pd.Series(dtype=float),
                         "Nama Fail": pd.Series(dtype=object), "Fail": pd.Series(dtype=object),
                         "Catatan": pd.Series(dtype=object)})


# ---------------------------------------------------------------- RSVP from guests (append-only)
KEHADIRAN = ["Hadir", "Tidak Hadir", "Mungkin"]
RSVP_FORM_COLS = ["ID", "Masa", "Nama", "Telefon", "Pax", "Kehadiran", "Ucapan", "Diproses"]


def default_rsvp() -> pd.DataFrame:
    return pd.DataFrame({"ID": pd.Series(dtype=object), "Masa": pd.Series(dtype=object),
                         "Nama": pd.Series(dtype=object), "Telefon": pd.Series(dtype=object),
                         "Pax": pd.Series(dtype="int64"), "Kehadiran": pd.Series(dtype=object),
                         "Ucapan": pd.Series(dtype=object), "Diproses": pd.Series(dtype=bool)})


# ---------------------------------------------------------------- texts
DOA_PENGANTIN_AR = "بَارَكَ اللَّهُ لَكَ وَبَارَكَ عَلَيْكَ وَجَمَعَ بَيْنَكُمَا فِي خَيْرٍ"
DOA_PENGANTIN_RUMI = "Bārakallāhu laka wa bāraka ‘alaika wa jama‘a bainakumā fī khair"
DOA_PENGANTIN_MAKNA = (
    "Semoga Allah memberkatimu, melimpahkan keberkatan ke atasmu, "
    "dan menghimpunkan kamu berdua dalam kebaikan. (HR Abu Daud & at-Tirmizi)"
)
BASMALAH = "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ"
