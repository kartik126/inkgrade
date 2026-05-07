# Image preprocessing pipeline — runs before HTR on every uploaded page.
# Steps: load → deskew → denoise → enhance contrast → remove ruled lines → segment zones.
import time
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
import structlog

logger = structlog.get_logger()


@dataclass
class Zone:
    """A rectangular region of the page corresponding to one answer area."""
    zone_index: int
    bbox: tuple[int, int, int, int]  # x, y, w, h
    image: np.ndarray


@dataclass
class PreprocessResult:
    """Output of the full preprocessing pipeline."""
    processed_image: np.ndarray
    zones: list[Zone]
    quality_score: float           # 0.0–1.0; < 0.5 means low quality
    angle_corrected: float         # degrees rotated during deskew
    latency_ms: dict[str, float]   # per-step timings


def load_image(path: str) -> np.ndarray:
    """Load an image from disk into a BGR numpy array."""
    img = cv2.imread(path)
    if img is None:
        raise ValueError(f"Could not read image: {path}")
    return img


def _blur_score(image: np.ndarray) -> float:
    """Laplacian variance as a focus/sharpness proxy. Higher = sharper."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def quality_score(image: np.ndarray) -> float:
    """
    Normalised quality score in [0, 1].
    Uses blur level and contrast. Score < 0.5 flags for human review.
    """
    blur = min(_blur_score(image) / 500.0, 1.0)  # 500 var ≈ acceptably sharp
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    contrast = float(gray.std()) / 128.0          # 128 std ≈ full contrast
    return round(min((blur * 0.6 + contrast * 0.4), 1.0), 3)


def deskew(image: np.ndarray) -> tuple[np.ndarray, float]:
    """
    Detect and correct page tilt using Hough line transform.
    Returns (corrected_image, angle_degrees).
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=100, minLineLength=100, maxLineGap=10)

    if lines is None:
        return image, 0.0

    angles = []
    for line in lines:
        x1, y1, x2, y2 = line[0]
        if x2 != x1:
            angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
            # Only consider near-horizontal lines (ruling lines, text baselines)
            if abs(angle) < 15:
                angles.append(angle)

    if not angles:
        return image, 0.0

    median_angle = float(np.median(angles))
    if abs(median_angle) < 0.3:  # negligible tilt, skip rotation
        return image, median_angle

    h, w = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
    rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return rotated, median_angle


def denoise(image: np.ndarray) -> np.ndarray:
    """
    Remove noise while preserving handwriting strokes.
    Uses fastNlMeansDenoisingColored for colour images.
    """
    return cv2.fastNlMeansDenoisingColored(image, None, h=7, hColor=7, templateWindowSize=7, searchWindowSize=21)


def enhance_contrast(image: np.ndarray) -> np.ndarray:
    """
    Adaptive histogram equalisation (CLAHE) applied per channel in LAB space.
    Improves legibility of faint handwriting without blowing out highlights.
    """
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    enhanced = cv2.merge([l, a, b])
    return cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)


def remove_ruled_lines(image: np.ndarray) -> np.ndarray:
    """
    Detect and remove horizontal ruled lines using morphological operations.
    Preserves handwriting strokes that cross the lines.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Isolate horizontal lines: long kernel, short height
    h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(image.shape[1] // 30, 30), 1))
    h_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, h_kernel, iterations=2)

    # Repair by inpainting the line mask over the original
    mask = cv2.dilate(h_lines, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 3)))
    result = cv2.inpaint(image, mask, inpaintRadius=3, flags=cv2.INPAINT_TELEA)
    return result


def segment_zones(image: np.ndarray, num_zones: int = 1) -> list[Zone]:
    """
    Divide the page into `num_zones` equal horizontal strips.
    Returns one Zone per strip. Zone segmentation is refined in Phase 5.
    """
    h, w = image.shape[:2]
    zone_height = h // max(num_zones, 1)
    zones = []
    for i in range(num_zones):
        y_start = i * zone_height
        y_end = h if i == num_zones - 1 else (i + 1) * zone_height
        zones.append(Zone(
            zone_index=i,
            bbox=(0, y_start, w, y_end - y_start),
            image=image[y_start:y_end, :].copy(),
        ))
    return zones


def preprocess_pipeline(image_path: str, num_zones: int = 1) -> PreprocessResult:
    """
    Full preprocessing pipeline: load → quality → deskew → denoise → contrast → lines → zones.
    Logs each step's latency and quality delta.
    """
    t_start = time.perf_counter()
    timings: dict[str, float] = {}

    def elapsed(label: str, t0: float) -> float:
        ms = (time.perf_counter() - t0) * 1000
        timings[label] = round(ms, 1)
        return ms

    # Load
    t0 = time.perf_counter()
    image = load_image(image_path)
    elapsed("load", t0)

    input_quality = quality_score(image)
    logger.info("preprocess_start", path=image_path, input_quality=input_quality, num_zones=num_zones)

    # Deskew
    t0 = time.perf_counter()
    image, angle = deskew(image)
    elapsed("deskew", t0)

    # Denoise
    t0 = time.perf_counter()
    image = denoise(image)
    elapsed("denoise", t0)

    # Contrast
    t0 = time.perf_counter()
    image = enhance_contrast(image)
    elapsed("contrast", t0)

    # Remove ruled lines
    t0 = time.perf_counter()
    image = remove_ruled_lines(image)
    elapsed("remove_lines", t0)

    # Segment
    t0 = time.perf_counter()
    zones = segment_zones(image, num_zones)
    elapsed("segment", t0)

    output_quality = quality_score(image)
    timings["total"] = round((time.perf_counter() - t_start) * 1000, 1)

    logger.info(
        "preprocess_done",
        path=image_path,
        angle_corrected=round(angle, 2),
        input_quality=input_quality,
        output_quality=output_quality,
        zones=len(zones),
        latency_ms=timings,
    )

    return PreprocessResult(
        processed_image=image,
        zones=zones,
        quality_score=output_quality,
        angle_corrected=angle,
        latency_ms=timings,
    )


def save_processed_image(image: np.ndarray, original_path: str) -> str:
    """
    Save the processed image alongside the original with a '_processed' suffix.
    Returns the absolute path of the saved file.
    """
    p = Path(original_path)
    dest = p.parent / f"{p.stem}_processed{p.suffix}"
    cv2.imwrite(str(dest), image)
    return str(dest)
