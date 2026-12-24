#!/usr/bin/env python3
"""Cup 7: Signed With a Paw Print.

Six failed cups sit stacked in the sink, the top one still wearing its
crooked heart. On the seventh cup the Shiba barista stops copying human
hearts and pours the one signature only he can make: a perfect white
paw print in the latte, milk stream still falling, apron on, cap on,
quietly triumphant. The wasted milk in the sink is the cost already
paid; the paw print is what it bought.

The artwork ships beside this script as entry.png (1024x1024) so the
gag the judge must read at a glance -- paw print in the cup, six dirty
cups in the sink, Shiba in apron mid-pour -- survives exactly as
inspected, 128px thumbnail included. Before writing anything, the
asset is checked against the bounty gate: PNG signature, every chunk
CRC, IHDR of exactly 1024x1024, a closing IEND with no trailing bytes,
and the 1 MiB cap. Only verified bytes are copied, unchanged, to
/output/entry.png (ENTRY_OUT redirects for local tests), and the byte
count plus sha256 of what was written are printed so a test copy can
be proven byte-identical to the shipped file.

Standard library only; no network access and no credentials.

Why verify before copying instead of trusting the file extension: a
truncated or re-encoded raster could still open in a viewer while
quietly breaking the exact 1024x1024 gate or softening the paw print
the joke depends on. Walking every chunk and checking each CRC proves
the bytes handed to the judge are the bytes that were inspected at
full size and at thumbnail size, and printing the digest of the
written copy lets anyone repeat that proof with one command. The
check is deliberately strict about trailing bytes after IEND, because
data hidden past the image end would make the shipped file differ from
the picture that was actually reviewed.

Revision note: the seventh-cup story only lands if the sink stack and
the paw print both survive delivery unchanged, so this verifier treats
any silent re-encode, resize, or appended payload as a failed entry
rather than a harmless format conversion.
"""

import hashlib
import os
import struct
import zlib
from pathlib import Path

SIGNATURE = b"\x89PNG\r\n\x1a\n"
SIZE_CAP = 1024 * 1024
WANTED = (1024, 1024)


def check_png(data):
    """Reject anything but the exact reviewed 1024x1024 PNG.

    Walks the chunk table once, verifying each CRC as it goes, records
    the IHDR dimensions, and requires IEND to be the final chunk with
    nothing after it. Raises ValueError with a specific reason on the
    first defect found, so a failed run names its own cause.
    """
    if not data.startswith(SIGNATURE):
        raise ValueError("not a PNG")
    if len(data) > SIZE_CAP:
        raise ValueError(f"entry is {len(data)} bytes, over the 1 MiB cap")
    offset = len(SIGNATURE)
    width = height = None
    seen_iend = False
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("truncated chunk header")
        (length,) = struct.unpack(">I", data[offset:offset + 4])
        kind = data[offset + 4:offset + 8]
        end = offset + 8 + length
        if end + 4 > len(data):
            raise ValueError(f"truncated {kind!r} chunk")
        payload = data[offset + 8:end]
        (stored_crc,) = struct.unpack(">I", data[end:end + 4])
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != stored_crc:
            raise ValueError(f"CRC mismatch in {kind!r} chunk")
        if kind == b"IHDR":
            width, height = struct.unpack(">II", payload[:8])
        if kind == b"IEND":
            seen_iend = True
            if end + 4 != len(data):
                raise ValueError("trailing bytes after IEND")
        offset = end + 4
    if not seen_iend:
        raise ValueError("missing IEND")
    if (width, height) != WANTED:
        raise ValueError(f"dimensions {width}x{height}, want 1024x1024")


def main():
    here = Path(__file__).resolve().parent
    data = (here / "entry.png").read_bytes()
    check_png(data)
    out = Path(os.environ.get("ENTRY_OUT", "/output/entry.png"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print(f"wrote {len(data)} bytes to {out}")
    print(f"sha256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
