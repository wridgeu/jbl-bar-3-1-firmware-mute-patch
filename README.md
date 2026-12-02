<h1 align="center">JBL Bar 3.1 &amp; Bar 2.1 (2018–2020)</h1>

<p align="center">
  3.1-channel &amp; 2.1-channel soundbars with wireless subwoofer<br>
  <b>Unofficial firmware patches for the audio cut-out after silence</b>
</p>

Unofficial patches for the [**JBL Bar 3.1**](https://support.jbl.com/de/de/speakers/speakers-soundbars/JBL+BAR+3.1.html)
(firmware **V49**, `JBLBAR3_1.HUI`) and the sister **JBL Bar 2.1** (2018 original model, not the Deep Bass Mk2;
firmware **V48**, `JBLBAR2_1.HUI`). Not for any other JBL model.

**The problem:** after a pause or a moment of digital silence, the bar mutes and needs from 0.6 s to over a second before
sound comes back, and the display shows "PCM" each time ([Why this exists](#why-this-exists)).

**The fix:** pick a prebuilt firmware for your exact model in `firmware/bar-3.1/patched/` or
`firmware/bar-2.1/patched/` (or build your own with `tools/patch.py`). Read the warnings below first.

- **Fix A** shortens the safety mute the bar adds whenever the incoming signal loses lock or changes format (0.6 s →
  0.1–0.3 s).
- **Fix B** raises the DSP's silence threshold (stock 0.5 s → e.g. 10 s or 10 min) so the sound processor stays in PCM
  mode instead of internally muting and triggering a reboot.
- **Fix C** makes the main program ignore the DSP's "silent input" report, skipping the slow DSP reboot and "PCM" banner.
- **Fix D** skips the codec's digital-silence mute and its 0.2 s return mute on plain digital zeros while the input stays
  locked, while keeping auto standby, unlock and format-change mutes intact (discovered by
  [@mikeyd12377](https://github.com/mikeyd12377) in
  [#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1)).

The repository holds the official firmwares (unmodified, with hashes), the prebuilt patched variants, the scripts that
build and check every variant for both models, and the research behind them ([NOTES.md](NOTES.md)). How the fixes work:
[The four fixes](#the-four-fixes).

> [!CAUTION]
> **Flashing modified firmware can make your soundbar permanently unusable ("bricked").**
> This modification is unofficial and unsupported. On **Bar 3.1**, `fix-A` and `fix-A+C` have been tested on **one**
> unit; `fix-A20+B+C+D` and `fix-A30+B+C+D` combine fixes verified in Bar 3.1 disassembly and hardware-tested on the
> sister Bar 2.1 ([#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1)), but have **not yet been
> flashed on a Bar 3.1**. On **Bar 2.1**, `fix-B10s+D` and `fix-A30+B+D` have been tested on **one** unit in
> [#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1); `fix-A30+B+C+D` adds Fix C (verified in
> Bar 2.1 disassembly, untested on a Bar 2.1). JBL no longer supports these models, and recovery requires opening the
> case. **If you cannot afford to lose the soundbar, do not flash this.**

> [!WARNING]
> **Disclaimer: use entirely at your own risk.**
> - Everything in this repository (firmware, scripts, documentation) is provided **"as is", without warranty or guarantee
>   of any kind**: not that it works, not that it is safe, not that it is fit for any purpose.
> - The authors and contributors **accept no liability and no responsibility** for any damage or loss of any kind,
>   including a bricked or damaged soundbar, subwoofer, TV or other device, lost warranty, or any other direct or indirect
>   consequence of using this.
> - The research is reverse engineering. It **may contain errors**, and not every build has been tested on hardware.
> - **You** decide to flash it, and you are solely responsible for the result. Flashing almost certainly voids any
>   warranty that is left.
> - **Match your exact model.** Use `firmware/bar-3.1/` (`JBLBAR3_1.HUI`) only on a **Bar 3.1 (V49)** and
>   `firmware/bar-2.1/` (`JBLBAR2_1.HUI`) only on a **Bar 2.1 (V48)**. Never cross-flash between models or use these on a
>   Bar 2.1 Deep Bass, Bar 5.1, Bar Studio, Bar 9.1, etc.; see [Firmware of other JBL models](#firmware-of-other-jbl-models).
> - **Keep the power on** during the update, which takes about 4 to 6 minutes.

> [!IMPORTANT]
> This project is not affiliated with or endorsed by JBL or Harman International. "JBL" is a trademark of Harman
> International Industries. The original firmwares are Harman's copyrighted software, included unmodified so that every
> patch can be reproduced and verified. See [Legal](#legal).

## Contents

- [Quick start](#quick-start)
  - [JBL Bar 3.1 (V49)](#jbl-bar-31-v49)
  - [JBL Bar 2.1 (V48)](#jbl-bar-21-v48)
- [Experience so far](#experience-so-far)
- [Why this exists](#why-this-exists)
- [The four fixes](#the-four-fixes)
- [What is verified](#what-is-verified)
- [Repository layout](#repository-layout)
- [Installing](#installing)
- [Going back to the official firmware](#going-back-to-the-official-firmware)
- [Building it yourself](#building-it-yourself)
  - [Choosing the fixes](#choosing-the-fixes)
  - [Choosing the mute length](#choosing-the-mute-length)
  - [Tools](#tools)
- [Other things to try](#other-things-to-try)
- [Firmware of other JBL models](#firmware-of-other-jbl-models)
- [How it works](#how-it-works)
- [Sources](#sources)
- [Legal](#legal)

## Quick start

Read the warnings above first.

1. **Check your MCU version.** On the remote, hold **DIM DISPLAY** for 3 to 4 s, then press **SOUND MODE**, then
   **NIGHT MODE** (from JBL's instructions). The second number shown is the MCU version:
   - **Bar 3.1:** must be **49**. If below 49, install the official `firmware/bar-3.1/original/JBLBAR3_1.HUI` first.
   - **Bar 2.1:** must be **48**. If below 48, install the official `firmware/bar-2.1/original/JBLBAR2_1.HUI` first.
2. **Pick a prebuilt file for your model.** Each build lives in its own folder with the exact filename the soundbar's
   updater expects (`JBLBAR3_1.HUI` or `JBLBAR2_1.HUI`). To download a single file, open it on GitHub and choose
   **Download raw file**.

### JBL Bar 3.1 (V49)

| Build | File | Hardware status &amp; what to expect |
|---|---|---|
| **Fix A (20 ticks) + C** *(proven on Bar 3.1)* | `firmware/bar-3.1/patched/fix-A+C/JBLBAR3_1.HUI` | ✅ tested on 1 Bar 3.1; sound back almost at once after a pause, mild pops; still subject to the 0.2 s codec digital-silence return mute |
| **Fix A (20 ticks) + B (10 min) + C + D** *(full fix, 0.2 s unlock)* | `firmware/bar-3.1/patched/fix-A20+B+C+D/JBLBAR3_1.HUI` | ⚠️ **untested on Bar 3.1** (B+D tested on Bar 2.1, A20+C tested on Bar 3.1); eliminates all digital-silence mutes; fastest wake-up after Chromecast 3 s standby |
| **Fix A (30 ticks) + B (10 min) + C + D** *(full fix, 0.3 s unlock)* | `firmware/bar-3.1/patched/fix-A30+B+C+D/JBLBAR3_1.HUI` | ⚠️ **untested on Bar 3.1** (A30+B+D tested pop-free on Bar 2.1); eliminates all digital-silence mutes with a cleaner 0.3 s unlock / PCM ↔ Dolby mute |
| **Fix A (10 ticks)** *(minimal)* | `firmware/bar-3.1/patched/fix-A/JBLBAR3_1.HUI` | ✅ longest-tested Bar 3.1 build; sound back only a little sooner |

### JBL Bar 2.1 (V48)

| Build | File | Hardware status &amp; what to expect |
|---|---|---|
| **Fix A (30 ticks) + B (10 min) + D** *(proven on Bar 2.1)* | `firmware/bar-2.1/patched/fix-A30+B+D/JBLBAR2_1.HUI` | ✅ tested on 1 Bar 2.1 ([#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1)); menu beeps preserved, PCM ↔ Dolby works, no pops, volume/EQ kept |
| **Fix B (10 s) + D** *(minimal silence fix, stock unlock mute)* | `firmware/bar-2.1/patched/fix-B10s+D/JBLBAR2_1.HUI` | ✅ tested on 1 Bar 2.1 ([#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1)); menu beeps preserved, stock 0.6 s unlock/format mute |
| **Fix A (30 ticks) + B (10 min) + C + D** *(full fix with C safety net)* | `firmware/bar-2.1/patched/fix-A30+B+C+D/JBLBAR2_1.HUI` | ⚠️ **C untested on Bar 2.1** (A30+B+D tested on Bar 2.1, C tested on Bar 3.1); adds Fix C so pauses beyond 10 min still skip DSP reboot |

3. **Check its SHA-256** against the matching line in [SHA256SUMS](SHA256SUMS): `Get-FileHash .\JBLBAR3_1.HUI` (or
   `.\JBLBAR2_1.HUI`) in PowerShell, `sha256sum <file>` elsewhere, or `sha256sum -c SHA256SUMS` in a clone. **Do not
   flash a file whose hash does not match.**
4. **Flash it** from a USB stick as in [Installing](#installing) (AUX cable to the subwoofer, **VOLUME DOWN + POWER**,
   about 4 to 6 minutes; keep the power on).
5. **Test it** (short and long pauses, menu beeps, PCM ↔ Dolby/DTS switches, auto standby). If anything is wrong, flash
   another build or the original firmware ([Going back](#going-back-to-the-official-firmware)).

**Where to go next:** [Experience so far](#experience-so-far) for hardware test results,
[The four fixes](#the-four-fixes) for what each fix changes, [Building it yourself](#building-it-yourself) and
[Choosing the fixes](#choosing-the-fixes) for custom builds, and [NOTES.md](NOTES.md) for the reverse-engineering
details.

## Experience so far

No guarantee that your unit behaves identically.

### JBL Bar 3.1 (V49) — 1 unit, Chromecast through TV (PCM) over HDMI ARC

- **Fix A (10 ticks):** update accepted, nothing broke; sound returns slightly sooner after a pause, clicks remain.
- **Fix B with threshold 0** (Cirrus' guide recommendation): bar showed "PCM" and played **no audio at all**. Flashing
  fix A restored sound. `0` is therefore refused by `patch.py`.
- **Fix A + C:**
  - **10 ticks** (`10 --ignore-silence`): sound returns immediately after a pause and `"PCM"` no longer appears; slight
    pops remain from the 0.1 s codec mute.
  - **20 ticks** (`20 --ignore-silence`, prebuilt `fix-A+C`): sound returns almost at once and pops are much milder,
    about as on stock firmware.
- **Fix A20+B+C+D and Fix A30+B+C+D:** verified by disassembly and independent binary audit on Bar 3.1 V49; **not yet
  hardware-tested on a Bar 3.1 unit**.

### JBL Bar 2.1 (V48) — 1 unit, TV / Roku over HDMI ARC ([#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1), [@mikeyd12377](https://github.com/mikeyd12377))

- **Fix B (10 s) alone:** `"PCM"` no longer appeared on short pauses, but TV menu beeps over ARC were still lost after
  ~0.5 s of silence — leading to the discovery of **Fix D**.
- **Fix B (10 s) + D** (prebuilt `fix-B10s+D`): TV menu beeps no longer cut off; PCM ↔ Dolby switching works; no pops;
  volume and EQ kept.
- **Fix A (30 ticks) + B (10 min) + D** (prebuilt `fix-A30+B+D`): works well; PCM ↔ Dolby switching is fine and there
  are no pops.
- **Still present (by design):** a 1–2 s delay with `"PCM"` shown when starting a new video with a stream/sample-rate
  change (full DSP setup triggered by the source's rate change; not addressed by these patches).

## Why this exists

[**"Audio cuts out after short period of silence"**](https://www.reddit.com/r/appletv/comments/9cwz0b/audio_cuts_out_after_short_period_of_silence/)
(r/appletv, 2018) describes it well. An Apple TV feeds a Bar 3.1, and:

- menu click sounds are missing or start cut off;
- the first second of audio is lost when a video starts or resumes after a pause;
- the bar shows **"PCM"** each time sound returns, "10-20 times" while browsing the settings.

Other owners in the thread see the same over HDMI, ARC and optical, plus a **pop** every time. The patch was developed with a
Chromecast, which behaves the same way. JBL support's answer:

> "This unit is able to identify and lock onto a digital audio signal in less than a second. [...] sometimes when listening
> to music, this will result in the beginning of a music track not being heard. Or when scrolling through a menu on a TV or
> source component, the menu sounds may not come through. We have an update coming that will shorten the lock on time to
> less than .6 seconds."

V49's (and Bar 2.1 V48's) codec mute of 60 ticks of 10 ms (0.6 s) is consistent with that promise, although the release
notes do not mention it, and no older firmware was available to compare.

## The four fixes

Terms used below:

- **Codec:** the CS42528 chip that receives the digital audio and tells the main program when the signal locks, changes
  or goes silent.
- **DSP:** the Cirrus sound processor (CS4953x4 / CS4970x4) that decodes PCM, Dolby and DTS. It has its own flash chip.
- **Tick:** 10 ms, the unit of the bar's mute timer. 60 ticks = 0.6 s.
- **Part 0 / part 2:** the main program and the DSP's flash image inside the `.HUI` update file.

Sound is lost after a pause in three ways:

1. **DSP re-setup after silence.** After 48,000 L+R samples of digital silence (0.5 s at 48 kHz), the DSP enters a
   silent state (muting itself) and reports "silent input". The bar then mutes and forgets the stream. When sound
   returns, it sets the DSP up again from scratch: a 0.55 s mute (which covers a 0.3 s wait), then a further mute of at
   least 50 ms (at least 0.5 s on HDMI inputs). That is when the display shows "PCM".
2. **Codec digital-silence mute pair.** While the input is still locked, CS42528 sets its `DIGITAL SILENCE` flag on
   plain zeros. After ~0.5 s the codec monitor runs `mute(60, 8)` (0.6 s) and sets a flag (`gp+0x34f` on Bar 3.1,
   `gp+0x357` on Bar 2.1) that triggers a second **`mute(20, 13)` (0.2 s)** when sound returns — swallowing short menu
   sounds even with fix A + C.
3. **Codec unlock / format-change mute.** Whenever the audio codec genuinely loses lock or sees a different format, the
   bar mutes for 60 ticks (0.6 s).

Fix A shortens the codec mutes. Fixes B and C go after the DSP re-setup at different ends: B keeps the DSP from
entering its silent state or sending the report, C makes the bar ignore the report. Fix D skips the codec's
digital-silence mute pair on plain zeros.

| | Fix A: codec mute | Fix B: DSP silence threshold | Fix C: ignore silence report | Fix D: skip digital-silence mute |
|---|---|---|---|---|
| Changes | 2 or 3 mute timeouts: 60 → 10–30 ticks | 8 DSP settings: 48,000 → e.g. `57600000` (10 min) | 1 branch (`0x880275a4` / `0x88026f04`) | 1 branch (`0x8802b904` / `0x8802af20`) |
| Effect | shorter unlock / format-change mute | DSP stays in PCM mode during pauses | DSP re-setup skipped | skips 0.6 s silence mute + 0.2 s return mute |
| Status | ✅ Bar 3.1 &amp; Bar 2.1 | ❌ 0: no audio · ✅ large on Bar 2.1 ([#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1)), ⚠️ untested on Bar 3.1 | ✅ Bar 3.1 (with A) · ⚠️ untested on Bar 2.1 | ✅ Bar 2.1 ([#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1)) · ⚠️ untested on Bar 3.1 |
| Part changed | part 0 (main program) | part 2 (DSP flash) | part 0 (main program) | part 0 (main program) |
| In `patch.py` | on by default (`ticks` arg) | `--silence N` | `--ignore-silence` | `--skip-silence-mute` |

The four fixes are independent and can be combined freely (see [Choosing the fixes](#choosing-the-fixes)). If the source
stops sending a clock altogether (a Chromecast does after 3 s of silence, see
[Other things to try](#other-things-to-try)), the codec loses lock, which fix A shortens. Fixes B, C and D handle pauses
where the source keeps sending digital silence.

**Fix A** sets the timeouts in the codec monitor (all three normally; when fix D skips the digital-silence branch, only
the two reachable sites):

| Bar 3.1 V49 | Bar 2.1 V48 | When |
|---|---|---|
| `0x8802b67c` | `0x8802ad0c` | codec loses lock (`UNLOCK`) |
| `0x8802b90c` | `0x8802af28` | codec reports digital silence (`No Digital Signal Input`; skipped when fix D is enabled) |
| `0x8802ba38` | `0x8802b054` | codec reports a different signal format |

To keep both part 0 checksums valid, a few characters of a single-reference debug log string (`codec:unlock,mute on`, and
on rare edge-case tick values under C + D one byte of `codec:un sample,mute`) are rewritten. Other mutes (input
switching, power-up), the fade-in and all other parts stay unchanged.

**Fix B** changes `PCM_AUTODETECT_SILENCE_THRESHOLD` of the Cirrus DSP: the number of silent L+R samples after which the
DSP declares silence while playing PCM (stock 48,000 = 0.5 s at 48 kHz). What is known:

- ✅ The 8 values sit at identical offsets in configuration blocks of both Bar 3.1 and Bar 2.1 that no checksum covers;
  the DSP programs and their checksums are untouched. The updater checks only the container checksums, which `patch.py`
  recomputes.
- ✅ Nothing else in the main program depends on the silence report. **Auto standby** uses codec lock/silence flags,
  input GPIOs and HDMI +5 V, so the bar still goes to standby when the source is off.
- ✅ A bad value is recoverable: fix B leaves the main program and the updater alone, and flashing fix A again after the
  failed test with `0` restored the sound.
- ❌ **`0` means "declare silence at once"**, not "off", despite Cirrus' guide recommending `0` for non-CD sources.
  Tested on Bar 3.1: no audio. `patch.py` refuses `0`.
- ✅ Large thresholds (`960000` = 10 s and `57600000` = 10 min) worked on a **Bar 2.1 (V48)** with the identical DSP
  layout ([#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1)): PCM ↔ Dolby switching kept working
  via the DSP's parallel IEC 61937 sync search (US Patent 6,205,223), with no pops and intact volume/EQ. ⚠️ Untested on
  a Bar 3.1 yet. `57600000` (10 min at 48 kHz L+R) already covers the full window up to auto standby; `0x7fffffff`
  (~6.2 hours) is the maximum signed 32-bit value `patch.py` accepts.
- ⚠️ Possible side effects: faint hiss during long silences on HDMI inputs, where the bar used to mute the amplifier.

**Fix C** changes one branch in the DSP autodetect handler (`0x880275a4` on Bar 3.1, `0x88026f04` on Bar 2.1). In stock
firmware, the "silent input" report (code `0x20`) falls into `NO DATA IN` (mute, forget stream type). Fix C sends it to
the handler's epilogue return instead (`0x88027430` / `0x88026d90`), ignoring it. What is known:

- ✅ Exactly one instruction changes (`0x1602ffbd` → `0x1602ffa2` on both models). Only codes `0x17` to `0x20` are
  affected (`0x1c` AAC, unsupported, and `0x20` Silent Input Data). Code `0x00` ("no data") and all other codes behave as
  before.
- ✅ Auto standby and codec mutes do not depend on the report.
- ✅ Full DSP set-up still runs on input switches, sample-rate changes and PCM ↔ Dolby/DTS switches.
- ⚠️ Without fix B, the DSP still enters Silent Input Data internally after 0.5 s; combined with fix B, the DSP stays
  in PCM mode and fix C serves as a safety net if silence ever exceeds fix B's threshold.

**Fix D** (discovered by [@mikeyd12377](https://github.com/mikeyd12377) in
[#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1)) changes one branch in the codec monitor
(`0x8802b904` on Bar 3.1, `0x8802af20` on Bar 2.1: `beqz` → `b`, `0x1040ffdf` → `0x1000ffdf`). In stock firmware,
plain digital zeros set CS42528's `DIGITAL SILENCE` bit while the input stays locked; after ~0.5 s the bar runs
`mute(60, 8)` and sets a flag (`gp+0x34f` / `gp+0x357`) that triggers a further `mute(20, 13)` (0.2 s) when audio
resumes. Fix D skips that branch. What is known:

- ✅ Exactly one instruction changes, verified in both Bar 3.1 V49 and Bar 2.1 V48 disassemblies (including delay-slot
  safety and zero external jumps into the skipped block).
- ✅ Both the digital-silence `mute(60, 8)` and the 0.2 s return `mute(20, 13)` are skipped. Exhaustive scans of both
  firmwares confirm `gp+0x34f` (Bar 3.1) and `gp+0x357` (Bar 2.1) are used nowhere else.
- ✅ Auto standby (`gp+0x343`/`gp+0x346` via `0x8802baa8` on Bar 3.1), genuine codec `UNLOCK` mutes and format-change
  mutes are unchanged.
- ✅ Tested on a Bar 2.1 V48 in [#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1) (TV menu beeps
  over ARC no longer lost, no pops); ⚠️ not yet tested on a Bar 3.1 unit.

> [!NOTE]
> **Clicks.** The codec mute hides clicks while the audio chain re-syncs, so a shorter mute makes them easier to hear.
> To mute longer, pick `fix-A30+B+C+D` or build another value (see [Choosing the mute length](#choosing-the-mute-length)).

## What is verified

| Claim | Status |
|---|---|
| Official ZIPs in `firmware/bar-3.1/original/` and `firmware/bar-2.1/original/` are byte-identical to JBL's downloads | ✅ SHA-256 |
| All 7 prebuilt `.HUI` files pass container checksums, both Sunplus part 0 checksums, and every DEFLATE module CRC32 | ✅ automated (`selftest.py`) &amp; independent audit |
| All 9 DSP programs in part 2 pass their `u32 sum == 0` checksums after Fix B | ✅ verified |
| All 252 Bar 3.1 combinations (`ticks 1..63` × C × D) pass every checksum &amp; string invariant | ✅ exhaustive test |
| One tick is 10 ms (2 ms timer interrupt, countdown on every 5th) | ✅ traced in the code ([NOTES](NOTES.md#how-long-a-tick-is)), not measured |
| Updater checks the model (`"3.1"` / `"2.1"`) and per-part u32 sums, and writes every part | ✅ disassembly ([NOTES](NOTES.md#the-updater)) |
| Flashing again restores a broken DSP configuration | ✅ 1 Bar 3.1 (fix A over fix B with threshold 0) |
| Bar 3.1: `fix-A` and `fix-A+C` accepted by the bar and work | ✅ 1 Bar 3.1 (Chromecast over HDMI ARC) |
| Bar 3.1: `fix-A20+B+C+D` and `fix-A30+B+C+D` | ✅ disassembly &amp; binary audit · ⚠️ not yet flashed on a Bar 3.1 |
| Bar 2.1: `fix-B10s+D` and `fix-A30+B+D` accepted by the bar and work | ✅ 1 Bar 2.1 (TV / Roku over HDMI ARC, [#1](https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1)) |
| Bar 2.1: `fix-A30+B+C+D` | ✅ disassembly &amp; binary audit · ⚠️ Fix C not yet flashed on a Bar 2.1 |
| Fix B with threshold `0` | ❌ no audio (refused by `patch.py`) |
| Fix D: skips only digital-silence `mute(60, 8)` + return `mute(20, 13)`; `gp+0x34f`/`gp+0x357` unused elsewhere; auto standby, unlock &amp; format mutes intact | ✅ disassembly on both models ([NOTES](NOTES.md#fix-d-skip-the-codecs-digital-silence-mute)) |
| Dolby/DTS, optical, Bluetooth, subwoofer link, long-term use | ⚠️ PCM ↔ Dolby tested on Bar 2.1; not systematically tested across all inputs/modes |
| Flashing the official file again restores stock firmware | ⚠️ likely (same updater path as above), not tested |

Every address in this README and in [NOTES.md](NOTES.md) can be checked against the original firmwares with one command
each. See [Checking these notes yourself](NOTES.md#checking-these-notes-yourself).

## Repository layout

```
firmware/
  bar-3.1/
    original/                         official JBL Bar 3.1 V49 files, unmodified
      JBL_BAR_3_1_USB_V49.zip
      JBLBAR3_1.HUI
      JBL Bar 3.1 Upgrade instructions ENGLISH V49.pdf
    patched/                          named JBLBAR3_1.HUI, one folder per build
      fix-A/JBLBAR3_1.HUI               fix A (10 ticks)
      fix-A+C/JBLBAR3_1.HUI             fix A (20 ticks) + fix C (tested on Bar 3.1)
      fix-A20+B+C+D/JBLBAR3_1.HUI       fix A (20 ticks) + B (10 min) + C + D
      fix-A30+B+C+D/JBLBAR3_1.HUI       fix A (30 ticks) + B (10 min) + C + D
  bar-2.1/
    original/                         official JBL Bar 2.1 V48 files, unmodified
      JBL_BAR_2_1_USB_V48_1.zip
      JBLBAR2_1.HUI
      JBL Bar 2.1 Upgrade instructions ENGLISH V48.pdf
    patched/                          named JBLBAR2_1.HUI, one folder per build
      fix-B10s+D/JBLBAR2_1.HUI          fix B (10 s) + D (tested on Bar 2.1 in #1)
      fix-A30+B+D/JBLBAR2_1.HUI         fix A (30 ticks) + B (10 min) + D (tested on Bar 2.1 in #1)
      fix-A30+B+C+D/JBLBAR2_1.HUI       fix A (30 ticks) + B (10 min) + C + D
tools/
  hui.py                              check / unpack / repack .HUI containers
  patch.py                            builds patched firmware for Bar 3.1 V49 or Bar 2.1 V48 (auto-detected)
  selftest.py                         checks patch.py, hui.py, and every file in SHA256SUMS
  mips.py                             research helpers for Bar 3.1 (--model bar31) and Bar 2.1 (--model bar21)
NOTES.md                              research notes with addresses, evidence and sources
LICENSE                               MIT License (covers tools/ and docs; not third-party firmware/)
SHA256SUMS                            hashes of all firmware files
pyproject.toml, uv.lock               Python project for uv (dev only: capstone for mips.py, ruff for linting)
.github/workflows/ci.yml              CI workflow (ruff, selftest, SHA256SUMS check)
```

| File | SHA-256 |
|---|---|
| `firmware/bar-3.1/original/JBL_BAR_3_1_USB_V49.zip` | `a0b9898421ecdb408af6f5eaf1ff663c32edd45fa6f99d09603626583f3e96dd` |
| `firmware/bar-3.1/original/JBLBAR3_1.HUI` | `d5d014f18cfb17a4e4f65179cd14d024c7462f7a7c6fd78f65aaf704287bcaa6` |
| `firmware/bar-3.1/original/JBL Bar 3.1 Upgrade instructions ENGLISH V49.pdf` | `23e887b609af4cb7f3b23c8b0aa565ad5e2d0bd5b267ccc0ac436feab19ab5c8` |
| `firmware/bar-3.1/patched/fix-A/JBLBAR3_1.HUI` | `9238994226eb5a4d9bdd22d066f8ea17885997f3700eefd0899ac661ca06f395` |
| `firmware/bar-3.1/patched/fix-A+C/JBLBAR3_1.HUI` | `b1cd6ca6b6b5e45038644bd93e9dc391db372340941f3ac0bdcc3a8799ffc808` |
| `firmware/bar-3.1/patched/fix-A20+B+C+D/JBLBAR3_1.HUI` | `32a7c939ffa8b927749ff4c5541f680a8eb95e49ad3524aec1ec29c5789b58d0` |
| `firmware/bar-3.1/patched/fix-A30+B+C+D/JBLBAR3_1.HUI` | `8ae8ea4c0cca7521340937e45d98f97f6f95778433a03f07be38f8dd1b57337f` |
| `firmware/bar-2.1/original/JBL_BAR_2_1_USB_V48_1.zip` | `336a21c569ece0e8b578c40817449f95fd0d78095186085c8d79c1c200e2221e` |
| `firmware/bar-2.1/original/JBLBAR2_1.HUI` | `82b38af541e2210bb64589cb6b05a15c266fc887650825fbe602e2119ca2f670` |
| `firmware/bar-2.1/original/JBL Bar 2.1 Upgrade instructions ENGLISH V48.pdf` | `c293de02d71f66650ea8882bce6a84950a2bda7ce35a396067a76939eb01be22` |
| `firmware/bar-2.1/patched/fix-B10s+D/JBLBAR2_1.HUI` | `57d1193962e05415c36f18ccc08f050788f901d481149da3ff0f9572df41a8ea` |
| `firmware/bar-2.1/patched/fix-A30+B+D/JBLBAR2_1.HUI` | `27aae5b994cac45d2d56db69d7616e01619343fa385691e2802ff25ea52f2e63` |
| `firmware/bar-2.1/patched/fix-A30+B+C+D/JBLBAR2_1.HUI` | `336d38ff7644e71e96108af1296b4dac6ff4c747b32786fca738a2e13525d46b` |

Check them with `sha256sum -c SHA256SUMS` or, in PowerShell, `Get-FileHash <file>`. **Do not flash a file whose hash does
not match.**

## Installing

Both models follow the same procedure from JBL's official instructions
([Bar 3.1 V49 PDF](firmware/bar-3.1/original/JBL%20Bar%203.1%20Upgrade%20instructions%20ENGLISH%20V49.pdf),
[Bar 2.1 V48 PDF](firmware/bar-2.1/original/JBL%20Bar%202.1%20Upgrade%20instructions%20ENGLISH%20V48.pdf)):

1. Copy **only** the file you picked for your model into the root folder of a USB stick (FAT32 is the safe choice).
   The filename must be exact: `JBLBAR3_1.HUI` for Bar 3.1, or `JBLBAR2_1.HUI` for Bar 2.1.
2. Turn the soundbar **off**.
3. Connect an AUX cable from the bar's **AUX** port to the subwoofer's **SW Upgrade** port. The subwoofer is updated over
   it; these patches leave its firmware unchanged.
4. Plug in the stick and turn the bar **on**.
5. Hold **VOLUME DOWN + POWER** on the bar's top panel for 4 to 6 seconds.
6. The display shows `UPDATE MODE`, then `WAIT` for 4 to 6 minutes. **Do not touch anything or cut power.**
7. `DONE` appears briefly and the bar restarts (`ON`). Remove the cable and the stick.

On `FAIL` or `ERROR`, check the stick (exact filename, nothing else in root) and the AUX cable, then try again. Owners of
the similar Bar 5.1 report that some USB sticks don't work ([unixgr](https://www.unixgr.com/jbl-5-1-soundbar-firmware-upgrade/)).

## Going back to the official firmware

Repeat the steps with `firmware/bar-3.1/original/JBLBAR3_1.HUI` (for Bar 3.1) or
`firmware/bar-2.1/original/JBLBAR2_1.HUI` (for Bar 2.1). The updater has no version check and writes every part of the
file, the DSP flash included. Flashing fix A over a failed fix B test restored the sound, so the original should restore
everything too; that exact step has not been tested.

> [!CAUTION]
> **If the soundbar does not start after an update,** there is no official recovery. Two known routes, both untested on
> the Bar 3.1 / Bar 2.1 and both requiring an open case:
> - the Sunplus UART boot mode ([hd-audio-rush-sphe8202r](https://github.com/ArthurKoba/hd-audio-rush-sphe8202r));
> - reprogramming the SPI flash chip with a programmer (e.g. a CH341).
>
> Both are far easier with a **dump of the flash chip made before** flashing anything.

## Building it yourself

With [uv](https://docs.astral.sh/uv/), which installs Python and the dependencies by itself (`patch.py` auto-detects
Bar 3.1 V49 vs. Bar 2.1 V48 from the input SHA-256):

```sh
git clone https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch
cd jbl-bar-3-1-firmware-mute-patch

# Bar 3.1 V49 examples
uv run tools/patch.py firmware/bar-3.1/original/JBLBAR3_1.HUI build/bar31-A+C/JBLBAR3_1.HUI 20 --ignore-silence
uv run tools/patch.py firmware/bar-3.1/original/JBLBAR3_1.HUI build/bar31-full/JBLBAR3_1.HUI 20 --silence 57600000 --ignore-silence --skip-silence-mute

# Bar 2.1 V48 examples
uv run tools/patch.py firmware/bar-2.1/original/JBLBAR2_1.HUI build/bar21-B+D/JBLBAR2_1.HUI 60 --silence 960000 --skip-silence-mute
uv run tools/patch.py firmware/bar-2.1/original/JBLBAR2_1.HUI build/bar21-A+B+D/JBLBAR2_1.HUI 30 --silence 57600000 --skip-silence-mute

# Verify builds, all SHA256SUMS, and lint
uv run tools/hui.py check build/bar31-full/JBLBAR3_1.HUI
uv run tools/selftest.py
uv run ruff check
```

How to check a file before you flash it:

- **`hui.py check`** verifies the container checksums, the same ones the soundbar's updater checks before it writes
  anything. It prints `OK`, or the name of each part whose checksum is wrong. `patch.py` already runs this check before
  it writes its output; run it again on the copy on your USB stick to catch a bad copy.
- **SHA-256:** a build with the arguments of a published file must have the same hash as that file in
  [SHA256SUMS](SHA256SUMS). For any other value only `hui.py check` applies.

Builds go to `build/`, which git ignores; lint settings are in `pyproject.toml`. With Python 3.11 or newer, the same
works with `python` instead of `uv run`: `patch.py`, `hui.py` and `selftest.py` need only the standard library.

- **Reproducible:** the build gives the exact same bytes every time, matching the corresponding published file in
  `firmware/bar-3.1/patched/` or `firmware/bar-2.1/patched/`. So you can verify every prebuilt file without trusting it.
- **Stock build:** with `60` ticks and no other option (or `--silence 0xbb80`, the stock value), the output is
  byte-identical to the original for both models.
- **Refusals:** `patch.py` runs only on the original Bar 3.1 V49 or Bar 2.1 V48 file (checked by SHA-256; optionally
  enforced with `--model bar31` / `--model bar21`). It refuses overwriting the original file in place, tick values
  outside 1 to 63, and `--silence 0`, stops if any stock word or checksum does not match, and warns if the output
  filename does not match what the updater expects.
- **Self-test:** `selftest.py` rebuilds the published and test variants for both models, verifies every entry in
  [SHA256SUMS](SHA256SUMS), checks unit helpers, and feeds the tools bad input.

### Choosing the fixes

> [!WARNING]
> **All builds are unofficial and experimental.** See [Quick start](#quick-start) and
> [Experience so far](#experience-so-far) for which combinations have been hardware-tested on which model. Only flash
> experimental builds if you are ready to re-flash.

Arguments go after the output file. The tick value controls fix A (`60` is stock), `--silence` fix B,
`--ignore-silence` fix C, and `--skip-silence-mute` fix D:

| Build | Arguments | Prebuilt | Notes |
|---|---|---|---|
| Fix A only | *(none)* | Bar 3.1 `fix-A/` | tested on 1 Bar 3.1; 0.1 s codec mute |
| Fix A (20) + C | `20 --ignore-silence` | Bar 3.1 `fix-A+C/` | tested on 1 Bar 3.1; fast resume, mild pops |
| Fix B (10 s) + D | `60 --silence 960000 --skip-silence-mute` | Bar 2.1 `fix-B10s+D/` | tested on 1 Bar 2.1; keeps stock 0.6 s unlock mute |
| Fix A (30) + B (10 min) + D | `30 --silence 57600000 --skip-silence-mute` | Bar 2.1 `fix-A30+B+D/` | tested on 1 Bar 2.1; pop-free, PCM ↔ Dolby OK |
| Fix A (20) + B (10 min) + C + D | `20 --silence 57600000 --ignore-silence --skip-silence-mute` | Bar 3.1 `fix-A20+B+C+D/` | full fix; 0.2 s unlock mute (best for Chromecast + PCM TV) |
| Fix A (30) + B (10 min) + C + D | `30 --silence 57600000 --ignore-silence --skip-silence-mute` | Bar 3.1 &amp; Bar 2.1 `fix-A30+B+C+D/` | full fix; 0.3 s unlock/format mute (best for Dolby/DTS bitstream) |

Instead of CLI arguments, you can edit `TICKS`, `SILENCE`, `IGNORE_SILENCE` and `SKIP_SILENCE_MUTE` at the top of
[`tools/patch.py`](tools/patch.py). `--silence` takes `1` to `0x7fffffff`; `0` is refused. `57600000` (10 min at 48 kHz
L+R) matches the bar's ~10-minute auto-standby window; `960000` (10 s) is a more cautious first test.

Test checklist right after flashing (keep a USB stick with a known-good build or original firmware at hand):

- short pauses (< 3 s), long pauses (> 3 s), and TV/source menu clicks;
- volume, EQ and sound mode preserved after pauses;
- switching between PCM and Dolby/DTS (apps, trailers);
- each input you use: HDMI, ARC, optical, Bluetooth;
- unplugging the cable or turning off the source while playing: bar goes quiet cleanly;
- leaving the source off: bar enters auto standby after ~10 minutes;
- listen for faint hiss during long silences.

### Choosing the mute length

The codec mute (fix A) is counted in **ticks of 10 ms**. Any value from `1` to `63` builds on both models.

| Ticks | Mute | Notes |
|---|---|---|
| `60` | 0.6 s | stock (identical to original when no other fix is enabled) |
| **`30`** | **0.3 s** | **pop-free on Bar 2.1** (~9 Dolby AC-3 frames); recommended for Dolby/DTS bitstream setups |
| **`20`** | **0.2 s** | **tested on Bar 3.1 (`fix-A+C`)**; stock-like mild pops, faster wake-up after Chromecast 3 s standby |
| **`10`** | **0.1 s** | **tested on Bar 3.1 (`fix-A`)**; slight pops remain |
| `5` | 0.05 s | ~1.5 Dolby frames (32 ms each): expect more clicks on format changes |
| `1` | up to 0.01 s | minimum (`0` is refused) |

**With Fix D enabled, Fix A only runs on genuine codec `UNLOCK` and format changes** — plain digital silence is already
skipped completely. That means `20` or `30` ticks adds zero delay to short pauses or menu beeps while keeping format
switches and wake-from-standby clean.

> [!NOTE]
> **Why not `0`?** In the firmware, `mute(0, ...)` means "stay muted until explicitly unmuted", so the bar would stay
> silent after the first dropout. `patch.py` refuses `0`.

> [!WARNING]
> Change only these settings. `hui.py check` covers only the container checksums. `patch.py` also checks the image
> checksums, but neither can verify arbitrary code changes. A file that passes every check can still fail to boot.

### Tools

| Command (`uv run ...`) | What it does |
|---|---|
| `tools/hui.py check <file.HUI>` | verifies the container checksums |
| `tools/hui.py unpack <file.HUI> <dir>` | writes each part to `<dir>/part<i>_type<t>.bin` |
| `tools/hui.py repack <file.HUI> <dir> <new.HUI>` | puts edited parts back and recomputes the container checksums |
| `tools/patch.py <orig.HUI> <out.HUI> [ticks] [--model bar31\|bar21] [--silence N] [--ignore-silence] [--skip-silence-mute]` | builds a patched firmware for Bar 3.1 V49 or Bar 2.1 V48 |
| `tools/selftest.py` | checks `patch.py`, `hui.py`, and every entry in `SHA256SUMS` |
| `tools/mips.py [--model bar31\|bar21] find <text>` | finds a string in part 0 and the functions that reference it |
| `tools/mips.py [--model bar31\|bar21] dis <address> [count]` | disassembles part 0 or one of its two code modules |
| `tools/mips.py [--model bar31\|bar21] modules` | lists the compressed DEFLATE modules whose CRC32 matches |

`mips.py` needs capstone. `uv run` installs it; without uv, run `pip install capstone==5.0.9`.

## Other things to try

Before (or instead of) flashing anything:

- **Set the TV's digital audio output to PCM.** Format changes between PCM and Dolby/DTS then stop, and with them the
  re-detection after each change. In the author's setup the TV already outputs PCM with 0 delay, and the cut-outs still
  happen, because the remaining cause is silence, not format changes.
- **Optical instead of HDMI/ARC** goes through the same codec and DSP. It skips the hard mute and the longer wait that
  only HDMI inputs get, but the silence detection is the same.
- **Keep the source from going silent.** On a PC, tools that keep the audio device open (Kodi's
  ["Keep audio device alive"](https://kodi.wiki/view/Settings/System/Audio),
  [Sound Keeper](https://veg.by/en/projects/soundkeeper/) on Windows) can help, but only if they send a very quiet noise
  signal: digital zeros still count as silence. Android-based sources such as the Chromecast put their audio output into
  standby after 3 s of silence ([AOSP default](https://gerrit.omnirom.org/plugins/gitiles/android_frameworks_av/+/d58c4738dcbd235e073af8b6e2e83952237d5962%5E%21)),
  which cannot be changed without root.

## Firmware of other JBL models

> [!CAUTION]
> Never flash firmware of one model on another (not even between Bar 3.1 and Bar 2.1).

- **Bar 3.1 (V49) and Bar 2.1 (V48, 2018 original):** both are supported by this repository in separate folders
  (`firmware/bar-3.1/` and `firmware/bar-2.1/`). They share the same Sunplus SPHE8202 + CS42528 + Cirrus DSP platform
  (Bar 2.1 omits the SiI9777 HDMI switch part), with shifted part 0 addresses.
- **Bar 2.1 Deep Bass (Mk2):** different hardware and firmware. Do **not** use the Bar 2.1 V48 files on it.
- **Bar 9.1:** its update 22.01.31.80 lists "Sometimes there was a 0.5sec audio drop during ARC streaming with PCM format,
  now improved!" ([release notes](https://support.jbl.com/howto/bar-9-1-software-update-release-notes-us/000016600.html)).
  The Bar 9.1 runs Linux on a MediaTek 8531, so nothing carries over.
- **Bar 5.1, Bar Studio and others:** different hardware and firmware.

## How it works

A summary. The addresses, evidence and commands to verify them for both models are in [NOTES.md](NOTES.md).

- **`.HUI` container.** Six parts on Bar 3.1 (five on Bar 2.1, which has no SiI9777 HDMI switch part), each with a
  32-bit checksum, plus one checksum for the whole file. Part 0 is the main program for the **Sunplus SPHE8202** (MIPS),
  including the updater. Part 2 is an image of the Cirrus DSP's own SPI flash chip.
- **Part 0** is XOR-scrambled with Sunplus STK "mode 3" (`0xa5 ^ (i & 0x54)`). It starts with readable code and data,
  followed by raw-DEFLATE modules (including the resident RTOS at `0x8001cc00` and app/updater at `0x80093000`). Header
  fields in Bar 3.1 V49:

  | Field | Bar 3.1 V49 | Bar 2.1 V48 | Meaning |
  |---|---|---|---|
  | +0x04 | `0xe42d` (22 Oct 2018) | `0xe3e9` (15 Aug 2018) | build date (Modified Julian Date) |
  | +0x0c | `0x10fb80` | `0x119f80` | length of image after 0x80-byte header |
  | +0x10 | `0xbd159039` | `0xf29d705f` | outer checksum: 16-bit LE word sum of **scrambled** bytes from +0x80 |
  | +0xa0, +0xc0 | `0x5a815fca` | `0x6a752ba5` | inner checksum (stored twice): 16-bit LE word sum of **unscrambled** bytes from +0xd0 to +0x80 + length (odd trailing byte ignored) |

- **The tick.** Hardware timer0 interrupts every 2 ms; the RTOS soft-timer calls the mute countdown every 5th tick →
  **10 ms per tick**.
- **Fix A** rewrites `addiu a0, zero, 60` at the codec-monitor mute sites to the requested tick count.
- **Fix B** rewrites the value after each of the 8 `81000008` commands (DSP OS module, index 8) in part 2.
- **Fix C** retargets one `bne` in the DSP autodetect handler from `NO DATA IN` to the handler's epilogue return.
- **Fix D** changes one `beqz` in the codec monitor to an unconditional branch `b`, skipping both the digital-silence
  `mute(60, 8)` and its 20-tick return mute `mute(20, 13)`.
- **Checksums:** for all part 0 edits (A, C, D), `patch.py` picks printable replacement characters in a single-reference
  debug log string so both outer and inner Sunplus checksums stay identical (keeping part 0's header untouched), then
  `hui.repack` recomputes the `.HUI` container checksums.

## Sources

Firmware:

- JBL Bar 3.1 support page: <https://support.jbl.com/de/de/speakers/speakers-soundbars/JBL+BAR+3.1.html>
- JBL Bar 3.1 download page: <https://id.jbl.com/en/soundbars/JBL+BAR+3.1.html>
- Bar 3.1 V49 firmware (`firmware/bar-3.1/original/`): <https://id.jbl.com/on/demandware.static/-/Sites-masterCatalog_Harman/default/dwb28afc8e/pdfs/JBL_BAR_3_1_USB_V49.zip>
- Bar 2.1 V48 firmware (`firmware/bar-2.1/original/`): <https://id.jbl.com/on/demandware.static/-/Sites-masterCatalog_Harman/default/dw67f81517/pdfs/JBL_BAR_2_1_USB_V48_1.zip>

Sunplus:

- Container format, checksums, UART boot mode (reverse-engineered STK tool): <https://github.com/ArthurKoba/hd-audio-rush-sphe8202r>
- SPHE8202L SDK (timer registers and interrupt bits), pinned to commit `78143e6`: <https://github.com/WGWG58/SPHE8202L/tree/78143e63d9b66b0ba1c5c83dd1cc13c2f173a010>

Chips and service manuals:

- JBL Bar 2.1 service manual (update procedure): <https://www.manualslib.com/manual/2996357/Harman-Jbl-Bar-2-1.html>
- JBL Bar 5.1 service manual (CS42528, SiI9777): <https://www.manualslib.com/manual/2554069/Harman-Jbl-Bar-5-1.html?page=11>
- Cirrus Logic CS42528 datasheet: <https://statics.cirrus.com/pubs/proDatasheet/CS42528_F2.pdf>
- Cirrus Logic CS4953x4/CS4970x4 System Designer's Guide (silence threshold: §7.6.2): <https://statics.cirrus.com/pubs/manual/CS4953x4_4970x4_System_Designers_Guide_UM6.pdf>
- Cirrus Logic AN123, Stereo PCM application for the CS492X (what the silence threshold does): <https://pdf.datasheet.live/de5f16cf/cirrus.com/AN123.html>
- US Patent 6,205,223 (*Input data format autodetection systems and methods*, Cirrus Logic, 2001)

User reports and community research:

- Issue #1 by [@mikeyd12377](https://github.com/mikeyd12377) (Bar 2.1 V48 port, Fix D discovery, Fix B + D hardware tests): <https://github.com/wridgeu/jbl-bar-3-1-firmware-mute-patch/issues/1>
- r/appletv, "Audio cuts out after short period of silence", with JBL's 0.6 s statement: <https://www.reddit.com/r/appletv/comments/9cwz0b/audio_cuts_out_after_short_period_of_silence/>
- HiFiVision review (lock-on delay): <https://www.hifivision.com/threads/jbl-bar-3-1-soundbar-review.74970/>
- BT Community, "sound cuts out when there is a period of silence": <https://community.bt.com/t5/Home-setup-Wi-Fi-network/JBL-SOUNDBAR-SOUND-CUTS-OUT-WHEN-THERE-IS-A-PERIOD-OF-SILENCE/td-p/1996115/page/3>
- Update troubleshooting for the Bar 5.1 (USB sticks, AUX cable): <https://www.unixgr.com/jbl-5-1-soundbar-firmware-upgrade/>
- SPI flash recovery on a related model (Bar 2.1 Deep Bass): <https://www.elektroda.pl/rtvforum/topic4179915.html>

## Legal

- **Original firmware:** the files in `firmware/bar-3.1/original/` and `firmware/bar-2.1/original/` are © Harman
  International Industries and redistributed unmodified. They are publicly available from JBL at the URLs above.
- **Patched firmware:** the files in `firmware/bar-3.1/patched/` and `firmware/bar-2.1/patched/` are modified versions
  of the originals.
- **Removal:** if you are a rights holder and want a file removed, please open an issue.
- **License:** the scripts in `tools/` and the documentation are original work of this project's authors and are
  licensed under the [MIT License](LICENSE). The MIT License does **not** cover the third-party firmware files and
  instructions in `firmware/`, which remain © Harman International Industries.
- **No warranty:** THIS SOFTWARE AND FIRMWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED. IN NO
  EVENT SHALL THE AUTHORS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, INCLUDING DAMAGE TO YOUR DEVICE, ARISING FROM
  ITS USE.
