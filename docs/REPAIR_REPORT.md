# Repair report — Palm Reading app (Assignment 1)

Date of repair: 18 Oct 2026. Every statement below was observed by running code or reading files in the
supplied archive. Nothing here claims the project meets the official rubric (see section 6).

## 1. Were the reported problems real?

| Reported problem | Verdict | Evidence |
|---|---|---|
| `.env` with two populated Gemini key variables in the archive | **Confirmed** | `.env` present; the loader reported 2 configured keys (values were never printed or copied). |
| Knowledge base empty (`data/knowledge/` has no `.txt`) | **Confirmed** | folder existed but was empty; `knowledge_count()` = 0 and `retrieve("heart line")` = `[]`. No genuine documents existed anywhere in the archive, so none could be restored. |
| No dependency manifest; bundled virtual environment unusable | **Confirmed** | no requirements/pyproject; `.venv` was a Windows Python 3.11 environment containing only pip/setuptools. |
| Offline report/chat ignore the selected language | **Confirmed** | requesting Tamil returned `language: English` and English text. |
| Report requires two accepted palms | **Confirmed**; it contradicted the report prompt, which already says "if only one palm has data…" | Analyze button needed both files; report tab errored with fewer than 2 palms. |

Additional problems found during the audit (not in the original list):

* Empty upload crashed the loader (`cv2.error`); grayscale and zero-size arrays crashed the pipeline (`ZeroDivisionError`).
* **A corrupt/renamed upload crashed the whole page** at the preview step (found by driving the real UI; the unit tests had not caught it).
* The `.env` loader used `override=True` (a stale file could silently beat real environment variables).
* Error messages could contain raw provider text (`resp.text[:150]`) or network-exception text; the app also printed an absolute path in the background status line.
* A MediaPipe runtime failure was swallowed silently; MediaPipe start-up errors kept the full exception text.
* The offline report explained heart/head/life lines even when those lines were *not* detected.
* Model default `gemini-3.8-flash` and a fallback `gemini-2.5-flash-lite` in the original `.env` were never validated (see limitations).

Not a problem: the bundled `hand_landmarker.task` (7.8 MB) loads, and both sample photos are detected correctly (left/right verified).

## 2. Changes (file → reason)

| File | Change |
|---|---|
| `.env` | **Removed** from the working copy/package. `.env.example` added (names + empty placeholders only). |
| `.gitignore` | Rewritten: `.env`, `.env.*` (except example), venvs, caches, IDE files, logs, outputs, `data/samples/`. |
| `requirements.txt`, `requirements-dev.txt` | New. Ranges, verified by a fresh-venv install + `pip check`. |
| `src/preprocessing.py` | `ensure_bgr()` / `ImageError`; size, pixel and minimum-size limits; alpha flattened on white; grayscale handled; empty/corrupt bytes return `None`. Pipeline steps unchanged. |
| `src/features.py` | Same detection algorithm. Added input validation, `reason: invalid_image/analysis_error`, language-neutral keys (`key`, `region_key`, `direction_key`), `label_status` ("candidate… not verified") on every line, `detector_is_fallback`, atomic model download, error type only (no paths), `mediapipe_available()`. |
| `src/knowledge.py` | Robust loader (missing/empty/malformed/non-UTF-8 files, comments, CRLF), `CATEGORY`, translations (`ta/`, `si/`), language-aware retrieval, `reset()`, problem log. Still TF-IDF (scikit-learn, already a dependency). |
| `data/knowledge/**` | **Starter material written during this repair** (12 English entries + Tamil and Sinhala versions). Each file says it is not the lost original. Traditional content is separated from computer-vision notes by `CATEGORY`. |
| `src/offline_text.py` (new) | Fixed sentences in English/Tamil/Sinhala for offline output. |
| `src/report.py` | Works with 1 or 2 palms; offline report in the selected language; only detected lines are interpreted; empty/malformed analysis handled; AI failure falls back offline. |
| `src/chatbot.py` | Offline answers in the selected language; flags lines that were not detected; no error details exposed. |
| `src/llm.py` | Keys only from environment/`.env` (no override), bounded retries, timeouts, error text built from status codes only, placeholder keys ignored. |
| `src/ui_text.py` | 9 new strings (all three languages) and updated "both palms needed" message. |
| `app.py` | Safe preview, 1-or-2-palm workflow, cached detector status, fallback-detector warning, candidate-label note, translated errors, no absolute paths. Layout/design unchanged. |
| `tests/` (new) | 118 tests (117 when the private sample photos are absent). |
| `README.md`, `docs/REPAIR_REPORT.md` | New documentation. |

**Workflow change to be aware of:** the app now accepts one *or* two palms (previously both were required). The
existing report prompt already described a one-palm case, so this follows the original intent, but the assignment brief
was not available — confirm it is acceptable and revert in `app.py` (`disabled=` condition and `len(analysis) < 1`) if the brief requires both hands.

## 3. Verification results

**Passed (executed, observed):**
* Fresh virtual environment (Python 3.12.3, Linux): `pip install -r requirements-dev.txt` succeeded, `pip check` = no broken requirements. Resolved: mediapipe 0.10.35, numpy 2.5.4, opencv-contrib-python 4.14.0.94, scikit-image 0.26.0, scikit-learn 1.9.1, streamlit 1.66.0, requests 2.34.2, python-dotenv 1.2.4, pytest 9.1.1.
* Full test suite on the **unzipped final package** in that venv: **113 passed, 4 skipped** (the skips need the private sample photos). On the working copy with the photos: **118 passed**.
* Mutation check: re-introducing the original preview line makes the new corrupt/empty-upload tests fail.
* All Python files compile. Streamlit server starts; `/_stcore/health` returned `ok`, main page HTTP 200.
* Real-UI scenarios (Streamlit AppTest, offline mode): two real palms accepted; one palm only → report + chat; swapped hands → "wrong hand" in both slots and report blocked with a reason; corrupt file and empty file → error shown, no crash; non-palm image → rejected; Tamil and Sinhala UI → offline report and chat in the selected language.
* MediaPipe disabled: both sample photos still analysed with the skin-colour backup, labelled as backup.
* Secret scan: no `.env` in the package; no `AIza…`-style key pattern in any package file.

**Failed (during development, all fixed):** the new test `README exists` (README not yet written); two over-strict test assertions; the corrupt-upload preview crash (real bug, fixed); a mistyped Sinhala character (fixed, and all Tamil/Sinhala text re-scanned for stray scripts). No test fails in the final runs.

**Not run:**
* Windows and Python 3.10/3.11 (only Linux + 3.12 available).
* Real Gemini API calls (no key was used; all API behaviour is tested with mocks).
* Visual inspection in a real browser (no screenshots; AppTest and server health only).
* The one-time model **download** path (the model file was present; the code was changed but not exercised against the network).
* Git history scan: the archive is not a Git repository, so there is no history to inspect.

**Blocked:** official rubric/brief (not supplied); native-speaker review of Tamil/Sinhala; verifying that a Gemini model name works for *your* key.

## 4. Known limitations

* **Palm-line detection is unvalidated.** There are no ground-truth annotations, so no accuracy is claimed. Heart/head/life labels are position-and-direction guesses and are shown as candidates. The app does not detect fate or relationship lines.
* Only two real photos (the same person's hands) were available; detection behaviour on other hands, skin tones, lighting and backgrounds is untested.
* The skin-colour backup detector is much less reliable than MediaPipe and needs a plain background and fingers up.
* The starter knowledge entries are written by the repair tool, are brief, and are not referenced to sources. Replace/extend them with your own researched material if the assignment requires it.
* Tamil/Sinhala translations (knowledge, offline report, UI additions) have had no native-speaker review.
* Model names: `gemini-3.8-flash` appears in Google's API documentation examples found by a web search, but availability for any account was not tested; a Google forum reply (secondary source) says the 2.5 models are restricted to accounts that already used them, so the old fallback `gemini-2.5-flash-lite` may return 404. Set `GEMINI_MODEL` to a model that is available to you.
* AI-written text can still go beyond the data; the prompts forbid this but it is not enforced in code.

## 5. Security follow-up for the owner

The archive you supplied contained two populated key variables. They have been removed from the package and were never
printed. If that archive was sent to anyone or stored outside your own computer, **treat both keys as compromised: revoke them in
Google AI Studio and create new ones**. Do not put new keys in any file you share.

## 6. Assignment compliance checklist (needs the official brief)

Verified technical repairs: dependency manifest; setup docs; secrets removed; knowledge base loads and retrieval tested; invalid-image handling; honest candidate labels; offline mode without a key; 3-language offline output; tests executed.

Still to compare against the official brief/rubric (cannot be judged from the repository): required techniques (e.g. specific filtering,
segmentation or morphology operations and how many); required evaluation or accuracy measurement; required report/documentation format;
whether two palms are mandatory; whether AI/Gemini use is permitted; language requirements; required file layout and submission format;
referencing of palmistry sources; demo/presentation requirements. Please send the assignment PDF/rubric for a requirement-by-requirement review.

## 13. Follow-up changes and validation (26 Nov 2026)

This follow-up was made against the latest `palm_reading.zip` and the eight photos in `palm Images.zip`.

### Code changes

- `src/preprocessing.py`: added a hard blur-rejection threshold of Laplacian variance **20**. The existing threshold of **60** remains a softer image-quality warning.
- `src/features.py`: severely blurred images now return `reason: blurry_image` before hand detection. Added a central-hand texture-orientation heuristic; scores below **0.92** are rejected as likely back-of-hand images. This is a screening heuristic, not a trained classifier. Added GrabCut as a final fallback when both MediaPipe and skin-colour segmentation fail.
- `src/features.py`: the head-line candidate must be in the middle/lower palm (`v >= 0.35`), and must sit below a detected heart-line candidate when one exists. The detector fallback order is now MediaPipe → skin colour → GrabCut.
- `src/ui_text.py` and `app.py`: added English, Tamil and Sinhala messages for blurred photos and back-of-hand photos; the accepted-image diagnostics now show the surface score.
- `tests/test_features.py`: added regression tests for blur rejection and upper-palm/head-line separation.

### Results on the supplied eight photos

The following results were measured with MediaPipe disabled, so the app used its skin-colour fallback and, for Pair 1 left, the new GrabCut fallback. Sharpness is the app's Laplacian-variance measure after resizing.

| Test image | Sharpness | Surface score | Fallback result |
|---|---:|---:|---|
| Pair 1 left | 156.7 | 0.985 | Accepted by GrabCut fallback |
| Pair 1 right | 94.2 | 0.988 | Accepted |
| Pair 2 left | 187.6 | 0.961 | Accepted |
| Pair 2 right | 88.0 | 0.974 | Accepted |
| Pair 3 left | 1254.9 | 0.968 | Accepted |
| Pair 3 right | 1584.4 | 0.982 | Accepted |
| Pair 4 left (blurred) | 1.5 | 0.937 | Rejected as too blurry |
| Pair 4 right (back of hand) | 202.2 | 0.880 | Rejected as back of hand |

All six clear palm photos were accepted by the fallback sequence in this test; Pair 1 left needed GrabCut because its floor background confused the skin-colour detector. Both Pair 4 error cases were rejected. The primary MediaPipe detector could not be run in this environment, so its behaviour remains unverified here.

### Automated checks

- `pytest -q`: **112 passed, 12 skipped** in the available Python 3.13.5 environment.
- Skips include tests requiring Streamlit, MediaPipe, or private sample images. Those dependencies could not be installed in this environment because package-network access was unavailable.
- Python syntax compilation passed.
- No live Gemini request or Streamlit browser demonstration was run during this follow-up.

### Limitation of the new back-of-hand check

The 0.92 threshold separates the supplied back-of-hand image from the supplied clear palm photos, but the method uses hand-surface texture and orientation statistics. Different lighting, skin texture, camera sharpening, or a very smooth palm can change the score. It should be presented as a conservative screening heuristic, not a general-purpose palm/back classifier. Keep the preview and rejection message visible so the user can retake or replace a photo.
