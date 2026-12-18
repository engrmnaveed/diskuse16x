#!/usr/bin/env python3
"""Build the narrated CLI story on macOS: dist/story/diskuse16x-cli-story.mp4 and its YouTube files.

    .build/promo-venv/bin/python scripts/story/build.py              the whole video
    .build/promo-venv/bin/python scripts/story/build.py --sheet      one picture of every line, to check
    .build/promo-venv/bin/python scripts/story/build.py --still 75   single frames, at seconds

It's made once and kept, not rebuilt for each release. docs/promo.md says how.
"""

import argparse
import array
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import wave

import story
import voice

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BUILD = ROOT / ".build" / "story"
OUTPUT = ROOT / "dist" / "story"
NAME = "diskuse16x-cli-story"
FPS = 30
FFMPEG = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
ASSETS = dict(
    fonts=[str(HERE / "fonts" / name) for name in ("SpaceGrotesk.ttf", "InterVariable.ttf", "JetBrainsMono.ttf")],
    images=dict(icon=str(BUILD / "icon.png"), report=str(BUILD / "report.png")),
)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
COMMAND, OUTPUT_INK = 0xF4FAFD, 0xD9E6EE


def row_text(row):
    line = ""
    for span in row:
        line = line.ljust(span["c"]) + span["t"]
    return line


def span(column, text, color, bold=False):
    return dict(c=column, t=text, f=color, b=None, w=bold)


class Window:
    """A terminal's contents over one scene."""

    def __init__(self, scene, screens, start):
        self.screens, self.rows, self.cols = screens, scene["rows"], scene["cols"]
        self.title = scene["title"]
        self.buffer = []
        self.prompt = "$"
        self.views, self.marks, self.keys = [], [], []
        self.clicks = []
        first = next((action for entry in scene["beats"] for action in entry["actions"] if action["do"] in ("cmd", "full")), None)
        if first and first["do"] == "cmd":
            self.prompt = first["prompt"]
            self.view(start - 1, [], type_row=0, command="")

    def view(self, time, rows, type_row=None, command=None, begin=None, end=None, reveal=None):
        if self.views:
            self.views[-1]["t1"] = time
        self.views.append(dict(t0=time, t1=1e9, rows=rows, typeRow=type_row, command=command, prompt=self.prompt,
                               typeFrom=begin, typeTo=end, reveal=reveal))

    def command(self, action, time):
        output = action["out"]
        if isinstance(output, str):
            output = self.screens[output]
        elif output is not None:
            output = [[span(0, line, OUTPUT_INK)] if line.strip() else [] for line in output]
        output = self.wrap(output)
        if action["clear"]:
            self.buffer = []
        # Scroll when the command, its output and the next prompt don't fit.
        over = len(self.buffer) + 1 + len(output or []) + (2 if output is not None else 0) - self.rows
        if over > 0:
            self.buffer = self.buffer[over:]
        self.prompt = action["prompt"]
        typed = time + len(action["text"]) / action["rate"]
        row = len(self.buffer)
        self.view(time, list(self.buffer), type_row=row, command=action["text"], begin=time, end=typed)
        self.clicks += [time + index / action["rate"] for index, letter in enumerate(action["text"]) if letter != " "]
        if output is None:
            return
        line = [span(0, self.prompt, story.MINT, True), span(len(self.prompt) + 1, action["text"], COMMAND, True)]
        self.buffer = [*self.buffer, line, *output]
        self.clicks.append(typed + 0.1)
        self.view(typed + action["wait"], [*self.buffer, []], type_row=min(len(self.buffer) + 1, self.rows - 1), command="",
                  reveal=row + 1)
        self.buffer.append([])

    def wrap(self, rows):
        """Break plain lines that are wider than the window, as a terminal does."""
        if rows is None:
            return None
        result = []
        for row in rows:
            if len(row) == 1 and len(row[0]["t"]) > self.cols:
                words = row[0]["t"]
                result += [[{**row[0], "t": words[at : at + self.cols]}] for at in range(0, len(words), self.cols)]
            else:
                result.append(row)
        return result

    def find(self, text, to, nth, time):
        view = next(view for view in reversed(self.views) if view["t0"] <= time + 1e-6)
        seen = 0
        for index, row in enumerate(view["rows"]):
            line = row_text(row)
            column = line.find(text)
            if column >= 0:
                if seen == nth:
                    end = column + len(text)
                    if to is not None:
                        end = line.find(to, column) + len(to)
                        if end < len(to):
                            continue
                    return column, index, end - column
                seen += 1
        shown = "\n".join(row_text(row) for row in view["rows"])
        raise RuntimeError(f"No “{text}”{f' to “{to}”' if to else ''} on screen at {time:.1f} s:\n{shown}")

    def settle(self, time):
        """A moment when the newest view is showing, for what points at it."""
        return max(time, self.views[-1]["t0"] + 0.12)

    def spec(self):
        return dict(title=self.title, cols=self.cols, rows=self.rows, views=self.views, marks=self.marks,
                    keys=self.keys)


def build_timeline(screens):
    """Lay every beat out on the clock, as long as its spoken line."""
    chosen = voice.takes()
    time, scenes, chapters, starts = 0.5, [], [], []
    clips, captions, clicks, moments = [], [], [], []
    for number, (chapter, entries) in enumerate(story.CHAPTERS):
        chapters.append(chapter)
        for index, entry in enumerate(entries):
            begin = time
            if index == 0:
                starts.append(0.0 if number == 0 else begin)
            time += 0.75 if index == 0 else 0.45
            window = Window(entry, screens, begin) if entry["kind"] == "term" else None
            heads, items = [], []
            for beat in entry["beats"]:
                start, length = time, 0.0
                if beat["say"]:
                    path = voice.line(beat["say"], chosen)
                    data = voice.samples(path)
                    length = len(data) / voice.RATE
                    clips.append((start, data))
                    captions.append((start, start + length, beat["say"]))
                stop = start + length + beat["pause"]

                def moment(value, start=start, length=length):
                    return start + (float(value) * length if isinstance(value, story.P) else value)

                actions = sorted(beat["actions"], key=lambda action: moment(action["at"]))
                for action in actions:
                    at, do = moment(action["at"]), action["do"]
                    if do == "head":
                        if heads:
                            heads[-1]["t1"] = at
                        heads.append(dict(t0=at, t1=1e9, text=action["text"]))
                    elif do == "cmd":
                        window.command(action, at)
                    elif do == "full":
                        window.view(at, screens[action["screen"]])
                    elif do == "key":
                        window.keys.append(dict(t=at, label=action["label"]))
                        window.clicks.append(at)
                        if action["screen"]:
                            window.view(at + 0.2, screens[action["screen"]])
                    elif do == "mark":
                        at = window.settle(at)
                        column, row, width = window.find(action["find"], action["to"], action["nth"], at)
                        until = moment(action["until"]) if action["until"] is not None else None
                        for mark in window.marks:
                            mark["t1"] = min(mark["t1"], max(at - 0.1, mark["t0"]))
                        window.marks.append(dict(t0=at, t1=until or 1e9, beat=stop, c=column, r=row, w=width + action["pad"],
                                                 h=action["rows"], label=action["label"], color=action["color"]))
                    elif do == "item":
                        fields = {key: value for key, value in action.items()
                                  if key not in ("do", "at", "until") and value is not None}
                        items.append(dict(t0=at, t1=moment(action["until"]) if action["until"] is not None else 1e9, **fields))
                moments.append((start, start + max(length * 0.9, length + beat["pause"] - 0.3), beat["say"] or "(quiet)"))
                time = stop
            for head in heads:
                head["t1"] = min(head["t1"], time + 1)
            for item in items:
                item["t1"] = min(item["t1"], time + 1)
            if window:
                changes = [view["t0"] for view in window.views]
                for mark in window.marks:
                    # A frame goes with its line, and never outlives the rows it's drawn around.
                    later = [change for change in changes if change > mark["t0"] + 0.01]
                    mark["t1"] = min([mark["t1"], mark.pop("beat") - 0.12, *[change - 0.2 for change in later]])
                window.marks = [mark for mark in window.marks if mark["t1"] > mark["t0"]]
                for view in window.views:
                    view["t1"] = min(view["t1"], time + 1)
                clicks += window.clicks
            scenes.append(dict(t0=begin, t1=time, chapter=number, heads=heads, items=items,
                               window=window.spec() if window else None))
    duration = time + 0.4
    scenes[-1]["t1"] = duration
    timeline = dict(
        fps=FPS, duration=duration, scenes=scenes, chapters=chapters, chapterStarts=starts,
        **ASSETS,
    )
    return timeline, clips, captions, clicks, moments


# Sound --------------------------------------------------------------------------------------

def write_wave(path, data):
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, voice.RATE, 0, "NONE", "not compressed"))
        output.writeframes(data.tobytes())


def click_sound(seed):
    """One quiet key press: a short burst of noise over a low knock."""
    state, sound = seed * 7919 + 13, array.array("h")
    for index in range(round(voice.RATE * 0.028)):
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        noise = (state / 0x3FFFFFFF - 1) * math.exp(-index / 70)
        knock = math.sin(index * math.tau * (190 + seed * 9) / voice.RATE) * math.exp(-index / 190)
        sound.append(round(3400 * (0.5 * noise + 0.6 * knock)))
    return sound


def pad_loop():
    """A slow, quiet pad of original synthesized chords, 48 seconds long, that loops."""
    rate, bar = voice.RATE, 8.0
    chords = [(45, 52, 60, 64), (41, 53, 57, 64), (48, 55, 59, 64), (43, 50, 59, 62), (45, 52, 60, 67), (50, 57, 60, 65)]
    total = round(rate * bar * len(chords))
    mix = array.array("f", bytes(4 * total))
    for number, chord in enumerate(chords):
        start, length = round(number * bar * rate), round((bar + 2.5) * rate)
        for part, note in enumerate(chord):
            pitch = 440 * 2 ** ((note - 69) / 12)
            for detune, level in ((0.9985, 0.5), (1.0015, 0.5), (2.0, 0.10)):
                step = math.tau * pitch * detune / rate
                volume = (0.085 if part == 0 else 0.05) * level
                for offset in range(length):
                    moment = offset / rate
                    envelope = min(1.0, moment / 2.4) * min(1.0, (bar + 2.5 - moment) / 2.6)
                    mix[(start + offset) % total] += volume * envelope * math.sin(offset * step)
    return array.array("h", (round(32767 * max(-1.0, min(1.0, value))) for value in mix))


def build_sound(clips, clicks, duration):
    total = round(duration * voice.RATE)
    speech = array.array("h", bytes(2 * total))
    for start, data in clips:
        first = round(start * voice.RATE)
        speech[first : first + len(data)] = data
    write_wave(BUILD / "speech.wav", speech)
    sounds = [click_sound(seed) for seed in range(5)]
    keys = array.array("h", bytes(2 * total))
    for number, start in enumerate(sorted(clicks)):
        sound = sounds[(number * 7 + number // 3) % 5]
        first = round(start * voice.RATE)
        keys[first : first + len(sound)] = sound
    write_wave(BUILD / "keys.wav", keys)
    pad = BUILD / "pad.wav"
    if not pad.exists():
        write_wave(pad, pad_loop())
    # The voice leads: it's leveled, and the pad dips while it speaks.
    filters = (
        "[0:a]aresample=48000,highpass=f=70,equalizer=f=230:t=q:w=1.1:g=-1.5,equalizer=f=4200:t=q:w=1.2:g=1.5,"
        "acompressor=threshold=-20dB:ratio=2.6:attack=8:release=160:makeup=2.5dB,asplit=2[voice][side];"
        "[1:a]aresample=48000,volume=0.34[keys];"
        f"[2:a]aresample=48000,volume=0.62,lowpass=f=2600,afade=t=in:d=3,afade=t=out:st={duration - 4:.2f}:d=4[pad];"
        "[pad][side]sidechaincompress=threshold=0.02:ratio=5:attack=60:release=700[bed];"
        "[voice][keys][bed]amix=inputs=3:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000,"
        "aformat=channel_layouts=stereo[out]"
    )
    subprocess.run([*FFMPEG, "-i", BUILD / "speech.wav", "-i", BUILD / "keys.wav", "-stream_loop", "-1", "-i", pad,
                    "-filter_complex", filters, "-map", "[out]", "-t", f"{duration:.3f}", "-c:a", "pcm_s16le",
                    BUILD / "sound.wav"], check=True)


# Pictures -----------------------------------------------------------------------------------

def renderer():
    tool, source = BUILD / "render", HERE / "render.swift"
    if not tool.exists() or tool.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(["swiftc", "-O", "-swift-version", "5", "-o", tool, source], check=True)
    return tool


def render_video(timeline, jobs):
    frames = round(timeline["duration"] * FPS)
    tool, path = renderer(), BUILD / "timeline.json"
    parts = BUILD / "parts"
    shutil.rmtree(parts, ignore_errors=True)
    parts.mkdir()
    # Pieces are whole numbers of seconds, so each starts on a key frame that joins cleanly.
    size = math.ceil(frames / jobs / FPS) * FPS
    running = []
    for number, first in enumerate(range(0, frames, size)):
        draw = subprocess.Popen([tool, path, str(first), str(min(frames, first + size))], stdout=subprocess.PIPE)
        encode = subprocess.Popen(
            [*[part for part in FFMPEG if part != "-nostdin"], "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "1920x1080",
             "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
             "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-g", "60", "-threads", "3", "-colorspace", "bt709",
             "-color_primaries", "bt709", "-color_trc", "bt709", parts / f"{number:02}.mp4"], stdin=draw.stdout)
        draw.stdout.close()
        running.append((draw, encode))
    for draw, encode in running:
        if draw.wait() or encode.wait():
            raise RuntimeError("Drawing the frames failed.")
    listing = parts / "list.txt"
    listing.write_text("".join(f"file '{piece}'\n" for piece in sorted(parts.glob("*.mp4"))), encoding="utf-8")
    destination = OUTPUT / f"{NAME}.mp4"
    subprocess.run([*FFMPEG, "-f", "concat", "-safe", "0", "-i", listing, "-i", BUILD / "sound.wav", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", destination], check=True)
    return destination


def stills(timeline, seconds, folder):
    folder.mkdir(parents=True, exist_ok=True)
    arguments, paths = [], []
    for moment in seconds:
        path = folder / f"{moment:07.2f}.png"
        arguments += [str(round(moment * FPS)), str(path)]
        paths.append(path)
    subprocess.run([renderer(), BUILD / "timeline.json", "--still", *arguments], check=True)
    return paths


def sheet(timeline, moments):
    """Pages of small frames, one near the end of each spoken line."""
    folder = BUILD / "sheet"
    shutil.rmtree(folder, ignore_errors=True)
    paths = stills(timeline, [end for _, end, _ in moments], folder)
    pages = []
    for page in range(0, len(paths), 12):
        listing = folder / "list.txt"
        listing.write_text("".join(f"file '{path}'\nduration 1\n" for path in paths[page : page + 12]), encoding="utf-8")
        output = BUILD / f"sheet-{page // 12 + 1:02}.png"
        subprocess.run([*FFMPEG, "-f", "concat", "-safe", "0", "-i", listing, "-vf", "scale=960:-1,tile=3x4:padding=10:color=0x444444",
                        "-frames:v", "1", output], check=True)
        pages.append(output)
    return pages


# YouTube ------------------------------------------------------------------------------------

def stamp(seconds, comma=False):
    whole = int(seconds)
    if comma:
        return f"{whole // 3600:02}:{whole // 60 % 60:02}:{whole % 60:02},{round((seconds - whole) * 1000) % 1000:03}"
    return f"{whole // 60}:{whole % 60:02}"


def split_caption(words):
    """Whole sentences where they fit, and longer ones in even pieces, of at most 76 letters or so."""
    pieces = []
    for sentence in re.split(r"(?<=[.?!]) ", words):
        if pieces and len(pieces[-1]) + len(sentence) < 76:
            pieces[-1] += " " + sentence
            continue
        count = math.ceil(len(sentence) / 76)
        parts = [""] * count
        for word in sentence.split():
            place = min(count - 1, int((len(" ".join(parts).strip()) + len(word) / 2) * count / len(sentence)))
            parts[place] = f"{parts[place]} {word}".strip()
        pieces += parts
    return pieces


def cues(captions):
    """Captions of at most two lines, timed by their share of the spoken line."""
    result = []
    for start, end, words in captions:
        pieces, at = split_caption(words), start
        total = sum(map(len, pieces))
        for piece in pieces:
            until = at + (end - start) * len(piece) / total
            # Two lines of about the same length.
            breaks = [index for index, letter in enumerate(piece) if letter == " "] if len(piece) > 42 else []
            middle = min(breaks, key=lambda index: abs(index - len(piece) / 2), default=None)
            result.append((at, until, piece if middle is None else piece[:middle] + "\n" + piece[middle + 1 :]))
            at = until
    return result


def thumbnail():
    """The picture YouTube shows for the video, 1280 x 720."""
    def words(text, x, y, size, color, font="head", weight=700, align="left"):
        return dict(type="text", t0=-9, t1=99, text=text, x=x, y=y, size=size, color=color, font=font, weight=weight, align=align)

    items = [
        words("2:14 a.m.", 110, 330, 220, 0xF4FAFD),
        words("The disk is full.", 116, 500, 116, 0xF4FAFD),
        words("Of what?", 116, 640, 116, story.MINT),
        dict(type="rect", t0=-9, t1=99, x=110, y=760, w=1700, h=170, fill=0x2A1518, stroke=story.RED, r=26, lw=5),
        words("checkout-debug.log", 165, 874, 78, 0xF4FAFD, "mono"),
        words("38.2 GB", 1755, 874, 84, story.RED, "mono", align="right"),
        dict(type="image", t0=-9, t1=99, name="icon", x=1420, y=150, w=390, h=390),
        words("du16x", 1615, 655, 104, story.MINT, "mono", align="center"),
    ]
    path, large = BUILD / "thumbnail.json", BUILD / "thumbnail.png"
    path.write_text(json.dumps(dict(
        fps=FPS, duration=10, plain=True, chapters=[""], chapterStarts=[0], **ASSETS,
        scenes=[dict(t0=-9, t1=99, chapter=0, heads=[], items=items)])), encoding="utf-8")
    subprocess.run([renderer(), path, "--still", "0", large], check=True)
    subprocess.run([*FFMPEG, "-i", large, "-vf", "scale=1280:720:flags=lanczos", "-frames:v", "1", OUTPUT / f"{NAME}-thumbnail.png"],
                   check=True)


def write_texts(timeline, captions):
    (OUTPUT / f"{NAME}.srt").write_text("\n".join(
        f"{number}\n{stamp(start, True)} --> {stamp(end, True)}\n{words}\n"
        for number, (start, end, words) in enumerate(cues(captions), 1)), encoding="utf-8")
    chapters = "\n".join(f"{stamp(start)} {name}" for start, name in zip(timeline["chapterStarts"], timeline["chapters"]))
    description = (HERE / "description.txt").read_text(encoding="utf-8")
    (OUTPUT / f"{NAME}-youtube.txt").write_text(
        description.replace("{chapters}", chapters).replace("{length}", stamp(timeline["duration"])), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--still", metavar="SECONDS", help="draw single frames, at seconds such as 12,60.5")
    parser.add_argument("--sheet", action="store_true", help="draw a frame for every spoken line")
    parser.add_argument("--fresh", action="store_true", help="record the CLI's screens again first")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 4))
    args = parser.parse_args()
    BUILD.mkdir(parents=True, exist_ok=True)
    if args.fresh or not (BUILD / "screens.json").exists():
        subprocess.run([sys.executable, HERE / "capture.py"], check=True)
        (BUILD / "report.png").unlink(missing_ok=True)
    if not (BUILD / "report.png").exists():
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        f"--user-data-dir={BUILD / 'chrome'}", "--force-device-scale-factor=2", "--window-size=1300,1500",
                        f"--screenshot={BUILD / 'report.png'}", (BUILD / "report.html").as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not (BUILD / "icon.png").exists():
        subprocess.run(["sips", "-s", "format", "png", "-Z", "1024", ROOT / "Branding" / "AppIcon.icns", "--out",
                        BUILD / "icon.png"], check=True, stdout=subprocess.DEVNULL)
    screens = json.loads((BUILD / "screens.json").read_text(encoding="utf-8"))
    timeline, clips, captions, clicks, moments = build_timeline(screens)
    (BUILD / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    print(f"{stamp(timeline['duration'])}, {len(clips)} lines, {len(timeline['scenes'])} scenes")
    if args.still:
        for path in stills(timeline, [float(value) for value in args.still.split(",")], BUILD / "stills"):
            print(path)
        return
    if args.sheet:
        for path in sheet(timeline, moments):
            print(path)
        return
    OUTPUT.mkdir(parents=True, exist_ok=True)
    thumbnail()
    write_texts(timeline, captions)
    build_sound(clips, clicks, timeline["duration"])
    print(render_video(timeline, args.jobs))


if __name__ == "__main__":
    main()
