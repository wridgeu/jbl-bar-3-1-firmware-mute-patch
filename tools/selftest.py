"""Self-test for patch.py and hui.py: known outputs for Bar 3.1 V49 and Bar 2.1 V48, SHA256SUMS, and refusals.

  uv run tools/selftest.py
"""

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

import hui
import patch

ROOT = Path(__file__).resolve().parent.parent
ORIG_31 = ROOT / "firmware/bar-3.1/original/JBLBAR3_1.HUI"
PATCHED_31 = ROOT / "firmware/bar-3.1/patched/fix-A/JBLBAR3_1.HUI"
ORIG_21 = ROOT / "firmware/bar-2.1/original/JBLBAR2_1.HUI"

BUILDS_31 = {  # patch.py arguments -> SHA-256 of the output (Bar 3.1 V49)
    (): "9238994226eb5a4d9bdd22d066f8ea17885997f3700eefd0899ac661ca06f395",  # fix-A, published
    ("60", "--silence", "0x7fffffff"): "ee2d0f239269d1a8bd841b385f04a1d5dcf7bd3e690892753da42a95e7613f89",  # fix B
    ("10", "--silence", "0x7fffffff"): "865ad5fd285bce903bd586e5cd73700f5d6fb4176799a143c96e814aca1e78b1",  # A + B
    ("60", "--ignore-silence"): "317f6e101ea4c17978b90ad0ba7fb7e38d01c35d924b5a6df2e1c2e5af0d17a9",  # fix C
    ("20", "--ignore-silence"): "b1cd6ca6b6b5e45038644bd93e9dc391db372340941f3ac0bdcc3a8799ffc808",  # A+C, published
    ("60", "--skip-silence-mute"): "6dbc348318d530e5b02d10437ad537e8068516c6c8f5106efe9cd9d4812b95ad",  # fix D
    ("20", "--silence", "57600000", "--ignore-silence", "--skip-silence-mute"): (
        "32a7c939ffa8b927749ff4c5541f680a8eb95e49ad3524aec1ec29c5789b58d0"  # fix-A20+B+C+D, published
    ),
    ("30", "--silence", "57600000", "--ignore-silence", "--skip-silence-mute"): (
        "8ae8ea4c0cca7521340937e45d98f97f6f95778433a03f07be38f8dd1b57337f"  # fix-A30+B+C+D, published
    ),
    ("1", "--ignore-silence", "--skip-silence-mute"): (
        "27d2e306ad332c4dd669a7eecf957d93c26c342ad64d44b97456b2806e05ba9d"  # A(1) + C + D (LOG_EXTRA fallback)
    ),
    ("60",): patch.BAR_3_1.sha256,  # stock: identical to the original
    ("60", "--silence", "0xbb80"): patch.BAR_3_1.sha256,
}

BUILDS_21 = {  # patch.py arguments -> SHA-256 of the output (Bar 2.1 V48)
    ("60", "--silence", "960000", "--skip-silence-mute"): (
        "57d1193962e05415c36f18ccc08f050788f901d481149da3ff0f9572df41a8ea"  # fix-B10s+D, published
    ),
    ("30", "--silence", "57600000", "--skip-silence-mute"): (
        "27aae5b994cac45d2d56db69d7616e01619343fa385691e2802ff25ea52f2e63"  # fix-A30+B+D, published
    ),
    ("30", "--silence", "57600000", "--ignore-silence", "--skip-silence-mute"): (
        "336d38ff7644e71e96108af1296b4dac6ff4c747b32786fca738a2e13525d46b"  # fix-A30+B+C+D, published
    ),
    ("60",): patch.BAR_2_1.sha256,  # stock: identical to the original
    ("60", "--silence", "0xbb80"): patch.BAR_2_1.sha256,
}

failures = []


def check(ok: bool, what: str) -> None:
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        failures.append(what)


def run(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=ROOT)


def refusal(fn, *args) -> str:
    """The error message fn exits with, or "" if it does not refuse."""
    try:
        fn(*args)
    except SystemExit as e:
        return str(e)
    return ""


with tempfile.TemporaryDirectory() as tmp:
    out31 = Path(tmp) / "JBLBAR3_1.HUI"
    for args, sha in BUILDS_31.items():
        r = run("tools/patch.py", ORIG_31, out31, *args)
        ok = r.returncode == 0 and hashlib.sha256(out31.read_bytes()).hexdigest() == sha
        check(ok, f"bar31 build {' '.join(args) or 'default'}")
    out21 = Path(tmp) / "JBLBAR2_1.HUI"
    for args, sha in BUILDS_21.items():
        r = run("tools/patch.py", ORIG_21, out21, *args)
        ok = r.returncode == 0 and hashlib.sha256(out21.read_bytes()).hexdigest() == sha
        check(ok, f"bar21 build {' '.join(args) or 'default'}")

    refusals = [  # (patch.py arguments, what, text the error must contain)
        ((PATCHED_31, out31), "an already patched file", "not a supported original"),
        ((ROOT / "README.md", out31), "a non-.HUI file", "not a supported original"),
        ((ORIG_31, out31, "0"), "0 ticks", "1..63"),
        ((ORIG_31, out31, "64"), "64 ticks", "1..63"),
        ((ORIG_31, out31, "10", "--silence", "0"), "threshold 0", "no audio"),
        ((ORIG_31, out31, "10", "--silence", "0x80000000"), "a threshold above 0x7fffffff", "1..0x7fffffff"),
        ((ORIG_31, ORIG_31), "overwriting the original in place", "must not overwrite"),
        ((ORIG_31, out31, "--model", "bar21"), "mismatched --model bar21 for Bar 3.1", "not JBL Bar 2.1"),
        ((ORIG_21, out21, "--model", "bar31"), "mismatched --model bar31 for Bar 2.1", "not JBL Bar 3.1"),
    ]
    for args, what, says in refusals:
        r = run("tools/patch.py", *args)
        check(r.returncode != 0 and r.stderr.startswith("error:") and says in r.stderr, f"refuses {what}: '{says}'")

    bad = bytearray(ORIG_31.read_bytes())
    bad[0x1000] ^= 1
    (Path(tmp) / "bad.HUI").write_bytes(bad)
    check(run("tools/hui.py", "check", Path(tmp) / "bad.HUI").returncode != 0, "hui.py check catches a flipped bit")

# Verify every published file listed in SHA256SUMS (hashes and container checksums)
for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
    expected, rel = line.split("  ", 1)
    p = ROOT / rel
    raw = p.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == expected, f"SHA256SUMS matches {rel}")
    if p.suffix == ".HUI":
        check(not hui.check(raw), f"hui.check OK for {rel}")

# In-process checks for both models
for model, orig_path in ((patch.BAR_3_1, ORIG_31), (patch.BAR_2_1, ORIG_21)):
    d = orig_path.read_bytes()
    body = {i: d[off : off + sz] for i, _, off, sz, _, _ in hui.parts(d)}
    for site in (model.sites[1], model.ignore_site, model.silence_mute_site):
        part0 = bytearray(body[0])
        part0[site - model.base] ^= 1
        msg = refusal(patch.patch_part0, bytes(part0), 10, True, True, model)
        check(f"{site:#x}" in msg, f"{model.key} patch_part0 refuses a change at {site:#x}")
    for o in (model.silence_sites[0], model.silence_sites[-1] - 4):
        part2 = bytearray(body[2])
        part2[o + 3] ^= 1
        check(
            refusal(patch.set_silence, bytes(part2), 0x7FFFFFFF, model) != "",
            f"{model.key} set_silence refuses a change at part 2 {o:#x}",
        )
    check(hui.repack(d, {}) == d, f"{model.key} hui.repack without changes gives the original")

d31 = ORIG_31.read_bytes()
bad = bytearray(d31)
bad[0x14] ^= 1
check(hui.check(bytes(bad)) == ["file checksum"], "hui.check finds a wrong file checksum alone")
_, _, off1, _, _, _ = list(hui.parts(d31))[1]
bad = bytearray(d31)
bad[off1] ^= 1
bad[0x14:0x18] = b"\0" * 4  # recompute the file checksum, so only part 1's checksum is wrong
bad[0x14:0x18] = hui.neg_sum32(bytes(bad)).to_bytes(4, "little")
check(hui.check(bytes(bad)) == ["part 1: checksum"], "hui.check finds a wrong part checksum alone")

check(patch.sum16(b"\x01\x02\x03\x04\xff") == 0x0201 + 0x0403, "patch.sum16 ignores an odd trailing byte")
check(
    all(
        hui.unscramble(bytes(range(n))) == bytes(b ^ hui.key(i) for i, b in enumerate(range(n)))
        for n in (0, 1, 127, 128, 129, 255)
    ),
    "hui.unscramble matches per-byte XOR across block boundaries",
)
try:
    list(hui.parts(b"HUI "))
    check(False, "hui.parts refuses truncated header")
except ValueError:
    check(True, "hui.parts refuses truncated header")

print(f"{len(failures)} failed" if failures else "all passed")
sys.exit(1 if failures else 0)
