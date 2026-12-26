#!/usr/bin/env python3
import os
import sys
import hashlib
import shutil
import struct

ARTWORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artwork.jpg")
MAX_SIZE = 1048576
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024


def fail(message):
    print("error: " + message, file=sys.stderr)
    sys.exit(1)


def validate_jpeg(path):
    with open(path, "rb") as handle:
        data = handle.read()

    if len(data) > MAX_SIZE:
        fail("file size %d bytes exceeds limit %d" % (len(data), MAX_SIZE))

    if len(data) < 2 or data[0:2] != b"\xff\xd8":
        fail("invalid JPEG header: missing SOI marker (expected FF D8 at start of file)")

    index = 2
    while index + 1 < len(data):
        marker = data[index:index + 2]
        if marker[0] != 0xFF:
            fail("invalid JPEG structure: expected 0xFF byte at offset %d" % index)
        if marker[1] == 0xD8:
            index += 2
            continue
        if marker[1] in (0xD9, 0xDA, 0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7):
            break
        if index + 4 > len(data):
            fail("invalid JPEG structure: truncated segment at offset %d" % index)
        length = struct.unpack(">H", data[index + 2:index + 4])[0]
        if marker[1] in (0xC0, 0xC1, 0xC2):
            if index + 9 > len(data):
                fail("invalid JPEG SOF segment: truncated")
            height = struct.unpack(">H", data[index + 5:index + 7])[0]
            width = struct.unpack(">H", data[index + 7:index + 9])[0]
            if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
                fail("JPEG dimensions %dx%d do not match required %dx%d" % (width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT))
            return data
        index += 2 + length

    fail("no JPEG SOF dimension marker found")


def main():
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(output_dir, exist_ok=True)

    if not os.path.exists(ARTWORK):
        fail("source artwork not found: " + ARTWORK)

    data = validate_jpeg(ARTWORK)

    digest = hashlib.sha256(data).hexdigest()
    destination = os.path.join(output_dir, "entry.png")
    shutil.copyfile(ARTWORK, destination)

    print("wrote %s (%d bytes, sha256 %s)" % (destination, len(data), digest))


if __name__ == "__main__":
    main()
