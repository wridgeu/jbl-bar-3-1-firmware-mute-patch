"""Build a patched JBL Bar 3.1 (V49) or JBL Bar 2.1 (V48) firmware that loses less sound after silence.

  uv run tools/patch.py firmware/bar-3.1/original/JBLBAR3_1.HUI build/fix-A/JBLBAR3_1.HUI [ticks] [options]
  uv run tools/patch.py firmware/bar-2.1/original/JBLBAR2_1.HUI build/fix-B+D/JBLBAR2_1.HUI \\
      60 --silence 960000 --skip-silence-mute

The soundbar model is detected automatically from the original firmware's SHA-256 (or enforced with --model).

Fix A (default): the stock firmware mutes for 60 ticks (10 ms each, so 0.6 s) at three places in the codec
monitor. This sets them to TICKS (or the ticks argument; 60 leaves them as they are).

Fix B (opt-in with --silence, experimental, part 2): sets the DSP's PCM silence threshold (stock 48000 samples,
~0.5 s at 48 kHz L+R) in the 8 configuration blocks that write it. After that many silent samples the DSP
enters Silent Input Data (muting itself) and reports "silent input" so the bar reboots it. A large value keeps
the DSP in PCM mode during pauses; 0 does the opposite (tested on Bar 3.1: no audio at all), so it is refused.

Fix C (opt-in with --ignore-silence, experimental, part 0): the bar ignores the DSP's "silent input" report
instead of muting and forgetting the stream, so it does not reboot the DSP when sound returns.

Fix D (opt-in with --skip-silence-mute, experimental, part 0; discovered on Bar 2.1 V48 in #1): skips the
codec monitor's mute(60, 8) on CS42528 DIGITAL SILENCE (plain zeros while still locked) and thereby also skips
the 20-tick (0.2 s) return mute(20, 13) when sound resumes. Signal flags (auto standby), codec UNLOCK mute and
format-change mute stay unchanged.

Fixes A, C and D change part 0. A few characters of a debug-only log text are then rewritten so that both
Sunplus checksums of part 0 come out unchanged
  - outer: 16-bit word sum of the scrambled part from +0x80 (stored at +0x10),
  - inner: 16-bit word sum of the unscrambled image from +0xd0 (stored at +0xa0 and +0xc0),
which keeps part 0's header byte-identical. hui.repack then fixes the container checksums. See NOTES.md.
"""

import argparse
import hashlib
import struct
import sys
from dataclasses import dataclass
from itertools import combinations, product
from pathlib import Path
from typing import NoReturn

import hui

# Mute length in ticks after the codec loses lock, reports digital silence, or sees a different signal. Stock: 60.
# Smaller = sound returns sooner but more clicks may be audible; 0 is not allowed (it means "mute until unmuted").
TICKS = 10

# DSP PCM silence threshold for fix B (experimental), or None to leave part 2 alone. Stock: 0xBB80 (48000).
# 0 is refused: on a real Bar 3.1 it made the DSP report silence at once, and no audio played.
SILENCE = None

# Fix C (experimental): True makes the bar ignore the DSP's "silent input" report. Stock: False.
IGNORE_SILENCE = False

# Fix D (experimental): True skips the codec monitor's digital-silence mute and its 20-tick return mute. Stock: False.
SKIP_SILENCE_MUTE = False

OLD = 0x2404003C  # addiu a0, zero, 60: the mute() timeout argument at each codec-monitor site
PRINTABLE = [c for c in range(0x20, 0x7F) if c not in b"%\\"]  # allowed replacements: printable, no format chars
SILENCE_CMD, SILENCE_STOCK = 0x81000008, 0xBB80
DSP_SILENCE_SITES = (0x10148, 0x103C0, 0x11AB0, 0x11B6C, 0x11F84, 0x12100, 0x1227C, 0x123F8)


@dataclass(frozen=True)
class Model:
    key: str
    display_name: str
    filename: str
    sha256: str
    base: int
    sites: tuple[int, int, int]  # codec unlock, digital silence, signal changed
    log: tuple[int, bytes]  # referenced once, as a debug printf format
    log_extra: tuple[int, bytes]  # fallback debug printf format (1 ref, used only if log alone cannot solve)
    ignore_site: int  # fix C: bne s0, v0, NO_DATA_IN -> bne s0, v0, epilogue
    ignore_old: int
    ignore_new: int
    silence_mute_site: int  # fix D: beqz v0, return_check -> b return_check
    silence_mute_old: int
    silence_mute_new: int
    silence_sites: tuple[int, ...] = DSP_SILENCE_SITES


BAR_3_1 = Model(
    key="bar31",
    display_name="JBL Bar 3.1 V49",
    filename="JBLBAR3_1.HUI",
    sha256="d5d014f18cfb17a4e4f65179cd14d024c7462f7a7c6fd78f65aaf704287bcaa6",
    base=0x88006000,
    sites=(0x8802B67C, 0x8802B90C, 0x8802BA38),
    log=(0x8805186C, b"codec:unlock,mute on"),
    log_extra=(0x880518A8, b"codec:un sample,mute"),
    ignore_site=0x880275A4,
    ignore_old=0x1602FFBD,  # bne s0, v0, 0x8802749c (NO DATA IN)
    ignore_new=0x1602FFA2,  # bne s0, v0, 0x88027430 (return)
    silence_mute_site=0x8802B904,
    silence_mute_old=0x1040FFDF,  # beqz v0, 0x8802b884
    silence_mute_new=0x1000FFDF,  # b 0x8802b884
)

BAR_2_1 = Model(
    key="bar21",
    display_name="JBL Bar 2.1 V48",
    filename="JBLBAR2_1.HUI",
    sha256="82b38af541e2210bb64589cb6b05a15c266fc887650825fbe602e2119ca2f670",
    base=0x88006000,
    sites=(0x8802AD0C, 0x8802AF28, 0x8802B054),
    log=(0x8805B3F0, b"codec:unlock,mute on"),
    log_extra=(0x8805B42C, b"codec:un sample,mute"),
    ignore_site=0x88026F04,
    ignore_old=0x1602FFBD,  # bne s0, v0, 0x88026dfc (NO DATA IN)
    ignore_new=0x1602FFA2,  # bne s0, v0, 0x88026d90 (return)
    silence_mute_site=0x8802AF20,
    silence_mute_old=0x1040FFDF,  # beqz v0, 0x8802aea0
    silence_mute_new=0x1000FFDF,  # b 0x8802aea0
)

MODELS = {m.key: m for m in (BAR_3_1, BAR_2_1)}
BY_SHA256 = {m.sha256: m for m in MODELS.values()}

# Bar 3.1 aliases kept for backwards compatibility with existing scripts/tests
V49_SHA256 = BAR_3_1.sha256
BASE = BAR_3_1.base
SITES = BAR_3_1.sites
LOG = BAR_3_1.log
LOG_EXTRA = BAR_3_1.log_extra
IGNORE_SITE = BAR_3_1.ignore_site
SILENCE_MUTE_SITE = BAR_3_1.silence_mute_site
SILENCE_SITES = BAR_3_1.silence_sites


def fail(msg: str) -> NoReturn:
    sys.exit(f"error: {msg}")


def sum16(b: bytes) -> int:
    """u32 sum of 16-bit LE words (Sunplus STK rule: any odd trailing byte is ignored)."""
    return sum(struct.unpack(f"<{len(b) // 2}H", b[: len(b) & ~1])) & 0xFFFFFFFF


def word(raw: bytes, o: int) -> int:
    """Unscrambled u32 at offset o of part 0."""
    return struct.unpack("<I", bytes(raw[o + k] ^ hui.key(o + k) for k in range(4)))[0]


def plain_sum(raw: bytes) -> int:
    """Inner checksum: 16-bit word sum of the unscrambled image from 0xd0 to 0x80 + the length stored at 0xc4."""
    p = hui.unscramble(raw)
    return sum16(p[0xD0 : 0x80 + struct.unpack_from("<I", p, 0xC4)[0]])


def _solve_log(raw: bytearray, o0: int, text: bytes, d_raw: int, d_plain: int) -> list[tuple[int, int]] | None:
    """Find character rewrites inside text at offset o0 to add (d_raw, d_plain) to the raw and plain 16-bit sums.
    Tries 2 even + 2 odd letters first (meet in the middle), then bounded DP over all characters."""
    opt_cache: dict[int, list[tuple[int, int, int]]] = {}

    def opts(o: int) -> list[tuple[int, int, int]]:
        if o not in opt_cache:
            w = 0x100 if o % 2 else 1
            k = hui.key(o)
            ro = raw[o]
            po = ro ^ k
            opt_cache[o] = [(n ^ k, ((n ^ k) - ro) * w, (n - po) * w) for n in PRINTABLE]
        return opt_cache[o]

    def table(ps):
        t = {}
        for ch in product(*map(opts, ps)):
            t.setdefault((sum(c[1] for c in ch), sum(c[2] for c in ch)), [c[0] for c in ch])
        return t

    letters = [o0 + i for i, c in enumerate(text) if chr(c).isalpha()]
    lo, hi = [o for o in letters if o % 2 == 0], [o for o in letters if o % 2]
    lo_min_r = min(c[1] for o in lo for c in opts(o)) * 2
    lo_max_r = max(c[1] for o in lo for c in opts(o)) * 2
    lo_min_p = min(c[2] for o in lo for c in opts(o)) * 2
    lo_max_p = max(c[2] for o in lo for c in opts(o)) * 2
    his = []
    for h in combinations(hi, 2):
        th = {
            k: v
            for k, v in table(h).items()
            if lo_min_r <= d_raw - k[0] <= lo_max_r and lo_min_p <= d_plain - k[1] <= lo_max_p
        }
        if th:
            his.append((h, th))
    if his:
        for los in combinations(lo, 2):
            t = table(los)
            for h, th in his:
                for (r, p), new in th.items():
                    hit = t.get((d_raw - r, d_plain - p))
                    if hit:
                        return list(zip(los + h, hit + new, strict=True))

    def reach(
        ps: list[int], lo_r: int, hi_r: int, lo_p: int, hi_p: int
    ) -> dict[tuple[int, int], list[tuple[int, int]]]:
        """Reachable (raw change, plain change) within [lo_r..hi_r] x [lo_p..hi_p] -> fewest rewrites."""
        pos_opts = [(o, opts(o)) for o in ps]
        n = len(pos_opts)
        rem_min_r, rem_max_r = [0] * (n + 1), [0] * (n + 1)
        rem_min_p, rem_max_p = [0] * (n + 1), [0] * (n + 1)
        for i in range(n - 1, -1, -1):
            os = pos_opts[i][1]
            rem_min_r[i] = rem_min_r[i + 1] + min(c[1] for c in os)
            rem_max_r[i] = rem_max_r[i + 1] + max(c[1] for c in os)
            rem_min_p[i] = rem_min_p[i + 1] + min(c[2] for c in os)
            rem_max_p[i] = rem_max_p[i + 1] + max(c[2] for c in os)
        s: dict[tuple[int, int], list[tuple[int, int]]] = {(0, 0): []}
        for i, (o, os) in enumerate(pos_opts):
            mnr, mxr = lo_r - rem_max_r[i + 1], hi_r - rem_min_r[i + 1]
            mnp, mxp = lo_p - rem_max_p[i + 1], hi_p - rem_min_p[i + 1]
            nxt: dict[tuple[int, int], list[tuple[int, int]]] = {
                k: v for k, v in s.items() if mnr <= k[0] <= mxr and mnp <= k[1] <= mxp
            }
            for (r, p), path in s.items():
                ln = len(path) + 1
                for b, dr, dp in os:
                    nr, np_ = r + dr, p + dp
                    if mnr <= nr <= mxr and mnp <= np_ <= mxp:
                        k = (nr, np_)
                        if k not in nxt or len(nxt[k]) > ln:
                            nxt[k] = path + [(o, b)]
            s = nxt
        return s

    every = range(o0, o0 + len(text))
    even_ps = [o for o in every if o % 2 == 0]
    odd_ps = [o for o in every if o % 2]

    # Try 0 odd rewrites first (matches the first entry (0, 0) in unpruned hi_s, keeping existing outputs identical)
    hit = reach(even_ps, d_raw, d_raw, d_plain, d_plain).get((d_raw, d_plain))
    if hit is not None:
        return hit

    ev_min_r = sum(min(c[1] for c in opts(o)) for o in even_ps)
    ev_max_r = sum(max(c[1] for c in opts(o)) for o in even_ps)
    ev_min_p = sum(min(c[2] for c in opts(o)) for o in even_ps)
    ev_max_p = sum(max(c[2] for c in opts(o)) for o in even_ps)
    hi_s = reach(odd_ps, d_raw - ev_max_r, d_raw - ev_min_r, d_plain - ev_max_p, d_plain - ev_min_p)
    for (r, p), path in hi_s.items():
        if r == 0 and p == 0:
            continue
        tr, tp = d_raw - r, d_plain - p
        hit = reach(even_ps, tr, tr, tp, tp).get((tr, tp))
        if hit is not None:
            return hit + path
    return None


def compensate(raw: bytearray, d_raw: int, d_plain: int, model: Model = BAR_3_1) -> None:
    """Undo sum changes of the scrambled (d_raw) and unscrambled (d_plain) data at once by rewriting characters
    of the debug log text model.log (and, only if model.log alone has no solution, 1 character of model.log_extra)."""
    addr, text = model.log
    o0 = addr - model.base
    if bytes(raw[o0 + i] ^ hui.key(o0 + i) for i in range(len(text))) != text:
        fail("log text not found (wrong firmware?)")
    if d_raw == d_plain == 0:
        return
    sol = _solve_log(raw, o0, text, d_raw, d_plain)
    if sol is not None:
        for o, b in sol:
            raw[o] = b
        return

    # Fallback: tweak one even character of model.log_extra (also a single-ref debug printf string), trying candidates
    # that bring the remaining (d_raw, d_plain) closest to zero first so _solve_log succeeds immediately.
    addr2, text2 = model.log_extra
    o1 = addr2 - model.base
    if bytes(raw[o1 + i] ^ hui.key(o1 + i) for i in range(len(text2))) != text2:
        fail("fallback log text not found (wrong firmware?)")
    cands = []
    for o in [o1 + i for i in range(len(text2)) if (o1 + i) % 2 == 0]:
        k = hui.key(o)
        ro, po = raw[o], raw[o] ^ k
        for n in PRINTABLE:
            b = n ^ k
            if b != ro:
                nr, np_ = d_raw - (b - ro), d_plain - (n - po)
                cands.append((abs(nr) + abs(np_), o, b, nr, np_))
    for _, o, b, nr, np_ in sorted(cands):
        sol = _solve_log(raw, o0, text, nr, np_)
        if sol is not None:
            raw[o] = b
            for pos, val in sol:
                raw[pos] = val
            return
    fail(f"no way to keep both checksums for this tick value (sum deltas {d_raw}, {d_plain}); try another")


def patch_part0(
    part0: bytes,
    ticks: int,
    ignore_silence: bool,
    skip_silence_mute: bool = False,
    model: Model = BAR_3_1,
) -> bytes:
    """Fix A (codec-monitor mute timeouts), fix C (ignore DSP "silent input") and fix D (skip codec digital-silence
    mute), keeping both Sunplus checksums of part 0."""
    raw = bytearray(part0)
    stock = {s - model.base: OLD for s in model.sites} | {
        model.ignore_site - model.base: model.ignore_old,
        model.silence_mute_site - model.base: model.silence_mute_old,
    }
    for o, w in stock.items():
        if word(raw, o) != w:
            fail(f"{model.base + o:#x}: expected {w:#010x}, found {word(raw, o):#010x}")
    before, before_p = sum16(raw[0x80:]), plain_sum(raw)
    if before != struct.unpack_from("<I", raw, 0x10)[0] or [word(raw, 0xA0), word(raw, 0xC0)] != [before_p] * 2:
        fail("part 0 checksums are not as expected")
    # When fix D skips the digital-silence branch, sites[1] is unreachable; leave it at stock.
    active_sites = (model.sites[0], model.sites[2]) if skip_silence_mute else model.sites
    new = {s - model.base: OLD & 0xFFFF0000 | ticks for s in active_sites}  # timeout is the instruction's low halfword
    if ignore_silence:
        new[model.ignore_site - model.base] = model.ignore_new
    if skip_silence_mute:
        new[model.silence_mute_site - model.base] = model.silence_mute_new
    for o, w in new.items():
        raw[o : o + 4] = bytes(b ^ hui.key(o + k) for k, b in enumerate(struct.pack("<I", w)))
    compensate(raw, before - sum16(raw[0x80:]), before_p - plain_sum(raw), model=model)
    if sum16(raw[0x80:]) != before or plain_sum(raw) != before_p:
        fail("checksum compensation went wrong")
    return bytes(raw)


def set_silence(part2: bytes, value: int, model: Model = BAR_3_1) -> bytes:
    """Fix B: write value into every silence-threshold command of the DSP image."""
    p = bytearray(part2)
    cmds = [o for o in range(0, len(p), 4) if struct.unpack_from(">I", p, o)[0] == SILENCE_CMD]
    if [o + 4 for o in cmds] != list(model.silence_sites):
        fail(f"part 2: silence threshold commands at {[hex(o) for o in cmds]}, expected 8 known ones")
    for o in model.silence_sites:
        if struct.unpack_from(">I", p, o)[0] != SILENCE_STOCK:
            fail(f"part 2 {o:#x}: silence threshold is not the stock {SILENCE_STOCK:#x}")
        struct.pack_into(">I", p, o, value)
    return bytes(p)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path, help="original JBLBAR3_1.HUI (V49) or JBLBAR2_1.HUI (V48)")
    ap.add_argument("dst", type=Path, help="output file; name it JBLBAR3_1.HUI or JBLBAR2_1.HUI on the USB stick")
    ap.add_argument("ticks", type=int, nargs="?", default=TICKS,
                    help=f"fix A: codec mute in 10 ms ticks, 1..63 (default {TICKS}; 60 = stock)")
    ap.add_argument("--model", choices=tuple(MODELS), default=None,
                    help="enforce soundbar model (bar31 or bar21); default: auto-detect from input SHA-256")
    ap.add_argument("--silence", type=lambda s: int(s, 0), default=SILENCE, metavar="N",
                    help="fix B (experimental): DSP silence threshold, 1..0x7fffffff samples (stock 48000)")
    ap.add_argument("--ignore-silence", action="store_true", default=IGNORE_SILENCE,
                    help="fix C (experimental): ignore the DSP's 'silent input' report")
    ap.add_argument("--skip-silence-mute", action="store_true", default=SKIP_SILENCE_MUTE,
                    help="fix D (experimental): skip codec digital-silence mute and its 20-tick return mute")
    a = ap.parse_args()
    if not 0 < a.ticks < 64:  # above 63 the log text cannot balance the checksums
        fail("ticks must be 1..63 (0 means mute until something unmutes)")
    if a.silence == 0:
        fail("--silence 0 makes the DSP report silence at once: tested on a Bar 3.1, it plays no audio at all")
    if a.silence is not None and not 0 < a.silence <= 0x7FFFFFFF:  # the DSP might compare it as signed
        fail("--silence must be 1..0x7fffffff")
    if a.src.resolve() == a.dst.resolve():
        fail("output path must not overwrite the original firmware")

    d = a.src.read_bytes()
    sha = hashlib.sha256(d).hexdigest()
    model = BY_SHA256.get(sha)
    if model is None:
        fail(f"{a.src} is not a supported original firmware (expected Bar 3.1 V49 or Bar 2.1 V48)")
    if a.model is not None and model.key != a.model:
        fail(f"{a.src} is {model.display_name}, not {MODELS[a.model].display_name}")
    if a.dst.name != model.filename:
        print(f"note: the updater only looks for {model.filename}; rename {a.dst.name} on the USB stick")

    body = {i: d[off : off + sz] for i, _, off, sz, _, _ in hui.parts(d)}
    bodies = {0: patch_part0(body[0], a.ticks, a.ignore_silence, a.skip_silence_mute, model=model)}
    if a.silence is not None:
        bodies[2] = set_silence(body[2], a.silence, model=model)
    new = hui.repack(d, bodies)
    if hui.check(new):
        fail("output fails its container checksums")
    a.dst.parent.mkdir(parents=True, exist_ok=True)
    a.dst.write_bytes(new)
    o = model.log[0] - model.base
    log = bytes(bodies[0][o + i] ^ hui.key(o + i) for i in range(len(model.log[1])))
    o2 = model.log_extra[0] - model.base
    log2 = bytes(bodies[0][o2 + i] ^ hui.key(o2 + i) for i in range(len(model.log_extra[1])))
    extra = f"; fallback log text {log2!r}" if log2 != model.log_extra[1] else ""
    changed = sum(x != y for x, y in zip(d, new, strict=True))
    silence = "stock" if a.silence is None else f"{a.silence:#x}"
    ignore = "ignored" if a.ignore_silence else "stock"
    skip_d = "skipped" if a.skip_silence_mute else "stock"
    print(f"{a.dst} ({model.display_name}): mute {a.ticks} ticks; DSP silence threshold {silence}; "
          f"silence report {ignore}; digital-silence mute {skip_d}; log text {log!r}{extra}; {changed} bytes changed")


if __name__ == "__main__":
    main()
