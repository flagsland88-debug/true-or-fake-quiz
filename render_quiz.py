#!/usr/bin/env python3
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ASSETS = Path("/assets")
ROOT = Path(__file__).resolve().parent
FACT_CHECK = ROOT / "fact_check.json"
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


def run(command):
    subprocess.run(command, check=True)


def load_json(path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def check_fact_passes(questions):
    if not FACT_CHECK.exists():
        raise RuntimeError("BLOCKER: fact_check.json is missing. No fact question may be rendered.")
    report = load_json(FACT_CHECK)
    if len(report) != len(questions):
        raise RuntimeError("BLOCKER: fact_check.json does not cover every question.")
    failures = [item for item in report if item.get("status") != "PASS"]
    if failures:
        raise RuntimeError("BLOCKER: one or more questions are FAIL. Video generation stopped.")


def require_asset_manifest():
    manifest = ASSETS / "license_manifest.json"
    if not manifest.exists():
        raise RuntimeError(
            "BLOCKER: /assets/license_manifest.json is missing."
        )
    data = load_json(manifest)
    required = {"images", "music", "sounds"}
    if not required.issubset(data):
        raise RuntimeError(
            "BLOCKER: license_manifest.json must contain images, music, and sounds arrays."
        )
    for kind in required:
        for item in data[kind]:
            if set(("file", "license", "source")).difference(item):
                raise RuntimeError(
                    f"BLOCKER: invalid /assets license entry in {kind}: {item}"
                )
            file_path = ASSETS / item["file"]
            if not file_path.is_file():
                raise RuntimeError(f"BLOCKER: missing approved asset: {file_path}")
    if not data["music"]:
        raise RuntimeError("BLOCKER: /assets has no licensed music.")
    return data


def check_english_spelling(text):
    hunspell = shutil.which("hunspell")
    if not hunspell:
        return
    result = subprocess.run(
        [hunspell, "-l", "-d", "en_US"],
        input=text,
        text=True,
        capture_output=True,
    )
    misspellings = sorted(set(result.stdout.split()))
    if misspellings:
        raise RuntimeError(
            "BLOCKER: English spelling check failed: " + ", ".join(misspellings)
        )


def font(size):
    return ImageFont.truetype(str(FONT), size)


def wrap(draw, text, text_font, width):
    words = text.split()
    lines = []
    line = ""
    for word in words:
        candidate = word if not line else f"{line} {word}"
        if draw.textbbox((0, 0), candidate, font=text_font)[2] <= width:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return "\n".join(lines)


def render_card(path, width, height, lines, accent=None):
    image = Image.new("RGB", (width, height), "#101820")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, height), fill="#101820")
    if accent:
        draw.rectangle((0, 0, width, 18), fill=accent)
    y = 0
    for text, size, fill in lines:
        text_font = font(size)
        wrapped = wrap(draw, text, text_font, int(width * 0.84))
        bbox = draw.multiline_textbbox((0, 0), wrapped, font=text_font, align="center")
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (width - text_width) // 2
        y = y if y else (height - text_height) // 2
        draw.multiline_text(
            (x, y),
            wrapped,
            font=text_font,
            align="center",
            fill=fill,
            spacing=size // 3,
        )
        y += text_height + size
    image.save(path, quality=95)


def make_segment(card_paths, segment_path, duration, music):
    temp_card = card_paths[0]
    command = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", "30", "-i", str(temp_card),
        "-stream_loop", "-1", "-i", str(music),
        "-t", str(duration),
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        str(segment_path),
    ]
    run(command)


def render_question_segment(question, number, width, height, workdir, music, durations):
    statement = question["statement"]
    explanation = question["explanation"]
    check_english_spelling(statement + " " + explanation)
    reveal = "TRUE" if question["answer"] else "FALSE"
    reveal_color = "#1DB954" if question["answer"] else "#FF3B30"
    segments = []
    cards = [
        ("statement", [(statement, 72 if width == 1080 else 86, "white")], None),
        ("countdown", [("5", 220, "#F5C542")], None),
        ("reveal", [(reveal, 150, reveal_color)], reveal_color),
        ("explanation", [(explanation, 62 if width == 1080 else 72, "white")], None),
    ]
    for phase, lines, accent in cards:
        card = workdir / f"{number:03d}_{phase}.jpg"
        render_card(card, width, height, lines, accent)
        segment = workdir / f"{number:03d}_{phase}.mp4"
        duration = durations[phase]
        make_segment([card], segment, duration, music)
        segments.append(segment)

    concat = workdir / f"{number:03d}_concat.txt"
    concat.write_text(
        "".join(f"file '{segment.as_posix()}'\n" for segment in segments),
        encoding="utf-8",
    )
    final = workdir / f"{number:03d}.mp4"
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat), "-c", "copy", str(final),
    ])
    return final


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=("short", "long"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    short = args.format == "short"
    expected = 5 if short else 36
    width, height = (1080, 1920) if short else (1920, 1080)

    questions = load_json(ROOT / "questions.json")
    if len(questions) < expected:
        raise RuntimeError(
            f"BLOCKER: need {expected} questions; questions.json has {len(questions)}."
        )
    selected = questions[:expected]
    check_fact_passes(selected)
    manifest = require_asset_manifest()

    music_entry = manifest["music"][0]
    music = ASSETS / music_entry["file"]
    durations = {
        "statement": 4,
        "countdown": 5,
        "reveal": 2,
        "explanation": 4,
    }

    args.output.mkdir(parents=True, exist_ok=True)
    workdir = Path(tempfile.mkdtemp(prefix="true_or_fake_", dir=args.output))
    segments = []
    try:
        for number, question in enumerate(selected, 1):
            segments.append(
                render_question_segment(
                    question, number, width, height, workdir, music, durations
                )
            )
        concat = workdir / "video_concat.txt"
        concat.write_text(
            "".join(f"file '{segment.as_posix()}'\n" for segment in segments),
            encoding="utf-8",
        )
        final = args.output / f"true_or_fake_{args.format}.mp4"
        run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat), "-c", "copy", str(final),
        ])

        probe = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "stream=codec_type,width,height,duration",
                "-of", "json", str(final),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        streams = json.loads(probe.stdout)["streams"]
        video = next(stream for stream in streams if stream["codec_type"] == "video")
        if (video["width"], video["height"]) != (width, height):
            raise RuntimeError("BLOCKER: final video dimensions are incorrect.")
        duration = float(video["duration"])
        if duration < 1:
            raise RuntimeError("BLOCKER: final video duration is invalid.")

        thumbnail = args.output / f"true_or_fake_{args.format}_thumbnail.jpg"
        render_card(
            thumbnail,
            width,
            height,
            [("TRUE or FAKE?", 92 if width == 1080 else 110, "white"),
             (selected[0]["statement"], 52 if width == 1080 else 64, "#F5C542")],
        )
        print(json.dumps({
            "output": str(final),
            "thumbnail": str(thumbnail),
            "width": width,
            "height": height,
            "duration_seconds": round(duration, 2),
            "questions": len(selected),
        }, indent=2))
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
