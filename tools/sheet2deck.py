# 개념 시트(.md) → 퀴즈 앱 "정련" 덱(.json). tools/decks.tsv에 적힌 모든 과목을 한 번에 다시 만든다.
# 사용: python3 tools/sheet2deck.py
# 시트 형식: "## 번호. 제목" / "**답안**" 아래 번호 문장(**굵게** = 빈칸) / "**질문 사슬**" 아래 번호 질문(답안과 1:1)
# 덱: 한 세트 10문항, 제목 = 세트가 다루는 시트 주제. 과목마다 앱 폴더를 따로 쓴다(족보 덱과 섞지 않음).
import glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECKS = os.path.expanduser('~/quiz_system_project/pharmacy/decks')
PER = 10
CIRC = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑㉒㉓㉔㉕㉖㉗㉘㉙㉚㉛㉜㉝㉞㉟'


def short(head):
    # "3. 전자 전이 4종 (17강) ✅" → "전자 전이 4종"
    h = re.sub(r'^\d+\.\s*', '', head)
    h = re.sub(r'[✅🅱⭐]', '', h).strip()
    return re.sub(r'\s*\([^)]*\)$', '', h).strip()


def hide_repeats(text, kw, mark):
    # 굵게 표시 안 된 곳에 같은 답이 또 나오면 그것도 같은 번호 빈칸으로. 숫자만·한 글자 답은 다른 단어 속에 섞일 수 있어 제외.
    if len(kw) < 2 or kw.isdigit():
        return text
    return re.sub(r'(?<![A-Za-z0-9])' + re.escape(kw) + r'(?![A-Za-z0-9])', mark, text)


def unesc(t):
    return t.replace('\\*', '*')


def need_of(n):
    # 순수 질문: 핵심어 3개 이하는 전부, 4개 이상은 60%(올림)
    return n if n <= 3 else -(-n * 3 // 5)


def cards_of(src):
    # 시트(주제) 하나 = ① 빈칸 1문항(답안 전체, 키워드 전부 빈칸) → ② 답안 문장마다 순수 질문 → ③ 전체 서술 1문항.
    # 채점은 앱이 keywords 포함 여부로 한다(순서·조사 무관). 빈칸·전체 서술은 전부, 순수 질문은 minKeywords.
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
        sheet = unesc(s.split('\n', 1)[1].strip().replace('**', ''))
        kws = list(dict.fromkeys(k for line in ans for k in re.findall(r'\*\*(.+?)\*\*', line)))
        if not kws:
            continue
        marks = {k: f'（{CIRC[i]}）' if i < len(CIRC) else f'（{i + 1}）' for i, k in enumerate(kws)}
        full = '\n'.join(f'{n + 1}. ' + unesc(line.replace('**', '')) for n, line in enumerate(ans))
        ks = [unesc(k) for k in kws]
        # ① 빈칸 1문항
        blank = '\n'.join(f'{n + 1}. ' + re.sub(r'\*\*(.+?)\*\*', lambda x: marks[x.group(1)], line) for n, line in enumerate(ans))
        for k in kws:
            blank = hide_repeats(blank, k, marks[k])
        cards.append((head, {
            'question': f'[{head}] 빈칸 {len(ks)}개를 모두 쓰시오 (순서 상관없이, 키워드가 모두 들어가면 정답)\n\n{unesc(blank)}',
            'answer': [', '.join(ks)],
            'keywords': ks,
            'explanation': f'정답: ' + ', '.join(f'{marks[k]}{unesc(k)}' for k in kws) + f'\n\n— 개념 시트 —\n{sheet}',
        }))
        # ② 순수 질문 (답안·질문 수가 같을 때만)
        if len(qs) == len(ans):
            for i, line in enumerate(ans):
                lk = [unesc(k) for k in dict.fromkeys(re.findall(r'\*\*(.+?)\*\*', line))]
                if not lk:
                    continue
                need = need_of(len(lk))
                plain = unesc(line.replace('**', ''))
                cards.append((head, {
                    'question': f'[{head}] 질문에 답하시오 (핵심어 ' + (f'{len(lk)}개 모두' if need == len(lk) else f'{len(lk)}개 중 {need}개 이상') + f' 들어가면 정답)\nQ. {unesc(qs[i])}',
                    'answer': [plain],
                    'keywords': lk,
                    'minKeywords': need,
                    'explanation': f'핵심어: {", ".join(lk)}\n\n모범 답: {plain}\n\n— 개념 시트 —\n{sheet}',
                }))
        # ③ 전체 서술
        if len(ans) >= 2:
            cards.append((head, {
                'question': f'[{head}] 전체 서술: 이 주제를 처음부터 순서대로 서술하시오 (핵심어 {len(ks)}개 모두 들어가야 정답)',
                'answer': [full],
                'keywords': ks,
                'explanation': f'핵심어: {", ".join(ks)}\n\n모범 답:\n{full}\n\n— 개념 시트 —\n{sheet}',
            }))
    return cards


def build(src, sub, subject, mode):
    cards = cards_of(src)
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
