# cutest-dog-picture-showdown — entry program for make.fun's Cutest Dog Picture Showdown.
#
# The artwork itself (entry.png: a golden retriever puppy, head tilted,
# big glossy eyes looking up at a tiny red strawberry balanced on its nose,
# cream knitted collar, warm golden-hour light, clean soft cream background)
# is committed next to this file. My job here is small but strict: check
# the image really is what the competition allows — a whole PNG or JPEG,
# at most 1 MiB, exactly 1024x1024 pixels — and only then copy it to the
# output directory. If anything is off I fail loudly with exit code 1
# instead of handing in a broken entry.
#
# Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# Python 3.13, standard library only.

import hashlib
import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576  # 1 MiB, the competition's size cap
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
TARGET = os.path.join(OUT_DIR, "entry.png")


def fail(message):
    print(f"cutest-dog-picture-showdown: {message}", file=sys.stderr)
    sys.exit(1)


data = open(SOURCE, "rb").read()

# --- how big is the file? -------------------------------------------------
if len(data) == 0:
    fail("entry.png is empty")
if len(data) > MAX_BYTES:
    fail(f"entry.png is {len(data)} bytes, over the {MAX_BYTES}-byte cap")

# --- what format is it, really? (trust the magic bytes, not the name) -----
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"
is_png = data[:8] == PNG_MAGIC
is_jpeg = len(data) >= 3 and data[:3] == JPEG_MAGIC
if not is_png and not is_jpeg:
    fail("entry.png starts with neither the PNG nor the JPEG signature")

# --- what size is the picture? --------------------------------------------
width = height = None
if is_png:
    if len(data) < 24 or data[12:16] != b"IHDR":
        fail("PNG is missing its IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
else:
    # JPEG: walk the markers until a Start Of Frame block gives dimensions.
    pos = 2
    while pos + 9 <= len(data):
        if data[pos] != 0xFF:
            fail("JPEG marker stream is corrupt")
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            break
        if marker == 0xD8 or marker == 0x01 or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        seg_len = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        pos += 2 + seg_len
    if width is None:
        fail("could not find a JPEG Start Of Frame block")

if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
    fail(f"entry.png is {width}x{height}, expected "
         f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}")

# --- hand it in ------------------------------------------------------------
os.makedirs(OUT_DIR, exist_ok=True)
shutil.copyfile(SOURCE, TARGET)

# --- prove the copy is byte-identical to the verified source --------------
source_hash = hashlib.sha256(data).hexdigest()
copied = open(TARGET, "rb").read()
if hashlib.sha256(copied).hexdigest() != source_hash:
    fail(f"{TARGET} differs from the verified source after copying")
print(f"cutest-dog-picture-showdown: wrote {TARGET} "
      f"({len(data)} bytes, {width}x{height}, sha256 {source_hash[:16]}...)")
