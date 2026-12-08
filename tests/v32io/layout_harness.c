// Driver for the keyboard layout test (layout_test.py): the firmware's
// compose layer (compose.c, built for one layout) and key table (keymap.c)
// fed with key changes from stdin, printing what they decide.
//
//   R              forget everything (compose_reset)
//   P <usage>      key pressed (HID usage, decimal)
//   U <usage>      key released
//
// Each command prints one line: the actions it produced, as KIND:CODE where
// KIND is K (a key event, CODE = the v32kbd key code the adapter sends), A (a
// key reported as another key) or C (a typed character, CODE = BIOS code).

#include <stdio.h>
#include <string.h>
#include "tusb.h"
#include "compose.h"
#include "v32kbd.h"

int main( void )
{
    char line[ 64 ];

    while( fgets( line, sizeof(line), stdin ) )
    {
        int usage = 0;

        if( line[0] == 'R' )
        {
            compose_reset();
            printf( "\n" );
            fflush( stdout );
            continue;
        }

        if( (line[0] != 'P' && line[0] != 'U') || sscanf( line + 1, "%d", &usage ) != 1 )
        {
            printf( "?\n" );
            fflush( stdout );
            continue;
        }

        compose_out_t out;
        compose_key( (uint8_t) usage, line[0] == 'P', &out );

        for( int i = 0; i < out.count; i++ )
        {
            if( out.act[i].kind == COMPOSE_KEY )
              printf( "K:%d ", v32kbd_keycode( (uint8_t) usage ) );
            else if( out.act[i].kind == COMPOSE_KEYAS )
              printf( "A:%d ", out.act[i].code );
            else
              printf( "C:%d ", out.act[i].code );
        }

        printf( "\n" );
        fflush( stdout );
    }

    return 0;
}
