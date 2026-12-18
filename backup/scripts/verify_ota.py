#!/usr/bin/env python3
"""Replicate the device's m1_ota_finish() validation locally (no flashing)."""
import hashlib, struct, sys

OFF = 0x75000
LIMIT = 0x40000
CPU = 0x08088000
PRODUCT = b"PHICOMM_M1_EMW3080"
KERNEL_MD5 = bytes.fromhex("cd3618b81ca8cd26b43cac a885fbc9bf".replace(" ", ""))


def le32(b, o=0):
    return struct.unpack_from("<I", b, o)[0]


def le16(b, o=0):
    return struct.unpack_from("<H", b, o)[0]


def crc16(data):
    c = 0
    for byte in data:
        c ^= byte << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def verify(path):
    b = open(path, "rb").read()
    checks = []
    def ck(ok, name, extra=""):
        checks.append((bool(ok), name, extra))

    n = len(b)
    ck(OFF + 128 + 16 <= n <= OFF + LIMIT + 16, "OTA length/partition", str(n))
    h = b[OFF:OFF + 36]
    payload = le32(h)
    crc_hdr = le16(h, 4)
    crc_dup = le16(h, 6)
    magic = le32(h, 8)
    abi = le32(h, 16)
    pid = le32(h, 28)
    ck(crc_hdr == crc_dup, "CRC header duplicate", "%04x/%04x" % (crc_hdr, crc_dup))
    ck(120 <= payload <= LIMIT - 8, "payload range", str(payload))
    ck(n == OFF + 8 + payload + 16, "size == header payload", "%d vs %d" % (n, OFF + 8 + payload + 16))
    ck(magic == 0xC89346, "application magic", hex(magic))
    ck(abi == 3, "ABI version", str(abi))
    ck(CPU + 8 <= pid <= CPU + 8 + payload - len(PRODUCT), "product pointer range", hex(pid))
    prod = b[OFF + pid - CPU: OFF + pid - CPU + len(PRODUCT)]
    ck(prod == PRODUCT, "product string", repr(prod))
    crc_calc = crc16(b[OFF + 8:n - 16])
    ck(crc_calc == crc_hdr, "application CRC16", "%04x vs %04x" % (crc_calc, crc_hdr))
    km = hashlib.md5(b[:OFF]).digest()
    ck(km == KERNEL_MD5, "MiCO kernel MD5", km.hex())
    tail_calc = hashlib.md5(b[:n - 16]).digest()
    ck(tail_calc == b[n - 16:], "OTA tail MD5", tail_calc.hex())

    print("== %s ==" % path)
    for ok, name, extra in checks:
        print(("  PASS " if ok else "  FAIL ") + name + ("  " + extra if extra else ""))
    ok = all(x[0] for x in checks)
    print("RESULT:", "ALL_PASS" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    results = [verify(p) for p in sys.argv[1:]]
    sys.exit(0 if all(results) else 1)
