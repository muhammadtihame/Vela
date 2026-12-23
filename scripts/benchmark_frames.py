#!/usr/bin/env python3
"""Benchmark adaptive screen-frame processing bandwidth reduction and latency."""

from __future__ import annotations

import io
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from PIL import Image, ImageDraw

from app.core.telemetry import estimate_cost_per_hour
from app.services.frame_processor import AdaptiveFrameProcessor


def make_frame(color: tuple[int, int, int], box_x: int = 0) -> bytes:
    img = Image.new("RGB", (1440, 3120), color=color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([100 + box_x, 400, 1200, 900], fill=(37, 99, 235))
    draw.rectangle([100, 1100, 1340, 1300], fill=(24, 24, 27))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def main() -> None:
    processor = AdaptiveFrameProcessor(
        max_dimension=1280,
        jpeg_quality=75,
        max_fps=2.0,
        diff_threshold=0.04,
    )

    # Simulate 20 screen captures: mostly static with 4 distinct navigation changes.
    frames = [
        make_frame((12, 12, 16), 0),
        make_frame((12, 12, 16), 0),
        make_frame((12, 12, 16), 0),
        make_frame((12, 12, 16), 0),
        make_frame((250, 250, 250), 120),
        make_frame((250, 250, 250), 120),
        make_frame((250, 250, 250), 120),
        make_frame((20, 40, 90), 220),
        make_frame((20, 40, 90), 220),
        make_frame((20, 40, 90), 220),
        make_frame((20, 40, 90), 220),
        make_frame((20, 40, 90), 220),
        make_frame((240, 240, 235), 40),
        make_frame((240, 240, 235), 40),
        make_frame((240, 240, 235), 40),
        make_frame((240, 240, 235), 40),
        make_frame((10, 10, 10), 300),
        make_frame((10, 10, 10), 300),
        make_frame((10, 10, 10), 300),
        make_frame((10, 10, 10), 300),
    ]

    raw_total = 0
    sent_total = 0
    accepted = 0
    t0 = time.perf_counter()
    for raw in frames:
        raw_total += len(raw)
        res = processor.process("bench-session", raw)
        if res.accepted:
            accepted += 1
            sent_total += res.processed_bytes
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    skip_ratio = 1.0 - (accepted / len(frames))

    print("=== Vela Adaptive Frame Processing Benchmark ===")
    print(f"Frames evaluated:   {len(frames)}")
    print(f"Frames accepted:    {accepted} ({skip_ratio * 100:.1f}% deduplicated)")
    print(f"Raw PNG total:      {raw_total / 1024:.1f} KB")
    print(f"Uploaded JPEG:      {sent_total / 1024:.1f} KB")
    print(f"Bandwidth saved:    {(1.0 - sent_total / max(1, raw_total)) * 100:.1f}%")
    print(f"Total CPU time:     {elapsed_ms:.1f} ms ({elapsed_ms / len(frames):.2f} ms/frame)")
    print("\n=== Estimated Hourly Cost (using measured skip ratio) ===")
    for pid in ("google", "openai", "local"):
        est = estimate_cost_per_hour(pid, frames_per_second=2.0, duplicate_skip_ratio=skip_ratio)
        print(f"  {pid:8s}: ${est['total_per_hour_usd']:.4f}/hr (vision=${est['vision_usd']:.4f})")


if __name__ == "__main__":
    main()
