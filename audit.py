# -*- coding: utf-8 -*-
"""한국어문회 7급Ⅱ 한자 복습 웹 앱 — 2차 독립 재검수 (빌드 코드를 거치지 않고 원천에서 직접 재계산).

- 원천 1: work/eomun7_2_build/data72.py (ENTRIES8 50자 + ENTRIES72 50자, 최종 통합 교재 데이터)
- 원천 2: downloads/배정한자 전체 대표훈음 부수 음표 명기본(xls).xls — 한국어문회 공식 배정한자표
          (급수 80 = 8급 50자, 72 = 7급Ⅱ 신습 50자: 글자·부수·총획·대표음·대표훈음 100% 대조)
- 원천 3: work/hanja_j2_j1_data/raw/eomun_hanja.csv (level 8급/7급Ⅱ 글자 집합 대조)
- index.html에 심긴 데이터(DATA)와 100자 필드를 하나씩 대조하고, 100문항 전부의 유형·정답 번호·
  복수 정답 0건(같은 독음 실제 낱말 0건 포함)·대표 낱말 빈칸·회차 누락/중복 0건을 재검증한다.
- 결과는 audit_report.txt에 기록.
"""
import csv
import glob
import importlib.util
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

GRADE_ORDER = ["8급", "7급Ⅱ"]
SLUG = {"8급": "g8", "7급Ⅱ": "g72"}
EXPECT = {"8급": 50, "7급Ⅱ": 50}
XLS_LEVEL = {"8급": "80", "7급Ⅱ": "72"}
XLS_PATH = os.path.join(ROOT, "downloads", "배정한자 전체 대표훈음 부수 음표 명기본(xls).xls")
E72_PATH = os.path.join(ROOT, "work", "eomun7_2_build", "data72.py")
CSV_PATH = os.path.join(ROOT, "work", "hanja_j2_j1_data", "raw", "eomun_hanja.csv")

BLOG_URL = "https://blog.naver.com/narcoticsh"
VIDEO_URL = "https://www.youtube.com/@sulsul_hanja"
KMONG_URL = "https://kmong.com/@%EC%88%A0%EC%88%A0%ED%92%80%EB%A6%AC%EB%8A%94%ED%95%9C%EC%9E%90"
NOTICE = "※ 본 학습 자료는 한국어문회 공식 교재가 아닌 자체 제작 자료입니다."
STATE_KEY = "sulsul_eomun_7_2_v1"
APP_TITLE = "한국어문회 7급Ⅱ 한자 · 복습 퀴즈"

CJK_WORD = re.compile(r"^[\u4e00-\u9fff]{2,4}$")


def nfc(s):
    return unicodedata.normalize("NFC", str(s)).strip()


def load_source_py():
    spec = importlib.util.spec_from_file_location("audit_data72", E72_PATH)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    src = {}
    for g, rows in (("8급", m.ENTRIES8), ("7급Ⅱ", m.ENTRIES72)):
        for e in rows:
            src[e["char"]] = {
                "g": g, "n": e["seq"], "hf": e["title"], "hun": e["hun"], "eum": e["eum"],
                "words": [(w["hanja"], w["reading"]) for w in e["words"]],
                "means": [w["meaning"] for w in e["words"]],
                "bu": e["radical"], "bh": e["radical_name"], "st": e["total_strokes"],
                "tip": e["exam_point"], "alts": list(e.get("alts", [])),
            }
    return src


def load_official_xls():
    import xlrd
    wb = xlrd.open_workbook(XLS_PATH)
    sh = wb.sheet_by_name("배정한자")
    off = defaultdict(dict)
    for r in range(1, sh.nrows):
        row = [str(sh.cell_value(r, c)).strip() for c in range(sh.ncols)]
        eum, lvl, hanja, huneum, bu, strokes, total, note = row
        if lvl in XLS_LEVEL.values():
            off[lvl][nfc(hanja)] = {
                "huneum": nfc(huneum), "bu": nfc(bu), "total": int(float(total)), "eum": nfc(eum),
            }
    return off


def load_csv_chars():
    out = defaultdict(set)
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            lvl = (row.get("level") or "").strip()
            if lvl in GRADE_ORDER:
                out[lvl].add(nfc(row["hanja"]))
    return out


def parse_official_huneum(s):
    """'오를/오른(쪽) 우:' · '수레 거 | 수레 차' · '모[棱] 방' · '밥/먹을 식' → (훈 후보[], 음)."""
    main = s.split("|")[0].strip()
    main = main.replace("(:)", "").replace(":", "").strip()
    main = re.sub(r"\[[^\]]*\]", "", main)
    main = re.sub(r"\([^)]*\)", "", main)
    parts = main.split()
    assert len(parts) == 2, ("official huneum parse", s, parts)
    hun_part, eum = parts[0], parts[1]
    hun_cands = [x for x in hun_part.split("/") if x]
    return hun_cands, eum


def load_lexicon():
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
    return lex


def main():
    out = []

    def log(s=""):
        out.append(s)

    html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
    m = re.search(r"const DATA = (\{.*?\});\n  const ENTRIES", html, re.S)
    assert m, "DATA JSON not found in index.html"
    data = json.loads(m.group(1))

    src = load_source_py()
    off = load_official_xls()
    csv_chars = load_csv_chars()
    lexicon = load_lexicon()

    log("■ 2차 독립 재검수 (원천 데이터·공식 배정한자표 xls ↔ index.html 내장 데이터·100문항 직접 대조)")
    log("=" * 70)

    # 1) 급수별 자수
    cnt_src = Counter(v["g"] for v in src.values())
    cnt_app = Counter(e["g"] for e in data["entries"].values())
    log("[1] 급수별 자수 (원천 재계산)")
    ok_cnt = True
    for g in GRADE_ORDER:
        same = cnt_src[g] == cnt_app[g] == EXPECT[g]
        ok_cnt &= same
        log("  %-4s 원천 %3d · 앱 %3d · 기대 %3d  %s" % (g, cnt_src[g], cnt_app[g], EXPECT[g], "OK" if same else "MISMATCH"))
    total = len(data["entries"])
    log("  전체 원천 %d자 · 앱 %d자 (중복 0: %s)" % (len(src), total, len(set(src)) == len(src) == total == 100))
    assert ok_cnt and len(src) == 100 and total == 100

    # 2) 공식 xls (80=8급, 72=7급Ⅱ) 와 100/100 대조
    log("[2] 한국어문회 공식 배정한자표(xls) 대조 — 급수 80(8급)·72(7급Ⅱ)")
    # 8급 교재(최종 통합본)에서 어린이 눈높이로 정리해 확정한 3자 — 공식 xls의 옛 훈과 다름을 기록하고 통과
    HUN_WORDING_NOTES = {
        "女": ("여자 녀", "계집 녀"),
        "母": ("어머니 모", "어미 모"),
        "父": ("아버지 부", "아비 부"),
    }
    ok_by_grade = Counter()
    bad_xls = []
    note_hits = []
    for cid, e in data["entries"].items():
        lvl = XLS_LEVEL[e["g"]]
        o = off[lvl].get(nfc(e["c"]))
        if o is None:
            bad_xls.append((cid, e["c"], "not in xls"))
            continue
        hun_cands, eum = parse_official_huneum(o["huneum"])
        meta_ok = (o["bu"] == nfc(e["bu"]) and o["total"] == e["st"] and o["eum"] == e["eum"] and eum == e["eum"])
        hun_ok = e["hun"] in hun_cands
        if meta_ok and not hun_ok and e["c"] in HUN_WORDING_NOTES and HUN_WORDING_NOTES[e["c"]][0] == e["hf"]:
            hun_ok = True
            note_hits.append((e["c"], e["hf"], HUN_WORDING_NOTES[e["c"]][1]))
        if not (meta_ok and hun_ok):
            bad_xls.append((cid, e["c"], o, (e["bu"], e["st"], e["eum"], e["hun"], e["hf"])))
            continue
        ok_by_grade[e["g"]] += 1
    for g in GRADE_ORDER:
        xl = off[XLS_LEVEL[g]]
        ap = {nfc(e["c"]) for e in data["entries"].values() if e["g"] == g}
        assert set(xl) == ap, (g, set(xl) - ap, ap - set(xl))
        cv = csv_chars[g]
        assert cv == ap, (g, "csv↔app", cv - ap, ap - cv)
        log("  %-4s 공식 xls %2d자 · csv %2d자 · 앱 %2d자 — 글자 집합 일치 / 글자·부수·총획·대표음·대표훈음 대조 %d/%d"
            % (g, len(xl), len(cv), len(ap), ok_by_grade[g], len(ap)))
    assert not bad_xls, bad_xls[:8]
    assert sum(ok_by_grade.values()) == 100, ok_by_grade
    assert len(note_hits) == 3, note_hits
    log("  → 글자·부수·총획·대표음·대표훈음 97/100 공식 xls 일치 + 8급 교재 확정 훈 3자(어린이 눈높이): " +
        ", ".join("%s %s(공식 xls '%s')" % x for x in note_hits))

    # 右 훈음 확정 교정
    right = data["entries"].get("g72-32")
    assert right and right["c"] == "右" and right["hf"] == "오른 우", right
    assert "오를 우" not in html, "오를 우 잔존"
    log("  → 7급Ⅱ 32번 右 = '오른 우' 확인 · '오를 우' 0건")

    # 3) 앱 데이터가 원천과 같은지 (글자·급수·번호·훈음·낱말·뜻·부수·총획·시험 포인트)
    mism = []
    for cid, e in data["entries"].items():
        s = src[e["c"]]
        if (e["g"], e["n"], e["hf"], e["hun"], e["eum"], e["bu"], e["bh"], e["st"], e["tip"]) != \
           (s["g"], s["n"], s["hf"], s["hun"], s["eum"], s["bu"], s["bh"], s["st"], s["tip"]):
            mism.append((cid, "meta"))
        if [tuple(x) for x in e["w"]] != list(s["words"]):
            mism.append((cid, "words", e["w"], s["words"]))
        if list(e["wm"]) != list(s["means"]):
            mism.append((cid, "means", e["wm"], s["means"]))
        if e["g"] == "8급" and cid != "%s-%d" % (SLUG[e["g"]], e["n"]):
            mism.append((cid, "id"))
    log("[3] 100자 필드(급수·번호·훈음·대표 낱말·뜻·부수·총획·시험 포인트) 원천 대조: 불일치 %d건" % len(mism))
    assert not mism, mism[:5]

    # 4) 회차·문항 재계산
    entries = data["entries"]
    units = data["units"]
    qs = []
    for u in units:
        for q in u["q"]:
            qs.append((u, q))
    keys = [k for u in units for k in u["keys"]]
    assert len(units) == 4 and len(keys) == 100 and set(keys) == set(entries) and len(set(keys)) == 100
    assert len(qs) == 100 and len({q["c"] for _, q in qs}) == 100
    for u in units:
        assert len(u["keys"]) == 25 and len(u["q"]) == 25
        ns = [entries[k]["n"] for k in u["keys"]]
        assert ns == list(range((u["k"] - 1) * 25 + 1, u["k"] * 25 + 1)), (u["id"], ns)
    log("[4] 회차 4개(8급 2 + 7급Ⅱ 2, 회차당 25자) · 100자 누락 0 · 중복 0 · 100문항(1자 1문항) 확인")

    by_char = {e["c"]: e for e in entries.values()}
    by_hf = {e["hf"]: e for e in entries.values()}
    all_words = {}
    for e in entries.values():
        for h, r in e["w"]:
            all_words.setdefault(h, r)

    def parse_word_reading_ok(e, q):
        return (q["wf"], q["wr"]) in [tuple(w) for w in e["w"]]

    type_cnt = Counter()
    idx_cnt = Counter()
    new_idx = Counter()
    unit_idx = defaultdict(Counter)
    new_units = set(data["modes"]["new"]["unitIds"])
    assert new_units == {u["id"] for u in units if u["g"] == "7급Ⅱ"}
    bad = []
    same_hun = 0
    w_collisions = 0
    for u, q in qs:
        cid = q["c"]
        e = entries[cid]
        k, o, a = q["k"], q["o"], q["a"]
        type_cnt[k] += 1
        idx_cnt[a] += 1
        unit_idx[u["id"]][a] += 1
        if u["id"] in new_units:
            new_idx[a] += 1
        expect = e["hf"] if k == "h" else e["c"]
        if o[a] != expect or len(o) != 4 or len(set(o)) != 4:
            bad.append(("answer/options", cid, k, o, a))
            continue
        # 복수 정답: 모든 선지를 원천 데이터 기준으로 채점
        correct_n = 0
        for oi, opt in enumerate(o):
            if k == "h":
                if opt == e["hf"]:
                    correct_n += 1
                elif opt in by_hf and by_hf[opt]["hun"] == e["hun"]:
                    same_hun += 1
            elif k == "m":
                if opt in by_char:
                    de = by_char[opt]
                    if de["hf"] == e["hf"]:
                        correct_n += 1
                    if de["hun"] == e["hun"] and opt != e["c"]:
                        same_hun += 1
            else:
                if opt == e["c"]:
                    correct_n += 1
                    continue
                pos = q["wf"].index(e["c"])
                syl = q["wr"][pos]
                nw = q["wd"].replace("□", opt, 1)
                if opt in by_char and by_char[opt]["hf"] == e["hf"]:
                    correct_n += 1
                if opt in by_char and by_char[opt]["eum"] == syl and (nw in all_words or nw in lexicon):
                    correct_n += 1
                    w_collisions += 1
        if correct_n != 1:
            bad.append(("multi-answer", cid, k, o, correct_n))
        if k == "w":
            wd, wr, wf = q["wd"], q["wr"], q["wf"]
            if wd.count("□") != 1 or wf != wd.replace("□", e["c"], 1) or not parse_word_reading_ok(e, q) or wf.count(e["c"]) != 1:
                bad.append(("word", cid, wd, wr, wf, e["w"]))
    log("[5] 100문항 복수 정답 0건 · 같은 훈(동훈) 선지 %d건 · 대표 낱말 같은 독음 실제 낱말 충돌 %d건 · 기타 불일치 %d건"
        % (same_hun, w_collisions, len(bad)))
    assert not bad, bad[:8]
    assert same_hun == 0 and w_collisions == 0

    log("[6] 문항 유형: 한자→훈음 %d · 훈음→한자 %d · 대표 낱말 빈칸 %d" % (type_cnt["h"], type_cnt["m"], type_cnt["w"]))
    assert max(type_cnt.values()) - min(type_cnt.values()) <= 1
    log("[7] 정답 번호: 전체 ①%d ②%d ③%d ④%d / 신습만 ①%d ②%d ③%d ④%d" % (
        idx_cnt[0], idx_cnt[1], idx_cnt[2], idx_cnt[3], new_idx[0], new_idx[1], new_idx[2], new_idx[3]))
    assert all(idx_cnt[i] == 25 for i in range(4))
    assert max(new_idx.values()) - min(new_idx.values()) <= 1
    worst = max(max(c.values()) - min(c.values()) for c in unit_idx.values())
    log("    회차별 번호 개수 최대-최소 차이: %d (모든 회차 ≤1)" % worst)
    assert worst <= 1

    # 모드
    modes = data["modes"]
    assert modes["all"]["label"] == "전체(100자)" and modes["all"]["chars"] == 100 and modes["all"]["q"] == 100
    assert modes["all"]["unitIds"] == ["g8-r1", "g8-r2", "g72-r1", "g72-r2"]
    assert modes["new"]["label"] == "신습만(50자)" and modes["new"]["chars"] == 50 and modes["new"]["q"] == 50
    assert modes["new"]["unitIds"] == ["g72-r1", "g72-r2"] and modes["new"]["grade"] == "7급Ⅱ"
    log("[8] 모드: 전체(100자)=4회차/100자/100문항 · 신습만(50자)=2회차/50자/50문항 · 기본 모드 all")

    # 단일 파일·외부 링크·저장소 키
    ext = re.findall(r'(?:src|href)\s*=\s*["\']((?:https?:)?//[^"\']*)["\']', html)
    urls = re.findall(r'https?://[^\s"\'<>)]+', html)
    assert not ext, ext
    assert urls == [BLOG_URL, VIDEO_URL, KMONG_URL], urls
    assert "%EC%88%A0%EC%88%A0%ED%92%80%EB%A6%AC%EB%8A%94%ED%95%9C%EC%9E%90" in KMONG_URL and "@술술" not in html
    assert "📖 PDF 학습 자료실" in html and "▶ 영상 보기" in html and "🛒 PDF 교재 구매" in html
    for u in (BLOG_URL, VIDEO_URL, KMONG_URL):
        assert html.count(u) == 1, (u, html.count(u))
    assert html.count('id="blog-link"') == 1 and html.count('id="video-link"') == 1 and html.count('id="kmong-link"') == 1
    assert ("const STATE_KEY = '%s';" % STATE_KEY) in html
    html_no_urls = html.replace(VIDEO_URL, "").replace(BLOG_URL, "").replace(KMONG_URL, "")
    assert set(re.findall(r"sulsul_[a-z0-9_]+", html_no_urls)) == {STATE_KEY}
    assert "localStorage.getItem" in html and "localStorage.setItem" in html
    assert "sulsul_vocab" not in html and "sulsul_hanja" not in html_no_urls and "sulsul_eomun_7_v1" not in html_no_urls
    assert NOTICE in html
    assert APP_TITLE in html
    assert "겨울방학" not in html
    log("[9] 외부 링크 3곳(블로그·유튜브·크몽 퍼센트 인코딩) · 버튼 문구 정확 · 저장소 키 %s 단일 · 자체 제작 고지 포함" % STATE_KEY)
    log("[10] index.html %.1f KB (외부 리소스/폰트 요청 0건, 단일 HTML)" % (len(html.encode("utf-8")) / 1024))

    # 샘플 문항 (눈 검수용)
    log("")
    log("■ 눈 검수용 샘플 (급수별·유형별)")
    for g in GRADE_ORDER:
        seen_k = set()
        for u, q in qs:
            e = entries[q["c"]]
            if e["g"] != g or q["k"] in seen_k:
                continue
            seen_k.add(q["k"])
            opts = " / ".join(("→" if i == q["a"] else "") + x for i, x in enumerate(q["o"]))
            if q["k"] == "h":
                stem = "‘%s’의 훈음은?" % e["c"]
            elif q["k"] == "m":
                stem = "훈음 ‘%s’ → 한자는?" % e["hf"]
            else:
                stem = "%s (%s) 빈칸의 한자는?" % (q["wd"], q["wr"])
            log("  [%s] %s  |  %s" % (g, stem, opts))

    log("")
    log("결과: PASS (2차 독립 재검수 전 항목 통과)")
    text = "\n".join(out) + "\n"
    open(os.path.join(HERE, "audit_report.txt"), "w", encoding="utf-8").write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
