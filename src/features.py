"""
Palm validation, palm detection and palm line detection.

Order of work:
1. CLEAN the image (Gaussian blur + contrast) so detection is more stable.
2. FIND the palm on the cleaned image (MediaPipe HandLandmarker, backup: skin colour).
3. REJECT if it is not a palm.
4. REJECT if the hand side does not match the upload slot.
5. Rotate the hand so the fingers point up, cut out the palm.
6. Find dark thin lines (black-hat + thinning).
7. Give each line a candidate label (heart / head / life) by its position.
8. Draw the result and return a clean dictionary for the LLM.

IMPORTANT: line labels are guesses based on position and shape.
Uncertain lines are reported as uncertain, never invented.
"""

from pathlib import Path

import cv2
import numpy as np
import requests
from skimage.morphology import skeletonize

from src.preprocessing import (resize_image, to_gray, blur_image, enhance_contrast,
                               ensure_bgr, ImageError, check_image_quality,
                               MIN_SHARPNESS_FOR_ANALYSIS)

# ---------------------------------------------------------------
# MediaPipe (new Tasks interface). Pretrained model, we do not train it.
# ---------------------------------------------------------------
MODEL_DIR = Path(__file__).resolve().parent.parent / "models"
MODEL_PATH = MODEL_DIR / "hand_landmarker.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/1/hand_landmarker.task")

MEDIAPIPE_ERROR = None      # shows the reason if MediaPipe could not start
_landmarker = None
_landmarker_tried = False


def _ensure_model():
    """Download the hand model once (about 8 MB)."""
    if MODEL_PATH.exists() and MODEL_PATH.stat().st_size > 1_000_000:
        return True
    MODEL_DIR.mkdir(exist_ok=True)
    resp = requests.get(MODEL_URL, timeout=60)
    resp.raise_for_status()
    if len(resp.content) < 1_000_000:
        raise ValueError("downloaded model file is too small")
    tmp = MODEL_PATH.with_suffix(".task.part")
    tmp.write_bytes(resp.content)
    tmp.replace(MODEL_PATH)             # never leave a half-written model file behind
    return True


def _get_landmarker():
    """Create the hand detector once and reuse it. Returns None if it cannot start."""
    global _landmarker, _landmarker_tried, MEDIAPIPE_ERROR
    if _landmarker_tried:
        return _landmarker
    _landmarker_tried = True
    try:
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision

        _ensure_model()
        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(MODEL_PATH)),
            running_mode=vision.RunningMode.IMAGE,
            num_hands=1,
            min_hand_detection_confidence=0.5,
        )
        _landmarker = vision.HandLandmarker.create_from_options(options)
    except Exception as e:
        # Only the error TYPE is kept (the text may contain file paths). Shown as a short hint in the UI.
        MEDIAPIPE_ERROR = type(e).__name__
        _landmarker = None
    return _landmarker


def mediapipe_available():
    """True if the MediaPipe hand model could be started (tries once, then remembers)."""
    return _get_landmarker() is not None


PALM_POINTS = [0, 1, 5, 9, 13, 17]  # wrist, thumb base, and the 4 finger bases

# ---- tuning numbers (change here if good photos are rejected) ----
MIN_SKIN_FRACTION = 0.30     # MediaPipe palm area must be at least this much skin colour
SIDE_SCORE_LIMIT = 0.25      # backup method: minimum difference to trust left/right
MIN_FINGER_GAPS = 2          # backup method: minimum finger gaps in the hand shape
PALMAR_SURFACE_ENTROPY_MIN = 0.92  # reject a confident dorsal/back-of-hand texture pattern

NOT_PALM_MESSAGE = ("This does not look like a palm image. Please upload a photo of an OPEN "
                    "hand: palm side facing the camera, fingers spread and pointing up, "
                    "plain background, good light.")

# BGR colours for drawing
COLORS = {
    "heart": (0, 0, 255),      # red
    "head": (255, 0, 0),       # blue
    "life": (0, 200, 0),       # green
    "minor": (0, 200, 255),    # yellow
    "weak": (200, 200, 200),   # grey (uncertain)
}
LINE_NAMES = {"heart": "heart line", "head": "head line", "life": "life line"}


# ---------------------------------------------------------------
# 0. CLEANING BEFORE DETECTION
# ---------------------------------------------------------------
def clean_for_detection(img_bgr):
    """Gaussian smoothing + CLAHE on the brightness channel.
    Used only to help palm detection (the original colours are kept for drawing)."""
    smooth = cv2.GaussianBlur(img_bgr, (5, 5), 0)
    lab = cv2.cvtColor(smooth, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    lab = cv2.merge((clahe.apply(l), a, b))
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def _skin_mask(img_bgr):
    ycrcb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2YCrCb)
    skin = cv2.inRange(ycrcb, (0, 133, 77), (255, 173, 127))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, k)
    skin = cv2.morphologyEx(skin, cv2.MORPH_CLOSE, k)
    return skin


def palmar_surface_score(img_bgr):
    """Estimate whether the central hand surface looks palmar rather than dorsal.

    Palm-side photos normally contain crease directions crossing the central hand.
    The back of the hand tends to have a more uniform, directionally concentrated
    texture. This is a conservative CV heuristic, not a trained classifier.

    Returns an orientation-entropy score in [0, 1], or None when there is not
    enough reliable hand-region information to make a decision.
    """
    try:
        img = resize_image(ensure_bgr(img_bgr))
        skin = _skin_mask(img)
        contours, _ = cv2.findContours(skin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
        contour = max(contours, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(contour)
        if w < 80 or h < 120:
            return None

        hand_mask = np.zeros(skin.shape, np.uint8)
        cv2.drawContours(hand_mask, [contour], -1, 255, -1)

        # Inspect the central hand area, below the finger joints and above the wrist.
        x0, x1 = int(x + 0.20 * w), int(x + 0.80 * w)
        y0, y1 = int(y + 0.35 * h), int(y + 0.75 * h)
        roi = img[y0:y1, x0:x1]
        valid = hand_mask[y0:y1, x0:x1] > 0
        if roi.size == 0 or int(valid.sum()) < 500:
            return None

        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (3, 3), 0)
        gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
        gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
        jxx = cv2.GaussianBlur(gx * gx, (9, 9), 0)
        jyy = cv2.GaussianBlur(gy * gy, (9, 9), 0)
        jxy = cv2.GaussianBlur(gx * gy, (9, 9), 0)
        magnitude = cv2.magnitude(gx, gy)
        threshold = max(20.0, float(np.percentile(magnitude[valid], 60)))
        selected = valid & (magnitude > threshold)
        if int(selected.sum()) < 200:
            return None

        # Dominant local gradient orientation, folded into [-pi/2, pi/2].
        theta = 0.5 * np.arctan2(2.0 * jxy, jxx - jyy)
        hist, _ = np.histogram(theta[selected], bins=12, range=(-np.pi / 2, np.pi / 2))
        total = int(hist.sum())
        if total == 0:
            return None
        probabilities = hist.astype(np.float64) / total
        entropy = -float(np.sum(probabilities * np.log(probabilities + 1e-9))) / float(np.log(12))
        return float(np.clip(entropy, 0.0, 1.0))
    except (cv2.error, ImageError, ValueError, TypeError):
        return None


# ---------------------------------------------------------------
# 1. PALM DETECTION
# ---------------------------------------------------------------
def _rotation_to_upright(shape, pts):
    """Rotation matrix so that the direction wrist -> middle finger points up."""
    h, w = shape[:2]
    dx, dy = pts[9] - pts[0]
    angle = float(np.degrees(np.arctan2(dx, -dy)))
    center = (w / 2, h / 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    cos, sin = abs(M[0, 0]), abs(M[0, 1])
    new_w = int(h * sin + w * cos)
    new_h = int(h * cos + w * sin)
    M[0, 2] += new_w / 2 - center[0]
    M[1, 2] += new_h / 2 - center[1]
    new_pts = cv2.transform(pts.reshape(-1, 1, 2).astype(np.float32), M).reshape(-1, 2)
    return M, (new_w, new_h), new_pts


def _palm_with_mediapipe(img, clean):
    """Detect on the CLEANED image, but rotate/cut the ORIGINAL image."""
    landmarker = _get_landmarker()
    if landmarker is None:
        return None
    try:
        import mediapipe as mp

        h, w = clean.shape[:2]
        rgb = np.ascontiguousarray(cv2.cvtColor(clean, cv2.COLOR_BGR2RGB))
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = landmarker.detect(mp_image)
        if not result.hand_landmarks:
            return None

        lm = result.hand_landmarks[0]
        pts = np.array([[p.x * w, p.y * h] for p in lm], dtype=np.float32)

        M, size, pts = _rotation_to_upright(img.shape, pts)
        upright = cv2.warpAffine(img, M, size, borderValue=(255, 255, 255))
        upright_clean = cv2.warpAffine(clean, M, size, borderValue=(255, 255, 255))

        mask = np.zeros(upright.shape[:2], np.uint8)
        hull = cv2.convexHull(pts[PALM_POINTS].astype(np.int32))
        cv2.fillConvexPoly(mask, hull, 255)

        x, y, bw, bh = cv2.boundingRect(mask)
        if bw < 50 or bh < 50:
            return None

        # Is the palm area really skin? (rejects drawings, gloves, objects)
        skin = _skin_mask(upright_clean)
        inside = mask > 0
        skin_fraction = float((skin[inside] > 0).mean()) if inside.any() else 0.0
        if skin_fraction < MIN_SKIN_FRACTION:
            return None

        # Left/right rule that does not depend on rotation (palm side facing camera).
        v1 = pts[5] - pts[0]     # wrist -> index finger base
        v2 = pts[17] - pts[0]    # wrist -> little finger base
        cross = float(v1[0] * v2[1] - v1[1] * v2[0])
        thumb_side = "left" if cross > 0 else "right"

        return {"img": upright, "mask": mask, "bbox": (x, y, bw, bh),
                "method": "MediaPipe Hands", "thumb_side": thumb_side,
                "side_verified": True, "side_score": round(cross, 1)}
    except Exception as e:      # a runtime failure: remember the type, then let the backup method try
        global MEDIAPIPE_ERROR
        MEDIAPIPE_ERROR = f"runtime: {type(e).__name__}"
        return None


def _palm_with_skin(img, clean, hand_side):
    """Backup method. Needs a plain background and fingers pointing UP.
    It checks the hand shape (finger gaps) and finds the thumb side."""
    h, w = clean.shape[:2]
    skin = _skin_mask(clean)

    contours, _ = cv2.findContours(skin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    big = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(big)
    if area < 0.08 * h * w or area > 0.85 * h * w:
        return None

    hand = np.zeros((h, w), np.uint8)
    cv2.drawContours(hand, [big], -1, 255, -1)

    # The palm centre is the biggest inside circle of the hand.
    dist = cv2.distanceTransform(hand, cv2.DIST_L2, 5)
    _, r, _, (cx, cy) = cv2.minMaxLoc(dist)
    if r < 0.06 * min(h, w):
        return None

    # ---- shape check: an open hand has deep gaps between the fingers ----
    gaps = 0
    try:
        pts_contour = big.reshape(-1, 2)
        hull_idx = cv2.convexHull(big, returnPoints=False)
        defects = cv2.convexityDefects(big, hull_idx)
        if defects is not None:
            for row in defects.reshape(-1, 4):
                far_idx = int(row[2])
                depth = float(row[3]) / 256.0
                far_y = float(pts_contour[far_idx][1])
                if depth > 0.35 * r and far_y < cy + 0.3 * r:   # gaps above the palm centre
                    gaps += 1
    except Exception:
        gaps = 0
    if gaps < MIN_FINGER_GAPS:
        return None

    # ---- find the thumb side ----
    # Below the palm centre, the thumb sticks out to ONE side.
    y_a = int(max(0, cy - 0.3 * r))
    y_b = int(min(h, cy + 1.0 * r))
    band = hand[y_a:y_b, :]
    cols = np.where(band.max(axis=0) > 0)[0]
    if cols.size == 0:
        return None
    left_extent = cx - int(cols.min())
    right_extent = int(cols.max()) - cx
    side_score = (left_extent - right_extent) / max(r, 1.0)

    if abs(side_score) >= SIDE_SCORE_LIMIT:
        thumb_side = "left" if side_score > 0 else "right"
        verified = True
    else:
        thumb_side = hand_side
        verified = False

    x0, x1 = int(max(0, cx - 1.05 * r)), int(min(w, cx + 1.05 * r))
    y0, y1 = int(max(0, cy - 1.15 * r)), int(min(h, cy + 1.15 * r))
    box = np.zeros((h, w), np.uint8)
    box[y0:y1, x0:x1] = 255
    mask = cv2.bitwise_and(box, hand)

    x, y, bw, bh = cv2.boundingRect(mask)
    if bw < 50 or bh < 50:
        return None

    return {"img": img, "mask": mask, "bbox": (x, y, bw, bh),
            "method": "Skin colour (backup)", "thumb_side": thumb_side,
            "side_verified": verified, "side_score": round(float(side_score), 2)}


def _palm_with_grabcut(img, hand_side):
    """Last-resort hand segmentation for backgrounds that confuse skin thresholds.

    GrabCut is run only when MediaPipe and the faster skin-colour detector fail.
    The result is still checked for an open-hand contour and later screened for
    palm-side texture before it can be accepted.
    """
    h, w = img.shape[:2]
    if min(h, w) < 200:
        return None
    try:
        mask = np.zeros((h, w), np.uint8)
        bgd_model = np.zeros((1, 65), np.float64)
        fgd_model = np.zeros((1, 65), np.float64)
        rect = (int(0.02 * w), int(0.02 * h), int(0.96 * w), int(0.96 * h))
        cv2.grabCut(img, mask, rect, bgd_model, fgd_model, 3, cv2.GC_INIT_WITH_RECT)
        hand = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        hand = cv2.morphologyEx(hand, cv2.MORPH_CLOSE, kernel)
        contours, _ = cv2.findContours(hand, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
        contour = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(contour)
        if area < 0.08 * h * w or area > 0.85 * h * w:
            return None

        hand[:] = 0
        cv2.drawContours(hand, [contour], -1, 255, -1)
        distance = cv2.distanceTransform(hand, cv2.DIST_L2, 5)
        _, radius, _, (cx, cy) = cv2.minMaxLoc(distance)
        if radius < 0.06 * min(h, w):
            return None

        # Require at least one clear finger valley. This is deliberately less
        # strict than the skin backup because GrabCut contours are less smooth.
        gaps = 0
        try:
            points = contour.reshape(-1, 2)
            hull_indices = cv2.convexHull(contour, returnPoints=False)
            defects = cv2.convexityDefects(contour, hull_indices)
            if defects is not None:
                for row in defects.reshape(-1, 4):
                    far_index = int(row[2])
                    depth = float(row[3]) / 256.0
                    far_y = float(points[far_index][1])
                    if depth > 0.35 * radius and far_y < cy + 0.3 * radius:
                        gaps += 1
        except cv2.error:
            gaps = 0
        if gaps < 1:
            return None

        # Estimate thumb side from the lower half of the palm. If ambiguous,
        # keep the requested slot but report that side verification was weak.
        y_a = int(max(0, cy - 0.3 * radius))
        y_b = int(min(h, cy + 1.0 * radius))
        band = hand[y_a:y_b, :]
        columns = np.where(band.max(axis=0) > 0)[0]
        if columns.size == 0:
            return None
        left_extent = cx - int(columns.min())
        right_extent = int(columns.max()) - cx
        side_score = (left_extent - right_extent) / max(radius, 1.0)
        if abs(side_score) >= SIDE_SCORE_LIMIT:
            thumb_side = "left" if side_score > 0 else "right"
            verified = True
        else:
            thumb_side = hand_side
            verified = False

        x0 = int(max(0, cx - 1.05 * radius))
        x1 = int(min(w, cx + 1.05 * radius))
        y0 = int(max(0, cy - 1.15 * radius))
        y1 = int(min(h, cy + 1.15 * radius))
        box = np.zeros((h, w), np.uint8)
        box[y0:y1, x0:x1] = 255
        palm_mask = cv2.bitwise_and(box, hand)
        x, y, bw, bh = cv2.boundingRect(palm_mask)
        if bw < 50 or bh < 50:
            return None
        return {"img": img, "mask": palm_mask, "bbox": (x, y, bw, bh),
                "method": "GrabCut (backup)", "thumb_side": thumb_side,
                "side_verified": verified, "side_score": round(float(side_score), 2)}
    except cv2.error:
        return None


def detect_palm(img, hand_side="right"):
    """Try MediaPipe, skin colour, then GrabCut; return a hand candidate or None."""
    clean = clean_for_detection(img)
    found = _palm_with_mediapipe(img, clean)
    if found is None:
        found = _palm_with_skin(img, clean, hand_side)
    if found is None:
        found = _palm_with_grabcut(img, hand_side)
    return found


# ---------------------------------------------------------------
# 2. LINE DETECTION
# ---------------------------------------------------------------
def detect_lines(gray_roi, mask_roi):
    """Find thin dark lines inside the palm. Returns a 0/1 skeleton image."""
    H, W = gray_roi.shape[:2]
    small_side = min(H, W)

    smooth = blur_image(gray_roi, k=3)
    enhanced = enhance_contrast(smooth, clip=3.0, grid=8)

    # Black-hat = dark thin things on a brighter background (palm lines).
    k = max(9, int(small_side / 18) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    blackhat = cv2.morphologyEx(enhanced, cv2.MORPH_BLACKHAT, kernel)

    # Ignore the palm border (it creates fake lines).
    ek = max(3, int(0.04 * small_side))
    inner = cv2.erode(mask_roi, np.ones((ek, ek), np.uint8))
    blackhat = cv2.bitwise_and(blackhat, blackhat, mask=inner)

    values = blackhat[inner > 0]
    if values.size == 0:
        return np.zeros((H, W), np.uint8)
    threshold = max(float(np.percentile(values, 85)), 10.0)
    binary = (blackhat > threshold).astype(np.uint8) * 255
    # Connect small gaps between nearby line segments.
    closing_kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE, (3, 3)
    )

    binary = cv2.morphologyEx(
        binary, cv2.MORPH_CLOSE, closing_kernel
    )


    # Remove tiny blobs.
    n, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    min_area = max(30, int(0.0015 * H * W))
    clean = np.zeros_like(binary)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= min_area:
            clean[labels == i] = 255

    skeleton = skeletonize(clean > 0).astype(np.uint8)
    return skeleton


# ---------------------------------------------------------------
# 3. LINE LABELLING (candidate guesses)
# ---------------------------------------------------------------
def _find_components(skeleton, thumb_side):
    H, W = skeleton.shape[:2]
    n, labels, stats, cents = cv2.connectedComponentsWithStats(skeleton, connectivity=8)
    min_len = int(0.15 * min(H, W))

    comps = []
    for i in range(1, n):
        length = int(stats[i, cv2.CC_STAT_AREA])
        if length < min_len:
            continue
        bw = stats[i, cv2.CC_STAT_WIDTH]
        bh = stats[i, cv2.CC_STAT_HEIGHT]
        u = cents[i][0] / W
        v = cents[i][1] / H
        comps.append({
            "id": i,
            "length": length,
            "u": float(u),
            "v": float(v),
            "du": float(bw / W),       # horizontal size compared with palm width
            "dv": float(bh / H),       # vertical size compared with palm height
            "ts": float(u if thumb_side == "left" else 1 - u),  # 0 = near thumb
        })
    return comps, labels


def _pick(cands, used):
    cands = [c for c in cands if c["id"] not in used]
    if not cands:
        return None
    best = max(cands, key=lambda c: c["length"])
    used.add(best["id"])
    return best


def _region(v):
    if v < 0.35:
        return "upper palm (below the fingers)"
    if v < 0.65:
        return "middle of the palm"
    return "lower palm (near the wrist)"


def _region_key(v):
    return "upper" if v < 0.35 else ("middle" if v < 0.65 else "lower")


def label_lines(comps):
    """Give candidate labels using position and direction."""
    used = set()

    # Heart line: prefer the uppermost suitable line.
    heart_candidates = [
        c for c in comps
        if c["v"] < 0.42
        and c["du"] >= 0.30
        and c["du"] >= c["dv"]
    ]

    heart = min(heart_candidates, key=lambda c: c["v"]) \
        if heart_candidates else None

    if heart is not None:
        used.add(heart["id"])

    # Head line: keep it in the middle/lower palm. A crease in the upper palm
    # must not be labelled as the head line when the heart line is absent.
    min_v = max(0.35, heart["v"] + 0.08 if heart else 0.35)

    head = _pick([
        c for c in comps
        if min_v <= c["v"] <= 0.68
        and c["du"] >= 0.28
        and c["du"] >= 0.8 * c["dv"]
    ], used)

    # Life line: keep the existing logic.
    life = _pick([
        c for c in comps
        if c["ts"] < 0.55
        and c["dv"] >= 0.30
        and c["v"] >= 0.35
    ], used)

    minor = [c for c in comps if c["id"] not in used]

    return {
        "heart": heart,
        "head": head,
        "life": life
    }, minor


# ---------------------------------------------------------------
# 4. MAIN FUNCTION
# ---------------------------------------------------------------
def analyze_palm(img_bgr, hand_side="right", quality=None):
    """
    Full palm analysis.
    If the image is not a palm:   palm_found False, reason "not_palm".
    If the hand side is wrong:    palm_found False, reason "wrong_hand".
    Otherwise returns images and the analysis dictionary for the LLM.
    """
    try:
        img = resize_image(ensure_bgr(img_bgr))
        if quality is None:
            quality = check_image_quality(img)
        if quality.get("sharpness", 0.0) < MIN_SHARPNESS_FOR_ANALYSIS:
            return {
                "palm_found": False,
                "reason": "blurry_image",
                "sharpness": quality.get("sharpness"),
                "message": "The image is too blurry to analyse. Please upload a sharper photo.",
            }
        palm = detect_palm(img, hand_side)
    except ImageError as e:
        return {"palm_found": False, "reason": "invalid_image", "message": str(e)}
    except cv2.error:
        return {"palm_found": False, "reason": "analysis_error",
                "message": "The image could not be processed. Please try another photo."}

    # ---- not a palm ----
    if palm is None:
        return {"palm_found": False, "reason": "not_palm", "message": NOT_PALM_MESSAGE}

    # ---- reject the back/dorsal side of the hand ----
    surface_score = palmar_surface_score(palm["img"])
    if surface_score is not None and surface_score < PALMAR_SURFACE_ENTROPY_MIN:
        return {
            "palm_found": False,
            "reason": "back_of_hand",
            "surface_score": round(surface_score, 3),
            "message": ("The back of the hand appears to be facing the camera. "
                        "Please turn the hand over so the palm lines are visible."),
        }

    # ---- wrong hand ----
    if palm["side_verified"] and palm["thumb_side"] != hand_side:
        other = "right" if hand_side == "left" else "left"
        return {
            "palm_found": False,
            "reason": "wrong_hand",
            "thumb_side": palm["thumb_side"],
            "side_score": palm.get("side_score"),
            "message": (f"This looks like a {other.upper()} palm, but it was uploaded as "
                        f"{hand_side.upper()}. Please upload the correct hand. "
                        f"Tip: palm side to the camera, fingers up, and use the back camera "
                        f"(front-camera photos can be mirrored)."),
        }

    up = palm["img"]
    x, y, bw, bh = palm["bbox"]
    thumb_side = palm["thumb_side"]

    gray = to_gray(up)
    gray_roi = gray[y:y + bh, x:x + bw]
    mask_roi = palm["mask"][y:y + bh, x:x + bw]

    skeleton = detect_lines(gray_roi, mask_roi)
    comps, labels = _find_components(skeleton, thumb_side)
    named, minor = label_lines(comps)

    # ---- draw ----
    annotated = up.copy()

    def paint(component, color, thickness=2):
        pts = np.argwhere(labels == component["id"])  # (row, col) in the ROI
        for r, c in pts:
            cv2.circle(annotated, (int(x + c), int(y + r)), thickness // 2, color, -1)

    contours, _ = cv2.findContours(palm["mask"], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(annotated, contours, -1, (255, 255, 255), 1)

    for c in minor:
        paint(c, COLORS["minor"], 1)

    detected, uncertain = [], []
    for key, comp in named.items():
        name = LINE_NAMES[key]
        if comp is None:
            uncertain.append({"key": key, "name": name, "status": "not clearly detected",
                              "note": "No suitable line found in the expected area."})
            continue

        extent = max(comp["du"], comp["dv"])
        direction = "mostly horizontal" if comp["du"] >= comp["dv"] else "mostly vertical / curved"
        info = {
            "key": key,
            "name": name,
            "region": _region(comp["v"]),
            "region_key": _region_key(comp["v"]),
            "direction": direction,
            "direction_key": "horizontal" if comp["du"] >= comp["dv"] else "vertical",
            "length_vs_palm": round(extent, 2),
            "label_status": "candidate label (estimated from position and direction, not verified)",
        }
        if extent >= 0.50:
            info["confidence"] = "medium"
            detected.append(info)
            paint(comp, COLORS[key], 3)
        else:
            info["confidence"] = "low"
            info["status"] = "short or weak line, label is uncertain"
            uncertain.append(info)
            paint(comp, COLORS["weak"], 2)

    # ---- legend ----
    legend = [("Heart line", COLORS["heart"]), ("Head line", COLORS["head"]),
              ("Life line", COLORS["life"]), ("Minor creases", COLORS["minor"]),
              ("Uncertain", COLORS["weak"])]
    for i, (text, color) in enumerate(legend):
        yy = 22 + i * 22
        cv2.rectangle(annotated, (8, yy - 12), (24, yy + 2), color, -1)
        cv2.putText(annotated, text, (32, yy), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (0, 0, 0), 1, cv2.LINE_AA)

    line_map = cv2.dilate(skeleton * 255, np.ones((2, 2), np.uint8))

    analysis = {
        "hand_side": hand_side,
        "detection_method": palm["method"],
        "detector_is_fallback": palm["method"] != "MediaPipe Hands",
        "hand_side_verified": bool(palm["side_verified"]),
        "detected_features": detected,
        "uncertain_features": uncertain,
        "minor_crease_count": len(minor),
        "image_quality": "acceptable" if (quality is None or quality.get("ok", True)) else "poor",
        "note": ("Line labels are estimated from position and direction. "
                 "They are candidates, not proven identification."),
    }

    return {
        "palm_found": True,
        "message": "OK",
        "method": palm["method"],
        "side_verified": palm["side_verified"],
        "thumb_side": thumb_side,
        "side_score": palm.get("side_score"),
        "surface_score": round(surface_score, 3) if surface_score is not None else None,
        "annotated": cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB),
        "roi": cv2.cvtColor(up[y:y + bh, x:x + bw], cv2.COLOR_BGR2RGB),
        "line_map": line_map,
        "analysis": analysis,
    }