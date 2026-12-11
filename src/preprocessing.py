"""
Image preprocessing for the palm reading app.
Each function takes an image and returns an image (or a small result).

Conventions used everywhere in the project:
  * OpenCV images are NumPy uint8 arrays in BGR order, shape (H, W, 3).
  * Images meant for display (Streamlit) are converted to RGB at the last moment.
  * Gray images are uint8 arrays with shape (H, W).
"""

import cv2
import numpy as np

MAX_SIDE = 800                    # the longest side of the image after resizing
MAX_UPLOAD_MB = 20                # must match [server] maxUploadSize in .streamlit/config.toml
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
MAX_PIXELS = 60_000_000           # about 60 megapixels (phone cameras go up to ~50 MP); larger would use too much memory
MIN_SIDE_ACCEPTED = 200           # below 200 px per side, palm lines cannot be seen
MIN_SHARPNESS_FOR_ANALYSIS = 20.0 # hard rejection threshold; 60 remains a soft quality warning


class ImageError(ValueError):
    """Raised when an image cannot be used. The message is safe to show to users."""


def ensure_bgr(img):
    """Return a valid 3-channel uint8 BGR image, or raise ImageError.
    Handles grayscale (H, W), (H, W, 1) and alpha (H, W, 4) arrays."""
    if img is None or not isinstance(img, np.ndarray) or img.size == 0:
        raise ImageError("The image is empty or missing.")
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR) if img.dtype == np.uint8 else img
    elif img.ndim == 3 and img.shape[2] == 1:
        img = cv2.cvtColor(img[:, :, 0], cv2.COLOR_GRAY2BGR) if img.dtype == np.uint8 else img
    elif img.ndim == 3 and img.shape[2] == 4:
        alpha = img[:, :, 3:4].astype(np.float32) / 255.0
        rgb = img[:, :, :3].astype(np.float32)
        img = (rgb * alpha + 255.0 * (1.0 - alpha)).astype(np.uint8)   # flatten on white
    if img.dtype != np.uint8 or img.ndim != 3 or img.shape[2] != 3:
        raise ImageError("The image has an unsupported format (expected 8-bit colour or gray).")
    h, w = img.shape[:2]
    if h < MIN_SIDE_ACCEPTED or w < MIN_SIDE_ACCEPTED:
        raise ImageError(f"The image is too small ({w} x {h} px). Use a larger photo.")
    if h * w > MAX_PIXELS:
        raise ImageError("The image is too large. Please use a smaller photo.")
    return np.ascontiguousarray(img)


def load_image_from_bytes(file_bytes):
    """Convert uploaded file bytes into an OpenCV image (BGR).
    Returns None if the file is empty, too big, corrupt, or not a usable image."""
    if not file_bytes or len(file_bytes) > MAX_UPLOAD_BYTES:
        return None
    try:
        arr = np.frombuffer(file_bytes, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_UNCHANGED)   # keep alpha so we can flatten it on white
        if img is None:
            return None
        return ensure_bgr(img)
    except (cv2.error, ImageError, ValueError):
        return None


def resize_image(img, max_side=MAX_SIDE):
    """Resize but keep the same shape (no stretching)."""
    img = ensure_bgr(img)
    h, w = img.shape[:2]
    scale = max_side / max(h, w)
    new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
    return cv2.resize(img, new_size, interpolation=cv2.INTER_AREA)


def to_gray(img):
    """Colour image -> grayscale image."""
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def normalize_image(gray):
    """Stretch pixel values to the full 0-255 range."""
    return cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)


def blur_image(gray, k=5):
    """Gaussian smoothing to reduce small noise. k must be odd."""
    if k % 2 == 0:
        k += 1
    return cv2.GaussianBlur(gray, (k, k), 0)


def enhance_contrast(gray, clip=2.0, grid=8):
    """CLAHE: improves local contrast so thin lines are easier to see."""
    clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=(grid, grid))
    return clahe.apply(gray)


def detect_edges(gray, sigma=0.33):
    """Canny edge detection with automatic thresholds
    (based on the median brightness of the image)."""
    median = float(np.median(gray))
    low = int(max(0, (1.0 - sigma) * median))
    high = int(min(255, (1.0 + sigma) * median))
    return cv2.Canny(gray, low, high)


def check_image_quality(img):
    """Check if the photo is good enough.
    Returns a dictionary with the numbers and a list of problems."""
    img = ensure_bgr(img)
    small = resize_image(img)
    gray = to_gray(small)

    h, w = img.shape[:2]
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())

    issues = []
    if min(h, w) < 400:
        issues.append("Resolution is too low (use a photo of at least 400 px).")
    if sharpness < 60:
        issues.append("Image is blurry. Hold the phone steady and focus on the palm.")
    if brightness < 70:
        issues.append("Image is too dark. Use brighter, even light.")
    elif brightness > 200:
        issues.append("Image is too bright. Avoid flash and strong light.")

    return {
        "ok": len(issues) == 0,
        "width": w,
        "height": h,
        "sharpness": round(sharpness, 1),
        "brightness": round(brightness, 1),
        "blur_rejected": sharpness < MIN_SHARPNESS_FOR_ANALYSIS,
        "issues": issues,
    }


def run_pipeline(img):
    """Run all preprocessing steps and return every stage.
    The app shows these stages side by side."""
    resized = resize_image(img)    # also validates the input (raises ImageError)
    gray = to_gray(resized)
    normalized = normalize_image(gray)
    blurred = blur_image(normalized, k=5)
    enhanced = enhance_contrast(blurred, clip=2.0, grid=8)
    edges = detect_edges(enhanced)

    return {
        "original": cv2.cvtColor(resized, cv2.COLOR_BGR2RGB),  # RGB for display
        "resized_bgr": resized,                                 # kept for later steps
        "gray": gray,
        "normalized": normalized,
        "blurred": blurred,
        "enhanced": enhanced,
        "edges": edges,
    }