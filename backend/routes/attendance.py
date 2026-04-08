"""
Attendance API endpoints.
"""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from database import get_store
from schemas import AttendanceOut, ManualAttendance, TodaySummary
import crud


router = APIRouter(prefix="/api/attendance", tags=["attendance"])


@router.get("/")
def list_attendance(
    date_: Optional[date] = Query(None, alias="date"),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    class_: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    store=Depends(get_store),
):
    offset = (page - 1) * 50
    records, total = crud.get_attendance_records(
        store,
        date_=date_,
        date_from=date_from,
        date_to=date_to,
        class_=class_,
        status=status,
        offset=offset,
        limit=50,
    )
    return {"records": records, "total": total, "page": page}


@router.post("/manual")
def mark_manual(
    payload: ManualAttendance,
    store=Depends(get_store),
):
    """Manually mark attendance for a student (no face recognition)."""
    student = crud.get_student(store, payload.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    log = crud.mark_attendance(
        store,
        student_id=payload.student_id,
        confidence=1.0,
    )
    if log is None:
        raise HTTPException(
            status_code=400, detail="Attendance already marked for this student today"
        )
    return log


@router.get("/today")
def today_summary(store=Depends(get_store)):
    """Today's attendance summary statistics."""
    return crud.today_summary(store)


@router.get("/weekly")
def weekly_trend(days: int = Query(7, ge=1, le=30), store=Depends(get_store)):
    """Weekly attendance trend data for charting."""
    return crud.weekly_trend(store, days=days)


@router.get("/recent")
def recent(limit: int = Query(10, ge=1, le=50), store=Depends(get_store)):
    """Recent check-in activity."""
    return crud.recent_activity(store, limit=limit)
