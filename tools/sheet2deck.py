# 개념 시트(.md) → 퀴즈 앱 주관식 빈칸 덱(.json)
# 시트 형식: "## 번호. 제목" / "**답안**" 아래 번호 문장(**굵게** = 빈칸 키워드) / "**질문 사슬**" 아래 번호 질문(답안과 1:1)
# 사용: python3 tools/sheet2deck.py <시트.md> <덱 폴더> <덱 이름 접두어> <과목> <제목> <덱당 문항 수>
# 예:   python3 tools/sheet2deck.py 읽기/analytical_chemistry/개념시트.md ~/quiz_system_project/pharmacy/decks/analchem sheet-blanks 의약품분석학 "개념 시트 빈칸" 40
import glob, json, os, re, sys

# --all: 한 문장의 빈칸을 전부 뚫은 문항 하나 (2026-12-11부터 새 과목 기본). 없으면 키워드마다 한 문항.
ALL = '--all' in sys.argv
args = [a for a in sys.argv[1:] if a != '--all']
src, deckdir, prefix, subject, title, per = args[:6]
per = int(per)
txt = open(src, encoding='utf-8').read()
cards = []
for s in re.split(r'\n(?=## )', txt)[1:]:
    head = s.split('\n')[0][3:].replace('✅', '').strip()
    m = re.search(r'\*\*답안\*\*[^\n]*\n(.*?)(?=\n\n|\n\*\*)', s, re.S)
    q = re.search(r'\*\*질문 사슬\*\*[^\n]*\n(.*?)(?=\n\n|\Z)', s, re.S)
    if not m:
        continue
    ans = re.findall(r'^\d+\.\s*(.+)$', m.group(1), re.M)
    qs = re.findall(r'^\d+\.\s*(.+)$', q.group(1), re.M) if q else []
    sheet = s.split('\n', 1)[1].strip().replace('**', '').replace('\\*', '*')
    for i, line in enumerate(ans):
        kws = re.findall(r'\*\*(.+?)\*\*', line)
        if ALL and kws:
            circ = '①②③④⑤⑥⑦⑧⑨⑩'
            blank, n = line, 0
            for k in kws:
                blank = blank.replace('**' + k + '**', f'（{circ[n]}）', 1); n += 1
            blank = blank.replace('\\*', '*')
            ks = [k.replace('\\*', '*') for k in kws]
            hint = f'Q. {qs[i]}\n\n'.replace('\\*', '*') if len(qs) == len(ans) else '\n'
            full = re.sub(r'\*\*(.+?)\*\*', lambda x: '「' + x.group(1) + '」', line).replace('\\*', '*')
            alts = [sep.join(ks) for sep in (', ', ',', ' ', '')]
            cards.append((head, {
                'question': f'[{head}] ' + (f'빈칸 {len(ks)}개를 순서대로 쓰시오 (쉼표로 구분)' if len(ks) > 1 else '빈칸에 들어갈 말은?') + f'\n{hint}{blank}',
                'answer': list(dict.fromkeys(alts + [a.replace(' ', '') for a in alts])),
                'explanation': f'정답: {", ".join(ks)}\n\n완성 문장: {full}\n\n— 개념 시트 —\n{sheet}',
            }))
            continue
        for k in kws:
            k1 = k.replace('\\*', '*')
            blank = line.replace('**' + k + '**', '（　）', 1).replace('**', '').replace('\\*', '*')
            hint = f'Q. {qs[i]}\n\n'.replace('\\*', '*') if len(qs) == len(ans) else '\n'  # 답안·질문 수가 다르면 힌트를 붙이지 않는다
            full = re.sub(r'\*\*(.+?)\*\*', lambda x: '「' + x.group(1) + '」' if x.group(1) == k else x.group(1), line).replace('\\*', '*')
            cards.append((head, {
                'question': f'[{head}] 빈칸에 들어갈 말은?\n{hint}{blank}',
                'answer': list(dict.fromkeys([k1, k1.replace(' ', '')])),
                'explanation': f'정답: {k1}\n\n완성 문장: {full}\n\n— 개념 시트 —\n{sheet}',
            }))

for old in glob.glob(f'{deckdir}/{prefix}-*.json'):
    os.remove(old)
out = []
for n, j in enumerate(range(0, len(cards), per), 1):
    chunk = cards[j:j + per]
    rng = chunk[0][0].split(' ')[0] + '~' + chunk[-1][0].split(' ')[0]
    deck = {'deckId': f'{os.path.basename(deckdir)}-{prefix}-{n}', 'subject': subject,
            'title': f'{title} {n} ({rng})',
            'questions': [dict(id=i + 1, **c) for i, (_, c) in enumerate(chunk)]}
    path = f'{deckdir}/{prefix}-{n}.json'
    json.dump(deck, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    out.append(path)

# 퀴즈 앱 목록(index.json)에 등록: 이 접두어의 옛 항목을 지우고 새로 넣는다
idx = os.path.join(os.path.dirname(deckdir), 'index.json')
sub = os.path.basename(deckdir)
d = json.load(open(idx, encoding='utf-8'))
d['decks'] = [x for x in d['decks'] if not str(x).startswith(f'{sub}/{prefix}-')] + [f'{sub}/{os.path.basename(p)}' for p in out]
json.dump(d, open(idx, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(len(cards), 'cards →', ', '.join(os.path.basename(p) for p in out))
