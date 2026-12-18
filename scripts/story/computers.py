"""The two computers in the CLI story: a laptop's home folder and a small web server.

Both are made up. The laptop is a folder of generated files on this Mac, the guide's
fixture with a few additions. The server is a Docker container without a network, whose
files get real blocks from fallocate, so the Linux CLI measures them as on any disk.
"""

import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts" / "guide"), str(ROOT / "scripts")]
import fixture as guide  # noqa: E402

SERVER = "web-1"
# The container's own name, so it can't be mistaken for anyone else's web-1.
CONTAINER = "diskuse16x-story-web-1"
IMAGE = "alpine:latest"
RUST_IMAGE = "rust:1.100.0-alpine"

# A stand-in for the shop's service: it opens the debug log and keeps it open.
SERVICE = """use std::{fs::OpenOptions, io::Write, thread, time::Duration};
fn main() {
    let path = std::env::args().nth(1).unwrap();
    let mut log = OpenOptions::new().append(true).open(path).unwrap();
    writeln!(log, "checkout started").unwrap();
    loop { thread::sleep(Duration::from_secs(3600)); }
}
"""

# path: (size in MB, age in days)
SERVER_FILES = {
    "/srv/shop/logs/checkout-debug.log": (38_200, 0),
    "/srv/shop/logs/access.log": (1_140, 0),
    "/srv/shop/logs/error.log": (236, 0),
    "/srv/shop/uploads/catalog-2024.zip": (2_100, 410),
    "/srv/shop/uploads/catalog-2025.zip": (2_600, 120),
    "/srv/postgres/base/shop.db": (6_350, 0),
    "/srv/postgres/wal/000000010000000A.wal": (512, 0),
    "/srv/backups/shop-monday.sql.gz": (1_480, 4),
    "/srv/backups/shop-tuesday.sql.gz": (1_490, 3),
    "/srv/backups/shop-wednesday.sql.gz": (1_500, 2),
}
SERVER_SERIES = [
    ("/srv/shop/releases/release-{:02}/app.tar", 9, 168, 12),
    ("/srv/shop/uploads/products/photo-{:03}.webp", 240, 3, 60),
]


def laptop(home, cli):
    """The guide's home folder, plus a sparse virtual machine disk and a hard-linked file."""
    baseline = guide.create(home, cli)
    disk = home / "Virtual Machines" / "ubuntu.img"
    disk.parent.mkdir()
    with disk.open("wb") as file:
        # 64 GB long, with 180 MB of it written.
        file.write(os.urandom(1_000_000) * 180)
        file.truncate(64_000_000_000)
    return baseline


def docker(*arguments, **options):
    return subprocess.run(["docker", *arguments], check=True, **options)


def server(work, linux):
    """Start the server's container, with both editions of the CLI beside it."""
    stop_server()
    service = work / "service"
    service.mkdir(exist_ok=True)
    (service / "main.rs").write_text(SERVICE, encoding="utf-8")
    docker("run", "--rm", "--network", "none", "-v", f"{service}:/w", "-w", "/w", RUST_IMAGE,
           "rustc", "-O", "-o", "checkout-api", "main.rs")
    docker("run", "-d", "--rm", "--name", CONTAINER, "--hostname", SERVER, "--network", "none",
           "-v", f"{linux}:/cli:ro", "-v", f"{service}:/service:ro", IMAGE, "sleep", "7200",
           stdout=subprocess.DEVNULL)
    lines = ["set -e", "cp /cli/diskuse16x /cli/diskuse16x-pro /service/checkout-api /usr/local/bin/",
             "ln -s diskuse16x /usr/local/bin/du16x"]
    files = dict(SERVER_FILES)
    for pattern, count, megabytes, age in SERVER_SERIES:
        files.update({pattern.format(index + 1): (megabytes, age + index) for index in range(count)})
    for path, (megabytes, age) in files.items():
        lines.append(f"mkdir -p '{os.path.dirname(path)}'; fallocate -l {megabytes * 1_000_000} '{path}'; "
                     f"touch -d @$(( $(date +%s) - {age * 86_400 + 3_600} )) '{path}'")
    lines.append("adduser -D -u 1000 deploy; chown -R deploy /srv/shop")
    docker("exec", CONTAINER, "sh", "-c", "\n".join(lines))
    docker("exec", "-d", CONTAINER, "/usr/local/bin/checkout-api", "/srv/shop/logs/checkout-debug.log")


def stop_server():
    subprocess.run(["docker", "rm", "-f", CONTAINER], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
