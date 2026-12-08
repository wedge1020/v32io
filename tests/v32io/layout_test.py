#!/usr/bin/env python3
"""
Checks the keyboard layouts of the adapter firmware against the keyboard
database they were made from, through the whole chain:

    HID key changes -> firmware compose layer (compose.c, built for the
    layout) -> what keyboard.h makes of what it sends -> the character

and compares that character with what libxkbcommon says the layout types, for
every key, with every combination of Shift, AltGr and caps lock. Dead keys
(then every letter, space and the same dead key again) are checked against
Unicode composition.

The model of keyboard.h reads its own source (lib/v32io/keyboard.h): the shift
table is the one of v32kbd_symbol(), not a copy.

Needs gcc, TinyUSB (for its HID definitions), libxkbcommon and its data. It is
not part of `make test`, which needs none of them:

    TINYUSB=/path/to/tinyusb/src python3 tests/v32io/layout_test.py [layout ...]

Without arguments it tests every layout of firmware/layouts. Layouts that
are only an #include of another one are tested too (the include is what is
being built).
"""
import sys
sys.dont_write_bytecode = True      # (they import gen-charset.py: leave no __pycache__ in tools/)
import concurrent.futures
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
import ctypes

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FW = os.path.join(ROOT, "firmware", "RP2350-USB-A", "src")
LAYOUTS = os.path.join(ROOT, "firmware", "layouts")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gen = load("gen_layouts", "tools/gen-layouts.py")
charset = gen.charset

HID_SHIFT_L, HID_ALT_R, HID_CAPS, HID_SPACE = 0xE1, 0xE6, 0x39, 0x2C
KEY_LSHIFT, KEY_RSHIFT, KEY_CAPSLOCK = 6, 7, 5          # keyboard.h V32KEY_


# ------------------------------------------------------------------ keyboard.h
def read_library():
    """The shift table of v32kbd_symbol(), from keyboard.h itself."""
    text = open(os.path.join(ROOT, "lib", "v32io", "keyboard.h"), encoding="utf-8").read()
    body = text[text.index("int  v32kbd_symbol"):]
    body = body[:body.index("return (symbol);")]
    table = {}
    for m in re.finditer(r"case '(\\?.)':\s*symbol\s*=\s*'(\\?.)';", body):
        unesc = lambda s: s[1] if s.startswith("\\") else s
        table[ord(unesc(m.group(1)))] = ord(unesc(m.group(2)))
    assert len(table) >= 20, "could not read the shift table of keyboard.h"
    return table


SHIFT_TABLE = read_library()


def lib_symbol(code, shift, caps):
    """keyboard.h v32kbd_symbol()."""
    if ord("a") <= code <= ord("z"):
        return code - 32 if shift != caps else code
    if shift:
        return SHIFT_TABLE.get(code, code)
    return code


class Program:
    """What a program reading keyboard.h sees, from the adapter's events."""
    def __init__(self):
        self.held = set()
        self.caps = False
        self.typed = []                 # characters it got (BIOS codes)

    def event(self, kind, code, pressed):
        if kind == "C":
            self.typed.append(code)
            return
        # a key event (K: as sent, A: another key): the library tracks held
        # keys and caps lock, and a press of a printable key types its symbol
        if pressed:
            self.held.add(code)
            if code == KEY_CAPSLOCK:
                self.caps = not self.caps
            if 32 <= code <= 126:
                shift = KEY_LSHIFT in self.held or KEY_RSHIFT in self.held
                self.typed.append(lib_symbol(code, shift, self.caps))
        else:
            self.held.discard(code)


# ------------------------------------------------------------------ the firmware
class Firmware:
    def __init__(self, exe):
        self.p = subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.program = Program()

    def send(self, cmd):
        self.p.stdin.write(cmd + "\n")
        self.p.stdin.flush()
        return self.p.stdout.readline().split()

    def reset(self):
        self.send("R")
        self.program = Program()

    def key(self, usage, pressed):
        for act in self.send("%s %d" % ("P" if pressed else "U", usage)):
            kind, code = act.split(":")
            self.program.event(kind, int(code), pressed)

    def close(self):
        self.p.stdin.close()
        self.p.wait()


def build(name, tinyusb, workdir):
    exe = os.path.join(workdir, name)
    cmd = ["gcc", "-O1", "-Wall", "-Wextra", "-Werror", "-I", os.path.join(HERE, "stub"),
           "-I", tinyusb, "-I", FW, "-I", LAYOUTS, "-DV32_LAYOUT_FILE=\"%s.h\"" % name,
           os.path.join(HERE, "layout_harness.c"), os.path.join(FW, "compose.c"),
           os.path.join(FW, "keymap.c"), "-o", exe]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("build of %s failed:\n%s" % (name, r.stderr))
    return exe


# ------------------------------------------------------------------ the oracle
class Oracle:
    def __init__(self, x, ctx, evdev, layout, variant):
        names = gen.RuleNames(b"evdev", b"pc105", layout.encode(),
                              variant.encode() if variant else None, None)
        self.x = x
        self.map = x.xkb_keymap_new_from_names(ctx, ctypes.byref(names), 0)
        self.evdev = evdev

    def typed(self, usage, shift, altgr, caps):
        """('char', unicode) | ('dead', keysym) | None"""
        x = self.x
        name = dict(gen.KEYS)[usage] if False else {u: n for u, n in gen.KEYS}[usage]
        st = x.xkb_state_new(self.map)
        e = self.evdev
        if caps:
            x.xkb_state_update_key(st, e["KEY_CAPSLOCK"] + 8, 1)
            x.xkb_state_update_key(st, e["KEY_CAPSLOCK"] + 8, 0)
        if altgr:
            x.xkb_state_update_key(st, e["KEY_RIGHTALT"] + 8, 1)
        if shift:
            x.xkb_state_update_key(st, e["KEY_LEFTSHIFT"] + 8, 1)
        kc = e[name] + 8
        sym, uni = x.xkb_state_key_get_one_sym(st, kc), x.xkb_state_key_get_utf32(st, kc)
        x.xkb_state_unref(st)
        if sym in gen.DEAD_KEYSYMS:
            return ("dead", gen.DEAD_KEYSYMS[sym])
        if uni:
            return ("char", uni)
        return None


def expected_code(t):
    """The BIOS code a typed character gives, or None (nothing)."""
    if t is None or t[0] != "char":
        return None
    code = charset.code_of(chr(t[1]))
    return code if code is not None and code >= 0x0E else None


# ------------------------------------------------------------------ tests
def type_key(fw, usage, shift, altgr, caps):
    """Press the modifiers and the key, release all; what the program got."""
    fw.reset()
    if caps:
        fw.key(HID_CAPS, True)
        fw.key(HID_CAPS, False)
    if shift:
        fw.key(HID_SHIFT_L, True)
    if altgr:
        fw.key(HID_ALT_R, True)
    fw.program.typed = []
    fw.key(usage, True)
    got = list(fw.program.typed)
    fw.key(usage, False)
    if altgr:
        fw.key(HID_ALT_R, False)
    if shift:
        fw.key(HID_SHIFT_L, False)
    after = list(fw.program.typed)
    return got, after


def test_layout(name, layout, variant, tinyusb, workdir, x, ctx, evdev):
    errors = []
    exe = build(name, tinyusb, workdir)
    fw = Firmware(exe)
    oracle = Oracle(x, ctx, evdev, layout, variant)
    keys = [u for u, _ in gen.KEYS]
    checks = 0

    for usage in keys:
        for shift in (0, 1):
            for altgr in (0, 1):
                for caps in (0, 1):
                    got, after = type_key(fw, usage, shift, altgr, caps)
                    t = oracle.typed(usage, shift, altgr, caps)
                    want = expected_code(t)
                    # what the font has no glyph for with caps lock on (a
                    # capital sharp s) is typed as it is without it
                    if caps and want is None and not (t and t[0] == "dead"):
                        want = expected_code(oracle.typed(usage, shift, altgr, 0))
                    expect = [want] if want is not None else []
                    checks += 1
                    if got != expect:
                        errors.append("%s usage 0x%02X shift=%d altgr=%d caps=%d: got %s, xkb types %s"
                                      % (name, usage, shift, altgr, caps, got, t))
                    if after != got:
                        errors.append("%s usage 0x%02X: something more typed on release: %s"
                                      % (name, usage, after))

    # dead keys: the dead key, then each letter (and space, and itself)
    letters = [u for u in keys if 0x04 <= u <= 0x1D]
    for usage in keys:
        for shift in (0, 1):
            for altgr in (0, 1):
                t = oracle.typed(usage, shift, altgr, 0)
                if t is None or t[0] != "dead":
                    continue
                kind = t[1]
                mark = gen.DEAD_MARKS[kind]
                accent = charset.code_of(gen.DEAD_STANDALONE[kind]) if gen.DEAD_STANDALONE[kind] else None

                def run(second_usage, second_shift):
                    fw.reset()
                    if shift:
                        fw.key(HID_SHIFT_L, True)
                    if altgr:
                        fw.key(HID_ALT_R, True)
                    fw.key(usage, True)
                    fw.key(usage, False)
                    if altgr:
                        fw.key(HID_ALT_R, False)
                    if shift:
                        fw.key(HID_SHIFT_L, False)
                    fw.program.typed = []
                    if second_shift:
                        fw.key(HID_SHIFT_L, True)
                    fw.key(second_usage, True)
                    fw.key(second_usage, False)
                    if second_shift:
                        fw.key(HID_SHIFT_L, False)
                    return list(fw.program.typed)

                for lu in letters:
                    for ls in (0, 1):
                        lt = oracle.typed(lu, ls, 0, 0)
                        if lt is None or lt[0] != "char":
                            continue
                        base = chr(lt[1])
                        if not base.isascii() or not base.isalpha():
                            continue
                        comp = unicodedata.normalize("NFC", base + mark)
                        ccode = charset.code_of(comp) if len(comp) == 1 else None
                        if ccode is not None and ccode >= 0x80:
                            want = [ccode]
                        else:
                            want = ([accent] if accent else []) + [ord(base)]
                        got = run(lu, ls)
                        checks += 1
                        if got != want:
                            errors.append("%s dead %s (0x%02X s=%d a=%d) + %r: got %s, want %s"
                                          % (name, gen.DEAD_NAMES[kind], usage, shift, altgr, base, got, want))
                got = run(HID_SPACE, 0)
                checks += 1
                if got != ([accent] if accent else []):
                    errors.append("%s dead %s + space: got %s" % (name, gen.DEAD_NAMES[kind], got))
                got = run(usage, shift)       # the same dead key again
                checks += 1
                # (same key, same shift; AltGr is not held the second time, so
                # only compared when the key does not need it)
                if not altgr:
                    if got != ([accent] if accent else []):
                        errors.append("%s dead %s twice: got %s" % (name, gen.DEAD_NAMES[kind], got))

    fw.close()
    return name, checks, errors


def main():
    tinyusb = os.environ.get("TINYUSB")
    if not tinyusb or not os.path.isdir(tinyusb):
        sys.exit("layout_test.py: set TINYUSB to the src folder of TinyUSB (for its HID definitions)")
    x = gen.load_xkb()
    ctx = x.xkb_context_new(0)
    x.xkb_context_set_log_level(ctx, 10)
    evdev = gen.evdev_codes()
    known = {n: (l, v) for n, l, v, _ in gen.layout_list()}

    names = sys.argv[1:] or sorted(f[:-2] for f in os.listdir(LAYOUTS)
                                    if f.endswith(".h") and f != "layout_dead.h")
    total, bad = 0, 0
    with tempfile.TemporaryDirectory() as work:
        # (each layout is built and run on its own; xkb itself is not
        # thread-safe to share, so the oracle runs in the main thread)
        with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
            exes = {n: pool.submit(build, n, tinyusb, work) for n in names}
            for n in names:
                exes[n].result()
        for n in names:
            layout, variant = known[n]
            name, checks, errors = test_layout(n, layout, variant, tinyusb, work, x, ctx, evdev)
            total += checks
            if errors:
                bad += 1
                print("FAIL %s: %d problems" % (n, len(errors)))
                for e in errors[:8]:
                    print("   ", e)
    print("%s: %d layouts, %d checks, %d layouts with problems"
          % ("FAIL" if bad else "PASS", len(names), total, bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
