"""Unit tests for adaptive frame processor and perceptual deduplication."""

from __future__ import annotations

import io

from PIL import Image, ImageDraw

from app.services.frame_processor import AdaptiveFrameProcessor


def _img_bytes(size: tuple[int, int], bg: tuple[int, int, int], rect_x: int = 0) -> bytes:
    img = Image.new("RGB", size, color=bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([rect_x, 50, rect_x + 200, 300], fill=(0, 120, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_resize_compress_and_dedup() -> None:
    proc = AdaptiveFrameProcessor(max_dimension=1280, jpeg_quality=75, diff_threshold=0.04)

    large = _img_bytes((2560, 1440), (10, 10, 10), 100)
    r1 = proc.process("s1", large)
    assert r1.accepted is True
    assert max(r1.width, r1.height) == 1280
    assert r1.processed_bytes > 0

    r2 = proc.process("s1", large)
    assert r2.accepted is False
    assert r2.reason == "duplicate"

    changed = _img_bytes((2560, 1440), (245, 245, 245), 900)
    r3 = proc.process("s1", changed)
    assert r3.accepted is True
    assert r3.change_score > 0.25
    assert r3.next_recommended_interval_ms == 500


def test_sensitive_frame_is_rejected() -> None:
    proc = AdaptiveFrameProcessor()
    r = proc.process("s2", _img_bytes((800, 600), (20, 20, 20)), contains_sensitive_field=True)
    assert r.accepted is False
    assert r.reason == "sensitive_content"
    assert r.jpeg_bytes is None
