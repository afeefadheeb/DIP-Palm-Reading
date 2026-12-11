"""Tests 1-3: image loading/decoding, invalid input, preprocessing output shape and type."""
import numpy as np
import pytest

from src import preprocessing as pp
from tests.conftest import make_png_bytes


def test_valid_png_decodes_to_bgr_uint8(blank_bgr):
    img = pp.load_image_from_bytes(make_png_bytes(blank_bgr))
    assert img is not None and img.dtype == np.uint8 and img.shape == (400, 300, 3)


def test_alpha_channel_is_flattened_on_white():
    rgba = np.zeros((200, 200, 4), np.uint8)          # fully transparent black
    img = pp.load_image_from_bytes(make_png_bytes(rgba))
    assert img.shape == (200, 200, 3)
    assert img.min() == 255                           # transparent -> white


def test_grayscale_png_becomes_three_channels():
    gray = np.full((200, 200), 90, np.uint8)
    img = pp.load_image_from_bytes(make_png_bytes(gray))
    assert img.shape == (200, 200, 3)


@pytest.mark.parametrize("bad", [b"", b"this is not an image", b"\x89PNG\r\n\x1a\nbroken", bytes(range(256)) * 10])
def test_empty_and_corrupt_bytes_return_none(bad):
    assert pp.load_image_from_bytes(bad) is None


def test_truncated_png_returns_none_not_crash(blank_bgr):
    data = make_png_bytes(blank_bgr)
    assert pp.load_image_from_bytes(data[: len(data) // 2]) is None


def test_oversized_upload_rejected():
    assert pp.load_image_from_bytes(b"0" * (pp.MAX_UPLOAD_BYTES + 1)) is None


def test_none_input_raises_clear_error():
    with pytest.raises(pp.ImageError):
        pp.ensure_bgr(None)


def test_zero_size_array_raises_clear_error():
    with pytest.raises(pp.ImageError):
        pp.run_pipeline(np.zeros((0, 0, 3), np.uint8))


def test_tiny_image_rejected_with_message():
    with pytest.raises(pp.ImageError, match="too small"):
        pp.ensure_bgr(np.zeros((10, 10, 3), np.uint8))


def test_wrong_dtype_rejected():
    with pytest.raises(pp.ImageError):
        pp.ensure_bgr(np.zeros((100, 100, 3), np.float32))


def test_pipeline_outputs_have_consistent_shape_and_type(blank_bgr):
    stages = pp.run_pipeline(blank_bgr)
    h, w = stages["gray"].shape
    assert max(h, w) == pp.MAX_SIDE
    for key in ("gray", "normalized", "blurred", "enhanced", "edges"):
        assert stages[key].dtype == np.uint8 and stages[key].shape == (h, w), key
    assert stages["original"].shape == (h, w, 3)          # RGB for display
    assert stages["resized_bgr"].shape == (h, w, 3)


def test_pipeline_accepts_grayscale_and_alpha_arrays():
    assert pp.run_pipeline(np.full((240, 320), 100, np.uint8))["gray"].ndim == 2
    assert pp.run_pipeline(np.zeros((240, 320, 4), np.uint8))["original"].shape[2] == 3


def test_resize_keeps_aspect_ratio():
    out = pp.resize_image(np.zeros((400, 200, 3), np.uint8), max_side=100)
    assert out.shape[:2] == (100, 50)


def test_quality_check_flags_dark_blurry_small_image():
    q = pp.check_image_quality(np.full((250, 250, 3), 10, np.uint8))
    assert q["ok"] is False and len(q["issues"]) >= 2
    assert {"width", "height", "sharpness", "brightness", "issues"} <= set(q)


# ---------- upload limits must be consistent everywhere ----------
def test_upload_limit_in_streamlit_config_matches_code():
    """The uploader must not promise a different limit than the code enforces (it used to show 200 MB)."""
    import re
    from pathlib import Path
    cfg = (Path(__file__).resolve().parent.parent / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    mb = int(re.search(r"maxUploadSize\s*=\s*(\d+)", cfg).group(1))
    assert mb == pp.MAX_UPLOAD_MB and mb * 1024 * 1024 == pp.MAX_UPLOAD_BYTES


def test_user_facing_size_text_mentions_the_real_limit():
    from src.ui_text import TEXT
    assert all(f"{pp.MAX_UPLOAD_MB} MB" in TEXT["file_too_big"][l] for l in ("en", "ta", "si"))


def test_phone_sized_photo_is_accepted_but_tiny_or_huge_is_not():
    assert pp.ensure_bgr(np.zeros((6000, 8000, 3), np.uint8)).shape == (6000, 8000, 3)   # 48 MP phone photo
    with pytest.raises(pp.ImageError, match="too small"):
        pp.ensure_bgr(np.zeros((150, 150, 3), np.uint8))
    with pytest.raises(pp.ImageError, match="too large"):
        pp.ensure_bgr(np.zeros((8000, 8000, 3), np.uint8))                                  # 64 MP


def test_between_minimum_and_recommended_size_is_accepted_but_flagged():
    q = pp.check_image_quality(np.random.default_rng(1).integers(0, 255, (300, 300, 3), dtype=np.uint8))
    assert any("Resolution is too low" in i for i in q["issues"])
