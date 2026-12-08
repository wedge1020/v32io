# ----------------------------------------------------------------------------
#   v32io and v32dev: Vircon32 peripherals and external I/O.
#
#     v32io    keyboard and mouse, read through gamepad ports
#     v32dev   files, a terminal and more, through the memory card
#
#   Project Makefile, laid out after the v32c++ one. CMakeLists.txt does the
#   same installs (`cmake`, `cmake --install`, `cpack`); the two never share
#   build products.
#
#       make                 build the demo cartridges (lib/*/demos/bin)
#       make test            checks that need nothing but this tree
#       make realcheck       the end-to-end tests (needs the Vircon32 sources)
#       make version         show the version and stamp it (see below)
#       make version VERSION=YYYYMMDD-dev   set a new version, then stamp it
#       make sysinstall      headers, manual pages, documents (may need sudo)
#       make sysuninstall    remove them again
#       make archive         ../v32io-project-YYYYMMDD.zip (YYYYMMDD from VERSION)
#       make tarball         v32io-<version>.tar.gz
#       make clean
#
#   WHAT IS INSTALLED. There are three install targets, chosen with COMPONENTS
#   (or by naming the target). A component's manual pages, documents and demos
#   are installed only together with its headers:
#
#       make sysinstall                      v32io only (the default)
#       make sysinstall COMPONENTS=v32dev    v32dev only
#       make sysinstall COMPONENTS=both      both
#
#   The same, as targets: sysinstall-v32io, sysinstall-v32dev,
#   sysinstall-both, and sysuninstall-v32io, sysuninstall-v32dev,
#   sysuninstall-both. `make sysuninstall` removes what COMPONENTS names.
#
#   DEST_LANG=all|en|es|fr (default all) chooses the language of the manual
#   overviews and documents that are installed: see "Install" below.
#
#   PREFIX (default /usr/local) and DESTDIR (for packaging) work as usual.
#   The firmware (firmware/RP2350-USB-A, -USB-C, -USB-CM) and the DesktopEmulator patches
#   (emulator/v32io, emulator/v32dev) are built on their own: see their
#   README files.
# ----------------------------------------------------------------------------

LIBDIR   = lib
MANDIR   = man
TOOLS    = tools

# What `make sysinstall` and its relatives work on: v32io, v32dev or both.
COMPONENTS ?= v32io
ALL_COMPONENTS = v32io v32dev
ifeq ($(COMPONENTS),both)
  COMPONENT_LIST = $(ALL_COMPONENTS)
else ifneq ($(filter $(COMPONENTS),$(ALL_COMPONENTS)),)
  COMPONENT_LIST = $(COMPONENTS)
else
  $(error COMPONENTS must be v32io, v32dev or both (it is '$(COMPONENTS)'))
endif

# The version. The VERSION file is the single source of the version
# (YYYYMMDD-dev or YYYYMMDD-release), for both components.
#
#   make version                     READ the version from VERSION and stamp
#                                    it everywhere it is quoted (nothing
#                                    changes if it is already stamped)
#   make version VERSION=20261201-release
#                                    first WRITE that into VERSION, then stamp
#                                    it the same way (V=... is the old spelling)
#
# Stamped: V32IO_VERSION and V32IO_VERSION_NUMBER in lib/v32io/v32io.h, the
# "File version" date of every header of both libraries (lib/*/Makefile do
# that part), the .TH line of every manual page in every language (with
# the date in that language), and the READMEs that quote the version.
# Portable between GNU and BSD/macOS tools: no `sed -i` (BSD sed takes the
# script as the backup suffix), no `date +%-d`.
FILE_VERSION := $(shell cat VERSION 2>/dev/null)
ifeq ($(origin VERSION),command line)
  NEW_VERSION := $(VERSION)
else ifeq ($(origin V),command line)
  NEW_VERSION := $(V)
  VERSION := $(V)
else
  NEW_VERSION :=
  VERSION := $(FILE_VERSION)
endif
# The date part (YYYYMMDD) of VERSION names the project archive:
# "20261126-dev" -> ../v32io-project-20261126.zip
ARCHDATE := $(shell echo '$(VERSION)' | sed 's/^\([0-9]\{8\}\).*/\1/')
MANDATE := $(shell LC_ALL=C date +"%B %d, %Y" | sed 's/ 0\([1-9]\),/ \1,/')
HDRDATE := $(shell LC_ALL=C date +%Y/%m/%d)
# The same date in the translated pages' .TH line (man/<component>/es, /fr):
# month names from a table, so the build does not depend on installed locales.
MAN_D   := $(shell date +%d | sed 's/^0//')
MAN_M   := $(shell date +%m | sed 's/^0//')
MAN_Y   := $(shell date +%Y)
MANDATE_ES := $(MAN_D) de $(word $(MAN_M),enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre) de $(MAN_Y)
MANDATE_FR := $(if $(filter 1,$(MAN_D)),1er,$(MAN_D)) $(word $(MAN_M),janvier février mars avril mai juin juillet août septembre octobre novembre décembre) $(MAN_Y)

# DEST_LANG chooses the documentation language `sysinstall` installs:
#   all (default)  the English manual pages and documents, plus the
#                  translations: the pages in the standard per-language trees
#                  $(MANROOT)/es/man3 and $(MANROOT)/fr/man3 (so `man` picks
#                  one from LANG), the documents side by side (README.es.md...)
#   en             English only
#   es / fr        that language: its manual overviews replace the English
#                  ones in man3, and its documents are installed under the
#                  plain names (README.md, LIBRARY.md). What is not translated
#                  (the per-function pages, the protocol documents) stays
#                  English, and is installed as it is.
DEST_LANG ?= all
ifeq ($(DEST_LANG),)
DEST_LANG := all
endif
ifneq ($(filter $(DEST_LANG),all en es fr),$(DEST_LANG))
$(error DEST_LANG must be all, en, es or fr (not '$(DEST_LANG)'))
endif

# The manual pages: man/<component>/man3, in section 3v32 (like the Vircon32
# C library ones). A page that is only `.so <other page>` is an alias and has
# no .TH line of its own.
MAN3_v32io  := $(wildcard $(MANDIR)/v32io/man3/*.3v32)
MAN3_v32dev := $(wildcard $(MANDIR)/v32dev/man3/*.3v32)
# The translations (man/<component>/es/man3 and /fr/man3): the overview page
# of the component, `man v32io` and `man v32dev`
MAN3_ES_v32io  := $(wildcard $(MANDIR)/v32io/es/man3/*.3v32)
MAN3_FR_v32io  := $(wildcard $(MANDIR)/v32io/fr/man3/*.3v32)
MAN3_ES_v32dev := $(wildcard $(MANDIR)/v32dev/es/man3/*.3v32)
MAN3_FR_v32dev := $(wildcard $(MANDIR)/v32dev/fr/man3/*.3v32)

PREFIX  ?= /usr/local
MANROOT ?= $(PREFIX)/share/man

# Where the Vircon32 DevTools live, and the shared folder for community
# tools next to them: <prefix>/Vircon32/DevTools and <prefix>/Vircon32/v32tools
# on Linux and macOS; <prefix>/DevTools and <prefix>/v32tools on Windows
# (MSYS2/MinGW, where make sees OS=Windows_NT). The headers of both
# components go flat in the DevTools' include/ folder (no subfolders), as
# `compile` looks for the ones it includes there; the documents in
# v32tools/docs/<component>.
#
# The folder is called DevTools once installed (its source tree in the
# ComputerSoftware repository is called DevelopmentTools): set
# DEVTOOLS_DIRNAME if yours is named differently.
DEVTOOLS_DIRNAME ?= DevTools
ifeq ($(OS),Windows_NT)
  VIRCON32 = $(PREFIX)
else
  VIRCON32 = $(PREFIX)/Vircon32
endif
INCDIR  ?= $(VIRCON32)/$(DEVTOOLS_DIRNAME)/include
DOCROOT ?= $(VIRCON32)/v32tools/docs
DOCDIR   = $(DOCROOT)/$(C)

# (Not '*.patch': the DesktopEmulator patches under emulator/ are sources.
# Only the *.patch files at the top, which `make` leaves behind, are skipped.)
ARCHIVE_EXCLUDE = 'tests/v32io/build/*' 'lib/*/demos/build/*' 'build/*' '*.zip' '*.tar.gz' '*.tmp' '._*' '*/.DS_Store'

.PHONY: all demos check test realcheck realcheck-v32io realcheck-v32dev version \
        install uninstall sysinstall sysuninstall \
        sysinstall-v32io sysinstall-v32dev sysinstall-both \
        sysuninstall-v32io sysuninstall-v32dev sysuninstall-both \
        install-component uninstall-component manpages archive tarball clean

all: demos

# Builds the demo cartridges of both components when the Vircon32 compiler is
# around (DEVTOOLS or the PATH); without it, the cartridges that ship in
# lib/*/demos/bin are used as they are.
demos:
	@dt="$(DEVTOOLS)"; [ -n "$$dt" ] || { p=`command -v compile 2>/dev/null` && dt=`dirname "$$p"`; }; \
	if [ -n "$$dt" ] && [ -x "$$dt/compile" ]; then \
	    for c in $(ALL_COMPONENTS); do $(MAKE) -C $(LIBDIR)/$$c demos DEVTOOLS="$$dt" || exit 1; done; \
	else echo "Vircon32 DevTools not found (set DEVTOOLS): using the demo cartridges in lib/*/demos/bin"; fi

# ----------------------------------------------------------------------------
#   Tests
# ----------------------------------------------------------------------------

# Everything that needs only this tree, for both components: the version
# stamps agree, the manual pages are well formed (and, if the Vircon32
# compiler is around, their examples compile), and the headers and demos
# compile with it. The compiler comes from DEVTOOLS or the PATH; without it
# those two steps are skipped.
check: test
test:
	@sh $(TOOLS)/check-version.sh
	@python3 $(TOOLS)/lint-man.py all
	@python3 tests/vectors/check.py
	@python3 -I tests/outdirs/check.py
	@python3 -I tests/layouts/check.py
	@dt="$(DEVTOOLS)"; [ -n "$$dt" ] || { p=`command -v compile 2>/dev/null` && dt=`dirname "$$p"`; }; \
	if [ -n "$$dt" ] && [ -x "$$dt/compile" ]; then \
	    python3 $(TOOLS)/lint-man.py --compile "$$dt" all || exit 1; \
	    for c in $(ALL_COMPONENTS); do $(MAKE) -C $(LIBDIR)/$$c check DEVTOOLS="$$dt" || exit 1; done; \
	else echo "skipping the compile checks: Vircon32 DevTools not found (set DEVTOOLS)"; fi

# The end-to-end tests of tests/: the library running on the console of the
# Vircon32 emulator, for the component(s) that COMPONENTS names.
#
#   v32io:  the firmware logic and the library. Needs the Vircon32 sources
#           and TinyUSB: see the top of tests/v32io/run.sh for the variables
#           to set (VIRCON, DEVTOOLS, TINYUSB; and EMU, SDL2INC for the
#           emulator device test).
#   v32dev: the patched console and the host tool. Needs the Vircon32 sources
#           with emulator/v32dev/v32dev.patch applied: set
#           COMPUTERSOFTWARE=<that folder> (see tests/v32dev/run.sh). If
#           emulator/v32dev-server/v32dev-server.patch is applied too, the host
#           built into the emulator is tested as well.
realcheck: $(addprefix realcheck-,$(COMPONENT_LIST))

realcheck-v32io:
	sh tests/v32io/run.sh

realcheck-v32dev:
	@[ -n "$(COMPUTERSOFTWARE)" ] || { echo "set COMPUTERSOFTWARE=<ComputerSoftware folder with emulator/v32dev/v32dev.patch (and v32dev-server.patch) applied>" >&2; exit 2; }
	bash tests/v32dev/run.sh "$(COMPUTERSOFTWARE)"

# ----------------------------------------------------------------------------
#   Version
# ----------------------------------------------------------------------------

# Show the version and stamp it, with today's date (see the top of this file
# for what is stamped). In every manual page of a component, in any language,
# a .TH line whose fourth field is "<component> <anything>" becomes
#     .TH <title> <section> "<date>" "<component> <VERSION>" ...
# (title, section and the fifth field are kept). Alias pages (.so) are left
# alone. A file is rewritten only when its line actually changes, so its
# mtime says when it was last stamped. Run after changing VERSION, before a
# release; `make version` by itself only reads VERSION, and `make version
# VERSION=...` writes it first.
README_DOCS = README.md README.es.md README.fr.md lib/v32io/README.md lib/v32io/README.es.md lib/v32io/README.fr.md
VERSION_NUMBER = $(shell printf '%s' "$(VERSION)" | sed 's/^\([0-9]*\).*/\1/')

version:
	@case "$(VERSION)" in \
	    [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]-*) ;; \
	    *) echo "bad VERSION '$(VERSION)': expected YYYYMMDD-dev or YYYYMMDD-release" >&2; exit 1 ;; \
	esac
	@if [ -n "$(NEW_VERSION)" ] && [ "`cat VERSION 2>/dev/null`" != "$(VERSION)" ]; then echo "$(VERSION)" > VERSION; echo "stamped VERSION"; fi
	@for c in $(ALL_COMPONENTS); do \
	    $(MAKE) --no-print-directory -C $(LIBDIR)/$$c version VERSION=$(VERSION) HDRDATE=$(HDRDATE) || exit 1; \
	    for f in $(MANDIR)/$$c/man3/*.3v32 $(MANDIR)/$$c/es/man3/*.3v32 $(MANDIR)/$$c/fr/man3/*.3v32; do \
	        [ -f "$$f" ] || continue; \
	        grep -q "^\.TH .* \"$$c [^\"]*\"" "$$f" || continue; \
	        case "$$f" in */es/man3/*) d='$(MANDATE_ES)' ;; */fr/man3/*) d='$(MANDATE_FR)' ;; *) d='$(MANDATE)' ;; esac; \
	        sed "s/^\(\.TH [^ ]* [^ ]*\) \"[^\"]*\" \"$$c [^\"]*\"/\1 \"$$d\" \"$$c $(VERSION)\"/" \
	            "$$f" > "$$f.tmp" || exit 1; \
	        if cmp -s "$$f" "$$f.tmp"; then rm -f "$$f.tmp"; \
	        else mv "$$f.tmp" "$$f"; echo "stamped $$f"; fi; \
	    done; \
	done
	@for f in $(README_DOCS); do \
	    [ -f "$$f" ] || continue; \
	    sed -e 's/\(`"\)[0-9]\{8\}-[a-z]*\("`\)/\1$(VERSION)\2/' \
	        -e 's/\(`V32IO_VERSION_NUMBER` ([^`]*`\)[0-9]\{8\}\(`\)/\1$(VERSION_NUMBER)\2/' \
	        -e 's/\((now `\|(ahora `\|(actuellement `\)[0-9]\{8\}-[a-z]*`/\1$(VERSION)`/' \
	        "$$f" > "$$f.tmp" || exit 1; \
	    if cmp -s "$$f" "$$f.tmp"; then rm -f "$$f.tmp"; \
	    else mv "$$f.tmp" "$$f"; echo "stamped $$f"; fi; \
	done
	@echo "v32io and v32dev $(VERSION) ($(MANDATE))"
	@for c in $(ALL_COMPONENTS); do grep -h '^\.TH' $(MANDIR)/$$c/man3/*.3v32 $(MANDIR)/$$c/es/man3/*.3v32 $(MANDIR)/$$c/fr/man3/*.3v32 \
	    | sed 's/^\.TH \([^ ]*\) \([^ ]*\) \("[^"]*" "[^"]*"\).*/  \1(\2) \3/'; done

# ----------------------------------------------------------------------------
#   Install
# ----------------------------------------------------------------------------

# System-wide install: the C headers of the component(s) to the Vircon32
# DevTools' include/ folder, flat (v32io.h, keyboard.h, mouse.h and/or
# v32dev.h, storage.h, serial.h), so a program says #include "keyboard.h"
# with no options; the manual pages to $(MANROOT)/man3; the documents and the
# demo programs to v32tools/docs/<component>. The same layout `cmake
# --install` produces (see CMakeLists.txt). May need sudo. `make sysuninstall`
# removes it again. Nothing of a component that is not named is installed,
# manual pages included.
#
# Manual pages are installed gzip -9'd (page.3v32.gz), mode 0644. An alias
# page (a one-line `.so man3/<page>`) becomes a symbolic link to its
# target's .gz instead -- what Debian's dh_installman does -- since a .so
# inside a compressed page is not followed by every man(1). Permissions are
# set explicitly (umask 022, chmod), never left to the umask sudo runs with.
#
# The demo programs include "../keyboard.h" (they live beside the headers in
# the source tree); installed beside the documents the include is rewritten
# to "keyboard.h", which the compiler finds in its own include/ folder.
#
# What the documents folder of a component holds:
#     README.md     the README of the project
#     LICENSE
#     LIBRARY.md    the README of the component's library (lib/<c>/README.md)
#     PROTOCOL(S).md, COMPOSE.md, LAYOUTS.md    the component's protocol documents
#     demos/        the demo programs, their descriptions and cartridges
DOCFILES_v32io  = README.md LICENSE docs/v32io/PROTOCOLS.md docs/v32io/COMPOSE.md docs/v32io/LAYOUTS.md
DOCFILES_v32dev = README.md LICENSE docs/v32dev/PROTOCOL.md
DEMOS_v32io     = v32kbd v32mouse
DEMOS_v32dev    = storage

INCPARENTS = $(patsubst %/,%,$(dir $(INCDIR))) \
             $(patsubst %/,%,$(dir $(patsubst %/,%,$(dir $(INCDIR)))))
# docs/, v32tools/ and the Vircon32 folder above the documents (written out
# by name: the folder itself is gone by the time they are pruned)
DOCPARENTS = $(DOCROOT) \
             $(patsubst %/,%,$(dir $(DOCROOT))) \
             $(patsubst %/,%,$(dir $(patsubst %/,%,$(dir $(DOCROOT)))))

install: sysinstall
uninstall: sysuninstall

sysinstall:
	@for c in $(COMPONENT_LIST); do $(MAKE) --no-print-directory install-component C=$$c || exit 1; done

sysinstall-v32io:
	@$(MAKE) --no-print-directory sysinstall COMPONENTS=v32io
sysinstall-v32dev:
	@$(MAKE) --no-print-directory sysinstall COMPONENTS=v32dev
sysinstall-both:
	@$(MAKE) --no-print-directory sysinstall COMPONENTS=both

sysuninstall:
	@for c in $(COMPONENT_LIST); do $(MAKE) --no-print-directory uninstall-component C=$$c || exit 1; done
	-@command -v mandb >/dev/null 2>&1 && [ -z "$(DESTDIR)" ] && mandb -q 2>/dev/null; true

sysuninstall-v32io:
	@$(MAKE) --no-print-directory sysuninstall COMPONENTS=v32io
sysuninstall-v32dev:
	@$(MAKE) --no-print-directory sysuninstall COMPONENTS=v32dev
sysuninstall-both:
	@$(MAKE) --no-print-directory sysuninstall COMPONENTS=both

# The work for one component, C (v32io or v32dev); run by sysinstall.
install-component: demos
	@case "$(C)" in v32io|v32dev) ;; *) echo "install-component: C must be v32io or v32dev" >&2; exit 2 ;; esac
	$(MAKE) -C $(LIBDIR)/$(C) install PREFIX=$(PREFIX) INCDIR=$(INCDIR)
	umask 022; install -d "$(DESTDIR)$(MANROOT)/man3" "$(DESTDIR)$(DOCDIR)/demos"
	@umask 022; for f in $(MAN3_$(C)); do \
	    dest="$(DESTDIR)$(MANROOT)/man3/$${f##*/}"; \
	    rm -f "$$dest" "$$dest.gz"; \
	    if head -n 1 "$$f" | grep -q '^\.so '; then \
	        target=`sed -n '1s|^\.so [^/]*/||p' "$$f"`; \
	        ln -s "$$target.gz" "$$dest.gz" || exit 1; \
	    else \
	        gzip -9 -n -c "$$f" > "$$dest.gz" || exit 1; \
	        chmod 0644 "$$dest.gz" || exit 1; \
	    fi; \
	done
	@# the translated overview: in man3 itself (DEST_LANG=es|fr) or in the
	@# per-language tree $(MANROOT)/<lang>/man3 (DEST_LANG=all)
	@umask 022; for lang in es fr; do \
	    case "$(DEST_LANG)" in all|$$lang) ;; *) continue ;; esac; \
	    if [ "$(DEST_LANG)" = all ]; then dir="$(DESTDIR)$(MANROOT)/$$lang/man3"; else dir="$(DESTDIR)$(MANROOT)/man3"; fi; \
	    if [ $$lang = es ]; then pages="$(MAN3_ES_$(C))"; else pages="$(MAN3_FR_$(C))"; fi; \
	    install -d "$$dir" || exit 1; \
	    for f in $$pages; do \
	        rm -f "$$dir/$${f##*/}.gz"; \
	        gzip -9 -n -c "$$f" > "$$dir/$${f##*/}.gz" || exit 1; \
	        chmod 0644 "$$dir/$${f##*/}.gz" || exit 1; \
	    done; \
	done
	umask 022; sh $(TOOLS)/install-docs.sh $(DEST_LANG) $(C) "$(DESTDIR)$(DOCDIR)" $(DOCFILES_$(C))
	@umask 022; for d in $(DEMOS_$(C)); do \
	    sed 's|"\.\./\([a-z0-9]*\.h\)"|"\1"|' $(LIBDIR)/$(C)/demos/$$d.c > "$(DESTDIR)$(DOCDIR)/demos/$$d.c" || exit 1; \
	    chmod 0644 "$(DESTDIR)$(DOCDIR)/demos/$$d.c"; \
	    install -m 644 $(LIBDIR)/$(C)/demos/$$d.xml "$(DESTDIR)$(DOCDIR)/demos/"; \
	    install -m 644 $(LIBDIR)/$(C)/demos/bin/$$d.v32 "$(DESTDIR)$(DOCDIR)/demos/"; \
	done
	chmod -R go+rX "$(DESTDIR)$(DOCDIR)"
	chmod go+rx $(addprefix "$(DESTDIR)",$(INCPARENTS) $(DOCPARENTS) $(MANROOT) $(MANROOT)/man3) 2>/dev/null; true
	-@command -v mandb >/dev/null 2>&1 && [ -z "$(DESTDIR)" ] && mandb -q 2>/dev/null; true
	@echo "Installed $(C): the headers to $(DESTDIR)$(INCDIR),"
	@echo "the manual pages (gzipped) to $(DESTDIR)$(MANROOT)/man3"
	@echo "and the documents and demos to $(DESTDIR)$(DOCDIR)"

# Removes exactly what install-component put down for C, then each directory
# that leaves empty: the include folder (and the DevTools folder above it)
# only if nothing else (the other component, the compiler's own headers...)
# is in it; v32tools/docs, v32tools and Vircon32 only if nothing else (the
# other component, v32c++, v32opt...) is in them.
uninstall-component:
	@case "$(C)" in v32io|v32dev) ;; *) echo "uninstall-component: C must be v32io or v32dev" >&2; exit 2 ;; esac
	$(MAKE) -C $(LIBDIR)/$(C) uninstall PREFIX=$(PREFIX) INCDIR=$(INCDIR)
	@for f in $(MAN3_$(C)); do \
	    rm -f "$(DESTDIR)$(MANROOT)/man3/$${f##*/}" "$(DESTDIR)$(MANROOT)/man3/$${f##*/}.gz"; \
	done
	@# the translations, wherever DEST_LANG put them (and their folders, if left empty)
	@for lang in es fr; do \
	    if [ $$lang = es ]; then pages="$(MAN3_ES_$(C))"; else pages="$(MAN3_FR_$(C))"; fi; \
	    for f in $$pages; do rm -f "$(DESTDIR)$(MANROOT)/$$lang/man3/$${f##*/}.gz"; done; \
	    rmdir "$(DESTDIR)$(MANROOT)/$$lang/man3" "$(DESTDIR)$(MANROOT)/$$lang" 2>/dev/null; \
	done; true
	rm -rf "$(DESTDIR)$(DOCDIR)"
	-@for d in $(addprefix "$(DESTDIR)",$(DOCPARENTS)) $(addprefix "$(DESTDIR)",$(INCDIR) $(INCPARENTS)); do \
	    rmdir "$$d" 2>/dev/null && echo "removed empty $$d"; \
	done; true

# ----------------------------------------------------------------------------
#   Archives
# ----------------------------------------------------------------------------

# COPYFILE_DISABLE and zip -X / tar's excludes keep macOS from adding its
# AppleDouble ._* files and extended attributes to the archive. -r matters:
# without it a directory stores only its own entry and the archive silently
# ships empty folders.
# The archive is ../v32io-project-YYYYMMDD.zip, YYYYMMDD being the first 8
# characters of VERSION (not today's date). It holds the tree as the
# repository has it, dotfiles included (.github/, .gitignore, .gitattributes:
# `zip -r *` would skip them), and neither build outputs, archives nor the
# *.patch files left at the top (the patches under emulator/ are sources and stay).
archive: clean
	@set -e; list=`ls -A | grep -v -e '^\.git$$' -e '\.zip$$' -e '\.tar\.gz$$' -e '\.patch$$' -e '^build$$'`; \
	echo "../v32io-project-$(ARCHDATE).zip"; \
	COPYFILE_DISABLE=1 zip -r -X ../v32io-project-$(ARCHDATE).zip $$list -x $(ARCHIVE_EXCLUDE) >/dev/null; \
	unzip -l ../v32io-project-$(ARCHDATE).zip | tail -n 1

tarball: clean
	COPYFILE_DISABLE=1 tar --exclude='tests/v32io/build' --exclude='lib/*/demos/build' \
	    --exclude=.git --exclude='*.zip' --exclude='*.tar.gz' --exclude='._*' --exclude='.DS_Store' \
	    -czf ../v32io-$(VERSION).tar.gz -C .. "$(notdir $(CURDIR))"
	mv ../v32io-$(VERSION).tar.gz .

clean:
	for c in $(ALL_COMPONENTS); do $(MAKE) -C $(LIBDIR)/$$c clean; done
	rm -rf tests/v32io/build build
	rm -f *.zip *.tar.gz *.patch ../v32io-project.zip ../v32io-project-*.zip
# The cartridges in lib/*/demos/bin are part of the source tree (so they can
# be used without the DevTools); `make` rebuilds them.
