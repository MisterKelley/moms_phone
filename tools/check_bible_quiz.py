"""Checks every Bible Quiz question against a full King James text, takes the verse shown after each answer from that text,
and puts the questions into rounds of five.
Usage: check_bible_quiz.py en_kjv.json [--write] [--list]   (text: github.com/thiagobodruk/bible, json/en_kjv.json)
  --write  makes content/games/bible-quiz/questions.js from tools/bible_quiz_questions.txt
  --list   prints every question with its verse, for reading through
Without --write it checks that questions.js still says exactly what the text says."""
import json, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = HERE + '/bible_quiz_questions.txt'; OUT = os.path.join(HERE, '../content/games/bible-quiz/questions.js')
clean = lambda s: re.sub(r"\s+([;,.:?!)’])", r'\1', re.sub(r'\s+', ' ', re.sub(r'[{}]', '', s.replace('æ', 'ae').replace('Æ', 'Ae').replace("'", '’')))).strip()
KJV = {b['name']: [[clean(v) for v in c] for c in b['chapters']] for b in json.load(open(sys.argv[1], encoding='utf-8-sig'))}
words = lambda s: re.findall(r"[a-z]+", s.lower().replace("'", '’').replace('’s', '').replace('-', '').replace('’', ''))
flat = lambda s: ' '.join(words(s))
BOOK = {b: ' ' + ' '.join(flat(v) for c in ch for v in c) + ' ' for b, ch in KJV.items()}
SMALL = set('a an the of and to in into on upon at by with his her he she they it was is were for him them their who that like as from up out be had what i this'.split())
bad, note = [], []

def verses(ref):
    m = re.fullmatch(r'(.+) (\d+):(\d+)(?:-(\d+))?', ref); b, c, v, w = m.groups(); v = int(v); w = int(w or v)
    t = KJV[b][int(c) - 1][v - 1:w]; assert len(t) == w - v + 1 and v > 0 and int(c) > 0, ref
    return b, int(c), ' '.join(t)

def excerpt(full, need, cut, ref):
    """The whole verse when it is short; otherwise the part that holds the answer. Left-out words are shown as an ellipsis."""
    if cut:
        out = []; at = 0
        for part in cut.split('+'):
            a, z = (p.replace("'", '’') for p in part.split('~')); i = full.find(a, at); j = full.find(z, i + (len(a) if z not in a else 0)) if i >= 0 else -1
            if i < 0 or j < 0: bad.append(f'{ref}: cannot find the part {part}'); return full
            out.append((i, j + len(z))); at = j + len(z)
        s = ' … '.join(full[i:j] for i, j in out); return ('' if out[0][0] == 0 else '… ') + s + ('' if out[-1][1] == len(full) else ' …')
    if len(full) <= 215: return full
    p = [m.end() for m in re.finditer(r'[.;:?!]\)?(?= |$)', full)]; p = [0] + p + ([len(full)] if p[-1] != len(full) else []); best = None
    for i in range(len(p) - 1):
        for j in range(i + 1, len(p)):
            t = full[p[i]:p[j]].strip()
            if need(t): best = min(best or (9e9,), (len(t), i, j)); break
    if not best: return full
    _, i, j = best
    while i and p[j] - p[i - 1] <= 205: i -= 1
    while j < len(p) - 1 and p[j + 1] - p[i] <= 205: j += 1
    return ('… ' if i else '') + full[p[i]:p[j]].strip() + (' …' if j < len(p) - 1 else '')

def marked(text, phrases, start=''):
    """Puts *stars* round the words that answer the question."""
    at = 0
    if start:
        at = re.search(r'\W+'.join(map(re.escape, re.findall(r'[\w’-]+', start.replace("'", '’')))), text, re.I).end()
    head, tail = text[:at], text[at:]
    for p in phrases:
        p = re.sub(r"['’]s$", '', p); rx = r'\b' + r'[\W_]+'.join('-?'.join(re.sub(r"\W", '', w)) for w in re.findall(r"[\w’'-]+", p)) + r'\b(?:’s)?'
        tail = re.sub(rx, lambda m: m[0] if '*' in m[0] else '*' + m[0] + '*', tail, count=1, flags=re.I)
    return head + re.sub(r'\*([ ,;]*)\*', r'\1', tail)

curl = lambda s: re.sub(r'"([^"]*)"', r'“\1”', s).replace("'", '’').replace('...', '…')
def load():
    tier, rows = 0, []
    for n, line in enumerate(open(SRC, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if not line or line[0] == '#': continue
        if line[0] == '=': tier = int(line[1:]); continue
        f = line.split('|'); opt = dict(x.split('=', 1) for x in f if re.match(r'[kx]=', x)); f = [x for x in f if not re.match(r'[kx]=', x)]
        kind = 'Q'
        if re.match(r'[FB] ', f[0]): kind, f[0] = f[0][0], f[0][2:]
        ref, q, a, *wrong = f
        try: book, ch, full = verses(ref)
        except Exception as e: bad.append(f'line {n}: no such verse {ref} {e}'); continue
        e = lambda m: bad.append(f'{ref} [{a}]: {m}')
        if len(wrong) != (2 if tier == 1 else 3): e(f'{len(wrong)} wrong choices')
        if len({flat(x) for x in [a] + wrong}) != len(wrong) + 1: e('two choices are the same')
        keys = opt.get('k', '').split(); whole = ' ' + flat(full) + ' '
        for s in re.findall(r'"([^"]*)"', q) + ([q] if kind != 'Q' else []):
            if f' {flat(s)} ' not in whole: e(f'these words are not in the verse: {s}')
        if kind == 'F':
            if f' {flat(q)} {flat(a)} ' not in whole: e('does not go on like that')
            for w in wrong:
                if any(f' {flat(q)} {flat(w)} ' in t for t in BOOK.values()): e(f'also scripture: {w}')
                if any(f' {flat(w)} ' in t for t in BOOK.values()) and len(words(w)) > 2: note.append(f'{ref}: wrong ending is found elsewhere: {w}')
            need = lambda t: f' {flat(q)} {flat(a)} ' in f' {flat(t)} '; shown = f'Finish the verse: "{q}..."'; stars = [a]; start = q
        elif kind == 'B':
            if book != a: e('the book is not the answer')
            for b, t in BOOK.items():
                if b != a and f' {flat(q)} ' in t: (e if b in wrong else note.append)(f'{ref}: these words are also in {b}')
            need = lambda t: f' {flat(q)} ' in f' {flat(t)} '; shown = f'Which book of the Bible says, "{q}{"" if q[-1] in "?!" else "..."}"'; stars = []; start = ''
            shown = shown.replace('..."', '"?')
        else:
            if keys == ['!']: note.append(f'{ref}: answered by the story round it, read this one: {q} [{a}]'); keys = []; qs = re.findall(r'"([^"]*)"', q); need = lambda t: all(flat(s) in flat(t) for s in qs); stars = []
            else:
                keys = keys or [w for w in words(a) if w not in SMALL]; need = lambda t: all(set(words(k)) <= set(words(t)) for k in keys)
                stars = [a] if f' {flat(a)} ' in whole else [a.split(' ', 1)[1]] if words(a.split(' ', 1)[0])[0] in SMALL and ' ' in a and f" {flat(a.split(' ', 1)[1])} " in whole else [k for k in keys if k.lower() not in words(q)] or keys
                if not keys: e('no key words')
            shown = q; start = re.search(r'"([^"]*)"', q)[1].rstrip('.') if q.startswith('Finish') else ''
        text = excerpt(full, need, opt.get('x'), ref)
        if not need(text): e(f'the answer is not in the verse: {text}')
        for w in wrong:
            c = [x for x in words(w) if x not in SMALL]
            if c and kind == 'Q' and set(c) <= set(words(text)): note.append(f'{ref}: a wrong choice is in the verse too: {w} [{a}]')
        if len(text) > 262: e(f'{len(text)} letters is too long for the screen')
        elif len(text) > 225: note.append(f'{ref}: long, {len(text)} letters')
        if stars and need(text): text = marked(text, stars, start)
        name = ref.replace('Psalms', 'Psalm')
        rows.append(dict(tier=tier, kind=kind, book=book, ch=(book, ch), row=[curl(shown), curl(a), [curl(w) for w in wrong], name, text]))
    seen = {}
    for r in rows:
        for k in (flat(r['row'][0]), r['row'][3] + flat(r['row'][1])):
            if k in seen: bad.append(f'twice: {r["row"][3]} {r["row"][0]}')
            seen[k] = 1
    return rows

def cost(R):
    """How badly five questions sit together: same chapter, one giving another away, or too many of one kind."""
    c = 0
    for i, a in enumerate(R):
        for b in R[i + 1:]:
            c += 40 * (a['ch'] == b['ch']) + 3 * (a['book'] == b['book'])
            aw, bw = (set(w for w in words(x['row'][1]) if w not in SMALL and len(w) > 2) for x in (a, b))
            c += 25 * (a['kind'] != 'F' and b['kind'] != 'F' and bool(aw & (bw | set(words(b['row'][0]))) or bw & set(words(a['row'][0]))))
    for k, m in (('F', 2), ('B', 1)): c += 12 * max(0, sum(r['kind'] == k for r in R) - m) ** 2
    return c

def rounds(rows):
    R = random.Random(7); out = []
    for t in sorted({r['tier'] for r in rows}):
        L = [r for r in rows if r['tier'] == t]; R.shuffle(L)
        if len(L) % 5: bad.append(f'part {t} has {len(L)} questions, not a multiple of five'); L = L[:len(L) // 5 * 5]
        G = [L[i:i + 5] for i in range(0, len(L), 5)]; C = [cost(g) for g in G]
        for _ in range(60000):
            i, j, a, b = R.randrange(len(G)), R.randrange(len(G)), R.randrange(5), R.randrange(5)
            if i == j: continue
            G[i][a], G[j][b] = G[j][b], G[i][a]; x, y = cost(G[i]), cost(G[j])
            if x + y <= C[i] + C[j]: C[i], C[j] = x, y
            else: G[i][a], G[j][b] = G[j][b], G[i][a]
        print(f'part {t}: {len(L)} questions, {sum(c >= 25 for c in C)} rounds where questions sit too close'); out += G
    return out

rows = load(); G = rounds(rows); data = [r['row'] for g in G for r in g]
if '--list' in sys.argv:
    for r in rows: q, a, w, ref, v = r['row']; print(f"{r['tier']} {ref} | {q}\n   = {a}   x {' / '.join(w)}\n   {v}")
if '--notes' in sys.argv: print(*note, sep='\n')
if '--write' in sys.argv and not bad:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write('/* Made by tools/check_bible_quiz.py: [question, right answer, wrong choices, where it stands, verse with the answer in *stars*]. Five to a round. King James Version, public domain. */\nconst QUIZ=[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in data) + '];\n')
# The shipped file, checked afresh: every piece of every verse shown must stand word for word in the text
s = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
ship = json.loads(s[s.index('const QUIZ=') + 11:s.rindex(';')]) if s else []
for q, a, w, ref, v in ship:
    full = verses(ref.replace('Psalm ', 'Psalms '))[2]; at = 0
    for part in v.replace('*', '').split('…'):
        i = full.find(part.strip(), at)
        if i < 0: bad.append(f'questions.js {ref} does not match the text')
        at = max(at, i)
if ship != data: bad.append('questions.js is not up to date, run with --write')
print(*bad, sep='\n'); print(f'{len(rows)} questions, {len(ship) // 5} rounds in questions.js, {len(note)} notes, {len(bad)} to fix'); sys.exit(bool(bad))
