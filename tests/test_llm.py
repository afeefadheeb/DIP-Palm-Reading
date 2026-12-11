"""Tests 10, 11, 16: missing API key, API failures/fallbacks (mocked), configuration without secrets."""
import re
from pathlib import Path
from unittest import mock

import pytest
import requests

from src import llm

KEY = "TEST-SECRET-KEY-123"
ROOT = Path(__file__).resolve().parent.parent


def fake_response(status=200, payload=None, text="raw provider text"):
    r = mock.Mock()
    r.status_code = status
    r.text = text
    r.json.return_value = payload if payload is not None else {}
    return r


def ok_payload(text="hello"):
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


@pytest.fixture
def with_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", KEY)
    monkeypatch.setenv("GEMINI_MODEL", "model-a")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "model-b, model-c")
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)


MSG = [{"role": "user", "content": "hi"}]


# ---------- missing key ----------
def test_no_key_means_offline_and_clear_error():
    assert llm.has_key() is False
    with mock.patch.object(llm.requests, "post") as post:
        with pytest.raises(llm.LLMError, match="offline"):
            llm.generate("sys", MSG)
        post.assert_not_called()                                  # no network call without a key


@pytest.mark.parametrize("value", ["", "   ", "your_key_here", "YOUR_KEY_HERE"])
def test_placeholder_keys_are_ignored(monkeypatch, value):
    monkeypatch.setenv("GEMINI_API_KEY", value)
    assert llm.has_key() is False


def test_second_key_is_used_and_duplicates_removed(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k1")
    monkeypatch.setenv("GEMINI_API_KEY_2", "k1")
    assert llm._settings()[0] == ["k1"]
    monkeypatch.setenv("GEMINI_API_KEY_2", "k2")
    assert llm._settings()[0] == ["k1", "k2"]


def test_models_come_from_environment_in_order(with_key):
    assert llm._settings()[1] == ["model-a", "model-b", "model-c"]


def test_default_model_used_when_unset(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    assert llm._settings()[1] == [llm.DEFAULT_MODEL]


def test_dotenv_file_never_overrides_real_environment(monkeypatch, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_API_KEY=from_file\n", encoding="utf-8")
    monkeypatch.setattr(llm, "ENV_PATH", env_file)
    monkeypatch.setattr(llm, "_env_loaded", False)
    monkeypatch.setenv("GEMINI_API_KEY", "from_environment")
    assert llm._settings()[0] == ["from_environment"]


# ---------- success ----------
def test_success_returns_text_and_sends_key_only_in_header(with_key):
    with mock.patch.object(llm.requests, "post", return_value=fake_response(200, ok_payload("answer"))) as post:
        assert llm.generate("sys", MSG) == "answer"
    args, kwargs = post.call_args
    assert KEY not in args[0]                                     # never in the URL
    assert kwargs["headers"]["x-goog-api-key"] == KEY
    assert kwargs["timeout"] == llm.REQUEST_TIMEOUT


# ---------- failures and fallbacks ----------
def test_quota_error_falls_back_to_next_model(with_key):
    responses = [fake_response(429), fake_response(200, ok_payload("from b"))]
    with mock.patch.object(llm.requests, "post", side_effect=responses) as post:
        assert llm.generate("s", MSG) == "from b"
    assert "model-b" in post.call_args[0][0]


def test_model_404_falls_back_to_next_model(with_key):
    with mock.patch.object(llm.requests, "post", side_effect=[fake_response(404), fake_response(200, ok_payload("ok"))]):
        assert llm.generate("s", MSG) == "ok"


def test_bad_key_stops_trying_other_models_for_that_key(with_key):
    with mock.patch.object(llm.requests, "post", return_value=fake_response(403, text=f"bad {KEY}")) as post:
        with pytest.raises(llm.LLMError) as err:
            llm.generate("s", MSG)
    assert post.call_count == 1
    assert KEY not in str(err.value) and "raw provider text" not in str(err.value)


def test_server_error_retries_are_bounded(with_key):
    with mock.patch.object(llm.requests, "post", return_value=fake_response(503)) as post:
        with pytest.raises(llm.LLMError):
            llm.generate("s", MSG)
    assert post.call_count == llm.TRIES_PER_MODEL * 3             # 3 models, bounded tries each


def test_timeout_is_bounded_and_reported(with_key):
    with mock.patch.object(llm.requests, "post", side_effect=requests.Timeout("slow")) as post:
        with pytest.raises(llm.LLMError, match="timed out"):
            llm.generate("s", MSG)
    assert post.call_count == llm.TRIES_PER_MODEL * 3


def test_network_exception_text_never_leaks_into_error(with_key):
    boom = requests.ConnectionError(f"failed for header x-goog-api-key: {KEY} at C:\\Users\\someone")
    with mock.patch.object(llm.requests, "post", side_effect=boom):
        with pytest.raises(llm.LLMError) as err:
            llm.generate("s", MSG)
    assert KEY not in str(err.value) and "Users" not in str(err.value)
    assert "ConnectionError" in str(err.value)


@pytest.mark.parametrize("payload", [{}, {"candidates": []}, {"candidates": [{"content": {}}]}, "not a dict", None])
def test_invalid_200_responses_become_errors(with_key, payload):
    resp = fake_response(200)
    resp.json.return_value = payload
    with mock.patch.object(llm.requests, "post", return_value=resp):
        with pytest.raises(llm.LLMError):
            llm.generate("s", MSG)


def test_non_json_200_response_is_handled(with_key):
    resp = fake_response(200)
    resp.json.side_effect = ValueError("no json")
    with mock.patch.object(llm.requests, "post", return_value=resp):
        with pytest.raises(llm.LLMError):
            llm.generate("s", MSG)


def test_empty_answer_is_an_error_not_success(with_key):
    with mock.patch.object(llm.requests, "post", return_value=fake_response(200, ok_payload("   "))):
        with pytest.raises(llm.LLMError, match="Empty"):
            llm.generate("s", MSG)


# ---------- configuration without real secrets ----------
def test_env_example_has_only_placeholders():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    values = dict(l.split("=", 1) for l in text.splitlines() if "=" in l and not l.lstrip().startswith("#"))
    assert values["GEMINI_API_KEY"].strip() == "" and values["GEMINI_API_KEY_2"].strip() == ""


def test_submission_tree_has_no_real_env_file_or_key_pattern():
    assert not (ROOT / ".env").exists(), "a real .env must not be in the project"
    pattern = re.compile(r"AIza[0-9A-Za-z_\-]{30,}")
    skip = {".venv", "venv", "__pycache__", ".git", ".pytest_cache", "samples"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or skip & set(path.relative_to(ROOT).parts):
            continue
        if path.suffix.lower() in {".py", ".txt", ".md", ".toml", ".example", ".cfg", ".json", ".yml", ".yaml", ""}:
            assert not pattern.search(path.read_text(encoding="utf-8", errors="ignore")), path.name


def test_gitignore_protects_secrets_and_clutter():
    lines = {l.strip() for l in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()}
    assert {".env", ".env.*", ".venv/", "__pycache__/", ".idea/", ".pytest_cache/", "*.log"} <= lines
    assert "!.env.example" in lines


def test_explicit_gemini_model_selection_uses_only_selected_model(with_key):
    with mock.patch.object(llm.requests, "post", return_value=fake_response(200, ok_payload("selected"))) as post:
        assert llm.generate("sys", MSG, model="gemini-3.5-flash-lite") == "selected"
    assert post.call_count == 1
    assert "/models/gemini-3.5-flash-lite:generateContent" in post.call_args.args[0]


def test_dahl_model_selection(monkeypatch):
    monkeypatch.setenv("DAHL_API_KEY", "test-key")
    response = mock.Mock(status_code=200)
    response.json.return_value = {"choices": [{"message": {"content": "Answer"}}]}
    for model in llm.DAHL_MODEL_OPTIONS.values():
        with mock.patch.object(llm.requests, "post", return_value=response) as post:
            assert llm.generate("sys", MSG, model=model) == "Answer"
            assert post.call_args.kwargs["json"]["model"] == model
            assert post.call_args.args[0] == "https://inference.dahl.global/v1/chat/completions"
            assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer test-key"


def test_dahl_no_credits(monkeypatch):
    monkeypatch.setenv("DAHL_API_KEY", "test-key")
    with mock.patch.object(llm.requests, "post", return_value=mock.Mock(status_code=402)):
        with pytest.raises(llm.LLMError):
            llm.generate("sys", MSG, model=next(iter(llm.DAHL_MODEL_OPTIONS.values())))
