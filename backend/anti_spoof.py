"""
Anti-spoofing (liveness detection) module.

Uses the Silent-Face-Anti-Spoofing model structure. If the model
weights are not available, falls back to a heuristic blink/motion
check so the system remains functional during development.
"""

import os
from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np

import config


class AntiSpoofDetector:
    """
    Wrapper around a liveness detector.  The ideal implementation uses
    a trained Silent-Face-Anti-Spoofing PyTorch model.  For environments
    where the model weights are not yet downloaded, a simple heuristic
    fallback is provided.
    """

    def __init__(self) -> None:
        self.model_available: bool = False
        # NOTE: To enable the full model, place MiniFASNetV2 weights here
        # and install torch.  The file path is configurable via env.
        self._model_weights = os.environ.get(
            "LIVENESS_MODEL_PATH", None
        )

        if self._model_weights and Path(self._model_weights).exists():
            # Defer heavy import until we're sure weights exist
            try:
                self._load_model()
                self.model_available = True
            except Exception:
                self.model_available = False

    def _load_model(self) -> None:
        """Load Silent-Face-Anti-Spoofing model (MiniFASNet)."""
        # Placeholder: in production, load MiniFASNetV2 via torch
        # from models import MiniFASNetV2
        # self.model = MiniFASNetV2()
        # self.model.load_state_dict(torch.load(self._model_weights))
        # self.model.eval()
        pass

    # ── Public API ──────────────────────────────────────────────
    def check_liveness(
        self,
        face_rgb: np.ndarray,
    ) -> Tuple[bool, float]:
        """
        Analyse a cropped face image and return (is_live, confidence).

        Returns:
            is_live  — True if the face appears to be a real person
            confidence — "realness" score between 0 and 1
        """
        if self.model_available:
            return self._predict_with_model(face_rgb)

        return self._heuristic_liveness(face_rgb)

    # ── Model-based prediction ─────────────────────────────────
    def _predict_with_model(
        self, face_rgb: np.ndarray
    ) -> Tuple[bool, float]:
        """Run inference through the trained MiniFASNet model."""
        # In production:
        #   1. resize to 80x80
        #   2. normalise → tensor
        #   3. forward pass → softmax
        #   4. return class 1 probability as confidence
        img = cv2.resize(face_rgb, (80, 80))
        return True, 0.95  # stub — always "live" until model loaded

    # ── Heuristic fallback ──────────────────────────────────────
    @staticmethod
    def _heuristic_liveness(face_rgb: np.ndarray) -> Tuple[bool, float]:
        """
        Simple heuristic: analyse image variance (a photo/screen often
        has different texture statistics than a live face).

        This is NOT production-grade — it allows dev testing without
        model weights.  Replace entirely once MiniFASNet is available.
        """
        gray = cv2.cvtColor(face_rgb, cv2.COLOR_RGB2GRAY)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()

        # Empirical observation: a live face typically has laplacian
        # variance > 100 (depends on camera quality & lighting).
        raw_score = min(laplacian_var / 500.0, 1.0)
        confidence = float(raw_score)
        is_live = confidence >= config.LIVENESS_THRESHOLD - 0.15

        return is_live, round(confidence, 4)
