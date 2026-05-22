from __future__ import annotations

import sys
from typing import Any

import cv2
import numpy as np


class CameraReader:
    """OpenCV camera capture. Returns raw frames only (no mirror, no UI)."""

    def __init__(self, config: dict[str, Any]) -> None:
        camera_cfg = config.get("camera", {})
        self._device_index: int = int(camera_cfg.get("device_index", 0))
        self._width: int = int(camera_cfg.get("width", 1280))
        self._height: int = int(camera_cfg.get("height", 720))
        self._capture: cv2.VideoCapture | None = None

    @property
    def device_index(self) -> int:
        return self._device_index

    def open(self) -> bool:
        self._capture = cv2.VideoCapture(
            self._device_index, cv2.CAP_AVFOUNDATION
        )
        if not self._capture.isOpened():
            self.release()
            self._capture = cv2.VideoCapture(self._device_index)

        if not self._capture.isOpened():
            self._print_open_failure()
            self.release()
            return False

        self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
        self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)
        return True

    def read(self) -> tuple[bool, np.ndarray | None]:
        if self._capture is None or not self._capture.isOpened():
            return False, None

        success, frame = self._capture.read()
        if not success or frame is None:
            return False, None
        return True, frame

    def release(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None

    def _print_open_failure(self) -> None:
        print(
            f"ERROR: Failed to open camera at device_index={self._device_index}.",
            file=sys.stderr,
        )
        print(
            "Possible causes: missing Camera permission, wrong device index, "
            "or camera in use by another app (FaceTime, Zoom, OBS).",
            file=sys.stderr,
        )
        print(
            "Try: grant Camera access to Terminal/PyCharm, close other apps, "
            "or set camera.device_index to 1 in config.yaml.",
            file=sys.stderr,
        )
