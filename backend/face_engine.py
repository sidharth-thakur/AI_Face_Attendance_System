"""
Face recognition engine — loads stored encodings, detects faces in
frames, matches via cosine similarity, and draws bounding boxes.
"""

import json
import threading
import time
from typing import Dict, List, Optional, Tuple

import cv2
import face_recognition
import numpy as np

import config


class FaceEngine:
    """
    Singleton that holds all known student face encodings and performs
    detection/matching on incoming frames.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # Maps student_id → 1-D numpy array of 128 floats
        self.encodings: Dict[int, np.ndarray] = {}
        # Maps student_id → student name for on-screen labels
        self.names: Dict[int, str] = {}

    # ── Registration helpers ──────────────────────────────────
    def register_student(
        self, student_id: int, image_paths: List[str]
    ) -> Optional[np.ndarray]:
        """Compute an averaged face encoding from multiple photos."""
        encodings: List[np.ndarray] = []
        for img_path in image_paths:
            img = face_recognition.load_image_file(img_path)
            faces = face_recognition.face_encodings(img)
            if faces:
                encodings.append(faces[0])

        if len(encodings) < 5:
            return None

        # Average all valid encodings for a robust single representation
        avg: np.ndarray = np.mean(encodings, axis=0)  # type: ignore[assignment]

        with self._lock:
            self.encodings[student_id] = avg

        return avg

    def load_encoding_from_db(
        self, student_id: int, encoding_json: str, name: str = ""
    ) -> None:
        """Load a pre-computed encoding (JSON string) from the DB."""
        with self._lock:
            self.encodings[student_id] = np.array(json.loads(encoding_json))
            if name:
                self.names[student_id] = name

    def remove_student(self, student_id: int) -> None:
        """Remove a student's encoding and name from the in-memory cache."""
        with self._lock:
            self.encodings.pop(student_id, None)
            self.names.pop(student_id, None)

    # ── Detection & matching ──────────────────────────────────
    def process_frame(
        self,
        frame: np.ndarray,
        match_threshold: float = config.FACE_MATCH_THRESHOLD,
    ) -> Tuple[np.ndarray, List[dict]]:
        """
        Detect faces in *frame*, match against known encodings, draw
        bounding boxes, and return an annotated frame + match list.

        Returns:
            (annotated_frame, matches) where matches is
            [{"student_id": int, "name": str, "distance": float, "box": (t, r, b, l)}]
        """
        matches: List[dict] = []

        if not self.encodings:
            return frame, matches

        # Small-model is ~2x faster with acceptable accuracy
        locations = face_recognition.face_locations(frame, model="hog")
        encs = face_recognition.face_encodings(frame, locations)

        known_ids = list(self.encodings.keys())
        known_arrays = np.array(list(self.encodings.values()))

        for face_loc, face_enc in zip(locations, encs):
            # face_recognition uses euclidean distance — lower is better.
            # The library's default good cutoff is 0.6.
            distances = face_recognition.face_distance(known_arrays, face_enc)
            if len(distances) == 0:
                continue

            best_idx = int(np.argmin(distances))
            best_dist = float(distances[best_idx])

            if best_dist <= match_threshold:
                sid = known_ids[best_idx]
                name = self._resolve_name(sid)
                t, r, b, l = face_loc
                color = (0, 255, 0)  # GREEN = recognised
            else:
                sid = None
                name = "Unknown"
                t, r, b, l = face_loc
                color = (0, 0, 255)  # RED = unknown

            # ── Draw rectangle + label ────────────────────────
            cv2.rectangle(frame, (l, t), (r, b), color, 2)
            y = t - 10 if t > 10 else t + 10
            label = f"{name} ({best_dist:.2f})" if sid else name
            cv2.putText(
                frame,
                label,
                (l, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2,
            )

            if sid is not None:
                matches.append(
                    {
                        "student_id": sid,
                        "name": name,
                        "distance": round(best_dist, 4),
                        "box": (t, r, b, l),
                    }
                )

        return frame, matches

    # ── Internal helpers ──────────────────────────────────────
    def _resolve_name(self, student_id: int) -> str:
        """Return the cached student name, or fallback to ID."""
        with self._lock:
            return self.names.get(student_id, f"Student #{student_id}")
