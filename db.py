"""Storage for Nikah To Jannah.

* Online: Postgres (e.g. Supabase) when `database_url` is set in Streamlit secrets
  or the DATABASE_URL environment variable.
* Local: SQLite file data/wedding.db otherwise.

Each planner section is one table, read into a pandas DataFrame, edited in the
UI, then written back whole (simple and robust for a single-couple planner).
Reads are cached and the cache is cleared on every write.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
import sqlalchemy as sa
import streamlit as st

import templates as T

DATA_DIR = Path(__file__).parent / "data"
DB_PATH = DATA_DIR / "wedding.db"

# table name -> default DataFrame factory
DEFAULTS = {
    "checklist": T.default_checklist,
    "budget": T.default_budget,
    "guests": T.default_guests,
    "vendors": T.default_vendors,
    "hantaran_lelaki": lambda: T.default_hantaran("lelaki"),
    "hantaran_perempuan": lambda: T.default_hantaran("perempuan"),
    "aturcara_nikah": lambda: T.default_aturcara("nikah"),
    "aturcara_resepsi": lambda: T.default_aturcara("resepsi"),
    "documents": T.default_documents,
    "savings": T.default_savings,
    "receipts": T.default_receipts,
    "rsvp": T.default_rsvp,
}


def _secret(name: str) -> str | None:
    try:
        return st.secrets.get(name)
    except Exception:  # no secrets file (local use)
        return None


def _db_url() -> sa.URL:
    url = _secret("database_url") or os.environ.get("DATABASE_URL")
    if not url:
        DATA_DIR.mkdir(exist_ok=True)
        return sa.make_url(f"sqlite:///{DB_PATH.as_posix()}")
    # Use the psycopg (v3) driver for "postgres://" / "postgresql://" URLs
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg://" + url[len(prefix):]
    parsed = sa.make_url(url)
    # A separate password secret may contain any characters (no URL-escaping needed)
    password = _secret("database_password") or os.environ.get("DATABASE_PASSWORD")
    if password:
        parsed = parsed.set(password=password)
    return parsed


@st.cache_resource
def engine() -> sa.Engine:
    url = _db_url()
    # Server-side prepared statements break behind Supabase's connection pooler
    args = {"prepare_threshold": None} if url.drivername == "postgresql+psycopg" else {}
    return sa.create_engine(url, pool_pre_ping=True, connect_args=args)


def is_online() -> bool:
    return engine().dialect.name != "sqlite"


def _clear_cache() -> None:
    _load_raw.clear()
    _settings_raw.clear()


@st.cache_resource
def init_db() -> bool:
    """Create the settings table and any missing planner tables (once per server)."""
    eng = engine()
    with eng.begin() as c:
        c.execute(sa.text("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)"))
    existing = set(sa.inspect(eng).get_table_names())
    for name, factory in DEFAULTS.items():
        if name not in existing:
            with eng.begin() as c:
                factory().to_sql(name, c, index=False)
    return True


@st.cache_data(ttl="10m", max_entries=50, show_spinner=False)
def _load_raw(name: str) -> pd.DataFrame:
    with engine().connect() as c:
        return pd.read_sql(sa.text(f'SELECT * FROM "{name}"'), c)


def load(name: str) -> pd.DataFrame:
    df = _load_raw(name).copy()
    # Restore column types the UI editors expect
    template = DEFAULTS[name]()
    date_cols = T.DATE_COLS.get(name, [])
    for col in template.columns:
        if col not in df.columns:
            df[col] = None
        if col in date_cols:
            parsed = pd.to_datetime(df[col], errors="coerce")
            df[col] = pd.Series([x.date() if pd.notna(x) else None for x in parsed],
                                index=df.index, dtype=object)
        elif template[col].dtype == bool:
            df[col] = df[col].fillna(0).astype(bool)
        elif pd.api.types.is_numeric_dtype(template[col].dtype):
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
            if pd.api.types.is_integer_dtype(template[col].dtype):
                df[col] = df[col].astype("int64")
        else:
            df[col] = df[col].astype(object).where(df[col].notna(), None)
    return df[list(template.columns)].reset_index(drop=True)


def save(name: str, df: pd.DataFrame) -> None:
    df = _iso_dates(name, df.copy())
    # Drop rows that are completely empty (e.g. a blank row added by mistake)
    df = df.dropna(how="all")
    # Ensure column types survive an empty table (Postgres needs them to create columns)
    template = DEFAULTS[name]()
    for col in template.columns:
        if col in df.columns and df[col].isna().all() and template[col].dtype == bool:
            df[col] = df[col].astype(bool)
    with engine().begin() as c:  # one transaction: drop + recreate + insert
        df.to_sql(name, c, index=False, if_exists="replace")
    _clear_cache()


def _iso_dates(name: str, df: pd.DataFrame) -> pd.DataFrame:
    for col in T.DATE_COLS.get(name, []):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.strftime("%Y-%m-%d")
    return df


def insert_row(name: str, values: dict) -> None:
    """Append one row with a plain INSERT (safe when several people write at once)."""
    df = pd.DataFrame([{c: values.get(c) for c in DEFAULTS[name]().columns}])
    with engine().begin() as c:
        _iso_dates(name, df).to_sql(name, c, index=False, if_exists="append")
    _clear_cache()


def set_by_id(name: str, row_id: str, col: str, value) -> None:
    """Change one cell of a table that has an "ID" column, without rewriting the table."""
    with engine().begin() as c:
        c.execute(sa.text(f'UPDATE "{name}" SET "{col}" = :v WHERE "ID" = :id'), {"v": value, "id": row_id})
    _clear_cache()


def delete_by_id(name: str, row_id: str) -> None:
    with engine().begin() as c:
        c.execute(sa.text(f'DELETE FROM "{name}" WHERE "ID" = :id'), {"id": row_id})
    _clear_cache()


def update_row(name: str, idx: int, values: dict) -> None:
    df = load(name)
    if idx not in df.index:
        return
    for col, val in values.items():
        df.at[idx, col] = val
    save(name, df)


def delete_row(name: str, idx: int) -> None:
    df = load(name)
    save(name, df.drop(index=idx, errors="ignore"))


def append_row(name: str, values: dict) -> None:
    df = load(name)
    new = pd.DataFrame([{c: values.get(c) for c in df.columns}])
    save(name, new if df.empty else pd.concat([df, new], ignore_index=True))


def reset(name: str) -> None:
    save(name, DEFAULTS[name]())


@st.cache_data(ttl="10m", show_spinner=False)
def _settings_raw() -> dict:
    with engine().connect() as c:
        rows = c.execute(sa.text("SELECT key, value FROM settings")).fetchall()
    return {k: json.loads(v) for k, v in rows}


def get_settings() -> dict:
    out = dict(T.DEFAULT_SETTINGS)
    out.update(_settings_raw())
    return out


def save_settings(values: dict) -> None:
    with engine().begin() as c:
        for k, v in values.items():
            c.execute(sa.text("DELETE FROM settings WHERE key = :k"), {"k": k})
            c.execute(sa.text("INSERT INTO settings (key, value) VALUES (:k, :v)"), {"k": k, "v": json.dumps(v)})
    _clear_cache()
