"""Every terminal screen in the CLI story, recorded from the real Basic and Pro CLI."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import time

import computers
from tui_terminal import Terminal

import pyte

COLUMNS, ROWS = 100, 21
DOWN, UP, ENTER, ESCAPE, BACKSPACE = b"\x1b[B", b"\x1b[A", b"\r", b"\x1b", b"\x7f"

# A dark terminal theme in the project's colors.
TEXT, DIM, PROMPT, GROUND = 0xD9E6EE, 0x7F95A3, 0x4DF2CF, 0x0B1620
ANSI = {"black": "000000", "red": "cd0000", "green": "00cd00", "brown": "cdcd00", "yellow": "cdcd00",
        "blue": "0000ee", "magenta": "cd00cd", "cyan": "00cdcd", "white": "e5e5e5"}
INK = {"000000": GROUND, "cd0000": 0xFF7B72, "00cd00": 0x7EE787, "cdcd00": 0xF2CC60, "0000ee": 0x79C0FF,
       "cd00cd": 0xD2A8FF, "00cdcd": 0x4DF2CF, "e5e5e5": TEXT, "ffffff": 0xFFFFFF, "7f7f7f": DIM}


def _color(value, default):
    if value == "default":
        return default
    value = ANSI.get(value.removeprefix("bright"), value.removeprefix("bright"))
    if value in INK:
        return INK[value]
    try:
        return int(value, 16)
    except ValueError:
        return default


def _style(cell):
    fg, bg = _color(cell.fg, TEXT), _color(cell.bg, None)
    if cell.reverse:
        fg, bg = (GROUND if bg is None else bg), fg
    return fg, bg, cell.bold


def _spans(cells):
    spans, column = [], 0
    while column < len(cells):
        style, end = cells[column][1], column
        while end < len(cells) and cells[end][1] == style:
            end += 1
        text = "".join(character for character, _ in cells[column:end])
        if text.strip() or style[1] is not None:
            spans.append(dict(c=column, t=text.rstrip() if style[1] is None else text, f=style[0], b=style[1],
                              w=style[2]))
        column = end
    return spans


def _shorten(cells, root):
    """Show the temporary folder as ~, keeping a box's right border in place."""
    plain = (TEXT, None, False)
    while root:
        text = "".join(character for character, _ in cells)
        start = text.find(root)
        if start < 0:
            break
        style = cells[start][1]
        cells = cells[:start] + [("~", style)] + cells[start + len(root):]
        end = next((index for index in range(start + 1, len(cells)) if cells[index][0] == "│"), len(cells))
        cells = (cells[:end] + [(" ", plain)] * (len(root) - 1) + cells[end:])[:COLUMNS]
    return cells


def snapshot(screen, root):
    rows = []
    for index in range(screen.lines):
        row = screen.buffer[index]
        cells = [(row[column].data or " ", _style(row[column])) for column in range(screen.columns)]
        rows.append(_spans(_shorten(cells, root)))
    return rows


def lines(text, root=None):
    """Plain output as terminal rows."""
    if isinstance(text, str):
        text = text.rstrip("\n").split("\n")
    rows = []
    for line in text:
        line = (line.replace(str(root), "~") if root else line).expandtabs(8)
        rows.append([dict(c=0, t=line, f=TEXT, b=None, w=False)] if line.strip() else [])
    return rows


def run(command, *, cwd=None, env=None, codes=(0,)):
    result = subprocess.run([str(part) for part in command], cwd=cwd, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode not in codes:
        raise RuntimeError(f"{command} ended with {result.returncode}:\n{result.stdout}")
    return result.stdout


class Explorer:
    """One explorer session in a pseudo-terminal, keeping named screens."""

    def __init__(self, command, screens, root=None, *, stdin=None, env=None):
        self.screen = pyte.Screen(COLUMNS, ROWS)
        self.stream = pyte.ByteStream(self.screen)
        self.root, self.screens = root, screens
        environment = (env or os.environ).copy()
        environment.pop("NO_COLOR", None)
        self.terminal = Terminal([str(part) for part in command], columns=COLUMNS, rows=ROWS, env=environment,
                                 stdin=stdin)

    def __enter__(self):
        return self

    def __exit__(self, *details):
        self.terminal.__exit__(*details)

    def visible(self):
        text = "\n".join(self.screen.display)
        return text.replace(self.root, "~") if self.root else text

    def wait(self, *markers, absent=(), timeout=30):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            chunk = self.terminal.read(0.1)
            if chunk:
                self.stream.feed(chunk)
                continue
            if self.terminal.process.poll() is not None:
                break
            visible = self.visible()
            if all(marker in visible for marker in markers) and not any(marker in visible for marker in absent):
                return
        raise RuntimeError(f"Expected {markers!r} in the explorer. Visible:\n{self.visible()}")

    def press(self, keys, *markers, absent=(), keep=None):
        self.terminal.send(keys)
        self.wait(*markers, absent=absent)
        if keep:
            self.keep(keep)

    def select(self, name, limit=20):
        """Move down until the selection is on `name`."""
        for _ in range(limit):
            if any("Selected" in line and name in line for line in self.visible().split("\n")):
                return
            self.terminal.send(DOWN)
            self.wait("Selected")
            time.sleep(0.1)
        raise RuntimeError(f"Couldn't select {name}. Visible:\n{self.visible()}")

    def keep(self, name):
        self.screens[name] = snapshot(self.screen, self.root)

    def quit(self):
        self.terminal.send(b"q")
        self.terminal.finish(0)


def laptop(basic, pro, home, baseline, work, screens):
    root = str(home)
    with Explorer([basic, home], screens, root) as tui:
        tui.wait("Scan complete", "Documents")
        tui.keep("l-folders")
        tui.press(DOWN, "Selected  ~/Downloads", keep="l-down")
        tui.press(ENTER, "Installer.dmg", keep="l-open")
        tui.press(ENTER, "File details", keep="l-file")
        tui.press(ESCAPE, "Installer.dmg", absent=("File details",))
        tui.press(BACKSPACE, "Selected  ~/Downloads", "Movies", keep="l-back")
        tui.press(b"s", "by items", keep="l-items")
        tui.press(b"s", "by name")
        tui.press(b"s", absent=("by name", "by items"))
        tui.press(b"a", "Apparent", "64.0", keep="l-apparent")
        tui.press(b"a", "Allocated")
        tui.press(b"/", "Enter apply")
        for key in b"wedding":
            tui.press(bytes([key]), "/ ")
        tui.press(ESCAPE, "Movies", absent=("Enter apply",))
        tui.press(b"f", "Largest files", keep="l-largest")
        tui.press(b"/", "Enter apply")
        tui.press(b"wedding", "/ wedding")
        tui.press(ENTER, "Filter wedding", keep="l-filter")
        tui.press(ESCAPE, "Installer.dmg", absent=("Filter wedding",))
        tui.select("Installer.dmg")
        tui.press(b" ", "1 marked", keep="l-mark1")
        tui.select("project-backup.zip")
        tui.press(b" ", "2 marked", keep="l-mark2")
        # Ask to move them, then answer n, so nothing on this Mac goes to the Trash.
        tui.press(b"d", "Trash? y/N", keep="l-confirm")
        tui.press(b"n", "Nothing was moved.", keep="l-nothing")
        tui.quit()

    with Explorer([basic, home], screens, root) as tui:
        tui.wait("Scan complete", "Documents")
        tui.press(DOWN, "Selected  ~/Downloads")
        tui.press(ENTER, "Installer.dmg")
        added = computers.guide.add_rescan_file(home)
        try:
            tui.press(b"r", "Rescanned", keep="l-rescan")
        finally:
            added.unlink()
        tui.quit()

    with Explorer([basic, "--read-only", home], screens, root) as tui:
        tui.wait("Scan complete", "Documents")
        tui.press(b"d", "read-only", keep="l-readonly")
        tui.quit()

    with Explorer([pro, home], screens, root) as tui:
        tui.wait("Scan complete", "Modified", "Documents")
        tui.keep("p-folders")
        tui.press(b"u", "suggestions", "Rust buil", keep="p-cleanup")
        tui.press(ESCAPE, "Movies", absent=("suggestions",))
        tui.press(b"D", "Press Enter to compare", keep="p-dupes-start")
        tui.press(ENTER, "groups", "brochure.pdf", keep="p-dupes")
        tui.press(ESCAPE, "Movies", absent=("groups",))
        tui.press(b"m", "┌", keep="p-treemap")
        tui.press(b"m", "Allocated ↓")
        tui.press(b"t", "File types", ".heic", keep="p-types")
        tui.quit()

    def text(name, command, codes=(0,), env=None):
        screens[name] = lines(run(command, cwd=work, env=env, codes=codes), root)

    text("r-scan", [basic, "scan", home])
    text("r-top", [basic, "scan", home, "--top", "5"])
    text("r-exclude", [basic, "scan", home, "--exclude", "node_modules", "--exclude", "*.mov"])
    text("r-json", [basic, "scan", home, "--top", "1", "--json"])
    text("r-old", [pro, "scan", home, "--older-than", "180"])
    text("r-cleanup", [pro, "scan", home, "--cleanup"])
    text("r-budget", [pro, "diff", "last-week.json", home, "--budget", "200M"], codes=(3,))
    state = os.environ | {"XDG_STATE_HOME": str(work / "state")}
    # The history goes to a temporary folder here, and is shown where it goes by default.
    saved = run([pro, "history", "save", home], env=state).replace(str(work / "state"), "~/.local/state")
    screens["r-history-save"] = lines(saved, root)
    # A week passes: the kept scan becomes the one from before the folder grew.
    kept = next((work / "state" / "diskuse16x" / "history").glob("*-Home.json"))
    shutil.copyfile(baseline, kept)
    index = kept.parent / "index.jsonl"
    entry = json.loads(index.read_text(encoding="utf-8"))
    entry["savedAt"] -= 7 * 86_400
    index.write_text(json.dumps(entry, separators=(",", ":")) + "\n", encoding="utf-8")
    text("r-diff", [pro, "history", "diff", home], env=state)
    run([pro, "scan", home, "--html", work / "report.html"])
    page = (work / "report.html").read_text(encoding="utf-8")
    (work / "report.html").write_text(page.replace(root, "/Users/you"), encoding="utf-8")

    # A folder the scan isn't allowed to read, for the honest-totals scene.
    locked = home / "Documents" / "Payroll"
    locked.mkdir()
    (locked / "salaries.xlsx").write_bytes(os.urandom(400_000))
    locked.chmod(0)
    try:
        text("r-partial", [basic, "scan", home / "Documents"], codes=(2,))
    finally:
        locked.chmod(0o755)
        (locked / "salaries.xlsx").unlink()
        locked.rmdir()


def on_server(*command, tty=False):
    return ["docker", "exec", *(["-it", "-e", "TERM=xterm-256color"] if tty else []), computers.CONTAINER, *command]


def server(basic, work, screens):
    def text(name, command, codes=(0,)):
        screens[name] = lines(run(on_server("sh", "-c", command), codes=codes))

    # What people do without it: the same folders, one du at a time.
    text("s-du1", "du -sh /srv/*")
    text("s-du2", "du -sh /srv/shop/*")
    text("s-du3", "du -sh /srv/shop/logs/*")

    # Scan there, browse here: the server's export, opened by this Mac's CLI.
    saved = work / "web-1.json"
    with saved.open("wb") as output:
        subprocess.run(on_server("diskuse16x", "scan", "/srv", "--export", "-"), stdout=output, check=True)
    with saved.open("rb") as scan, Explorer([basic, "--import", "-"], screens, stdin=scan) as tui:
        tui.wait("imported", "/srv", "shop")
        tui.keep("i-srv")
        tui.press(ENTER, "logs", "uploads", keep="i-shop")
        tui.press(ENTER, "checkout-debug.log", keep="i-logs")
        tui.quit()

    text("s-owner", "diskuse16x-pro scan /srv --by-owner")

    with Explorer(on_server("du16x", "/srv", tty=True), screens) as tui:
        tui.wait("Scan complete", "shop")
        tui.keep("s-srv")
        tui.press(ENTER, "logs", "uploads", keep="s-shop")
        tui.press(ENTER, "checkout-debug.log", keep="s-logs")
        tui.press(b"d", "Trash? y/N", keep="s-confirm")
        tui.press(b"y", "Moved", keep="s-moved")
        tui.quit()
    # Emptying the Trash deletes the log, but the service still has it open.
    run(on_server("sh", "-c", "rm -rf ~/.local/share/Trash/files/* ~/.local/share/Trash/info/*"))
    text("s-explain", "diskuse16x-pro explain /srv")
    run(on_server("sh", "-c", "kill $(pidof checkout-api); sleep 1"))
    text("s-explain-after", "diskuse16x-pro explain /srv")
    # The container's volume is this Mac's Docker disk, not the story's server, so the video
    # shows the part about deleted files that are still open, as an excerpt.
    for name in ("s-explain", "s-explain-after"):
        start = next(index for index, row in enumerate(screens[name]) if row and row[0]["t"].startswith("Open files"))
        screens[f"{name}-excerpt"] = lines("…") + screens[name][start:]


CURL = """#!/bin/sh
# Stands in for curl: copies the release files built here instead of downloading them.
while [ "$#" -gt 0 ]; do
    case "$1" in --output|-o) out=$2; shift ;; https://*) url=$1 ;; esac
    shift
done
cp "$STORY_RELEASE/${url##*/}" "$out"
"""


def installer(basic, pro, work, screens):
    """The installer's own words, from a run into an empty home folder."""
    release, tools, home = work / "release", work / "tools", work / "new-home"
    for folder in (release, tools, home):
        folder.mkdir()
    machine = {"arm64": "aarch64", "x86_64": "x86_64"}[os.uname().machine]
    for edition, binary in (("", basic), ("pro-", pro)):
        archive = release / f"diskuse16x-{edition}{machine}-apple-darwin.tar.gz"
        run(["tar", "-czf", archive, "-C", Path(binary).parent, "diskuse16x"])
        digest = run(["shasum", "-a", "256", archive]).split()[0]
        (release / f"{archive.name}.sha256").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
        print(f"{archive.name}: {archive.stat().st_size:,} bytes")
    (tools / "curl").write_text(CURL, encoding="utf-8")
    (tools / "curl").chmod(0o755)
    env = {"HOME": str(home), "PATH": f"{tools}:/usr/bin:/bin", "SHELL": "/bin/zsh", "STORY_RELEASE": str(release)}
    screens["n-install"] = lines(run(["sh", computers.ROOT / "scripts/install.sh"], env=env), home)
    screens["n-install-pro"] = lines(run(["sh", computers.ROOT / "scripts/install.sh", "--pro"], env=env), home)


def capture(basic, pro, linux, work):
    screens = {}
    home = work / "Home"
    baseline = computers.laptop(home, basic)
    laptop(basic, pro, home, baseline, work, screens)
    installer(basic, pro, work, screens)
    try:
        computers.server(work, linux)
        server(basic, work, screens)
    finally:
        computers.stop_server()
    return screens


def show(rows):
    """A screen as plain text, to check what was recorded."""
    out = []
    for row in rows:
        line = ""
        for span in row:
            line = line.ljust(span["c"]) + span["t"]
        out.append(line)
    return "\n".join(out)


if __name__ == "__main__":
    import sys
    import tempfile

    build = computers.ROOT / ".build" / "story"
    with tempfile.TemporaryDirectory(prefix="s16x-", dir="/private/tmp") as directory:
        result = capture(computers.ROOT / "cli/target/release/diskuse16x", computers.ROOT / "cli/target/pro/release/diskuse16x",
                         build / "linux", Path(directory))
        (build / "report.html").write_bytes((Path(directory) / "report.html").read_bytes())
    (build / "screens.json").write_text(json.dumps(result), encoding="utf-8")
    print(f"{len(result)} screens")
    # `--show` also prints every screen, to check what was recorded.
    if "--show" in sys.argv:
        for key, rows in result.items():
            print(f"\n===== {key}\n{show(rows)}")
