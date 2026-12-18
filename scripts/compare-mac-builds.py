#!/usr/bin/env python3
"""Checks that a signed DiskUse16x app is an unsigned build plus a signature.

    scripts/compare-mac-builds.py SIGNED BUILT      compares two copies of DiskUse16x.app
    scripts/compare-mac-builds.py --self-test APP   on macOS: signs copies of APP ad hoc,
                                                    changes others, and checks the answers

The owner signs the app that GitHub Actions built from the release tag, and Finish release
publishes it only when this says both are the same build. SIGNED may differ from BUILT in
its signature only:

- Contents/_CodeSignature/CodeResources, the resource seal, and Contents/CodeResources, the
  notarization ticket that stapler adds
- in the executable, for each architecture, the signature at the end of the slice and the
  three header fields that hold its size: the signature's own size, and the size of the
  __LINKEDIT segment, which contains it, in the file and in memory

Everything else must match byte for byte. It only reads the two apps and never runs them.
Exits 0 when they're the same build, 1 when they differ, with one line saying where, and 2
for a usage error.
"""

import os
import shutil
import stat
import struct
import subprocess
import sys
import tempfile

EXECUTABLE = "Contents/MacOS/DiskUse16x"
SEAL = "Contents/_CodeSignature/CodeResources"
TICKET = "Contents/CodeResources"
ARCHITECTURES = {0x01000007: "x86_64", 0x0100000C: "arm64"}

FAT_MAGIC = 0xCAFEBABE
MACHO_64_MAGIC = 0xFEEDFACF
LC_SEGMENT_64 = 0x19
LC_CODE_SIGNATURE = 0x1D


class Difference(Exception):
    pass


def files(app):
    """Every path in the app, relative to it, with its kind. Only files and folders are expected."""
    found = {}
    for folder, folders, names in os.walk(app):
        for name in folders + names:
            path = os.path.join(folder, name)
            relative = os.path.relpath(path, app)
            mode = os.lstat(path).st_mode
            if stat.S_ISDIR(mode):
                found[relative] = "folder"
            elif stat.S_ISREG(mode):
                found[relative] = "program" if mode & 0o111 else "file"
            else:
                raise Difference(f"{relative} is neither a file nor a folder")
    return found


def read(app, relative):
    with open(os.path.join(app, relative), "rb") as file:
        return file.read()


def unsigned_slice(data, name):
    """A thin 64-bit Mach-O file without its signature, the sizes that depend on it set to zero."""
    data = bytearray(data)
    if len(data) < 32 or struct.unpack_from("<I", data)[0] != MACHO_64_MAGIC:
        raise Difference(f"the {name} part of the executable isn't 64-bit Mach-O")
    commands, commands_size = struct.unpack_from("<II", data, 16)
    offset, end = 32, 32 + commands_size
    linkedit = signature = None
    for _ in range(commands):
        if offset + 8 > end or end > len(data):
            raise Difference(f"the {name} part of the executable has broken load commands")
        command, size = struct.unpack_from("<II", data, offset)
        if size < 8 or offset + size > end:
            raise Difference(f"the {name} part of the executable has broken load commands")
        if command == LC_SEGMENT_64 and data[offset + 8 : offset + 24].rstrip(b"\0") == b"__LINKEDIT":
            linkedit = offset
        elif command == LC_CODE_SIGNATURE:
            signature = offset
        offset += size
    if linkedit is None or signature is None:
        raise Difference(f"the {name} part of the executable has no signature")
    start, length = struct.unpack_from("<II", data, signature + 8)
    segment_start, segment_length = struct.unpack_from("<QQ", data, linkedit + 40)
    # The signature must be the last thing in the file, so that nothing can hide behind it.
    if start < end or start + length != len(data) or segment_start + segment_length != len(data):
        raise Difference(f"the {name} part of the executable doesn't end with its signature")
    struct.pack_into("<Q", data, linkedit + 32, 0)  # the size of __LINKEDIT in memory
    struct.pack_into("<Q", data, linkedit + 48, 0)  # and in the file
    struct.pack_into("<I", data, signature + 12, 0)  # the size of the signature
    return bytes(data[:start])


def unsigned_slices(data):
    """The universal executable's slices by architecture, each without its signature."""
    if len(data) < 8 or struct.unpack_from(">I", data)[0] != FAT_MAGIC:
        raise Difference("the executable isn't universal")
    count = struct.unpack_from(">I", data, 4)[0]
    if count != len(ARCHITECTURES) or len(data) < 8 + 20 * count:
        raise Difference("the executable doesn't hold exactly two architectures")
    slices, position = {}, 8 + 20 * count
    for index in range(count):
        cpu, subtype, start, length, _ = struct.unpack_from(">IIIII", data, 8 + 20 * index)
        name = ARCHITECTURES.get(cpu)
        if name is None or name in slices:
            raise Difference("the executable holds an unexpected architecture")
        if start < position or start + length > len(data) or any(data[position:start]):
            raise Difference("the executable holds something between its architectures")
        slices[name] = (subtype, unsigned_slice(data[start : start + length], name))
        position = start + length
    if position != len(data):
        raise Difference("the executable holds something after its architectures")
    return slices


def compare(signed, built):
    """Raises Difference unless the signed app is the built app plus a signature."""
    signed_files, built_files = files(signed), files(built)
    for found in (signed_files, built_files):
        if found.get(EXECUTABLE) != "program":
            raise Difference(f"{EXECUTABLE} is missing")
        if found.pop(SEAL, None) != "file":
            raise Difference(f"{SEAL} is missing")
    if signed_files.pop(TICKET, "file") != "file":
        raise Difference(f"{TICKET} isn't a plain file")
    for relative in sorted(signed_files.keys() | built_files.keys()):
        if signed_files.get(relative) != built_files.get(relative):
            raise Difference(f"{relative} is in one of them only, or of another kind")
        if signed_files[relative] == "folder" or relative == EXECUTABLE:
            continue
        if read(signed, relative) != read(built, relative):
            raise Difference(f"{relative} differs")
    signed_slices, built_slices = (unsigned_slices(read(app, EXECUTABLE)) for app in (signed, built))
    for name in ARCHITECTURES.values():
        if signed_slices[name] != built_slices[name]:
            raise Difference(f"the {name} part of the executable differs")


def answer(signed, built):
    try:
        compare(signed, built)
    except (Difference, OSError, struct.error) as error:
        return str(error) or type(error).__name__
    return None


def self_test(app):
    """Signatures of several sizes must not matter, and any other change must."""

    def sign(copy, *options):
        command = ["codesign", "--force", "--sign", "-", *options, copy]
        subprocess.run(command, check=True, capture_output=True)

    def change(relative, offset=None):
        def edit(copy):
            path = os.path.join(copy, relative)
            data = bytearray(read(copy, relative))
            data[len(data) // 2 if offset is None else offset] ^= 1
            with open(path, "wb") as file:
                file.write(data)

        return edit

    def add(relative):
        def edit(copy):
            with open(os.path.join(copy, relative), "w", encoding="utf-8") as file:
                file.write("extra\n")

        return edit

    def append(copy):
        with open(os.path.join(copy, EXECUTABLE), "ab") as file:
            file.write(b"extra")

    # One byte of code in each architecture: a quarter into its slice, far from the signature.
    data = read(app, EXECUTABLE)
    code = {}
    for index in range(struct.unpack_from(">I", data, 4)[0]):
        cpu, _, start, length, _ = struct.unpack_from(">IIIII", data, 8 + 20 * index)
        code[ARCHITECTURES[cpu]] = start + length // 4

    failures = 0
    with tempfile.TemporaryDirectory() as work:
        # Entitlements as padding: a Developer ID signature is larger than an ad hoc one.
        padding = os.path.join(work, "padding.plist")
        with open(padding, "w", encoding="utf-8") as file:
            keys = "".join(f"<key>com.example.k{i:04}</key><string>{'x' * 40}</string>" for i in range(600))
            file.write(f'<?xml version="1.0" encoding="UTF-8"?><plist version="1.0"><dict>{keys}</dict></plist>')
        cases = [
            ("an untouched copy", True, lambda copy: None),
            ("the hardened runtime", True, lambda copy: sign(copy, "--options", "runtime")),
            ("a much larger signature", True, lambda copy: sign(copy, "--options", "runtime", "--entitlements", padding)),
            ("a stapled ticket", True, add(TICKET)),
            ("changed arm64 code", False, change(EXECUTABLE, code["arm64"])),
            ("changed x86_64 code", False, change(EXECUTABLE, code["x86_64"])),
            ("bytes after the executable", False, append),
            ("a changed Info.plist", False, change("Contents/Info.plist")),
            ("an extra file", False, add("Contents/Resources/extra.txt")),
            ("an extra file beside the seal", False, add("Contents/_CodeSignature/extra.txt")),
            ("a missing file", False, lambda copy: os.remove(os.path.join(copy, "Contents/Resources/AppIcon.icns"))),
            ("a file made executable", False, lambda copy: os.chmod(os.path.join(copy, "Contents/Info.plist"), 0o755)),
        ]
        for index, (name, same, edit) in enumerate(cases):
            # codesign clears out the seal's folder, so there signing again undoes the change.
            for resign in (False, True) if not same and "seal" not in name else (False,):
                copy = os.path.join(work, f"{index}-{resign}", "DiskUse16x.app")
                shutil.copytree(app, copy)
                edit(copy)
                if resign:
                    # A change signed over is still a change. Some leave nothing codesign accepts.
                    try:
                        sign(copy)
                    except subprocess.CalledProcessError:
                        continue
                why = answer(copy, app)
                if (why is None) != same:
                    print(f"self-test: {name}{', signed again' if resign else ''}: {why or 'taken for the same build'}")
                    failures += 1
    if failures:
        return 1
    print("Self-test: a signature doesn't matter, and every other change is found.")
    return 0


def main(arguments):
    if len(arguments) != 2:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    if arguments[0] == "--self-test":
        return self_test(arguments[1])
    why = answer(*arguments)
    if why:
        print(f"Not the same build: {why}.")
        return 1
    print("The same build, apart from the signature.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
