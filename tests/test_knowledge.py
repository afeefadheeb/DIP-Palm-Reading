"""Tests 7-9: knowledge loading, retrieval, missing/damaged knowledge directory."""
from src import knowledge as kb


def test_real_knowledge_base_loads_all_entries():
    assert kb.knowledge_count() == 12
    assert kb.load_problems() == []
    topics = {c["topic"] for c in kb._build_index("en")["chunks"]}
    assert {"Heart line overview", "Head line overview", "Life line overview",
            "Career and work", "Money and finances", "Relationships and love",
            "Left hand versus right hand", "Line depth and clarity", "Limits and honesty"} <= topics


def test_every_english_topic_has_tamil_and_sinhala_translation():
    en = {c["topic"] for c in kb._build_index("en")["chunks"]}
    for lang in ("ta", "si"):
        assert {c["topic"] for c in kb._build_index(lang)["chunks"]} == en
        assert kb.knowledge_count(lang) == len(en)


def test_categories_separate_vision_from_tradition():
    cats = {c["topic"]: c["category"] for c in kb._build_index("en")["chunks"]}
    assert cats["How the image analysis works"] == "computer_vision"
    assert cats["Heart line overview"] == "traditional"
    assert cats["Limits and honesty"] == "limits"


def test_heart_line_query_returns_heart_line_first():
    results = kb.retrieve("what does the heart line mean?", k=3)
    assert results and results[0]["topic"] == "Heart line overview"
    assert results[0]["score"] > 0


def test_each_overview_is_found_by_its_own_name():
    for name in ("Heart line", "Head line", "Life line"):
        assert kb.retrieve(f"{name} overview", k=1)[0]["topic"] == f"{name} overview"


def test_retrieval_is_language_aware():
    ta = kb.retrieve("heart line", k=1, lang="ta")[0]
    si = kb.retrieve("heart line", k=1, lang="si")[0]
    assert ta["translated"] is True and "இதயக்" in ta["title"]
    assert si["translated"] is True and "හදවත්" in si["title"]
    native = kb.retrieve("இதயக் கோடு", k=1, lang="ta")          # question typed in Tamil
    assert native and native[0]["topic"] == "Heart line overview"


def test_irrelevant_or_empty_queries_return_empty_list():
    assert kb.retrieve("zzzqqq xxyyzz") == []
    assert kb.retrieve("") == [] and kb.retrieve("   ") == [] and kb.retrieve(None) == []


def test_get_by_topic_is_case_insensitive_and_returns_none_if_missing():
    assert kb.get_by_topic("limits and HONESTY")["category"] == "limits"
    assert kb.get_by_topic("does not exist") is None


def test_translate_chunk_falls_back_to_english_when_no_translation(kb_dir):
    (kb_dir / "a.txt").write_text("TOPIC: Only English\nSome text here.", encoding="utf-8")
    chunk = kb.get_by_topic("Only English")
    out = kb.translate_chunk(chunk, "ta")
    assert out["translated"] is False and out["text"] == "Some text here."


def test_missing_directory_does_not_crash(tmp_path, monkeypatch):
    monkeypatch.setattr(kb, "KNOWLEDGE_DIR", tmp_path / "does_not_exist")
    kb.reset()
    assert kb.knowledge_count() == 0
    assert kb.retrieve("heart line") == []
    assert kb.get_by_topic("Heart line overview") is None
    assert "Knowledge folder not found." in kb.load_problems()


def test_empty_directory_does_not_crash(kb_dir):
    assert kb.knowledge_count() == 0 and kb.retrieve("heart line") == []


def test_malformed_files_are_skipped_not_fatal(kb_dir):
    (kb_dir / "bad_bytes.txt").write_bytes(b"\xff\xfe\x00\x80 not utf-8 \xc3\x28")
    (kb_dir / "only_comments.txt").write_text("# nothing here\n# at all\n", encoding="utf-8")
    (kb_dir / "stopwords.txt").write_text("TOPIC: The\nthe and of a to", encoding="utf-8")
    (kb_dir / "good.txt").write_text("TOPIC: Heart line overview\nA curved line.", encoding="utf-8")
    assert kb.knowledge_count() == 2          # "stopwords" is loaded but unindexable words are tolerated
    assert kb.retrieve("heart line")[0]["topic"] == "Heart line overview"
    problems = " ".join(kb.load_problems())
    assert "bad_bytes.txt" in problems and "only_comments.txt" in problems


def test_only_stopword_knowledge_does_not_crash_indexing(kb_dir):
    (kb_dir / "s.txt").write_text("TOPIC: a\nthe and of", encoding="utf-8")
    assert kb.retrieve("anything") == []
    assert "could not be indexed" in " ".join(kb.load_problems())


def test_parse_text_format():
    text = "# comment\nTOPIC: One\nCATEGORY: limits\nLine a\nline b\n---\nNo topic line here\n---\n\n---\nTOPIC: Empty body\n"
    chunks = kb.parse_text(text, "f.txt")
    assert [c["topic"] for c in chunks] == ["One", "General"]
    assert chunks[0]["text"] == "Line a line b" and chunks[0]["category"] == "limits"
    assert chunks[1]["category"] == "traditional"             # default
    assert chunks[0]["source"] == "f.txt"


def test_unknown_category_falls_back_to_traditional():
    assert kb.parse_text("TOPIC: X\nCATEGORY: nonsense\nbody")[0]["category"] == "traditional"


def test_crlf_files_load_like_lf_files(kb_dir):
    (kb_dir / "win.txt").write_bytes(b"TOPIC: A\r\nbody one\r\n---\r\nTOPIC: B\r\nbody two\r\n")
    assert kb.knowledge_count() == 2
