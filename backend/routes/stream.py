"""
Webcam stream and camera control endpoints.

The MJPEG stream runs in a generator that pulls frames from a
background thread reading OpenCV frames, processing them through
the face engine, and yielding JPEG-encoded bytes.
"""

import io
import threading
import time
from typing import Optional

import cv2
import numpy as np
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

router = APIRouter(tags=["stream"])

import config
from database import get_store
import crud


class CameraStream:
    """
    Manages a single camera capture loop with optional face processing.

    Frames are stored in an internal buffer that MJPEG readers pull from.
    """

    def __init__(self):
        self.camera: Optional[cv2.VideoCapture] = None
        self.running: bool = False
        self._thread: Optional[threading.Thread] = None
        self._latest_frame: Optional[np.ndarray] = None
        self._lock = threading.Lock()
        self._frame_counter: int = 0
        self.error_message: Optional[str] = None

    def start(self) -> bool:
        """Initialise and start the camera capture thread."""
        if self.running:
            return True
        self.camera = cv2.VideoCapture(config.CAMERA_INDEX)
        if not self.camera.isOpened():
            self.error_message = (
                f"Camera at index {config.CAMERA_INDEX} not found. "
                "Check your camera connection or change CAMERA_INDEX in .env."
            )
            return False
        self.running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        """Stop the capture thread and release the camera."""
        self.running = False
        if self._thread:
            self._thread.join(timeout=3)
        if self.camera:
            self.camera.release()
            self.camera = None

    def get_frame(self) -> Optional[np.ndarray]:
        """Return the latest processed frame (thread-safe)."""
        with self._lock:
            return self._latest_frame

    def _capture_loop(self) -> None:
        """Background loop: capture frame, run face recognition, store result."""
        store = None
        attendance_mgr = None
        try:
            from .attendance import AttendanceManager
            store = get_store()
            crud.load_all_encodings(store)
            attendance_mgr = AttendanceManager(store)
        except Exception:
            pass

        while self.running:
            ret, frame = self.camera.read()
            if not ret:
                time.sleep(0.1)
                continue

            self._frame_counter += 1

            if self._frame_counter % config.PROCESS_EVERY_N_FRAMES == 0:
                fe = crud.get_face_engine()
                annotated, matches = fe.process_frame(frame)

                for m in matches:
                    if attendance_mgr:
                        result = attendance_mgr.process_recognition(
                            frame,
                            m["box"],
                            m["student_id"],
                            m["distance"],
                        )
                        if result and not result.get("already_marked"):
                            t, r, b, l = m["box"]
                            if result.get("spoof"):
                                text = "SPOOF DETECTED"
                                color = (0, 0, 255)
                            elif result.get("already_marked"):
                                text = f"{result['name']} (Already Marked)"
                                color = (255, 255, 0)
                            else:
                                text = f"LIVE - {result['name']} ({result['status']})"
                                color = (0, 255, 0)
                            cv2.putText(
                                annotated,
                                text,
                                (l, b + 20),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.5,
                                color,
                                2,
                            )

                frame = annotated

            with self._lock:
                self._latest_frame = cv2.flip(frame, 1)

            time.sleep(0.06)


camera_stream = CameraStream()


def _encode_jpeg(frame: np.ndarray) -> bytes:
    success, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if not success:
        return b""
    return buffer.tobytes()


def _mjpeg_generator():
    while True:
        frame = camera_stream.get_frame()
        if frame is None:
            blank = np.zeros((480, 640, 3), dtype=np.uint8)
            if camera_stream.error_message:
                cv2.putText(
                    blank,
                    camera_stream.error_message[:60],
                    (20, 240),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    1,
                )
            else:
                cv2.putText(
                    blank,
                    "Waiting for camera...",
                    (20, 240),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2,
                )
            frame = blank
        jpeg_bytes = _encode_jpeg(frame)
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + jpeg_bytes
            + b"\r\n"
        )
        time.sleep(0.05)


# ── Endpoints ─────────────────────────────────────────────────
@router.get("/stream")
def stream_video():
    """MJPEG endpoint — serves the live webcam feed with face overlays."""
    return StreamingResponse(
        _mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.post("/api/camera/start")
def camera_start():
    """Start the webcam capture thread."""
    if camera_stream.running:
        return {"status": "already_running"}
    success = camera_stream.start()
    if not success:
        return {"status": "error", "message": camera_stream.error_message}
    return {"status": "started"}


@router.post("/api/camera/stop")
def camera_stop():
    """Stop the webcam capture thread."""
    camera_stream.stop()
    return {"status": "stopped"}
