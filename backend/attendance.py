"""
Attendance marking orchestration — ties face recognition results
to store records, handles snapshot saving, and liveness checks.
"""

import os
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

import config
from anti_spoof import AntiSpoofDetector
from crud import get_face_engine, mark_attendance, get_student
from database import ExcelStore


class AttendanceManager:
    """
    Coordinates liveness verification and attendance recording.
    """

    def __init__(self, store: ExcelStore):
        self.store = store
        self.detector = AntiSpoofDetector()
        self._last_marked: dict[int, float] = {}  # student_id → timestamp

    def process_recognition(
        self,
        frame: np.ndarray,
        box: tuple,
        student_id: int,
        confidence: float,
    ) -> Optional[dict]:
        now_ts = time.time()
        if self._last_marked.get(student_id, 0) > now_ts - 10:
            return None

        similarity = max(0.0, 1.0 - confidence)

        # ── Liveness check ───────────────────────────────────
        t, r, b, l = box
        face_crop = frame[t:b, l:r]
        if face_crop.size == 0:
            return None

        is_live, liveness_score = self.detector.check_liveness(face_crop)

        if not is_live or liveness_score < config.LIVENESS_THRESHOLD:
            from crud import log_spoof_attempt

            snap_path = self._save_spoof_snapshot(frame, student_id)
            log_spoof_attempt(
                self.store,
                snapshot_path=snap_path,
                confidence=liveness_score,
            )
            return {
                "student_id": student_id,
                "liveness": False,
                "liveness_score": liveness_score,
                "spoof": True,
            }

        # ── Mark attendance ──────────────────────────────────
        student = get_student(self.store, student_id)
        if not student:
            return None

        snap_path = self._save_snapshot(frame, student["roll_number"])

        log = mark_attendance(
            self.store,
            student_id=student_id,
            confidence=similarity,
            snapshot_path=snap_path,
        )

        if log:
            self._last_marked[student_id] = now_ts
            return {
                "student_id": student_id,
                "name": student["name"],
                "status": log["status"],
                "check_in_time": log["check_in_time"].isoformat(),
                "liveness": True,
                "liveness_score": liveness_score,
                "spoof": False,
            }

        return {
            "student_id": student_id,
            "already_marked": True,
            "name": student.get("name", "Unknown"),
        }

    @staticmethod
    def _save_snapshot(frame: np.ndarray, roll_number: str) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{roll_number}_{ts}.jpg"
        path = config.SNAPSHOT_DIR / filename
        cv2.imwrite(str(path), frame)
        return str(path)

    @staticmethod
    def _save_spoof_snapshot(frame: np.ndarray, student_id: int) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"spoof_{student_id}_{ts}.jpg"
        path = config.SPOOF_SNAPSHOT_DIR / filename
        cv2.imwrite(str(path), frame)
        return str(path)
