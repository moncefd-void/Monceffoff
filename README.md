# Monceffoff

Welcome to my first GitHub repository.

This is where I will collect my coding projects, experiments, and ideas as I learn and build.

## Angel Code

`angel-code/` contains a Python project that creates an 18-second vertical code-editor video inspired by the mood of Massive Attack's “Angel”.

The animation includes:

- Python code typed line by line in `angel.py` and `love.py`
- A live **WATCH** panel whose values change during the story
- A terminal that reports the result
- A glowing heart and dark editor theme
- An original dark trip-hop instrumental synthesized in Python

The soundtrack is original and does not contain Massive Attack's recording.

### Run it

Install Python dependencies:

```bash
pip install -r angel-code/requirements.txt
```

You also need `ffmpeg` installed and available on your `PATH`.

Then run:

```bash
python angel-code/make_video.py
```

The generated video and audio will be written inside `angel-code/`.

> The script currently expects the DejaVu Sans Mono font at the standard Linux paths defined near the top of `make_video.py`. Adjust `FONT` and `FONT_BOLD` if your system stores the font elsewhere.
