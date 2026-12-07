# Changes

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
