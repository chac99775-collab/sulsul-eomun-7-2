# -*- coding: utf-8 -*-
"""한국어문회 7급Ⅱ 한자 복습 퀴즈 — 독립 웹페이지(GitHub Pages) 생성기.

`eomun_data.load_entries()`로 8급 50자 + 7급Ⅱ 신습 50자 = 100자를 합친 뒤
  - 전체(100자 · 4회차) / 신습만(50자 · 2회차) 두 모드의 회차(unit)
  - 회차마다 한자 1자당 1문항(100문항) 4지선다 퀴즈
    · 한자 → 훈음 (h) / 훈음 → 한자 (m) / 대표 낱말 빈칸 (w) 세 유형을 고르게 배치
    · 정답 번호(①②③④)는 전체·신습 모드·유형별·회차별 모두 고르게 배치
  - 선지: 같은 음(동음) → 모양 비슷 → 같은 급수·같은 부수 → 같은 급수 → 전체 순으로 뽑고,
    같은 훈음(동훈·동음) 한자는 절대 넣지 않으며, 대표 낱말 빈칸은 다른 글자를 넣었을 때
    같은 독음으로 읽히는 실제 낱말이 되는 선지(예: 國家 ↔ 國歌, 日氣 ↔ 日記)를 자동 제외한다.
`web_src.html` 템플릿에 데이터를 심어 `web_eomun_7_2/index.html` 한 파일로 내보낸다.

실행:  python3 web_eomun_7_2/build_web.py
"""
import glob
import json
import os
import random
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import eomun_data  # noqa: E402

# ---------------------------------------------------------------- 앱 설정 (7급Ⅱ)
APP_GRADE = "7급Ⅱ"
GRADE_ORDER = ["8급", "7급Ⅱ"]
NEW_GRADE = "7급Ⅱ"
STATE_KEY = "sulsul_eomun_7_2_v1"
PAGE_TITLE = "한국어문회 7급Ⅱ 한자 · 복습 퀴즈"
APP_TITLE_HTML = "7급Ⅱ 한자<br><em>복습 퀴즈</em>"
NOTICE = "※ 본 학습 자료는 한국어문회 공식 교재가 아닌 자체 제작 자료입니다."

# 모드 설정 (홈 상단 탭)
MODE_ALL = {
    "label": "전체(100자)", "sub": "8급+7급Ⅱ · 4회차",
    "heroSub": "8급 50 + 7급Ⅱ 신습 50 · 4회차로 완주",
    "eyebrow": "한국어문회 · 7급Ⅱ 누적 100자",
}
MODE_NEW = {
    "label": "신습만(50자)", "sub": "7급Ⅱ 신습 · 2회차",
    "heroSub": "7급Ⅱ 신습 50자 · 2회차로 완주",
    "eyebrow": "한국어문회 · 7급Ⅱ 신습 50자",
}

# 홈 하단 2단 링크 주소 (크몽은 한글 깨짐 방지를 위해 퍼센트 인코딩 주소를 그대로 둔다)
BLOG_URL = "https://blog.naver.com/narcoticsh"
BLOG_LABEL = "📖 PDF 학습 자료실"
VIDEO_URL = "https://www.youtube.com/@sulsul_hanja"
VIDEO_LABEL = "▶ 영상 보기"
KMONG_URL = "https://kmong.com/@%EC%88%A0%EC%88%A0%ED%92%80%EB%A6%AC%EB%8A%94%ED%95%9C%EC%9E%90"
KMONG_LABEL = "🛒 PDF 교재 구매"

UNIT_SIZE = 25          # 50자 급수는 25자씩 2회차로 나눈다
TYPE_CYCLE = ("h", "m", "w")   # 한자→훈음 / 훈음→한자 / 대표 낱말 빈칸
SEED = "sulsul-eomun-7-2-20261228"

_TYPE_NAMES = {"h": "한자→훈음", "m": "훈음→한자", "w": "대표 낱말 빈칸"}


# ---------------------------------------------------------------- 낱말 사전
# 대표 낱말 빈칸의 복수 정답(같은 독음으로 읽히는 다른 실제 낱말)을 걸러내기 위한 작업장 전체
# 한자어 목록. eomun 교재 데이터(1~8급)·대한검정회 자료·사자성어 등에서 한자어만 모은다.
_WORD_LEXICON = None
_CJK_WORD = re.compile(r"^[\u4e00-\u9fff]{2,4}$")


def load_word_lexicon():
    global _WORD_LEXICON
    if _WORD_LEXICON is not None:
        return _WORD_LEXICON
    lex = set()
    pats = [
        "work/eomun*_build/*.py", "work/eomun*_build/*.json", "work/eomun*_build/**/*.json",
        "work/hanja_j2_j1_data/*.json", "work/hanja_review_book/*.json", "work/hanja_build/*.json",
        "work/sajaseongeo_1000/*.json", "work/confusing_hanja/*.json",
    ]
    for pat in pats:
        for fp in glob.glob(os.path.join(ROOT, pat), recursive=True):
            try:
                txt = open(fp, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            for m in re.finditer(r'["\'\(\[]([\u4e00-\u9fff]{2,4})["\'\)\],]', txt):
                lex.add(m.group(1))
            if fp.endswith(".json"):
                try:
                    obj = json.loads(txt)
                except ValueError:
                    continue

                def walk(o):
                    if isinstance(o, str):
                        if _CJK_WORD.match(o):
                            lex.add(o)
                    elif isinstance(o, dict):
                        for v in o.values():
                            walk(v)
                    elif isinstance(o, list):
                        for v in o:
                            walk(v)

                walk(obj)
    _WORD_LEXICON = lex
    return lex


def _similar_map():
    """모양이 비슷한 한자(대한검정회 4급 앱과 같은 공용 사전). 없으면 빈 사전으로 동작."""
    try:
        p = os.path.join(ROOT, "hanja_review_book")
        if p not in sys.path:
            sys.path.insert(0, p)
        import data as book_data  # noqa: E402
        return book_data.SIMILAR_MAP
    except Exception:
        return {}


# ---------------------------------------------------------------- 회차
def build_units(entries):
    units = []
    for g in GRADE_ORDER:
        lst = [e for e in entries if e["g"] == g]
        chunks = [lst[i:i + UNIT_SIZE] for i in range(0, len(lst), UNIT_SIZE)]
        for k, chunk in enumerate(chunks, 1):
            units.append({
                "id": "%s-r%d" % (eomun_data.GRADE_SLUG[g], k),
                "g": g, "slug": eomun_data.GRADE_SLUG[g], "k": k, "rounds": len(chunks),
                "label": "%s %d회차" % (g, k),
                "sub": "%d~%d번 · %d자" % (chunk[0]["n"], chunk[-1]["n"], len(chunk)),
                "keys": [e["id"] for e in chunk],
            })
    return units


# ---------------------------------------------------------------- 퀴즈
def _shuffled(rng, seq):
    out = list(seq)
    rng.shuffle(out)
    return out


def build_questions(entries, units, new_units):
    by_id = {e["id"]: e for e in entries}
    unit_of = {}
    for u in units:
        for k in u["keys"]:
            unit_of[k] = u["id"]

    # 데이터 전체 낱말(150자 × 2개) — 대표 낱말 빈칸의 복수 정답 검사용
    all_words = {}
    for e in entries:
        for h, r in e["w"]:
            all_words.setdefault(h, r)
    lexicon = load_word_lexicon()

    eum_groups = defaultdict(list)
    grade_groups = defaultdict(list)
    grade_bu_groups = defaultdict(list)
    for e in entries:
        eum_groups[e["eum"]].append(e)
        grade_groups[e["g"]].append(e)
        grade_bu_groups[(e["g"], e["bu"])].append(e)

    similar_map = _similar_map()

    def make_question(e, k, rng):
        """한자 1자에 대한 4지선다 문항 하나(선지 순서·정답 번호 제외)."""
        blank = None
        syl = None
        if k == "w":
            # 대상 한자가 한 번만 들어 있는 대표 낱말에서 빈칸을 만든다.
            # (예: 日의 日曜日은 日이 두 번 → 한 번만 들어 있는 每日 선택)
            choices = [w for w in e["w"] if w[0].count(e["c"]) == 1]
            assert choices, (e["id"], e["w"])
            w_hanja, w_reading = _shuffled(rng, choices)[0]
            pos = w_hanja.index(e["c"])
            syl = w_reading[pos]
            blank = {
                "h": w_hanja[:pos] + "□" + w_hanja[pos + 1:],
                "r": w_reading,
                "f": w_hanja,
            }
            assert len(blank["h"]) == len(w_hanja) and blank["h"].count("□") == 1

        def valid(d):
            if d["id"] == e["id"]:
                return False
            if d["hf"] == e["hf"]:          # 같은 훈음 = 또 하나의 정답 → 절대 제외
                return False
            if k == "h" and d["hun"] == e["hun"]:   # 같은 훈(동훈)도 제외
                return False
            if k == "m" and d["hun"] == e["hun"]:   # 훈음→한자도 같은 훈(동훈)은 제외
                return False
            if k == "w":
                if d["c"] in blank["f"]:    # 낱말 안의 다른 글자(예: 場을 빼고 場을 또 넣기) 제외
                    return False
                wrong_word = blank["h"].replace("□", d["c"], 1)
                if d["eum"] == syl:
                    # 같은 독음으로 바꿔 넣어도 실제 낱말이 되면 복수 정답 → 제외
                    # (예: 國家 ↔ 國歌, 日氣 ↔ 日記, 食物 ↔ 植物, 門人 ↔ 文人)
                    if wrong_word in all_words or wrong_word in lexicon:
                        return False
            return True

        # 그럴듯한 선지 우선순위: 같은 음 → (한자 고르기) 모양 비슷 → 같은 급수·같은 부수
        #                          → 같은 급수 → 다른 급수(누적 풀)
        tiers = []
        tiers.append(_shuffled(rng, eum_groups[e["eum"]]))
        if k in ("m", "w"):
            sim_chars = similar_map.get(e["c"], set())
            sim = [x for x in entries if x["c"] in sim_chars]
            tiers.append(_shuffled(rng, sim))
        tiers.append(_shuffled(rng, grade_bu_groups[(e["g"], e["bu"])]))
        tiers.append(_shuffled(rng, grade_groups[e["g"]]))
        tiers.append(_shuffled(rng, entries))

        picked = []
        picked_ids = set()
        for tier in tiers:
            for d in tier:
                if len(picked) >= 3:
                    break
                if d["id"] in picked_ids or not valid(d):
                    continue
                picked.append(d)
                picked_ids.add(d["id"])
            if len(picked) >= 3:
                break
        assert len(picked) == 3, (e["id"], k)

        if k == "h":   # 한자 → 훈음: 선지는 훈음 문자열
            correct_text = e["hf"]
            distractor_texts = [d["hf"] for d in picked]
        else:          # 훈음 → 한자 / 대표 낱말 빈칸: 선지는 한자 글자
            correct_text = e["c"]
            distractor_texts = [d["c"] for d in picked]

        opts = distractor_texts + [correct_text]
        assert len(set(opts)) == 4, (e["id"], opts)

        q = {"k": k, "c": e["id"], "o": opts, "correct_text": correct_text}
        if blank is not None:
            q["wd"] = blank["h"]
            q["wr"] = blank["r"]
            q["wf"] = blank["f"]
        return q

    questions = []
    for idx, e in enumerate(entries):
        k = TYPE_CYCLE[idx % 3]
        rng = random.Random("%s|%s" % (SEED, e["id"]))
        q = make_question(e, k, rng)
        q["u"] = unit_of[e["id"]]
        q["i"] = idx  # 누적 순서
        questions.append(q)

    # ---- 정답 번호(①②③④) 고르게 배치 ---------------------------------
    # 전체(100)·신습 모드(50)·유형별·회차별 모두 번호별 개수가 1 이하로만 차이 나게 결정적으로 배치한다.
    _assign_answer_indexes(questions, set(new_units))

    # ---- 문항을 회차별로 묶는다 (정답 번호 순서에 맞춰 선지 재배열) ----
    q_by_unit = defaultdict(list)
    for q in questions:
        q_by_unit[q["u"]].append(q)
    unit_q = {}
    for u in units:
        out = []
        for q in q_by_unit[u["id"]]:
            opts = [o for o in q["o"] if o != q["correct_text"]]
            assert len(opts) == 3
            final = opts[: q["a"]] + [q["correct_text"]] + opts[q["a"]:]
            assert len(final) == 4 and final[q["a"]] == q["correct_text"]
            item = {"k": q["k"], "c": q["c"], "o": final, "a": q["a"]}
            if "wd" in q:
                item["wd"], item["wr"], item["wf"] = q["wd"], q["wr"], q["wf"]
            out.append(item)
        unit_q[u["id"]] = out

    return questions, unit_q


def _assign_answer_indexes(questions, new_units):
    """전체·신습 모드·유형·회차 차원에서 정답 번호가 1 이하 차이로 고르게 퍼지게 한다."""
    n = len(questions)
    dims = {}

    def add_dim(name, idxs):
        idxs = list(idxs)
        if idxs:
            dims[name] = idxs

    add_dim("total", range(n))
    add_dim("new", [i for i, q in enumerate(questions) if q["u"] in new_units])
    by_type = defaultdict(list)
    by_unit = defaultdict(list)
    for i, q in enumerate(questions):
        by_type[q["k"]].append(i)
        by_unit[q["u"]].append(i)
    for t in TYPE_CYCLE:
        add_dim("type:" + t, by_type[t])
    for u in sorted(by_unit):
        add_dim("unit:" + u, by_unit[u])

    dim_sizes = {k: len(v) for k, v in dims.items()}
    dims_of = []
    for i, q in enumerate(questions):
        ds = ["total", "type:" + q["k"], "unit:" + q["u"]]
        if q["u"] in new_units:
            ds.append("new")
        dims_of.append(frozenset(ds))

    def total_penalty(cd):
        return sum((c - dim_sizes[d] / 4.0) ** 2 for d in dims for c in cd[d])

    def init_greedy(rng):
        a = [0] * n
        cd = {d: [0, 0, 0, 0] for d in dims}
        order = list(range(n))
        rng.shuffle(order)
        for i in order:
            ds = dims_of[i]
            best_p, best_key = 0, None
            for x in range(4):
                delta = 0.0
                for d in ds:
                    c = cd[d][x]
                    t = dim_sizes[d] / 4.0
                    delta += (c + 1 - t) ** 2 - (c - t) ** 2
                key = (delta, sum(cd[d][x] for d in ds), x)
                if best_key is None or key < best_key:
                    best_p, best_key = x, key
            a[i] = best_p
            for d in ds:
                cd[d][best_p] += 1
        return a, cd

    rng = random.Random(SEED + "|answer-balance")
    best = None
    for _attempt in range(40):
        a, cd = init_greedy(rng)
        sc = total_penalty(cd)
        improved = True
        while improved and sc > 1e-9:
            improved = False
            for i in range(n):
                di = dims_of[i]
                for j in range(i + 1, n):
                    ai, aj = a[i], a[j]
                    if ai == aj:
                        continue
                    dj = dims_of[j]
                    common = di & dj
                    delta = 0.0
                    for d in (di | dj) - common:
                        c = cd[d]
                        t = dim_sizes[d] / 4.0
                        if d in di:   # i: ai → aj
                            delta += (c[ai] - 1 - t) ** 2 - (c[ai] - t) ** 2
                            delta += (c[aj] + 1 - t) ** 2 - (c[aj] - t) ** 2
                        else:         # j: aj → ai
                            delta += (c[aj] - 1 - t) ** 2 - (c[aj] - t) ** 2
                            delta += (c[ai] + 1 - t) ** 2 - (c[ai] - t) ** 2
                    if delta < -1e-9:
                        a[i], a[j] = aj, ai
                        for d in di:
                            cd[d][ai] -= 1
                            cd[d][aj] += 1
                        for d in dj:
                            cd[d][aj] -= 1
                            cd[d][ai] += 1
                        sc += delta
                        improved = True
                        break
                if improved:
                    break
        if best is None or sc < best[0]:
            best = (sc, a[:], {k: v[:] for k, v in cd.items()})
        if sc <= 1e-9:
            break

    sc, a, cd = best
    for name, idxs in dims.items():
        c = cd[name]
        assert max(c) - min(c) <= 1, (name, c, sc)
    for q, p in zip(questions, a):
        q["a"] = p


# ---------------------------------------------------------------- 데이터 묶음
def build_data():
    entries, grade_counts = eomun_data.load_entries(GRADE_ORDER)
    units = build_units(entries)
    new_unit_ids = [u["id"] for u in units if u["g"] == NEW_GRADE]
    all_unit_ids = [u["id"] for u in units]
    questions, unit_q = build_questions(entries, units, new_unit_ids)

    by_id = {e["id"]: e for e in entries}
    ent_out = {}
    for e in entries:
        ent_out[e["id"]] = {
            "c": e["c"], "g": e["g"], "n": e["n"], "hf": e["hf"], "hun": e["hun"], "eum": e["eum"],
            "w": e["w"], "wm": e["wm"], "bu": e["bu"], "bh": e["bh"], "st": e["st"], "tip": e["tip"],
        }

    units_out = []
    for u in units:
        units_out.append({
            "id": u["id"], "g": u["g"], "slug": u["slug"], "k": u["k"], "rounds": u["rounds"],
            "label": u["label"], "sub": u["sub"], "keys": u["keys"], "q": unit_q[u["id"]],
        })

    grades_out = []
    for g in GRADE_ORDER:
        gu = [u for u in units if u["g"] == g]
        grades_out.append({
            "g": g, "slug": eomun_data.GRADE_SLUG[g], "n": grade_counts[g],
            "rounds": len(gu), "from": by_id[gu[0]["keys"][0]]["n"], "to": by_id[gu[-1]["keys"][-1]]["n"],
            "unit_ids": [u["id"] for u in gu],
        })

    total_chars = len(entries)
    new_chars = sum(1 for e in entries if e["g"] == NEW_GRADE)

    data = {
        "app": {
            "grade": APP_GRADE, "pageTitle": PAGE_TITLE, "stateKey": STATE_KEY, "notice": NOTICE,
        },
        "grades": grades_out,
        "order": [e["id"] for e in entries],
        "entries": ent_out,
        "units": units_out,
        "modes": {
            "all": dict(MODE_ALL, key="all", countLabel="%d자" % total_chars, chars=total_chars, q=total_chars,
                        unitIds=all_unit_ids, rounds=len(all_unit_ids), grade=None),
            "new": dict(MODE_NEW, key="new", countLabel="%d자" % new_chars, chars=new_chars, q=new_chars,
                        unitIds=new_unit_ids, rounds=len(new_unit_ids), grade=NEW_GRADE),
        },
    }
    return data, questions


# ---------------------------------------------------------------- 검증
def verify(data, questions):
    entries = data["entries"]
    order = data["order"]
    units = data["units"]
    lexicon = load_word_lexicon()
    report = {}

    # 1) 급수별 자수 / 전체 자수
    counts = {g["g"]: g["n"] for g in data["grades"]}
    expected = {g: eomun_data.GRADE_EXPECTED[g] for g in GRADE_ORDER}
    assert counts == expected, (counts, expected)
    total = sum(counts.values())
    assert total == len(entries) == len(order) == len(questions), (total, len(entries))
    assert len(set(order)) == total and set(order) == set(entries)
    assert all(e["c"] and e["hf"] and e["hun"] and e["eum"] and e["w"] and e["wm"] and e["bu"] and e["bh"] and e["st"] > 0
               for e in entries.values())
    assert len({e["c"] for e in entries.values()}) == total, "한자 중복"
    assert len({e["hf"] for e in entries.values()}) == total, "훈음 중복"
    report["grade_counts"] = counts
    report["total"] = total

    # 2) 회차: 모든 한자를 한 번씩, 빠짐·중복 없이 (50자 급수 = 25자씩 2회차)
    seen = []
    for u in units:
        for k in u["keys"]:
            seen.append(k)
        assert len(u["q"]) == len(u["keys"]), (u["id"], len(u["q"]), len(u["keys"]))
        assert len(u["keys"]) == UNIT_SIZE, (u["id"], len(u["keys"]))
        # 회차 안 번호 범위
        ns = [entries[k]["n"] for k in u["keys"]]
        assert ns[0] == (u["k"] - 1) * UNIT_SIZE + 1 and ns[-1] == u["k"] * UNIT_SIZE, (u["id"], ns)
    assert sorted(seen) == sorted(order) and len(seen) == total, "회차 누락/중복"
    assert len(units) == total // UNIT_SIZE, len(units)
    report["units"] = [(u["id"], u["g"], u["label"], u["sub"], len(u["keys"])) for u in units]

    # 3) 문항: 한자 1자당 1문항, 중복/누락 없음
    all_words = {}
    for e in entries.values():
        for h, r in e["w"]:
            all_words.setdefault(h, r)
    by_char = {e["c"]: (cid, e) for cid, e in entries.items()}
    by_hf = {e["hf"]: (cid, e) for cid, e in entries.items()}
    qs = []
    for u in units:
        for q in u["q"]:
            qs.append((u["id"], q))
    assert len(qs) == total
    assert len({q["c"] for _, q in qs}) == total and {q["c"] for _, q in qs} == set(entries)
    report["questions"] = len(qs)

    type_counts = {"h": 0, "m": 0, "w": 0}
    idx_counts = [0, 0, 0, 0]
    new_idx_counts = [0, 0, 0, 0]
    type_idx = {"h": [0, 0, 0, 0], "m": [0, 0, 0, 0], "w": [0, 0, 0, 0]}
    unit_idx = {}
    new_type = {"h": 0, "m": 0, "w": 0}
    problems = []
    new_units = set(data["modes"]["new"]["unitIds"])
    new_unit_set = {u["id"] for u in units if u["g"] == NEW_GRADE}
    assert new_units == new_unit_set, (new_units, new_unit_set)

    for uid, q in qs:
        cid = q["c"]
        e = entries[cid]
        k = q["k"]
        opts = q["o"]
        a = q["a"]
        type_counts[k] += 1
        idx_counts[a] += 1
        type_idx[k][a] += 1
        unit_idx.setdefault(uid, [0, 0, 0, 0])[a] += 1
        if uid in new_unit_set:
            new_idx_counts[a] += 1
            new_type[k] += 1
        if not (len(opts) == 4 and len(set(opts)) == 4 and 0 <= a <= 3):
            problems.append(("options", uid, cid, opts, a))
            continue
        if opts[a] != (e["hf"] if k == "h" else e["c"]):
            problems.append(("answer", uid, cid, k, opts[a]))
            continue

        # 복수 정답 검증: 나머지 선지 중에서도 정답이 되는 것이 하나라도 있으면 탈락
        extra = 0
        for i, o in enumerate(opts):
            if i == a:
                continue
            if k == "h":
                if o == e["hf"]:
                    extra += 1
                if o in by_hf and by_hf[o][1]["hun"] == e["hun"]:
                    problems.append(("same-hun-distractor", uid, cid, o))
            elif k == "m":
                if o in by_char:
                    de = by_char[o][1]
                    if de["hf"] == e["hf"]:
                        extra += 1
                    if de["hun"] == e["hun"]:
                        problems.append(("same-hun-distractor", uid, cid, o))
            else:  # w
                if o == e["c"]:
                    extra += 1
                    continue
                if o in by_char:
                    de = by_char[o][1]
                    if de["hf"] == e["hf"]:
                        extra += 1
                    nw = q["wd"].replace("□", o, 1)
                    pos = q["wf"].index(e["c"])
                    syl = q["wr"][pos]
                    if de["eum"] == syl and (nw in all_words or nw in lexicon):
                        extra += 1
        if extra:
            problems.append(("multi-answer", uid, cid, k, opts))
        # 동훈·동음(같은 훈음) 선지 금지
        if k == "h" and opts.count(e["hf"]) != 1:
            problems.append(("same-hun-eum", uid, cid, opts))
        # 대표 낱말 빈칸: 빈칸 위치·독음 확인
        if k == "w":
            if e["c"] not in q["wf"] or len(q["wd"]) != len(q["wf"]):
                problems.append(("word", uid, cid, q.get("wd"), q.get("wf")))
            elif q["wd"].count("□") != 1 or q["wd"].replace("□", e["c"], 1) != q["wf"]:
                problems.append(("word-char", uid, cid, q["wf"]))
            elif q["wf"].count(e["c"]) != 1:
                problems.append(("word-count", uid, cid, q["wf"]))
            elif (q["wf"], q["wr"]) not in [tuple(w) for w in e["w"]]:
                problems.append(("word-pair", uid, cid, q["wf"], q["wr"]))

    assert not problems, problems[:10]

    # 4) 유형 균형: TYPE_CYCLE 배치 그대로 (150자=50/50/50, 100자=34/33/33)
    if total % 3 == 0:
        assert type_counts == {"h": total // 3, "m": total // 3, "w": total // 3}, type_counts
    else:
        assert max(type_counts.values()) - min(type_counts.values()) <= 1, type_counts
    assert max(new_type.values()) - min(new_type.values()) <= 1, new_type

    # 5) 정답 번호 균형: 전체·신습 모드·유형별·회차별 모두 최대-최소 ≤ 1
    assert max(idx_counts) - min(idx_counts) <= 1, idx_counts
    assert max(new_idx_counts) - min(new_idx_counts) <= 1, new_idx_counts
    for t, c in type_idx.items():
        assert max(c) - min(c) <= 1, (t, c)
    for uid, c in unit_idx.items():
        assert max(c) - min(c) <= 1, (uid, c)

    report["type_counts"] = type_counts
    report["new_type_counts"] = new_type
    report["answer_index_counts"] = idx_counts
    report["new_answer_index_counts"] = new_idx_counts
    report["type_answer_index_counts"] = type_idx
    report["unit_answer_index_counts"] = unit_idx
    report["mode_units"] = {k: len(v["unitIds"]) for k, v in data["modes"].items()}
    return report


# ---------------------------------------------------------------- 메인
def main():
    data, questions = build_data()
    report = verify(data, questions)

    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    data_json = data_json.replace("</", "<\\/")

    src_path = os.path.join(HERE, "web_src.html")
    with open(src_path, "r", encoding="utf-8") as f:
        html = f.read()
    for ph in ("__DATA_JSON__", "__BLOG_URL__", "__VIDEO_URL__", "__KMONG_URL__", "__STATE_KEY__",
               "__APP_TITLE_HTML__", "__NOTICE__"):
        assert html.count(ph) == 1, (ph, html.count(ph))
    html = (html.replace("__DATA_JSON__", data_json)
                .replace("__BLOG_URL__", BLOG_URL)
                .replace("__VIDEO_URL__", VIDEO_URL)
                .replace("__KMONG_URL__", KMONG_URL)
                .replace("__STATE_KEY__", STATE_KEY)
                .replace("__APP_TITLE_HTML__", APP_TITLE_HTML)
                .replace("__NOTICE__", NOTICE))

    for ph in ("__DATA_JSON__", "__BLOG_URL__", "__VIDEO_URL__", "__KMONG_URL__", "__STATE_KEY__",
               "__APP_TITLE_HTML__", "__NOTICE__"):
        assert ph not in html, ph

    # 외부 링크/리소스는 홈 하단 2단 링크(블로그·유튜브·크몽)만 허용한다.
    ext = re.findall(r'(?:src|href)\s*=\s*["\']((?:https?:)?//[^"\']*)["\']', html)
    bad = [u for u in ext if u not in (BLOG_URL, VIDEO_URL, KMONG_URL)]
    assert not bad, bad
    urls = re.findall(r'https?://[^\s"\'<>)]+', html)
    assert urls == [BLOG_URL, VIDEO_URL, KMONG_URL], urls
    assert html.count(KMONG_URL) == 1, html.count(KMONG_URL)
    assert html.count(BLOG_URL) == 1, html.count(BLOG_URL)
    assert html.count(VIDEO_URL) == 1, html.count(VIDEO_URL)
    assert BLOG_LABEL in html and VIDEO_LABEL in html and KMONG_LABEL in html
    assert ("href=\"' + BLOG_URL + '\" target=\"_blank\" rel=\"noopener noreferrer\">" + BLOG_LABEL) in html, "블로그 버튼 문구/속성 불일치"
    assert ("href=\"' + VIDEO_URL + '\" target=\"_blank\" rel=\"noopener noreferrer\">" + VIDEO_LABEL) in html, "영상 버튼 문구/속성 불일치"
    assert "id=\"kmong-link\"" in html and ('rel="noopener noreferrer">' + KMONG_LABEL) in html, "크몽 버튼 문구/속성 불일치"
    assert ("const BLOG_URL = '" + BLOG_URL + "';") in html, "BLOG_URL 상수 불일치"
    assert ("const VIDEO_URL = '" + VIDEO_URL + "';") in html, "VIDEO_URL 상수 불일치"
    assert ("const KMONG_URL = '" + KMONG_URL + "';") in html, "KMONG_URL 상수 불일치"
    assert ("const STATE_KEY = '" + STATE_KEY + "';") in html, "STATE_KEY 상수 불일치"
    assert NOTICE in html
    assert "오를 우" not in html, "右 훈음 교정(오른 우) 누락"
    right = next(e for e in data["entries"].values() if e["c"] == "右")
    assert right["hf"] == "오른 우", right["hf"]

    out_path = os.path.join(HERE, "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    # 검수 요약 파일
    lines = []
    lines.append("한국어문회 7급Ⅱ 한자 복습 웹 앱 — 빌드·데이터 무결성 검증")
    lines.append("=" * 62)
    lines.append("[급수별 자수]")
    for g in GRADE_ORDER:
        lines.append("  %-4s %3d자" % (g, report["grade_counts"][g]))
    lines.append("  전체 %d자 (8급 + 7급Ⅱ 신습 누적, 중복 0)" % report["total"])
    lines.append("")
    lines.append("[모드]")
    for k, v in data["modes"].items():
        lines.append("  %s: %s — %d자 / %d회차 / %d문항  [%s]" % (
            k, v["label"], v["chars"], v["rounds"], v["q"], v["heroSub"]))
    lines.append("")
    lines.append("[회차 구성]")
    for u in data["units"]:
        lines.append("  %-7s %-12s %-16s %2d자  문항 %2d" % (u["id"], u["label"], u["sub"], len(u["keys"]), len(u["q"])))
    lines.append("")
    lines.append("[문항 유형] 한자→훈음 %d · 훈음→한자 %d · 대표 낱말 빈칸 %d (전체 %d)" % (
        report["type_counts"]["h"], report["type_counts"]["m"], report["type_counts"]["w"], report["total"]))
    lines.append("  신습만 모드(%d문항): 한자→훈음 %d · 훈음→한자 %d · 대표 낱말 빈칸 %d" % (
        data["modes"]["new"]["q"], report["new_type_counts"]["h"], report["new_type_counts"]["m"], report["new_type_counts"]["w"]))
    lines.append("")
    lines.append("[정답 번호 분포]")
    lines.append("  전체 %d문항: ①%d ②%d ③%d ④%d" % ((report["total"],) + tuple(report["answer_index_counts"])))
    lines.append("  신습만 %d문항: ①%d ②%d ③%d ④%d" % ((data["modes"]["new"]["q"],) + tuple(report["new_answer_index_counts"])))
    for t, name in (("h", "한자→훈음"), ("m", "훈음→한자"), ("w", "대표 낱말 빈칸")):
        lines.append("  %s %d문항: ①%d ②%d ③%d ④%d" % (
            ((name, report["type_counts"][t]) + tuple(report["type_answer_index_counts"][t]))))
    worst = max(max(c) - min(c) for c in report["unit_answer_index_counts"].values())
    lines.append("  회차별(25문항) 번호 개수 최대 차이: %d" % worst)
    lines.append("")
    lines.append("[무결성] 중복/누락 0 · 복수 정답 0 · 같은 훈음(동훈·동음) 선지 0 · 대표 낱말 빈칸 같은 독음 복수 정답 0")
    lines.append("  7급Ⅱ 32번 右 = '오른 우' 확인 · '오를 우' 0건")
    lines.append("")
    lines.append("[홈 하단 2단 링크 · 표준 레이아웃]")
    lines.append("  윗줄   %s  → %s" % (BLOG_LABEL, BLOG_URL))
    lines.append("  아랫줄 %s  → %s" % (VIDEO_LABEL, VIDEO_URL))
    lines.append("  아랫줄 %s  → %s" % (KMONG_LABEL, KMONG_URL))
    lines.append("  target=\"_blank\" rel=\"noopener noreferrer\" · 외부 리소스 요청 0건")
    lines.append("  자체 제작 고지: %s" % NOTICE)
    lines.append("  localStorage 키: %s" % STATE_KEY)
    lines.append("[출력] %s (%.1f KB)" % (out_path, os.path.getsize(out_path) / 1024))
    with open(os.path.join(HERE, "build_report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
