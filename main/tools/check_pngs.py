import re
import ast
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BL = ROOT / 'bless.py'
FLAGS_DIR = ROOT / 'flags' / 'bless'
NPCS_DIR = ROOT / 'flags' / 'npcs'
ENEMIES_DIR = ROOT / 'inimigos'

text = BL.read_text(encoding='utf-8')

def extract_dict(name):
    m = re.search(rf"{name}\s*=\s*\{{", text)
    if not m:
        return {}
    start = m.start()
    # find the matching closing brace
    i = text.find('{', start)
    depth = 0
    for j in range(i, len(text)):
        if text[j] == '{': depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                snippet = text[i:j+1]
                try:
                    return ast.literal_eval(snippet)
                except Exception:
                    return {}
    return {}

def extract_list(name):
    m = re.search(rf"{name}\s*=\s*\[", text)
    if not m:
        return []
    start = m.start()
    i = text.find('[', start)
    depth = 0
    for j in range(i, len(text)):
        if text[j] == '[': depth += 1
        elif text[j] == ']':
            depth -= 1
            if depth == 0:
                snippet = text[i:j+1]
                try:
                    return ast.literal_eval(snippet)
                except Exception:
                    return []
    return []

flag_delays = extract_dict('FLAG_POST_CLICK_DELAYS')
bless_sequence = extract_list('bless_sequence')

# collect names
names = set()
for k in flag_delays.keys():
    if isinstance(k, str):
        names.add(k.lower())
for item in bless_sequence:
    if not item:
        continue
    if isinstance(item, tuple) or isinstance(item, list):
        flag = item[0]
        if isinstance(flag, str):
            names.add(flag.lower())
        elif isinstance(flag, int):
            # dialog number
            continue
    else:
        if isinstance(item, str):
            names.add(item.lower())

# ignore keys that are not PNG flags
ignore = set(['w','a','d','key','left','right','dialog','enter','follow', None])
names = {n for n in names if n and n not in ignore}

missing = []
untracked = []

for name in sorted(names):
    candidates = [FLAGS_DIR / f"{name}.png", NPCS_DIR / f"{name}.png", ENEMIES_DIR / f"{name}.png"]
    found = None
    for c in candidates:
        if c.exists():
            found = c
            break
    if not found:
        missing.append((name, [str(c) for c in candidates]))
    else:
        # check if tracked
        rel = str(found.relative_to(ROOT)).replace('\\','/')
        try:
            out = subprocess.run(['git','ls-files','--error-unmatch', rel], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if out.returncode != 0:
                untracked.append(str(found))
        except Exception:
            untracked.append(str(found))

print('---SUMMARY---')
print(f'Total flags referenced: {len(names)}')
print(f'Missing files: {len(missing)}')
for m in missing[:50]:
    print(' MISSING:', m[0], 'candidates:', m[1])
print(f'Untracked but existing: {len(untracked)}')
for u in untracked[:50]:
    print(' UNTRACKED:', u)

# Exit code 0 if no missing, else 2
if missing:
    raise SystemExit(2)
else:
    raise SystemExit(0)
