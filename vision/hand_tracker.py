from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    HandLandmarker,
    HandLandmarkerOptions,
    HandLandmarkerResult,
    HandLandmarksConnections,
    RunningMode,
)
from mediapipe.tasks.python.vision import drawing_utils as mp_drawing_utils
from mediapipe.tasks.python.vision.core import image as mp_image

INDEX_FINGER_TIP = 8
WRIST = 0
DEFAULT_MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "hand_landmarker.task"


@dataclass
class Point3D:
    x: float
    y: float
    z: float


@dataclass
class HandResult:
    landmarks: list[Point3D]
    pixel_landmarks: list[tuple[int, int]]
    index_tip: Point3D
    wrist: Point3D
    _mp_landmarks: list[Any] = field(repr=False, compare=False)


class HandTracker:
    """MediaPipe Hand Landmarker (tasks API). process() returns None when no hand."""

    def __init__(self, config: dict[str, Any]) -> None:
        mp_cfg = config.get("mediapipe", {})
        debug_cfg = config.get("debug", {})

        self._show_landmarks = bool(debug_cfg.get("show_landmarks", True))
        model_path = Path(mp_cfg.get("model_path", DEFAULT_MODEL_PATH))
        if not model_path.is_absolute():
            model_path = Path(__file__).resolve().parent.parent / model_path
        if not model_path.exists():
            raise FileNotFoundError(
                f"Hand landmarker model not found: {model_path}. "
                "Download from https://storage.googleapis.com/mediapipe-models/"
                "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
            )

        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model_path)),
            running_mode=RunningMode.VIDEO,
            num_hands=int(mp_cfg.get("max_num_hands", 1)),
            min_hand_detection_confidence=float(
                mp_cfg.get("min_detection_confidence", 0.7)
            ),
            min_hand_presence_confidence=float(
                mp_cfg.get("min_detection_confidence", 0.7)
            ),
            min_tracking_confidence=float(mp_cfg.get("min_tracking_confidence", 0.6)),
        )
        self._landmarker = HandLandmarker.create_from_options(options)
        self._timestamp_ms = 0

    def process(self, frame: np.ndarray) -> HandResult | None:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image_obj = mp_image.Image(
            image_format=mp.ImageFormat.SRGB,
            data=np.ascontiguousarray(rgb),
        )

        self._timestamp_ms += 33
        result = self._landmarker.detect_for_video(mp_image_obj, self._timestamp_ms)

        if not result.hand_landmarks:
            return None

        return self._build_hand_result(result, frame.shape[:2])

    def _build_hand_result(
        self, result: HandLandmarkerResult, shape: tuple[int, int]
    ) -> HandResult:
        height, width = shape
        mp_landmarks = result.hand_landmarks[0]

        landmarks: list[Point3D] = []
        pixel_landmarks: list[tuple[int, int]] = []

        for lm in mp_landmarks:
            landmarks.append(Point3D(x=lm.x, y=lm.y, z=lm.z))
            pixel_landmarks.append((int(lm.x * width), int(lm.y * height)))

        return HandResult(
            landmarks=landmarks,
            pixel_landmarks=pixel_landmarks,
            index_tip=landmarks[INDEX_FINGER_TIP],
            wrist=landmarks[WRIST],
            _mp_landmarks=mp_landmarks,
        )

    def draw_landmarks(self, frame: np.ndarray, hand_result: HandResult) -> None:
        if not self._show_landmarks:
            return

        mp_drawing_utils.draw_landmarks(
            frame,
            hand_result._mp_landmarks,
            HandLandmarksConnections.HAND_CONNECTIONS,
        )

    def close(self) -> None:
        self._landmarker.close()
