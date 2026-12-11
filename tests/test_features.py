"""Tests 4-6: undetected palms, features absent, coordinate validity.
Real-photo tests use data/samples/ only if those private files exist on this computer."""
import cv2
import numpy as np
import pytest

from src import features
from src.preprocessing import load_image_from_bytes
from tests.conftest import SAMPLES


def test_blank_image_is_rejected_as_unusable(blank_bgr):
    r = features.analyze_palm(blank_bgr, "right")
    assert r["palm_found"] is False and r["reason"] == "blurry_image"
    assert "blurry" in r["message"].lower()
    assert "analysis" not in r and "annotated" not in r        # nothing is invented


def test_random_noise_is_not_a_palm():
    noise = np.random.default_rng(0).integers(0, 255, (400, 300, 3), dtype=np.uint8)
    assert features.analyze_palm(noise, "left")["palm_found"] is False


@pytest.mark.parametrize("bad", [None, np.zeros((0, 0, 3), np.uint8), np.zeros((20, 20, 3), np.uint8)])
def test_invalid_arrays_return_rejection_not_exception(bad):
    r = features.analyze_palm(bad, "right")
    assert r["palm_found"] is False and r["reason"] == "invalid_image"


def test_grayscale_input_does_not_crash():
    assert features.analyze_palm(np.full((300, 300), 128, np.uint8))["palm_found"] is False


def test_flat_roi_has_no_lines():
    gray = np.full((200, 200), 150, np.uint8)
    mask = np.full((200, 200), 255, np.uint8)
    skeleton = features.detect_lines(gray, mask)
    assert skeleton.shape == (200, 200) and skeleton.sum() == 0
    comps, _ = features._find_components(skeleton, "left")
    assert comps == []
    named, minor = features.label_lines(comps)
    assert named == {"heart": None, "head": None, "life": None} and minor == []


def test_empty_mask_returns_empty_skeleton():
    gray = np.full((100, 100), 120, np.uint8)
    assert features.detect_lines(gray, np.zeros((100, 100), np.uint8)).sum() == 0


def test_drawn_lines_are_found_inside_the_mask(synthetic_palm_roi):
    gray = cv2.cvtColor(synthetic_palm_roi, cv2.COLOR_BGR2GRAY)
    mask = np.full(gray.shape, 255, np.uint8)
    skeleton = features.detect_lines(gray, mask)
    assert skeleton.sum() > 50                                 # something was detected
    ys, xs = np.nonzero(skeleton)
    assert ys.min() >= 0 and xs.min() >= 0
    assert ys.max() < gray.shape[0] and xs.max() < gray.shape[1]
    comps, labels = features._find_components(skeleton, "left")
    assert labels.shape == gray.shape
    for c in comps:
        assert 0.0 <= c["u"] <= 1.0 and 0.0 <= c["v"] <= 1.0
        assert 0.0 <= c["du"] <= 1.0 and 0.0 <= c["dv"] <= 1.0
    named, _ = features.label_lines(comps)
    chosen = [c["id"] for c in named.values() if c is not None]
    assert len(chosen) == len(set(chosen))                     # one component is never used twice


def test_label_lines_never_invents_when_no_candidates():
    named, minor = features.label_lines([])
    assert all(v is None for v in named.values())


def test_region_keys_cover_all_values():
    assert {features._region_key(v) for v in (0.1, 0.5, 0.9)} == {"upper", "middle", "lower"}


def test_mediapipe_failure_is_reported_without_paths(monkeypatch, tmp_path):
    """A missing/broken model must not crash; the fallback detector takes over."""
    pytest.importorskip("mediapipe")
    monkeypatch.setattr(features, "MODEL_PATH", tmp_path / "missing.task")
    monkeypatch.setattr(features, "_ensure_model", lambda: (_ for _ in ()).throw(OSError(str(tmp_path))))
    monkeypatch.setattr(features, "_landmarker", None)
    monkeypatch.setattr(features, "_landmarker_tried", False)
    assert features.mediapipe_available() is False
    assert features.MEDIAPIPE_ERROR == "OSError"               # type only, no file path
    assert str(tmp_path) not in features.MEDIAPIPE_ERROR


@pytest.mark.skipif(not SAMPLES, reason="private sample photos are not present")
@pytest.mark.parametrize("sample", SAMPLES, ids=lambda p: p.name[-12:])
def test_real_sample_has_valid_coordinates_and_honest_labels(sample):
    img = load_image_from_bytes(sample.read_bytes())
    results = [features.analyze_palm(img, side) for side in ("left", "right")]
    accepted = [r for r in results if r["palm_found"]]
    assert len(accepted) == 1, "exactly one slot should accept a single real palm photo"
    r = accepted[0]
    assert r["roi"].shape[:2] == r["line_map"].shape[:2]       # overlay matches the cut-out
    assert r["annotated"].ndim == 3 and r["annotated"].dtype == np.uint8
    a = r["analysis"]
    for f in a["detected_features"]:
        assert f["confidence"] in ("medium", "low")
        assert 0 <= f["length_vs_palm"] <= 1.0
        assert "not verified" in f["label_status"]
    names = [f["name"] for f in a["detected_features"] + a["uncertain_features"]]
    assert len(names) == len(set(names))                       # no duplicated line label
    assert a["detection_method"] in ("MediaPipe Hands", "Skin colour (backup)")
    assert "candidates, not proven" in a["note"]


def test_head_line_is_not_selected_from_upper_palm():
    """An upper-palm crease must not be labelled as the head line."""
    comps = [
        {"id": 1, "length": 90, "u": 0.50, "v": 0.22, "du": 0.52, "dv": 0.12, "ts": 0.50},
        {"id": 2, "length": 110, "u": 0.48, "v": 0.32, "du": 0.55, "dv": 0.10, "ts": 0.48},
        {"id": 3, "length": 100, "u": 0.50, "v": 0.50, "du": 0.50, "dv": 0.11, "ts": 0.50},
        {"id": 4, "length": 80, "u": 0.20, "v": 0.72, "du": 0.18, "dv": 0.42, "ts": 0.20},
    ]
    named, _ = features.label_lines(comps)
    assert named["heart"]["id"] == 1
    assert named["head"]["id"] == 3
    assert named["head"]["v"] >= 0.35


def test_head_line_without_heart_candidate_still_stays_out_of_upper_palm():
    comps = [
        {"id": 1, "length": 120, "u": 0.50, "v": 0.30, "du": 0.29, "dv": 0.10, "ts": 0.50},
        {"id": 2, "length": 100, "u": 0.50, "v": 0.48, "du": 0.48, "dv": 0.12, "ts": 0.50},
    ]
    named, _ = features.label_lines(comps)
    assert named["heart"] is None
    assert named["head"]["id"] == 2


def test_severely_blurred_image_is_rejected_before_hand_detection(monkeypatch):
    from src.preprocessing import check_image_quality
    blurred = np.full((500, 400, 3), 128, np.uint8)
    quality = check_image_quality(blurred)
    assert quality["blur_rejected"] is True

    def should_not_run(*args, **kwargs):
        raise AssertionError("hand detection must not run for a severely blurred photo")

    monkeypatch.setattr(features, "detect_palm", should_not_run)
    result = features.analyze_palm(blurred, "left", quality)
    assert result["palm_found"] is False
    assert result["reason"] == "blurry_image"
