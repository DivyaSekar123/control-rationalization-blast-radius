"""Capture real CLI stdout and render an autoplaying two-pass palette GIF replay."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
VIDEO_DIR = ROOT / "docs" / "video"
OUT_GIF = ROOT / "docs" / "demo.gif"

COMMANDS = [
    ["python3", "-m", "control_blast_radius.cli", "audit", "--compare"],
    ["python3", "-m", "control_blast_radius.cli", "audit", "--strict"],
    ["python3", "tools/check_numbers.py"],
]


def _load_mono(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    ):
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _render_frame(lines: list[str], font: ImageFont.ImageFont, footer: str) -> Image.Image:
    width, height = 980, 520
    img = Image.new("RGB", (width, height), color=(13, 17, 23))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, width, 34], fill=(22, 27, 34))
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        draw.ellipse([16 + i * 20, 11, 28 + i * 20, 23], fill=col)
    draw.text((90, 10), "control-rationalization-blast-radius (replay)", fill=(139, 148, 158),
              font=font)
    y = 48
    for line in lines[-24:]:
        color = (125, 211, 252) if line.startswith("$ ") else (201, 209, 217)
        if "Silent False Assurance" in line or "NESA" in line:
            color = (253, 164, 175)
        elif "Receipts OK" in line:
            color = (110, 231, 183)
        draw.text((18, y), line[:116], fill=color, font=font)
        y += 18
    draw.text((18, height - 24), footer, fill=(110, 118, 129), font=font)
    return img


def main() -> int:
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    # Warm import once so captured segments stay clean.
    subprocess.run(
        ["python3", "-c", "import control_blast_radius"],
        cwd=str(ROOT),
        env=env,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    manifest_entries: list[dict] = []
    segments: list[tuple[str, list[str], int]] = []
    for cmd in COMMANDS:
        start = time.perf_counter()
        proc = subprocess.run(
            cmd,
            cwd=str(ROOT),
            env=env,
            text=True,
            capture_output=True,
        )
        dur = round(time.perf_counter() - start, 4)
        cmd_str = " ".join(cmd)
        combined = (proc.stdout + proc.stderr).strip().splitlines()
        manifest_entries.append(
            {
                "command": cmd_str,
                "exit_code": proc.returncode,
                "duration_seconds": dur,
                "output_lines": len(combined),
            }
        )
        segments.append((cmd_str, combined, proc.returncode))

    (VIDEO_DIR / "manifest.json").write_text(
        json.dumps({"replay": True, "segments": manifest_entries}, indent=2) + "\n",
        encoding="utf-8",
    )

    font = _load_mono(14)
    frames: list[Image.Image] = []
    history: list[str] = []
    for cmd_str, out_lines, code in segments:
        history.append(f"$ {cmd_str}")
        frames.append(_render_frame(history, font, f"running: {cmd_str}"))
        for line in out_lines[:18]:
            history.append(line)
        footer = f"exit={code} | captured stdout replay (docs/video/manifest.json)"
        for _ in range(3):
            frames.append(_render_frame(history, font, footer))
        history.append("")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for idx, frame in enumerate(frames):
            frame.save(tmp_path / f"frame_{idx:03d}.png")
        palette = tmp_path / "palette.png"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-framerate",
                "1.1",
                "-i",
                str(tmp_path / "frame_%03d.png"),
                "-vf",
                "palettegen",
                str(palette),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-framerate",
                "1.1",
                "-i",
                str(tmp_path / "frame_%03d.png"),
                "-i",
                str(palette),
                "-lavfi",
                "paletteuse",
                str(OUT_GIF),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    size_kb = round(OUT_GIF.stat().st_size / 1024, 1)
    print(f"Generated {OUT_GIF.relative_to(ROOT)} ({size_kb} KB) and docs/video/manifest.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
