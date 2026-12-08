//////////////////////////////////////////////////////////////////////////////
//
// Compose layer: AltGr characters, dead keys and Alt codes. See compose.h
// (what it does) and docs/v32io/COMPOSE.md (how to type each character).
//
// This file is only logic, with no hardware: it is also built for the PC
// by tests/v32io, which checks it against the console running a program.
//
//////////////////////////////////////////////////////////////////////////////

#include <string.h>
#include "tusb.h"
#include "compose.h"
#include "compose_table.h"
#include "layout.h"

#ifdef V32_LAYOUT_FILE
#include "v32kbd.h"
#endif

#define ARRAY_COUNT( a )  ( sizeof(a) / sizeof((a)[0]) )

//////////////////////////////////////////////////////////////////////////////
//
// State
//
static bool    shift_left   = false;
static bool    shift_right  = false;
static bool    caps_lock    = false;     // toggles with each press, like keyboard.h
static bool    altgr        = false;     // right Alt
static bool    alt_left     = false;     // left Alt (Alt codes)

#ifdef V32_LAYOUT_FILE
static bool    ctrl_held    = false;     // either Control
static bool    gui_held     = false;     // either Windows / Command key
static bool    ctrl_l       = false, ctrl_r = false, gui_l = false, gui_r = false;

// keys that were reported as another key (keyboard layout): which, for the release
static uint8_t keyas[256];
#endif

static uint8_t dead_key     = DEAD_NONE; // dead key waiting for its letter

// key presses that were turned into characters: their release must not be
// reported as a key either, whatever the order the modifiers are let go in
static bool    consumed[256];

// Alt code being typed
#define ALTCODE_MAX_DIGITS   4
#define ALTCODE_OVERFLOW   256           // anything over 255 can't be a code
static int     altcode_digits = 0;
static int     altcode_value  = 0;

//////////////////////////////////////////////////////////////////////////////
//
// Output helpers
//
static void emit_key( compose_out_t* out )
{
    out->act[ out->count ].kind = COMPOSE_KEY;
    out->act[ out->count ].code = 0;
    out->count++;
}

#ifdef V32_LAYOUT_FILE
static void emit_keyas( compose_out_t* out, uint8_t code )
{
    out->act[ out->count ].kind = COMPOSE_KEYAS;
    out->act[ out->count ].code = code;
    out->count++;
}
#endif

static void emit_char( compose_out_t* out, uint8_t code )
{
    out->act[ out->count ].kind = COMPOSE_CHAR;
    out->act[ out->count ].code = code;
    out->count++;
}

//////////////////////////////////////////////////////////////////////////////
//
// Public
//
void compose_reset( void )
{
    shift_left     = false;
    shift_right    = false;
    caps_lock      = false;
    altgr          = false;
    alt_left       = false;
    dead_key       = DEAD_NONE;
    altcode_digits = 0;
    altcode_value  = 0;
    memset( consumed, 0, sizeof(consumed) );

#ifdef V32_LAYOUT_FILE
    ctrl_l = ctrl_r = gui_l = gui_r = ctrl_held = gui_held = false;
    memset( keyas, 0, sizeof(keyas) );
#endif
}

bool compose_valid_char( uint8_t code )
{
    return ( compose_valid[ code / 32 ] >> (code % 32) ) & 1u;
}

//////////////////////////////////////////////////////////////////////////////
//
// Table lookups
//
#ifndef V32_LAYOUT_FILE
static bool lookup_pair( uint8_t dead, char base, uint8_t* code )
{
    for( size_t i = 0; i < ARRAY_COUNT( compose_pairs ); i++ )
      if( compose_pairs[i].dead == dead && compose_pairs[i].base == base )
      {
          *code = compose_pairs[i].code;
          return true;
      }

    return false;
}

static bool lookup_altgr( uint8_t usage, bool shift, uint8_t* code )
{
    for( size_t i = 0; i < ARRAY_COUNT( compose_altgr ); i++ )
      if( compose_altgr[i].usage == usage )
      {
          *code = shift? compose_altgr[i].code_shifted : compose_altgr[i].code;
          return true;
      }

    return false;
}
#endif

#ifdef V32_LAYOUT_FILE

//////////////////////////////////////////////////////////////////////////////
//
// Keyboard layout (see layout.h)
//
// The program learns what was typed from keyboard.h, which only knows US
// keys: a key code is a key of a US keyboard, and with Shift and caps lock it
// gives the character v32kbd_symbol() makes of it. So for the character a
// layout key types, either some US key gives exactly that character right
// now (and then that key is reported: programs that read keys and old
// programs work), or a typed character is sent (see v32kbd.h).
//

// the table entry of a key, or NULL for keys the layout does not change
static const layout_key_t* layout_find( uint8_t usage )
{
    for( size_t i = 0; i < ARRAY_COUNT( layout_keys ); i++ )
      if( layout_keys[i].usage == usage )
        return &layout_keys[i];

    return NULL;
}

// what the key types now: a BIOS font code, a dead key (1 to 8) or 0
static uint8_t layout_sym( const layout_key_t* key, bool shift )
{
    int level = (altgr? 2 : 0) + (shift? 1 : 0);

    return caps_lock? key->caps[ level ] : key->code[ level ];
}

// dead key + letter
static bool layout_pair( uint8_t dead, char base, uint8_t* code )
{
    for( size_t i = 0; i < ARRAY_COUNT( layout_pairs ); i++ )
      if( layout_pairs[i].dead == dead && layout_pairs[i].base == base )
      {
          *code = layout_pairs[i].code;
          return true;
      }

    return false;
}

// What keyboard.h makes of the key code of a US key (v32kbd_symbol(): caps
// lock inverts Shift for the letters, and does nothing for anything else)
static const char us_shifted[]   = "!@#$%^&*()_+{}|:\"<>?~";
static const char us_unshifted[] = "1234567890-=[]\\;',./`";

static uint8_t us_symbol( uint8_t key, bool shift, bool caps )
{
    if( key >= 'a' && key <= 'z' )
      return (shift != caps)? (uint8_t)( key - 32 ) : key;

    if( shift )
      for( size_t i = 0; i < sizeof(us_unshifted) - 1; i++ )
        if( key == (uint8_t) us_unshifted[i] )
          return (uint8_t) us_shifted[i];

    return key;
}

// the key code of the US key that types an ASCII character (with or without
// Shift), or 0
static uint8_t us_key_of( uint8_t character )
{
    if( character >= 'A' && character <= 'Z' )
      return (uint8_t)( character + 32 );

    for( size_t i = 0; i < sizeof(us_shifted) - 1; i++ )
      if( character == (uint8_t) us_shifted[i] )
        return (uint8_t) us_unshifted[i];

    if( (character >= 'a' && character <= 'z') || (character >= '0' && character <= '9')
        || character == ' ' || strchr( us_unshifted, character ) != NULL )
      return character;

    return 0;
}

static void layout_press( uint8_t usage, bool shift, compose_out_t* out )
{
    const layout_key_t* key   = layout_find( usage );
    bool                typed = key != NULL && !ctrl_held && !gui_held && !alt_left;
    uint8_t             sym   = typed? layout_sym( key, shift ) : 0;
    uint8_t             code;

    //////////////////////////////////////////////////////////////////////////
    //
    // A dead key is waiting for the key that goes under it
    //
    if( dead_key != DEAD_NONE )
    {
        uint8_t dead = dead_key;
        dead_key = DEAD_NONE;

        // space, or the same dead key again: the accent itself, alone
        if( usage == HID_KEY_SPACE || (typed && sym == dead) )
        {
            if( layout_dead_char[ dead ] )
              emit_char( out, layout_dead_char[ dead ] );

            consumed[ usage ] = true;
            return;
        }

        // a letter: combine, when the font has that accented letter
        if( typed && ((sym >= 'a' && sym <= 'z') || (sym >= 'A' && sym <= 'Z'))
            && layout_pair( dead, (char) sym, &code ) )
        {
            emit_char( out, code );
            consumed[ usage ] = true;
            return;
        }

        // anything else: the accent, then that key as it would be alone
        if( layout_dead_char[ dead ] )
          emit_char( out, layout_dead_char[ dead ] );
    }

    // keys the layout doesn't change, and shortcuts (Control, left Alt, the
    // Windows key held): keys as they are, by position
    if( !typed )
    {
        emit_key( out );
        return;
    }

    consumed[ usage ] = true;

    // nothing: the font has no glyph for it
    if( sym == 0 )
      return;

    // a dead key
    if( sym < 0x0E )
    {
        dead_key = sym;
        return;
    }

    // the same character from a US key: report that key
    if( sym >= 0x20 && sym <= 0x7E )
    {
        uint8_t us_key = us_key_of( sym );

        if( us_key != 0 && us_symbol( us_key, shift, caps_lock ) == sym )
        {
            consumed[ usage ] = false;

            if( us_key == v32kbd_keycode( usage ) )
              emit_key( out );                  // the key is what it always was
            else
            {
                keyas[ usage ] = us_key;        // another key: its release too
                emit_keyas( out, us_key );
            }

            return;
        }
    }

    emit_char( out, sym );
}

#endif

//////////////////////////////////////////////////////////////////////////////
//
// Main entry
//
void compose_key( uint8_t usage, bool pressed, compose_out_t* out )
{
    bool    shift = shift_left || shift_right;
#ifndef V32_LAYOUT_FILE
    uint8_t code;
#endif

    out->count = 0;

    //////////////////////////////////////////////////////////////////////////
    //
    // Modifiers: always reported, and they keep the state up to date
    //
    switch( usage )
    {
        case HID_KEY_SHIFT_LEFT:   shift_left  = pressed;  emit_key( out );  return;
        case HID_KEY_SHIFT_RIGHT:  shift_right = pressed;  emit_key( out );  return;
        case HID_KEY_ALT_RIGHT:    altgr       = pressed;  emit_key( out );  return;

#ifdef V32_LAYOUT_FILE
        // held Control or Windows key: shortcuts, which a layout leaves alone
        case HID_KEY_CONTROL_LEFT:   ctrl_l = pressed;  ctrl_held = ctrl_l || ctrl_r;  emit_key( out );  return;
        case HID_KEY_CONTROL_RIGHT:  ctrl_r = pressed;  ctrl_held = ctrl_l || ctrl_r;  emit_key( out );  return;
        case HID_KEY_GUI_LEFT:       gui_l  = pressed;  gui_held  = gui_l  || gui_r;   emit_key( out );  return;
        case HID_KEY_GUI_RIGHT:      gui_r  = pressed;  gui_held  = gui_l  || gui_r;   emit_key( out );  return;
#endif

        case HID_KEY_CAPS_LOCK:
            if( pressed ) caps_lock = !caps_lock;
            emit_key( out );
            return;

        case HID_KEY_ALT_LEFT:
            alt_left = pressed;
            emit_key( out );

            // starting an Alt code, or finishing it: the character is typed
            // when Alt is released, after the key event for that
            if( pressed )
            {
                altcode_digits = 0;
                altcode_value  = 0;
            }

            else
            {
                if( altcode_digits > 0 && altcode_value < ALTCODE_OVERFLOW
                    && compose_valid_char( (uint8_t) altcode_value ) )
                  emit_char( out, (uint8_t) altcode_value );

                altcode_digits = 0;
                altcode_value  = 0;
            }

            return;

        default:
            break;
    }

    //////////////////////////////////////////////////////////////////////////
    //
    // Releases: a key that was turned into a character is not reported
    //
    if( !pressed )
    {
#ifdef V32_LAYOUT_FILE
        // a key that was reported as another key is released as that one
        if( keyas[ usage ] )
        {
            emit_keyas( out, keyas[ usage ] );
            keyas[ usage ] = 0;
            return;
        }
#endif

        if( consumed[ usage ] )
          consumed[ usage ] = false;
        else
          emit_key( out );

        return;
    }

    //////////////////////////////////////////////////////////////////////////
    //
    // Alt code digits: numeric keypad while the left Alt key is held
    //
    if( alt_left && usage >= HID_KEY_KEYPAD_1 && usage <= HID_KEY_KEYPAD_0 )
    {
        int digit = (usage == HID_KEY_KEYPAD_0)? 0 : (usage - HID_KEY_KEYPAD_1 + 1);

        // a 5th digit changes nothing (so the code stays what it was)
        if( altcode_digits < ALTCODE_MAX_DIGITS )
        {
            altcode_digits++;
            altcode_value = altcode_value * 10 + digit;

            if( altcode_value > 255 )
              altcode_value = ALTCODE_OVERFLOW;
        }

        consumed[ usage ] = true;
        return;
    }

#ifdef V32_LAYOUT_FILE
    // with a keyboard layout, the layout types everything else
    layout_press( usage, shift, out );
    return;
#else

    //////////////////////////////////////////////////////////////////////////
    //
    // A dead key is waiting for the key that goes under it
    //
    if( dead_key != DEAD_NONE )
    {
        uint8_t dead = dead_key;
        dead_key = DEAD_NONE;

        // a letter: combine, when the font has that accented letter
        if( usage >= HID_KEY_A && usage <= HID_KEY_Z )
        {
            char base = (char)( 'a' + (usage - HID_KEY_A) );

            if( shift != caps_lock )
              base = (char)( base - 32 );

            if( lookup_pair( dead, base, &code ) )
            {
                emit_char( out, code );
                consumed[ usage ] = true;
                return;
            }
        }

        // space (or the same dead key again): the accent itself, alone
        bool same = altgr && (
              (dead == DEAD_ACUTE      && usage == HID_KEY_APOSTROPHE && !shift)
           || (dead == DEAD_DIAERESIS  && usage == HID_KEY_APOSTROPHE &&  shift)
           || (dead == DEAD_GRAVE      && usage == HID_KEY_GRAVE      && !shift)
           || (dead == DEAD_TILDE      && usage == HID_KEY_GRAVE      &&  shift)
           || (dead == DEAD_CIRCUMFLEX && usage == HID_KEY_6          &&  shift) );

        if( usage == HID_KEY_SPACE || same )
        {
            emit_char( out, compose_dead_char[ dead ] );
            consumed[ usage ] = true;
            return;
        }

        // anything else: the accent, then that key as it would be alone
        emit_char( out, compose_dead_char[ dead ] );
    }

    //////////////////////////////////////////////////////////////////////////
    //
    // AltGr: dead keys and direct characters
    //
    if( altgr )
    {
        uint8_t new_dead = DEAD_NONE;

        if( usage == HID_KEY_APOSTROPHE )
          new_dead = shift? DEAD_DIAERESIS : DEAD_ACUTE;

        else if( usage == HID_KEY_GRAVE )
          new_dead = shift? DEAD_TILDE : DEAD_GRAVE;

        else if( usage == HID_KEY_6 && shift )
          new_dead = DEAD_CIRCUMFLEX;

        if( new_dead != DEAD_NONE )
        {
            dead_key = new_dead;
            consumed[ usage ] = true;
            return;
        }

        if( lookup_altgr( usage, shift, &code ) )
        {
            emit_char( out, code );
            consumed[ usage ] = true;
            return;
        }
    }

    //////////////////////////////////////////////////////////////////////////
    //
    // Nothing special: an ordinary key
    //
    emit_key( out );
#endif
}
