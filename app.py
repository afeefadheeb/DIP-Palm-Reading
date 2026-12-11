"""
AI Palm Reading - full Streamlit app.
Upload -> image processing -> palm check -> feature detection -> LLM report -> chatbot.
Languages: English, Tamil, Sinhala. Optional background image.
"""

import base64
from pathlib import Path

import cv2
import numpy as np
import streamlit as st

from src.preprocessing import (load_image_from_bytes, check_image_quality, run_pipeline,
                               ImageError, MAX_UPLOAD_BYTES)
from src.features import analyze_palm, mediapipe_available
from src.report import generate_report
from src.chatbot import chat_reply
from src.knowledge import knowledge_count
from src.llm import has_key, LLMError, MODEL_OPTIONS, configured_default_model, is_dahl_model, model_available
from src.ui_text import LANGUAGES, LLM_LANGUAGE, t

st.set_page_config(page_title="AI Palm Reading", page_icon="🖐️", layout="wide")

ASSETS_DIR = Path(__file__).parent / "assets"

STAGE_TITLES = [
    ("original", "1. Original (resized)"),
    ("gray", "2. Grayscale"),
    ("normalized", "3. Normalized"),
    ("blurred", "4. Gaussian blur"),
    ("enhanced", "5. CLAHE contrast"),
    ("edges", "6. Canny edges"),
]


# ------------------------------------------------------------------
# Background image (local file: assets/background.jpg or .png)
# ------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def build_background_css(path_str, modified_time):
    try:
        data = np.fromfile(path_str, dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    except Exception:
        return ""
    if img is None:
        return ""
    h, w = img.shape[:2]
    if w > 1600:                                   # keep the page light and fast
        img = cv2.resize(img, (1600, int(h * 1600 / w)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 70])
    if not ok:
        return ""
    b64 = base64.b64encode(buf.tobytes()).decode()
    return (
        "<style>"
        ".stApp {"
        f"background-image: url('data:image/jpeg;base64,{b64}') !important;"
        "background-size: cover !important;"
        "background-position: center !important;"
        "background-repeat: no-repeat !important;"
        "background-attachment: fixed !important;}"
        '[data-testid="stAppViewContainer"], [data-testid="stMain"], '
        '[data-testid="stHeader"], .main {background: transparent !important;}'
        '[data-testid="stSidebar"] > div:first-child '
        "{background: rgba(14, 17, 23, 0.92) !important;}"
        ".block-container {background: rgba(14, 17, 23, 0.88); border-radius: 16px;"
        "padding: 2rem 2.5rem; margin-top: 1rem;}"
        "</style>"
    )


def apply_background():
    """Returns a short status text so you can see what happened."""
    files = sorted(ASSETS_DIR.glob("background.*"))
    if not files:
        return "Background: no file found in the assets folder"
    css = build_background_css(str(files[0]), files[0].stat().st_mtime)
    if not css:
        return f"Background: found {files[0].name} but it could not be read as an image"
    st.markdown(css, unsafe_allow_html=True)
    return f"Background: OK ({files[0].name})"


# ------------------------------------------------------------------
# Helper functions
# ------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def detector_status():
    """Start the MediaPipe hand model once per server (cached) and report if it works."""
    return mediapipe_available()


def process_palm(uploaded_file, side):
    """Analyse one uploaded palm. Never raises: problems become {"ok": False, "error": ...}."""
    if uploaded_file is None:
        return {"ok": None, "error": "not_uploaded"}          # nothing uploaded for this hand
    raw = uploaded_file.getvalue()
    if len(raw) > MAX_UPLOAD_BYTES:
        return {"ok": False, "error": "too_big"}
    img = load_image_from_bytes(raw)
    if img is None:
        return {"ok": False, "error": "invalid_image"}
    try:
        quality = check_image_quality(img)
        stages = run_pipeline(img)
        palm = analyze_palm(img, hand_side=side, quality=quality)
    except Exception:      # keep the app alive; details are not shown to the user
        return {"ok": False, "error": "analysis_failed"}
    return {"ok": True, "quality": quality, "stages": stages, "palm": palm}


def error_text(res, lang):
    """Translated message for a failed upload."""
    return t({"too_big": "file_too_big", "analysis_failed": "analysis_failed"}
             .get(res.get("error"), "not_valid_image"), lang)


def show_preview(uploaded_file, caption, lang):
    """Show the uploaded photo only if it is a real, usable image (a corrupt file must not crash the page)."""
    raw = uploaded_file.getvalue()
    if len(raw) > MAX_UPLOAD_BYTES:
        st.error(t("file_too_big", lang))
        return
    img = load_image_from_bytes(raw)
    if img is None:
        st.error(t("not_valid_image", lang))
        return
    st.image(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), caption=caption, width="stretch")


def get_analysis():
    """Collect the analysis dictionaries of the palms that were accepted (0, 1 or 2)."""
    data = {}
    results = st.session_state.get("results", {})
    for side in ("left", "right"):
        res = results.get(side)
        if res and res.get("ok") and res["palm"]["palm_found"]:
            data[side] = res["palm"]["analysis"]
    return data


def rejection_text(side, palm, lang):
    """Translated message for a rejected image."""
    if palm.get("reason") in ("blurry_image", "back_of_hand"):
        return t(palm["reason"], lang)
    if palm.get("reason") == "wrong_hand":
        return t("wrong_hand", lang).format(
            other=t(f"side_{palm['thumb_side']}", lang),
            slot=t(f"side_{side}", lang),
        )
    return t("not_palm", lang)


def show_result(side, res, lang):
    st.subheader(t(f"{side}_palm", lang))
    if res["ok"] is None:
        st.info(t("not_uploaded", lang))
        return
    if not res["ok"]:
        st.error(error_text(res, lang))
        return

    q = res["quality"]
    c1, c2, c3 = st.columns(3)
    c1.metric(t("size", lang), f"{q['width']} x {q['height']}")
    c2.metric(t("sharpness", lang), q["sharpness"])
    c3.metric(t("brightness", lang), q["brightness"])
    if q["ok"]:
        st.success(t("quality_ok", lang))
    else:
        for issue in q["issues"]:
            st.warning(issue)

    st.markdown(f"**{t('stages', lang)}**")
    cols = st.columns(3)
    for i, (key, title) in enumerate(STAGE_TITLES):
        with cols[i % 3]:
            st.image(res["stages"][key], caption=title, width="stretch")

    palm = res["palm"]

    # ---- rejected images ----
    if not palm["palm_found"]:
        if palm.get("reason") in ("invalid_image", "analysis_error"):
            st.error(t("analysis_failed", lang))
            return
        st.error(rejection_text(side, palm, lang))
        if palm.get("reason") == "wrong_hand":
            st.caption(f"{t('decided', lang)}: {palm.get('thumb_side')} "
                       f"(slot: {side}). Score: {palm.get('side_score')}")
        return

    # ---- accepted palm ----
    st.success(t("accepted", lang))
    st.markdown(f"**{t('method', lang)}:** {palm['method']}")
    st.caption(f"{t('decided', lang)}: {palm.get('thumb_side')} "
               f"(slot: {side}). Verified: {palm.get('side_verified')}. "
               f"Side score: {palm.get('side_score')}. "
               f"Palm-surface score: {palm.get('surface_score')}")
    if palm["analysis"].get("detector_is_fallback"):
        st.warning(t("fallback_warning", lang))
    if not palm.get("side_verified"):
        st.warning(t("not_verified", lang))

    a, b, c = st.columns(3)
    with a:
        st.image(palm["roi"], caption=t("roi", lang), width="stretch")
    with b:
        st.image(palm["line_map"], caption=t("linemap", lang), width="stretch")
    with c:
        st.image(palm["annotated"], caption=t("annotated", lang), width="stretch")

    analysis = palm["analysis"]
    st.caption(t("candidate_note", lang))
    st.markdown(f"**{t('detected', lang)}**")
    if analysis["detected_features"]:
        for f in analysis["detected_features"]:
            st.write(f"- {f['name']}: {f['region']}, {f['direction']} "
                     f"(confidence: {f['confidence']})")
    else:
        st.info(t("no_line", lang))

    if analysis["uncertain_features"]:
        st.markdown(f"**{t('uncertain', lang)}**")
        for f in analysis["uncertain_features"]:
            st.write(f"- {f['name']}: {f.get('status', 'uncertain')}")
    st.caption(f"{t('minor', lang)}: {analysis['minor_crease_count']}")


# ------------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------------
with st.sidebar:
    choice = st.selectbox("Language / மொழி / භාෂාව", list(LANGUAGES.keys()), key="lang_choice")
    lang = LANGUAGES[choice]

    # Provider/model selection: Gemini free tier and Dahl introductory credits.
    model_labels = list(MODEL_OPTIONS.keys())
    default_model_id = configured_default_model()
    default_model_label = next(
        (label for label, model_id in MODEL_OPTIONS.items() if model_id == default_model_id),
        next(iter(MODEL_OPTIONS)),
    )
    selected_model_label = st.selectbox(
        "AI model / AI மாதிரி / AI ආකෘතිය",
        model_labels,
        index=model_labels.index(default_model_label),
        key="model_choice",
    )
    selected_model = MODEL_OPTIONS[selected_model_label]

    st.header(t("status", lang))
    if is_dahl_model(selected_model):
        if model_available(selected_model):
            st.success("Dahl API key found")
        else:
            st.warning("Dahl API key missing; set DAHL_API_KEY in .env.")
        st.caption("Use allocated free credits only. Do not enable paid billing or top up.")
    elif has_key():
        st.success(t("key_found", lang))
        st.caption("Gemini free-tier model selected. Free-tier quotas still apply.")
    else:
        st.warning(t("key_missing", lang))
    st.write(f"{t('kb_loaded', lang)}: **{knowledge_count()}**")
    if not detector_status():
        st.warning(t("detector_unavailable", lang))
    st.caption(t("disclaimer", lang))

    use_bg = st.checkbox(t("background", lang), value=True)

if use_bg:
    st.sidebar.caption(apply_background())

# ------------------------------------------------------------------
# Page
# ------------------------------------------------------------------
st.title(t("title", lang))
st.caption(t("caption", lang))

left_col, right_col = st.columns(2)
with left_col:
    st.markdown(f"**{t('upload_left', lang)}**")
    left_file = st.file_uploader("left_uploader", type=["jpg", "jpeg", "png"],
                                 key="left", label_visibility="collapsed")
    if left_file:
        show_preview(left_file, t("preview_left", lang), lang)
with right_col:
    st.markdown(f"**{t('upload_right', lang)}**")
    right_file = st.file_uploader("right_uploader", type=["jpg", "jpeg", "png"],
                                  key="right", label_visibility="collapsed")
    if right_file:
        show_preview(right_file, t("preview_right", lang), lang)

if not (left_file or right_file):
    st.info(t("upload_hint", lang))

if st.button(t("analyze", lang), type="primary", disabled=not (left_file or right_file)):
    with st.spinner(t("spinner_process", lang)):
        st.session_state["results"] = {
            "left": process_palm(left_file, "left"),
            "right": process_palm(right_file, "right"),
        }
    st.session_state.pop("report", None)   # new photos = new report and new chat
    st.session_state["chat"] = []

if "results" in st.session_state:
    results = st.session_state["results"]

    # ---- summary banner ----
    for side in ("left", "right"):
        res = results[side]
        if res["ok"] is None:
            continue
        if not res["ok"]:
            st.error(f"{t(side + '_palm', lang)}: {error_text(res, lang)}")
        elif not res["palm"]["palm_found"]:
            st.error(f"{t(side + '_palm', lang)} - {rejection_text(side, res['palm'], lang)}")

    tab_img, tab_report, tab_chat = st.tabs(
        [t("tab_img", lang), t("tab_report", lang), t("tab_chat", lang)])

    # ---------------- Tab 1: images ----------------
    with tab_img:
        show_result("left", results["left"], lang)
        st.divider()
        show_result("right", results["right"], lang)
        st.divider()
        st.subheader(t("data_llm", lang))
        st.json(get_analysis())

    # ---------------- Tab 2: report ----------------
    with tab_report:
        analysis = get_analysis()
        if len(analysis) < 1:
            st.error(t("both_needed", lang))
        else:
            if len(analysis) == 1:
                st.info(t("one_palm_note", lang))
            if st.button(t("gen_report", lang), type="primary"):
                with st.spinner(t("writing", lang)):
                    st.session_state["report"] = generate_report(analysis, LLM_LANGUAGE[lang], model=selected_model)
                    st.session_state["report_model"] = selected_model
                st.session_state["chat"] = []

            report = st.session_state.get("report")
            if report:
                if report["error"]:
                    st.warning(f"{t('ai_failed', lang)}: {report['error']}")
                if report.get("language") != LLM_LANGUAGE[lang]:
                    st.info(t("report_lang_changed", lang))
                st.markdown(report["text"])
                report_model = st.session_state.get("report_model")
                report_model_label = next(
                    (label for label, model_id in MODEL_OPTIONS.items() if model_id == report_model),
                    report_model or "offline",
                )
                st.caption(
                    f"{t('mode', lang)}: {report['mode']} | {report.get('language')} | Model: {report_model_label}"
                )
                with st.expander(t("knowledge_used", lang)):
                    for topic in report["sources"]:
                        st.write(f"- {topic}")

    # ---------------- Tab 3: chatbot ----------------
    with tab_chat:
        report = st.session_state.get("report")
        if not report:
            st.info(t("gen_first", lang))
        else:
            history = st.session_state.setdefault("chat", [])
            if not history:
                st.write(t("chat_hint", lang))

            for m in history:
                with st.chat_message(m["role"]):
                    st.markdown(m["content"])

            question = st.chat_input(t("chat_input", lang))
            if question:
                try:
                    with st.spinner(t("thinking", lang)):
                        answer = chat_reply(history, question, get_analysis(),
                                            report["text"], LLM_LANGUAGE[lang], model=selected_model)
                except LLMError:
                    answer = t("ai_failed", lang)
                history.append({"role": "user", "content": question})
                history.append({"role": "assistant", "content": answer})
                st.rerun()