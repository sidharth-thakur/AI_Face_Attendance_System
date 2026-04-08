"""
SQLAlchemy ORM models for the Face Attendance system.
"""

from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Date, Time, JSON, Enum
from sqlalchemy.sql import func

from .database import Base

import enum

class AttendanceStatus(str, enum.Enum):
    PRESENT = "Present"
    LATE = "Late"
    ABSENT = "Absent"
    EARLY_LEAVE = "EarlyLeave"

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    roll_number = Column(String(32), nullable=False, unique=True)
    class_ = Column(String(32), nullable=False)
    section = Column(String(8))
    email = Column(String(255))
    photo_path = Column(String(255))
    face_encoding = Column(JSON)  # store list of floats as JSON
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class AttendanceLog(Base):
    __tablename__ = "attendance_logs"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    check_in_time = Column(DateTime(timezone=True))
    check_out_time = Column(DateTime(timezone=True))
    status = Column(Enum(AttendanceStatus), nullable=False)
    confidence_score = Column(Float)
    snapshot_path = Column(String(255))
    is_spoof_attempt = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class SpoofAttempt(Base):
    __tablename__ = "spoof_attempts"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    snapshot_path = Column(String(255))
    confidence = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Schedule(Base):
    __tablename__ = "schedules"

    id = Column(Integer, primary_key=True, index=True)
    class_ = Column(String(32))
    section = Column(String(8))
    start_time = Column(Time, nullable=False)
    late_threshold = Column(Time, nullable=False)
    early_leave_threshold = Column(Time, nullable=False)
