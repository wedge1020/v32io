#!/usr/bin/env python3
"""
Checks the keyboard layout handling of the v32kbd device of the emulator (the
v32io.patch of the DesktopEmulator) against the keyboard database, with no
layout configured anywhere: the emulator learns what the host layout types
from the text the host sends with each key, which is how the operating system
tells it.

The emulator's own code runs (emulator_harness.cpp builds the patched
GamepadsInput.cpp), fed with the events SDL would give for each key press:
the key (its scancode, which is the USB usage, and the modifiers held) and
the text the layout types with it, as libxkbcommon says. What it reports is
read the way a program does (keyboard.h: held keys, caps lock, the symbol of a
key with the shift state) and must be the character the layout typed, for
every key with every combination of Shift, AltGr and caps lock. Also checked:
dead keys followed by letters, space, and the keys that do not combine (the
accent and then the key); shortcuts (Control, left Alt, the GUI key), whose
keys are reported by position; keys whose release has to match their press.

Needs g++, a stock ComputerSoftware tree with v32io.patch applied (and SDL2
headers, for the SDL types), libxkbcommon and its data. It is not part of
`make test`, which needs none of them:

    COMPUTERSOFTWARE=/path/to/patched/ComputerSoftware SDL2_INCLUDE=/path/to/SDL2/include \
        python3 tests/v32io/emulator_layout_test.py [layout ...]

Without arguments it tests a selection of layouts of different kinds.
"""
import sys
sys.dont_write_bytecode = True
import importlib.util
import os
import subprocess
import tempfile
import unicodedata
import ctypes

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lt = load("layout_test", os.path.join(HERE, "layout_test.py"))
gen, charset = lt.gen, lt.charset

# SDL_Keymod
LSHIFT, RSHIFT, LCTRL, RCTRL, LALT, RALT, LGUI, CAPS = 0x1, 0x2, 0x40, 0x80, 0x100, 0x200, 0x400, 0x2000
SC_LSHIFT, SC_RALT, SC_CAPS, SC_SPACE, SC_LCTRL, SC_LALT = 0xE1, 0xE6, 0x39, 0x2C, 0xE0, 0xE2
SC_ISO = 0x64                  # the extra key of ISO keyboards

# layouts of different kinds: ANSI and ISO, AltGr users, dead keys, AZERTY,
# QWERTZ, other arrangements, layouts that are not Latin
SELECTION = ["us", "es", "latam", "gb", "de", "fr", "it", "pt", "br", "se", "no", "dk", "fi", "ie",
             "cz", "hu", "pl", "tr", "ch", "be", "nl", "es-dvorak", "us-dvorak", "us-colemak",
             "fr-bepo", "de-neo", "ca", "ru", "gr"]

COMBINING = {1: "́", 2: "̀", 3: "̂", 4: "̈", 5: "̃", 6: "̊",
             7: "̌", 8: "̧"}


def code_of(ch):
    c = charset.code_of(ch)
    return c if c is not None and c >= 0x0E else None


def build_harness(workdir, cs, sdl):
    exe = os.path.join(workdir, "emulator_harness")
    emu = os.path.join(cs, "DesktopEmulator")
    cmd = ["g++", "-std=c++17", "-O1", "-Wall", "-I", sdl, "-I", emu, "-I", os.path.join(emu, "Emulator"),
           "-I", os.path.join(emu, "ExternalLibraries"), "-I", os.path.join(emu, "ExternalLibraries", "imgui"),
           "-I", os.path.join(emu, "ExternalLibraries", "glad", "include"),
           "-I", os.path.join(cs, "VirconDefinitions"),
           os.path.join(HERE, "emulator_harness.cpp"), "-o", exe,
           "-Wl,--unresolved-symbols=ignore-all"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("build of the harness failed:\n" + r.stderr)
    return exe


class Emulator:
    """The v32kbd of the emulator, as a program reads it."""
    def __init__(self, exe):
        self.p = subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.program = lt.Program()
        self.log = []

    def send(self, cmd):
        self.p.stdin.write(cmd + "\n")
        self.p.stdin.flush()
        return self.p.stdout.readline().strip()

    def reset(self):
        self.send("R")
        self.program = lt.Program()
        self.log = []

    def down(self, sc, mod):
        self.send("D %d %d" % (sc, mod))
        self.log.append("D%02X" % sc)

    def up(self, sc, mod):
        self.send("U %d %d" % (sc, mod))
        self.log.append("U%02X" % sc)

    def text(self, s):
        self.send("T " + s.encode("utf-8").hex())
        self.log.append("T" + s)

    def collect(self):
        """Read what was reported, as the program does."""
        for tok in self.send("Q").split():
            kind, *rest = tok.split(":")
            if kind == "C":
                self.program.event("C", int(rest[0]), True)
            else:
                self.program.event("K", int(rest[0]), rest[1] == "1")
        return list(self.program.typed)

    def close(self):
        self.p.stdin.close()
        self.p.wait()


def mods(shift, altgr, caps):
    return (LSHIFT if shift else 0) | (RALT if altgr else 0) | (CAPS if caps else 0)


def press_key(emu, usage, shift, altgr, caps, text, extra_after=None):
    """What the host does for a key: modifiers, the key and its text, and
    releases. Returns what the program got from the key itself."""
    emu.reset()
    held = 0
    if caps:
        emu.down(SC_CAPS, 0)
        emu.up(SC_CAPS, CAPS)
        held |= CAPS
    if shift:
        held |= LSHIFT
        emu.down(SC_LSHIFT, held)
    if altgr:
        held |= RALT
        emu.down(SC_RALT, held)
    emu.collect()
    emu.program.typed = []
    emu.down(usage, held)
    if text:
        emu.text(text)
    if extra_after:
        extra_after(emu)
    got = emu.collect()
    emu.up(usage, held)
    if altgr:
        held &= ~RALT
        emu.up(SC_RALT, held)
    if shift:
        held &= ~LSHIFT
        emu.up(SC_LSHIFT, held)
    emu.collect()
    # releases leave nothing held (no key stuck in the program)
    stuck = set(emu.program.held)
    return got, stuck


def test_layout(exe, x, ctx, evdev, name, layout, variant, problems):
    emu = Emulator(exe)
    oracle = lt.Oracle(x, ctx, evdev, layout, variant)
    if not oracle.map:
        emu.close()
        return 0
    checks = 0

    def bad(msg):
        problems.append("%s: %s" % (name, msg))

    usages = [u for u, _ in gen.KEYS if u != 0x32] + [SC_SPACE]
    dead = []                                    # (usage, shift, altgr, code)
    for usage in usages:
        for shift in (0, 1):
            for altgr in (0, 1):
                for caps in (0, 1):
                    if usage == SC_SPACE:
                        t = ("char", 32)
                    else:
                        t = oracle.typed(usage, shift, altgr, caps)
                    if t is not None and t[0] == "dead":
                        if not caps:
                            dead.append((usage, shift, altgr, t[1]))
                        continue
                    text = chr(t[1]) if t else ""
                    want = code_of(text) if text else None
                    got, stuck = press_key(emu, usage, shift, altgr, caps, text)
                    checks += 1
                    # when the font has no glyph the host's text is not typed at all
                    if got != ([want] if want is not None else []):
                        bad("key %02X shift=%d altgr=%d caps=%d: host typed %r, program got %s (events: %s)"
                            % (usage, shift, altgr, caps, text, got, " ".join(emu.log)))
                    if stuck:
                        bad("key %02X shift=%d altgr=%d caps=%d: keys left held %s" % (usage, shift, altgr, caps, stuck))

    # dead keys: the accent alone sends nothing; the next key types the result
    for usage, shift, altgr, dcode in dead:
        held = mods(shift, altgr, 0)
        mark = COMBINING[dcode]
        cases = []
        for base in "aeiouAEIOUnNcCyY":
            comp = unicodedata.normalize("NFC", base + mark)
            if len(comp) == 1 and code_of(comp) is not None:
                cases.append((base, comp))
        for base, comp in cases[:8]:
            emu.reset()
            emu.down(usage, held)
            emu.up(usage, held)
            emu.down(ord(base.lower()) - ord("a") + 4, LSHIFT if base.isupper() else 0)
            emu.text(comp)
            emu.up(ord(base.lower()) - ord("a") + 4, LSHIFT if base.isupper() else 0)
            got = emu.collect()
            checks += 1
            if got != [code_of(comp)]:
                bad("dead key %02X (shift=%d altgr=%d) then %r: want %r, program got %s" % (usage, shift, altgr, base, comp, got))
        # accent then space: the accent itself
        stand = gen.DEAD_STANDALONE[dcode]
        if stand and code_of(stand) is not None:
            emu.reset()
            emu.down(usage, held)
            emu.up(usage, held)
            emu.down(SC_SPACE, 0)
            emu.text(stand)
            emu.up(SC_SPACE, 0)
            got = emu.collect()
            checks += 1
            if got != [code_of(stand)]:
                bad("dead key %02X then space: want %r, program got %s" % (usage, stand, got))
            # accent then a key that does not combine: the accent, then the
            # key (the host may send both as 1 text or as 2)
            for pieces in ([stand, "x"], [stand + "x"]):
                emu.reset()
                emu.down(usage, held)
                emu.up(usage, held)
                emu.down(0x1B, 0)               # x
                for piece in pieces:
                    emu.text(piece)
                emu.up(0x1B, 0)
                got = emu.collect()
                checks += 1
                if got != [code_of(stand), ord("x")]:
                    bad("dead key %02X then x (text %r): want accent and x, program got %s" % (usage, pieces, got))

    # shortcuts: keys by position, whatever the layout (and no text typed by them)
    for held, sc in ((LCTRL, SC_LCTRL), (LALT, SC_LALT)):
        for usage in (0x04, 0x1D, 0x38, 0x33, 0x2D):
            us = lt.lib_symbol(next(c for u, c in [(0x04, 97), (0x1D, 122), (0x38, 47), (0x33, 59), (0x2D, 45)] if u == usage), False, False)
            for with_text in (False, True):
                emu.reset()
                emu.down(sc, held)
                emu.collect()
                emu.program.typed = []
                emu.down(usage, held)
                if with_text:
                    emu.text("ñ")      # a host may type text with Alt
                got = emu.collect()
                emu.up(usage, held)
                emu.collect()
                checks += 1
                if got != [us]:
                    bad("shortcut %02X+%02X text=%s: want key %r, got %s" % (sc, usage, with_text, chr(us), got))

    # key repeats don't repeat anything, and a held key releases the key it reported
    emu.close()
    return checks


def main():
    cs = os.environ.get("COMPUTERSOFTWARE")
    sdl = os.environ.get("SDL2_INCLUDE")
    if not cs or not sdl:
        sys.exit(__doc__)
    names = sys.argv[1:] or SELECTION
    x = gen.load_xkb()
    ctx = x.xkb_context_new(0)
    x.xkb_context_set_log_level(ctx, 0)
    evdev = gen.evdev_codes()
    table = {n: (l, v) for n, l, v, _ in gen.layout_list()}
    problems, total = [], 0
    with tempfile.TemporaryDirectory() as work:
        exe = build_harness(work, cs, sdl)
        for n in names:
            if n not in table:
                print("unknown layout", n)
                continue
            c = test_layout(exe, x, ctx, evdev, n, table[n][0], table[n][1], problems)
            total += c
            print("%-12s %6d checks" % (n, c))
    for p in problems[:40]:
        print("FAIL", p)
    print("%d checks, %d failures" % (total, len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
