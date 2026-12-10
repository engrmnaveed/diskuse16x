<p align="center">
  <img src="Branding/Lockup.png" width="540" alt="DiskUse16x by 16X Brains">
</p>

<p align="center">
  <b>Find what's filling your disk, and free up space safely.</b><br>
  A native Mac app and a fast terminal explorer for macOS and Linux. Free, open source, and offline.
</p>

<p align="center">
  <a href="#install"><b>Install</b></a> &nbsp;·&nbsp;
  <a href="docs/guide/README.md"><b>User guide</b></a> &nbsp;·&nbsp;
  <a href="docs/guide/README.md#watch-a-walkthrough">Videos</a> &nbsp;·&nbsp;
  <a href="#basic-and-pro-both-free">Basic and Pro</a> &nbsp;·&nbsp;
  <a href="docs/cli.md">CLI reference</a> &nbsp;·&nbsp;
  <a href="CHANGELOG.md">What's new</a>
</p>

<p align="center">
  <a href="https://github.com/engrmnaveed/diskuse16x/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/engrmnaveed/diskuse16x?label=release"></a>
  <img alt="Runs on macOS 14 or later and Linux" src="https://img.shields.io/badge/runs%20on-macOS%2014%2B%20%7C%20Linux-informational">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-green"></a>
</p>

![DiskUse16x opens an interactive terminal explorer for drilling into folders and ranking files. The macOS app shows a treemap, donut chart, and Largest Files view.](Branding/DiskUse16x-Demo.gif)

> [!TIP]
> **New here?** The **[user guide](docs/guide/README.md)** takes you from install to your first cleanup in about two minutes, with pictures, in the Mac app or the terminal.

## Install

### Mac app

For macOS 14 or later, on Apple silicon or Intel. Paste this into Terminal:

```sh
curl --proto '=https' --tlsv1.2 -fsSL https://github.com/engrmnaveed/diskuse16x/releases/latest/download/install.sh | sh -s -- --app
```

It checks the download, puts **DiskUse16x** in the Applications folder in your home folder, and the app opens on its first launch without the **Open Anyway** step. Run the same command again to update.

<details>
<summary><b>Other ways:</b> Homebrew or the ZIP download</summary>

&nbsp;

With Homebrew, trust the project's tap once, then install the app:

```sh
brew tap engrmnaveed/tap && brew trust engrmnaveed/tap && brew install --cask engrmnaveed/tap/diskuse16x
```

Or download `diskuse16x-<version>-macos-universal.zip` from the [latest release](https://github.com/engrmnaveed/diskuse16x/releases/latest), expand it, and move **DiskUse16x.app** to Applications.

With Homebrew or the ZIP, macOS asks you to [allow the first launch](docs/install.md#allow-the-first-launch) once: click **Done** in the warning, not **Move to Trash**, then **Open Anyway** in **System Settings → Privacy & Security**.

</details>

### Terminal (macOS and Linux)

For macOS 14 or later, and Linux on x86-64 or ARM64. Paste this into Bash or Zsh. It needs no `sudo`:

```sh
diskuse16x_path=$(curl --proto '=https' --tlsv1.2 -fsSL https://github.com/engrmnaveed/diskuse16x/releases/latest/download/install.sh | sh -s -- --shell-path) && [ -n "$diskuse16x_path" ] && export PATH="$diskuse16x_path" && unset diskuse16x_path
```

Then run `diskuse16x`, or its short name `du16x`, to explore the folder you're in.

<details>
<summary><b>Other ways:</b> Homebrew, Debian and Ubuntu, Fedora, Cargo, or wget</summary>

&nbsp;

**Homebrew** on macOS or Linux:

```sh
brew tap engrmnaveed/tap && brew trust engrmnaveed/tap && brew install engrmnaveed/tap/du16x
```

**Debian or Ubuntu**, x86-64:

```sh
curl -fLO https://github.com/engrmnaveed/diskuse16x/releases/latest/download/diskuse16x_amd64.deb && sudo apt install ./diskuse16x_amd64.deb
```

**Fedora or RHEL**, x86-64:

```sh
curl -fLO https://github.com/engrmnaveed/diskuse16x/releases/latest/download/diskuse16x.x86_64.rpm && sudo dnf install ./diskuse16x.x86_64.rpm
```

**Cargo**, from crates.io. It installs `diskuse16x` without the `du16x` short name:

```sh
cargo install diskuse16x
```

**wget** instead of curl:

```sh
diskuse16x_path=$(wget -qO- https://github.com/engrmnaveed/diskuse16x/releases/latest/download/install.sh | sh -s -- --shell-path) && [ -n "$diskuse16x_path" ] && export PATH="$diskuse16x_path" && unset diskuse16x_path
```

ARM64 packages, Fish, version pinning and checksums are in the [installation guide](docs/install.md#install-a-linux-package).

</details>

### Pro is free too

- **Mac app:** turn on **Settings → Pro features**. It's the same app, so there's nothing else to install.
- **Terminal:** add `--pro` after `sh -s --` in the install command. With Homebrew, install `du16x-pro`, and with Cargo, add `--features pro`.

The [installation guide](docs/install.md) also covers updating, uninstalling, verifying downloads, and [Full Disk Access](docs/install.md#full-disk-access), which lets DiskUse16x see folders macOS protects.

## Get started

**In the Mac app:**

1. Open **DiskUse16x** and click a disk, or drop a folder onto the window.
2. The biggest items come first, as a list, a treemap, or a donut chart. Open folders to drill down, or switch to **Largest Files**.
3. Select what you don't need and press ⌘⌫. After you confirm, it moves to the Trash. Space is freed when you empty the Trash.

[Mac app quick start →](docs/guide/mac-quick-start.md)

**In the terminal:**

```sh
du16x                # explore the folder you're in
du16x ~/Downloads    # or any other folder
```

Use the arrow keys and Enter to open folders, `/` to filter, and `f` for the largest files. Press Space to mark items and `d` to move them to the Trash after you confirm. `?` lists every key.

[Terminal quick start →](docs/guide/terminal-quick-start.md)

## Basic and Pro, both free

DiskUse16x comes in two free, open-source editions built from this repository. **Basic** shows what is using your space and moves what you choose to the Trash, and stays light enough for remote servers. **Pro** adds deeper analysis.

| | Basic | Pro adds |
|---|---|---|
| **Browse** | Folder list, treemap and donut on the Mac, the terminal explorer, largest files, filter, sort, apparent size, excludes | Modified dates, file types, owners on shared servers (CLI), a treemap in the terminal |
| **Free space** | Move to Trash after you confirm, rescan a folder | Cleanup suggestions, duplicates found when you ask, exclusive size that leaves out clones and hard links, Explain Disk Space for what a scan can't see |
| **Keep and compare** | Export and open scans in ncdu's format, `diskuse16x volumes` | Scan history, Compare, Build Footprint receipts, an HTML report |
| **Mac only** | | A menu-bar free-space monitor with low-space alerts, several windows |

[DiskUse16x Pro in the user guide](docs/guide/pro.md) shows each Pro feature, and the [Pro CLI reference](docs/cli-pro.md) lists its commands.

## Why DiskUse16x

- **Honest sizes.** It ranks by allocated size, the space files really take on disk, as Finder's Get Info does. Hard-linked files count once, and [How totals are counted](#how-totals-are-counted) covers clones, snapshots and cloud files.
- **Safe by design.** Scans read names and sizes, never what's inside your files. The only change DiskUse16x makes is moving what you choose to the Trash, after you confirm. Pro's duplicate finder reads file contents only when you ask it to.
- **Fast on big disks.** It reads metadata on up to 8 threads and shows the first levels while deeper folders are still scanning.
- **At home on servers.** The terminal explorer is a single static executable on Linux. It writes plain text and JSON for scripts, and can scan a server over `ssh` for you to browse on your own computer.
- **Private.** It works offline and needs no account.

## Scripts and servers

```sh
diskuse16x scan "$HOME/Downloads" --top 20
diskuse16x scan --top 10 --json > report.json
diskuse16x --exclude node_modules --exclude '*.log' ~/Projects
diskuse16x scan /mnt/archive --threads 1
ssh -C server diskuse16x scan / --export - | diskuse16x --import -
diskuse16x volumes
```

Exit code `0` means the scan completed, `2` means it returned partial results, and `1` means the scan could not start or complete. A partial JSON report carries its issues and totals on standard output. Pass `--threads 1` on hard disks and network filesystems, and `--read-only` to turn off Move to Trash. See the [CLI reference](docs/cli.md) and the [example report](docs/example-report.json). Flags, exit codes and the JSON schema [stay compatible within 1.x](docs/cli.md#stability-in-1x).

## How totals are counted

<details>
<summary>Allocated and apparent sizes, hard links, clones, cloud files, protected folders and partial scans</summary>

&nbsp;

- Allocated bytes come from filesystem metadata. A sparse file can have a large reported length and use very few disk blocks. Apparent sizes add up those reported lengths instead, under the same hard-link and cloud rules.
- Item counts include every file and folder inside a folder, counting each hard-linked file once. Excluded paths are skipped without being read and aren't counted.
- Sizes use decimal units, as Finder and System Settings do: 1 GB is 1,000,000,000 bytes. The Mac app's size tooltips and the CLI explorer's file details also show the exact byte count and the binary size in GiB, where 1 GiB is 1,073,741,824 bytes.
- Directory totals sum regular-file bytes within the scan. A hard-linked file contributes once. Symbolic links and mounts on other devices are skipped.
- On the macOS startup disk, both scanners count APFS firmlinked folders such as `/Users` at their visible paths and skip their duplicate paths under `/System/Volumes/Data`. A direct scan of the Data volume includes those folders.
- macOS scans keep cloud-only placeholders as references with zero counted bytes and leave cloud-only folders unexpanded. If a metadata call stalls in a known iCloud or File Provider directory, the scan skips the affected path and reports partial results.
- If a descendant cannot be inspected, the scan continues and marks its result as partial. Open the scan details to see which paths were affected.
- Folders the system won't let any app read, such as other apps' data or root-only system folders, are listed as protected rather than as errors. Their contents aren't counted. On macOS, [Full Disk Access](docs/install.md#full-disk-access) lets both apps read folders protected by privacy settings. Folders protected by System Integrity Protection stay unreadable.
- APFS clones can share blocks and snapshots can retain blocks. Scan totals can differ from volume usage and the amount of space reclaimed after deleting a file.
- Scan results reflect metadata observed during the traversal. Activity in the scanned folders can change results between runs.

</details>

## Build from source

Install the CLI with Rustup and Cargo from a source checkout. The toolchain file under `cli/` selects the compiler. Add `--features pro` for Pro.

```sh
(cd cli && cargo install --locked --path . --root "$HOME/.local")
"$HOME/.local/bin/diskuse16x" --help
```

Build and open the Mac app with Swift 6 or later:

```sh
open "$(scripts/package-macos.sh)"
```

## Contribute

Start with the [contributor guide](CONTRIBUTING.md) for the package layout, tests, and benchmark. See the [changelog](CHANGELOG.md) for what each release changed.

## About

DiskUse16x, formerly Space 16X, is a project by Muhammad Naveed Akram, developed under the [16X Brains](https://16xbrains.com/) banner. Coming from Space 16X? See [Upgrading from Space 16X](docs/install.md#upgrading-from-space-16x).

DiskUse16x is licensed under the [MIT License](LICENSE).
