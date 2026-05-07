# Handwriting recognition (HTR) — runs after preprocessing.
# Primary engine: Google Cloud Vision (DOCUMENT_TEXT_DETECTION).
# Fallback: TrOCR (stub for now — wired up in router so it can be enabled later).
import io
import time
from dataclasses import dataclass, field
from typing import Sequence

import cv2
import numpy as np
import structlog

from app.config import settings
from app.pipeline.preprocessor import Zone

logger = structlog.get_logger()


# ── Result types ──────────────────────────────────────────────────────────────


@dataclass
class BoundingBox:
    """Axis-aligned bounding box for a word/line in image coordinates."""
    x: int
    y: int
    w: int
    h: int


@dataclass
class ZoneTranscription:
    """Transcription output for a single zone."""
    zone_index: int
    text: str
    confidence: float                          # 0.0–1.0, aggregated word-level
    engine: str                                # "google_vision" | "trocr" | "none"
    bounding_boxes: list[BoundingBox] = field(default_factory=list)
    raw_response: dict | None = None
    latency_ms: float = 0.0


# ── Engines ───────────────────────────────────────────────────────────────────


class HTRError(Exception):
    """Raised when an HTR engine fails non-recoverably."""


def _encode_png(image: np.ndarray) -> bytes:
    """Encode a BGR numpy image to PNG bytes (Vision API expects bytes)."""
    ok, buf = cv2.imencode(".png", image)
    if not ok:
        raise HTRError("Failed to encode zone image to PNG")
    return buf.tobytes()


def _aggregate_word_confidences(confidences: Sequence[float]) -> float:
    """
    Combine word-level confidences into a single zone-level score.
    Uses arithmetic mean — simple, robust, matches Vision's documented semantics.
    Empty input ⇒ 0.0 (no signal).
    """
    if not confidences:
        return 0.0
    return float(sum(confidences) / len(confidences))


class GoogleVisionHTR:
    """
    Google Cloud Vision DOCUMENT_TEXT_DETECTION engine.
    Transcribes one zone (cropped image) per call. Retries transient errors with
    exponential backoff (max 3 attempts: 0.5s, 1s, 2s).
    """

    MAX_ATTEMPTS = 3
    BASE_BACKOFF_S = 0.5

    def __init__(self, client=None):
        # Lazy import — keeps the test suite importable without google-cloud-vision installed.
        if client is None:
            from google.cloud import vision  # type: ignore
            from google.auth.api_key import Credentials  # type: ignore
            self._vision = vision
            if settings.GOOGLE_VISION_API_KEY:
                credentials = Credentials(settings.GOOGLE_VISION_API_KEY)
                self._client = vision.ImageAnnotatorClient(credentials=credentials)
            else:
                self._client = vision.ImageAnnotatorClient()
        else:
            self._client = client
            self._vision = None  # tests inject a fake client; module not needed

    def transcribe_zone(self, zone: Zone) -> ZoneTranscription:
        """Run DOCUMENT_TEXT_DETECTION on a single zone image."""
        t0 = time.perf_counter()
        image_bytes = _encode_png(zone.image)
        response = self._call_with_retry(image_bytes)

        if response.error.message:
            raise HTRError(f"Google Vision error: {response.error.message}")

        annotation = response.full_text_annotation
        text = (annotation.text or "").strip() if annotation else ""

        word_confidences: list[float] = []
        boxes: list[BoundingBox] = []
        if annotation:
            for page in annotation.pages:
                for block in page.blocks:
                    for paragraph in block.paragraphs:
                        for word in paragraph.words:
                            word_confidences.append(float(word.confidence))
                            verts = list(word.bounding_box.vertices)
                            if verts:
                                xs = [v.x for v in verts]
                                ys = [v.y for v in verts]
                                boxes.append(BoundingBox(
                                    x=min(xs), y=min(ys),
                                    w=max(xs) - min(xs),
                                    h=max(ys) - min(ys),
                                ))

        confidence = _aggregate_word_confidences(word_confidences)
        latency = (time.perf_counter() - t0) * 1000

        return ZoneTranscription(
            zone_index=zone.zone_index,
            text=text,
            confidence=round(confidence, 3),
            engine="google_vision",
            bounding_boxes=boxes,
            raw_response={"text": text, "word_count": len(word_confidences)},
            latency_ms=round(latency, 1),
        )

    def _call_with_retry(self, image_bytes: bytes):
        """Invoke Vision with exponential backoff on transient errors."""
        last_exc: Exception | None = None
        for attempt in range(1, self.MAX_ATTEMPTS + 1):
            try:
                if self._vision is not None:
                    image = self._vision.Image(content=image_bytes)
                    return self._client.document_text_detection(image=image)
                # Test-injected client: pass raw bytes; the fake decides shape.
                return self._client.document_text_detection(image_bytes)
            except Exception as exc:  # noqa: BLE001 — Vision raises a wide tree
                last_exc = exc
                if attempt == self.MAX_ATTEMPTS:
                    break
                wait = self.BASE_BACKOFF_S * (2 ** (attempt - 1))
                logger.warning("htr_vision_retry", attempt=attempt, wait_s=wait, error=str(exc))
                time.sleep(wait)
        raise HTRError(f"Google Vision failed after {self.MAX_ATTEMPTS} attempts: {last_exc}")


class TrOCRFallback:
    """
    TrOCR fallback — placeholder until the model is wired up.
    Returns an empty transcription with engine="trocr" so callers can detect
    that the fallback ran but produced no usable text.
    """

    def transcribe_zone(self, zone: Zone) -> ZoneTranscription:
        logger.warning("htr_trocr_fallback_stub", zone=zone.zone_index)
        return ZoneTranscription(
            zone_index=zone.zone_index,
            text="",
            confidence=0.0,
            engine="trocr",
            bounding_boxes=[],
            raw_response={"note": "TrOCR fallback not yet implemented"},
            latency_ms=0.0,
        )


# ── Router ────────────────────────────────────────────────────────────────────


class HTRRouter:
    """
    Coordinates primary + fallback HTR engines.
    Calls Google Vision first; if it fails or returns confidence < min_confidence,
    re-runs the zone through TrOCR and keeps whichever result is more confident.
    """

    MIN_CONFIDENCE = 0.5

    def __init__(self, primary: GoogleVisionHTR | None = None, fallback: TrOCRFallback | None = None):
        self._primary = primary
        self._fallback = fallback or TrOCRFallback()

    def _get_primary(self) -> GoogleVisionHTR:
        if self._primary is None:
            self._primary = GoogleVisionHTR()
        return self._primary

    def transcribe(self, zones: list[Zone]) -> list[ZoneTranscription]:
        """Transcribe every zone, returning one ZoneTranscription per input zone."""
        results: list[ZoneTranscription] = []
        for zone in zones:
            results.append(self._transcribe_one(zone))
        return results

    def _transcribe_one(self, zone: Zone) -> ZoneTranscription:
        primary_result: ZoneTranscription | None = None
        try:
            primary_result = self._get_primary().transcribe_zone(zone)
        except HTRError as exc:
            logger.warning("htr_primary_failed", zone=zone.zone_index, error=str(exc))

        if primary_result is not None and primary_result.confidence >= self.MIN_CONFIDENCE:
            return primary_result

        # Fallback path: low confidence or primary failure
        logger.info(
            "htr_fallback_triggered",
            zone=zone.zone_index,
            primary_confidence=(primary_result.confidence if primary_result else None),
        )
        fallback_result = self._fallback.transcribe_zone(zone)

        # Keep the higher-confidence result (primary may still be the best we have)
        if primary_result is not None and primary_result.confidence >= fallback_result.confidence:
            return primary_result
        return fallback_result
