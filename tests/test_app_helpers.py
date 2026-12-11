"""Test 15: application helpers that can be tested without a browser, plus a Streamlit start-up check."""
from pathlib import Path

import pytest

from src.ui_text import TEXT, LANGUAGES, LLM_LANGUAGE, t

ROOT = Path(__file__).resolve().parent.parent


def test_every_ui_text_has_all_three_languages():
    missing = [k for k, v in TEXT.items() if not all(v.get(l) for l in ("en", "ta", "si"))]
    assert missing == []


def test_language_tables_are_consistent():
    assert set(LANGUAGES.values()) == set(LLM_LANGUAGE) == {"en", "ta", "si"}


def test_t_falls_back_to_english_then_key():
    assert t("analyze", "xx") == TEXT["analyze"]["en"]
    assert t("no_such_key", "en") == "no_such_key"


def test_format_placeholders_match_across_languages():
    import re
    for key, entry in TEXT.items():
        sets = {lang: set(re.findall(r"{(\w+)}", text)) for lang, text in entry.items()}
        assert len({frozenset(s) for s in sets.values()}) == 1, key


def test_required_assets_and_model_exist():
    assert (ROOT / "models" / "hand_landmarker.task").stat().st_size > 1_000_000
    assert (ROOT / "assets" / "background.jpg").is_file()
    assert (ROOT / "requirements.txt").is_file() and (ROOT / "README.md").is_file()


def test_all_python_files_compile():
    import py_compile
    for path in list(ROOT.glob("*.py")) + list((ROOT / "src").glob("*.py")):
        py_compile.compile(str(path), doraise=True)


def test_streamlit_app_starts_without_uploads_in_offline_mode():
    at = pytest.importorskip("streamlit.testing.v1").AppTest.from_file(str(ROOT / "app.py"), default_timeout=90)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Upload at least one palm" in i.value for i in at.info)        # new guidance is shown
    analyze = [b for b in at.button if b.label == "Analyze palms"][0]
    assert analyze.disabled is True                                           # nothing to analyse yet
    assert any("Offline mode" in w.value for w in at.sidebar.warning)         # no key -> offline notice


@pytest.mark.parametrize("choice", list(LANGUAGES))
def test_streamlit_app_runs_in_every_language(choice):
    at = pytest.importorskip("streamlit.testing.v1").AppTest.from_file(str(ROOT / "app.py"), default_timeout=90)
    at.run()
    at.sidebar.selectbox[0].select(choice).run()
    assert not at.exception, [e.value for e in at.exception]


# ---------- end-to-end UI flows (Streamlit AppTest, offline mode, no network) ----------
from tests.conftest import SAMPLES, make_png_bytes  # noqa: E402


def _app():
    at = pytest.importorskip("streamlit.testing.v1").AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    return at.run()


def _click_analyze(at):
    [b for b in at.button if b.label == "Analyze palms"][0].click().run()


@pytest.mark.parametrize("bad", [b"this is not an image", b""], ids=["corrupt", "empty"])
def test_corrupt_or_empty_upload_shows_error_and_does_not_crash(bad):
    """Regression: the photo preview used to crash the whole page on a corrupt file."""
    at = _app()
    at.file_uploader[0].upload("palm.jpg", bad, "image/jpeg")
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("not a valid image" in e.value for e in at.error)
    _click_analyze(at)
    assert not at.exception, [e.value for e in at.exception]
    assert any("Left palm" in e.value for e in at.error)


def test_valid_image_that_is_not_a_palm_is_rejected_honestly():
    import numpy as np
    at = _app()
    at.file_uploader[1].upload("blank.png", make_png_bytes(np.full((400, 300, 3), 255, np.uint8)), "image/png")
    at.run()
    _click_analyze(at)
    assert not at.exception, [e.value for e in at.exception]
    assert any("NOT A PALM" in e.value for e in at.error)
    assert not any("accepted" in s.value.lower() for s in at.success)          # nothing is "found"
    assert any("At least one palm must be accepted" in e.value for e in at.error)   # report is blocked, with reason


@pytest.mark.skipif(len(SAMPLES) < 2, reason="private sample photos are not present")
def test_one_palm_report_and_chat_flow_offline_with_real_photo():
    left_photo, right_photo = (p.read_bytes() for p in SAMPLES[:2])
    at = _app()
    at.file_uploader[1].upload("r.jpg", right_photo, "image/jpeg")           # only the right slot
    at.run()
    _click_analyze(at)
    assert not at.exception and len([s for s in at.success if "Palm accepted" in s.value]) == 1
    [b for b in at.button if b.label == "Generate palm report"][0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Only one palm was accepted" in i.value for i in at.info)
    assert any("Only the right palm was analysed" in m.value for m in at.markdown)
    at.chat_input[0].set_value("What is the life line?").run()
    assert not at.exception and len(at.chat_message) == 2


@pytest.mark.skipif(len(SAMPLES) < 2, reason="private sample photos are not present")
@pytest.mark.parametrize("choice,heading", [("தமிழ் (Tamil)", "பட ஆய்வில் கண்டறியப்பட்டவை"),
                                            ("සිංහල (Sinhala)", "රූප විශ්ලේෂණයෙන් සොයාගත් දේ")])
def test_two_palm_offline_report_is_written_in_selected_language(choice, heading):
    from src.ui_text import t
    left_photo, right_photo = (p.read_bytes() for p in SAMPLES[:2])
    lang = {"தமிழ் (Tamil)": "ta", "සිංහල (Sinhala)": "si"}[choice]
    at = _app()
    at.sidebar.selectbox[0].select(choice).run()
    at.file_uploader[0].upload("l.jpg", left_photo, "image/jpeg")
    at.file_uploader[1].upload("r.jpg", right_photo, "image/jpeg")
    at.run()
    [b for b in at.button if b.label == t("analyze", lang)][0].click().run()
    [b for b in at.button if b.label == t("gen_report", lang)][0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert any(heading in m.value for m in at.markdown)
    assert not any("## 1. What the image analysis found" in m.value for m in at.markdown)
