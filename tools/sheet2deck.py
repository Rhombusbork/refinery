# 개념 시트(.md) → 퀴즈 앱 주관식 빈칸 덱(.json)
# 시트 형식: "## 번호. 제목" / "**답안**" 아래 번호 문장(**굵게** = 빈칸 키워드) / "**질문 사슬**" 아래 번호 질문(답안과 1:1)
# 사용: python3 tools/sheet2deck.py <시트.md> <덱 폴더> <덱 이름 접두어> <과목> <제목> <덱당 문항 수>
# 예:   python3 tools/sheet2deck.py 읽기/analytical_chemistry/개념시트.md ~/quiz_system_project/pharmacy/decks/analchem sheet-blanks 의약품분석학 "개념 시트 빈칸" 40
import glob, json, os, re, sys

src, deckdir, prefix, subject, title, per = sys.argv[1:7]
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
        for k in re.findall(r'\*\*(.+?)\*\*', line):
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
