#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow"]
# ///
"""Run a command in a terminal and save what it prints as a GIF (Linux and macOS).

    uv run terminal_gif.py "bash demo.sh" proof.gif [--cols 110] [--rows N] [--font mono.ttf]

Lines starting with `#` (comment), `$` (command) and `->` (conclusion) get their own colours.
Longer lines wrap at --cols; --rows defaults to the full output. Also writes <name>-last.png,
the final frame, to check before uploading. For plain line-by-line output, not full-screen programs.
"""
import argparse
import codecs
import fcntl
import os
import pty
import re
import shutil
import struct
import subprocess
import sys
import termios
import time

from PIL import Image, ImageDraw, ImageFont

FONTS = [
    "/System/Library/Fonts/Menlo.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf",
    "/usr/share/fonts/noto/NotoSansMono-Regular.ttf",
]
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[()][A-Z0-9]|\x1b[=>]")
CELL_H, PAD, SIZE = 20, 14, 15
BG, FG = (24, 26, 31), (222, 222, 222)
COMMENT, COMMAND, RESULT = (130, 200, 130), (120, 180, 240), (240, 200, 110)
MIN_FRAME_S, HOLD_LAST_MS = 0.05, 5000


def record(command, cols):
    """Run the command in a pseudo-terminal; return its exit code and [(seconds, text so far)]."""
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 50, cols, 0, 0))
        os.execvp("sh", ["sh", "-c", command])
    decoder = codecs.getincrementaldecoder("utf-8")("replace")
    start, text, shots = time.monotonic(), "", []
    while True:
        try:
            chunk = os.read(fd, 65536)
        except OSError:  # Linux reports the closed terminal as an error
            break
        if not chunk:
            break
        text += decoder.decode(chunk)
        now = time.monotonic() - start
        if shots and now - shots[-1][0] < MIN_FRAME_S:
            shots[-1] = (shots[-1][0], text)
        else:
            shots.append((now, text))
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), shots


def layout(text, cols):
    """Return [(line, colour)], wrapped at cols; a wrapped line keeps its colour."""
    rows = []
    for line in ANSI.sub("", text).replace("\r\n", "\n").rstrip("\n").split("\n"):
        line = line.rstrip("\r").rsplit("\r", 1)[-1].expandtabs(8)  # \r: progress bars redraw the line
        head = line.lstrip()
        colour = (COMMENT if head.startswith("#") else COMMAND if head.startswith("$")
                  else RESULT if head.startswith("->") else FG)
        rows += [(line[i:i + cols], colour) for i in range(0, max(len(line), 1), cols)]
    return rows


def find_font(path):
    candidates = [path] if path else list(FONTS)
    if not path and shutil.which("fc-match"):
        candidates.append(subprocess.run(["fc-match", "-f", "%{file}", "monospace"],
                                         capture_output=True, text=True).stdout)
    for candidate in candidates:
        if os.path.isfile(candidate):
            return ImageFont.truetype(candidate, SIZE)
    sys.exit("no monospace font found; pass one with --font")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command")
    parser.add_argument("gif")
    parser.add_argument("--cols", type=int, default=110)
    parser.add_argument("--rows", type=int)
    parser.add_argument("--font")
    args = parser.parse_args()
    if not args.gif.endswith(".gif"):
        parser.error("the output file must end in .gif")
    font = find_font(args.font)

    code, shots = record(args.command, args.cols)
    if not shots:
        sys.exit(f"the command printed nothing (exit code {code})")
    screens = [layout(text, args.cols) for _, text in shots]
    rows = args.rows or max(map(len, screens))
    cell_w = font.getlength("M")
    width = round(max(len(line) for screen in screens for line, _ in screen) * cell_w) + 2 * PAD
    height = rows * CELL_H + 2 * PAD

    frames = []
    for screen in screens:
        image = Image.new("RGB", (width, height), BG)
        draw = ImageDraw.Draw(image)
        for i, (line, colour) in enumerate(screen[-rows:]):
            draw.text((PAD, PAD + i * CELL_H), line, font=font, fill=colour)
        frames.append(image)
    times = [seconds for seconds, _ in shots]
    durations = [round((b - a) * 1000) for a, b in zip(times, times[1:])] + [HOLD_LAST_MS]
    frames[0].save(args.gif, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    last = args.gif[:-4] + "-last.png"
    frames[-1].save(last)
    print(f"{args.gif}: {len(frames)} frames, {sum(durations) / 1000:.0f} s, {width}x{height}; last frame: {last}")
    if code:
        print(f"warning: the command ended with exit code {code}", file=sys.stderr)


if __name__ == "__main__":
    main()
