"""Pure-logic gesture detection from HandResult landmarks (Step 2)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import Enum

from vision.hand_tracker import HandResult, Point3D

# tip, pip — index, middle, ring, pinky (no thumb; MVP palm-up)
_FINGER_TIP_PIP = ((8, 6), (12, 10), (16, 14), (20, 18))


class GestureType(Enum):
    PALM_OPEN = "palm_open"
    FIST = "fist"
    WAVE_LEFT = "wave_left"
    WAVE_RIGHT = "wave_right"


@dataclass(frozen=True)
class GestureEvent:
    type: GestureType
    timestamp: float


def _count_extended_fingers(landmarks: list[Point3D]) -> int:
    count = 0
    for tip_idx, pip_idx in _FINGER_TIP_PIP:
        if landmarks[tip_idx].y < landmarks[pip_idx].y:
            count += 1
    return count


def _classify_posture(
    extended: int, palm_min: int, fist_max: int
) -> str:
    if extended >= palm_min:
        return "palm_open"
    if extended <= fist_max:
        return "fist"
    return "middle"


class GestureDetector:
    """Stateful gesture classifier; app.py calls update() once per frame."""

    def __init__(self, config: dict) -> None:
        g = config.get("gestures", {})
        self._stable_frames = int(g.get("stable_frames", 5))
        self._wave_window_frames = int(g.get("wave_window_frames", 12))
        self._wave_min_dx = float(g.get("wave_min_dx", 0.18))
        self._wave_max_dy = float(g.get("wave_max_dy", 0.15))
        self._wave_cooldown_seconds = float(g.get("wave_cooldown_seconds", 1.0))
        self._palm_open_min = int(g.get("palm_open_min_extended_fingers", 4))
        self._fist_max = int(g.get("fist_max_extended_fingers", 1))
        self._no_hand_latch_reset_seconds = float(
            g.get("no_hand_latch_reset_seconds", 0.5)
        )
        self._wave_debug = bool(g.get("wave_debug", False))
        self._wave_debug_interval = 5
        self._wave_debug_tick = 0
        self._wave_debug_printed_on_full = False

        self._wave_points: deque[tuple[float, float]] = deque(
            maxlen=self._wave_window_frames
        )
        self._palm_stable_count = 0
        self._fist_stable_count = 0
        self._palm_latched = False
        self._fist_latched = False
        self._last_wave_time: float | None = None
        self._no_hand_since: float | None = None
        self._current_label = "none"

    def current_display_label(self) -> str:
        return self._current_label

    def update(
        self, hand_result: HandResult | None, timestamp: float
    ) -> list[GestureEvent]:
        if hand_result is None:
            return self._on_no_hand(timestamp)

        self._no_hand_since = None
        extended = _count_extended_fingers(hand_result.landmarks)
        posture = _classify_posture(
            extended, self._palm_open_min, self._fist_max
        )
        self._current_label = "none" if posture == "middle" else posture

        if posture == "middle":
            self._palm_stable_count = 0
            self._fist_stable_count = 0
            self._clear_latch_if_posture_lost("palm_open", posture)
            self._clear_latch_if_posture_lost("fist", posture)
            return []

        self._update_stable_counts(posture)
        self._clear_latch_if_posture_lost("palm_open", posture)
        self._clear_latch_if_posture_lost("fist", posture)

        stable_event = self._try_emit_stable(posture, timestamp)
        if stable_event is not None:
            return [stable_event]

        if posture == "palm_open":
            wave_event = self._try_emit_wave(
                hand_result, timestamp, extended=extended
            )
            if wave_event is not None:
                return [wave_event]
        elif self._wave_debug:
            self._maybe_print_wave_debug(
                extended=extended,
                current_candidate=posture,
                timestamp=timestamp,
            )

        return []

    def _on_no_hand(self, timestamp: float) -> list[GestureEvent]:
        self._wave_points.clear()
        self._wave_debug_printed_on_full = False
        self._palm_stable_count = 0
        self._fist_stable_count = 0
        self._current_label = "none"

        if self._no_hand_since is None:
            self._no_hand_since = timestamp
        elif (
            timestamp - self._no_hand_since
            >= self._no_hand_latch_reset_seconds
        ):
            self._palm_latched = False
            self._fist_latched = False

        return []

    def _update_stable_counts(self, posture: str) -> None:
        if posture == "palm_open":
            self._palm_stable_count += 1
            self._fist_stable_count = 0
        elif posture == "fist":
            self._fist_stable_count += 1
            self._palm_stable_count = 0

    def _clear_latch_if_posture_lost(self, latched_posture: str, current: str) -> None:
        if current != latched_posture:
            if latched_posture == "palm_open":
                self._palm_latched = False
            elif latched_posture == "fist":
                self._fist_latched = False

    def _try_emit_stable(
        self, posture: str, timestamp: float
    ) -> GestureEvent | None:
        if posture == "palm_open":
            if (
                self._palm_stable_count >= self._stable_frames
                and not self._palm_latched
            ):
                self._palm_latched = True
                self._palm_stable_count = 0
                return GestureEvent(GestureType.PALM_OPEN, timestamp)
        elif posture == "fist":
            if (
                self._fist_stable_count >= self._stable_frames
                and not self._fist_latched
            ):
                self._fist_latched = True
                self._fist_stable_count = 0
                return GestureEvent(GestureType.FIST, timestamp)
        return None

    def _cooldown_remaining(self, timestamp: float) -> float:
        if self._last_wave_time is None:
            return 0.0
        elapsed = timestamp - self._last_wave_time
        return max(0.0, self._wave_cooldown_seconds - elapsed)

    def _wave_reason_not_triggered(
        self,
        *,
        current_candidate: str,
        window_full: bool,
        dx: float,
        dy_range: float,
        timestamp: float,
    ) -> str:
        if current_candidate != "palm_open":
            return "not_palm_open"
        if not window_full:
            return "window_not_full"
        if abs(dx) < self._wave_min_dx:
            return "dx_too_small"
        if dy_range > self._wave_max_dy:
            return "dy_too_large"
        if self._cooldown_remaining(timestamp) > 0.0:
            return "cooldown_active"
        return "ok"

    def _maybe_print_wave_debug(
        self,
        *,
        extended: int,
        current_candidate: str,
        timestamp: float,
    ) -> None:
        if not self._wave_debug:
            return

        points_len = len(self._wave_points)
        near_full = points_len >= self._wave_window_frames - 2
        window_full = points_len >= self._wave_window_frames

        if current_candidate != "palm_open":
            return

        if not near_full and not window_full:
            return

        self._wave_debug_tick += 1
        should_print = window_full and not self._wave_debug_printed_on_full
        should_print |= near_full and (
            self._wave_debug_tick % self._wave_debug_interval == 0
        )
        if not should_print:
            return

        if window_full:
            self._wave_debug_printed_on_full = True

        xs = [p[0] for p in self._wave_points]
        ys = [p[1] for p in self._wave_points]
        if window_full:
            dx = xs[-1] - xs[0]
            dy_range = max(ys) - min(ys)
        else:
            dx = 0.0
            dy_range = 0.0

        reason = self._wave_reason_not_triggered(
            current_candidate=current_candidate,
            window_full=window_full,
            dx=dx,
            dy_range=dy_range,
            timestamp=timestamp,
        )
        cooldown_remaining = self._cooldown_remaining(timestamp)
        print(
            "wave_debug "
            f"extended_fingers={extended} "
            f"current_candidate={current_candidate} "
            f"wave_points_len={points_len} "
            f"dx={dx:.3f} "
            f"dy_range={dy_range:.3f} "
            f"wave_min_dx={self._wave_min_dx} "
            f"wave_max_dy={self._wave_max_dy} "
            f"cooldown_remaining={cooldown_remaining:.3f} "
            f"reason_not_triggered={reason}"
        )

    def _try_emit_wave(
        self,
        hand_result: HandResult,
        timestamp: float,
        *,
        extended: int,
    ) -> GestureEvent | None:
        wrist = hand_result.wrist
        self._wave_points.append((wrist.x, wrist.y))

        self._maybe_print_wave_debug(
            extended=extended,
            current_candidate="palm_open",
            timestamp=timestamp,
        )

        if len(self._wave_points) < self._wave_window_frames:
            return None

        xs = [p[0] for p in self._wave_points]
        ys = [p[1] for p in self._wave_points]
        dx = xs[-1] - xs[0]
        dy_range = max(ys) - min(ys)

        if abs(dx) < self._wave_min_dx or dy_range > self._wave_max_dy:
            return None

        if self._last_wave_time is not None:
            if timestamp - self._last_wave_time < self._wave_cooldown_seconds:
                return None

        self._wave_points.clear()
        self._wave_debug_printed_on_full = False
        self._last_wave_time = timestamp

        if dx > 0:
            return GestureEvent(GestureType.WAVE_RIGHT, timestamp)
        return GestureEvent(GestureType.WAVE_LEFT, timestamp)
