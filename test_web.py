# -*- coding: utf-8 -*-
"""한국어문회 7급Ⅱ 한자 · 복습 퀴즈 웹페이지 전수 검증 (Playwright · Chromium).

- 로컬(index.html) 서버를 띄워 실제 UI로 데이터·화면·저장소·100문항 전부를 검증
- 390px(폰) · 320px(작은 폰) · 820px(태블릿) · 1280px(PC) 가로 넘침 0건, console/page 오류 0건
- 홈 하단 2단 링크(윗줄 📖 PDF 학습 자료실 · 아랫줄 ▶ 영상 보기 + 🛒 PDF 교재 구매):
  문구·href(크몽 퍼센트 인코딩)·target/rel·나란히 배치·줄바꿈/넘침 0 검증
- 자체 제작(비공식) 고지 · localStorage 키 sulsul_eomun_7_2_v1 단일 · 다른 앱 키 보존 검증
- 실행(로컬):  LD_LIBRARY_PATH=/workspace/.tmp/sysroot/usr/lib/x86_64-linux-gnu python3 web_eomun_7_2/test_web.py
- 실행(라이브): LD_LIBRARY_PATH=/workspace/.tmp/sysroot/usr/lib/x86_64-linux-gnu \\
    python3 web_eomun_7_2/test_web.py --url https://chac99775-collab.github.io/sulsul-eomun-7-2/
  (라이브 실행은 스크린샷을 shots_live/에, 결과를 test_result_live.txt에 저장)
"""
import argparse
import http.server
import json
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_web  # noqa: E402

SHOTS = os.path.join(HERE, "shots")
os.makedirs(SHOTS, exist_ok=True)
RESULT_FILE = os.path.join(HERE, "test_result.txt")

DATA, QUESTIONS = build_web.build_data()
ENTRIES = DATA["entries"]
UNITS = DATA["units"]
UNIT = {u["id"]: u for u in UNITS}
MODES = DATA["modes"]
GRADES = DATA["grades"]

TITLE = "한국어문회 7급Ⅱ 한자 · 복습 퀴즈"
FOOT = "엄마표 학습 자료실 · 술술 풀리는 한자"
NOTICE = "※ 본 학습 자료는 한국어문회 공식 교재가 아닌 자체 제작 자료입니다."
STATE_KEY = "sulsul_eomun_7_2_v1"
OTHER_KEY = "sulsul_eomun_7_v1"     # 다른 어문회 앱(7급) 키 — 지워지지 않아야 한다
BLOG_URL = "https://blog.naver.com/narcoticsh"
BLOG_LABEL = "📖 PDF 학습 자료실"
VIDEO_URL = "https://www.youtube.com/@sulsul_hanja"
VIDEO_LABEL = "▶ 영상 보기"
KMONG_URL = "https://kmong.com/@%EC%88%A0%EC%88%A0%ED%92%80%EB%A6%AC%EB%8A%94%ED%95%9C%EC%9E%90"
KMONG_LABEL = "🛒 PDF 교재 구매"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_server():
    handler = lambda *a, **kw: Quiet(*a, directory=HERE, **kw)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{port}/index.html"


def book_row(page):
    """홈 하단 2단 링크(윗줄 📖 PDF 학습 자료실 · 아랫줄 ▶ 영상 보기 + 🛒 PDF 교재 구매 나란히) 배치 측정."""
    return page.evaluate("""() => {
      const b = document.querySelector('a#blog-link');
      const v = document.querySelector('a#video-link');
      const k = document.querySelector('a#kmong-link');
      if (!b || !v || !k) return { missing: true };
      const br = b.getBoundingClientRect(), vr = v.getBoundingClientRect(), kr = k.getBoundingClientRect();
      const stackEl = document.querySelector('.home-book .link-stack');
      const rowEl = document.querySelector('.home-book .link-row');
      const stack = stackEl ? stackEl.getBoundingClientRect() : { left: 0, right: 0, top: 0, bottom: 0, width: 0 };
      const row = rowEl ? rowEl.getBoundingClientRect() : { left: 0, right: 0, top: 0, bottom: 0, width: 0 };
      const p = document.querySelector('.parts').getBoundingClientRect();
      const r = document.querySelector('.btn-reset').getBoundingClientRect();
      const f = document.querySelector('.home-foot').getBoundingClientRect();
      const n = document.querySelector('.home-notice').getBoundingClientRect();
      const lines = (el) => {
        const rg = document.createRange();
        rg.selectNodeContents(el);
        const rects = [...rg.getClientRects()].filter(x => x.width > 0 && x.height > 0);
        const tops = [];
        rects.forEach(x => { if (!tops.some(t => Math.abs(t - x.top) < 2)) tops.push(x.top); });
        return tops.length;
      };
      const info = (el, rc) => {
        const cs = getComputedStyle(el);
        return {
          w: rc.width, h: rc.height, left: rc.left, right: rc.right, top: rc.top, bottom: rc.bottom,
          scrollW: el.scrollWidth, clientW: el.clientWidth,
          textOverflow: el.scrollWidth > el.clientWidth + 1,
          lines: lines(el),
          fontSize: parseFloat(cs.fontSize),
          text: el.innerText.trim(),
          href: el.getAttribute('href'),
          target: el.getAttribute('target'),
          rel: el.getAttribute('rel'),
        };
      };
      return {
        missing: false,
        vw: window.innerWidth,
        blog: info(b, br), video: info(v, vr), kmong: info(k, kr),
        kmongVisible: !k.hidden && getComputedStyle(k).display !== 'none' && kr.width > 0 && kr.height > 0,
        stack: { left: stack.left, right: stack.right, top: stack.top, bottom: stack.bottom, width: stack.width },
        row: { left: row.left, right: row.right, top: row.top, bottom: row.bottom, width: row.width },
        after_parts: br.top > p.bottom && vr.top > p.bottom && kr.top > p.bottom,
        above_reset: Math.max(br.bottom, vr.bottom, kr.bottom) < r.top,
        above_foot: Math.max(br.bottom, vr.bottom, kr.bottom) < f.top,
        notice_above_foot: n.bottom <= f.top + 0.5,
        blog_above_video: br.bottom <= vr.top + 0.5,
        blog_full: Math.abs(br.left - stack.left) <= 1 && Math.abs(br.width - stack.width) <= 1.5,
        row_two: Math.abs(vr.top - kr.top) <= 1.5 && vr.right <= kr.left + 0.6
                 && Math.abs(vr.width - kr.width) <= 1.5
                 && Math.abs(vr.left - stack.left) <= 1.5 && Math.abs(kr.right - stack.right) <= 1.5
                 && Math.abs(kr.width - stack.width / 2) <= 12,
        inside_view: br.left >= -0.5 && vr.left >= -0.5 && kr.right <= window.innerWidth + 0.5,
        row_inside_view: row.left >= -0.5 && row.right <= window.innerWidth + 0.5,
      };
    }""")


def overflow(page, label, results):
    d = page.evaluate("""() => {
      const de = document.documentElement, vw = window.innerWidth, bad = [];
      document.querySelectorAll('body *').forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.width > 0 && (r.right > vw + 0.6 || r.left < -0.6)) {
          const cs = getComputedStyle(el);
          if (cs.position === 'fixed') return;
          bad.push(el.tagName + '.' + el.className + ' [' + Math.round(r.left) + ',' + Math.round(r.right) + ']');
        }
      });
      return { vw, sw: de.scrollWidth, bad: bad.slice(0, 6) };
    }""")
    ok = d["sw"] <= d["vw"] and not d["bad"]
    results.append((f"overflow {label}", ok, d))


def main():
    global SHOTS, RESULT_FILE
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=None, help="라이브 URL 테스트")
    args, _ = ap.parse_known_args()
    live = bool(args.url)
    httpd = None
    if live:
        url = args.url
        SHOTS = os.path.join(HERE, "shots_live")
        RESULT_FILE = os.path.join(HERE, "test_result_live.txt")
        os.makedirs(SHOTS, exist_ok=True)
        print("LIVE URL:", url)
    else:
        httpd, url = start_server()
    results = []
    console_errors = []
    page_errors = []

    def ok(name, cond, detail=""):
        results.append((name, bool(cond), detail))
        if not cond:
            print("FAIL:", name, detail)

    def check_book_row(label):
        m = book_row(page)
        if m.get("missing"):
            ok("book row present " + label, False, m)
            return m
        ok("2-tier footer layout " + label,
           m["blog_above_video"] and m["blog_full"] and m["row_two"] and m["kmongVisible"]
           and m["after_parts"] and m["above_reset"] and m["above_foot"] and m["notice_above_foot"]
           and m["inside_view"] and m["row_inside_view"],
           {k: m[k] for k in ("vw", "blog_above_video", "blog_full", "row_two", "kmongVisible",
                              "after_parts", "above_reset", "above_foot", "notice_above_foot",
                              "inside_view", "row_inside_view")})
        ok("footer buttons single line no clip " + label,
           m["blog"]["lines"] == 1 and m["video"]["lines"] == 1 and m["kmong"]["lines"] == 1
           and not m["blog"]["textOverflow"] and not m["video"]["textOverflow"] and not m["kmong"]["textOverflow"]
           and m["blog"]["w"] > 100 and m["video"]["w"] > 100 and m["kmong"]["w"] > 100
           and m["blog"]["h"] <= 58 and m["video"]["h"] <= 58 and m["kmong"]["h"] <= 58,
           {"blog": m["blog"], "video": m["video"], "kmong": m["kmong"]})
        return m

    def state():
        raw = page.evaluate(f"localStorage.getItem('{STATE_KEY}')")
        return json.loads(raw) if raw else None

    def norm(s):
        return "".join(s.split())

    # ------------------------------------------------------------------ 데이터 자체 검증
    counts = {g["g"]: g["n"] for g in GRADES}
    ok("data counts 8급 50 · 7급Ⅱ 50", counts == {"8급": 50, "7급Ⅱ": 50}, counts)
    ok("data total 100", len(ENTRIES) == 100 and len(DATA["order"]) == 100 and len(set(DATA["order"])) == 100)
    ok("data 4 units / 25 each", len(UNITS) == 4 and all(len(u["keys"]) == 25 for u in UNITS))
    ok("data 100 questions", sum(len(u["q"]) for u in UNITS) == 100 and len({q["c"] for u in UNITS for q in u["q"]}) == 100)
    types = {"h": 0, "m": 0, "w": 0}
    idx = [0, 0, 0, 0]
    for u in UNITS:
        for q in u["q"]:
            types[q["k"]] += 1
            idx[q["a"]] += 1
    ok("data type balance (max-min<=1)", max(types.values()) - min(types.values()) <= 1 and set(types) == {"h", "m", "w"}, types)
    ok("data answer index 25 each", idx == [25, 25, 25, 25], idx)
    ok("data all mode = 4 units / 100 chars", MODES["all"]["unitIds"] == ["g8-r1", "g8-r2", "g72-r1", "g72-r2"]
       and MODES["all"]["chars"] == 100 and MODES["all"]["label"] == "전체(100자)")
    ok("data new mode = 2 units / 50 chars", MODES["new"]["unitIds"] == ["g72-r1", "g72-r2"]
       and MODES["new"]["chars"] == 50 and MODES["new"]["label"] == "신습만(50자)")
    new_idx = [0, 0, 0, 0]
    for uid in MODES["new"]["unitIds"]:
        for q in UNIT[uid]["q"]:
            new_idx[q["a"]] += 1
    ok("data new mode answer index balanced", max(new_idx) - min(new_idx) <= 1, new_idx)
    ok("data 右 = 오른 우", ENTRIES["g72-32"]["c"] == "右" and ENTRIES["g72-32"]["hf"] == "오른 우")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(200)

        # ============================================================ 1. 홈 (기본 = 전체 100자)
        ok("title", page.title() == TITLE, page.title())
        body = norm(page.inner_text("body"))
        ok("footer", norm(FOOT) in body)
        ok("notice (자체 제작 비공식 고지)", NOTICE in page.inner_text("body"), page.inner_text(".home-notice") if page.locator(".home-notice").count() else "missing")
        ok("hero title", "7급Ⅱ한자" in body and "복습퀴즈" in body)
        ok("mode tabs exist", page.locator(".mode-btn").count() == 2)
        ok("mode labels", "전체(100자)" in body and "신습만(50자)" in body and "8급+7급Ⅱ·4회차" in body and "7급Ⅱ신습·2회차" in body)
        ok("default mode all on", "on" in (page.locator('.mode-btn[data-mode="all"]').get_attribute("class") or "")
           and page.locator('.mode-btn[data-mode="all"]').get_attribute("aria-selected") == "true"
           and "on" not in (page.locator('.mode-btn[data-mode="new"]').get_attribute("class") or ""))
        ok("hero eyebrow all", "한국어문회·7급Ⅱ누적100자" in body)
        ok("hero ring 0/4", "0/4" in norm(page.inner_text(".hero-ring")))
        ok("hero stats 0/100", "0/100" in norm(page.inner_text(".hero-stats")) and "복습문항100" in body)
        ok("2 grade sections in all mode", page.locator(".part").count() == 2, page.locator(".part").count())
        tags = [page.locator(".part .part-tag").nth(i).inner_text().strip() for i in range(page.locator(".part").count())]
        ok("grade order", tags == ["8급", "7급Ⅱ"], tags)
        tile_counts = [page.locator(".part").nth(i).locator(".day-tile").count() for i in range(2)]
        ok("unit tiles per grade", tile_counts == [2, 2], tile_counts)
        ok("4 tiles in all mode", page.locator(".day-tile").count() == 4)
        ok("tile labels", [page.locator(".day-tile .dt-num").nth(i).inner_text().strip() for i in range(4)] == ["1회차", "2회차", "1회차", "2회차"])
        ok("tile ranges", [page.locator(".day-tile .dt-sub").nth(i).inner_text().strip() for i in range(4)] == ["1~25번", "26~50번", "1~25번", "26~50번"])
        parts_txt = norm(page.inner_text(".parts"))
        for frag in ("8급", "50자·2회차(25자씩)", "7급Ⅱ", "1~50번"):
            ok("parts text " + frag, frag in parts_txt)
        today = norm(page.inner_text(".today"))
        ok("today card 8급 1회차", "오늘할공부" in today and "8급1회차" in today and "1~25번·25자" in today
           and "8급·한자25개·퀴즈25문항" in today and "8급1회차시작하기" in today, today[:200])
        ok("single today marker g8-r1", page.locator(".day-tile .dt-today").count() == 1
           and "오늘" in page.locator('.day-tile[data-unit="g8-r1"] .dt-mark').inner_text())
        ok("reset button on home", page.locator(".btn-reset").count() == 1)
        bk = page.locator("a#blog-link")
        vd = page.locator("a#video-link")
        km = page.locator("a#kmong-link")
        ok("blog link on home", bk.count() == 1 and vd.count() == 1 and km.count() == 1)
        ok("blog link label", bk.inner_text().strip() == BLOG_LABEL, bk.inner_text())
        ok("blog link href", bk.get_attribute("href") == BLOG_URL, bk.get_attribute("href"))
        ok("blog link new tab noopener noreferrer", bk.get_attribute("target") == "_blank" and bk.get_attribute("rel") == "noopener noreferrer")
        ok("video link label", vd.inner_text().strip() == VIDEO_LABEL, vd.inner_text())
        ok("video link href", vd.get_attribute("href") == VIDEO_URL, vd.get_attribute("href"))
        ok("video link new tab noopener noreferrer", vd.get_attribute("target") == "_blank" and vd.get_attribute("rel") == "noopener noreferrer")
        ok("kmong link visible", km.is_visible() and km.get_attribute("hidden") is None)
        ok("kmong link label", km.inner_text().strip() == KMONG_LABEL, km.inner_text())
        ok("kmong link href percent-encoded", km.get_attribute("href") == KMONG_URL, km.get_attribute("href"))
        ok("kmong link new tab noopener noreferrer", km.get_attribute("target") == "_blank" and km.get_attribute("rel") == "noopener noreferrer")
        check_book_row("home all 390")
        ok("no wrong cta when empty", page.locator('[data-act="wrong-quiz"]').count() == 0)
        ok("no state written before study", page.evaluate("Object.keys(localStorage)") == [], page.evaluate("Object.keys(localStorage)"))
        overflow(page, "home all 390", results)
        page.screenshot(path=os.path.join(SHOTS, "01_home_all_390.png"), full_page=True)

        # ============================================================ 2. 모드 전환: 신습만(50자)
        page.locator('.mode-btn[data-mode="new"]').click()
        page.wait_for_timeout(150)
        body = norm(page.inner_text("body"))
        ok("mode new eyebrow", "한국어문회·7급Ⅱ신습50자" in body)
        ok("mode new hero sub", "7급Ⅱ신습50자·2회차로완주" in body)
        ok("mode new ring 0/2", "0/2" in norm(page.inner_text(".hero-ring")))
        ok("mode new stats 0/50", "0/50" in norm(page.inner_text(".hero-stats")) and "복습문항50" in body)
        ok("mode new 1 grade section", page.locator(".part").count() == 1, page.locator(".part").count())
        ok("mode new part tag 7급Ⅱ", page.inner_text(".part .part-tag").strip() == "7급Ⅱ")
        ok("mode new 2 tiles", page.locator(".day-tile").count() == 2)
        ok("mode new tile units", [page.locator(".day-tile").nth(i).get_attribute("data-unit") for i in range(2)] == ["g72-r1", "g72-r2"])
        parts_txt = norm(page.inner_text(".parts"))
        ok("mode new parts text", "7급Ⅱ" in parts_txt and "50자·2회차(25자씩)" in parts_txt and "1~50번" in parts_txt, parts_txt)
        today = norm(page.inner_text(".today"))
        ok("mode new today card", "7급Ⅱ1회차" in today and "1~25번·25자" in today and "7급Ⅱ·한자25개·퀴즈25문항" in today, today[:200])
        ok("mode persisted new", state() is not None and state()["mode"] == "new", state())
        ok("single today marker g72-r1", page.locator(".day-tile .dt-today").count() == 1
           and "오늘" in page.locator('.day-tile[data-unit="g72-r1"] .dt-mark').inner_text())
        overflow(page, "home new 390", results)
        check_book_row("home new 390")
        page.screenshot(path=os.path.join(SHOTS, "02_home_new_390.png"), full_page=True)

        # ============================================================ 3. 8급 1회차 한자 카드
        page.locator('.mode-btn[data-mode="all"]').click()
        page.wait_for_timeout(100)
        page.locator('.day-tile[data-unit="g8-r1"]').click()
        page.wait_for_timeout(150)
        head = norm(page.inner_text(".day-head"))
        ok("unit head", "8급1회차" in head and "8급·1~25번·25자" in head, head)
        ok("unit seg tabs", "한자카드0/25" in norm(page.inner_text(".seg")) and "퀴즈0/25" in norm(page.inner_text(".seg")))
        card = page.inner_text(".word-card")
        e0 = ENTRIES["g8-1"]
        ok("card0 char", page.inner_text(".ja-big").strip() == e0["c"] == "校", page.inner_text(".ja-big"))
        ok("card0 hun", norm(page.inner_text(".wc-hun")) == norm(e0["hf"]) == "학교교", page.inner_text(".wc-hun"))
        ok("card0 words+meanings", all(x in norm(card) for x in ("學校", "학교", "학생을가르치는곳", "校門", "교문", "학교의문")), card[:300])
        ok("card0 bu", "부수木(나무목)·총획10획" in norm(card), norm(card)[:400])
        ok("card0 tip", "시험포인트" in norm(card) and norm(e0["tip"]) in norm(card), norm(card)[:400])
        ok("card0 count", "한자1/25" in norm(page.inner_text(".wc-count")))
        page.screenshot(path=os.path.join(SHOTS, "03_card_g8_1_390.png"), full_page=True)

        # 키보드 오른쪽 → 2번째 한자, 왼쪽 → 1번째로
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(60)
        ok("keyboard next card", page.inner_text(".ja-big").strip() == ENTRIES["g8-2"]["c"], page.inner_text(".ja-big"))
        page.keyboard.press("ArrowLeft")
        page.wait_for_timeout(60)
        ok("keyboard prev card", page.inner_text(".ja-big").strip() == "校")

        # '익혔어요'
        page.locator('[data-act="toggle-learn"]').click()
        page.wait_for_timeout(120)
        st = state()
        ok("state single key", page.evaluate("Object.keys(localStorage)") == [STATE_KEY], page.evaluate("Object.keys(localStorage)"))
        ok("state learned g8-1", st and st["learned"] == ["g8-1"] and st["done"] == [] and st["wrong"] == [] and st["mode"] == "all", st)
        ok("card advanced to 2", page.inner_text(".ja-big").strip() == ENTRIES["g8-2"]["c"] == "敎", page.inner_text(".ja-big"))
        ok("learned counter", "1/25" in norm(page.inner_text(".seg")) and "익힌한자1/25" in norm(page.inner_text(".pager")), norm(page.inner_text(".pager")))

        page.locator('.day-head [data-act="go-home"]').first.click()
        page.wait_for_timeout(120)
        ok("home after learn stats", "1/100" in norm(page.inner_text(".hero-stats")))
        ok("today marker stays g8-r1 until quiz done", page.locator(".day-tile .dt-today").count() == 1
           and "오늘" in page.locator('.day-tile[data-unit="g8-r1"] .dt-mark').inner_text())

        # ============================================================ 4. 8급 1회차 퀴즈 (1번 오답 → 나머지 정답)
        page.locator('.day-tile[data-unit="g8-r1"]').click()
        page.wait_for_timeout(120)
        page.locator('[data-act="unit-tab"][data-tab="quiz"]').last.click()
        page.wait_for_timeout(120)
        u1q = UNIT["g8-r1"]["q"]
        page.locator('[data-act="unit-tab"][data-tab="cards"]').last.click()
        page.wait_for_timeout(100)
        ok("quiz->cards switch", page.locator(".word-card .ja-big").count() == 1 and page.locator(".q-card").count() == 0)
        page.locator('[data-act="unit-tab"][data-tab="quiz"]').last.click()
        page.wait_for_timeout(100)
        ok("cards->quiz switch", page.locator(".q-card").count() == 1 and page.locator(".word-card").count() == 0)
        ok("quiz has 25 questions", len(u1q) == 25 and "문제1/25" in norm(page.inner_text(".q-count")), page.inner_text(".q-count"))
        ok("unit quiz has 3 types", {q["k"] for q in u1q} == {"h", "m", "w"}, sorted({q["k"] for q in u1q}))

        # q0: 한자 → 훈음
        q0 = u1q[0]
        ok("q0 type h", q0["k"] == "h" and "한자 → 훈음" in page.inner_text(".q-type"), page.inner_text(".q-type"))
        ok("q0 big hanja", page.inner_text(".q-ja").strip() == ENTRIES[q0["c"]]["c"], page.inner_text(".q-ja"))
        ok("q0 options are hun-eum", page.locator(".opt .ja-opt").count() == 0 and page.locator(".opt").count() == 4)
        wrong_i = (q0["a"] + 1) % 4
        page.locator(f'.opt[data-i="{wrong_i}"]').click()
        page.wait_for_timeout(150)
        fb = page.inner_text("#fb")
        ok("q0 wrong fb", "오답" in fb and "아쉬워요" in fb and ENTRIES[q0["c"]]["c"] in fb and "오답 노트에 담아 둘게요" in fb, fb[:220])
        st = state()
        ok("q0 wrong stored", st and st["wrong"] == [q0["c"]], st)
        ok("wrong option marked", page.locator(".opt.wrong").count() == 1 and page.locator(".opt.correct").count() == 1)
        page.screenshot(path=os.path.join(SHOTS, "05_quiz_h_wrong_390.png"), full_page=True)
        page.locator('[data-act="quiz-next"]').click()
        page.wait_for_timeout(100)

        # q1: 훈음 → 한자
        q1 = u1q[1]
        ok("q1 type m", q1["k"] == "m" and "훈음 → 한자" in page.inner_text(".q-type"), page.inner_text(".q-type"))
        ok("q1 hun shown", norm(page.inner_text(".q-hun")) == norm(ENTRIES[q1["c"]]["hf"]), page.inner_text(".q-hun"))
        ok("q1 options are hanja", page.locator(".opt .ja-opt").count() == 4)
        page.locator(f'.opt[data-i="{q1["a"]}"]').click()
        page.wait_for_timeout(120)
        ok("q1 correct fb", "정확해요" in page.inner_text("#fb") and "정답" in page.inner_text("#fb"))
        page.screenshot(path=os.path.join(SHOTS, "06_quiz_m_feedback_390.png"), full_page=True)
        page.locator('[data-act="quiz-next"]').click()
        page.wait_for_timeout(100)

        # q2: 대표 낱말 빈칸
        q2 = u1q[2]
        ok("q2 type w", q2["k"] == "w" and "대표 낱말 빈칸" in page.inner_text(".q-type"), page.inner_text(".q-type"))
        wd = norm(page.inner_text(".q-word"))
        ok("q2 blank shown", "□" in wd and q2["wr"] in wd and norm(q2["wd"].replace("□", "")) in wd, wd)
        ok("q2 options are hanja", page.locator(".opt .ja-opt").count() == 4)
        page.locator(f'.opt[data-i="{q2["a"]}"]').click()
        page.wait_for_timeout(120)
        ok("q2 correct fb", "정확해요" in page.inner_text("#fb"))
        page.screenshot(path=os.path.join(SHOTS, "07_quiz_w_feedback_390.png"), full_page=True)

        # 나머지(3~24) 모두 정답으로 진행
        bad_q = []
        for qi in range(2, 25):
            if qi > 2:
                page.locator(f'.opt[data-i="{u1q[qi]["a"]}"]').click()
                page.wait_for_timeout(25)
                if "정확해요" not in page.inner_text("#fb"):
                    bad_q.append(qi)
            page.locator('[data-act="quiz-next"]').click()
            page.wait_for_timeout(25)
        ok("rest 22 questions correct", not bad_q, bad_q[:5])
        res = page.inner_text(".result")
        ok("result shown", "8급 1회차 완료!" in res and "24" in res and "/25문제맞혔어요" in norm(res), res[:200])
        ok("result wrong chips", "틀린한자1개" in norm(res) and ENTRIES[q0["c"]]["c"] in res, res[:300])
        st = state()
        ok("done stored g8-r1", st and st["done"] == ["g8-r1"] and st["wrong"] == [q0["c"]] and st["learned"] == ["g8-1"], st)
        page.screenshot(path=os.path.join(SHOTS, "08_result_g8_r1_390.png"), full_page=True)

        # ============================================================ 5. 홈 진행·새로고침 유지
        page.locator('.result [data-act="go-home"]').click()
        page.wait_for_timeout(150)
        ok("home ring 1/4", "1/4" in norm(page.inner_text(".hero-ring")), page.inner_text(".hero-ring"))
        ok("home wrong cta (1문제)", page.locator('.home-wrong [data-act="wrong-quiz"]').count() == 1
           and "틀린 문제만 다시 풀기 (1문제)" in page.inner_text(".home-wrong"), page.inner_text(".home-wrong"))
        ok("tile g8-r1 done", "done" in (page.locator('.day-tile[data-unit="g8-r1"]').get_attribute("class") or ""))
        ok("today marker moves to g8-r2", page.locator(".day-tile .dt-today").count() == 1
           and "오늘" in page.locator('.day-tile[data-unit="g8-r2"] .dt-mark').inner_text())
        ok("today card now g8-r2", "8급2회차" in norm(page.inner_text(".today")) and "26~50번·25자" in norm(page.inner_text(".today")), norm(page.inner_text(".today"))[:120])
        page.screenshot(path=os.path.join(SHOTS, "09_home_progress_390.png"), full_page=True)
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(200)
        ok("persist ring 1/4", "1/4" in norm(page.inner_text(".hero-ring")))
        ok("persist learned 1/100", "1/100" in norm(page.inner_text(".hero-stats")))
        ok("persist badge 1", page.inner_text("#note-badge") == "1", page.inner_text("#note-badge"))
        ok("persist mode all", "on" in (page.locator('.mode-btn[data-mode="all"]').get_attribute("class") or ""))

        # ============================================================ 6. 틀린 문제만 다시 풀기 (맞히면 제거)
        page.locator('.home-wrong [data-act="wrong-quiz"]').click()
        page.wait_for_timeout(150)
        wh = norm(page.inner_text(".day-head"))
        ok("wrong mode header", "틀린문제다시풀기" in wh and "1문제" in wh, wh)
        ok("wrong mode q count", "문제1/1" in norm(page.inner_text(".q-count")))
        ok("wrong mode has no seg", page.locator(".seg").count() == 0)
        page.screenshot(path=os.path.join(SHOTS, "10_wrong_quiz_390.png"), full_page=True)
        page.locator(f'.opt[data-i="{q0["a"]}"]').click()
        page.wait_for_timeout(150)
        fb = page.inner_text("#fb")
        ok("wrong-mode correct fb", "정확해요" in fb and "오답 목록에서 정리했어요" in fb, fb[:200])
        ok("wrong cleared in state", state()["wrong"] == [], state())
        page.screenshot(path=os.path.join(SHOTS, "11_wrong_cleared_fb_390.png"), full_page=True)
        page.locator('[data-act="quiz-next"]').click()
        page.wait_for_timeout(200)
        wres = norm(page.inner_text(".result"))
        ok("wrong result", "틀린문제1/1맞혔어요" in wres and "오답노트를깨끗이비웠어요" in wres, wres[:200])
        page.screenshot(path=os.path.join(SHOTS, "12_wrong_result_390.png"), full_page=True)
        page.locator('.result [data-act="go-note"]').click()
        page.wait_for_timeout(150)
        ok("note empty after clear", "아직 틀린 한자가 없어요" in page.inner_text(".empty"))
        ok("badge hidden after clear", page.evaluate("document.getElementById('note-badge').hidden") is True)

        # ============================================================ 7. 오답 노트: 2개 틀림 → 노트 확인 → 정리
        page.locator('.tab[data-act="go-home"]').click()
        page.wait_for_timeout(120)
        page.locator('.day-tile[data-unit="g8-r2"]').click()
        page.wait_for_timeout(120)
        page.locator('[data-act="unit-tab"][data-tab="quiz"]').last.click()
        page.wait_for_timeout(120)
        u2q = UNIT["g8-r2"]["q"]
        for qi in (0, 1):
            qi_i = (u2q[qi]["a"] + 1) % 4
            page.locator(f'.opt[data-i="{qi_i}"]').click()
            page.wait_for_timeout(80)
            page.locator('[data-act="quiz-next"]').click()
            page.wait_for_timeout(80)
        page.locator('.day-head [data-act="go-home"]').first.click()
        page.wait_for_timeout(120)
        ok("home wrong cta (2문제)", "틀린 문제만 다시 풀기 (2문제)" in page.inner_text(".home-wrong"), page.inner_text(".home-wrong"))
        page.locator('.tab[data-act="go-note"]').click()
        page.wait_for_timeout(150)
        ok("note 2 cards", page.locator(".rev-card").count() == 2, page.locator(".rev-card").count())
        first_id = u2q[0]["c"]
        first_e = ENTRIES[first_id]
        ok("note first card", page.locator(".rev-card .rc-word").first.inner_text().strip() == first_e["c"]
           and "8급" in page.locator(".rev-card .rc-day").first.inner_text()
           and "8급 2회차" in page.locator(".rev-card .rc-theme").first.inner_text()
           and ("%d번" % first_e["n"]) in page.locator(".rev-card .rc-theme").first.inner_text(),
           page.locator(".rev-card").first.inner_text()[:120])
        ok("note body hidden initially", page.locator(".rev-card .rc-body").first.get_attribute("hidden") is not None)
        page.locator('.rev-card [data-act="toggle-reveal"]').first.click()
        page.wait_for_timeout(120)
        rcb = norm(page.locator(".rev-card .rc-body").first.inner_text())
        exp_tip = first_e["tip"].strip()
        if re.match(r"^부수\s.+—\s*\d+획$", exp_tip):
            exp_tip = ""
        ok("note body revealed", first_e["hf"].replace(" ", "") in rcb and norm(first_e["w"][0][0]) in rcb and first_e["wm"][0].replace(" ", "") in rcb
           and "부수" in rcb
           and (("시험포인트" in rcb and norm(exp_tip) in rcb) if exp_tip else ("시험포인트" not in rcb)), rcb[:200])
        ok("note CTA", "틀린문제만다시풀기(2문제)" in norm(page.inner_text(".note-cta")))
        page.screenshot(path=os.path.join(SHOTS, "13_note_390.png"), full_page=True)
        page.locator('.rev-card [data-act="clear-wrong"]').first.click()
        page.wait_for_timeout(120)
        ok("note clear removes one", page.locator(".rev-card").count() == 1 and state()["wrong"] == [u2q[1]["c"]], state())

        # 일반 퀴즈에서 맞히면 오답 목록에서 정리되는지
        page.locator('.tab[data-act="go-home"]').click()
        page.wait_for_timeout(100)
        page.locator('.day-tile[data-unit="g8-r2"]').click()
        page.wait_for_timeout(100)
        page.locator('[data-act="unit-tab"][data-tab="quiz"]').last.click()
        page.wait_for_timeout(100)
        page.locator(f'.opt[data-i="{u2q[0]["a"]}"]').click()
        page.wait_for_timeout(120)
        ok("normal quiz correct keeps other wrong", state()["wrong"] == [u2q[1]["c"]], state())
        page.locator('[data-act="quiz-next"]').click()
        page.wait_for_timeout(100)
        page.locator(f'.opt[data-i="{u2q[1]["a"]}"]').click()
        page.wait_for_timeout(120)
        ok("normal quiz re-solve clears wrong", "오답 목록에서 정리했어요" in page.inner_text("#fb") and state()["wrong"] == [], state())
        page.locator('[data-act="quiz-next"]').click()
        page.wait_for_timeout(100)
        page.locator(f'.opt[data-i="{(u2q[2]["a"] + 1) % 4}"]').click()
        page.wait_for_timeout(120)
        ok("third question wrong recorded", state()["wrong"] == [u2q[2]["c"]], state())
        page.locator('.day-head [data-act="go-home"]').first.click()
        page.wait_for_timeout(120)

        # ============================================================ 8. 처음부터 다시 풀기 (확인 모달)
        page.evaluate(f"localStorage.setItem('{OTHER_KEY}', JSON.stringify({{done:[5]}}))")
        before = state()
        ok("state exists before reset", before and before["done"] == ["g8-r1"] and before["learned"] == ["g8-1"] and before["wrong"] == [u2q[2]["c"]], before)
        page.locator(".btn-reset").click()
        page.wait_for_timeout(120)
        ok("modal opens", page.locator("#modal").is_visible() and "처음부터 다시 풀까요?" in page.inner_text("#modal"))
        ok("modal text", "모두지워지고0%부터다시시작해요" in norm(page.inner_text("#modal")))
        page.screenshot(path=os.path.join(SHOTS, "14_reset_modal_390.png"), full_page=True)
        overflow(page, "modal 390", results)
        page.locator('#modal button[data-act="modal-cancel"]').click()
        page.wait_for_timeout(100)
        ok("cancel closes modal", not page.locator("#modal").is_visible())
        ok("cancel keeps state", state() == before)
        page.locator(".btn-reset").click()
        page.wait_for_timeout(80)
        page.keyboard.press("Escape")
        page.wait_for_timeout(80)
        ok("escape closes modal", not page.locator("#modal").is_visible())
        ok("escape keeps state", state() == before)
        page.locator(".btn-reset").click()
        page.wait_for_timeout(80)
        page.locator('#modal [data-act="modal-ok"]').click()
        page.wait_for_timeout(200)
        ok("confirm closes modal", not page.locator("#modal").is_visible())
        ok("state key removed", page.evaluate(f"localStorage.getItem('{STATE_KEY}')") is None)
        ok("other app key untouched", page.evaluate(f"localStorage.getItem('{OTHER_KEY}')") is not None)
        ok("home back to 0/4", "0/4" in norm(page.inner_text(".hero-ring")))
        ok("learned back to 0/100", "0/100" in norm(page.inner_text(".hero-stats")))
        ok("badge hidden", page.evaluate("document.getElementById('note-badge').hidden") is True)
        ok("no wrong cta after reset", page.locator('[data-act="wrong-quiz"]').count() == 0)
        ok("tiles not done", page.locator(".day-tile.done").count() == 0)
        ok("reset returns to all mode", "on" in (page.locator('.mode-btn[data-mode="all"]').get_attribute("class") or ""))
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(200)
        ok("reset persists after reload", "0/4" in norm(page.inner_text(".hero-ring")))
        page.evaluate("localStorage.clear()")

        # ============================================================ 9. 100문항 전수: 정답만 눌러 전체 누적 완주
        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(150)
        bad = []
        for u in UNITS:
            page.locator(f'.day-tile[data-unit="{u["id"]}"]').click()
            page.wait_for_timeout(10)
            page.locator('[data-act="unit-tab"][data-tab="quiz"]').last.click()
            page.wait_for_timeout(10)
            for qi, q in enumerate(u["q"]):
                e = ENTRIES[q["c"]]
                expected = e["hf"] if q["k"] == "h" else e["c"]
                got = page.locator(f'.opt[data-i="{q["a"]}"] .opt-text').inner_text().strip()
                if got != expected:
                    bad.append((u["id"], qi, "option text", got, expected))
                page.locator(f'.opt[data-i="{q["a"]}"]').click()
                page.wait_for_timeout(3)
                if "정확해요" not in page.inner_text("#fb"):
                    bad.append((u["id"], qi, "fb not ok"))
                page.locator('[data-act="quiz-next"]').click()
                page.wait_for_timeout(3)
            if f'{u["label"]} 완료!' not in page.inner_text(".result"):
                bad.append((u["id"], "result", page.inner_text(".result")[:80]))
            page.locator('.result [data-act="go-home"]').click()
            page.wait_for_timeout(8)
        ok("all 100 questions answered correctly", not bad, bad[:8])
        st = state()
        ok("all 4 units done", st and len(st["done"]) == 4, len(st["done"]) if st else None)
        ok("no wrong after perfect run", st and st["wrong"] == [], st and st["wrong"])
        ok("all mode home 4/4", "4/4" in norm(page.inner_text(".hero-ring")))
        ok("all mode home /100", "/100" in norm(page.inner_text(".hero-stats")))
        ok("all-done today card", "별4개를모았어요" in norm(page.inner_text(".today")) and "전체(100자)4회차를모두마쳤어요" in norm(page.inner_text(".today")),
           norm(page.inner_text(".today"))[:200])
        page.screenshot(path=os.path.join(SHOTS, "15_home_all_complete_390.png"), full_page=True)

        # 신습만 모드도 완료 상태 공유 확인
        page.locator('.mode-btn[data-mode="new"]').click()
        page.wait_for_timeout(120)
        ok("new mode shares done 2/2", "2/2" in norm(page.inner_text(".hero-ring")), page.inner_text(".hero-ring"))
        ok("new mode stats /50", "/50" in norm(page.inner_text(".hero-stats")), page.inner_text(".hero-stats"))
        ok("new mode all-done card", "별2개를모았어요" in norm(page.inner_text(".today")) and "신습만(50자)2회차를모두마쳤어요" in norm(page.inner_text(".today")),
           norm(page.inner_text(".today"))[:200])
        page.screenshot(path=os.path.join(SHOTS, "16_home_new_complete_390.png"), full_page=True)

        # ============================================================ 10. 가로 넘침 (390 / 320 / 820 / 1280)
        page.evaluate("localStorage.clear()")
        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(150)
        for w in (390, 320, 820, 1280):
            page.set_viewport_size({"width": w, "height": 844})
            page.wait_for_timeout(120)
            overflow(page, f"home all {w}", results)
            check_book_row(f"home all {w}")
            page.evaluate("document.querySelector('.home-book').scrollIntoView({block:'center'})")
            page.wait_for_timeout(80)
            page.screenshot(path=os.path.join(SHOTS, f"26_book_row_{w}.png"))
            page.evaluate("window.scrollTo(0, 0)")
            if w == 320:
                page.screenshot(path=os.path.join(SHOTS, "27_home_all_320.png"), full_page=True)
            if w == 1280:
                page.screenshot(path=os.path.join(SHOTS, "28_home_all_1280.png"), full_page=True)
            page.locator('.mode-btn[data-mode="new"]').click()
            page.wait_for_timeout(120)
            overflow(page, f"home new {w}", results)
            check_book_row(f"home new {w}")
            if w == 320:
                page.screenshot(path=os.path.join(SHOTS, "17_home_new_320.png"), full_page=True)
            if w == 820:
                page.screenshot(path=os.path.join(SHOTS, "18_home_new_820.png"), full_page=True)
            page.locator('.mode-btn[data-mode="all"]').click()
            page.wait_for_timeout(100)
            page.locator(".btn-reset").click()
            page.wait_for_timeout(100)
            overflow(page, f"modal {w}", results)
            if w == 320:
                page.wait_for_timeout(350)
                page.screenshot(path=os.path.join(SHOTS, "19_modal_320.png"), full_page=False)
            page.locator('#modal button[data-act="modal-cancel"]').click()
            page.wait_for_timeout(80)
            page.locator('.day-tile[data-unit="g8-r1"]').click()
            page.wait_for_timeout(100)
            overflow(page, f"card {w}", results)
            if w == 320:
                page.screenshot(path=os.path.join(SHOTS, "20_card_320.png"), full_page=True)
            if w == 820:
                page.screenshot(path=os.path.join(SHOTS, "21_card_820.png"), full_page=True)
            page.locator('[data-act="unit-tab"][data-tab="quiz"]').last.click()
            page.wait_for_timeout(100)
            overflow(page, f"quiz h {w}", results)
            wi = (u1q[0]["a"] + 1) % 4
            page.locator(f'.opt[data-i="{wi}"]').click()
            page.wait_for_timeout(100)
            overflow(page, f"quiz h fb {w}", results)
            if w == 390:
                page.screenshot(path=os.path.join(SHOTS, "22_quiz_h_390.png"), full_page=True)
            page.locator('[data-act="quiz-next"]').click()
            page.wait_for_timeout(80)
            overflow(page, f"quiz m {w}", results)
            page.locator('.opt[data-i="0"]').click()
            page.wait_for_timeout(100)
            overflow(page, f"quiz m fb {w}", results)
            page.locator('[data-act="quiz-next"]').click()
            page.wait_for_timeout(80)
            overflow(page, f"quiz w {w}", results)
            page.locator('.opt[data-i="0"]').click()
            page.wait_for_timeout(100)
            overflow(page, f"quiz w fb {w}", results)
            if w == 320:
                page.screenshot(path=os.path.join(SHOTS, "23_quiz_w_320.png"), full_page=True)
            if w == 1280:
                page.screenshot(path=os.path.join(SHOTS, "24_quiz_1280.png"), full_page=True)
            page.locator('.day-head [data-act="go-home"]').first.click()
            page.wait_for_timeout(100)
            page.locator('.home-wrong [data-act="wrong-quiz"]').click()
            page.wait_for_timeout(120)
            overflow(page, f"wrong-quiz {w}", results)
            page.locator('.opt[data-i="0"]').click()
            page.wait_for_timeout(100)
            overflow(page, f"wrong fb {w}", results)
            page.locator('.day-head [data-act="go-home"]').first.click()
            page.wait_for_timeout(100)
            page.locator('.tab[data-act="go-note"]').click()
            page.wait_for_timeout(120)
            overflow(page, f"note {w}", results)
            if w == 320:
                page.screenshot(path=os.path.join(SHOTS, "25_note_320.png"), full_page=True)
            page.locator('.tab[data-act="go-home"]').click()
            page.wait_for_timeout(80)
            page.evaluate("localStorage.clear()")
            page.reload(wait_until="networkidle")
            page.wait_for_timeout(100)
        page.set_viewport_size({"width": 390, "height": 844})

        browser.close()
    if httpd:
        httpd.shutdown()

    print()
    passed = sum(1 for _, c, _ in results if c)
    for name, c, detail in results:
        print(("PASS " if c else "FAIL ") + name, "" if c else str(detail)[:200])
    print(f"\n{passed}/{len(results)} passed · console errors={len(console_errors)} · page errors={len(page_errors)}")
    if console_errors:
        print("console:", console_errors[:5])
    if page_errors:
        print("pageerror:", page_errors[:5])
    with open(RESULT_FILE, "w", encoding="utf-8") as f:
        for name, c, detail in results:
            f.write(("PASS " if c else "FAIL ") + name + ("" if c else " " + str(detail)[:200]) + "\n")
        f.write(f"\n{passed}/{len(results)} passed · console errors={len(console_errors)} · page errors={len(page_errors)}\n")
    return 0 if passed == len(results) and not console_errors and not page_errors else 1


if __name__ == "__main__":
    sys.exit(main())
