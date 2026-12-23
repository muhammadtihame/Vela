"""Adaptive screen-frame processor with resizing, JPEG compression, and perceptual deduplication."""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageChops, ImageOps, ImageStat

SCREEN_CONFIG = {
    "max_frames_per_second": 2,
    "max_image_dimension": 1280,
    "image_format": "jpeg",
    "jpeg_quality": 75,
    "adaptive_sampling": True,
    "discard_duplicate_frames": True,
}


@dataclass
class ProcessedFrame:
    accepted: bool
    reason: str | None
    jpeg_bytes: bytes | None
    original_bytes: int
    processed_bytes: int
    width: int
    height: int
    change_score: float
    dhash: int
    next_recommended_interval_ms: int


def compute_dhash(img: Image.Image, hash_size: int = 8) -> int:
    """Compute a 64-bit difference hash (dHash) for fast perceptual comparison."""
    gray = ImageOps.grayscale(img).resize((hash_size + 1, hash_size), Image.Resampling.BILINEAR)
    pixels = list(gray.getdata())
    bits = 0
    for row in range(hash_size):
        row_offset = row * (hash_size + 1)
        for col in range(hash_size):
            bits = (bits << 1) | (1 if pixels[row_offset + col] > pixels[row_offset + col + 1] else 0)
    return bits


def hamming_distance(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def compute_change_score(prev_thumb: Image.Image | None, curr_thumb: Image.Image) -> float:
    """Normalized mean absolute pixel difference [0.0, 1.0]."""
    if prev_thumb is None:
        return 1.0
    diff = ImageChops.difference(prev_thumb, curr_thumb)
    stat = ImageStat.Stat(diff)
    mean_diff = sum(stat.mean) / max(1, len(stat.mean))
    return min(1.0, mean_diff / 255.0)


class AdaptiveFrameProcessor:
    """Processes incoming screen captures to minimize bandwidth and vision-token cost."""

    def __init__(
        self,
        max_dimension: int = 1280,
        jpeg_quality: int = 75,
        max_fps: float = 2.0,
        diff_threshold: float = 0.04,
        adaptive_sampling: bool = True,
        discard_duplicates: bool = True,
    ) -> None:
        self.max_dimension = max_dimension
        self.jpeg_quality = jpeg_quality
        self.max_fps = max_fps
        self.diff_threshold = diff_threshold
        self.adaptive_sampling = adaptive_sampling
        self.discard_duplicates = discard_duplicates
        self._last_hash_by_session: dict[str, int] = {}
        self._last_thumb_by_session: dict[str, Image.Image] = {}

    def process(
        self,
        session_id: str,
        raw_bytes: bytes,
        contains_sensitive_field: bool = False,
    ) -> ProcessedFrame:
        original_size = len(raw_bytes)
        if contains_sensitive_field:
            return ProcessedFrame(
                accepted=False,
                reason="sensitive_content",
                jpeg_bytes=None,
                original_bytes=original_size,
                processed_bytes=0,
                width=0,
                height=0,
                change_score=0.0,
                dhash=0,
                next_recommended_interval_ms=1500,
            )

        with Image.open(io.BytesIO(raw_bytes)) as img:
            rgb = img.convert("RGB")
            w, h = rgb.size
            max_side = max(w, h)
            if max_side > self.max_dimension:
                scale = self.max_dimension / max_side
                new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
                rgb = rgb.resize(new_size, Image.Resampling.LANCZOS)
                w, h = rgb.size

            thumb = ImageOps.grayscale(rgb).resize((64, 64), Image.Resampling.BILINEAR)
            dhash = compute_dhash(rgb)
            prev_hash = self._last_hash_by_session.get(session_id)
            prev_thumb = self._last_thumb_by_session.get(session_id)

            change_score = compute_change_score(prev_thumb, thumb)
            hash_dist = hamming_distance(prev_hash, dhash) if prev_hash is not None else 64

            is_duplicate = (
                self.discard_duplicates
                and prev_hash is not None
                and hash_dist <= 2
                and change_score < self.diff_threshold
            )
            if is_duplicate:
                return ProcessedFrame(
                    accepted=False,
                    reason="duplicate",
                    jpeg_bytes=None,
                    original_bytes=original_size,
                    processed_bytes=0,
                    width=w,
                    height=h,
                    change_score=round(change_score, 4),
                    dhash=dhash,
                    next_recommended_interval_ms=self._recommended_interval(change_score),
                )

            out_buf = io.BytesIO()
            rgb.save(
                out_buf,
                format="JPEG",
                quality=self.jpeg_quality,
                optimize=True,
            )
            jpeg_bytes = out_buf.getvalue()

            self._last_hash_by_session[session_id] = dhash
            self._last_thumb_by_session[session_id] = thumb

            return ProcessedFrame(
                accepted=True,
                reason=None,
                jpeg_bytes=jpeg_bytes,
                original_bytes=original_size,
                processed_bytes=len(jpeg_bytes),
                width=w,
                height=h,
                change_score=round(change_score, 4),
                dhash=dhash,
                next_recommended_interval_ms=self._recommended_interval(change_score),
            )

    def _recommended_interval(self, change_score: float) -> int:
        min_ms = int(1000.0 / max(0.25, self.max_fps))
        if not self.adaptive_sampling:
            return min_ms
        if change_score >= 0.25:
            return min_ms
        if change_score >= 0.10:
            return max(min_ms, 900)
        if change_score >= self.diff_threshold:
            return max(min_ms, 1800)
        return max(min_ms, 3500)

    def clear_session(self, session_id: str) -> None:
        self._last_hash_by_session.pop(session_id, None)
        self._last_thumb_by_session.pop(session_id, None)
