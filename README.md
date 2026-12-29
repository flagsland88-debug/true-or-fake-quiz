# true-or-fake-quiz

English True or Fake quiz production for the `True or Invented Quiz` YouTube channel.

## Reusable video template

The one-shot render template is `render_quiz.py`.

```bash
python3 render_quiz.py --format short --output ./output/short
python3 render_quiz.py --format long --output ./output/long
```

Requirements:

- `questions.json` contains the required 5 Short questions or 36 long questions.
- `fact_check.json` lists exactly the selected questions, in order, with two opened sources and a `PASS` record for each; blocked, missing, mismatched, or `FAIL` records stop the render.
- `/assets/license_manifest.json` records the source license and source URL for every image, music file, and sound file.
- Run `python3 generate_original_assets.py` to create the original CC0 background and matching manifest in `/assets`. Music and sound tracks are optional; without them the render is silent.
- All media is stored below `/assets`; no unlicensed or copied media is used.
- FFmpeg and FFprobe are installed.
- Python Pillow is installed.
- Hunspell's `en_US` dictionary is installed for English spelling checks.

The template validates dimensions, MP4 output, duration, fact-check status, assets, and English spelling before completing. It does not publish or upload videos.
