# Assessment 01 — AI-Powered Palm Reading and Intelligent Chatbot

## Goal
Build an end-to-end application that accepts separate left- and right-palm images, validates and processes them, visualizes detectable features, generates a traditional palmistry-style report through a documented specialized LLM strategy, and supports context-aware follow-up questions.

## Suggested workflow
1. Upload and validate left/right palm images.
2. Apply and visualize at least four appropriate image-processing techniques.
3. Detect/annotate visible features and mark uncertainty.
4. Prepare structured observations from image analysis.
5. Use a documented LLM specialization approach (for example, curated knowledge base + RAG).
6. Generate a structured report and enable multi-turn chatbot questions.
7. Test with at least three consenting left/right image pairs, including a poor-quality/error case.

## Run (after implementation)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Responsible-use note
Palmistry is cultural/entertainment content, not a scientifically validated way to predict health, wealth, personality, relationships, or the future. Do not use it for consequential decisions. Obtain consent for test images and minimize retention.

## Before submission
- [ ] Dual upload, previews and input validation work.
- [ ] At least four image-processing techniques are implemented and shown.
- [ ] Feature annotations distinguish detections from uncertain/inferred descriptions.
- [ ] LLM provider/model, specialization strategy, prompts/retrieval and safeguards are documented.
- [ ] Chatbot uses the generated report and extracted features as context.
- [ ] Report, screenshots, README, source code and live demo are ready.
