# -*- coding: utf-8 -*-
"""한국어문회 7급Ⅱ 한자 복습 웹 앱 — 원천 데이터 로더/정규화.

최종 통합 교재 데이터(2026-12-28 기준, 공식 배정한자표 xls 대조 완료)를 그대로 불러온다.
  - 8급 50자        : work/eomun7_2_build/data72.py 의 ENTRIES8
  - 7급Ⅱ 신습 50자 : work/eomun7_2_build/data72.py 의 ENTRIES72
  - 7급 신습 50자   : work/eomun7_build/data7.py 의 ENTRIES7
    (data7.py 는 data72.py 의 8급·7급Ⅱ 100자를 그대로 이어받는다.)

급수별 자수: 8급 50 · 7급Ⅱ 50 · 7급 50
7급Ⅱ 앱은 8급 + 7급Ⅱ 신습 = 100자, 7급 앱은 8급 + 7급Ⅱ + 7급 신습 = 150자.
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
E72_DIR = os.path.join(ROOT, "work", "eomun7_2_build")
E7_DIR = os.path.join(ROOT, "work", "eomun7_build")

GRADE_ORDER_ALL = ["8급", "7급Ⅱ", "7급"]
GRADE_SLUG = {"8급": "g8", "7급Ⅱ": "g72", "7급": "g7"}
GRADE_EXPECTED = {"8급": 50, "7급Ⅱ": 50, "7급": 50}

_MOD_CACHE = {}


def _load(name, path):
    if name not in _MOD_CACHE:
        spec = importlib.util.spec_from_file_location(name, path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _MOD_CACHE[name] = m
    return _MOD_CACHE[name]


def _grade_rows(grade):
    if grade == "8급":
        return _load("eomun72_for_web", os.path.join(E72_DIR, "data72.py")).ENTRIES8
    if grade == "7급Ⅱ":
        return _load("eomun72_for_web", os.path.join(E72_DIR, "data72.py")).ENTRIES72
    if grade == "7급":
        return _load("eomun7_for_web", os.path.join(E7_DIR, "data7.py")).ENTRIES7
    raise KeyError(grade)


def load_entries(grade_order):
    """급수 순서(8급→7급Ⅱ→7급), 번호 순서로 정규화한 한자 목록과 급수별 자수를 돌려준다."""
    entries = []
    counts = {}
    for g in grade_order:
        slug = GRADE_SLUG[g]
        raw = sorted(_grade_rows(g), key=lambda e: e["seq"])
        assert [e["seq"] for e in raw] == list(range(1, len(raw) + 1)), (g, "seq")
        assert len(raw) == GRADE_EXPECTED[g], (g, len(raw), GRADE_EXPECTED[g])
        for e in raw:
            char = e["char"]
            words = [[w["hanja"], w["reading"]] for w in e["words"]]
            wm = [w.get("meaning", "") for w in e["words"]]
            assert len(words) == 2 and all(wm), (g, e["seq"], char)
            for h, r in words:
                assert char in h and len(r.replace(" ", "")) == len(h), (char, h, r)
            assert e["hun"] and e["eum"] and e["title"], (char, e)
            assert e["hun"] in e["title"] and e["eum"] in e["title"], (char, e["title"], e["hun"], e["eum"])
            assert e["radical"] and e["radical_name"] and e["total_strokes"] > 0, (char, "bu")
            assert len(e["radical"]) == 1, (char, e["radical"])
            entries.append({
                "id": "%s-%d" % (slug, e["seq"]),
                "g": g,
                "slug": slug,
                "n": e["seq"],
                "c": char,
                "hun": e["hun"],
                "eum": e["eum"],
                "hf": e["title"],
                "alts": list(e.get("alts", [])),
                "w": words,
                "wm": wm,
                "bu": e["radical"],
                "bh": e["radical_name"],
                "st": e["total_strokes"],
                "tip": e.get("exam_point", ""),
            })
        counts[g] = len(raw)

    assert len({x["id"] for x in entries}) == len(entries), "id 중복"
    assert len({x["c"] for x in entries}) == len(entries), "한자 중복"
    assert len({x["hf"] for x in entries}) == len(entries), "훈음(훈+음) 중복"
    return entries, counts
