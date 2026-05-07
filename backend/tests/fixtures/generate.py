# Generates synthetic test images for preprocessor unit tests.
# Run once: python tests/fixtures/generate.py
import numpy as np
import cv2
from pathlib import Path

HERE = Path(__file__).parent


def _make_base(h: int = 800, w: int = 600) -> np.ndarray:
    """White page background."""
    return np.ones((h, w, 3), dtype=np.uint8) * 245


def generate_clean_page() -> None:
    """A clean white page with simulated handwriting strokes."""
    img = _make_base()
    # Simulate text lines
    for y in range(100, 700, 40):
        x_start = 50 + np.random.randint(-5, 5)
        for _ in range(60):
            x = x_start + np.random.randint(0, 500)
            y_off = y + np.random.randint(-3, 3)
            cv2.circle(img, (x, y_off), np.random.randint(1, 3), (20, 20, 20), -1)
    cv2.imwrite(str(HERE / "clean_page.png"), img)


def generate_ruled_page() -> None:
    """A page with horizontal ruled lines and handwriting on top."""
    img = _make_base()
    # Ruled lines
    for y in range(80, 760, 40):
        cv2.line(img, (30, y), (570, y), (180, 200, 220), 1)
    # Handwriting on top
    for y in range(65, 740, 40):
        for _ in range(50):
            x = 50 + np.random.randint(0, 480)
            y_off = y + np.random.randint(-6, 6)
            cv2.circle(img, (x, y_off), np.random.randint(1, 3), (15, 15, 15), -1)
    cv2.imwrite(str(HERE / "ruled_page.png"), img)


def generate_skewed_page() -> None:
    """A clean page rotated ~3 degrees to simulate camera tilt."""
    img = _make_base()
    for y in range(100, 700, 40):
        for _ in range(60):
            x = 50 + np.random.randint(0, 500)
            cv2.circle(img, (x, y), 2, (20, 20, 20), -1)
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w // 2, h // 2), 3.0, 1.0)
    rotated = cv2.warpAffine(img, M, (w, h), borderValue=(245, 245, 245))
    cv2.imwrite(str(HERE / "skewed_page.png"), rotated)


if __name__ == "__main__":
    generate_clean_page()
    generate_ruled_page()
    generate_skewed_page()
    print("Generated: clean_page.png, ruled_page.png, skewed_page.png")
