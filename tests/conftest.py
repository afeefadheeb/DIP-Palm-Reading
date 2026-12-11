"""Shared test setup. No test uses the network, a real API key, or the user's .env file."""
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import knowledge, llm  # noqa: E402

SAMPLES = sorted((ROOT / "data" / "samples").glob("*.jp*g"))


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    """Every test starts with NO API keys, and never reads a local .env file."""
    for name in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_MODEL", "GEMINI_FALLBACK_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(llm, "_env_loaded", True)
    knowledge.reset()
    yield
    knowledge.reset()


@pytest.fixture
def kb_dir(tmp_path, monkeypatch):
    """An empty temporary knowledge folder that replaces the real one."""
    monkeypatch.setattr(knowledge, "KNOWLEDGE_DIR", tmp_path)
    knowledge.reset()
    return tmp_path


def make_png_bytes(img):
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


@pytest.fixture
def blank_bgr():
    return np.full((400, 300, 3), 255, np.uint8)


@pytest.fixture
def synthetic_palm_roi():
    """Skin-coloured square with three dark curved lines drawn on it (deterministic)."""
    img = np.full((300, 300, 3), (120, 150, 200), np.uint8)
    cv2.polylines(img, [np.array([[40, 70], [150, 55], [260, 80]], np.int32)], False, (40, 40, 60), 4)     # upper
    cv2.polylines(img, [np.array([[45, 130], [150, 140], [255, 170]], np.int32)], False, (40, 40, 60), 4)  # middle
    cv2.polylines(img, [np.array([[90, 100], [60, 180], [100, 270]], np.int32)], False, (40, 40, 60), 4)  # curved
    return img


@pytest.fixture
def analysis_both():
    def feat(key, name, region_key, region, direction_key, direction, conf="medium"):
        return {"key": key, "name": name, "region_key": region_key, "region": region,
                "direction_key": direction_key, "direction": direction,
                "length_vs_palm": 0.6, "confidence": conf,
                "label_status": "candidate label (estimated from position and direction, not verified)"}
    left = {"hand_side": "left", "image_quality": "acceptable", "minor_crease_count": 2,
            "detected_features": [feat("heart", "heart line", "upper", "upper palm (below the fingers)",
                                       "horizontal", "mostly horizontal")],
            "uncertain_features": [{"key": "head", "name": "head line", "status": "not clearly detected"}]}
    right = {"hand_side": "right", "image_quality": "poor", "minor_crease_count": 5,
             "detected_features": [feat("life", "life line", "middle", "middle of the palm",
                                        "vertical", "mostly vertical / curved")],
             "uncertain_features": []}
    return {"left": left, "right": right}
