**v32io** and **v32dev** are ways for a [Vircon32](https://www.vircon32.com) program to reach beyond the console, with the C drivers (headers you include into your CART or BIOS) that use them. **v32io** gives a program a keyboard and a mouse through the gamepad ports, with a hardware adapter (an RP2350 board that looks like a USB gamepad) or a patched emulator. **v32dev** gives it files of the host computer and a terminal through the memory card, with a patched emulator.

## Highlights

- **A keyboard and a mouse for Vircon32.** `v32io.h`, `keyboard.h` and `mouse.h`: key presses and releases, typed text with shift and caps lock applied, characters outside ASCII (accented letters, box drawing), and a three-button pointer. Real hardware works with any emulator, stock or modified: it only sees a gamepad.
- **Three adapter boards.** Ready-to-flash firmware images (`.uf2`) for the Waveshare RP2350-USB-A, RP2350-USB-C and RP2350-USB-CM, with the same gamepad and the same behavior. The images are the ones committed in the repository; the sources and the build instructions are in `firmware/`.
- **Files and a terminal from the memory card.** `v32dev.h`, `storage.h` and `serial.h` with the `v32dev.py` host tool, or the `v32dev-server` emulator patch that builds the host into the DesktopEmulator: no `v32dev.py` to run and nothing to format, on any card.
- **Emulator patches.** `v32io.patch`, `v32dev.patch` and `v32dev-server.patch` for the DesktopEmulator, with their READMEs.
- **Checked.** The protocols have golden test vectors with an independent decoder (`tests/vectors/`, run by `make test`), and the end-to-end tests run the libraries on the console of the emulator.
- **Documented in three languages.** The READMEs and the manual overviews `man v32io` and `man v32dev` in English, Spanish and French, and a manual page for every function and constant (in English). `DEST_LANG=all|en|es|fr` chooses what `make sysinstall` (and CMake) installs.
- **Demos.** `v32kbd` and `v32mouse` (keyboard and mouse test programs) and `storage` (browse a host file), as ready-to-run cartridges.

## Downloads

There is nothing to compile, so there is one package for every system:

| File | What it is |
| --- | --- |
| `v32io-@VERSION@.zip` | the headers of v32io and v32dev, the host tools, the documents, the manual pages, the demo cartridges, the emulator patches and the adapter firmware images |
| `v32io-RP2350-USB-A.uf2`, `v32io-RP2350-USB-C.uf2`, `v32io-RP2350-USB-CM.uf2` | the adapter firmware on its own, to flash a board without unpacking the zip |

Unpack the zip into your `Vircon32` folder (`/usr/local/Vircon32`, or `C:\Program Files\Vircon32` on Windows). It puts the six headers in `DevTools/include`, where the Vircon32 compiler looks for them, and the rest in `v32tools` (the same layout as `make sysinstall`): `v32dev.py` and `v32io-encode.py`, and `docs/v32io/` and `docs/v32dev/` with the README and library README in English, Spanish and French, the protocol documents, the demos, the manual pages (`man3`, `es/man3`, `fr/man3`), the emulator patches and, for v32io, `firmware/<board>/` with the `.uf2` image and the README of each board. Check a download against `SHA256SUMS.txt`. You also need the Vircon32 DevTools to build cartridges. To install the manual pages as `man` pages, use `make sysinstall` from the sources instead.

## Quick start

```sh
# a program that reads the keyboard: with the headers in place,
#   #include "keyboard.h"
#   v32kbd *kbd = v32kbd_init (SECOND_GAMEPAD_PORT);   v32kbd_probe (&kbd) once per frame, then v32kbd_read (&kbd)

# a file of the host, with the host tool
python3 v32tools/v32dev.py format game.memc --ch0 storage --ch1 serial
python3 v32tools/v32dev.py serve  game.memc --ch0 storage:notes.txt,bytes --ch1 serial:stdio
```

From the sources: `make sysinstall` (v32io), `make sysinstall COMPONENTS=v32dev` or `COMPONENTS=both`. See the [README](https://github.com/wedge1020/v32io#readme), the library READMEs in `lib/v32io/` and `lib/v32dev/`, and `emulator/` for the patches. Bug reports and feature requests are welcome in the issues.
