"""Writes BroodWar.mpq, a stand-in of 200 bytes for the disc archive (500 MB). psi only wants its version file; with no such archive psi waits for a CD forever."""
import struct, sys

T, seed = {}, 0x100001
for i in range(256):
    for k in range(5):
        seed = (seed * 125 + 3) % 0x2AAAAB; a = (seed & 0xFFFF) << 16
        seed = (seed * 125 + 3) % 0x2AAAAB; T[i + 256 * k] = a | seed & 0xFFFF


def hashed(s, kind):
    a, b = 0x7FED7FED, 0xEEEEEEEE
    for c in s.upper().encode():
        a = T[256 * kind + c] ^ (a + b) & 0xFFFFFFFF
        b = c + a + b + (b << 5) + 3 & 0xFFFFFFFF
    return a


def locked(words, key):
    b, out = 0xEEEEEEEE, []
    for w in words:
        b = b + T[0x400 + (key & 0xFF)] & 0xFFFFFFFF
        out.append(w ^ (key + b) & 0xFFFFFFFF)
        key = ((~key << 21) + 0x11111111 | key >> 11) & 0xFFFFFFFF
        b = w + b + (b << 5) + 3 & 0xFFFFFFFF
    return struct.pack("<%dI" % len(out), *out)


name, data = "rez\\CDversion.txt", b"0x11    // DATA FILE VERSION NUMBER (DWORD)\r\n"
slots = 4
table = [0xFFFFFFFF] * (4 * slots)
at = 4 * (hashed(name, 0) % slots)
table[at:at + 4] = [hashed(name, 1), hashed(name, 2), 0, 0]
hash_at = 32 + len(data); block_at = hash_at + 16 * slots; end = block_at + 16
with open(sys.argv[1], "wb") as f:
    f.write(struct.pack("<4sIIHHIIII", b"MPQ\x1a", 32, end, 0, 3, hash_at, block_at, slots, 1) + data)
    f.write(locked(table, hashed("(hash table)", 3)) + locked([32, len(data), len(data), 0x80000000], hashed("(block table)", 3)))
