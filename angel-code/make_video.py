#!/usr/bin/env python3
"""
A vertical Python code-editor video inspired by the reference reel's format:
lyrics/story beats become executable-looking Python, a WATCH panel changes
state, and a terminal reports the result.

The soundtrack is an original dark trip-hop instrumental synthesized in
Python. It evokes the mood Moncef asked for without copying or embedding
Massive Attack's recording or composition.
"""

import math
import os
import re
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO_OUT = os.path.join(HERE, "angel-code.mp4")
AUDIO_OUT = os.path.join(HERE, "angel-inspired.wav")

W, H = 720, 1280
FPS = 30
DUR = 18.0
SR = 44100

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# ----------------------------------------------------------------------------
# Original dark trip-hop soundtrack
# ----------------------------------------------------------------------------

rng = np.random.default_rng(41)
audio = np.zeros(int(SR * DUR), dtype=np.float64)


def midi(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def add_sound(start, signal):
    i = int(start * SR)
    j = min(len(audio), i + len(signal))
    if j > i:
        audio[i:j] += signal[: j - i]


def tone(start, note, dur, vol, kind="pluck"):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = midi(note)
    if kind == "bass":
        sig = (
            np.sin(2 * np.pi * f * t)
            + 0.42 * np.sin(4 * np.pi * f * t)
            + 0.13 * np.sin(6 * np.pi * f * t)
        )
        env = np.minimum(1, t * 28) * np.exp(-t * 3.0)
    elif kind == "pad":
        sig = np.zeros(n)
        for detune in (-5, 0, 5):
            ff = f * 2 ** (detune / 1200)
            sig += np.sin(2 * np.pi * ff * t) + 0.28 * np.sin(4 * np.pi * ff * t)
        env = np.minimum(1, t * 1.4) * np.minimum(1, (dur - t) * 1.4)
        sig /= 3
    elif kind == "hum":
        vib = 1 + 0.006 * np.sin(2 * np.pi * 4.4 * t) * np.minimum(1, t * 3)
        phase = 2 * np.pi * f * np.cumsum(vib) / SR
        sig = np.sin(phase) + 0.38 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase)
        env = np.minimum(1, t * 9) * np.exp(-t * 0.82)
    else:
        sig = (
            np.sin(2 * np.pi * f * t)
            + 0.48 * np.sin(4 * np.pi * f * t)
            + 0.18 * np.sin(6.02 * np.pi * f * t)
        )
        env = np.minimum(1, t * 75) * np.exp(-t * 3.6)
    add_sound(start, sig * env * vol)


def kick(start, vol=0.86):
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    freq = 37 + 96 * np.exp(-t * 23)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    add_sound(start, np.sin(phase) * np.exp(-t * 8.2) * vol)


def snare(start, vol=0.33):
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    noise = np.convolve(rng.standard_normal(n), np.ones(14) / 14, mode="same")
    body = np.sin(2 * np.pi * 182 * t) * np.exp(-t * 21)
    add_sound(start, (noise * np.exp(-t * 12.5) + body * 0.72) * vol)


def hat(start, vol=0.055):
    n = int(0.075 * SR)
    noise = np.diff(np.concatenate([[0], rng.standard_normal(n)]))
    t = np.arange(n) / SR
    add_sound(start, noise * np.exp(-t * 62) * vol)


def make_audio():
    beat = 60 / 76
    bar = beat * 4
    bars = [
        (33, [57, 60, 64], [33, 33, 40, 33, 36, 33, 31, 33]),
        (29, [53, 57, 60], [29, 29, 36, 29, 33, 29, 28, 29]),
        (38, [50, 53, 57], [38, 38, 45, 38, 41, 38, 36, 38]),
        (40, [52, 56, 59], [40, 40, 47, 40, 44, 40, 39, 40]),
    ]

    for b in range(6):
        root, chord, riff = bars[b % len(bars)]
        t0 = b * bar
        if t0 >= DUR:
            break
        for note in chord:
            tone(t0, note, min(bar + 0.45, DUR - t0), 0.043, "pad")
        for i, note in enumerate(riff):
            if i == 5:
                continue
            tone(t0 + i * beat / 2, note + 12, beat * 0.62, 0.33, "bass")
        kick(t0)
        kick(t0 + beat * 1.75, 0.6)
        kick(t0 + beat * 2.5, 0.7)
        snare(t0 + beat)
        snare(t0 + beat * 3)
        for i in range(8):
            hat(t0 + i * beat / 2, 0.038 if i % 2 else 0.062)
        for off, note in [
            (0.0, chord[2] + 12),
            (beat * 1.5, chord[1] + 12),
            (beat * 3.0, chord[0] + 12),
        ]:
            if t0 + off < DUR:
                tone(t0 + off, note, 1.15, 0.072)

    for start, note, dur in [
        (6.4, 69, 1.45),
        (8.0, 67, 1.15),
        (9.2, 64, 1.55),
        (10.9, 62, 1.35),
        (12.5, 64, 1.5),
        (14.2, 69, 1.7),
    ]:
        tone(start, note, dur, 0.082, "hum")

    crackle = (rng.random(len(audio)) > 0.99968) * rng.standard_normal(len(audio))
    out = audio + crackle * 0.045
    fade_in = int(0.3 * SR)
    fade_out = int(1.15 * SR)
    out[:fade_in] *= np.linspace(0, 1, fade_in)
    out[-fade_out:] *= np.linspace(1, 0, fade_out)
    out = out / max(1e-9, np.max(np.abs(out))) * 0.9
    pcm = (out * 32767).astype(np.int16)
    with wave.open(AUDIO_OUT, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ----------------------------------------------------------------------------
# Video drawing
# ----------------------------------------------------------------------------

F_CODE = ImageFont.truetype(FONT, 24)
F_CODE_B = ImageFont.truetype(FONT_BOLD, 24)
F_SMALL = ImageFont.truetype(FONT, 19)
F_SMALL_B = ImageFont.truetype(FONT_BOLD, 19)
F_TAB = ImageFont.truetype(FONT, 20)
F_TITLE = ImageFont.truetype(FONT_BOLD, 42)
F_SUB = ImageFont.truetype(FONT, 22)

BG = (4, 6, 12)
WINDOW = (9, 13, 24)
PANEL = (13, 18, 32)
BORDER = (39, 49, 76)
TEXT = (226, 232, 245)
MUTED = (126, 139, 166)
BLUE = (96, 165, 250)
CYAN = (103, 232, 249)
PURPLE = (192, 132, 252)
PINK = (244, 114, 182)
RED = (248, 113, 113)
GREEN = (134, 239, 172)
YELLOW = (253, 224, 71)
ORANGE = (251, 146, 60)

SCENE_1 = [
    "from heart import Angel, love",
    "",
    "track = Track(",
    '    "Massive Attack",',
    '    "Angel",',
    ")",
    "angel = Angel.from_above()",
    "you.watch(angel)",
    "",
    "def bring_love():",
    "    angel.descend()",
    "    heart.open()",
    "    return love.without_end()",
]

SCENE_2 = [
    "def stay_with_me():",
    "    night.falls()",
    "    angel.hold(my_hand)",
    "    fear.fade_away()",
    "    return you.stay()",
    "",
    "while angel.is_near():",
    "    love(angel)",
    "    angel.love(me)",
    "",
    'print("YOU ARE MY ANGEL")',
]

KEYWORDS = {"from", "import", "def", "return", "while", "True", "False", "None"}
TOKEN_RE = re.compile(
    r'("(?:[^"\\]|\\.)*")|(\b\d+\b)|([A-Za-z_][A-Za-z0-9_]*)|(\s+)|(.)'
)


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def text_width(draw, text, font):
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0]


def draw_code_line(draw, x, y, line):
    """Draw one syntax-highlighted Python line and return its pixel width."""
    cursor = x
    pos = 0
    for match in TOKEN_RE.finditer(line):
        token = match.group(0)
        start = match.start()
        # A name immediately followed by '(' is coloured as a function.
        following = line[match.end() : match.end() + 1]
        if match.group(1):
            color = GREEN
        elif match.group(2):
            color = ORANGE
        elif match.group(3):
            if token in KEYWORDS:
                color = PURPLE
            elif token[0].isupper():
                color = CYAN
            elif following == "(":
                color = BLUE
            elif start > 0 and line[start - 1] == ".":
                color = PINK
            else:
                color = TEXT
        elif match.group(4):
            color = TEXT
        else:
            color = (148, 163, 184)
        draw.text((cursor, y), token, font=F_CODE, fill=color)
        cursor += text_width(draw, token, F_CODE)
        pos = match.end()
    if pos < len(line):
        rest = line[pos:]
        draw.text((cursor, y), rest, font=F_CODE, fill=TEXT)
        cursor += text_width(draw, rest, F_CODE)
    return cursor - x


def heart_points(cx, cy, scale, pulse):
    pts = []
    for i in range(181):
        a = 2 * math.pi * i / 180
        x = 16 * math.sin(a) ** 3
        y = (
            13 * math.cos(a)
            - 5 * math.cos(2 * a)
            - 2 * math.cos(3 * a)
            - math.cos(4 * a)
        )
        pts.append((cx + x * scale * pulse, cy - y * scale * pulse))
    return pts


def _make_base_background():
    yy, xx = np.mgrid[0:H, 0:W]
    glow = np.exp(-((yy - 430) / 520) ** 2)
    side = np.exp(-((xx - 555) / 390) ** 2)
    arr = np.empty((H, W, 3), dtype=np.uint8)
    arr[:, :, 0] = np.clip(4 + 13 * glow + 18 * side * glow, 0, 255)
    arr[:, :, 1] = np.clip(6 + 8 * glow, 0, 255)
    arr[:, :, 2] = np.clip(12 + 24 * glow + 12 * side * glow, 0, 255)
    return Image.fromarray(arr, "RGB")


BASE_BG = _make_base_background()


def background(t):
    img = BASE_BG.copy()

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    # Slow dust / stars.
    for i in range(95):
        seed = i * 97.13
        x = (seed * 37) % W
        y = ((seed * 61) % H + t * (5 + i % 7)) % H
        alpha = int(28 + 55 * (0.5 + 0.5 * math.sin(t * 1.7 + i)))
        r = 1.2 if i % 5 else 2.2
        od.ellipse((x - r, y - r, x + r, y + r), fill=(180, 205, 255, alpha))

    # A faint beating heart behind the editor.
    beat_phase = (t * 76 / 60) % 1
    pulse = 1 + 0.055 * math.exp(-beat_phase * 7)
    pts = heart_points(548, 356, 7.4, pulse)
    for width, alpha in [(18, 24), (10, 38), (4, 92), (2, 150)]:
        od.line(pts + [pts[0]], fill=(244, 114, 182, alpha), width=width, joint="curve")
    overlay = overlay.filter(ImageFilter.GaussianBlur(0.7))
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"), (0, 0))
    return img


def draw_tabs(draw, active):
    tabs = [("angel.py", 126), ("love.py", 282), (">_ moncef.env", 424)]
    for i, (label, x) in enumerate(tabs):
        w = 142 if i < 2 else 178
        fill = (20, 28, 48) if i == active else (10, 14, 26)
        rounded(draw, (x, 58, x + w, 112), 10, fill, BORDER if i == active else None)
        dot = YELLOW if i < 2 else GREEN
        draw.ellipse((x + 14, 78, x + 24, 88), fill=dot)
        draw.text((x + 34, 72), label, font=F_TAB, fill=TEXT if i == active else MUTED)


def visible_lines(t):
    if t < 8.55:
        lines, start, active = SCENE_1, 0.55, 0
    else:
        lines, start, active = SCENE_2, 8.75, 1
    shown = []
    current = 0
    for i, line in enumerate(lines):
        line_start = start + i * 0.58
        if t < line_start:
            break
        chars = int(len(line) * clamp01((t - line_start) / 0.48))
        shown.append(line[:chars])
        current = i
    return shown, current, active


def watch_state(t):
    return [
        ("angel.near", "True" if t >= 5.15 else "False", t >= 5.15),
        ("heart.open", "True" if t >= 7.0 else "False", t >= 7.0),
        ("fear.level", "0" if t >= 12.35 else "18" if t >= 11.2 else "64" if t >= 10.05 else "100", t >= 12.35),
        ("love.endless", "True" if t >= 7.55 else "False", t >= 7.55),
    ]


def terminal_lines(t):
    events = [
        (0.9, "> importing heart..."),
        (3.8, "> track loaded: Angel"),
        (5.3, "> angel detected"),
        (7.7, "> love received"),
        (12.5, "> fear: 0"),
        (15.0, "> YOU ARE MY ANGEL"),
    ]
    return [line for when, line in events if t >= when][-4:]


def draw_frame(t):
    img = background(t)
    draw = ImageDraw.Draw(img, "RGBA")

    # Editor window.
    rounded(draw, (24, 42, 696, 1238), 24, WINDOW + (244,), BORDER, 2)
    draw.rectangle((25, 112, 695, 113), fill=BORDER)
    for i, color in enumerate([(248, 113, 113), (250, 204, 21), (74, 222, 128)]):
        x = 48 + i * 27
        draw.ellipse((x, 72, x + 15, 87), fill=color)

    shown, current, active = visible_lines(t)
    draw_tabs(draw, active)

    # Breadcrumb / run state.
    draw.text((52, 130), "moncef  /  angel-code  /  " + ("angel.py" if active == 0 else "love.py"),
              font=F_SMALL, fill=MUTED)
    pulse = 0.55 + 0.45 * math.sin(t * 5)
    draw.ellipse((610, 136, 622, 148), fill=(74, 222, 128, int(150 + 90 * pulse)))
    draw.text((630, 130), "RUN", font=F_SMALL_B, fill=GREEN)

    # Code.
    code_x, code_y, line_h = 104, 190, 43
    for i, line in enumerate(shown):
        y = code_y + i * line_h
        if i == current and t < 16.0:
            rounded(draw, (42, y - 5, 678, y + 35), 8, (30, 41, 72, 150))
        draw.text((58, y), str(i + 1).rjust(2), font=F_SMALL, fill=(91, 105, 136))
        width = draw_code_line(draw, code_x, y - 3, line)
        if i == current and t < 16.0 and int(t * 2.4) % 2 == 0:
            cx = code_x + width + 3
            draw.rectangle((cx, y - 1, cx + 3, y + 27), fill=TEXT)

    # WATCH panel.
    rounded(draw, (48, 796, 672, 952), 16, PANEL, BORDER, 1)
    draw.text((72, 814), "WATCH", font=F_SMALL_B, fill=CYAN)
    draw.text((532, 814), "angel.state", font=F_SMALL, fill=MUTED)
    for i, (name, value, good) in enumerate(watch_state(t)):
        x = 72 + (i % 2) * 302
        y = 852 + (i // 2) * 48
        draw.text((x, y), name, font=F_SMALL, fill=TEXT)
        draw.text((x + 168, y), "=", font=F_SMALL, fill=MUTED)
        draw.text((x + 194, y), value, font=F_SMALL_B, fill=GREEN if good else RED)

    # Terminal.
    rounded(draw, (48, 972, 672, 1136), 16, (5, 8, 15), BORDER, 1)
    draw.text((72, 990), "TERMINAL", font=F_SMALL_B, fill=MUTED)
    # Tiny deterministic waveform.
    for i in range(34):
        x = 430 + i * 6
        h = 5 + 15 * abs(math.sin(t * 7 + i * 0.72)) * (0.45 + 0.55 * abs(math.sin(i * 1.7)))
        draw.line((x, 1000 - h / 2, x, 1000 + h / 2), fill=(96, 165, 250, 190), width=3)
    for i, line in enumerate(terminal_lines(t)):
        color = PINK if "ANGEL" in line else GREEN if "love" in line else TEXT
        draw.text((72, 1028 + i * 27), line, font=F_SMALL, fill=color)

    # Status bar.
    draw.rectangle((25, 1164, 695, 1237), fill=(17, 24, 43))
    draw.text((52, 1184), "RUNNING", font=F_SMALL_B, fill=GREEN)
    draw.text((176, 1184), f"Ln {current + 1}", font=F_SMALL, fill=TEXT)
    heart_state = "HEART 1/1" if t >= 7.0 else "HEART 0/1"
    draw.text((286, 1184), heart_state, font=F_SMALL, fill=PINK)
    draw.text((500, 1184), "Python 3", font=F_SMALL, fill=CYAN)

    # End card.
    if t >= 16.05:
        alpha = int(255 * ease((t - 16.05) / 0.75))
        veil = Image.new("RGBA", (W, H), (2, 3, 7, alpha))
        img.paste(Image.alpha_composite(img.convert("RGBA"), veil).convert("RGB"), (0, 0))
        draw = ImageDraw.Draw(img, "RGBA")
        a = ease((t - 16.35) / 0.65)
        if a > 0:
            pts = heart_points(360, 500, 5.4, 1 + 0.04 * math.sin(t * 4))
            draw.line(pts + [pts[0]], fill=(244, 114, 182, int(255 * a)), width=5, joint="curve")
            title = ">_ moncef.py"
            draw.text(((W - text_width(draw, title, F_TITLE)) / 2, 610), title,
                      font=F_TITLE, fill=(226, 232, 245, int(255 * a)))
            sub = "Angel — coded in Python"
            draw.text(((W - text_width(draw, sub, F_SUB)) / 2, 680), sub,
                      font=F_SUB, fill=(148, 163, 184, int(255 * a)))

    return img


def main():
    make_audio()
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-",
        "-i", AUDIO_OUT,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
        "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", VIDEO_OUT,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    previews = {4.2: "preview-4.2.png", 10.8: "preview-10.8.png",
                15.2: "preview-15.2.png", 17.2: "preview-17.2.png"}
    try:
        for frame_no in range(int(DUR * FPS)):
            t = frame_no / FPS
            frame = draw_frame(t)
            for when, name in list(previews.items()):
                if abs(t - when) < 1 / FPS:
                    frame.save(os.path.join(HERE, name))
                    del previews[when]
            proc.stdin.write(frame.tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg failed")
    print("done:", VIDEO_OUT)
    print("audio:", AUDIO_OUT)


if __name__ == "__main__":
    main()
