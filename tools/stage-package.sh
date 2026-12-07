#!/bin/sh
# ----------------------------------------------------------------------------
#   Lay out the release package of v32io and v32dev (both components, every
#   language) in a folder, ready to be zipped. There is nothing to compile, so
#   the package is the same for every operating system.
#
#   usage: tools/stage-package.sh <folder>        (run from the project top)
#
#   The folder is laid out to be unpacked into the Vircon32 folder
#   (/usr/local/Vircon32, or C:\Program Files\Vircon32 on Windows):
#
#     DevTools/include/                 the headers, flat, where `compile`
#                                       looks for them: v32io.h keyboard.h
#                                       mouse.h v32dev.h storage.h serial.h
#     v32tools/v32dev.py                the v32dev host tool (Python 3)
#     v32tools/v32io-encode.py          the v32io protocol encoder (Python 3)
#     v32tools/docs/<component>/        what `make sysinstall` puts there:
#                                       README*.md, LIBRARY*.md, LICENSE, the
#                                       protocol documents, demos/ (sources,
#                                       XML and the cartridges)
#     v32tools/docs/<component>/man3/   the manual pages (section 3v32), plain
#                                       text roff (no man database on Windows);
#                                       es/man3 and fr/man3: the translations
#     v32tools/docs/v32io/firmware/<board>/   the committed adapter firmware
#                                       images (.uf2) and the README of each
#     v32tools/docs/<component>/emulator/     the DesktopEmulator patches
#
#   The headers, documents and demos are installed by `make sysinstall`
#   itself (into a scratch DESTDIR), so the package cannot drift from it.
# ----------------------------------------------------------------------------
set -eu

[ $# -eq 1 ] || { echo "usage: $0 <folder>" >&2; exit 2; }
out=$1
[ -f Makefile ] && [ -d lib/v32io ] || { echo "stage-package: run this from the top of the project" >&2; exit 1; }

rm -rf "$out"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

# headers, documents and demos exactly as `make sysinstall` lays them out
# (its manual pages go to a scratch MANROOT and are not kept: the plain
# ones are copied below)
make sysinstall COMPONENTS=both DEST_LANG=all PREFIX=/usr/local DESTDIR="$scratch" MANROOT=/man >/dev/null
[ -d "$scratch/usr/local/Vircon32/DevTools/include" ] || { echo "stage-package: sysinstall made no DevTools/include" >&2; exit 1; }
mkdir -p "$out"
cp -R "$scratch/usr/local/Vircon32/." "$out/"

tools=$out/v32tools
install -m 644 tools/v32dev.py tools/v32io-encode.py "$tools/"
chmod 755 "$tools/v32dev.py" "$tools/v32io-encode.py"

for c in v32io v32dev; do
    d=$tools/docs/$c
    mkdir -p "$d/man3" "$d/es/man3" "$d/fr/man3"
    cp man/$c/man3/*.3v32 "$d/man3/"
    cp man/$c/es/man3/*.3v32 "$d/es/man3/"
    cp man/$c/fr/man3/*.3v32 "$d/fr/man3/"
    mkdir -p "$d/emulator"
    cp emulator/$c/README.md emulator/$c/*.patch "$d/emulator/"
done
cp -R emulator/v32io/images "$tools/docs/v32io/emulator/" 2>/dev/null || true
cp emulator/v32dev-server/README.md "$tools/docs/v32dev/emulator/README.v32dev-server.md"
cp emulator/v32dev-server/*.patch "$tools/docs/v32dev/emulator/"

# the adapter firmware images that are committed (not built here: building
# them needs the Pico SDK; see firmware/*/README.md)
for board in firmware/RP2350-*/; do
    board=${board%/}
    name=${board#firmware/}
    d=$tools/docs/v32io/firmware/$name
    mkdir -p "$d"
    cp "$board/README.md" "$d/"
    for f in "$board"/*.uf2; do
        if [ -f "$f" ]; then cp "$f" "$d/"; fi
    done
done

# no scratch files, and the same modes on every system
find "$out" -type f \( -name '*.tmp' -o -name '.DS_Store' \) -exec rm -f {} +
echo "package laid out in $out: `find "$out" -type f | wc -l | tr -d ' '` files"
