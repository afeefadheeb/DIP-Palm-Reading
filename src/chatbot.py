"""
Context-aware chatbot.
Every answer uses: the image analysis, the generated report, and knowledge
retrieved for the current question. It keeps the last turns as memory.
It answers in the language chosen in the app (also in offline mode).
"""

import json

from src.knowledge import retrieve
from src.llm import generate, has_key, is_dahl_model, model_available, LLMError
from src.offline_text import tx, lang_code
from src.report import detected_lines

MAX_HISTORY = 6  # recent messages sent to the model (smaller = less quota used)

CHAT_SYSTEM = """You are a friendly palmistry assistant inside a student image-processing project.
Use simple words that are easy for non-native speakers. Keep answers short (3 to 6 sentences).

STRICT RULES:
1. Base your answers on the ANALYSIS DATA, the REPORT and the KNOWLEDGE below.
2. Never invent a line or feature that is not in the ANALYSIS DATA. If the user asks about something that was not detected (for example a fate line or a marriage line), say it was not detected in the image and that you cannot read it.
3. Lines in "uncertain_features" are not confirmed. Say so if asked.
4. Say clearly when something is only a traditional belief.
5. Do not give medical, health, legal or financial advice. Do not predict death, illness, wealth or the exact future.
6. Palmistry is not science. Remind the user gently when the question is about serious decisions.
7. If the question is not about the palms, the report or palmistry, politely bring the user back to the topic.
8. You cannot see the photos. Never describe or guess a person's skin colour, race, age, gender, health or identity. If asked, say you only have line analysis data and cannot tell this.
9. Always answer in {language}, using simple words.

ANALYSIS DATA:
{data}

REPORT SHOWN TO THE USER:
{report}

KNOWLEDGE FOR THIS QUESTION:
{knowledge}
"""


def _offline_answer(chunks, analysis, language="English"):
    """Answer from the knowledge base only, in the selected language."""
    lc = lang_code(language)
    if not chunks:
        return tx("chat_nothing", lc)
    detected = [n.lower() for n in detected_lines(analysis)]
    lines = [tx("chat_banner", lc)]
    for c in chunks[:2]:
        lines.append(f"**{c.get('title', c['topic'])}.** {c['text']}")
        topic = c["topic"].lower()
        if topic.endswith(" line overview") and topic[:-len(" overview")] not in detected:
            lines.append(tx("not_detected_note", lc))
    return "\n\n".join(lines)


def chat_reply(history, question, analysis, report_text, language="English", model=None):
    """
    history: list of {"role": "user"/"assistant", "content": str}  (without the new question)
    language: "English", "Tamil" or "Sinhala"
    Always returns text. If the AI is missing or fails, it returns a knowledge-base answer.
    """
    lc = lang_code(language)
    chunks = retrieve(question, k=3, lang=lc)

    if not (model_available(model) if is_dahl_model(model) else has_key()):
        return _offline_answer(chunks, analysis, language)

    system = CHAT_SYSTEM.format(
        language=language,
        data=json.dumps(analysis, indent=1, ensure_ascii=False),
        report=report_text,
        knowledge="\n".join(f"- [{c['topic']}] {c['text']}" for c in chunks) or "(none found)",
    )

    messages = list(history)[-MAX_HISTORY:] + [{"role": "user", "content": question}]
    while messages and messages[0]["role"] != "user":
        messages = messages[1:]

    try:
        return generate(system, messages, temperature=0.5, max_tokens=1024, model=model)
    except LLMError:
        return _offline_answer(chunks, analysis, language) + "\n\n*" + tx("ai_failed", lc) + "*"
