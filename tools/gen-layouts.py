#!/usr/bin/env python3
"""
Generates the keyboard layout tables of the v32io adapter firmware from the
X11 keyboard database (xkeyboard-config), read through libxkbcommon:

    firmware/layouts/<name>.h        one table per layout (or layout+variant)
    firmware/layouts/layout_dead.h   dead keys: their accents and letter pairs
    docs/v32io/LAYOUTS.md            the list of layouts, to choose one

A USB keyboard only says WHICH KEY is down (a HID usage), never what the
computer's layout would type. So the adapter needs, for each key, the
character it types on the layout of the keyboard: plain, with Shift, with
AltGr (the right Alt) and with both. This script asks libxkbcommon for exactly
that, so the tables are what a Linux/X11 system types, for every layout the
database has whose characters mostly are in the Vircon32 BIOS font
(Windows-1252, see tools/gen-charset.py, which defines the font).

The adapter is built for ONE layout, chosen when building the firmware:

    cmake -DV32_LAYOUT=es ..         (a name from docs/v32io/LAYOUTS.md)

Needs libxkbcommon and its keyboard data (xkeyboard-config), only to run
THIS script: the generated files are part of the repository, and building
the firmware needs nothing of them.

    python3 tools/gen-layouts.py            write the files
    python3 tools/gen-layouts.py --check    say if the files are out of date
    python3 tools/gen-layouts.py --list     list the layouts, write nothing
"""
import sys
sys.dont_write_bytecode = True      # (they import gen-charset.py: leave no __pycache__ in tools/)
import ctypes
import importlib.util
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(ROOT, "firmware", "layouts")
DOCFILE = os.path.join(ROOT, "docs", "v32io", "LAYOUTS.md")
XKB_RULES = "/usr/share/X11/xkb/rules/evdev.lst"
EVDEV_CODES = "/usr/include/linux/input-event-codes.h"

# the BIOS font is defined once, in gen-charset.py
_spec = importlib.util.spec_from_file_location(
    "gen_charset", os.path.join(ROOT, "tools", "gen-charset.py"))
charset = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(charset)

# ------------------------------------------------------------------ keys
# HID keyboard usage -> Linux evdev key name. Only the keys that type
# characters and that are not the same on every layout: the letters, the
# digits, the punctuation, and the extra key of the ISO keyboards. Space,
# Enter, Tab, Backspace, Escape, the cursor, function and numeric keypad
# keys are reported as keys on every layout.
KEYS = []
for i in range(26):
    KEYS.append((0x04 + i, "KEY_" + chr(ord("A") + i)))
for i in range(9):
    KEYS.append((0x1E + i, "KEY_%d" % (i + 1)))
KEYS.append((0x27, "KEY_0"))
KEYS += [
    (0x2D, "KEY_MINUS"), (0x2E, "KEY_EQUAL"), (0x2F, "KEY_LEFTBRACE"),
    (0x30, "KEY_RIGHTBRACE"), (0x31, "KEY_BACKSLASH"),
    (0x32, "KEY_BACKSLASH"),     # "Europe 1": the key next to Enter of ISO keyboards
    (0x33, "KEY_SEMICOLON"), (0x34, "KEY_APOSTROPHE"), (0x35, "KEY_GRAVE"),
    (0x36, "KEY_COMMA"), (0x37, "KEY_DOT"), (0x38, "KEY_SLASH"),
    (0x64, "KEY_102ND"),         # "Europe 2": the key next to the left Shift of ISO keyboards
]

# dead keys the font can combine: xkb keysym -> (code in the tables, name)
# (codes 1 to 8 are not characters of the font, so a table can hold them)
DEAD_KEYSYMS = {
    0xFE51: 1,   # dead_acute
    0xFE50: 2,   # dead_grave
    0xFE52: 3,   # dead_circumflex
    0xFE57: 4,   # dead_diaeresis
    0xFE53: 5,   # dead_tilde
    0xFE58: 6,   # dead_abovering
    0xFE5A: 7,   # dead_caron
    0xFE5B: 8,   # dead_cedilla
}
DEAD_NAMES = ["", "ACUTE", "GRAVE", "CIRCUMFLEX", "DIAERESIS", "TILDE",
              "RING", "CARON", "CEDILLA"]
DEAD_STANDALONE = [None, "´", "`", "^", "¨", "~", "°", None, "¸"]
DEAD_MARKS = [None, "́", "̀", "̂", "̈", "̃",
              "̊", "̌", "̧"]

MIN_LETTERS = 20        # of the 26 letter keys, those that type a Latin letter
MIN_COVERAGE = 0.85     # of what the layout types, the part the font has


# ------------------------------------------------------------------ xkb
class RuleNames(ctypes.Structure):
    _fields_ = [("rules", ctypes.c_char_p), ("model", ctypes.c_char_p),
                ("layout", ctypes.c_char_p), ("variant", ctypes.c_char_p),
                ("options", ctypes.c_char_p)]


def load_xkb():
    try:
        x = ctypes.CDLL("libxkbcommon.so.0")
    except OSError:
        sys.exit("gen-layouts.py needs libxkbcommon (libxkbcommon.so.0) and "
                 "xkeyboard-config (/usr/share/X11/xkb)")
    p = ctypes.c_void_p
    x.xkb_context_new.restype = p
    x.xkb_context_new.argtypes = [ctypes.c_int]
    x.xkb_context_set_log_level.argtypes = [p, ctypes.c_int]
    x.xkb_keymap_new_from_names.restype = p
    x.xkb_keymap_new_from_names.argtypes = [p, ctypes.POINTER(RuleNames), ctypes.c_int]
    x.xkb_keymap_unref.argtypes = [p]
    x.xkb_state_new.restype = p
    x.xkb_state_new.argtypes = [p]
    x.xkb_state_unref.argtypes = [p]
    x.xkb_state_update_key.restype = ctypes.c_int
    x.xkb_state_update_key.argtypes = [p, ctypes.c_uint32, ctypes.c_int]
    x.xkb_state_key_get_one_sym.restype = ctypes.c_uint32
    x.xkb_state_key_get_one_sym.argtypes = [p, ctypes.c_uint32]
    x.xkb_state_key_get_utf32.restype = ctypes.c_uint32
    x.xkb_state_key_get_utf32.argtypes = [p, ctypes.c_uint32]
    return x


def evdev_codes():
    codes = {}
    with open(EVDEV_CODES) as f:
        for line in f:
            m = re.match(r"#define\s+(KEY_\w+)\s+(\d+)\s*$", line)
            if m:
                codes[m.group(1)] = int(m.group(2))
    return codes


def layout_list():
    """[(name, layout, variant, description)] from the rules file."""
    section, layouts, out = None, {}, []
    with open(XKB_RULES, encoding="utf-8") as f:
        for line in f:
            if line.startswith("!"):
                section = line.split()[1]
                continue
            if not line.strip() or section not in ("layout", "variant"):
                continue
            parts = line.split(None, 1)
            if section == "layout":
                layouts[parts[0]] = parts[1].strip()
                out.append((parts[0], parts[0], "", parts[1].strip()))
            else:
                m = re.match(r"([^:\s]+):\s*(.*)", parts[1].strip())
                if m:
                    out.append(("%s-%s" % (m.group(1), parts[0]), m.group(1),
                                parts[0], m.group(2)))
    names = []
    for n, l, v, d in out:
        n = re.sub(r"[^a-z0-9-]", "_", n.lower())
        names.append((n, l, v, d))
    assert len({n for n, *_ in names}) == len(names), "layout names collide"
    return names


# ------------------------------------------------------------------ tables
def to_code(sym, utf32):
    """What a key level types: a BIOS code, a dead key (1-8), or 0 (nothing,
    or something the font has no glyph for). Also: the Unicode character."""
    if sym in DEAD_KEYSYMS:
        return DEAD_KEYSYMS[sym], None
    if utf32 == 0:
        return 0, None
    ch = chr(utf32)
    code = charset.code_of(ch)
    if code is None or code < 0x0E:
        return 0, ch
    return code, ch


def build(x, ctx, evdev, layout, variant):
    names = RuleNames(b"evdev", b"pc105", layout.encode(),
                      variant.encode() if variant else None, None)
    keymap = x.xkb_keymap_new_from_names(ctx, ctypes.byref(names), 0)
    if not keymap:
        return None
    ralt, lshift, caps = (evdev["KEY_RIGHTALT"] + 8, evdev["KEY_LEFTSHIFT"] + 8,
                          evdev["KEY_CAPSLOCK"] + 8)

    def level(kc, shift, altgr, lock):
        st = x.xkb_state_new(keymap)
        if lock:
            x.xkb_state_update_key(st, caps, 1)
            x.xkb_state_update_key(st, caps, 0)
        if altgr:
            x.xkb_state_update_key(st, ralt, 1)
        if shift:
            x.xkb_state_update_key(st, lshift, 1)
        r = (x.xkb_state_key_get_one_sym(st, kc), x.xkb_state_key_get_utf32(st, kc))
        x.xkb_state_unref(st)
        return r

    entries, wanted, typed, in_font, latin = [], 0, 0, 0, 0
    for usage, name in KEYS:
        kc = evdev[name] + 8
        codes, chars = [], []
        for shift, altgr in ((0, 0), (1, 0), (0, 1), (1, 1)):
            code, ch = to_code(*level(kc, shift, altgr, 0))
            codes.append(code)
            chars.append(ch)
        # the same with caps lock on. What the font has no glyph for (a
        # capital sharp s, a Greek capital mu) falls back to what the key
        # types without caps lock, which is better than typing nothing
        capslevels = []
        for i, (shift, altgr) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
            c_code, _ = to_code(*level(kc, shift, altgr, 1))
            capslevels.append(c_code if c_code != 0 else codes[i])
        entries.append((usage, tuple(codes), tuple(capslevels), chars))
        if usage != 0x32:                      # same key as 0x31
            for lv in (0, 1):
                if chars[lv] is not None or codes[lv]:
                    typed += 1
                    if codes[lv]:
                        in_font += 1
        if 0x04 <= usage <= 0x1D:
            ch = chars[0]
            if ch and ch.isalpha() and unicodedata.name(ch, "").startswith("LATIN") and codes[0]:
                latin += 1
    x.xkb_keymap_unref(keymap)
    coverage = in_font / typed if typed else 0.0
    return entries, latin, coverage


def show(code, ch):
    """The character for a comment. Never a backslash (a comment that ends in
    one continues on the next line of C) nor a comment end."""
    if 1 <= code <= 8:
        return "dead_" + DEAD_NAMES[code].lower()
    if code == 0:
        if ch is None:
            return "-"
        # (control and separator characters would break a line of C)
        if not ch.isprintable() or ch in "\\/*":
            return "(U+%04X not in font)" % ord(ch)
        return "(%s not in font)" % ch
    c = chr(charset.high_unicode(code) if code >= 0x80 else
            charset.GLYPHS.get(code, code))
    if not c.isprintable():                     # (the soft hyphen, for one)
        return "U+%04X" % ord(c)
    return {"\\": "backslash", "/": "slash"}.get(c, c)


def table_text(name, desc, entries, coverage):
    w = []
    w.append("// GENERATED by tools/gen-layouts.py: do not edit by hand.")
    w.append("//")
    w.append("// Keyboard layout \"%s\": %s" % (name, desc))
    w.append("// (xkeyboard-config; %d%% of what it types is in the BIOS font.)" % round(coverage * 100))
    w.append("// For each key: plain, Shift, AltGr, AltGr + Shift; then the same with caps")
    w.append("// lock on. Every value is a BIOS font code, 0 (nothing), or a dead key (1-8,")
    w.append("// see layout_dead.h).")
    w.append("")
    w.append("#define V32_LAYOUT_DESC \"%s\"" % desc.replace('"', "'"))
    w.append("")
    w.append("static const layout_key_t layout_keys[] =")
    w.append("{")
    w.append("    // usage  plain, shift, altgr, altgr+shift;  the same with caps lock")
    for usage, codes, caps, chars in entries:
        shown = " ".join(show(c, ch) for c, ch in zip(codes, chars))
        w.append("    { 0x%02X, { 0x%02X, 0x%02X, 0x%02X, 0x%02X }, { 0x%02X, 0x%02X, 0x%02X, 0x%02X } },  // %s"
                 % ((usage,) + codes + caps + (shown,)))
    w.append("};")
    w.append("")
    return "\n".join(w)


def dead_text():
    w = []
    w.append("// GENERATED by tools/gen-layouts.py: do not edit by hand.")
    w.append("//")
    w.append("// Dead keys of the layouts: the accent each types by itself, and the")
    w.append("// letters it combines with that the BIOS font has.")
    w.append("")
    w.append("#ifndef LAYOUT_DEAD_H_")
    w.append("#define LAYOUT_DEAD_H_")
    w.append("")
    w.append("enum { LAYOUT_DEAD_NONE = 0, " + ", ".join(
        "LAYOUT_DEAD_" + n for n in DEAD_NAMES[1:]) + " };")
    w.append("")
    w.append("// the character a dead key types by itself (0: the font has none)")
    w.append("static const uint8_t layout_dead_char[] =")
    w.append("{")
    w.append("    0,")
    for i in range(1, len(DEAD_NAMES)):
        s = DEAD_STANDALONE[i]
        code = charset.code_of(s) if s else None
        w.append("    0x%02X,  // %s %s" % (code or 0, DEAD_NAMES[i].lower(), s or "(none)"))
    w.append("};")
    w.append("")
    w.append("// dead key + letter")
    w.append("typedef struct { uint8_t dead; char base; uint8_t code; } layout_pair_t;")
    w.append("static const layout_pair_t layout_pairs[] =")
    w.append("{")
    for i in range(1, len(DEAD_NAMES)):
        for base in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz":
            comp = unicodedata.normalize("NFC", base + DEAD_MARKS[i])
            if len(comp) == 1:
                code = charset.code_of(comp)
                if code and code >= 0x80:
                    w.append("    { LAYOUT_DEAD_%-10s '%s', 0x%02X },  // %s"
                             % (DEAD_NAMES[i] + ",", base, code, comp))
    w.append("};")
    w.append("")
    w.append("#endif")
    w.append("")
    return "\n".join(w)


# ------------------------------------------------------------------ doc
def doc_text(rows, skipped):
    w = []
    w.append("# Keyboard layouts of the v32io adapter")
    w.append("")
    w.append("<!-- GENERATED by tools/gen-layouts.py: do not edit by hand. -->")
    w.append("")
    w.append("A USB keyboard only tells the adapter which *key* is down, never what the")
    w.append("keyboard's layout makes of it. The adapter types as a US keyboard unless it is")
    w.append("built for another layout, and a layout is chosen **when building the firmware**:")
    w.append("")
    w.append("```")
    w.append("cmake -DV32_LAYOUT=es ..        # Spanish")
    w.append("cmake -DV32_LAYOUT=de ..        # German")
    w.append("cmake -DV32_LAYOUT=us-dvorak .. # US Dvorak")
    w.append("```")
    w.append("")
    w.append("The names below are the ones to give. Without `V32_LAYOUT` (or with `us`) the")
    w.append("adapter is as it always was, with its AltGr compose layer (see `COMPOSE.md`).")
    w.append("")
    w.append("## What a layout does")
    w.append("")
    w.append("The tables are generated from the X11 keyboard database (`xkeyboard-config`),")
    w.append("so a layout types what Linux types with it: plain, with Shift, with AltGr (the")
    w.append("**right Alt**) and with both, each also with caps lock on, and dead keys (a dead accent key, then")
    w.append("a letter: `´` then `a` types `á`). For each key, the adapter then does what")
    w.append("lets the most programs work:")
    w.append("")
    w.append("* If the program would get the same character from some key of a **US keyboard**")
    w.append("  (with the Shift and caps lock it has now), the adapter reports that **key**.")
    w.append("  So `keyboard.h` gives the character, `v32kbd_pressed()` and the held keys keep")
    w.append("  working, and a program built before layouts existed needs nothing. On a")
    w.append("  French keyboard, the key labelled `A` is reported as the key `a`.")
    w.append("* Otherwise (`\"` on Shift + 2 of a Spanish keyboard, AltGr characters, accented")
    w.append("  letters) it sends a **typed character**, as the AltGr compose layer does (see")
    w.append("  `PROTOCOLS.md`): the program gets the character, and no key. Programs built")
    w.append("  before typed characters existed ignore it.")
    w.append("")
    w.append("Control, left Alt and the Windows key held: the keys are reported as they are,")
    w.append("by position, so shortcuts work the same on every layout. Alt codes (left Alt")
    w.append("and the numeric keypad) and the numeric keypad itself work on every layout.")
    w.append("")
    w.append("Only characters the Vircon32 BIOS font has can be typed. A layout key that types")
    w.append("something else (for example `ł` or `ě`) types nothing. The column *In font* is the")
    w.append("part of what the layout types (plain and with Shift) that the font has. A layout")
    w.append("is listed only if it is mostly Latin and at least %d%% in the font." % round(MIN_COVERAGE * 100))
    w.append("")
    w.append("Caps lock is what the adapter mirrors from the key presses, as `keyboard.h` does")
    w.append("(it toggles on each press of the key), and not the light of the keyboard.")
    w.append("")
    w.append("Layouts that put AltGr somewhere other than the right Alt key (like Neo) only")
    w.append("have their plain and Shift levels.")
    w.append("")
    w.append("## Layouts")
    w.append("")
    w.append("| Name | Layout | In font | Same as |")
    w.append("| ---- | ------ | ------- | ------- |")
    for name, desc, cov, canon in rows:
        w.append("| `%s` | %s | %d%% | %s |" % (
            name, desc.replace("|", "/"), round(cov * 100),
            ("`%s`" % canon) if canon != name else ""))
    w.append("")
    w.append("Not listed (%d): layouts that are not mostly Latin (Arabic, Cyrillic, Greek," % len(skipped))
    w.append("Hebrew, Indic, CJK...), or that the font has too little of; their characters")
    w.append("cannot be drawn by a Vircon32 program.")
    w.append("")
    return "\n".join(w)


# ------------------------------------------------------------------ main
def main():
    args = sys.argv[1:]
    x = load_xkb()
    ctx = x.xkb_context_new(0)
    x.xkb_context_set_log_level(ctx, 10)       # only critical messages
    evdev = evdev_codes()

    built, skipped = [], []
    for name, layout, variant, desc in layout_list():
        r = build(x, ctx, evdev, layout, variant)
        if r is None:
            skipped.append(name)
            continue
        entries, latin, coverage = r
        if (latin < MIN_LETTERS or coverage < MIN_COVERAGE
                or not any(e[1][0] for e in entries)):
            skipped.append(name)
            continue
        built.append((name, desc, entries, coverage))

    # layouts that type the same (after the font) share one table: the one
    # of the plainest description (so "us" and not "cn", "de" and not "at")
    groups, descs = {}, {}
    for name, desc, entries, coverage in built:
        descs[name] = desc
        groups.setdefault(tuple((e[0], e[1], e[2]) for e in entries), []).append(name)
    canon_name = {}
    for names in groups.values():
        best = min(names, key=lambda n: (n != "us", len(descs[n]), "-" in n, n))
        for n in names:
            canon_name[n] = best

    files, rows = {}, []
    for name, desc, entries, coverage in built:
        canon = canon_name[name]
        if canon == name:
            files[name + ".h"] = table_text(name, desc, entries, coverage)
        else:
            files[name + ".h"] = ("// GENERATED by tools/gen-layouts.py: do not edit by hand.\n"
                                  "// Layout \"%s\" (%s) types the same as \"%s\".\n"
                                  "#include \"%s.h\"\n" % (name, desc, canon, canon))
        rows.append((name, desc, coverage, canon))
    files["layout_dead.h"] = dead_text()

    if "--list" in args:
        for name, desc, cov, canon in rows:
            print("%-28s %3d%%  %s%s" % (name, round(cov * 100), desc,
                                         "" if canon == name else "   (= %s)" % canon))
        print("%d layouts, %d skipped" % (len(rows), len(skipped)))
        return

    doc = doc_text(rows, skipped)
    outputs = {os.path.join(OUTDIR, n): t for n, t in files.items()}
    outputs[DOCFILE] = doc

    if "--check" in args:
        stale = [p for p, t in outputs.items()
                 if not os.path.exists(p) or open(p, encoding="utf-8").read() != t]
        extra = [f for f in os.listdir(OUTDIR) if f.endswith(".h") and f not in files] \
            if os.path.isdir(OUTDIR) else []
        for p in stale + [os.path.join(OUTDIR, f) for f in extra]:
            print("out of date:", os.path.relpath(p, ROOT))
        print("layouts: %s" % ("up to date" if not stale and not extra else
                               "run python3 tools/gen-layouts.py"))
        sys.exit(1 if stale or extra else 0)

    os.makedirs(OUTDIR, exist_ok=True)
    for f in os.listdir(OUTDIR):               # layouts the database no longer has
        if f.endswith(".h") and f not in files:
            os.remove(os.path.join(OUTDIR, f))
    for path, text in outputs.items():
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print("%d layouts written to firmware/layouts/ (%d skipped), docs/v32io/LAYOUTS.md"
          % (len(rows), len(skipped)))


if __name__ == "__main__":
    main()
