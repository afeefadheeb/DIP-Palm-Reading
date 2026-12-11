"""
Knowledge base + retrieval (the RAG part).
Loads palmistry text files and finds the most relevant entries
for a question using TF-IDF similarity.

FILE FORMAT (plain UTF-8 .txt files in data/knowledge/):
    # lines that start with "#" are comments and are ignored
    TOPIC: Heart line overview
    CATEGORY: traditional          <- optional: traditional | computer_vision | limits
    The text of the entry (one or more lines).
    ---
    TOPIC: Next entry
    ...
Entries are separated by a line containing only "---".

TRANSLATIONS (optional): data/knowledge/ta/*.txt (Tamil) and data/knowledge/si/*.txt
(Sinhala) use the same format, but "TOPIC:" is the ENGLISH topic name (the key) and an
extra "TITLE:" line gives the translated title. If an entry has no translation,
the English entry is returned and marked translated=False.

The module never crashes because of missing or damaged files: it returns empty
results instead and records the problems in load_problems().
"""

import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "data" / "knowledge"
SUPPORTED_LANGS = ("en", "ta", "si")
VALID_CATEGORIES = {"traditional", "computer_vision", "limits"}

_cache = {}      # lang -> {"chunks": [...], "vectorizer": ..., "matrix": ...}
_problems = []   # human-readable notes about files that could not be used


def reset():
    """Forget everything that was loaded (used after changing KNOWLEDGE_DIR, and by tests)."""
    _cache.clear()
    _problems.clear()


def load_problems():
    """List of notes about files that were skipped or damaged (empty list = no problems)."""
    return list(_problems)


def _dir_for(lang):
    return KNOWLEDGE_DIR if lang == "en" else KNOWLEDGE_DIR / lang


def parse_text(text, source="(text)"):
    """Split the text of one file into entries. Malformed entries are skipped."""
    chunks = []
    for part in re.split(r"^\s*---\s*$", text.replace("\r\n", "\n"), flags=re.MULTILINE):
        lines = [l for l in part.strip().splitlines() if not l.strip().startswith("#")]
        while lines and not lines[0].strip():
            lines.pop(0)
        if not lines:
            continue
        topic, title, category = "General", None, "traditional"
        # read optional header lines in any order at the top of the entry
        while lines:
            head = lines[0].strip()
            upper = head.upper()
            if upper.startswith("TOPIC:"):
                topic = head.split(":", 1)[1].strip() or "General"
            elif upper.startswith("TITLE:"):
                title = head.split(":", 1)[1].strip() or None
            elif upper.startswith("CATEGORY:"):
                value = head.split(":", 1)[1].strip().lower()
                category = value if value in VALID_CATEGORIES else "traditional"
            else:
                break
            lines.pop(0)
        body = " ".join(l.strip() for l in lines).strip()
        if body:
            chunks.append({"topic": topic, "title": title or topic, "text": body,
                           "category": category, "source": source})
    return chunks


def load_chunks(lang="en"):
    """Read every .txt file for the language and split it into entries."""
    folder = _dir_for(lang)
    chunks = []
    if not folder.is_dir():
        if lang == "en":
            _problems.append("Knowledge folder not found.")
        return chunks
    for path in sorted(folder.glob("*.txt")):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            _problems.append(f"Could not read {path.name} (skipped).")
            continue
        found = parse_text(text, source=path.name)
        if not found:
            _problems.append(f"{path.name} has no usable entries.")
        chunks.extend(found)
    return chunks


def _build_index(lang="en"):
    if lang in _cache:
        return _cache[lang]
    chunks = load_chunks(lang)
    entry = {"chunks": chunks, "vectorizer": None, "matrix": None}
    if chunks:
        docs = [c["title"] + ". " + c["text"] + " " + c["topic"] for c in chunks]
        try:
            if lang == "en":
                vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            else:   # Tamil/Sinhala: character n-grams work without a language-specific tokenizer
                vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
            entry["matrix"] = vec.fit_transform(docs)
            entry["vectorizer"] = vec
        except ValueError:      # e.g. "empty vocabulary" when files contain no real words
            _problems.append("Knowledge text could not be indexed.")
    _cache[lang] = entry
    return entry


def retrieve(query, k=3, lang="en"):
    """Return the k most relevant knowledge entries for the query (best first).
    Returns [] when nothing relevant exists. For Tamil/Sinhala the translated entries are
    searched first; if none exist, the English entries are searched and translated."""
    if not isinstance(query, str) or not query.strip():
        return []
    lang = lang if lang in SUPPORTED_LANGS else "en"
    if lang != "en":
        found = _search(query, k, lang)
        if found:
            return found
    results = _search(query, k, "en")
    return [translate_chunk(c, lang) for c in results] if lang != "en" else results


def _search(query, k, lang):
    idx = _build_index(lang)
    if idx["vectorizer"] is None or not idx["chunks"]:
        return []
    q = idx["vectorizer"].transform([query])
    scores = cosine_similarity(q, idx["matrix"]).ravel()
    order = scores.argsort()[::-1][:k]
    return [dict(idx["chunks"][i], translated=(lang != "en"), score=round(float(scores[i]), 4))
            for i in order if scores[i] > 0]


def translate_chunk(chunk, lang):
    """Return the chunk in the language if a translation exists, else the same English chunk."""
    if lang == "en" or not chunk:
        return chunk
    for c in _build_index(lang)["chunks"]:
        if c["topic"].lower() == chunk["topic"].lower():
            return dict(c, translated=True, category=chunk.get("category", c["category"]))
    return dict(chunk, translated=False)


def get_by_topic(topic, lang="en"):
    """Get one entry by its exact (English) topic name, or None."""
    for c in _build_index("en")["chunks"]:
        if c["topic"].lower() == str(topic).lower():
            return translate_chunk(dict(c, translated=False), lang) if lang != "en" else c
    return None


def knowledge_count(lang="en"):
    return len(_build_index(lang if lang in SUPPORTED_LANGS else "en")["chunks"])
