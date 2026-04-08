"""
CRUD operations using ExcelStore.
All functions receive an ExcelStore as their first argument.
"""

import json
import os
import shutil
from datetime import date, datetime, time as dtime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

import config
from face_engine import FaceEngine


def _now() -> datetime:
    return datetime.now()


# ── Student CRUD ──────────────────────────────────────────────
def create_student(
    store,
    *,
    name: str,
    roll_number: str,
    class_: str,
    section: Optional[str],
    email: Optional[str],
    face_encoding: np.ndarray,
    photo_paths: Optional[List[str]] = None,
):
    """Create a new student with a pre-computed face encoding."""
    rep_photo = None
    if photo_paths:
        rep_name = f"{roll_number}_representative.jpg"
        dest = config.SNAPSHOT_DIR / rep_name
        shutil.copy2(photo_paths[0], dest)
        rep_photo = str(dest)

    encoding_json = json.dumps(face_encoding.tolist())
    now = _now()

    row = {
        "id": store._new_id("Students"),
        "name": name,
        "roll_number": roll_number,
        "class": class_,
        "section": section,
        "email": email,
        "photo_path": rep_photo,
        "face_encoding": encoding_json,
        "created_at": now,
    }
    store.students.append(row)
    store.save()
    return row


def get_student(store, student_id: int):
    for s in store.students:
        if s["id"] == student_id:
            return s
    return None


def get_student_by_roll(store, roll: str):
    for s in store.students:
        if s["roll_number"] == roll:
            return s
    return None


def list_students(
    store,
    *,
    class_: Optional[str] = None,
    section: Optional[str] = None,
    search: Optional[str] = None,
):
    """List all students with optional filters."""
    rows = store.students[:]
    if class_:
        rows = [r for r in rows if r.get("class") == class_]
    if section:
        rows = [r for r in rows if r.get("section") == section]
    if search:
        s = search.lower()
        rows = [
            r for r in rows
            if s in (r.get("name") or "").lower()
            or s in (r.get("roll_number") or "").lower()
        ]
    return sorted(rows, key=lambda r: r["id"])


def update_student(
    store,
    student_id: int,
    data: Dict[str, Any],
):
    student = get_student(store, student_id)
    if not student:
        return None
    for key, value in data.items():
        if value is not None and key in student:
            student[key] = value
    store.save()
    return student


def delete_student(store, student_id: int) -> bool:
    student = get_student(store, student_id)
    if not student:
        return False
    _face_engine.remove_student(student_id)
    store.students[:] = [r for r in store.students if r["id"] != student_id]
    store.save()
    return True


# ── Attendance ────────────────────────────────────────────────
def mark_attendance(
    store,
    *,
    student_id: int,
    confidence: float,
    snapshot_path: Optional[str] = None,
    is_spoof: bool = False,
):
    """
    Mark attendance for student_id on today's date.
    Returns the created log dict or None if already marked today.
    """
    today = date.today()

    existing = None
    for r in store.attendance:
        if r["student_id"] == student_id and r["date"] == today:
            existing = r
            break
    if existing:
        return None

    now = _now().time()
    status = _compute_status(now, config.LATE_THRESHOLD, config.EARLY_LEAVE_THRESHOLD)

    row = {
        "id": store._new_id("AttendanceLogs"),
        "student_id": student_id,
        "date": today,
        "check_in_time": _now(),
        "check_out_time": None,
        "status": status,
        "confidence_score": confidence,
        "snapshot_path": snapshot_path,
        "is_spoof_attempt": is_spoof,
        "created_at": _now(),
    }
    store.attendance.append(row)
    store.save()
    return row


def mark_checkout(store, student_id: int):
    """Mark check-out time for today's attendance record."""
    today = date.today()
    log = None
    for r in store.attendance:
        if r["student_id"] == student_id and r["date"] == today:
            log = r
            break
    if not log:
        return None
    log["check_out_time"] = _now()
    if _now().time() < config.EARLY_LEAVE_THRESHOLD:
        log["status"] = "Early Leave"
    store.save()
    return log


def mark_all_absent(store) -> int:
    """End-of-day job: mark students with no today record as Absent."""
    today = date.today()
    present_ids = {
        r["student_id"]
        for r in store.attendance
        if r["date"] == today
    }
    all_ids = {s["id"] for s in store.students}
    absent_ids = all_ids - present_ids

    count = 0
    for sid in absent_ids:
        store.attendance.append({
            "id": store._new_id("AttendanceLogs"),
            "student_id": sid,
            "date": today,
            "check_in_time": None,
            "check_out_time": None,
            "status": "Absent",
            "confidence_score": None,
            "snapshot_path": None,
            "is_spoof_attempt": False,
            "created_at": _now(),
        })
        count += 1
    store.save()
    return count


def get_attendance_records(
    store,
    *,
    date_: Optional[date] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    class_: Optional[str] = None,
    status: Optional[str] = None,
    offset: int = 0,
    limit: int = 50,
) -> Tuple[List[Dict[str, Any]], int]:
    """Return attendance records with student info and total count."""
    # Build a quick lookup for students
    s_lookup = {s["id"]: s for s in store.students}

    rows = store.attendance[:]
    if date_:
        rows = [r for r in rows if r["date"] == date_]
    if date_from:
        rows = [r for r in rows if r["date"] >= date_from]
    if date_to:
        rows = [r for r in rows if r["date"] <= date_to]
    if class_:
        rows = [
            r for r in rows
            if s_lookup.get(r["student_id"], {}).get("class") == class_
        ]
    if status:
        # Normalize status comparison (handle enum-like strings)
        rows = [r for r in rows if _normalize_status(r.get("status")) == status]

    total = len(rows)

    # Sort by check_in_time desc
    rows.sort(
        key=lambda r: r.get("check_in_time") or datetime.min,
        reverse=True,
    )
    rows = rows[offset:offset + limit]

    records = []
    for r in rows:
        stu = s_lookup.get(r["student_id"], {})
        records.append({
            "id": r["id"],
            "student_id": r["student_id"],
            "student_name": stu.get("name"),
            "class": stu.get("class"),
            "roll_number": stu.get("roll_number"),
            "date": r["date"],
            "check_in_time": r["check_in_time"],
            "check_out_time": r["check_out_time"],
            "status": r["status"] if isinstance(r["status"], str) else r["status"].value if hasattr(r["status"], "value") else str(r["status"]),
            "confidence_score": r["confidence_score"],
            "snapshot_path": r["snapshot_path"],
            "is_spoof_attempt": r["is_spoof_attempt"],
            "created_at": r["created_at"],
        })
    return records, total


def today_summary(store) -> Dict[str, Any]:
    """Aggregate stats for today."""
    today = date.today()
    total = len(store.students)

    counts: Dict[str, int] = {}
    for r in store.attendance:
        if r["date"] == today:
            st = r.get("status")
            key = st if isinstance(st, str) else (st.value if hasattr(st, "value") else str(st))
            counts[key] = counts.get(key, 0) + 1

    present = counts.get("Present", 0)
    late = counts.get("Late", 0)
    absent = counts.get("Absent", 0)
    early_leave = counts.get("Early Leave", 0)

    marked = present + late + early_leave
    rate = round((marked / total * 100), 2) if total > 0 else 0

    return {
        "total_students": total,
        "present": present,
        "late": late,
        "absent": absent,
        "early_leave": early_leave,
        "attendance_rate": rate,
    }


def weekly_trend(store, days: int = 7):
    """Return per-day attendance counts for the last *days* days."""
    today = date.today()
    results = []
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        present = sum(
            1 for r in store.attendance
            if r["date"] == d
            and _normalize_status(r.get("status")) in ("Present", "Late")
        )
        total = len(store.students)
        results.append({"date": d.isoformat(), "present": present, "total": total})
    return results


def recent_activity(store, limit: int = 10):
    """Last *limit* check-ins with student name."""
    s_lookup = {s["id"]: s for s in store.students}

    # Only rows with a check_in_time
    rows = [r for r in store.attendance if r.get("check_in_time")]
    rows.sort(key=lambda r: r["check_in_time"], reverse=True)
    rows = rows[:limit]

    out = []
    for r in rows:
        stu = s_lookup.get(r["student_id"], {})
        out.append({
            "student_name": stu.get("name"),
            "roll_number": stu.get("roll_number"),
            "photo_path": stu.get("photo_path"),
            "check_in_time": r["check_in_time"],
            "status": r["status"] if isinstance(r["status"], str) else (r["status"].value if hasattr(r["status"], "value") else str(r["status"])),
        })
    return out


# ── Spoof attempts ────────────────────────────────────────────
def log_spoof_attempt(
    store,
    *,
    snapshot_path: Optional[str] = None,
    confidence: Optional[float] = None,
):
    row = {
        "id": store._new_id("SpoofAttempts"),
        "timestamp": _now(),
        "snapshot_path": snapshot_path,
        "confidence": confidence,
        "created_at": _now(),
    }
    store.spooft.append(row)
    store.save()
    return row


# ── Schedule ──────────────────────────────────────────────────
def get_schedule(store, class_: str, section: Optional[str] = None):
    for s in store.schedules:
        if s["class"] == class_:
            if section is None or s.get("section") == section:
                return s
    # Fallback to "All" schedule
    if section:
        for s in store.schedules:
            if s["class"] == "All":
                return s
    return None


# ── Internal helpers ──────────────────────────────────────────
def _compute_status(
    now: dtime, late_thr: dtime, early_thr: dtime
) -> str:
    if now >= late_thr:
        return "Late"
    return "Present"


def _normalize_status(status) -> str:
    """Convert status (enum or str) to plain string for comparison."""
    if isinstance(status, str):
        return status
    if hasattr(status, "value"):
        return status.value
    return str(status)


# ── Module-level face engine ─────────────────────────────────
_face_engine = FaceEngine()


def get_face_engine() -> FaceEngine:
    return _face_engine


def load_all_encodings(store) -> None:
    """Populate the face engine with every stored student encoding and name."""
    for s in store.students:
        enc = s["face_encoding"]
        if isinstance(enc, str):
            enc = json.loads(enc)
        elif isinstance(enc, (list,)):
            pass
        _face_engine.load_encoding_from_db(s["id"], json.dumps(enc), s["name"])
