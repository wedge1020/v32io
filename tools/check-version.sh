#!/bin/sh
# Checks that the version stamps agree, for both components: the VERSION file,
# the v32io library header (V32IO_VERSION and V32IO_VERSION_NUMBER), the
# manual pages of v32io and v32dev in English and in their translations
# (man/<component>/{es,fr}/man3: the version in each .TH line, which says
# "v32io <version>" or "v32dev <version>" according to the manual the page is
# in) and the READMEs that quote the version. `make version` makes them agree
# (`make version` reads VERSION; `make version VERSION=...` writes it first).
#
#     tools/check-version.sh
cd "$(dirname "$0")/.." || exit 2
status=0

version=$(cat VERSION 2>/dev/null)
case "$version" in
    [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]-*) ;;
    *) echo "VERSION '$version' is not YYYYMMDD-dev or YYYYMMDD-release"; exit 1 ;;
esac
number=${version%%-*}

header=$(sed -n 's/^#define V32IO_VERSION[[:space:]]*"\(.*\)".*/\1/p' lib/v32io/v32io.h)
hnumber=$(sed -n 's/^#define V32IO_VERSION_NUMBER[[:space:]]*\([0-9]*\).*/\1/p' lib/v32io/v32io.h)
[ "$header" = "$version" ] || { echo "lib/v32io/v32io.h: V32IO_VERSION is '$header', VERSION says '$version'"; status=1; }
[ "$hnumber" = "$number" ] || { echo "lib/v32io/v32io.h: V32IO_VERSION_NUMBER is '$hnumber', VERSION says '$number'"; status=1; }

for component in v32io v32dev; do
    for f in man/$component/man3/*.3v32 man/$component/es/man3/*.3v32 man/$component/fr/man3/*.3v32; do
        [ -f "$f" ] || continue
        head -n 1 "$f" | grep -q '^\.so ' && continue
        stamp=$(sed -n "s/^\.TH [^ ]* [^ ]* \"[^\"]*\" \"$component \([^\"]*\)\".*/\1/p" "$f" | head -n 1)
        [ "$stamp" = "$version" ] || { echo "$f: .TH says '$stamp', VERSION says '$version'"; status=1; }
    done
done

# the READMEs that quote the version
for f in README.md README.es.md README.fr.md lib/v32io/README.md lib/v32io/README.es.md lib/v32io/README.fr.md; do
    [ -f "$f" ] || continue
    for q in $(sed -n 's/.*`"\([0-9]\{8\}-[a-z]*\)"`.*/\1/p; s/.*(\(now\|ahora\|actuellement\) `\([0-9]\{8\}-[a-z]*\)`).*/\2/p' "$f"); do
        [ "$q" = "$version" ] || { echo "$f: quotes version '$q', VERSION says '$version'"; status=1; }
    done
done

[ $status -eq 0 ] && echo "version $version: VERSION, lib/v32io/v32io.h and the manual pages (all languages) and READMEs agree"
exit $status
