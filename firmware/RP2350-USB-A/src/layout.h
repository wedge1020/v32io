#ifndef LAYOUT_H_
#define LAYOUT_H_

#include <stdint.h>
#include <stdbool.h>

//////////////////////////////////////////////////////////////////////////////
//
// Keyboard layout (keyboard mode only). A USB keyboard says which KEY is
// down, not what the computer's layout would type, so the adapter can be
// built for the layout of its keyboard: V32_LAYOUT_FILE is the name of one
// of the generated tables in firmware/layouts (the CMake option V32_LAYOUT=es
// gives "es.h"). See docs/v32io/LAYOUTS.md.
//
// Without it none of this is compiled in, and the adapter is as it was before
// layouts: a US keyboard plus the AltGr compose layer of compose.c.
//
// A table says, for the keys that type characters, what each does plain,
// with Shift, with AltGr (right Alt) and with both, and the same with caps
// lock on. A value is a BIOS font code, 0 (nothing), or a dead key:
// LAYOUT_DEAD_ACUTE... (1 to 8).
//
//////////////////////////////////////////////////////////////////////////////

#ifdef V32_LAYOUT_FILE

typedef struct
{
    uint8_t usage;      // HID keyboard usage
    uint8_t code[4];    // plain, Shift, AltGr, AltGr + Shift
    uint8_t caps[4];    // the same, caps lock on
}
layout_key_t;

#include "layout_dead.h"
#include V32_LAYOUT_FILE

#endif

#endif
