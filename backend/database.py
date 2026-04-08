"""
Excel‑based data store — replaces SQLAlchemy + PostgreSQL/MySQL.

All data is stored in a single data.xlsx file with one sheet per "table":
  Students, AttendanceLogs, SpoofAttempts, Schedules
"""

import json
import threading
from datetime import date, datetime, time
from pathlib import Path
from typing import Any, Dict, List, Optional

import openpyxl

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data.xlsx"

_lock = threading.Lock()

STUDENT_COLS = [
    "id", "name", "roll_number", "class", "section", "email",
    "photo_path", "face_encoding", "created_at",
]
ATTENDANCE_COLS = [
    "id", "student_id", "date", "check_in_time", "check_out_time",
    "status", "confidence_score", "snapshot_path", "is_spoof_attempt",
    "created_at",
]
SPOOF_COLS = ["id", "timestamp", "snapshot_path", "confidence", "created_at"]
SCHEDULE_COLS = [
    "id", "class", "section", "start_time", "late_threshold",
    "early_leave_threshold",
]


def _serialize(val: Any) -> Any:
    """Convert Python value to Excel‑safe value."""
    if isinstance(val, (datetime, date, time)):
        return val
    if val is None:
        return None
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float, str)):
        return val
    return str(val)


def _deserialize(val: Any, col: str) -> Any:
    """Convert Excel cell back to proper Python type."""
    if val is None:
        return None
    if col in ("id", "student_id"):
        return int(val)
    if col == "face_encoding":
        return json.loads(val)
    if col in ("confidence_score", "confidence"):
        return float(val)
    if col == "is_spoof_attempt":
        return bool(val)
    if col in ("created_at", "timestamp", "check_in_time", "check_out_time"):
        if isinstance(val, str):
            try:
                return datetime.fromisoformat(val)
            except ValueError:
                return None
    if col == "date":
        if isinstance(val, datetime):
            return val.date()
        if isinstance(val, date) and not isinstance(val, datetime):
            return val
    if col in ("start_time", "late_threshold", "early_leave_threshold"):
        if isinstance(val, datetime):
            return val.time()
        if isinstance(val, time):
            return val
        if isinstance(val, str):
            try:
                return datetime.fromisoformat(val).time()
            except ValueError:
                return None
    return val


class ExcelStore:
    """
    In‑memory store backed by data.xlsx.
    All reads go to memory, writes are persisted on commit.
    """

    _instance: Optional["ExcelStore"] = None
    _init_lock = threading.Lock()

    def __init__(self):
        self._ensure_file()
        self._load()
        self._next_ids = {
            "Students": max((r["id"] for r in self._students), default=0) + 1,
            "AttendanceLogs": max((r["id"] for r in self._attendance), default=0) + 1,
            "SpoofAttempts": max((r["id"] for r in self._spooft), default=0) + 1,
            "Schedules": max((r["id"] for r in self._schedules), default=0) + 1,
        }

    # ── Properties for sheet data ─────────────────────────────
    @property
    def students(self) -> List[Dict[str, Any]]:
        return self._students

    @property
    def attendance(self) -> List[Dict[str, Any]]:
        return self._attendance

    @property
    def spooft(self) -> List[Dict[str, Any]]:
        return self._spooft

    @property
    def schedules(self) -> List[Dict[str, Any]]:
        return self._schedules

    # ── Id generation ─────────────────────────────────────────
    def _new_id(self, table: str) -> int:
        sid = self._next_ids[table]
        self._next_ids[table] += 1
        return sid

    # ── Persistence ───────────────────────────────────────────
    @staticmethod
    def _ensure_file() -> None:
        if DATA_FILE.exists():
            return
        wb = openpyxl.Workbook()
        wb.remove(wb.active)
        for name, cols in [
            ("Students", STUDENT_COLS),
            ("AttendanceLogs", ATTENDANCE_COLS),
            ("SpoofAttempts", SPOOF_COLS),
            ("Schedules", SCHEDULE_COLS),
        ]:
            ws = wb.create_sheet(title=name)
            for ci, c in enumerate(cols, 1):
                ws.cell(row=1, column=ci, value=c)
        wb.save(str(DATA_FILE))

    def _load(self) -> None:
        wb = openpyxl.load_workbook(str(DATA_FILE), data_only=True)
        self._students = self._read_sheet(wb, "Students", STUDENT_COLS)
        self._attendance = self._read_sheet(wb, "AttendanceLogs", ATTENDANCE_COLS)
        self._spooft = self._read_sheet(wb, "SpoofAttempts", SPOOF_COLS)
        self._schedules = self._read_sheet(wb, "Schedules", SCHEDULE_COLS)
        wb.close()

    def save(self) -> None:
        with _lock:
            wb = openpyxl.Workbook()
            wb.remove(wb.active)
            for name, cols, data in [
                ("Students", STUDENT_COLS, self._students),
                ("AttendanceLogs", ATTENDANCE_COLS, self._attendance),
                ("SpoofAttempts", SPOOF_COLS, self._spooft),
                ("Schedules", SCHEDULE_COLS, self._schedules),
            ]:
                ws = wb.create_sheet(title=name)
                for ci, c in enumerate(cols, 1):
                    ws.cell(row=1, column=ci, value=c)
                for ri, row in enumerate(data, 2):
                    for ci, c in enumerate(cols, 1):
                        ws.cell(row=ri, column=ci, value=_serialize(row.get(c)))
            wb.save(str(DATA_FILE))

    # ── Helpers ───────────────────────────────────────────────
    @staticmethod
    def _read_sheet(wb, name: str, cols) -> List[Dict]:
        if name not in wb.sheetnames:
            return []
        ws = wb[name]
        rows = []
        for ri in range(2, ws.max_row + 1):
            d = {}
            for ci, c in enumerate(cols, 1):
                raw = ws.cell(row=ri, column=ci).value
                d[c] = _deserialize(raw, c)
            rows.append(d)
        return rows


# ── Module‑level singleton ──────────────────────────────────
_store: Optional[ExcelStore] = None

def get_store() -> ExcelStore:
    global _store
    if _store is None:
        with ExcelStore._init_lock:
            if _store is None:
                _store = ExcelStore()
    return _store

def get_db():
    """FastAPI dependency that yields the store."""
    s = get_store()
    # Reset auto‑IDs to avoid collisions after concurrent changes
    s._next_ids = {
        "Students": max((r["id"] for r in s.students), default=0) + 1,
        "AttendanceLogs": max((r["id"] for r in s.attendance), default=0) + 1,
        "SpoofAttempts": max((r["id"] for r in s.spooft), default=0) + 1,
        "Schedules": max((r["id"] for r in s.schedules), default=0) + 1,
    }
    return s

class SessionLocal:
    """Callable returning a store instance (kept for compatibility)."""
    def __call__(self):
        return get_store()

def ensure_file():
    """Create data.xlsx and seed a default schedule if missing."""
    ExcelStore._ensure_file()
    store = get_store()
    if not store.schedules:
        store.schedules.append({
            "id": store._new_id("Schedules"),
            "class": "All",
            "section": None,
            "start_time": time(8, 30),
            "late_threshold": time(9, 0),
            "early_leave_threshold": time(15, 0),
        })
        store.save()
