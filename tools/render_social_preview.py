"""Render the 1280x640 OpenGraph social preview PNG using Pillow."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
METRICS_PATH = ROOT / "docs" / "metrics.json"
OUT_PATH = ROOT / "assets" / "social-preview.png"


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def main() -> int:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))["metrics"]
    img = Image.new("RGB", (1280, 640), color=(11, 18, 32))
    draw = ImageDraw.Draw(img)

    # Subtle accent stripes
    draw.rectangle([0, 0, 1280, 10], fill=(56, 189, 248))
    draw.rectangle([64, 540, 1216, 544], fill=(30, 41, 59))

    f_kicker = _load_font(22, bold=True)
    f_title = _load_font(48, bold=True)
    f_body = _load_font(26, bold=False)
    f_stat = _load_font(38, bold=True)
    f_label = _load_font(19, bold=False)

    draw.text((64, 70), "DIVYA SEKAR  |  GRC ENGINEERING CASE STUDY", fill=(125, 211, 252),
              font=f_kicker)
    draw.text((64, 126), "control-rationalization-blast-radius", fill=(248, 250, 252),
              font=f_title)
    draw.text(
        (64, 210),
        "A compliance crosswalk lists shared control mappings, so it cannot tell you",
        fill=(203, 213, 225),
        font=f_body,
    )
    draw.text(
        (64, 248),
        "when a passing parent control silently breaks stricter HIPAA, GDPR, PCI DSS,",
        fill=(203, 213, 225),
        font=f_body,
    )
    draw.text(
        (64, 286),
        "or NESA child requirements underneath.",
        fill=(203, 213, 225),
        font=f_body,
    )

    cards = [
        (
            f"{metrics['false_assurance_rate_pct']:.2f}%",
            "Silent false assurance\n(28 of 93 naive passes)",
            (244, 63, 94),
        ),
        (
            f"{metrics['hours_saved_safe']:.1f}h",
            "Audit hours saved safely\n(0 unsafe merges)",
            (56, 189, 248),
        ),
        (
            f"{metrics['tests_total']} / {metrics['coverage_line_pct']:.1f}%",
            "Offline tests & coverage\n(zero runtime deps)",
            (52, 211, 153),
        ),
    ]
    x0 = 64
    card_w = 360
    gap = 36
    for idx, (val, label, accent) in enumerate(cards):
        cx = x0 + idx * (card_w + gap)
        draw.rounded_rectangle([cx, 365, cx + card_w, 505], radius=12, fill=(17, 28, 51),
                               outline=accent, width=2)
        draw.text((cx + 24, 388), val, fill=accent, font=f_stat)
        draw.text((cx + 24, 444), label, fill=(203, 213, 225), font=f_label)

    draw.text(
        (64, 566),
        "NIST CSF 2.0  |  ISO 27001  |  SOC 2 Type II  |  PCI DSS 4.0  |  HIPAA  |  GDPR  |  NESA",
        fill=(148, 163, 184),
        font=f_label,
    )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT_PATH, format="PNG")
    print(f"Generated {OUT_PATH.relative_to(ROOT)} (1280x640).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
