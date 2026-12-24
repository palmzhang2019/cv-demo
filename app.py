#!/usr/bin/env python3
"""Visual macOS Switcher — Step 2: camera + hand landmarks + gesture detection."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2
import numpy as np
import yaml

from camera.camera_reader import CameraReader
from vision.gesture_detector import GestureDetector
from vision.hand_tracker import HandTracker

WINDOW_NAME = "visual-macos-switcher"
CONFIG_PATH = Path(__file__).parent / "config.yaml"


def load_config(path: Path = CONFIG_PATH) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def mirror_if_needed(frame: np.ndarray, enabled: bool) -> np.ndarray:
    if not enabled:
        return frame
    return cv2.flip(frame, 1)


def main() -> int:
    config = load_config()
    camera_cfg = config.get("camera", {})
    debug_cfg = config.get("debug", {})
    gestures_cfg = config.get("gestures", {})

    mirror_preview = bool(camera_cfg.get("mirror_preview", True))
    max_read_failures = int(camera_cfg.get("max_read_failures", 30))
    print_every_n = int(debug_cfg.get("print_coords_every_n_frames", 30))
    debug_overlay = bool(gestures_cfg.get("debug_overlay", True))

    print(f"Python {sys.version.split()[0]}")
    print(f"Camera device_index={camera_cfg.get('device_index', 0)}")
    print(f"mirror_preview={mirror_preview}")
    print("Press 'q' in the preview window (focused), or Ctrl+C in Terminal to quit.")

    camera = CameraReader(config)
    tracker = HandTracker(config)
    gesture_detector = GestureDetector(config)

    if not camera.open():
        return 1

    frame_index = 0
    consecutive_read_failures = 0
    try:
        try:
            while True:
                ok, raw_frame = camera.read()
                if not ok or raw_frame is None:
                    consecutive_read_failures += 1
                    print(
                        f"WARNING: Failed to read frame from camera "
                        f"({consecutive_read_failures}/{max_read_failures}).",
                        file=sys.stderr,
                    )
                    if consecutive_read_failures >= max_read_failures:
                        print(
                            "ERROR: Too many consecutive read failures, exiting.",
                            file=sys.stderr,
                        )
                        break
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord("q"):
                        break
                    continue

                consecutive_read_failures = 0
                display_frame = mirror_if_needed(raw_frame, mirror_preview)
                hand_result = tracker.process(display_frame)
                now = time.monotonic()

                for event in gesture_detector.update(hand_result, now):
                    print(f"gesture={event.type.value}")

                if hand_result is not None:
                    tracker.draw_landmarks(display_frame, hand_result)
                    if frame_index % print_every_n == 0:
                        tip = hand_result.index_tip
                        wrist = hand_result.wrist
                        print(
                            f"index_tip (id={8}): x={tip.x:.3f} y={tip.y:.3f} z={tip.z:.3f} | "
                            f"wrist (id={0}): x={wrist.x:.3f} y={wrist.y:.3f} z={wrist.z:.3f}"
                        )

                if debug_overlay:
                    label = gesture_detector.current_display_label()
                    cv2.putText(
                        display_frame,
                        label,
                        (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1.0,
                        (0, 255, 0),
                        2,
                        cv2.LINE_AA,
                    )

                cv2.imshow(WINDOW_NAME, display_frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break

                frame_index += 1
        except KeyboardInterrupt:
            print("Interrupted by user. Exiting...")
    finally:
        camera.release()
        tracker.close()
        cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
