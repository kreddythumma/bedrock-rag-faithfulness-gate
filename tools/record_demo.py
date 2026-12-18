"""Captures real CLI stdout/stderr and renders a paced terminal replay GIF and MP4.

Warms imports first, runs each command in sequence to record real stdout, exit
code, and wall time, renders terminal frames with Pillow, encodes demo.mp4 and
a two-pass palette demo.gif with ffmpeg, and writes docs/video/manifest.json.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
VIDEO_DIR = ROOT / "docs" / "video"
FPS = 6
WIDTH = 960
HEIGHT = 560


def _mono_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _render_frame(lines: list[tuple[str, tuple[int, int, int]]], step_title: str) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), (13, 17, 23))
    draw = ImageDraw.Draw(img)
    # Window chrome bar
    draw.rectangle([(0, 0), (WIDTH, 38)], fill=(22, 27, 34))
    draw.ellipse([(16, 13), (28, 25)], fill=(255, 95, 86))
    draw.ellipse([(36, 13), (48, 25)], fill=(255, 189, 46))
    draw.ellipse([(56, 13), (68, 25)], fill=(39, 201, 63))
    f_hdr = _mono_font(14)
    f_txt = _mono_font(13)
    draw.text(
        (88, 11),
        f"bedrock-rag-faithfulness-gate  |  {step_title}",
        font=f_hdr,
        fill=(139, 148, 158),
    )

    y = 52
    for text, color in lines[-25:]:
        draw.text((20, y), text[:106], font=f_txt, fill=color)
        y += 19
    return img


def main() -> int:
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")

    # Warm Python import cache before timing commands
    subprocess.run(
        [sys.executable, "-c", "import bedrock_rag_faithfulness_gate"],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
    )

    commands = [
        (
            "1/4 Baseline vs Faithfulness Gate",
            [sys.executable, "-m", "bedrock_rag_faithfulness_gate.cli", "compare"],
            "python3 -m bedrock_rag_faithfulness_gate.cli compare",
        ),
        (
            "2/4 Catching Negated Threshold Inversion (War Story)",
            [
                sys.executable,
                "-m",
                "bedrock_rag_faithfulness_gate.cli",
                "check",
                "--query",
                "Do wires not exceeding $10,000 require dual-control?",
                "--answer",
                "Domestic wire transfers not exceeding $10,000 require dual-control approval.",
                "--chunk-id",
                "POL-WIRE-DOM-v2",
            ],
            "python3 -m bedrock_rag_faithfulness_gate.cli check --chunk-id POL-WIRE-DOM-v2 ...",
        ),
        (
            "3/4 Ambiguous Abstention Cost Sweep",
            [sys.executable, "-m", "bedrock_rag_faithfulness_gate.cli", "sweep"],
            "python3 -m bedrock_rag_faithfulness_gate.cli sweep",
        ),
        (
            "4/4 Clean Corpus 1/N Resolution Floor Audit",
            [sys.executable, "-m", "bedrock_rag_faithfulness_gate.cli", "floor"],
            "python3 -m bedrock_rag_faithfulness_gate.cli floor",
        ),
    ]

    manifest_entries: list[dict[str, object]] = []
    frames: list[Image.Image] = []

    for title, cmd, display_cmd in commands:
        t0 = time.monotonic()
        proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, check=False)
        elapsed_ms = round((time.monotonic() - t0) * 1000.0, 2)

        manifest_entries.append(
            {
                "segment": title,
                "command": display_cmd,
                "exit_code": proc.returncode,
                "wall_time_ms": elapsed_ms,
            }
        )

        term_lines: list[tuple[str, tuple[int, int, int]]] = [
            (f"$ {display_cmd}", (88, 166, 255)),
        ]
        # Brief typing pause frame
        for _ in range(3):
            frames.append(_render_frame(term_lines, title))

        out_lines = (proc.stdout + proc.stderr).splitlines()
        for line in out_lines:
            color = (230, 237, 243)
            if "REJECT_" in line or "UNSUPPORTED" in line:
                color = (255, 123, 114)
            elif "ALLOW" in line or "SUPPORTED" in line:
                color = (63, 185, 80)
            term_lines.append((line, color))
            frames.append(_render_frame(term_lines, title))

        exit_color = (63, 185, 80) if proc.returncode == 0 else (255, 166, 87)
        term_lines.append(
            (f"[exit code: {proc.returncode} | wall time: {elapsed_ms:.1f} ms]", exit_color)
        )
        hold_frames = max(10, min(18, int(elapsed_ms / 15) + 10))
        for _ in range(hold_frames):
            frames.append(_render_frame(term_lines, title))

    manifest_path = VIDEO_DIR / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "note": "Replay of real captured stdout paced by measured wall time.",
                "fps": FPS,
                "segments": manifest_entries,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        for idx, frame in enumerate(frames):
            frame.save(tmp_path / f"frame_{idx:04d}.png")

        mp4_path = VIDEO_DIR / "demo.mp4"
        gif_path = VIDEO_DIR / "demo.gif"
        palette_path = tmp_path / "palette.png"

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-framerate",
                str(FPS),
                "-i",
                str(tmp_path / "frame_%04d.png"),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(mp4_path),
            ],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-framerate",
                str(FPS),
                "-i",
                str(tmp_path / "frame_%04d.png"),
                "-vf",
                "palettegen=stats_mode=diff",
                str(palette_path),
            ],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-framerate",
                str(FPS),
                "-i",
                str(tmp_path / "frame_%04d.png"),
                "-i",
                str(palette_path),
                "-lavfi",
                "paletteuse=dither=bayer:bayer_scale=3",
                str(gif_path),
            ],
            check=True,
            capture_output=True,
        )

    gif_kb = round((VIDEO_DIR / "demo.gif").stat().st_size / 1024.0, 1)
    mp4_kb = round((VIDEO_DIR / "demo.mp4").stat().st_size / 1024.0, 1)
    print(f"Generated demo.gif ({gif_kb} KB), demo.mp4 ({mp4_kb} KB), manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
