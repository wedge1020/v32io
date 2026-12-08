// Test harness for the v32kbd device of the emulator (the v32io.patch of the
// DesktopEmulator): feeds it host key and text events and prints what it would
// report to the program.  Used by emulator_layout_test.py, which has the
// details; it is built from the patched GamepadsInput.cpp itself.
//
// commands on stdin (one per line, answer on stdout, one line each):
//   R                  forget everything
//   D <scancode> <mod> a key press   (mod: SDL_Keymod bits)
//   U <scancode> <mod> a key release
//   T <text>           text input from the host (UTF-8, hex bytes)
//   Q                  what is reported so far, as "K:code:1|0" (key) or
//                      "C:code" (typed character), and forget it
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <map>
#include <set>
#include <deque>
#include <iostream>
#include <stdexcept>

#define private public
#define protected public
#include "GamepadsInput.cpp"
#undef private
#undef protected

int main()
{
    // the object is built the way the emulator does it, without its
    // other parts (the keyboard handling does not use them)
    static GamepadsInput* Input = new GamepadsInput();
    char Line[512];
    
    while( fgets( Line, sizeof(Line), stdin ) )
    {
        SDL_Event Event;
        memset( &Event, 0, sizeof(Event) );
        
        char Command = Line[0];
        unsigned Scancode = 0, Mod = 0;
        
        if( Command == 'R' )
        {
            Input->ClearV32KbdInput();
            puts( "ok" );
        }
        else if( Command == 'D' || Command == 'U' )
        {
            sscanf( Line + 1, "%u %u", &Scancode, &Mod );
            Event.type = (Command == 'D')? SDL_KEYDOWN : SDL_KEYUP;
            Event.key.keysym.scancode = (SDL_Scancode)Scancode;
            Event.key.keysym.mod = (Uint16)Mod;
            Event.key.repeat = 0;
            Input->ProcessV32KbdKey( Event );
            puts( "ok" );
        }
        else if( Command == 'T' )
        {
            Event.type = SDL_TEXTINPUT;
            int Length = 0;
            
            for( const char* p = Line + 2; p[0] && p[1] && p[0] != '\n' && Length < 30; p += 2 )
            {
                unsigned Byte;
                sscanf( p, "%2x", &Byte );
                Event.text.text[ Length++ ] = (char)Byte;
            }
            
            Input->ProcessV32KbdText( Event );
            puts( "ok" );
        }
        else if( Command == 'Q' )
        {
            // like the console would read them, but with all of them at once
            std::deque< V32KbdEvent >& Queue = Input->V32KbdQueue;
            bool Prefix = false;
            
            for( size_t i = 0; i < Queue.size(); i++ )
            {
                const V32KbdEvent& E = Queue[ i ];
                
                if( E.Continued )
                  continue;
                
                if( !E.Pressed && (E.KeyCode == V32Kbd::Key_PageLow || E.KeyCode == V32Kbd::Key_PageHigh)
                    && i + 1 < Queue.size() && Queue[ i + 1 ].Continued )
                {
                    int Code = Queue[ i + 1 ].KeyCode | ((E.KeyCode == V32Kbd::Key_PageHigh)? 0x80 : 0);
                    printf( "C:%d ", Code );
                    continue;
                }
                
                printf( "K:%d:%d ", E.KeyCode, E.Pressed? 1 : 0 );
            }
            
            (void)Prefix;
            Queue.clear();
            puts( "" );
        }
        
        fflush( stdout );
    }
    
    return 0;
}
