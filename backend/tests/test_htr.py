# Unit tests for the HTR module — mocks the Google Vision client.
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest

from app.pipeline.htr import (
    BoundingBox,
    GoogleVisionHTR,
    HTRError,
    HTRRouter,
    TrOCRFallback,
    ZoneTranscription,
    _aggregate_word_confidences,
)
from app.pipeline.preprocessor import Zone


# ── Fakes that mimic the google-cloud-vision response tree ────────────────────

def _vertex(x: int, y: int):
    return SimpleNamespace(x=x, y=y)


def _word(text: str, confidence: float, box: tuple[int, int, int, int]):
    x, y, w, h = box
    verts = [_vertex(x, y), _vertex(x + w, y), _vertex(x + w, y + h), _vertex(x, y + h)]
    return SimpleNamespace(
        confidence=confidence,
        bounding_box=SimpleNamespace(vertices=verts),
    )


def _make_response(words: list, full_text: str, error_message: str = ""):
    """Build a fake DOCUMENT_TEXT_DETECTION response."""
    paragraph = SimpleNamespace(words=words)
    block = SimpleNamespace(paragraphs=[paragraph])
    page = SimpleNamespace(blocks=[block])
    annotation = SimpleNamespace(text=full_text, pages=[page]) if words else SimpleNamespace(text="", pages=[])
    return SimpleNamespace(
        full_text_annotation=annotation,
        error=SimpleNamespace(message=error_message),
    )


def _make_zone(idx: int = 0) -> Zone:
    img = np.ones((40, 80, 3), dtype=np.uint8) * 240
    return Zone(zone_index=idx, bbox=(0, 0, 80, 40), image=img)


# ── _aggregate_word_confidences ───────────────────────────────────────────────

def test_aggregate_empty():
    assert _aggregate_word_confidences([]) == 0.0


def test_aggregate_mean():
    assert _aggregate_word_confidences([0.8, 1.0, 0.6]) == pytest.approx(0.8)


# ── GoogleVisionHTR.transcribe_zone ───────────────────────────────────────────

def test_vision_transcribe_zone_extracts_text_and_confidence():
    fake_client = MagicMock()
    fake_client.document_text_detection.return_value = _make_response(
        words=[_word("hello", 0.9, (5, 5, 30, 12)), _word("world", 0.8, (40, 5, 30, 12))],
        full_text="hello world",
    )
    htr = GoogleVisionHTR(client=fake_client)
    result = htr.transcribe_zone(_make_zone(2))

    assert result.zone_index == 2
    assert result.text == "hello world"
    assert result.engine == "google_vision"
    assert result.confidence == pytest.approx(0.85, abs=1e-3)
    assert len(result.bounding_boxes) == 2
    assert isinstance(result.bounding_boxes[0], BoundingBox)
    assert result.latency_ms >= 0.0


def test_vision_transcribe_zone_empty_response():
    fake_client = MagicMock()
    fake_client.document_text_detection.return_value = _make_response(words=[], full_text="")
    htr = GoogleVisionHTR(client=fake_client)
    result = htr.transcribe_zone(_make_zone())

    assert result.text == ""
    assert result.confidence == 0.0


def test_vision_raises_on_error_message():
    fake_client = MagicMock()
    fake_client.document_text_detection.return_value = _make_response(
        words=[], full_text="", error_message="quota exceeded"
    )
    htr = GoogleVisionHTR(client=fake_client)
    with pytest.raises(HTRError, match="quota exceeded"):
        htr.transcribe_zone(_make_zone())


def test_vision_retries_then_succeeds(monkeypatch):
    """Transient failures should be retried with backoff."""
    monkeypatch.setattr("app.pipeline.htr.time.sleep", lambda _s: None)

    fake_client = MagicMock()
    success = _make_response(
        words=[_word("ok", 0.9, (0, 0, 10, 10))], full_text="ok"
    )
    fake_client.document_text_detection.side_effect = [
        ConnectionError("boom"),
        ConnectionError("boom again"),
        success,
    ]
    htr = GoogleVisionHTR(client=fake_client)
    result = htr.transcribe_zone(_make_zone())

    assert fake_client.document_text_detection.call_count == 3
    assert result.text == "ok"


def test_vision_gives_up_after_max_attempts(monkeypatch):
    monkeypatch.setattr("app.pipeline.htr.time.sleep", lambda _s: None)
    fake_client = MagicMock()
    fake_client.document_text_detection.side_effect = ConnectionError("network")
    htr = GoogleVisionHTR(client=fake_client)

    with pytest.raises(HTRError, match="failed after 3 attempts"):
        htr.transcribe_zone(_make_zone())
    assert fake_client.document_text_detection.call_count == 3


# ── TrOCRFallback ─────────────────────────────────────────────────────────────

def test_trocr_fallback_returns_empty_with_engine_marker():
    result = TrOCRFallback().transcribe_zone(_make_zone(7))
    assert result.engine == "trocr"
    assert result.zone_index == 7
    assert result.confidence == 0.0


# ── HTRRouter ─────────────────────────────────────────────────────────────────

class _StubPrimary:
    """Test double for GoogleVisionHTR."""
    def __init__(self, results: list[ZoneTranscription] | Exception):
        self._results = results
        self.calls = 0

    def transcribe_zone(self, zone: Zone) -> ZoneTranscription:
        self.calls += 1
        if isinstance(self._results, Exception):
            raise self._results
        return self._results[zone.zone_index]


class _StubFallback:
    def __init__(self, results: list[ZoneTranscription]):
        self._results = results
        self.calls = 0

    def transcribe_zone(self, zone: Zone) -> ZoneTranscription:
        self.calls += 1
        return self._results[zone.zone_index]


def _zt(zi: int, conf: float, engine: str = "google_vision", text: str = "x") -> ZoneTranscription:
    return ZoneTranscription(zone_index=zi, text=text, confidence=conf, engine=engine)


def test_router_uses_primary_when_high_confidence():
    primary = _StubPrimary([_zt(0, 0.9)])
    fallback = _StubFallback([_zt(0, 0.4, engine="trocr")])
    router = HTRRouter(primary=primary, fallback=fallback)

    out = router.transcribe([_make_zone(0)])
    assert len(out) == 1
    assert out[0].engine == "google_vision"
    assert fallback.calls == 0


def test_router_falls_back_when_low_confidence():
    primary = _StubPrimary([_zt(0, 0.3)])
    fallback = _StubFallback([_zt(0, 0.8, engine="trocr")])
    router = HTRRouter(primary=primary, fallback=fallback)

    out = router.transcribe([_make_zone(0)])
    assert out[0].engine == "trocr"
    assert out[0].confidence == 0.8
    assert fallback.calls == 1


def test_router_keeps_primary_if_better_than_fallback():
    """Even after fallback runs, return whichever is higher confidence."""
    primary = _StubPrimary([_zt(0, 0.4)])
    fallback = _StubFallback([_zt(0, 0.1, engine="trocr")])
    router = HTRRouter(primary=primary, fallback=fallback)

    out = router.transcribe([_make_zone(0)])
    # Primary (0.4) was below threshold but still beats fallback (0.1)
    assert out[0].engine == "google_vision"


def test_router_uses_fallback_when_primary_raises():
    primary = _StubPrimary(HTRError("no internet"))
    fallback = _StubFallback([_zt(0, 0.5, engine="trocr")])
    router = HTRRouter(primary=primary, fallback=fallback)

    out = router.transcribe([_make_zone(0)])
    assert out[0].engine == "trocr"
    assert fallback.calls == 1


def test_router_processes_all_zones():
    primary = _StubPrimary([_zt(0, 0.9), _zt(1, 0.85)])
    router = HTRRouter(primary=primary, fallback=_StubFallback([_zt(0, 0.0), _zt(1, 0.0)]))

    zones = [_make_zone(0), _make_zone(1)]
    out = router.transcribe(zones)
    assert [r.zone_index for r in out] == [0, 1]
