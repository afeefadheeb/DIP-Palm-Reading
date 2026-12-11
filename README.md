# AI Palm Reading — Digital Image Processing, Assignment 1

A Streamlit web app that takes photos of a left and/or right palm, runs a classic
image-processing pipeline (OpenCV + MediaPipe), finds *candidate* palm lines, and then writes a
report and answers questions in **English, Tamil or Sinhala**.

> **Important:** palmistry is a traditional belief system and is **not science**. This app is for
> learning and entertainment. It makes no medical, financial, psychological or predictive claims.

---

## 1. What the app does

| Stage | What happens | Kind of result |
|---|---|---|
| 1. Upload | You upload one or two palm photos (JPG/PNG, max 20 MB). | – |
| 2. Preprocessing | Resize → grayscale → normalise → Gaussian blur → CLAHE contrast → Canny edges. All stages are shown side by side. | **Computer vision** |
| 3. Palm detection | MediaPipe hand landmarks find the hand and check left/right. If MediaPipe cannot start, a simpler *skin-colour* detector is used and the app says so. | **Computer vision** |
| 4. Line detection | Black-hat filter + thinning (skeletonize) find thin dark lines inside the palm. Long lines get a **candidate** name (heart / head / life) from their position and direction. | **Computer vision (estimate)** |
| 5. Report | Detected lines + the local knowledge base → a report. With a selected Gemini free-tier model or Dahl-hosted DeepSeek or MiniMax model the AI writes it; otherwise an **offline report** is built from the knowledge base. | **Traditional interpretation** |
| 6. Chatbot | Ask questions about your report. Offline it answers from the knowledge base. | **Traditional interpretation** |

**Computer-vision results and palmistry interpretations are kept apart.** Sections about what the
image analysis found describe measurements; sections about palmistry are labelled as cultural belief.

## 2. Project structure

```
Run.bat                     one-click launcher for Windows
app.py                      Streamlit user interface (entry point)
src/
  preprocessing.py          image loading/validation + preprocessing stages
  features.py               palm detection (MediaPipe + backup), line detection, candidate labels
  knowledge.py              loads data/knowledge/*.txt and retrieves entries (TF-IDF)
  report.py                 report generation (AI or offline)
  chatbot.py                question answering (AI or offline)
  llm.py                    Gemini REST + Dahl provider wrapper
  offline_text.py           fixed Tamil/Sinhala/English sentences for offline reports
  ui_text.py                interface translations
data/knowledge/             English knowledge entries (*.txt)
data/knowledge/ta/ si/      Tamil / Sinhala translations of the same entries
models/hand_landmarker.task MediaPipe hand model (about 8 MB)
assets/background.jpg       optional page background
tests/                      automated tests (pytest)
requirements.txt            runtime dependencies
requirements-dev.txt        runtime + test dependencies
.env.example                template for optional settings (no real secrets)
```

## 3. Supported Python

Python **3.10 – 3.12**. The project was written on Python 3.11 (Windows) and the repair was
verified on Python 3.12 (Linux). MediaPipe may not yet publish wheels for newer Python versions.

## 4. Installation

**Windows, one click:** double-click **`Run.bat`**. It finds its own folder, picks Python 3.12/3.11/3.10 automatically
(ignoring unsupported 3.13/3.14), creates `.venv`, installs the requirements on the first run (internet needed) and starts the app.
It works from any folder, so you can share the project with your group. Manual steps for other systems:

```bash
# 1. Create a fresh virtual environment (do not reuse a copied one)
python -m venv .venv

# 2. Activate it
#    Windows (PowerShell):  .venv\Scripts\Activate.ps1
#    Windows (cmd):         .venv\Scripts\activate.bat
#    macOS / Linux:         source .venv/bin/activate

# 3. Install the dependencies
pip install -r requirements.txt            # to run the app
pip install -r requirements-dev.txt        # to also run the tests
```

## 5. AI model selection (free options only)

Choose the AI model from the **AI model** dropdown in the sidebar. The selection is used for both
palm-report generation and chatbot replies.

### Gemini (Google AI Studio free tier)

The dropdown includes these Gemini API model IDs:

- `gemini-3.8-flash`
- `gemini-3.5-flash`
- `gemini-3.5-flash-lite`
- `gemini-3.1-flash-lite`

To use Gemini:

1. Copy `.env.example` to `.env`.
2. Create a Gemini API key in Google AI Studio and put it in `GEMINI_API_KEY=`.
3. Start or restart the app and choose a Gemini model in the sidebar.

The dropdown contains candidate models intended for free-tier use; verify eligibility in your Google AI Studio account before use. Keep billing disabled. Free-tier quotas,
model availability and eligibility can change, and a free quota may be exhausted. If the selected model
returns a quota or availability error, choose another Gemini model in the dropdown or wait for the quota
to reset. The app does not automatically switch to a paid model.

### Dahl hosted models (introductory free credits)

Create an account at https://inference.dahl.global/, allocate free tokens to your API key,
and set `DAHL_API_KEY` in `.env`. Set `DAHL_BASE_URL=https://inference.dahl.global/v1`.
Restart and select Dahl DeepSeek V4 Flash (`deepseek-ai/DeepSeek-V4-Flash-0731`) or MiniMax M2.7 (`MiniMaxAI/MiniMax-M2.7`). No Ollama installation is needed.
New API keys may have zero allocated tokens even when the account pool has free credits. Use API keys & Balance → Allocate to transfer existing free tokens to the key. Free credits are limited and may expire. Do not purchase credits or enable paid billing.
The app sends only textual prompts and structured analysis, not palm photos.

### Offline mode

The app works without Gemini credentials or Dahl credentials. Image analysis, the report (built from the local
knowledge base) and the chatbot's knowledge-base fallback still work in English, Tamil and Sinhala.

### Environment variables

- `GEMINI_API_KEY` — Google AI Studio key (optional).
- `GEMINI_API_KEY_2` — optional second Gemini key.
- `GEMINI_MODEL` — default Gemini model selected when the app opens.
- `GEMINI_FALLBACK_MODEL` — optional fallback list for code calls that do not specify a model.
- `DAHL_API_KEY` — optional Dahl key with free credits allocated.
- `DAHL_BASE_URL` — official Dahl API endpoint.

Never share `.env` or commit it to source control.

## 6. Run the app

```bash
streamlit run app.py
```

Then open the address shown in the terminal (usually http://localhost:8501).

### How to use it
1. Choose the language and AI model in the sidebar.
2. Upload **at least one** palm photo (left and/or right). Upload both for a left-vs-right comparison.
   Photo tips: palm facing the camera, fingers spread and pointing up, plain background, bright even light, back camera.
3. Press **Analyze palms**.
4. Open tab **1** for the processing stages and detected lines, tab **2** to generate the report, tab **3** to chat.

### Using it without Gemini credentials
Leave the Gemini key empty and choose a Dahl model if a key with free credits is configured. If neither
provider is available, the app continues in offline mode: image analysis, the knowledge-base report and
chatbot fallback still work in English, Tamil and Sinhala.

## 7. Run the tests

```bash
pytest -q
```

The tests need **no network, no API key and no private photos**. Two tests use the sample photos in
`data/samples/` only if those files exist on your computer (otherwise they are skipped).

### Manual model-switching tests (28 November 2026)

| Model | Report generation | Chatbot |
|---|---|---|
| Gemini 3.5 Flash-Lite | Passed | Passed |
| Gemini 3.1 Flash-Lite | Passed | Passed |
| Gemini 3.8 Flash | Failed (timeouts / HTTP 503) | Not tested |
| Gemini 3.5 Flash | Failed | Not tested |
| Dahl DeepSeek V4 Flash | Failed (HTTP 502 before allocation; timeout after allocation) | Not tested |
| Dahl MiniMax M2.7 | Passed | Passed |

These are manual observations, not guarantees of future availability. The working options generated reports and answered questions using the extracted palm features. On observed report failures, the application displayed an error and provided its basic knowledge-base report. Use Gemini 3.5 Flash-Lite as the default or choose another working option. No payment was required for the reported tests.

### Manual image-validation tests

The original image-processing workflow was tested with three suitable left/right image pairs and one unsuitable pair (a severely blurred left image and a right back-of-hand image). All six suitable images were accepted, and both unsuitable images were rejected. Acceptance does not establish anatomical line-identification accuracy. Keep the original evidence screenshots and technical report with the submission.

## 8. Knowledge base

Plain UTF-8 `.txt` files in `data/knowledge/`. Entries are separated by a line containing only `---`:

```text
# a comment line
TOPIC: Heart line overview
CATEGORY: traditional          (optional: traditional | computer_vision | limits)
Text of the entry, one or more lines.
---
TOPIC: Next entry
...
```

Translations live in `data/knowledge/ta/` and `data/knowledge/si/`. They use the **English topic name as the
key** and add a `TITLE:` line with the translated title.

**Important:** the original knowledge files were *not* in the archive that was repaired, so the current
files are **starter material written during the repair** (each file says so at the top). They are cautious,
general descriptions of traditional palmistry plus notes about what the image analysis can and cannot do.
Replace or extend them with your own researched, referenced material if the assignment requires it. The
Tamil and Sinhala texts were written without a native-speaker review — have someone check them before a demo.

If the folder is missing or empty the app still runs: reports say that no traditional meaning is available and
the chatbot says it found no matching note.

## 9. Model file

`models/hand_landmarker.task` is the pretrained MediaPipe *Hand Landmarker* model. If it is missing or smaller
than 1 MB the app tries to download it once (needs internet). If that fails, the app shows a warning and uses the
less reliable skin-colour detector.

## 10. Troubleshooting

| Problem | What to do |
|---|---|
| `ModuleNotFoundError` | Activate the virtual environment and run `pip install -r requirements.txt`. |
| Sidebar says "MediaPipe hand model could not start" | Check `models/hand_landmarker.task` exists (about 8 MB) or allow the one-time download; check your Python version (3.10–3.12). |
| "This does not look like a palm image" | Use an open hand, palm to camera, fingers up, plain background, good light. |
| "WRONG HAND" | The left/right check uses the thumb side. Upload the other hand, or use the back camera (front cameras mirror). |
| Offline mode although you added a key | The key must be in `.env` next to `app.py` (or a real environment variable) and not be the placeholder text. Restart Streamlit. |
| Gemini model not available (404) | Select another supported Gemini model from the sidebar. |
| 429 / quota message | That model's free quota is used up; select another free-tier Gemini model or wait for the quota to reset. |
| Dahl key missing | Configure DAHL_API_KEY and restart. |
| Dahl credits exhausted | Allocate remaining free tokens from the pool, if available; otherwise select Gemini or use offline mode. Do not top up. |
| HTTP 502 / 503 or timeout | Select a previously working model or retry later. The offline report remains available when AI generation fails. |

## 11. Known limitations (please read)

* **Line detection is not validated.** There are no expert-labelled palm images, so no accuracy figure exists
  and none is claimed. Heart/head/life labels are guesses from position and direction ("candidates"), and the app
  marks short or weak lines as uncertain. It does not try to find fate lines or relationship lines.
* The fallback skin-colour detector needs a plain background and fingers pointing up; it can fail with
  different skin tones, lighting or coloured backgrounds.
* Photos with shadows, jewellery, blur or low resolution can create false lines or hide real ones.
* Offline text for Tamil and Sinhala is limited to the fixed sentences and knowledge entries provided and has had no native-speaker review.
* AI answers (Gemini or Dahl-hosted DeepSeek / MiniMax) are generated text; they are **not** measurements. The app asks the model to stay within the detected data, but cannot guarantee it.
* Gemini model free-tier quotas and availability are controlled by Google and can change. Dahl availability and response speed depend on the provider.

## 12. Privacy

Palm photos are processed locally. Textual prompts, structured analysis, retrieved knowledge and relevant report/chat context are sent to the selected Gemini or Dahl provider when AI mode is used — **not the photos**. Avoid including personal information in chat messages. `data/samples/` is ignored by Git because it holds personal images.

## Additional image-validation notes

- Photos with a Laplacian sharpness score below **20** are rejected as too blurry. Scores below **60** are shown as a quality warning.
- A conservative palm-side screening heuristic checks directional texture in the central hand area. A score below **0.92** is treated as a likely back-of-hand photo and rejected. This is a heuristic, not a trained or validated classifier; lighting, skin texture, and camera processing can affect it. Users should still check that the palm side faces the camera.
- Heart/head/life line names remain positional candidates, not verified identification. The head-line candidate is restricted to the middle/lower palm.
