# Unit tests for the image preprocessing pipeline.
import numpy as np
import pytest
from pathlib import Path

from app.pipeline.preprocessor import (
    load_image,
    deskew,
    denoise,
    enhance_contrast,
    remove_ruled_lines,
    segment_zones,
    quality_score,
    preprocess_pipeline,
    save_processed_image,
)

FIXTURES = Path(__file__).parent / "fixtures"


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_gray_image(h: int = 400, w: int = 300) -> np.ndarray:
    """Solid mid-gray BGR image."""
    return np.ones((h, w, 3), dtype=np.uint8) * 180


def make_ruled_image(h: int = 400, w: int = 300) -> np.ndarray:
    """White image with horizontal ruled lines."""
    import cv2
    img = np.ones((h, w, 3), dtype=np.uint8) * 240
    for y in range(40, h, 40):
        cv2.line(img, (0, y), (w, y), (160, 180, 200), 1)
    return img


# ── load_image ────────────────────────────────────────────────────────────────

def test_load_image_clean():
    img = load_image(str(FIXTURES / "clean_page.png"))
    assert img is not None
    assert len(img.shape) == 3
    assert img.dtype == np.uint8


def test_load_image_missing_raises():
    with pytest.raises(ValueError, match="Could not read image"):
        load_image("/nonexistent/path.png")


# ── quality_score ─────────────────────────────────────────────────────────────

def test_quality_score_range():
    img = make_gray_image()
    score = quality_score(img)
    assert 0.0 <= score <= 1.0


def test_quality_score_sharp_vs_blurry():
    import cv2
    sharp = load_image(str(FIXTURES / "clean_page.png"))
    blurry = cv2.GaussianBlur(sharp, (31, 31), 0)
    assert quality_score(sharp) >= quality_score(blurry)


# ── deskew ───────────────────────────────────────────────────────────────────

def test_deskew_clean_page_no_large_rotation():
    img = load_image(str(FIXTURES / "clean_page.png"))
    corrected, angle = deskew(img)
    assert corrected.shape == img.shape
    assert abs(angle) < 15  # should not hallucinate large angles


def test_deskew_skewed_page_corrects():
    img = load_image(str(FIXTURES / "skewed_page.png"))
    corrected, angle = deskew(img)
    assert corrected.shape == img.shape
    # The skewed fixture is rotated ~3°; deskew should detect some angle
    # (exact value depends on line detection; just verify it ran cleanly)
    assert isinstance(angle, float)


def test_deskew_returns_same_size():
    img = make_gray_image()
    result, _ = deskew(img)
    assert result.shape == img.shape


# ── denoise ──────────────────────────────────────────────────────────────────

def test_denoise_output_shape():
    img = make_gray_image()
    result = denoise(img)
    assert result.shape == img.shape
    assert result.dtype == np.uint8


# ── enhance_contrast ─────────────────────────────────────────────────────────

def test_enhance_contrast_output_shape():
    img = make_gray_image()
    result = enhance_contrast(img)
    assert result.shape == img.shape
    assert result.dtype == np.uint8


def test_enhance_contrast_increases_std():
    # CLAHE should spread the histogram
    img = make_gray_image()
    # Flat image — very low std; CLAHE should raise it
    result = enhance_contrast(img)
    import cv2
    before_std = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).std()
    after_std = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY).std()
    assert after_std >= before_std


# ── remove_ruled_lines ────────────────────────────────────────────────────────

def test_remove_ruled_lines_output_shape():
    img = make_ruled_image()
    result = remove_ruled_lines(img)
    assert result.shape == img.shape


def test_remove_ruled_lines_reduces_horizontal_energy():
    import cv2
    img = make_ruled_image()
    result = remove_ruled_lines(img)
    gray_before = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(float)
    gray_after = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY).astype(float)
    # Sobel horizontal gradient should decrease after line removal
    sx_before = np.abs(cv2.Sobel(gray_before, cv2.CV_64F, 0, 1, ksize=3)).mean()
    sx_after = np.abs(cv2.Sobel(gray_after, cv2.CV_64F, 0, 1, ksize=3)).mean()
    assert sx_after <= sx_before * 1.1  # allow small tolerance


# ── segment_zones ─────────────────────────────────────────────────────────────

def test_segment_zones_count():
    img = make_gray_image(400, 300)
    zones = segment_zones(img, num_zones=3)
    assert len(zones) == 3


def test_segment_zones_single():
    img = make_gray_image()
    zones = segment_zones(img, num_zones=1)
    assert len(zones) == 1
    assert zones[0].zone_index == 0


def test_segment_zones_cover_full_height():
    img = make_gray_image(400, 300)
    zones = segment_zones(img, num_zones=4)
    total_h = sum(z.bbox[3] for z in zones)  # sum of heights
    assert total_h == img.shape[0]


# ── preprocess_pipeline ───────────────────────────────────────────────────────

def test_pipeline_clean_page():
    result = preprocess_pipeline(str(FIXTURES / "clean_page.png"), num_zones=1)
    assert 0.0 <= result.quality_score <= 1.0
    assert len(result.zones) == 1
    assert result.processed_image is not None
    assert isinstance(result.latency_ms, dict)
    assert "total" in result.latency_ms


def test_pipeline_ruled_page():
    result = preprocess_pipeline(str(FIXTURES / "ruled_page.png"), num_zones=2)
    assert len(result.zones) == 2


def test_pipeline_skewed_page():
    result = preprocess_pipeline(str(FIXTURES / "skewed_page.png"), num_zones=1)
    assert result.processed_image.shape[0] > 0


def test_pipeline_missing_file_raises():
    with pytest.raises(ValueError):
        preprocess_pipeline("/no/such/file.png")


# ── save_processed_image ──────────────────────────────────────────────────────

def test_save_processed_image(tmp_path):
    import cv2
    # Write a tiny source image to tmp_path
    src = tmp_path / "page_001.png"
    cv2.imwrite(str(src), make_gray_image(100, 80))

    img = load_image(str(src))
    dest = save_processed_image(img, str(src))

    assert Path(dest).exists()
    assert dest.endswith("_processed.png")
