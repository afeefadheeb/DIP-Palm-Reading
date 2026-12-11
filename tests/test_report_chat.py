"""Tests 12-14: offline language selection, report from complete / partial / empty analysis, chatbot fallback."""
from unittest import mock

import pytest

from src import chatbot, report
from src.llm import LLMError
from src.offline_text import tx, TEXT


@pytest.fixture
def offline(monkeypatch):
    monkeypatch.setattr(report, "has_key", lambda: False)
    monkeypatch.setattr(chatbot, "has_key", lambda: False)


# ---------- complete analysis ----------
def test_complete_offline_report_english(offline, analysis_both):
    r = report.generate_report(analysis_both, "English")
    assert r["mode"] == "offline" and r["error"] is None and r["language"] == "English"
    text = r["text"]
    assert "Left palm" in text and "Right palm" in text
    assert "heart line" in text and "life line" in text
    assert "head line: not reliable, not interpreted" in text      # uncertain line is NOT interpreted
    assert "Both palms were analysed" in text
    assert "not science" in text and "Limits of this reading" in text


@pytest.mark.parametrize("language,code,heading_word", [("Tamil", "ta", "இடது உள்ளங்கை"), ("Sinhala", "si", "වම් අත්ල")])
def test_offline_report_respects_selected_language(offline, analysis_both, language, code, heading_word):
    r = report.generate_report(analysis_both, language)
    assert r["language"] == language
    assert tx("h_found", code) in r["text"] and tx("h_limits", code) in r["text"]
    assert heading_word in r["text"]
    assert tx("compare_both", code) in r["text"]
    assert "## 1. What the image analysis found" not in r["text"]  # English headings are not reused
    assert tx("name_heart", code) in r["text"]                      # translated line names
    assert "Traditionally it is linked" not in r["text"]            # translated knowledge, not English


def test_report_only_interprets_detected_lines(offline, analysis_both):
    text = report.generate_report(analysis_both, "English")["text"]
    assert "heart line is the curved line" in text.lower()          # detected -> explained
    assert "life line is the curved line" in text.lower()
    assert "head line is the line that runs" not in text.lower()    # uncertain -> not explained
    assert "The fate line, also called" not in text                 # fate-line overview not given (never detected)


def test_computer_vision_notes_are_kept_apart_from_tradition(offline, analysis_both):
    text = report.generate_report(analysis_both, "English")["text"]
    trad_section = text.split("## 2.")[1].split("## 3.")[0]
    assert "pretrained hand-landmark model" not in trad_section     # CV explanation is not in the tradition section
    assert "accuracy is unknown" in text.split("## 4.")[1]          # it appears under the limits section


def test_sources_list_matches_used_topics(offline, analysis_both):
    r = report.generate_report(analysis_both, "English")
    assert "Heart line overview" in r["sources"] and "Head line overview" not in r["sources"]


# ---------- partial analysis ----------
def test_one_palm_report_works_and_says_comparison_impossible(offline, analysis_both):
    r = report.generate_report({"right": analysis_both["right"]}, "English")
    assert "**Right palm**" in r["text"] and "**Left palm**" not in r["text"]   # no findings block for the missing hand
    assert "Only the right palm was analysed" in r["text"]


def test_one_palm_report_in_tamil(offline, analysis_both):
    r = report.generate_report({"left": analysis_both["left"]}, "Tamil")
    assert tx("compare_one", "ta", side=tx("side_left", "ta")) in r["text"]


def test_palm_with_no_lines_gives_honest_message_and_no_tradition(offline):
    empty_palm = {"hand_side": "left", "image_quality": "poor", "detected_features": [],
                  "uncertain_features": [], "minor_crease_count": 0}
    r = report.generate_report({"left": empty_palm}, "English")
    assert "No palm lines were detected clearly." in r["text"]
    assert "No line was detected clearly enough to read" in r["text"]
    assert r["sources"] == []


def test_palm_with_only_uncertain_lines_gives_no_tradition(offline):
    palm = {"hand_side": "left", "image_quality": "acceptable", "detected_features": [],
            "uncertain_features": [{"key": "heart", "name": "heart line", "status": "not clearly detected"}]}
    r = report.generate_report({"left": palm}, "English")
    assert "heart line: not reliable, not interpreted" in r["text"]
    assert "No line was detected clearly enough to read" in r["text"]


# ---------- empty / malformed analysis ----------
@pytest.mark.parametrize("bad", [{}, None, [], "text", {"left": None}, {"middle": {"x": 1}}])
def test_empty_or_malformed_analysis_never_crashes(offline, bad):
    r = report.generate_report(bad, "English")
    assert r["mode"] == "offline" and "No report available" in r["text"] and r["sources"] == []


@pytest.mark.parametrize("language", ["Tamil", "Sinhala"])
def test_empty_analysis_message_is_translated(offline, language):
    assert tx("no_analysis", language) in report.generate_report({}, language)["text"]


def test_missing_feature_keys_do_not_crash_offline_report(offline):
    palm = {"detected_features": [{"name": "heart line", "confidence": "low"}], "uncertain_features": [{}]}
    assert "heart line" in report.generate_report({"left": palm}, "Tamil")["text"]


def test_report_without_knowledge_files_still_works(offline, analysis_both, kb_dir):
    r = report.generate_report(analysis_both, "English")
    assert r["mode"] == "offline" and "Palmistry is traditional and not scientific" in r["text"]


# ---------- AI path (mocked) ----------
def test_ai_report_uses_only_real_data_in_prompt(monkeypatch, analysis_both):
    monkeypatch.setattr(report, "has_key", lambda: True)
    with mock.patch.object(report, "generate", return_value="AI TEXT") as gen:
        r = report.generate_report(analysis_both, "Tamil")
    assert r == {"text": "AI TEXT", "mode": "ai", "sources": r["sources"], "error": None, "language": "Tamil"}
    prompt = gen.call_args[0][1][0]["content"]
    assert "Write the WHOLE report in Tamil" in prompt and "heart line" in prompt
    assert "Head line overview" not in prompt                         # undetected line's meaning is not sent


def test_ai_failure_falls_back_to_offline_in_selected_language(monkeypatch, analysis_both):
    monkeypatch.setattr(report, "has_key", lambda: True)
    with mock.patch.object(report, "generate", side_effect=LLMError("Quota or rate limit reached (429).")):
        r = report.generate_report(analysis_both, "Sinhala")
    assert r["mode"] == "offline" and r["language"] == "Sinhala"
    assert "429" in r["error"] and tx("h_found", "si") in r["text"]


# ---------- chatbot ----------
def test_offline_chat_answers_in_each_language(offline, analysis_both):
    for language, code in (("English", "en"), ("Tamil", "ta"), ("Sinhala", "si")):
        answer = chatbot.chat_reply([], "tell me about the heart line", analysis_both, "", language)
        assert tx("chat_banner", code) in answer


def test_offline_chat_flags_lines_that_were_not_detected(offline, analysis_both):
    answer = chatbot.chat_reply([], "what is the head line?", analysis_both, "", "English")
    assert "not clearly detected" in answer
    detected = chatbot.chat_reply([], "what is the heart line?", analysis_both, "", "English")
    assert "not clearly detected" not in detected


def test_offline_chat_with_nothing_relevant(offline, analysis_both):
    assert tx("chat_nothing", "en") in chatbot.chat_reply([], "zzzqqq", analysis_both, "", "English")
    assert tx("chat_nothing", "si") in chatbot.chat_reply([], "zzzqqq", analysis_both, "", "Sinhala")


def test_chat_ai_failure_falls_back_without_error_details(monkeypatch, analysis_both):
    monkeypatch.setattr(chatbot, "has_key", lambda: True)
    with mock.patch.object(chatbot, "generate", side_effect=LLMError("secret-ish detail 429")):
        answer = chatbot.chat_reply([], "heart line?", analysis_both, "", "English")
    assert "secret-ish" not in answer and tx("ai_failed", "en") in answer


def test_chat_ai_success_passes_language_and_history(monkeypatch, analysis_both):
    monkeypatch.setattr(chatbot, "has_key", lambda: True)
    history = [{"role": "assistant", "content": "x"}, {"role": "user", "content": "a"}]
    with mock.patch.object(chatbot, "generate", return_value="AI ANSWER") as gen:
        assert chatbot.chat_reply(history, "heart?", analysis_both, "REPORT", "Sinhala") == "AI ANSWER"
    system, messages = gen.call_args[0][0], gen.call_args[0][1]
    assert "Always answer in Sinhala" in system and "REPORT" in system
    assert messages[0]["role"] == "user" and messages[-1]["content"] == "heart?"


# ---------- translation completeness ----------
def test_every_offline_sentence_exists_in_all_languages():
    for key, entry in TEXT.items():
        assert all(entry.get(l) for l in ("en", "ta", "si")), key


def test_unknown_language_falls_back_to_english():
    assert tx("h_limits", "xx") == tx("h_limits", "en")


def test_report_uses_model_selected_in_sidebar(monkeypatch, analysis_both):
    monkeypatch.setattr(report, "has_key", lambda: True)
    with mock.patch.object(report, "generate", return_value="MODEL REPORT") as gen:
        result = report.generate_report(analysis_both, "English", model="gemini-3.5-flash-lite")
    assert result["mode"] == "ai"
    assert gen.call_args.kwargs["model"] == "gemini-3.5-flash-lite"


def test_chatbot_uses_model_selected_in_sidebar(monkeypatch, analysis_both):
    monkeypatch.setattr(chatbot, "has_key", lambda: True)
    with mock.patch.object(chatbot, "generate", return_value="MODEL CHAT") as gen:
        answer = chatbot.chat_reply([], "heart line?", analysis_both, "REPORT", "English",
                                    model="gemini-3.1-flash-lite")
    assert answer == "MODEL CHAT"
    assert gen.call_args.kwargs["model"] == "gemini-3.1-flash-lite"
