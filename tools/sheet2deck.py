# 개념 시트(.md) → 퀴즈 앱 "정련" 덱(.json). tools/decks.tsv에 적힌 모든 과목을 한 번에 다시 만든다.
# 사용: python3 tools/sheet2deck.py
# 시트 형식: "## 번호. 제목" / "**답안**" 아래 번호 문장(**굵게** = 빈칸) / "**질문 사슬**" 아래 번호 질문(답안과 1:1)
# 덱: 한 세트 10문항, 제목 = 세트가 다루는 시트 주제. 과목마다 앱 폴더를 따로 쓴다(족보 덱과 섞지 않음).
import glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECKS = os.path.expanduser('~/quiz_system_project/pharmacy/decks')
PER = 10
CIRC = '①②③④⑤⑥⑦⑧⑨⑩'


def short(head):
    # "3. 전자 전이 4종 (17강) ✅" → "전자 전이 4종"
    h = re.sub(r'^\d+\.\s*', '', head)
    h = re.sub(r'[✅🅱⭐]', '', h).strip()
    return re.sub(r'\s*\([^)]*\)$', '', h).strip()


def hide_repeats(text, kw, mark):
    # 굵게 표시 안 된 곳에 같은 답이 또 나오면 그것도 빈칸으로 (예: "cAMP가 (PKA)를 …, PKA가 CFTR…").
    # 숫자만이거나 한 글자인 답은 다른 단어 속에 섞여 있을 수 있어 건드리지 않는다.
    if len(kw) < 2 or kw.isdigit():
        return text
    return re.sub(r'(?<![A-Za-z0-9])' + re.escape(kw) + r'(?![A-Za-z0-9])', mark, text)


def pure(cards, head, qs, ans, i, line, sheet):
    # 빈칸 문제 바로 뒤에 같은 문장의 "순수 질문"(빈칸 없이 질문만) 문제를 붙인다.
    # 채점은 앱이 keywords(이 문장의 굵은 키워드)가 답에 모두 들어 있는지로 한다(순서·조사 무관).
    kws = [k.replace('\\*', '*') for k in re.findall(r'\*\*(.+?)\*\*', line)]
    if not kws or len(qs) != len(ans):
        return
    plain = line.replace('**', '').replace('\\*', '*')
    cards.append((head, {
        'question': f'[{head}] 질문에 답하시오 (핵심어 {len(kws) if len(kws) <= 3 else -(-len(kws) * 3 // 5)}개 이상 들어가면 정답)\nQ. {qs[i].replace(chr(92) + "*", "*")}',
        'answer': [plain],
        'keywords': kws,
        # 긴 문장은 핵심어 일부만 맞아도 정답: 3개 이하는 전부, 4개 이상은 60%(올림)
        'minKeywords': len(kws) if len(kws) <= 3 else -(-len(kws) * 3 // 5),
        'explanation': f'핵심어: {", ".join(kws)}\n\n모범 답: {plain}\n\n— 개념 시트 —\n{sheet}',
    }))


def cards_of(src, mode):
    txt = open(os.path.join(ROOT, src), encoding='utf-8').read()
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
            # 답안·질문 수가 다르면 힌트를 붙이지 않는다
            hint = f'Q. {qs[i]}\n\n'.replace('\\*', '*') if len(qs) == len(ans) else '\n'
            if mode == 'all' and kws:
                blank = line
                for n, k in enumerate(kws):
                    blank = blank.replace('**' + k + '**', f'（{CIRC[n]}）', 1)
                for n, k in enumerate(kws):
                    blank = hide_repeats(blank, k, f'（{CIRC[n]}）')
                ks = [k.replace('\\*', '*') for k in kws]
                full = re.sub(r'\*\*(.+?)\*\*', lambda x: '「' + x.group(1) + '」', line).replace('\\*', '*')
                alts = [sep.join(ks) for sep in (', ', ',', ' ', '')]
                cards.append((head, {
                    'question': f'[{head}] ' + (f'빈칸 {len(ks)}개를 순서대로 쓰시오 (쉼표로 구분)' if len(ks) > 1 else '빈칸에 들어갈 말은?') + f'\n{hint}{blank.replace(chr(92) + "*", "*")}',
                    'answer': list(dict.fromkeys(alts + [a.replace(' ', '') for a in alts])),
                    'keywords': ks,
                    'explanation': f'정답: {", ".join(ks)}\n\n완성 문장: {full}\n\n— 개념 시트 —\n{sheet}',
                }))
                pure(cards, head, qs, ans, i, line, sheet)
                continue
            for k in kws:
                k1 = k.replace('\\*', '*')
                blank = line.replace('**' + k + '**', '（　）', 1).replace('**', '').replace('\\*', '*')
                blank = hide_repeats(blank, k1, '（　）')
                full = re.sub(r'\*\*(.+?)\*\*', lambda x: '「' + x.group(1) + '」' if x.group(1) == k else x.group(1), line).replace('\\*', '*')
                cards.append((head, {
                    'question': f'[{head}] 빈칸에 들어갈 말은?\n{hint}{blank}',
                    'answer': list(dict.fromkeys([k1, k1.replace(' ', '')])),
                    'keywords': [k1],
                    'explanation': f'정답: {k1}\n\n완성 문장: {full}\n\n— 개념 시트 —\n{sheet}',
                }))
            pure(cards, head, qs, ans, i, line, sheet)
    return cards


def build(src, sub, subject, mode):
    cards = cards_of(src, mode)
    d = os.path.join(DECKS, sub)
    os.makedirs(d, exist_ok=True)
    for old in glob.glob(f'{d}/*.json'):  # 정련 전용 폴더라 통째로 다시 만든다
        os.remove(old)
    out = []
    for n, j in enumerate(range(0, len(cards), PER), 1):
        chunk = cards[j:j + PER]
        heads = list(dict.fromkeys(short(h) for h, _ in chunk))
        deck = {'deckId': f'{sub}-{n:02d}', 'subject': subject,
                'title': f'{n:02d}. ' + ' · '.join(heads),
                'questions': [dict(id=i + 1, **c) for i, (_, c) in enumerate(chunk)]}
        p = f'{d}/set-{n:02d}.json'
        json.dump(deck, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        out.append(f'{sub}/set-{n:02d}.json')
    print(f'{subject}: {len(cards)}문항 → {len(out)}세트')
    return out


idx = os.path.join(DECKS, 'index.json')
ix = json.load(open(idx, encoding='utf-8'))
for line in open(os.path.join(ROOT, 'tools/decks.tsv'), encoding='utf-8'):
    if not line.strip() or line.startswith('#'):
        continue
    src, sub, subject, mode = [x.strip() for x in line.split('|')]
    new = build(src, sub, subject, mode)
    ix['decks'] = [x for x in ix['decks'] if not str(x).startswith(sub + '/')] + new
json.dump(ix, open(idx, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
