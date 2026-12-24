"""Gesture detector unit tests (no camera)."""

from __future__ import annotations


from vision.gesture_detector import GestureDetector, GestureType
from vision.hand_tracker import HandResult, Point3D

STABLE = 5
WAVE_WINDOW = 12


def _base_config(**overrides) -> dict:
    gestures = {
        "stable_frames": STABLE,
        "wave_window_frames": WAVE_WINDOW,
        "wave_min_dx": 0.18,
        "wave_max_dy": 0.15,
        "wave_cooldown_seconds": 1.0,
        "palm_open_min_extended_fingers": 4,
        "fist_max_extended_fingers": 1,
        "no_hand_latch_reset_seconds": 0.5,
    }
    gestures.update(overrides)
    return {"gestures": gestures}


def _make_landmarks(
    *,
    extended: bool = True,
    wrist_x: float = 0.5,
    wrist_y: float = 0.5,
) -> list[Point3D]:
    """21 points; control finger extension via tip/pip y."""
    landmarks = [Point3D(0.0, 0.5, 0.0) for _ in range(21)]
    landmarks[0] = Point3D(wrist_x, wrist_y, 0.0)
    pairs = [(8, 6), (12, 10), (16, 14), (20, 18)]
    for tip_idx, pip_idx in pairs:
        if extended:
            landmarks[tip_idx] = Point3D(0.5, 0.2, 0.0)
            landmarks[pip_idx] = Point3D(0.5, 0.6, 0.0)
        else:
            landmarks[tip_idx] = Point3D(0.5, 0.7, 0.0)
            landmarks[pip_idx] = Point3D(0.5, 0.5, 0.0)
    return landmarks


def _hand(
    *,
    extended: bool = True,
    wrist_x: float = 0.5,
    wrist_y: float = 0.5,
) -> HandResult:
    landmarks = _make_landmarks(
        extended=extended, wrist_x=wrist_x, wrist_y=wrist_y
    )
    return HandResult(
        landmarks=landmarks,
        pixel_landmarks=[(0, 0)] * 21,
        index_tip=landmarks[8],
        wrist=landmarks[0],
        _mp_landmarks=[],
    )


def _middle_hand() -> HandResult:
    landmarks = _make_landmarks(extended=True)
    # 2 extended, 2 curled -> middle (between fist_max=1 and palm_min=4)
    landmarks[8] = Point3D(0.5, 0.2, 0.0)
    landmarks[6] = Point3D(0.5, 0.6, 0.0)
    landmarks[12] = Point3D(0.5, 0.2, 0.0)
    landmarks[10] = Point3D(0.5, 0.6, 0.0)
    landmarks[16] = Point3D(0.5, 0.7, 0.0)
    landmarks[14] = Point3D(0.5, 0.5, 0.0)
    landmarks[20] = Point3D(0.5, 0.7, 0.0)
    landmarks[18] = Point3D(0.5, 0.5, 0.0)
    return HandResult(
        landmarks=landmarks,
        pixel_landmarks=[(0, 0)] * 21,
        index_tip=landmarks[8],
        wrist=landmarks[0],
        _mp_landmarks=[],
    )


def _collect(detector: GestureDetector, hand, start_t: float = 0.0, frames: int = 1):
    events = []
    for i in range(frames):
        events.extend(detector.update(hand, start_t + i * 0.033))
    return events


def test_none_input_does_not_crash():
    detector = GestureDetector(_base_config())
    assert detector.update(None, 0.0) == []
    assert detector.update(None, 1.0) == []
    assert detector.current_display_label() == "none"


def test_palm_open_fires_once_after_stable_frames():
    detector = GestureDetector(_base_config())
    hand = _hand(extended=True)
    events = _collect(detector, hand, frames=20)
    palm_events = [e for e in events if e.type == GestureType.PALM_OPEN]
    assert len(palm_events) == 1
    extra = _collect(detector, hand, start_t=1.0, frames=10)
    assert not any(e.type == GestureType.PALM_OPEN for e in extra)


def test_fist_fires_once_after_stable_frames():
    detector = GestureDetector(_base_config())
    hand = _hand(extended=False)
    events = _collect(detector, hand, frames=20)
    fist_events = [e for e in events if e.type == GestureType.FIST]
    assert len(fist_events) == 1


def test_middle_resets_stable_count():
    detector = GestureDetector(_base_config())
    palm = _hand(extended=True)
    middle = _middle_hand()
    for i in range(3):
        detector.update(palm, float(i))
    for i in range(3, 4):
        detector.update(middle, float(i))
    events = []
    for i in range(4, 4 + STABLE + 2):
        events.extend(detector.update(palm, float(i)))
    palm_events = [e for e in events if e.type == GestureType.PALM_OPEN]
    assert len(palm_events) == 1


def test_wave_right_direction():
    detector = GestureDetector(_base_config())
    palm = _hand(extended=True)
    t = 0.0
    for _ in range(STABLE + 2):
        detector.update(palm, t)
        t += 0.033
    events = []
    for i in range(WAVE_WINDOW):
        x = 0.3 + (0.2 * i / (WAVE_WINDOW - 1))
        hand = _hand(extended=True, wrist_x=x, wrist_y=0.5)
        events.extend(detector.update(hand, t))
        t += 0.033
    wave_right = [e for e in events if e.type == GestureType.WAVE_RIGHT]
    assert len(wave_right) >= 1
    assert not any(e.type == GestureType.WAVE_LEFT for e in events)


def test_wave_left_direction():
    detector = GestureDetector(_base_config())
    palm = _hand(extended=True)
    t = 0.0
    for _ in range(STABLE + 2):
        detector.update(palm, t)
        t += 0.033
    events = []
    for i in range(WAVE_WINDOW):
        x = 0.7 - (0.2 * i / (WAVE_WINDOW - 1))
        hand = _hand(extended=True, wrist_x=x, wrist_y=0.5)
        events.extend(detector.update(hand, t))
        t += 0.033
    wave_left = [e for e in events if e.type == GestureType.WAVE_LEFT]
    assert len(wave_left) >= 1


def test_wave_cooldown_suppresses_repeat():
    detector = GestureDetector(_base_config())
    palm = _hand(extended=True)
    t = 0.0
    for _ in range(STABLE + 2):
        detector.update(palm, t)
        t += 0.033

    def run_wave_segment(start_t: float) -> list:
        seg = []
        for i in range(WAVE_WINDOW):
            x = 0.3 + (0.2 * i / (WAVE_WINDOW - 1))
            hand = _hand(extended=True, wrist_x=x, wrist_y=0.5)
            seg.extend(detector.update(hand, start_t + i * 0.033))
        return seg

    first_waves = [
        e
        for e in run_wave_segment(t)
        if e.type in (GestureType.WAVE_LEFT, GestureType.WAVE_RIGHT)
    ]
    assert len(first_waves) == 1
    t += WAVE_WINDOW * 0.033
    second_waves = [
        e
        for e in run_wave_segment(t)
        if e.type in (GestureType.WAVE_LEFT, GestureType.WAVE_RIGHT)
    ]
    assert len(second_waves) == 0
    t += 1.0
    third_waves = [
        e
        for e in run_wave_segment(t)
        if e.type in (GestureType.WAVE_LEFT, GestureType.WAVE_RIGHT)
    ]
    assert len(third_waves) == 1


def test_palm_open_then_wave_allowed():
    detector = GestureDetector(_base_config())
    palm = _hand(extended=True)
    events = []
    t = 0.0
    for _ in range(STABLE + 2):
        events.extend(detector.update(palm, t))
        t += 0.033
    assert any(e.type == GestureType.PALM_OPEN for e in events)
    for i in range(WAVE_WINDOW):
        x = 0.3 + (0.2 * i / (WAVE_WINDOW - 1))
        hand = _hand(extended=True, wrist_x=x, wrist_y=0.5)
        events.extend(detector.update(hand, t))
        t += 0.033
    assert any(e.type == GestureType.WAVE_RIGHT for e in events)


def test_brief_no_hand_keeps_latch():
    detector = GestureDetector(_base_config())
    palm = _hand(extended=True)
    _collect(detector, palm, frames=STABLE + 2)
    detector.update(None, 1.0)
    detector.update(None, 1.2)
    extra = _collect(detector, palm, start_t=1.3, frames=10)
    assert not any(e.type == GestureType.PALM_OPEN for e in extra)


def test_long_no_hand_clears_latch():
    detector = GestureDetector(_base_config())
    palm = _hand(extended=True)
    _collect(detector, palm, frames=STABLE + 2)
    detector.update(None, 0.0)
    detector.update(None, 0.6)
    events = _collect(detector, palm, start_t=1.0, frames=STABLE + 2)
    assert any(e.type == GestureType.PALM_OPEN for e in events)
