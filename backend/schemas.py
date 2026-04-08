"""
Pydantic schemas for request/response validation.
"""

import json
from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


# ── Student ───────────────────────────────────────────────────
class StudentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    roll_number: str = Field(..., min_length=1, max_length=32)
    class_: str = Field(..., alias="class", min_length=1, max_length=32)
    section: Optional[str] = Field(None, max_length=8)
    email: Optional[str] = None


    class Config:
        populate_by_name = True


class StudentUpdate(BaseModel):
    name: Optional[str] = None
    class_: Optional[str] = Field(None, alias="class")
    section: Optional[str] = None
    email: Optional[str] = None

    class Config:
        populate_by_name = True


class StudentOut(BaseModel):
    id: int
    name: str
    roll_number: str
    class_: str = Field(alias="class")
    section: Optional[str]
    email: Optional[str]
    photo_path: Optional[str]
    created_at: Optional[datetime]

    class Config:
        from_attributes = True
        populate_by_name = True


# ── Attendance ────────────────────────────────────────────────
class AttendanceOut(BaseModel):
    id: int
    student_id: int
    student_name: Optional[str] = None  # populated via join
    class_: Optional[str] = Field(None, alias="class")
    roll_number: Optional[str] = None
    date: date
    check_in_time: Optional[datetime]
    check_out_time: Optional[datetime]
    status: str
    confidence_score: Optional[float]
    snapshot_path: Optional[str]
    is_spoof_attempt: bool
    created_at: Optional[datetime]

    class Config:
        from_attributes = True
        populate_by_name = True


class ManualAttendance(BaseModel):
    student_id: int
    date: Optional[date] = None  # defaults to today


class TodaySummary(BaseModel):
    total_students: int
    present: int
    late: int
    absent: int
    early_leave: int
    attendance_rate: float  # percentage


# ── Spoof ─────────────────────────────────────────────────────
class SpoofOut(BaseModel):
    id: int
    timestamp: datetime
    snapshot_path: Optional[str]
    confidence: Optional[float]

    class Config:
        from_attributes = True
