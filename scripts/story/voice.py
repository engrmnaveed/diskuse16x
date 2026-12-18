"""Speak the story with a speech model in the Ollama already running on this Mac."""

import array
import hashlib
import json
from pathlib import Path
import re
import subprocess
import urllib.request
import wave

import story

MODEL = "phonon:31m-en"
RATE = 24_000
OLLAMA = "http://127.0.0.1:11434/v1/audio/speech"
ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / ".build" / "story"
FOLDER = BUILD / "voice"
QUIET = 260  # samples below this count as silence at a clip's ends


def clip(words, take=0):
    """The WAV for some words, spoken once and then kept. Another `take` is another reading."""
    name = hashlib.sha256(f"{MODEL}\n{words}\n{take}".encode()).hexdigest()[:20]
    path = FOLDER / f"{name}.wav"
    if not path.exists():
        FOLDER.mkdir(parents=True, exist_ok=True)
        body = json.dumps(dict(model=MODEL, input=words, voice="default", response_format="wav")).encode()
        request = urllib.request.Request(OLLAMA, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=90) as reply:
            data = reply.read()
        if data[:4] != b"RIFF":
            raise RuntimeError(f"{MODEL} gave no audio for: {words}")
        partial = path.with_suffix(".part")
        partial.write_bytes(data)
        partial.rename(path)
    return path


def samples(path):
    """A clip's samples, without the silence at its ends."""
    with wave.open(str(path)) as file:
        assert file.getparams()[:3] == (1, 2, RATE), path
        data = array.array("h", file.readframes(file.getnframes()))
    loud = [index for index in range(0, len(data), 24) if abs(data[index]) > QUIET]
    if not loud:
        raise RuntimeError(f"A silent clip: {path}")
    return data[max(0, loud[0] - RATE // 25) : loud[-1] + RATE // 8]


def takes():
    """The kept choice of take for each line, from takes.json."""
    path = Path(__file__).with_name("takes.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def line(words, chosen=None):
    chosen = takes() if chosen is None else chosen
    return clip(story.spoken(words), chosen.get(words, 0))


def normal(words):
    """Words as a listener would write them, to compare a script with a transcript."""
    words = words.lower().replace("’", "'")
    numbers = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "sixteen": "16",
               "seventeen": "17", "eighty": "80", "fourteen": "14", "nineteen": "19", "ninety nine": "99",
               "thirty one": "31", "2 14": "214", "2 19": "219", "2 31": "231"}
    words = re.sub(r"[^a-z0-9' ]", " ", words.replace("2:", "2 ").replace("-", " ").replace(",000", "000"))
    for name, digits in sorted(numbers.items(), key=lambda pair: -len(pair[0])):
        words = re.sub(rf"\b{name}\b", digits, words)
    return "".join(words.split())


def hear(paths):
    tool = BUILD / "transcribe"
    source = Path(__file__).with_name("transcribe.swift")
    if not tool.exists() or tool.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(["swiftc", "-parse-as-library", "-O", "-o", tool, source], check=True)
    output = subprocess.run([tool, *paths], check=True, capture_output=True, text=True).stdout
    return dict(line.split("\t", 1) for line in output.splitlines())


if __name__ == "__main__":
    lines = [entry["say"] for *_, entry in story.beats() if entry["say"]]
    paths = {words: str(line(words)) for words in lines}
    heard = hear(list(dict.fromkeys(paths.values())))
    seconds = sum(len(samples(path)) / RATE for path in paths.values())
    odd = 0
    for words in lines:
        result = heard.get(paths[words], "")
        if normal(result) != normal(story.spoken(words)):
            odd += 1
            print(f"script  {story.spoken(words)}\nheard   {result}\n")
    print(f"{len(lines)} lines, {seconds / 60:.1f} minutes of speech, {odd} to look at")
