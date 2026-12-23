"""SQLite database layer for Rukum Sharia (Khums & Zakat platform)."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from core.auth import hash_password, verify_password


DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "rukum_sharia.db"


class Database:
    """Thread-safe SQLite repository for Khums, Zakat, and Marja profiles."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    email TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    name TEXT NOT NULL,
                    marja_id TEXT NOT NULL DEFAULT 'sistani',
                    currency TEXT NOT NULL DEFAULT 'Rs.',
                    is_sayyid INTEGER NOT NULL DEFAULT 0,
                    khums_day_label TEXT NOT NULL DEFAULT '1st Muharram / Custom',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS khums_years (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    year_label TEXT NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    calendar_type TEXT NOT NULL DEFAULT 'Gregorian',
                    cleared_capital_carryover REAL NOT NULL DEFAULT 0.0,
                    status TEXT NOT NULL DEFAULT 'Open',
                    notes TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS khums_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    khums_year_id INTEGER NOT NULL,
                    khums_category TEXT NOT NULL,
                    subcategory TEXT NOT NULL,
                    title TEXT NOT NULL,
                    amount REAL NOT NULL DEFAULT 0.0,
                    cleared_principal REAL NOT NULL DEFAULT 0.0,
                    item_nature TEXT NOT NULL DEFAULT 'Asset',
                    acquired_via TEXT NOT NULL DEFAULT 'Earned Income',
                    is_commercial INTEGER NOT NULL DEFAULT 0,
                    is_used_for_living INTEGER NOT NULL DEFAULT 0,
                    is_locked_retirement INTEGER NOT NULL DEFAULT 0,
                    extraction_cost REAL NOT NULL DEFAULT 0.0,
                    notes TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (khums_year_id) REFERENCES khums_years(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS khums_payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    khums_year_id INTEGER NOT NULL,
                    payment_date TEXT NOT NULL,
                    portion TEXT NOT NULL,
                    amount REAL NOT NULL,
                    recipient_or_wakil TEXT NOT NULL,
                    receipt_ref TEXT DEFAULT '',
                    ijazah_note TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (khums_year_id) REFERENCES khums_years(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS zakat_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    zakat_type TEXT NOT NULL,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    quantity REAL NOT NULL DEFAULT 0.0,
                    unit TEXT NOT NULL DEFAULT '',
                    unit_price REAL NOT NULL DEFAULT 0.0,
                    irrigation_type TEXT DEFAULT 'Natural',
                    nisab_met INTEGER NOT NULL DEFAULT 0,
                    zakat_due_description TEXT NOT NULL DEFAULT '',
                    zakat_due_cash REAL NOT NULL DEFAULT 0.0,
                    household_count INTEGER NOT NULL DEFAULT 1,
                    staple_food TEXT DEFAULT '',
                    notes TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS zakat_payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    zakat_type TEXT NOT NULL,
                    payment_date TEXT NOT NULL,
                    masraf_category TEXT NOT NULL,
                    amount REAL NOT NULL,
                    recipient_name TEXT NOT NULL,
                    recipient_is_sayyid INTEGER NOT NULL DEFAULT 0,
                    notes TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
                );
                """
            )
            cols = [r["name"] for r in conn.execute("PRAGMA table_info(profiles)").fetchall()]
            if "user_id" not in cols:
                conn.execute("ALTER TABLE profiles ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE")

    # ---------------- Users & Authentication ----------------
    def register_user(
        self,
        username: str,
        email: str,
        full_name: str,
        password: str,
    ) -> Dict[str, Any]:
        uname = username.strip().lower()
        mail = email.strip().lower()
        fname = full_name.strip()
        pw_hash, salt = hash_password(password)
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT id, username, email FROM users WHERE username = ? OR email = ?",
                (uname, mail),
            ).fetchone()
            if existing:
                if existing["username"] == uname:
                    raise ValueError("Username is already taken.")
                raise ValueError("Email is already registered.")
            cur = conn.execute(
                """
                INSERT INTO users (username, email, full_name, password_hash, salt, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (uname, mail, fname, pw_hash, salt, now),
            )
            user_id = int(cur.lastrowid)
        self.ensure_user_default_profile(user_id)
        user = self.get_user(user_id)
        assert user is not None
        return user

    def authenticate_user(self, username_or_email: str, password: str) -> Optional[Dict[str, Any]]:
        ident = username_or_email.strip().lower()
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ? OR email = ?",
                (ident, ident),
            ).fetchone()
            if not row:
                return None
            if not verify_password(password, row["password_hash"], row["salt"]):
                return None
            user = dict(row)
            user.pop("password_hash", None)
            user.pop("salt", None)
            return user

    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, username, email, full_name, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def update_user_password(self, user_id: int, current_password: str, new_password: str) -> bool:
        with self.connect() as conn:
            row = conn.execute("SELECT password_hash, salt FROM users WHERE id = ?", (user_id,)).fetchone()
            if not row or not verify_password(current_password, row["password_hash"], row["salt"]):
                return False
            new_hash, new_salt = hash_password(new_password)
            conn.execute(
                "UPDATE users SET password_hash = ?, salt = ? WHERE id = ?",
                (new_hash, new_salt, user_id),
            )
            return True

    def ensure_user_default_profile(self, user_id: int) -> None:
        profiles = self.list_profiles(user_id=user_id)
        if not profiles:
            pid = self.create_profile(
                name="Primary Household",
                marja_id="sistani",
                currency="Rs.",
                is_sayyid=False,
                khums_day_label="1st of Muharram / Annual Cycle",
                user_id=user_id,
            )
            today = date.today()
            self.create_khums_year(
                profile_id=pid,
                year_label=f"Khums Year {today.year}",
                start_date=f"{today.year}-01-01",
                end_date=f"{today.year}-12-31",
                calendar_type="Gregorian",
                cleared_capital_carryover=0.0,
                notes="Initial Khums calculation cycle",
            )

    def ensure_default_profile(self) -> None:
        profiles = self.list_profiles()
        if not profiles:
            pid = self.create_profile(
                name="Primary Household",
                marja_id="sistani",
                currency="Rs.",
                is_sayyid=False,
                khums_day_label="1st of Muharram / Annual Cycle",
            )
            today = date.today()
            start = f"{today.year}-01-01"
            end = f"{today.year}-12-31"
            self.create_khums_year(
                profile_id=pid,
                year_label=f"Khums Year {today.year}",
                start_date=start,
                end_date=end,
                calendar_type="Gregorian",
                cleared_capital_carryover=0.0,
                notes="Initial Khums calculation cycle",
            )

    # ---------------- Profiles ----------------
    def list_profiles(self, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            if user_id is not None:
                rows = conn.execute(
                    "SELECT * FROM profiles WHERE user_id = ? ORDER BY id ASC",
                    (user_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM profiles ORDER BY id ASC").fetchall()
            return [dict(r) for r in rows]

    def get_profile(self, profile_id: int) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
            return dict(row) if row else None

    def create_profile(
        self,
        name: str,
        marja_id: str = "sistani",
        currency: str = "Rs.",
        is_sayyid: bool = False,
        khums_day_label: str = "Annual Cycle",
        user_id: Optional[int] = None,
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO profiles (user_id, name, marja_id, currency, is_sayyid, khums_day_label, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, name.strip(), marja_id, currency, int(is_sayyid), khums_day_label, now),
            )
            return int(cur.lastrowid)

    def update_profile(
        self,
        profile_id: int,
        name: str,
        marja_id: str,
        currency: str,
        is_sayyid: bool,
        khums_day_label: str,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE profiles
                SET name = ?, marja_id = ?, currency = ?, is_sayyid = ?, khums_day_label = ?
                WHERE id = ?
                """,
                (name.strip(), marja_id, currency, int(is_sayyid), khums_day_label, profile_id),
            )

    def delete_profile(self, profile_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))

    # ---------------- Khums Years ----------------
    def list_khums_years(self, profile_id: int) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM khums_years WHERE profile_id = ? ORDER BY id DESC",
                (profile_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def create_khums_year(
        self,
        profile_id: int,
        year_label: str,
        start_date: str,
        end_date: str,
        calendar_type: str = "Gregorian",
        cleared_capital_carryover: float = 0.0,
        notes: str = "",
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO khums_years
                (profile_id, year_label, start_date, end_date, calendar_type, cleared_capital_carryover, status, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'Open', ?, ?)
                """,
                (
                    profile_id,
                    year_label.strip(),
                    start_date,
                    end_date,
                    calendar_type,
                    float(cleared_capital_carryover),
                    notes,
                    now,
                ),
            )
            return int(cur.lastrowid)

    def update_khums_year_status(self, year_id: int, status: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE khums_years SET status = ? WHERE id = ?", (status, year_id))

    def update_khums_year_carryover(self, year_id: int, carryover: float) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE khums_years SET cleared_capital_carryover = ? WHERE id = ?",
                (float(carryover), year_id),
            )

    def update_khums_year(
        self,
        year_id: int,
        year_label: str,
        start_date: str,
        end_date: str,
        calendar_type: str,
        cleared_capital_carryover: float,
        status: str,
        notes: str = "",
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE khums_years
                SET year_label = ?, start_date = ?, end_date = ?, calendar_type = ?,
                    cleared_capital_carryover = ?, status = ?, notes = ?
                WHERE id = ?
                """,
                (
                    year_label.strip(),
                    start_date,
                    end_date,
                    calendar_type,
                    float(cleared_capital_carryover),
                    status,
                    notes,
                    year_id,
                ),
            )

    def delete_khums_year(self, year_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM khums_years WHERE id = ?", (year_id,))

    # ---------------- Khums Items ----------------
    def list_khums_items(self, khums_year_id: int) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM khums_items WHERE khums_year_id = ? ORDER BY id DESC",
                (khums_year_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_khums_item(
        self,
        khums_year_id: int,
        khums_category: str,
        subcategory: str,
        title: str,
        amount: float,
        cleared_principal: float = 0.0,
        item_nature: str = "Asset",
        acquired_via: str = "Earned Income",
        is_commercial: bool = False,
        is_used_for_living: bool = False,
        is_locked_retirement: bool = False,
        extraction_cost: float = 0.0,
        notes: str = "",
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO khums_items (
                    khums_year_id, khums_category, subcategory, title, amount,
                    cleared_principal, item_nature, acquired_via, is_commercial,
                    is_used_for_living, is_locked_retirement, extraction_cost, notes, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    khums_year_id,
                    khums_category,
                    subcategory,
                    title.strip(),
                    float(amount),
                    float(cleared_principal),
                    item_nature,
                    acquired_via,
                    int(is_commercial),
                    int(is_used_for_living),
                    int(is_locked_retirement),
                    float(extraction_cost),
                    notes,
                    now,
                ),
            )
            return int(cur.lastrowid)

    def update_khums_item(
        self,
        item_id: int,
        subcategory: str,
        title: str,
        amount: float,
        cleared_principal: float,
        item_nature: str,
        acquired_via: str,
        is_commercial: bool,
        is_used_for_living: bool,
        is_locked_retirement: bool,
        extraction_cost: float = 0.0,
        notes: str = "",
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE khums_items
                SET subcategory = ?, title = ?, amount = ?, cleared_principal = ?,
                    item_nature = ?, acquired_via = ?, is_commercial = ?,
                    is_used_for_living = ?, is_locked_retirement = ?,
                    extraction_cost = ?, notes = ?
                WHERE id = ?
                """,
                (
                    subcategory,
                    title.strip(),
                    float(amount),
                    float(cleared_principal),
                    item_nature,
                    acquired_via,
                    int(is_commercial),
                    int(is_used_for_living),
                    int(is_locked_retirement),
                    float(extraction_cost),
                    notes,
                    item_id,
                ),
            )

    def delete_khums_item(self, item_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM khums_items WHERE id = ?", (item_id,))

    # ---------------- Khums Payments ----------------
    def list_khums_payments(self, khums_year_id: int) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM khums_payments WHERE khums_year_id = ? ORDER BY payment_date DESC, id DESC",
                (khums_year_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_khums_payment(
        self,
        khums_year_id: int,
        payment_date: str,
        portion: str,
        amount: float,
        recipient_or_wakil: str,
        receipt_ref: str = "",
        ijazah_note: str = "",
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO khums_payments
                (khums_year_id, payment_date, portion, amount, recipient_or_wakil, receipt_ref, ijazah_note, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    khums_year_id,
                    payment_date,
                    portion,
                    float(amount),
                    recipient_or_wakil.strip(),
                    receipt_ref.strip(),
                    ijazah_note.strip(),
                    now,
                ),
            )
            return int(cur.lastrowid)

    def update_khums_payment(
        self,
        payment_id: int,
        payment_date: str,
        portion: str,
        amount: float,
        recipient_or_wakil: str,
        receipt_ref: str = "",
        ijazah_note: str = "",
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE khums_payments
                SET payment_date = ?, portion = ?, amount = ?, recipient_or_wakil = ?,
                    receipt_ref = ?, ijazah_note = ?
                WHERE id = ?
                """,
                (
                    payment_date,
                    portion,
                    float(amount),
                    recipient_or_wakil.strip(),
                    receipt_ref.strip(),
                    ijazah_note.strip(),
                    payment_id,
                ),
            )

    def delete_khums_payment(self, payment_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM khums_payments WHERE id = ?", (payment_id,))

    # ---------------- Zakat Records ----------------
    def list_zakat_records(self, profile_id: int) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM zakat_records WHERE profile_id = ? ORDER BY id DESC",
                (profile_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_zakat_record(
        self,
        profile_id: int,
        zakat_type: str,
        category: str,
        title: str,
        quantity: float,
        unit: str,
        unit_price: float,
        irrigation_type: str,
        nisab_met: bool,
        zakat_due_description: str,
        zakat_due_cash: float,
        household_count: int = 1,
        staple_food: str = "",
        notes: str = "",
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO zakat_records (
                    profile_id, zakat_type, category, title, quantity, unit, unit_price,
                    irrigation_type, nisab_met, zakat_due_description, zakat_due_cash,
                    household_count, staple_food, notes, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile_id,
                    zakat_type,
                    category,
                    title.strip(),
                    float(quantity),
                    unit,
                    float(unit_price),
                    irrigation_type,
                    int(nisab_met),
                    zakat_due_description,
                    float(zakat_due_cash),
                    int(household_count),
                    staple_food,
                    notes,
                    now,
                ),
            )
            return int(cur.lastrowid)

    def update_zakat_record(
        self,
        record_id: int,
        title: str,
        quantity: float,
        unit_price: float,
        zakat_due_cash: float,
        notes: str = "",
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE zakat_records
                SET title = ?, quantity = ?, unit_price = ?, zakat_due_cash = ?, notes = ?
                WHERE id = ?
                """,
                (title.strip(), float(quantity), float(unit_price), float(zakat_due_cash), notes, record_id),
            )

    def delete_zakat_record(self, record_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM zakat_records WHERE id = ?", (record_id,))

    # ---------------- Zakat Payments ----------------
    def list_zakat_payments(self, profile_id: int) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM zakat_payments WHERE profile_id = ? ORDER BY payment_date DESC, id DESC",
                (profile_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_zakat_payment(
        self,
        profile_id: int,
        zakat_type: str,
        payment_date: str,
        masraf_category: str,
        amount: float,
        recipient_name: str,
        recipient_is_sayyid: bool = False,
        notes: str = "",
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO zakat_payments
                (profile_id, zakat_type, payment_date, masraf_category, amount, recipient_name, recipient_is_sayyid, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile_id,
                    zakat_type,
                    payment_date,
                    masraf_category,
                    float(amount),
                    recipient_name.strip(),
                    int(recipient_is_sayyid),
                    notes,
                    now,
                ),
            )
            return int(cur.lastrowid)

    def update_zakat_payment(
        self,
        payment_id: int,
        zakat_type: str,
        payment_date: str,
        masraf_category: str,
        amount: float,
        recipient_name: str,
        recipient_is_sayyid: bool = False,
        notes: str = "",
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE zakat_payments
                SET zakat_type = ?, payment_date = ?, masraf_category = ?, amount = ?,
                    recipient_name = ?, recipient_is_sayyid = ?, notes = ?
                WHERE id = ?
                """,
                (
                    zakat_type,
                    payment_date,
                    masraf_category,
                    float(amount),
                    recipient_name.strip(),
                    int(recipient_is_sayyid),
                    notes,
                    payment_id,
                ),
            )

    def delete_zakat_payment(self, payment_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM zakat_payments WHERE id = ?", (payment_id,))
