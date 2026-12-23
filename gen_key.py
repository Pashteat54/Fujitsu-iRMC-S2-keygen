#!/usr/bin/env python3
"""Fujitsu PRIMERGY iRMC S2 Advanced Pack license key generator.

Tested on: PRIMERGY TX150 S7 (D2759), iRMC S2 firmware 5.78A (base V3.10A8P2).

License key = base32 of a 16-byte AES-128-CBC ciphertext.
AES key     = HMAC-SHA1(key=X, msg=T*4)[:16].
"""
import argparse
import base64
import hashlib
import hmac
import struct

from Crypto.Cipher import AES

IV = bytes.fromhex("00000000000000000000000009080706")

# 16-byte message template: 'SE000001' + 01 01 + hdr[0x5c..0x5f] + hdr[0x53..0x54]
# (descriptor at file offset 0x48 of the 5.78A / TX150 S7 firmware image)
DEFAULT_T = bytes.fromhex("5345303030303031010180280000ffff")

# ConfigSpace offset 0x10C7 (stock/unprovisioned value = 01 02 03 04 repeated)
DEFAULT_X = bytes.fromhex("01020304010203040102030401020304")


def make_key(x=DEFAULT_X, t=DEFAULT_T, duration=0, mask1=0, mask2=0xFFFF, license_id=1):
    aes_key = hmac.new(x, t * 4, hashlib.sha1).digest()[:16]
    plain = (
        b"SE01"
        + struct.pack("<I", duration)  # added to current time counter
        + struct.pack("<H", mask1)     # features valid until expiry
        + struct.pack("<H", mask2)     # permanent features (bit 0 = Advanced Pack)
        + struct.pack("<I", license_id)
    )
    ct = AES.new(aes_key, AES.MODE_CBC, IV).encrypt(plain)
    s = base64.b32encode(ct).decode().rstrip("=")
    return "-".join(s[i:i + 4] for i in range(0, len(s), 4))


def main():
    ap = argparse.ArgumentParser(description="Generate an iRMC S2 Advanced Pack license key")
    ap.add_argument("--x", help="16-byte ConfigSpace[0x10C7] value, hex (default: stock)")
    ap.add_argument("--t", help="16-byte message template T, hex (default: firmware 5.78A)")
    ap.add_argument("--duration", type=lambda v: int(v, 0), default=0,
                    help="license duration units (default 0; 0xFFFFFFFF = revoke)")
    ap.add_argument("--mask1", type=lambda v: int(v, 0), default=0,
                    help="time-limited feature mask (default 0)")
    ap.add_argument("--mask2", type=lambda v: int(v, 0), default=0xFFFF,
                    help="permanent feature mask (default 0xFFFF)")
    ap.add_argument("--id", dest="license_id", type=lambda v: int(v, 0), default=1,
                    help="license id (default 1)")
    args = ap.parse_args()

    x = bytes.fromhex(args.x.replace("-", "").replace(" ", "")) if args.x else DEFAULT_X
    t = bytes.fromhex(args.t.replace("-", "").replace(" ", "")) if args.t else DEFAULT_T
    if len(x) != 16 or len(t) != 16:
        ap.error("X and T must be 16 bytes (32 hex chars)")

    print(make_key(x, t, args.duration, args.mask1, args.mask2, args.license_id))


if __name__ == "__main__":
    main()
