"""
Report generation.
Image observations -> retrieve knowledge (RAG) -> LLM -> structured report.
The report can be written in English, Tamil or Sinhala.
If no API key is set (or the AI fails), an OFFLINE report is built from the actual analysis
results and the knowledge base, in the selected language (Tamil/Sinhala texts come from
translated knowledge files and src/offline_text.py).

The report works with ONE or TWO palms. Only palms that were really analysed appear in it.
"""

import json

from src.knowledge import retrieve, get_by_topic, translate_chunk
from src.llm import generate, has_key, is_dahl_model, model_available, LLMError
from src.offline_text import tx, lang_code

SYSTEM_PROMPT = """You are a traditional palmistry guide inside a student image-processing project.
You write in simple, clear words that are easy to understand for non-native speakers.

STRICT RULES:
1. Use ONLY the line observations in the DATA. Never invent a line, mark or shape that is not listed.
2. A line in "uncertain_features" is NOT confirmed. Say clearly that it could not be read reliably. Do not interpret it.
3. Use the KNOWLEDGE entries for the traditional meanings. Do not add meanings that are not supported by them.
4. Always separate two things: (a) what the image analysis found, (b) what palmistry traditionally says about it.
5. Use careful words like "traditionally", "is said to", "may suggest". Never say "you will".
6. Do not give medical, health, legal or financial advice. Do not predict death, illness, wealth or the exact future.
7. Palmistry is not science. Say this clearly.
"""

REPORT_TEMPLATE = """Write the WHOLE report in {language}, including the headings. Use simple words.
Write the palm reading report using exactly these sections with markdown headings:

## 1. What the image analysis found
(Short list for each palm that is present in the DATA: lines detected, lines uncertain, image quality.)

## 2. Personality themes
## 3. Career and work
## 4. Money and finances (traditional beliefs only)
## 5. Relationships and emotions
## 6. Future-oriented reflections (general and gentle, no predictions)
## 7. Left palm vs right palm
(If only one palm has data, say that a comparison is not possible.)

## 8. Limits of this reading
(Say it is traditional and not scientific. Mention that line labels are estimates from a computer program.)

DATA (from image processing):
{data}

KNOWLEDGE (traditional palmistry notes):
{knowledge}
"""

GENERAL_QUERIES = [
    "career and work", "money and finances", "relationships and love",
    "left hand versus right hand", "line depth and clarity",
]


def clean_analysis(analysis):
    """Keep only real analysis dictionaries for 'left' and 'right'."""
    if not isinstance(analysis, dict):
        return {}
    return {side: data for side, data in analysis.items()
            if side in ("left", "right") and isinstance(data, dict)}


def detected_lines(analysis):
    """Names of the lines that were detected (e.g. 'heart line') in any palm."""
    names = []
    for data in clean_analysis(analysis).values():
        for f in data.get("detected_features", []):
            if isinstance(f, dict) and f.get("name") and f["name"] not in names:
                names.append(f["name"])
    return names


def collect_knowledge(analysis):
    """Find the (English) knowledge entries that match the DETECTED lines.
    Meanings of lines that were not detected are never included."""
    lines = detected_lines(analysis)
    if not lines:
        return []
    queries = [f"{name.capitalize()} overview" for name in lines] + GENERAL_QUERIES
    chosen, seen = [], set()
    for q in queries:
        for chunk in retrieve(q, k=2):
            if chunk.get("category") != "traditional":
                continue
            # a line-overview entry is only allowed if that line was detected
            if chunk["topic"].lower().endswith(" line overview"):
                if chunk["topic"][:-len(" overview")].lower() not in [n.lower() for n in lines]:
                    continue
            if chunk["topic"] not in seen:
                seen.add(chunk["topic"])
                chosen.append(chunk)
    return chosen[:14]


def knowledge_to_text(chunks):
    return "\n".join(f"- [{c['topic']}] {c['text']}" for c in chunks)


def _line_text(f, lc):
    """One bullet for a detected line, in the selected language."""
    key = f.get("key")
    name = tx(f"name_{key}", lc) if key in ("heart", "head", "life") else f.get("name", "?")
    region = tx(f"region_{f['region_key']}", lc) if f.get("region_key") else f.get("region", "?")
    direction = tx(f"dir_{f['direction_key']}", lc) if f.get("direction_key") else f.get("direction", "?")
    conf = f.get("confidence", "low")
    conf_text = tx(f"c_{conf}", lc) if conf in ("medium", "low") else str(conf)
    return f"- {name}: {region}, {direction} ({tx('confidence', lc)}: {conf_text}) - {tx('candidate', lc)}"


def _offline_report(analysis, chunks, language="English"):
    """Report without an LLM, from the real analysis results + knowledge base."""
    lc = lang_code(language)
    analysis = clean_analysis(analysis)
    if not analysis:
        return tx("no_analysis", lc)

    out = [tx("banner", lc), "", tx("h_found", lc)]
    for side in ("left", "right"):
        data = analysis.get(side)
        if data is None:
            continue
        quality = tx("q_acceptable", lc) if data.get("image_quality") == "acceptable" else tx("q_poor", lc)
        out.append(f"**{tx('palm_' + side, lc)}** ({tx('quality', lc)}: {quality})")
        detected = [f for f in data.get("detected_features", []) if isinstance(f, dict)]
        uncertain = [f for f in data.get("uncertain_features", []) if isinstance(f, dict)]
        for f in detected:
            out.append(_line_text(f, lc))
        for f in uncertain:
            key = f.get("key")
            name = tx(f"name_{key}", lc) if key in ("heart", "head", "life") else f.get("name", "?")
            out.append(f"- {name}: {tx('uncertain', lc)}")
        if not detected and not uncertain:
            out.append(f"- {tx('no_lines', lc)}")
        out.append("")

    out.append(tx("h_trad", lc))
    traditional = [c for c in chunks if c.get("category") == "traditional"]
    if not detected_lines(analysis) or not traditional:
        out.append(tx("no_trad", lc))
    else:
        for c in traditional:
            c = translate_chunk(c, lc)
            out.append(f"**{c.get('title', c['topic'])}.** {c['text']}\n")

    out.append("")
    out.append(tx("h_compare", lc))
    if len(analysis) == 2:
        out.append(tx("compare_both", lc))
    else:
        only = next(iter(analysis))
        out.append(tx("compare_one", lc, side=tx(f"side_{only}", lc)))

    out.append("")
    out.append(tx("h_limits", lc))
    limits = get_by_topic("Limits and honesty", lc)
    out.append(limits["text"] if limits else tx("limits_default", lc))
    cv_limits = get_by_topic("Image quality and detection limits", lc)
    if cv_limits:
        out.append(cv_limits["text"])
    return "\n".join(out)


def generate_report(analysis, language="English", model=None):
    """
    analysis: {"left": {...}, "right": {...}} (only palms that were accepted; one is enough)
    language: "English", "Tamil" or "Sinhala"
    Returns {"text", "mode", "sources", "error", "language"}
      mode "ai"      - written by the selected Gemini or local DeepSeek model
      mode "offline" - built from the analysis + knowledge base (also used when the AI fails)
    """
    analysis = clean_analysis(analysis)
    chunks = collect_knowledge(analysis)
    topics = [c["topic"] for c in chunks]

    if not analysis:
        return {"text": _offline_report(analysis, chunks, language), "mode": "offline",
                "sources": [], "error": None, "language": language}

    if not (model_available(model) if is_dahl_model(model) else has_key()):
        return {"text": _offline_report(analysis, chunks, language), "mode": "offline",
                "sources": topics, "error": None, "language": language}

    prompt = REPORT_TEMPLATE.format(
        language=language,
        data=json.dumps(analysis, indent=2, ensure_ascii=False),
        knowledge=knowledge_to_text(chunks),
    )
    try:
        text = generate(SYSTEM_PROMPT, [{"role": "user", "content": prompt}],
                        temperature=0.5, max_tokens=4096, model=model)
        return {"text": text, "mode": "ai", "sources": topics, "error": None,
                "language": language}
    except LLMError as e:
        return {"text": _offline_report(analysis, chunks, language), "mode": "offline",
                "sources": topics, "error": str(e), "language": language}
