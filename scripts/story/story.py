"""The CLI story: every word the voice says, and what the picture does meanwhile.

A chapter holds scenes, and a scene holds beats. A beat is one thing the voice says, with
the actions that happen while it does. `at` is seconds after the beat starts, or P(0.5) for
half-way through it. Positions are pixels of a 1920 x 1080 frame.

Every DiskUse16x screen named here was recorded by capture.py from the real CLI. The server,
its files, the `df` lines and the error line are made up for the story.
"""

INSTALL = "curl -fsSL https://16x-io.space/du16x | sh"
REPO = "github.com/engrmnaveed/diskuse16x"

WHITE, TEXT, MUTED = 0xF4FAFD, 0xD9E6EE, 0x8FA6B5
MINT, RED, AMBER, BLUE = 0x4DF2CF, 0xFF7B72, 0xF2CC60, 0x79C0FF
PANEL, LINE = 0x10202C, 0x274152


class P(float):
    """A moment given as a share of the beat's length."""


# How the voice says what the captions write. Longer entries first.
PRONOUNCE = [
    ("DiskUse16x", "Disk Use Sixteen X"),
    ("du16x", "D U sixteen X"),
    ("2:14", "two fourteen"),
    ("2:19", "two nineteen"),
    ("2:31", "two thirty one"),
    ("99 percent", "ninety nine percent"),
    ("M5 Pro", "M five Pro"),
    ("ncdu", "N C D U"),
    ("JSON", "Jason"),
    (" df ", " D F "),
    (" du.", " D U."),
    (" du ", " D U "),
    ("macOS", "Mac O S"),
    ("1.x", "version one"),
]


# Actions ------------------------------------------------------------------------------------

def cmd(text, out=None, at=0.15, rate=26, wait=0.35, prompt="$", clear=False):
    """Type a command, then show its output: a recorded screen's name, or a list of lines."""
    return dict(do="cmd", text=text, out=out, at=at, rate=rate, wait=wait, prompt=prompt, clear=clear)


def full(screen, at=0.0):
    """The explorer's whole screen."""
    return dict(do="full", screen=screen, at=at)


def key(label, screen=None, at=0.2):
    return dict(do="key", label=label, screen=screen, at=at)


def mark(find, label=None, at=0.25, to=None, rows=1, until=None, pad=0, nth=0, color=MINT):
    """Frame the cells from `find` to the end of `to` (or of `find`), over `rows` rows."""
    return dict(do="mark", find=find, to=to, label=label, at=at, rows=rows, until=until, pad=pad, nth=nth,
                color=color)


def head(text, sub=None, at=0.0):
    return dict(do="head", text=text, sub=sub, at=at)


def item(type, at=0.1, until=None, **fields):
    return dict(do="item", type=type, at=at, until=until, **fields)


def text(words, x, y, size, at=0.1, color=WHITE, font="head", weight=700, align="center", anim="rise", until=None):
    return item("text", at, until, text=words, x=x, y=y, size=size, color=color, font=font, weight=weight,
                align=align, anim=anim)


def rect(x, y, w, h, at=0.1, fill=PANEL, stroke=LINE, r=18, lw=2, anim="fade", until=None, alpha=1.0):
    return item("rect", at, until, x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, r=r, lw=lw, anim=anim, alpha=alpha)


def line(x1, y1, x2, y2, at=0.1, color=MINT, lw=4, arrow=False, until=None, flow=False):
    return item("line", at, until, x=x1, y=y1, x2=x2, y2=y2, color=color, lw=lw, arrow=arrow, flow=flow)


def image(name, x, y, w, h, at=0.0, r=0, anim="fade", pan=0, until=None):
    return item("image", at, until, name=name, x=x, y=y, w=w, h=h, r=r, anim=anim, pan=pan)


def beat(say, *actions, pause=0.35):
    return dict(say=say, actions=list(actions), pause=pause)


def silent(seconds, *actions):
    return dict(say=None, actions=list(actions), pause=seconds)


def card(*beats):
    return dict(kind="card", beats=list(beats))


def term(title, *beats, rows=21, cols=100):
    return dict(kind="term", title=title, beats=list(beats), rows=rows, cols=cols)


def clock(time, sub=None, at=0.0):
    """The story's clock, on its own."""
    actions = [text(time, 960, 560, 220, at=at, anim="fade")]
    if sub:
        actions.append(text(sub, 960, 660, 44, at=at + 0.5, color=MUTED, font="text", weight=500))
    return actions


def title(words, at=0.1):
    """A list's title, in line with its rows."""
    return text(words, 420, 230, 80, at=at, align="left")


def row_item(index, badge, words, at=0.05, y=330, step=135, x=420, color=MINT, size=50):
    top = y + index * step
    return [rect(x, top, 84, 84, at=at, fill=0x0E2A2C if color == MINT else 0x33191B, stroke=color, r=20),
            text(badge, x + 42, top + 59, 44, at=at, color=color, anim="fade"),
            text(words, x + 124, top + 59, size, at=at, align="left", weight=600)]


DF_FULL = ["Filesystem      Size  Used Avail Use% Mounted on",
           "/dev/vda1        60G   59G  720M  99% /"]

# The story ----------------------------------------------------------------------------------

CHAPTERS = [
    ("The night the disk filled up", [
        card(
            silent(0.9, *clock("2:14 a.m.")),
            beat("It's 2:14 in the morning, and your phone is buzzing.",
                 text("Your phone is buzzing.", 960, 660, 44, at=1.3, color=MUTED, font="text", weight=500)),
            beat("The shop is down. Nobody can check out.",
                 rect(560, 760, 800, 130, at=0.0, fill=0x2A1518, stroke=RED, anim="pop"),
                 text("Alert: checkout is failing", 960, 840, 44, at=0.05, color=RED, font="text", weight=600, anim="fade"),
                 pause=0.6),
        ),
        term("web-1",
             beat("You open your laptop, log in to the server, and there it is, in the last line of the log.",
                  head("The last line of the log"),
                  cmd("tail -n 1 /srv/shop/logs/error.log", ["write failed: No space left on device"],
                      at=P(0.45), prompt="web-1 $")),
             beat("No space left on device.",
                  mark("No space left on device", color=RED, at=0.0), pause=0.6),
             beat("So you ask the server how bad it is, and df says 99 percent.",
                  head("How bad is it?"),
                  cmd("df -h /", DF_FULL, at=0.2, prompt="web-1 $"),
                  mark("99%", color=RED, at=P(0.75))),
             beat("And that's all it says. It tells you the disk is full. It can't tell you why.",
                  head("Full. But of what?"), mark("99%", color=RED, at=0.0), pause=0.8),
             rows=8, cols=64),
    ]),
    ("The old way", [
        term("web-1",
             beat("So you do what we all do. You start digging, with du.",
                  head("Digging with du"), cmd("du -sh /srv/*", "s-du1", at=P(0.6), prompt="web-1 $")),
             beat("The shop folder is the big one. So you run it again, one level deeper.",
                  mark("43.3G", to="/srv/shop", at=0.1, until=P(0.45)),
                  cmd("du -sh /srv/shop/*", "s-du2", at=P(0.55), prompt="web-1 $")),
             beat("And again, one level deeper than that.",
                  cmd("du -sh /srv/shop/logs/*", "s-du3", at=P(0.2), prompt="web-1 $")),
             beat("Every time, it reads that whole tree from the start, while you wait.",
                  head("Same question, over and over")),
             beat("This little server needs three tries. On a real one, with millions of files, you can do this for a very long time.",
                  mark("35.6G", to="checkout-debug.log", label="Found, on the third try", at=0.2, until=P(0.35)), pause=0.6),
             rows=14, cols=64),
        card(
            beat("And when you finally find the culprit, the tool for removing it looks like this.",
                 text("rm -rf", 960, 560, 230, at=P(0.75), color=RED, font="mono", weight=700, anim="pop")),
            beat("It doesn't ask. It doesn't show you a list.",
                 text("Doesn't ask.", 500, 740, 60, at=0.0, color=TEXT, weight=600),
                 text("Shows no list.", 960, 740, 60, at=P(0.45), color=TEXT, weight=600)),
            beat("And there is no way back. At two in the morning.",
                 text("No way back.", 1440, 740, 60, at=0.1, color=RED, weight=700), pause=0.8),
        ),
        card(
            beat("So that's four problems, in one night.",
                 title("Four problems, one night", at=0.1)),
            beat("You know that the disk is full, but not where.",
                 *row_item(0, "1", "Full. But where?", color=RED)),
            beat("You ask the same question over and over.",
                 *row_item(1, "2", "The same question, over and over", color=RED)),
            beat("The numbers from different tools don't agree.",
                 *row_item(2, "3", "Numbers that don't agree", color=RED)),
            beat("And cleaning up is the scariest part of all.",
                 *row_item(3, "4", "Cleaning up is scary", color=RED), pause=0.6),
            beat("This video is about one small tool that takes on all four.", pause=0.7),
        ),
    ]),
    ("One small tool", [
        card(
            beat("It's called DiskUse16x.",
                 image("icon", 840, 210, 240, 240, at=0.0, r=54, anim="pop"),
                 text("DiskUse16x", 960, 600, 150, at=0.25)),
            beat("It's free, it's open source, and it runs in your terminal, on a Mac or on Linux.",
                 text("Free. Open source. macOS and Linux.", 960, 700, 50, at=0.1, color=MUTED, font="text", weight=500),
                 pause=0.6),
        ),
        card(
            beat("The idea is simple.", title("The idea", at=0.0)),
            beat("Scan once.", *row_item(0, "1", "Scan once"), pause=0.25),
            beat("Show the biggest things first.", *row_item(1, "2", "Biggest first"), pause=0.25),
            beat("Let you walk in and look around.", *row_item(2, "3", "Walk in and look around"), pause=0.25),
            beat("And make cleaning up something you can take back.", *row_item(3, "4", "Clean up, with a way back"),
                 pause=0.8),
        ),
        term("laptop",
             beat("To install it, you paste one line. It doesn't ask for an admin password.",
                  head("One line to install"), cmd(INSTALL, "n-install", at=0.4, rate=22, wait=0.9)),
             beat("The script picks the right build for your computer, checks its checksum, and puts it in your home folder.",
                  mark("Installed", to="beside it", at=P(0.55))),
             beat("Open a new terminal window, and you have a new command: du16x.",
                  mark("Open a new terminal window", to="du16x to start.", at=0.2)),
             beat("The whole download is about half a megabyte.", head("About half a megabyte")),
             beat("There are Homebrew, Debian, Fedora and Cargo packages too. The links are in the description.",
                  head("Homebrew, .deb, .rpm and Cargo too"), pause=0.7),
             rows=8, cols=76),
    ]),
    ("The first look", [
        term("laptop",
             beat("Let's leave the server for a moment, and learn the tool somewhere calm. Your own laptop.",
                  head("Somewhere calm: your laptop")),
             beat("Type du16x, and a folder. This little squiggle means your home folder.",
                  cmd("du16x ~", at=0.3, rate=9), pause=0.5),
             beat("That's it. One scan, and your whole home folder is on the screen, biggest first.",
                  head("One scan, biggest first"), full("l-folders", at=0.0)),
             beat("This column is the space each one really takes.",
                  mark("Allocated ↓", rows=10, at=0.1, label="Real space on disk", pad=2)),
             beat("This one counts the files and folders inside.",
                  mark(" Items", rows=10, at=0.1, label="What's inside")),
             beat("And the bar is its share of the folder you're looking at.",
                  mark("██░░░░░ 28.4%", rows=9, at=0.1, label="Share of this folder")),
             beat("Press the down arrow to move.", head("Move with the arrow keys"), key("↓", "l-down", at=0.5)),
             beat("Press Enter to go in.", head("Enter goes in"), key("Enter ↵", "l-open", at=0.3)),
             beat("Press Enter on a file, and you see exactly how big it is, down to the byte.",
                  head("Down to the byte"), key("Enter ↵", "l-file", at=0.3),
                  mark("240.0 MB allocated", to="bytes)", at=P(0.6))),
             beat("Escape closes that, and Backspace takes you back up.",
                  head("Backspace goes back"), key("Esc", "l-open", at=0.2), key("Backspace ⌫", "l-back", at=P(0.6))),
             beat("Now notice what didn't happen. It didn't scan again.", head("You only asked once")),
             beat("You asked once, and you can walk around as long as you like.", pause=0.8)),
    ]),
    ("Big files, wherever they hide", [
        term("laptop",
             beat("But a big folder isn't always the problem. Sometimes it's one huge file, buried six folders deep.",
                  head("One huge file, six folders deep"), full("l-back")),
             beat("Press the F key.", key("f", "l-largest", at=0.2), pause=0.5),
             beat("Now you have the largest files from everywhere, in one list, and where each of them lives.",
                  head("The largest files from everywhere"), mark("Movies/Holiday 2025.mov", rows=8, pad=28, at=P(0.4))),
             beat("Looking for something? Press slash, and type part of its name.",
                  head("Press / to search"), key("/", at=P(0.45)), key("w e d d i n g", "l-filter", at=P(0.75))),
             beat("Three copies of the same wedding video. Interesting. We'll come back to that.",
                  mark("Desktop/Wedding edit - review.mp4", rows=3, at=0.1), pause=0.6),
             beat("Back in the folders, press the S key to change the order.",
                  head("Press s to sort"), full("l-back", at=0.0), key("s", "l-items", at=P(0.5))),
             beat("Sorted by items, this little project jumps to the top, with more than 800 of them.",
                  mark("Developer", to="809", at=0.3)),
             beat("On Linux that matters. A disk can run out of room for new files, even with gigabytes to spare.",
                  pause=0.8)),
    ]),
    ("Deleting without holding your breath", [
        term("laptop",
             beat("Now, the part that used to be scary.", head("The scary part"), full("l-largest")),
             beat("Press Space to mark what you don't need. This installer, for example.",
                  head("Press Space to mark it"), key("Space", "l-mark1", at=0.4), mark("✓· Downloads/Installer.dmg", at=P(0.6))),
             beat("And this old backup.", key("Space", "l-mark2", at=0.1), mark("✓· Downloads/project-backup.zip", at=0.35)),
             beat("At the top, it keeps count. Two items, 340 megabytes.",
                  mark("2 marked (340.0 MB)", at=0.2)),
             beat("Press the D key, and it asks you first. How many, and how big.",
                  head("Press d, and it asks first"), key("d", "l-confirm", at=0.2), mark("Move 2 items (340.0 MB) to the Trash? y/N", at=0.9)),
             beat("Press Y for yes, and they go to the Trash. Press anything else, and nothing happens.",
                  head("y moves them. Anything else doesn't."), mark("Move 2 items (340.0 MB) to the Trash? y/N", at=0.0, until=P(0.55)),
                  key("n", "l-nothing", at=P(0.6)), mark("Nothing was moved.", at=P(0.75))),
             beat("And I do mean the Trash. The same one your desktop uses, so you can open it and put things back.",
                  head("The real Trash, with a way back")),
             beat("The space comes back when you empty it. That's your safety net.", pause=0.6)),
        card(
            beat("This tool has no permanent delete.",
                 text("Permanent delete", 960, 500, 120, at=0.1, color=TEXT),
                 line(440, 462, 1480, 462, at=P(0.6), color=RED, lw=10)),
            beat("It isn't hidden, and it isn't behind an option. It just isn't there.",
                 text("It isn't there.", 960, 660, 64, at=P(0.6), color=MINT), pause=0.7),
        ),
        term("shared server",
             beat("And on a machine you share with other people, start it as read only. Then even the Trash is switched off.",
                  head("Sharing a machine? --read-only"), cmd("du16x --read-only ~", at=0.3), full("l-readonly", at=P(0.5)),
                  mark("Read-only mode: Move to Trash is off.", at=P(0.7)), pause=0.8)),
    ]),
    ("Why the numbers never agree", [
        card(
            beat("Remember the third problem? Different tools, different numbers. There's a reason for that.",
                 text("One file, two sizes", 960, 250, 84, at=P(0.5))),
            beat("A file has two sizes. How long it is, and how much of the disk it really takes.",
                 rect(310, 430, 1300, 130, at=0.2, fill=0x0D1A24, stroke=MUTED, anim="grow"),
                 text("How long it is", 960, 400, 40, at=0.3, color=MUTED, font="text", weight=500),
                 rect(310, 430, 18, 130, at=P(0.6), fill=MINT, stroke=MINT, r=6, anim="fade"),
                 text("What it really takes", 310, 620, 40, at=P(0.62), color=MINT, font="text", weight=600, align="left")),
            beat("Take this virtual machine. It claims to be 64 gigabytes. But it's mostly empty, so it only takes 180 megabytes.",
                 text("64 GB", 1610, 400, 54, at=P(0.35), align="right"),
                 text("ubuntu.img", 310, 400, 40, at=0.2, color=TEXT, font="mono", weight=500, align="left"),
                 text("180 MB", 310, 690, 64, at=P(0.75), color=MINT, align="left"), pause=0.6),
        ),
        term("laptop",
             beat("By default, you see the real space.", head("Real space, by default"), full("l-folders"),
                  mark("Virtual Machines", to="180.0 MB", at=0.2)),
             beat("Press the A key, and you see the claimed size instead.", head("Press a for the claimed size"),
                  key("a", "l-apparent", at=0.2), mark("Virtual Machines", to="64.00 GB", at=0.8)),
             beat("Delete that file, hoping for 64 gigabytes, and you'd be very disappointed. Now you know before you press the key.",
                  mark("Virtual Machines", to="64.00 GB", at=0.0), pause=0.6)),
        card(
            beat("Some files have two names. That's called a hard link.",
                 rect(330, 330, 480, 110, at=0.1), text("photos/cat.jpg", 570, 400, 42, at=0.15, font="mono", weight=500, anim="fade"),
                 rect(1110, 330, 480, 110, at=P(0.3)), text("backup/cat.jpg", 1350, 400, 42, at=P(0.32), font="mono", weight=500, anim="fade")),
            beat("It's one file on the disk, so it's counted once.",
                 line(570, 440, 880, 620, at=0.0), line(1350, 440, 1040, 620, at=0.0),
                 rect(760, 620, 400, 140, at=0.2, fill=0x0E2A2C, stroke=MINT, anim="pop"),
                 text("3 MB, once", 960, 708, 52, at=0.3, color=MINT, anim="fade"), pause=0.5),
            beat("It doesn't follow shortcuts out of the folder, and it doesn't wander onto other disks.",
                 text("No shortcuts followed. No other disks.", 960, 880, 44, at=0.2, color=MUTED, font="text", weight=500), pause=0.6),
        ),
        term("laptop",
             beat("And if there's a folder it isn't allowed to read, it says so, instead of quietly giving you a wrong total.",
                  head("It tells you what it couldn't read"), cmd("du16x scan ~/Documents", "r-partial", at=0.1),
                  mark("~/Documents/Payroll", to="[protected]", at=P(0.5), color=AMBER)),
             beat("That honesty is the point. A number you can't trust is worse than no number.",
                  mark("[partial total]", at=0.1, color=AMBER), pause=0.8),
             rows=10, cols=84),
    ]),
    ("Fast enough to use every day", [
        card(
            beat("And it's quick. On a laptop with an M5 Pro chip, 100,000 files take less than a twentieth of a second.",
                 text("0.04 s", 960, 560, 260, at=P(0.72), color=MINT, anim="pop"),
                 text("100,000 small files, freshly written, on an Apple M5 Pro", 960, 690, 40, at=P(0.75), color=MUTED,
                      font="text", weight=500), pause=0.9),
        ),
        term("laptop",
             beat("Files come and go. So when something changes, press the R key.",
                  head("Press r to scan one folder again"), full("l-open"), key("r", "l-rescan", at=P(0.8))),
             beat("It scans just that folder again, and tells you what changed.",
                  mark("Rescanned “Downloads”: 656.0 MB, was 592.0 MB.", at=0.4), pause=0.7)),
        term("laptop",
             beat("And if there's something you never want to see, leave it out.",
                  head("Leave things out"),
                  cmd("du16x scan ~ --exclude node_modules --exclude '*.mov'", "r-exclude", at=0.2)),
             beat("It skips those folders without even opening them, so the scan gets faster too.",
                  mark("excluded 3 paths", to="2 patterns", at=0.2), pause=0.7),
             rows=14, cols=70),
    ]),
    ("Reports, scripts and pipes", [
        term("laptop",
             beat("You don't have to use the explorer. Say scan, and you get a plain report, to read, to save, or to paste into a ticket.",
                  head("A plain report"), cmd("du16x scan ~", "r-scan", at=P(0.35))),
             beat("Ask for the top five files.", head("The top five files"),
                  cmd("du16x scan ~ --top 5", "r-top", at=0.1, clear=True), pause=0.8),
             rows=13, cols=60),
        term("laptop",
             beat("Or ask for JSON, and hand it to a script.", head("JSON for scripts"),
                  cmd("du16x scan ~ --top 1 --json", "r-json", at=0.1), pause=1.4),
             rows=25, cols=72),
        card(
            beat("The exit code tells your script how it went.", title("Exit codes")),
            beat("Zero means everything was counted.", *row_item(0, "0", "Everything was counted")),
            beat("Two means something had to be skipped.", *row_item(1, "2", "Something was skipped")),
            beat("And one means it failed.", *row_item(2, "1", "It failed", color=RED)),
            beat("And for all of version one, those names and codes won't change under you. New ones may be added. Nothing your script uses goes away.",
                 text("Stable for all of 1.x", 420, 850, 56, at=P(0.2), color=MINT, align="left"), pause=0.8),
        ),
    ]),
    ("Back to the server", [
        card(silent(1.0, *clock("2:19 a.m.")),
             beat("Right. Back to the server. The shop is still down.",
                  text("The shop is still down.", 960, 660, 44, at=0.8, color=MUTED, font="text", weight=500), pause=0.6)),
        card(
            beat("This time, you have the tool on both machines. So let the server do the scanning, and do the looking on your own laptop.",
                 rect(250, 400, 480, 260, at=0.1), text("web-1", 490, 510, 64, at=0.15, anim="fade"),
                 text("scans", 490, 590, 44, at=0.2, color=MUTED, font="text", weight=500, anim="fade"),
                 rect(1190, 400, 480, 260, at=P(0.5)), text("your laptop", 1430, 510, 64, at=P(0.52), anim="fade"),
                 text("shows", 1430, 590, 44, at=P(0.54), color=MUTED, font="text", weight=500, anim="fade"),
                 line(750, 530, 1170, 530, at=P(0.7), arrow=True, flow=True),
                 text("ssh", 960, 500, 40, at=P(0.72), color=MINT, font="mono", weight=600), pause=0.6),
        ),
        term("laptop",
             beat("One command scans over there, sends the result through the connection, and opens it right here.",
                  head("Scan there, look here"),
                  cmd("ssh -C web-1 du16x scan /srv --export - | du16x --import -", at=0.2, rate=24), pause=0.5),
             beat("58 gigabytes. And 80 percent of it is the shop.",
                  head("80 percent is the shop"), full("i-srv", at=0.0), mark("shop", to="80.4%", at=P(0.45))),
             beat("Enter.", key("Enter ↵", "i-shop", at=0.0), pause=0.5),
             beat("Logs. Enter.", mark("logs", to="85.1%", at=0.0, until=P(0.6)), key("Enter ↵", "i-logs", at=P(0.65)), pause=0.5),
             beat("And there it is.", head("There it is"), mark("checkout-debug.log", to="96.5%", at=0.1, color=RED), pause=0.5),
             beat("A debug log that somebody switched on, and forgot. 38 gigabytes.",
                  mark("checkout-debug.log", to="96.5%", at=0.0, color=RED, label="38 gigabytes of debug log"), pause=0.7),
             beat("Two key presses. No guessing, and no asking the same question five times.",
                  head("Two key presses"), pause=0.6),
             beat("And if you already use ncdu, that works too. Each one opens the other's files.",
                  head("Works with ncdu files too"), pause=0.8)),
    ]),
    ("Taking out the trash", [
        term("web-1",
             beat("A scan from another machine is only for looking. So you open the same folder on the server itself.",
                  head("Now, on the server"), cmd("du16x /srv", at=0.3, prompt="web-1 $"), full("s-srv", at=P(0.4)),
                  key("Enter ↵", "s-shop", at=P(0.62)), key("Enter ↵", "s-logs", at=P(0.82))),
             beat("Press the D key. It names the file, and the size, and then it waits for you.",
                  head("It asks first"), key("d", "s-confirm", at=0.1), mark("Move “checkout-debug.log” (38.20 GB) to the Trash? y/N", at=0.7)),
             beat("Yes.", key("y", "s-moved", at=0.0), pause=0.6),
             beat("It's in the Trash, and the list is already up to date. No new scan.",
                  head("The list is already up to date"), mark("Moved “checkout-debug.log” (38.20 GB) to the Trash.", at=0.1)),
             beat("You check that it really was the right file. Then you empty the Trash, and wait for the disk to breathe out.",
                  pause=0.5)),
        term("web-1",
             beat("But it doesn't. df still says 99 percent.",
                  head("Still full?"), cmd("df -h /", DF_FULL, at=0.1, prompt="web-1 $", wait=0.2), mark("99%", at=P(0.75), color=RED), pause=0.7),
             beat("This is the moment that makes people doubt themselves. The file is gone. The space isn't.",
                  head("The file is gone. The space isn't."), mark("99%", at=0.0, color=RED), pause=0.9),
             rows=6, cols=64),
    ]),
    ("The space that wouldn't come back", [
        card(
            beat("This is where the second edition comes in. It's called Pro, and it's free as well.",
                 text("DiskUse16x Pro", 960, 530, 130, at=P(0.45)),
                 text("Also free.", 960, 650, 56, at=P(0.78), color=MINT, weight=600)),
            beat("No trial, and no account.", text("No trial. No account.", 960, 730, 44, at=0.05, color=MUTED, font="text", weight=500), pause=0.6),
        ),
        term("web-1",
             beat("One of its commands is called explain. It shows you the space that a scan can't see.",
                  head("The space a scan can't see"), cmd("du16x explain /srv", "s-explain-excerpt", at=P(0.5), prompt="web-1 $")),
             beat("And look. 38 gigabytes, in one deleted file that a program still holds open.",
                  mark("38.20 GB in 1 deleted file", to="hold open", at=P(0.2)), pause=0.6),
             beat("It even gives you the program's name, and its process number.",
                  head("Found: the checkout service"), mark("38.20 GB", to="checkout-api", at=0.3), pause=0.5),
             rows=10, cols=90),
        card(
            beat("Here's what happened. The checkout service opened that log, and never let go of it.",
                 rect(230, 420, 520, 200, at=0.2), text("checkout-api", 490, 540, 56, at=0.25, font="mono", weight=600, anim="fade"),
                 rect(1170, 420, 520, 200, at=P(0.4), fill=0x2A1518, stroke=RED), text("38.2 GB", 1430, 540, 72, at=P(0.42), anim="fade"),
                 line(770, 520, 1150, 520, at=P(0.5), color=AMBER, lw=6),
                 text("still open", 960, 490, 40, at=P(0.55), color=AMBER, font="text", weight=600)),
            beat("On Linux, a deleted file keeps its space until the last program closes it.",
                 text("checkout-debug.log", 1430, 690, 38, at=0.1, color=MUTED, font="mono", weight=500),
                 line(1225, 678, 1635, 678, at=0.3, color=RED, lw=4)),
            beat("So you restart that one service.",
                 text("restart", 960, 600, 44, at=0.3, color=MINT, font="mono", weight=600), pause=0.6),
        ),
        term("web-1",
             beat("Ask again, and nothing is held open any more. 38 gigabytes, back.",
                  head("38 gigabytes, back"), cmd("du16x explain /srv", "s-explain-after-excerpt", at=0.1, prompt="web-1 $"),
                  mark("0 B in 0 deleted files", at=P(0.45)), pause=0.7),
             rows=6, cols=72),
        card(silent(0.9, *clock("2:31 a.m.")),
             beat("2:31. The shop is open again.",
                  text("The shop is open.", 960, 660, 44, at=P(0.5), color=MINT, font="text", weight=600)),
             beat("Seventeen minutes. And for once, you know exactly what happened.", pause=1.0)),
    ]),
    ("What else Pro can do", [
        term("laptop",
             beat("So, what else is in Pro? You install it with the same line, and one extra word.",
                  head("The same line, plus --pro"), cmd(INSTALL + " -s -- --pro", "n-install-pro", at=P(0.5), rate=30), pause=0.9),
             rows=8, cols=76),
        term("laptop",
             beat("Press the U key, for cleanup. These are folders your tools will make again when they need them. Caches, build output, downloaded packages.",
                  head("Press u: what your tools can make again"), full("p-folders"), key("u", "p-cleanup", at=0.4),
                  mark("Library/Caches", rows=3, pad=28, at=P(0.3)), pause=0.5)),
        term("laptop",
             beat("And it knows the difference. This archive of an old app release can't be made again, so it's listed apart, for you to review.",
                  head("And what they can't"), cmd("du16x scan ~ --cleanup", "r-cleanup", at=0.1),
                  mark("Review before removing: these can't be recreated.", rows=2, pad=20, at=P(0.4), color=AMBER), pause=0.7),
             rows=14, cols=84),
        term("laptop",
             beat("Remember the three wedding videos? Press capital D, for duplicates.",
                  head("Press D: duplicates"), full("p-folders"), key("D", "p-dupes-start", at=P(0.6))),
             beat("This is the only feature that reads inside your files, and only after you press Enter.",
                  mark("Only this view reads files.", at=0.3), key("Enter ↵", "p-dupes", at=P(0.85)), pause=0.5),
             beat("Two groups, and 252 megabytes you could get back.",
                  head("252 megabytes to get back"), mark("2 groups, 252.0 MB extra", at=0.1)),
             beat("One of those three copies is a clone. It shares its space with the original, so deleting it frees nothing. Pro knows that, and doesn't count it.",
                  head("Clones free nothing, so they don't count"), mark("Desktop/Wedding edit - review.mp4", rows=3, pad=9, at=0.2), pause=0.7)),
        term("laptop",
             beat("Press the M key, and the folder becomes a map. Bigger box, more space.",
                  head("Press m: a map of the folder"), full("p-folders"), key("m", "p-treemap", at=0.3), pause=0.6),
             beat("Press the T key, and you see which kinds of files take the room.",
                  head("Press t: which kinds of files"), key("t", "p-types", at=0.3), pause=0.7)),
        term("laptop",
             beat("What haven't you touched in half a year?",
                  head("Untouched for 180 days"), cmd("du16x scan ~ --older-than 180", "r-old", at=0.1), pause=1.2),
             rows=8, cols=88),
        term("web-1",
             beat("And on a shared server, whose files are these, anyway?",
                  head("Whose files are these?"), cmd("du16x scan /srv --by-owner", "s-owner", at=0.1, prompt="web-1 $"), pause=1.2),
             rows=8, cols=60),
        term("laptop",
             beat("Then there's the question everybody asks. What changed?",
                  head("What changed?")),
             beat("Save a scan today, compare it next week, and you see exactly what grew.",
                  cmd("du16x history save ~", "r-history-save", at=0.0, wait=0.2),
                  cmd("du16x history diff ~", "r-diff", at=P(0.5), clear=True), mark("+210.0 MB", to="~/Downloads", at=P(0.95)), pause=1.5),
             beat("You can even set a limit. If this folder grows by more than 200 megabytes, the command fails, and so does your build.",
                  head("A budget your build can enforce"), cmd("du16x diff last-week.json ~ --budget 200M", "r-budget", at=0.1, clear=True),
                  mark("Over the 200.0 MB budget by 298.0 MB.", at=P(0.6), color=RED), pause=0.7),
             rows=11, cols=76),
        card(
            beat("And when you need to show somebody else, it writes a single web page. No scripts in it, and nothing loaded from the internet.",
                 text("One page to share", 960, 130, 64, at=0.0),
                 image("report", 310, 190, 1300, 800, at=0.2, r=18, pan=520), pause=1.6),
        ),
    ]),
    ("Why you can trust it", [
        card(
            beat("A tool that looks at all your files had better behave itself. So here's what it doesn't do.",
                 title("What it doesn't do", at=P(0.6))),
            beat("It never connects to the internet.", *row_item(0, "✕", "No network connections")),
            beat("It has no account, and no tracking.", *row_item(1, "✕", "No account, no tracking")),
            beat("It doesn't run in the background.", *row_item(2, "✕", "Nothing in the background")),
            beat("And it reads names, sizes and dates. Not what's inside, unless you ask for duplicates.",
                 *row_item(3, "✕", "No reading inside your files"), pause=0.7),
        ),
        card(
            beat("Every release also comes with proof of where it was built, and you can check that yourself.",
                 text("Built in public", 960, 420, 110, at=0.1),
                 text("gh attestation verify", 960, 560, 48, at=P(0.6), color=MINT, font="mono", weight=500)),
            beat("And the code is open. Don't take my word for it. Read it.",
                 text(REPO, 960, 680, 48, at=0.3, color=TEXT, font="mono", weight=500), pause=0.9),
        ),
    ]),
    ("The next time a disk fills up", [
        card(
            beat("So let's go back to those four problems.", title("Four problems, solved", at=0.1)),
            beat("Where did the space go? Biggest first.", *row_item(0, "✓", "Biggest first")),
            beat("The same question over and over? Scan once.", *row_item(1, "✓", "Scan once")),
            beat("Numbers that don't agree? The real space on the disk, and it tells you what it couldn't read.",
                 *row_item(2, "✓", "Honest numbers")),
            beat("And the scary part? It asks first, and it goes to the Trash.", *row_item(3, "✓", "A way back"), pause=0.8),
        ),
        card(
            beat("The next time a disk fills up, you don't need a lucky guess. You need one command.",
                 image("icon", 860, 150, 200, 200, at=0.0, r=45, anim="pop"),
                 text("du16x", 960, 500, 170, at=P(0.75), font="mono", color=MINT, anim="pop")),
            beat("The install line is on the screen, and the links are in the description.",
                 rect(360, 590, 1200, 120, at=0.1, fill=0x0B1620, stroke=MINT),
                 text(INSTALL, 960, 665, 42, at=0.15, font="mono", weight=500, color=WHITE, anim="fade"),
                 text(REPO, 960, 800, 44, at=P(0.6), color=TEXT, font="text", weight=500),
                 text("Free and open source, for macOS and Linux", 960, 865, 36, at=P(0.7), color=MUTED, font="text", weight=500)),
            beat("Thank you for watching. Now go and empty your Trash.", pause=3.2),
        ),
    ]),
]


def spoken(words):
    """What the voice is given for a caption."""
    result = f" {words} "
    for written, said in PRONOUNCE:
        result = result.replace(written, said)
    return result.strip()


def beats():
    """Every beat in order, with its chapter and scene."""
    for chapter, (name, scenes) in enumerate(CHAPTERS):
        for index, scene in enumerate(scenes):
            for entry in scene["beats"]:
                yield chapter, name, index, scene, entry


if __name__ == "__main__":
    said = [entry["say"] for *_, entry in beats() if entry["say"]]
    words = sum(len(spoken(line).split()) for line in said)
    print(f"{len(CHAPTERS)} chapters, {len(said)} lines, {words} words, about {words / 180:.1f} minutes of speech")
