# Changes

## 20261207-dev
Merge of the 20261126-dev and 20261128-dev trees.
- 20261128-dev had been made from the 20261125 tree, so it silently reverted these 20261126-dev changes, all restored here: `Makefile` (`make version VERSION=...`, `DEST_LANG`, the dated `make archive`), `CMakeLists.txt` (`V32_DEST_LANG`), `README.md`, `lib/v32io/README.md`, `tools/check-version.sh` and `tools/lint-man.py` (translation checks), and `.gitignore` and `.github/` (missing from the 20261128 archive). The 20261128-dev changes (`tools/v32dev.py`, `tests/outdirs/`, the two documents) are kept, and `make test` still runs `tests/outdirs/check.py`.
- Version stamped to 20261207-dev (`make version VERSION=20261207-dev`).
- Adapter firmware: **keyboard layouts**. A USB keyboard only reports which key is down, so the adapter typed as a US keyboard (plus the AltGr compose layer); on a Spanish keyboard Shift + 2 gave `@` instead of `"`, the keys `' - + , .` gave US characters, and AltGr characters such as `@ # \\ |` were lost. The firmware can now be built for the layout of the keyboard: `cmake -DV32_LAYOUT=es ..` (also `de`, `fr`, `us-dvorak`... 352 layouts and variants: every Latin-script layout of the X11 keyboard database; names in `docs/v32io/LAYOUTS.md`). Without the option the adapter is exactly as before.
  - How: for each key, the layout says what it types plain, with Shift, with AltGr (right Alt) and with both, and the same with caps lock on, plus dead keys (acute, grave, circumflex, diaeresis, tilde, ring, caron, cedilla). If a key of a US keyboard would make `keyboard.h` give the same character (with the Shift and caps lock it has), that key is reported, so programs that read keys, and programs built before layouts, keep working (on a French keyboard the key labelled `A` is the key `a`); otherwise a typed character is sent, as the AltGr compose layer does. Control, left Alt and the Windows key held: keys by position. No change to the protocol, `keyboard.h` or the emulator.
  - New `tools/gen-layouts.py` (needs libxkbcommon and xkeyboard-config, only to regenerate) writes `firmware/layouts/*.h` (shared by the three adapters) and `docs/v32io/LAYOUTS.md`; `--check` and `--list`. Layouts that type the same are one table. Characters the BIOS font has no glyph for type nothing (nothing for caps lock + `ß`: the unshifted `ß`).
  - `compose.c` / `compose.h` / `kbd.c` (all three adapters) and the new `layout.h`; `COMPOSE_KEYAS`. Not compiled in without a layout: the default build is unchanged (the existing 19,006 compose checks pass).
  - Tests: `tests/layouts/check.py` (in `make test`, needs nothing) checks the generated files. `tests/v32io/layout_test.py` (needs TinyUSB and libxkbcommon) builds the compose layer for every layout and checks, for every key with every Shift / AltGr / caps lock combination and for every dead key followed by every letter, that a program reading `keyboard.h` gets what libxkbcommon says the layout types: 249,321 checks, all 352 layouts. The model of `keyboard.h` reads the shift table out of `lib/v32io/keyboard.h`.
  - Built with Pico SDK 2.3.1 and arm-none-eabi-gcc 13.3.1 for the three adapters, with and without a layout, with no warnings from these sources. Without a layout the RP2350-USB-A image is byte for byte the one the 20261126-dev sources build. Not tested on hardware.
  - The committed `.uf2` images are still the default US ones (and, as their READMEs say, from before the compose layer): a layout needs a build.
- `README.fr.md`: the sentence that quotes the version is no longer wrapped between "(actuellement" and the version, so `make version` and `tools/check-version.sh` (which work line by line) see it; it had been left at 20261126-dev.

## 20261128-dev
- `tools/v32dev.py` creates the missing folder of a file it writes: the card of `format` (`format obj/cards/game.memc`) and
  a `storage:FILE,create=SECTORS` image of `serve` (`make_parent_dirs()`: `os.makedirs`, nested folders too). A plain file in
  the way of a folder still fails as before (`format`: `error: ...`, status 1). The other tools (`gen-charset.py`,
  `gen-manaliases.py`, `lint-man.py`, `v32io-encode.py`) write only fixed paths inside the tree or to stdout.
- New `tests/outdirs/check.py`: a fresh nested/relative folder for `format` and for `create=`, an existing folder, and a file in
  the way; part of `make test`.
- Docs: `lib/v32dev/README.md` and `docs/v32dev/PROTOCOL.md` say that the card's and the image's missing folders are created.
- Version stamped to 20261128-dev (`make version VERSION=...`).

## 20261126-dev
Release preparation.
- Version stamped to 20261126-dev. `make version` now READS the version from `VERSION` (the single source) and stamps it everywhere it is quoted, and `make version VERSION=YYYYMMDD-dev` writes `VERSION` first and then stamps the same way (`V=` still works). Run again, it is a no-op that still reports. Stamped: `V32IO_VERSION` / `V32IO_VERSION_NUMBER` in `lib/v32io/v32io.h`, the `File version` date of every header of both libraries, the `.TH` line of every manual page in every language (with the date in that language), and the version quoted in the READMEs (`README.md` still said 20261014-dev).
- Translations: `README.es.md` and `README.fr.md`, `lib/v32io/README.{es,fr}.md` and `lib/v32dev/README.{es,fr}.md`, and Spanish and French `man v32io` and `man v32dev` in `man/<component>/es/man3` and `man/<component>/fr/man3`. The language-links line is at the top of every README.
- `DEST_LANG=all|en|es|fr` (default `all`) for `make sysinstall` and `-DV32_DEST_LANG=` for CMake: English plus the translations (manual overviews in `<mandir>/es/man3` and `<mandir>/fr/man3`, documents side by side), or one language under the plain names. New `tools/install-docs.sh` installs the documents; `sysuninstall` removes the translated pages too.
- `make archive` writes `../v32io-project-YYYYMMDD.zip` (YYYYMMDD from `VERSION`), including `.github/` and `.gitignore`, and not the top-level `*.patch` files (the patches under `emulator/` are sources and are kept). `make clean` also removes top-level `*.patch` and old `../v32io-project*.zip`. `make tarball` leaves `.git` out.
- New `.gitignore` (archives, top-level patches, build outputs; the demo cartridges, the firmware images and the test vectors stay tracked).
- New `.github/workflows/release-builds.yml` (`test` or `release` by hand): checks the version stamps, runs `make test`, the `make`/CMake install layouts for every `DEST_LANG` and `make archive`, and packages `v32io-<VERSION>.zip` (the same for every system: nothing is compiled) plus the three adapter `.uf2` images, with `SHA256SUMS.txt` and a draft release (a pre-release for `-dev`). New `.github/release-notes.md` and `tools/stage-package.sh`.
- `tools/check-version.sh` and `tools/lint-man.py` check the translations too: the `.TH` line (date in that language), the roff structure and the code blocks must match the English page.

## 20261105-dev
- New `emulator/v32dev-server/v32dev-server.patch`: a v32dev host built into the DesktopEmulator (on top of `v32dev.patch`). **Memory card → v32dev server** serves storage files and a terminal (`serial:stdio`, `serial:tcp` on 127.0.0.1, `serial:echo`) on the 4 channels, on any card: no `v32dev.py`, and no formatting (the mailbox header is put in card memory only, if the last 64 KiB of the card are free, and nothing of the mailbox is saved to the card file while the server is on). Also configurable by `V32DEV_SERVER` and `V32DEV_CH0..3`, and saved in the settings file.
- tests/v32dev: `dev_server_unit.cpp` (the server on the real console classes), the real-cartridge scenarios again against the built-in host plus a console cartridge over stdio and TCP, and `gui/` (the patched menu run on the real Dear ImGui); `run.sh` runs them when the server patch is applied.
- Version stamped to 20261105-dev (`make version VERSION=...`).
- New `tools/v32io-encode.py`: reference encoder for the v32kbd and v32mouse protocols (`--frames` prints raw port frames).
- New `tests/vectors/`: six golden vector files (actions, hand-written decoded events, expected frames) checked by an independent decoder; part of `make test`.
- Docs: "at most 5 steps per axis per frame" is stated as part of the v32mouse protocol; status of the v32mouse event queue (not yet implemented; v32sim will emulate it).
- tests/README.md: v32dev test can use v32sim's headless runner.
