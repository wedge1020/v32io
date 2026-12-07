#!/bin/sh
# ----------------------------------------------------------------------------
#   Install the documents of one component, in the language DEST_LANG says
#
#   usage: tools/install-docs.sh <all|en|es|fr> <v32io|v32dev> <destination> <file>...
#
#   <file>... are the documents the Makefile lists for the component, relative
#   to the top of the project (README.md, LICENSE, docs/v32io/PROTOCOLS.md...).
#   The README of the component's library, lib/<component>/README.md, is
#   installed as LIBRARY.md.
#
#     all  every document and every translation of it, as they are
#          (README.md, README.es.md, README.fr.md, LIBRARY.md, LIBRARY.es.md...)
#     en   the English documents only
#     es   the Spanish README and library README, installed as README.md and
#     fr   LIBRARY.md (French likewise). A document that has no translation
#          (the protocol documents) is installed in English.
#
#   With a single language the "language links" line of a document (the one
#   ending in <!-- langlinks -->) is dropped, since the other versions are
#   not installed, and a link to X.es.md / X.fr.md is rewritten to X.md.
#   Plain POSIX sh; run from the top of the project (the Makefile does).
# ----------------------------------------------------------------------------
set -eu

[ $# -ge 4 ] || { echo "usage: $0 <all|en|es|fr> <v32io|v32dev> <destination> <file>..." >&2; exit 2; }
lang=$1; comp=$2; dest=$3
shift 3
case "$lang" in all|en|es|fr) ;; *) echo "install-docs: DEST_LANG must be all, en, es or fr (not '$lang')" >&2; exit 2 ;; esac

install -d "$dest"

# put <source> <installed name>: copy, with the single-language rewrites
put() {
    case "$lang" in
        all) install -m 644 "$1" "$dest/$2" ;;
        *)   sed -e '/<!-- langlinks -->/d' \
                 -e 's/\.es\.md/.md/g' -e 's/\.fr\.md/.md/g' "$1" > "$dest/$2.tmp" || exit 1
             chmod 644 "$dest/$2.tmp"
             mv "$dest/$2.tmp" "$dest/$2" ;;
    esac
}

# translatable <source.md> <installed stem>: the English file and its
# translations, according to the language
translatable() {
    src=$1; stem=$2
    base=${src%.md}
    case "$lang" in
        all) put "$src" "$stem.md"
             for l in es fr; do
                 if [ -f "$base.$l.md" ]; then put "$base.$l.md" "$stem.$l.md"; fi
             done ;;
        en)  put "$src" "$stem.md" ;;
        *)   if [ -f "$base.$lang.md" ]; then put "$base.$lang.md" "$stem.md"; else put "$src" "$stem.md"; fi ;;
    esac
}

for f in "$@"; do
    case "$f" in
        README.md) translatable README.md README ;;
        *)         install -m 644 "$f" "$dest/${f##*/}" ;;
    esac
done
translatable "lib/$comp/README.md" LIBRARY
