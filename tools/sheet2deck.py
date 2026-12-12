# 개념 시트(.md) → 퀴즈 앱 "정련" 덱(.json). tools/decks.tsv에 적힌 모든 과목을 한 번에 다시 만든다.
# 사용: python3 tools/sheet2deck.py
# 시트 형식: "## 번호. 제목" / "**답안**" 아래 번호 문장(**굵게** = 빈칸) / "**질문 사슬**" 아래 번호 질문(답안과 1:1)
# 덱: 한 세트 10문항, 제목 = 세트가 다루는 시트 주제. 과목마다 앱 폴더를 따로 쓴다(족보 덱과 섞지 않음).
import glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECKS = os.path.expanduser('~/quiz_system_project/pharmacy/decks')
PER = 10
CIRC = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳'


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


def unesc(t):
    return t.replace('\\*', '*')


def _n(t):
    return re.sub(r'[\s·]', '', t).casefold()


def given(k, q, plain):
    # 질문에 이미 나온 핵심어는 답에서 요구하지 않는다 (대소문자·공백 무시).
    if _n(k) in _n(q) or _n(re.sub(r'\s*\([^()]*\)', '', k)) in _n(q):  # 내인성(안) ← 질문 "내인성"
        return True
    # 답 문장의 주어(첫 "~은/는/이/가 ")인 핵심어는 질문에 제시됐으면 빼도 된다.
    # 영문·숫자 낱말이 있으면 그것만(M2 수용체 → M2, Na⁺ 3개 → 둘 다), 없으면 낱말 전부가 질문에 있어야 한다.
    m = re.match(r'(.*?)(?:은|는|이|가)\s', plain)
    if not m or not m.group(1).endswith(k):
        return False
    ws = [w for w in re.split(r'[\s·/]+', k) if w]
    ws = [w for w in ws if re.search(r'[A-Za-z0-9]', w)] or ws  # 숫자(3개)도 답이라 질문에 있어야 함
    qc = q.casefold()
    return all(re.search(r'(?<![a-z0-9])' + re.escape(w.casefold()) + r'(?![a-z0-9])', qc) if re.search(r'[A-Za-z]', w)
               else w in q for w in ws)


def need_of(n):
    # 순수 질문: 핵심어 3개 이하는 전부, 4개 이상은 60%(올림)
    return n if n <= 3 else -(-n * 3 // 5)


def cards_of(src):
    # 순서 고정 (method/퀴즈_변환.md): 주제(## 시트) 하나마다
    #   ① 빈칸 문항 전부(답안 문장 하나 = 한 문항, 그 문장의 빈칸만 합침) → ② 순수 질문 전부 → ③ 전체 서술 1문항.
    # 모든 문항 해설 끝에 그 주제의 개념 시트 전체. 덱 첫 문항(세트 01의 1번) 해설에는 시트 파일 전체.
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
        paired = len(qs) == len(ans)  # 답안·질문 수가 다르면 힌트·순수 질문을 뺀다
        sheet = unesc(s.split('\n', 1)[1].strip().replace('**', ''))
        blanks, pures, allk = [], [], []
        for i, line in enumerate(ans):
            kws = re.findall(r'\*\*((?:\\\*|.)+?)\*\*', line)  # σ→σ\* 처럼 이스케이프된 * 포함
            if not kws:
                continue
            ks = [unesc(k) for k in kws]
            allk += ks
            plain = unesc(line.replace('**', ''))
            hint = f'Q. {unesc(qs[i])}\n\n' if paired else '\n'
            # ① 빈칸: 그 문장의 굵은 키워드를 ①②… 로. 같은 답이 또 나오면 같은 번호로 가린다.
            blank = line
            for n, k in enumerate(kws):
                blank = blank.replace('**' + k + '**', f'（{CIRC[n]}）', 1)
            for n, k in enumerate(kws):
                blank = hide_repeats(blank, k, f'（{CIRC[n]}）')
                # 여러 낱말 답("Ca²⁺와 함께 PKC를 활성화") 속 영문 용어가 문장에 또 나오면 그것도 같은 번호로 (예: "…, PKC가 표적…").
                if ' ' in k:
                    for t in re.findall(r'[A-Za-z][A-Za-z0-9₀-₉⁰-⁹⁺⁻αβγδ]+', k):
                        blank = hide_repeats(blank, t, f'（{CIRC[n]}）')
            # 빈칸 바로 뒤 괄호(풀이·원어, 예: "（①）(포스포리페이스 C)")도 답이 보이므로 같은 빈칸 안에 넣는다.
            blank = re.sub(r'(（[' + CIRC + r']）)\s*\((?:[^()]|\([^()]*\))*\)', r'\1', blank)
            full = unesc(re.sub(r'\*\*(.+?)\*\*', lambda x: '「' + x.group(1) + '」', line))
            alts = [sep.join(ks) for sep in (', ', ',', ' ', '')]
            blanks.append((head, {
                'question': f'[{head}] ' + (f'빈칸 {len(ks)}개를 순서대로 쓰시오 (쉼표로 구분)' if len(ks) > 1 else '빈칸에 들어갈 말은?') + f'\n{hint}{unesc(blank)}',
                'answer': list(dict.fromkeys(alts + [a.replace(' ', '') for a in alts])),
                'keywords': ks,
                'explanation': f'정답: {", ".join(ks)}\n\n완성 문장: {full}\n\n— 개념 시트 —\n{sheet}',
            }))
            # ② 순수 질문: 같은 번호 질문 사슬을 빈칸 없이
            if paired:
                # 질문에 이미 나온 핵심어는 답에서 요구하지 않는다
                ks = [k for k in ks if not given(k, unesc(qs[i]), plain)] or ks
                need = need_of(len(ks))
                pures.append((head, {
                    'question': f'[{head}] 질문에 답하시오 (핵심어 ' + ('1개' if len(ks) == 1 else f'{len(ks)}개 모두' if need == len(ks) else f'{len(ks)}개 중 {need}개 이상') + f' 들어가면 정답)\nQ. {unesc(qs[i])}',
                    'answer': [plain],
                    'keywords': ks,
                    'minKeywords': need,
                    'explanation': f'핵심어: {", ".join(ks)}\n\n모범 답: {plain}\n\n— 개념 시트 —\n{sheet}',
                }))
        cards += blanks + pures
        # ③ 전체 서술: 주제 전체를 처음부터 순서대로, 키워드 전부
        allk = list(dict.fromkeys(allk))
        if len(blanks) >= 2:
            whole = '\n'.join(f'{n + 1}. ' + unesc(l.replace('**', '')) for n, l in enumerate(ans))
            cards.append((head, {
                'question': f'[{head}] 전체 서술: 이 주제를 처음부터 순서대로 서술하시오 (핵심어 {len(allk)}개 모두 들어가야 정답)',
                'answer': [whole],
                'keywords': allk,
                'explanation': f'핵심어: {", ".join(allk)}\n\n모범 답:\n{whole}\n\n— 개념 시트 —\n{sheet}',
            }))
    if cards:  # 덱 첫 문항 해설 = 개념 시트 파일 전체
        c = cards[0][1]
        c['explanation'] = c['explanation'].split('\n\n— 개념 시트 —')[0] + '\n\n— 개념 시트 전체 —\n' + unesc(txt.replace('**', ''))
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
