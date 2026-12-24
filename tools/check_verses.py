"""Checks word-search verses against a full King James text, and that the hidden words suit the game.
Usage: check_verses.py en_kjv.json   (from github.com/thiagobodruk/bible, json/en_kjv.json)   Needs Node."""
import json, os, re, subprocess, sys
kjv = {b['name']: b['chapters'] for b in json.load(open(sys.argv[1], encoding='utf-8-sig'))}
js = os.path.abspath(os.path.join(os.path.dirname(__file__), '../content/games/word-search/verses.js'))
rows = json.loads(subprocess.check_output(['node', '-e', f'console.log(JSON.stringify(require({json.dumps(js)})))']))
norm = lambda s: re.sub(r"\s+([;,.:?!)'])", r'\1', re.sub(r'\s+', ' ', re.sub(r"[{}]", '', s.replace('’', "'")))).strip()
bad = 0
if len({r for r, _ in rows}) != len(rows): bad += 1; print('a verse is there twice')
for ref, text in rows:
    book, c, v = re.fullmatch(r'(.+) (\d+):(\d+)', ref).groups()
    real = norm(kjv['Psalms' if book == 'Psalm' else book][int(c) - 1][int(v) - 1]); real = re.sub(r'^\(?A Psalm[^.]*\. ?|\s*\($', '', real)
    mine = norm(text.replace('*', '')); words = [w.upper() for w in re.findall(r'\*(\w+)\*', text)]; err = []
    if mine != real: err.append(f'\n   ours: {mine}\n   text: {real}')
    err += [w for w in words if not 4 <= len(w) <= 8 or w == w[::-1]] + [f'{a} in {b}' for a in words for b in words if a is not b and (a in b or a[::-1] in b)]
    if len(mine) > 212: err.append(f'{len(mine)} letters is too long for the screen')
    if not 3 <= len(words) <= 8: err.append(f'{len(words)} words')
    if err: bad += 1; print(ref, *err)
print(len(rows), 'verses,', bad, 'to fix'); sys.exit(bool(bad))
