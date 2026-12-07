#!/usr/bin/env python3
"""A small checker for the manual pages of both components (man/v32io/man3
and man/v32dev/man3), for systems with no
mandoc or groff to run on them:

  * every page is either an alias (a single line ".so man3/<page>") that
    points to a page that exists, or has a .TH line with the title, the
    section 3v32, a date, "<component> <version>" (v32io in the v32io
    manual, v32dev in the v32dev one) and the manual name, followed
    by .SH NAME with a "name \\- description" line, and .SH SYNOPSIS,
    DESCRIPTION and SEE ALSO;
  * .nf/.fi, .RS/.RE pairs are balanced, and no font escape is left open;
  * the pages in SEE ALSO exist in the same manual (each component can be
    installed without the other) or are known Vircon32 pages;
  * no text line starts with a dot or an apostrophe by accident, and no
    line has trailing space-less control sequences left over.
  * with --compile DEVTOOLS: the example programs (the code blocks that
    start with #include) in the pages compile with the real compiler, with
    the headers of the component's library (lib/v32io or lib/v32dev, all
    of them in one folder as they are installed) and the Vircon32 headers
    of DEVTOOLS.

    tools/lint-man.py [--compile DEVTOOLS_DIR] [v32io | v32dev | all]
"""
import os, re, subprocess, sys, tempfile

args = sys.argv[1:]
devtools = None
if args[:1] == ['--compile']:
    devtools, args = args[1], args[2:]
which = args[0] if args else 'all'
if which not in ('v32io', 'v32dev', 'all'):
    sys.exit('usage: lint-man.py [--compile DEVTOOLS_DIR] [v32io | v32dev | all]')
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

# pages of the Vircon32 manual that SEE ALSO may name
external = {'vircon32', 'input.h', 'video.h', 'time.h', 'misc.h', 'memcard.h',
            'string.h', 'compile', 'Vircon32'}

errors = []
total = 0
def err(page, msg, line=None):
    errors.append('%s%s: %s' % (page, ':%d' % line if line else '', msg))

def lint(comp):
    global total
    mandir = os.path.join(root, 'man', comp, 'man3')
    libdir = os.path.join(root, 'lib', comp)
    pages = sorted(f for f in os.listdir(mandir) if f.endswith('.3v32'))
    names = {f[:-5] for f in pages}
    requests = re.compile(r'^[.\'][A-Za-z]{1,3}( |$)')
    known = set('TH SH SS TP PP IP B I BR BI IR RI RB BR SB SM nf fi RS RE br sp so'.split())

    for page in pages:
        path = os.path.join(mandir, page)
        lines = open(path).read().split('\n')
        if lines and lines[-1] == '':
            lines.pop()

        # aliases
        if lines[0].startswith('.so '):
            if len(lines) != 1:
                err(page, 'an alias page must be just the .so line')
            m = re.match(r'^\.so man3/(.+)\.3v32$', lines[0])
            if not m or m.group(1) not in names:
                err(page, 'alias target does not exist: ' + lines[0])
            continue

        # the header of the page
        m = re.match(r'^\.TH (\S+) 3v32 "([A-Z][a-z]+ \d{1,2}, \d{4})" "' + comp + r' ([^"]+)" "Vircon32 C Library"$', lines[0])
        if not m:
            err(page, 'bad .TH line', 1)
        elif m.group(1).lower() != page[:-5].lower():
            err(page, 'the .TH title %s does not match the page name' % m.group(1), 1)

        text = '\n'.join(lines)
        for sec in ('NAME', 'SYNOPSIS', 'DESCRIPTION', 'SEE ALSO'):
            if '.SH %s' % sec not in text.replace('.SH "%s"' % sec, '.SH %s' % sec):
                err(page, 'missing section ' + sec)
        i = [k for k, l in enumerate(lines) if l == '.SH NAME']
        if i and not re.match(r'^\S+ \\- \S', lines[i[0] + 1] if i[0] + 1 < len(lines) else ''):
            err(page, 'NAME line should be "name \\- description"', i[0] + 2)

        # pairs
        nf = rs = 0
        for n, l in enumerate(lines, 1):
            if l == '.nf': nf += 1
            elif l == '.fi': nf -= 1
            elif l == '.RS': rs += 1
            elif l == '.RE': rs -= 1
            if nf < 0 or rs < 0:
                err(page, 'unbalanced .nf/.fi or .RS/.RE', n); nf = rs = 0
            if (l.startswith('.') or l.startswith("'")) and not l.startswith('.\\"'):
                m2 = re.match(r'^[.\']([A-Za-z]+)', l)
                if not m2 or m2.group(1) not in known:
                    err(page, 'unknown request: ' + l[:40], n)
            elif nf == 0 and l.strip() == '' :
                err(page, 'blank line outside .nf (use .PP)', n)
            # font escapes
            opened = len(re.findall(r'\\f[BIR]', l)) - len(re.findall(r'\\f[PR]', l))
            if opened > 0 and nf == 0:
                err(page, 'font escape left open', n)
            if re.search(r'(?<!\\)\\(?![-\\e(fc"&`\'.ae%|^ 0-9])', l):
                err(page, 'suspicious backslash escape: ' + l[:50], n)
        if nf != 0 or rs != 0:
            err(page, 'unclosed .nf or .RS at the end')

        # SEE ALSO entries
        m = re.search(r'\.SH SEE ALSO\n(.*?)(?:\n\.SH |\Z)', text, re.S)
        if m:
            for ref in re.findall(r'\.BR (\S+) \((\w+)\)', m.group(1)):
                if ref[1] == '3v32' and ref[0] not in names and ref[0] not in external:
                    err(page, 'SEE ALSO names a page that does not exist: %s(%s)' % ref)

    # the examples
    if devtools:
        compile_ = os.path.join(devtools, 'compile')
        include = os.path.join(devtools, 'include')
        count = 0
        for page in pages:
            if open(os.path.join(mandir, page)).readline().startswith('.so '):
                continue
            text = open(os.path.join(mandir, page)).read()
            for block in re.findall(r'\.RS\n\.nf\n(#include.*?)\n\.fi\n\.RE', text, re.S):
                count += 1
                with tempfile.TemporaryDirectory() as tmp:
                    for h in sorted(f for f in os.listdir(libdir) if f.endswith('.h')):
                        open(os.path.join(tmp, h), 'w').write(open(os.path.join(libdir, h)).read())
                    for h in os.listdir(include):
                        if not os.path.exists(os.path.join(tmp, h)):
                            os.symlink(os.path.join(include, h), os.path.join(tmp, h))
                    src = os.path.join(tmp, 'example.c')
                    code = block.replace('\\e', '\\').replace('\\-', '-')
                    open(src, 'w').write(code + '\n')
                    r = subprocess.run([compile_, src, '-o', os.path.join(tmp, 'example.asm')],
                                       cwd=tmp, capture_output=True, text=True)
                    if r.returncode != 0:
                        err(page, 'example %d does not compile:\n%s' % (count, (r.stdout + r.stderr).strip()))
        print('%s: %d example(s) compiled' % (comp, count))

    total += len(pages)
    print('%s: %d page(s) checked' % (comp, len(pages)))

# The translations (man/<component>/es/man3 and /fr/man3): each page must
# have an English original, the same roff structure (every request line, in
# the same order; only the text of the .SH/.SS headings and of the lines that
# are not code differs) and the same code (the .nf ... .fi blocks), a .TH
# line with the date in that language, the component and version, and the
# translated name of the manual.
MONTHS = {'es': 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(),
          'fr': 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()}
DATE = {'es': r'\d{1,2} de (?:%s) de \d{4}' % '|'.join(MONTHS['es']),
        'fr': r'(?:1er|\d{1,2}) (?:%s) \d{4}' % '|'.join(MONTHS['fr'])}
MANUAL = {'es': 'Biblioteca C de Vircon32', 'fr': 'Bibliothèque C de Vircon32'}
SECTIONS = {'es': ('NOMBRE', 'SINOPSIS', 'DESCRIPCIÓN', 'VÉASE TAMBIÉN'),
            'fr': ('NOM', 'SYNOPSIS', 'DESCRIPTION', 'VOIR AUSSI')}

def skeleton(lines):
    """The roff of a page without its words: request names, in order, plus
    every line of a .nf/.fi block (code) as it is."""
    out, code = [], False
    for l in lines[1:]:
        if l == '.nf': code = True
        if code:
            out.append(l)
            if l == '.fi': code = False
            continue
        if l.startswith('.'):
            out.append(l.split(' ')[0])
    return out

def lint_translations(comp):
    global total
    for lang in ('es', 'fr'):
        mandir = os.path.join(root, 'man', comp, lang, 'man3')
        if not os.path.isdir(mandir):
            continue
        for page in sorted(f for f in os.listdir(mandir) if f.endswith('.3v32')):
            where = '%s/%s/%s' % (comp, lang, page)
            en = os.path.join(root, 'man', comp, 'man3', page)
            if not os.path.exists(en):
                err(where, 'no English page to translate'); continue
            total += 1
            lines = open(os.path.join(mandir, page), encoding='utf-8').read().split('\n')
            if lines[-1] == '': lines.pop()
            if lines[0] != "'\\\" -*- coding: UTF-8 -*-":
                err(where, 'the first line should say the encoding: \'\\" -*- coding: UTF-8 -*-', 1)
            lines = lines[1:]
            enl = open(en).read().split('\n')
            if enl[-1] == '': enl.pop()
            m = re.match(r'^\.TH (\S+) 3v32 "(' + DATE[lang] + r')" "' + comp + r' ([^"]+)" "' + MANUAL[lang] + '"$', lines[0])
            if not m:
                err(where, 'bad .TH line (date in %s, "%s <version>", "%s"): %s' % (lang, comp, MANUAL[lang], lines[0]), 2)
            elif m.group(1).lower() != page[:-5].lower():
                err(where, 'the .TH title does not match the page name', 2)
            text = '\n'.join(lines)
            for sec in SECTIONS[lang]:
                if '.SH %s\n' % sec not in text:
                    err(where, 'missing section ' + sec)
            if skeleton(lines) != skeleton(enl):
                a, b = skeleton(lines), skeleton(enl)
                n = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
                err(where, 'roff structure or code differs from the English page at item %d (%s vs %s)' % (
                    n, a[n] if n < len(a) else 'end', b[n] if n < len(b) else 'end'))
            nf = 0
            for n, l in enumerate(lines, 2):
                if (l.startswith("'") or l.startswith('.')) and not l.startswith('.\\"'):
                    if not re.match(r'^\.[A-Za-z]{1,3}( |$)', l):
                        err(where, 'unknown request: ' + l[:40], n)
                if l == '.nf': nf += 1
                elif l == '.fi': nf -= 1
                elif nf == 0 and l.strip() == '':
                    err(where, 'blank line outside .nf (use .PP)', n)

for comp in (['v32io', 'v32dev'] if which == 'all' else [which]):
    lint(comp)
    lint_translations(comp)

for e in errors:
    print(e)
print('%d page(s) checked, %d problem(s)' % (total, len(errors)))
sys.exit(1 if errors else 0)
