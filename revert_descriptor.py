#!/usr/bin/env python3
"""Undo the v32io descriptor experiment (16 buttons + hat + Z/Rz, Joystick usage)
in firmware/RP2350-USB-{A,C,CM}/src. Run from the project root. Idempotent.
Only touches the four edited places; other changes/commits are left alone."""
import re, sys, pathlib

OLD_DESC = '''      // 11 buttons
      HID_USAGE_PAGE   ( HID_USAGE_PAGE_BUTTON ),
      HID_USAGE_MIN    ( 1                     ),
      HID_USAGE_MAX    ( V32BTN_COUNT          ),
      HID_LOGICAL_MIN  ( 0                     ),
      HID_LOGICAL_MAX  ( 1                     ),
      HID_REPORT_SIZE  ( 1                     ),
      HID_REPORT_COUNT ( V32BTN_COUNT          ),
      HID_INPUT        ( HID_DATA | HID_VARIABLE | HID_ABSOLUTE ),

      // padding up to 16 bits
      HID_REPORT_SIZE  ( 16 - V32BTN_COUNT     ),
      HID_REPORT_COUNT ( 1                     ),
      HID_INPUT        ( HID_CONSTANT | HID_VARIABLE | HID_ABSOLUTE ),

      // X and Y axes (always centered)
      HID_USAGE_PAGE   ( HID_USAGE_PAGE_DESKTOP ),
      HID_USAGE        ( HID_USAGE_DESKTOP_X    ),
      HID_USAGE        ( HID_USAGE_DESKTOP_Y    ),
      HID_LOGICAL_MIN  ( 0x81                   ),   // -127
      HID_LOGICAL_MAX  ( 0x7F                   ),   //  127
      HID_REPORT_SIZE  ( 8                      ),
      HID_REPORT_COUNT ( 2                      ),
      HID_INPUT        ( HID_DATA | HID_VARIABLE | HID_ABSOLUTE ),

'''
OLD_STRUCT = '''// report sent to the PC: 11 buttons, plus 2 axes that never move
// (they are only there so that every OS takes this for a gamepad)
typedef struct __attribute__((packed))
{
    uint16_t buttons;
    int8_t   x, y;
}
v32io_report_t;
'''
changed = 0
for v in ("A", "C", "CM"):
    d = pathlib.Path(f"firmware/RP2350-USB-{v}/src")
    if not d.is_dir():
        print(f"skip {d}: not found"); continue

    p = d / "usb_descriptors.c"; s = p.read_text(); o = s
    if "      // 16 buttons" in s:
        a = s.index("      // 16 buttons"); b = s.index("    HID_COLLECTION_END")
        s = s[:a] + OLD_DESC + s[b:]
    s = re.sub(r"HID_USAGE_DESKTOP_JOYSTICK \),[^\n]*", "HID_USAGE_DESKTOP_GAMEPAD  ),", s)
    s = s.replace("gamepad with 16 buttons (11 used), hat and 2 sticks", "gamepad with 11 buttons + X/Y")
    if s != o: p.write_text(s); changed += 1

    p = d / "v32io.h"; s = p.read_text(); o = s
    if "// report sent to the PC: 11 buttons (of 16)" in s:
        a = s.index("// report sent to the PC"); b = s.index("v32io_report_t;") + len("v32io_report_t;\n")
        s = s[:a] + OLD_STRUCT + s[b:]
    if s != o: p.write_text(s); changed += 1

    p = d / "main.c"; s = p.read_text(); o = s
    s = s.replace(".hat = 8, .x = 128, .y = 128, .z = 128, .rz = 128", ".x = 0, .y = 0")
    if s != o: p.write_text(s); changed += 1

print(f"{changed} file(s) changed")
