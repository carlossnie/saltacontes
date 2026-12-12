"""Reader retry check (1280 px desktop + 375 px touch, offline):
1. Stale preview of attempt A must not touch attempt B (375 px touch);
2. Targeted missed-word retry (<50% missed words -> retry only missed words, keeping greens intact, sending `fetes`);
3. Full-sentence retry (>=50% missed words -> full reset to word 1, no `fetes`);
4. Live words kept (#445): the retry's live follow hears the missed words but the final transcript loses them; the
   sentence still completes and, after the page's last sentence, the page turn unlocks.

  python scripts/check_reader_retry.py [--url http://127.0.0.1:8021] [--port 8021] [--out DIR] [--chromium PATH]

Starts the backend on mock models (unless --url is given), opens Chromium with its fake microphone (no real device,
no audio saved, no gateway). Targeted and full-sentence retry scenarios forward `/api/llegir/segueix` and `/intent`
through the real backend with scripted ASR `text` responses, on both 1280x800 desktop and 375x812 mobile touch
viewports, checking zero console/JS errors and no horizontal layout overflow.
Exits 1 with a FAIL line per regression. Does not replace the team trials (#16).
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]

SNAP_SENTENCE = """(frase) => {
  const s = [...document.querySelectorAll(`#frase span[data-frase="${frase}"]`)];
  const has = (e, c) => e.classList.contains(c);
  const ok = [], amber = [];
  s.forEach((e, k) => {
    if (has(e, 'ok') || has(e, 'aprox')) ok.push(k);
    if (has(e, 'falta') || has(e, 'escolta')) amber.push(k);
  });
  return {
    total: s.length,
    ok,
    amber,
    actual: s.findIndex(e => has(e, 'actual')),
    msg: (document.getElementById('missatge')?.textContent || '').trim(),
  };
}"""

CHECK_OVERFLOW = """() => {
  const root = document.documentElement;
  const mic = document.getElementById('llegeix')?.getBoundingClientRect();
  return {
    clientWidth: root.clientWidth,
    scrollWidth: root.scrollWidth,
    overflowX: root.scrollWidth > root.clientWidth + 1,
    micVisible: Boolean(mic && mic.width > 0 && mic.height > 0 && mic.right <= root.clientWidth + 1),
  };
}"""


def words(page, frase: int = 0) -> list[str]:
    return page.evaluate(
        f"[...document.querySelectorAll('#frase span[data-frase=\"{frase}\"]')].map(s => s.textContent.trim())"
    )


def reply(route, body: dict) -> None:
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


def parse_field(body: bytes, name: str) -> str:
    m = re.search(rb'name="%s"\r\n\r\n([^\r]*)' % name.encode(), body)
    return m.group(1).decode("utf-8", errors="replace") if m else ""


def open_reader(br, url: str, mobile: bool):
    size = {"width": 375, "height": 812} if mobile else {"width": 1280, "height": 800}
    opts = dict(viewport=size, is_mobile=mobile, has_touch=mobile, permissions=["microphone"], bypass_csp=True)
    if mobile:
        opts["device_scale_factor"] = 2
    ctx = br.new_context(**opts)
    ctx.add_init_script("localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');")
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)
    return ctx, page, errors


def goto_drac_petit(page, url: str) -> None:
    page.goto(url + "/static/llegir/index.html?conte=drac-petit")
    page.wait_for_selector("#frase span[data-frase='0']", timeout=10000)
    page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
    page.locator("#llegeix:enabled").wait_for(timeout=8000)
    page.wait_for_timeout(400)


def toggle_mic(page, mobile: bool) -> None:
    loc = page.locator("#llegeix")
    if mobile:
        loc.tap()
    else:
        loc.click()


def wait_recording(page, active: bool, timeout: int = 8000) -> None:
    val = "true" if active else "false"
    page.wait_for_function(
        f"document.getElementById('llegeix')?.getAttribute('aria-pressed') === '{val}'",
        timeout=timeout,
    )


def run_stale_preview_check(br, url: str, check, shot) -> None:
    """Original stale-preview regression on 375 px touch: a late preview of A must not alter attempt B."""
    ctx, page, errors = open_reader(br, url, mobile=True)
    try:
        cdp = ctx.new_cdp_session(page)
        state = {"mode": "hold"}  # hold: park every preview; live: answer «word 1 read»
        held: dict[str, list] = {"A": [], "B": []}
        who = {"now": "A"}

        def preview(route):
            ws = words(page, 0)
            if state["mode"] == "hold":
                held[who["now"]].append((route, ws))
                return
            n = len(ws)
            reply(route, {"paraules": [{"text": w, "estat": "ok" if k < 1 else "pendent"} for k, w in enumerate(ws)],
                          "actual": 1 if n > 1 else 0, "acabada": False, "encerts": 1, "total": n,
                          "llegida": False, "sentit": ""})

        def final(route):
            ws = words(page, 0)
            n = len(ws)
            reply(route, {"paraules": [{"text": w, "estat": "ok" if k == 0 else "falta"} for k, w in enumerate(ws)],
                          "encerts": 1, "total": n, "llegida": False, "assistida": False, "sentit": "xx",
                          "ppm": None, "escena": None})

        page.route("**/api/llegir/segueix", preview)
        page.route("**/api/llegir/intent", final)
        goto_drac_petit(page, url)
        check(len(words(page, 0)) >= 3, f"stale-preview: sentence has enough words ({len(words(page, 0))})")
        box = page.locator("#llegeix").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

        def touch(kind: str) -> None:
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y}] if kind == "touchStart" else []})

        def pressed() -> bool:
            return page.get_attribute("#llegeix", "aria-pressed") == "true"

        # 1) attempt A: hold its preview, then finish A
        touch("touchStart")
        wait_recording(page, True)
        deadline = 8000
        while not held["A"] and deadline > 0:
            page.wait_for_timeout(200)
            deadline -= 200
        check(bool(held["A"]), "stale-preview: attempt A has a preview in flight (held)")
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            touch("touchEnd")
        page.wait_for_function("document.querySelector('#frase span[data-frase=\"0\"].falta')", timeout=5000)
        wait_recording(page, False, timeout=5000)
        shot(page, "retry-1-A-final.png")

        # 2) attempt B on the same sentence (>=50% missed in A -> full-sentence retry, clean start at word 1)
        who["now"] = "B"
        touch("touchStart")
        wait_recording(page, True)
        b0 = page.evaluate(SNAP_SENTENCE, 0)
        check(pressed() and b0["actual"] == 0 and not b0["ok"] and not b0["amber"],
              f"stale-preview: attempt B starts clean at word 1 ({b0})")
        shot(page, "retry-2-B-start.png")

        # 3) release the stale A preview AFTER B began
        for route, w in held["A"]:
            try:
                reply(route, {"paraules": [{"text": t, "estat": "ok"} for t in w], "actual": 0, "acabada": True,
                              "encerts": len(w), "total": len(w), "llegida": True, "sentit": ""})
            except Exception:
                pass  # browser already cancelled A's request: accepted
        page.wait_for_timeout(700)
        b1 = page.evaluate(SNAP_SENTENCE, 0)
        check(pressed() and b1["ok"] == b0["ok"] and b1["amber"] == b0["amber"] and b1["actual"] == b0["actual"],
              f"stale-preview: stale A preview changed nothing in B (before {b0}, after {b1})")
        shot(page, "retry-3-after-stale.png")

        # 4) fresh B preview advances normally
        state["mode"] = "live"
        for route, w in held["B"]:
            reply(route, {"paraules": [{"text": t, "estat": "ok" if k < 1 else "pendent"} for k, t in enumerate(w)],
                          "actual": 1, "acabada": False, "encerts": 1, "total": len(w), "llegida": False, "sentit": ""})
        try:
            page.wait_for_function(
                "[...document.querySelectorAll('#frase span[data-frase=\"0\"]')].findIndex(s => s.classList.contains('actual')) === 1",
                timeout=8000,
            )
        except Exception:
            pass
        b2 = page.evaluate(SNAP_SENTENCE, 0)
        check(b2["actual"] == 1 and b2["ok"] == [0] and not b2["amber"],
              f"stale-preview: fresh B preview advances to word 2 ({b2})")
        shot(page, "retry-4-B-advanced.png")

        # 5) B final scoring wins
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            touch("touchEnd")
        page.wait_for_function("document.querySelector('#frase span[data-frase=\"0\"].falta')", timeout=5000)
        b3 = page.evaluate(SNAP_SENTENCE, 0)
        check("Tornem-hi amb tota la frase" in b3["msg"] and len(b3["amber"]) > 0,
              f"stale-preview: B final wins with amber marks and full-sentence prompt ({b3})")
        shot(page, "retry-5-B-final.png")
        ov = page.evaluate(CHECK_OVERFLOW)
        check(not ov["overflowX"] and ov["micVisible"], f"stale-preview: no overflow ({ov})")
        check(not errors, f"stale-preview: zero console/JS errors ({errors[:3]})")
    finally:
        ctx.close()


def run_targeted_retry(br, url: str, mobile: bool, check, shot) -> None:
    """<50% missed words -> targeted retry of only the missed words, keeping already-green words intact."""
    tag = "375px touch" if mobile else "1280px desktop"
    ctx, page, errors = open_reader(br, url, mobile=mobile)
    try:
        # Sentence 0 of drac-petit (11 words):
        # 0:Hi 1:havia 2:una 3:vegada 4:un 5:drac 6:petit 7:que 8:vivia 9:al 10:bosc.
        # Attempt 1 hears 7/11 words (misses 4 = 36% < 50%: indices 5,7,9,10) -> targeted retry.
        # Attempt 2 preview hears "drac que" (indices 5,7); final hears "drac que al bosc" -> completes sentence.
        script = {
            "attempt": 1,
            "preview_text": {1: "Hi havia una", 2: "drac que"},
            "final_text": {1: "Hi havia una vegada un petit vivia", 2: "drac que al bosc"},
            "preview_fetes": {1: [], 2: []},
            "final_fetes": {},
        }

        def forward(endpoint: str):
            def handler(route):
                body = route.request.post_data_buffer or b""
                att = script["attempt"]
                fetes = parse_field(body, "fetes")
                if endpoint == "segueix":
                    script["preview_fetes"][att].append(fetes)
                    text = script["preview_text"][att]
                else:
                    script["final_fetes"][att] = fetes
                    text = script["final_text"][att]
                form = {
                    "conte": parse_field(body, "conte") or "drac-petit",
                    "frase": parse_field(body, "frase") or "0",
                    "text": text,
                }
                if fetes:
                    form["fetes"] = fetes
                dur = parse_field(body, "durada_ms")
                if dur:
                    form["durada_ms"] = dur
                real = ctx.request.post(f"{url}/api/llegir/{endpoint}", multipart=form)
                route.fulfill(status=real.status, content_type="application/json", body=real.body())
            return handler

        page.route("**/api/llegir/segueix", forward("segueix"))
        page.route("**/api/llegir/intent", forward("intent"))
        goto_drac_petit(page, url)

        # Attempt 1: miss 4 of 11 words (<50% missed)
        toggle_mic(page, mobile)
        wait_recording(page, True)
        page.wait_for_timeout(750)
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            toggle_mic(page, mobile)
        wait_recording(page, False)
        page.wait_for_function("document.querySelectorAll('#frase span[data-frase=\"0\"].falta').length === 4", timeout=5000)

        s1 = page.evaluate(SNAP_SENTENCE, 0)
        expected_ok = [0, 1, 2, 3, 4, 6, 8]
        expected_missed = [5, 7, 9, 10]
        check(
            s1["ok"] == expected_ok and s1["amber"] == expected_missed and s1["actual"] == 5,
            f"targeted ({tag}): attempt 1 marks 7 green + 4 amber, cursor on first missed ({s1})",
        )
        check(
            "Digues només" in s1["msg"],
            f"targeted ({tag}): attempt 1 prompts for missed words only ({s1['msg']!r})",
        )
        check(
            script["final_fetes"].get(1) == "",
            f"targeted ({tag}): attempt 1 sent empty fetes ({script['final_fetes'].get(1)!r})",
        )
        ov1 = page.evaluate(CHECK_OVERFLOW)
        check(not ov1["overflowX"] and ov1["micVisible"], f"targeted ({tag}): no overflow after attempt 1 ({ov1})")
        shot(page, f"targeted-1-after-attempt1-{ 'mobile' if mobile else 'desktop' }.png")

        # Attempt 2: start recording -> greens must stay intact, cursor on first missed word
        script["attempt"] = 2
        toggle_mic(page, mobile)
        wait_recording(page, True)
        s2_start = page.evaluate(SNAP_SENTENCE, 0)
        check(
            s2_start["ok"] == expected_ok and s2_start["amber"] == expected_missed and s2_start["actual"] == 5,
            f"targeted ({tag}): attempt 2 keeps 7 green words intact at start ({s2_start})",
        )
        check(
            "Digues les paraules marcades" in s2_start["msg"],
            f"targeted ({tag}): attempt 2 start message asks for marked words ({s2_start['msg']!r})",
        )

        # Wait for a live preview during attempt 2 ("drac que" -> indices 5 and 7 turn green)
        deadline = 8000
        while not script["preview_fetes"][2] and deadline > 0:
            page.wait_for_timeout(200)
            deadline -= 200
        page.wait_for_function("document.querySelectorAll('#frase span[data-frase=\"0\"].ok').length >= 9", timeout=5000)
        s2_live = page.evaluate(SNAP_SENTENCE, 0)
        expected_fetes_csv = "0,1,2,3,4,6,8"
        check(
            bool(script["preview_fetes"][2]) and all(f == expected_fetes_csv for f in script["preview_fetes"][2]),
            f"targeted ({tag}): live preview sent fetes={expected_fetes_csv!r} (got {script['preview_fetes'][2]})",
        )
        check(
            s2_live["ok"] == [0, 1, 2, 3, 4, 5, 6, 7, 8] and s2_live["amber"] == [9, 10] and s2_live["actual"] == 9,
            f"targeted ({tag}): live preview keeps old greens + advances to next missed word ({s2_live})",
        )
        shot(page, f"targeted-2-live-{ 'mobile' if mobile else 'desktop' }.png")

        # Finish attempt 2 with ONLY the 4 missed words -> completes sentence 0 and advances to sentence 1
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            toggle_mic(page, mobile)
        wait_recording(page, False)
        page.wait_for_function("document.querySelector('#frase span[data-frase=\"1\"][data-fase=\"actual\"]')", timeout=5000)
        s2_done = page.evaluate(SNAP_SENTENCE, 0)
        final_fetes_csv = "0,1,2,3,4,5,6,7,8"  # + the words the live follow confirmed in this recording (#445)
        check(
            script["final_fetes"].get(2) == final_fetes_csv,
            f"targeted ({tag}): final intent sent fetes={final_fetes_csv!r} (got {script['final_fetes'].get(2)!r})",
        )
        check(
            s2_done["ok"] == list(range(11)) and not s2_done["amber"] and "frase següent" in s2_done["msg"],
            f"targeted ({tag}): saying only missed words completes sentence 0 and advances ({s2_done})",
        )
        ov2 = page.evaluate(CHECK_OVERFLOW)
        check(not ov2["overflowX"] and ov2["micVisible"], f"targeted ({tag}): no overflow after completion ({ov2})")
        check(not errors, f"targeted ({tag}): zero console/JS errors ({errors[:3]})")
        shot(page, f"targeted-3-done-{ 'mobile' if mobile else 'desktop' }.png")
    finally:
        ctx.close()


def run_live_kept_retry(br, url: str, mobile: bool, check, shot) -> None:
    """#445 (the live AINA bug): the targeted retry's live follow turns every missed word green, but the final
    transcript of the short clip loses them (empty, a Whisper hallucination). The live words must count: the final
    intent sends them in `fetes`, sentence 0 completes, and once sentence 1 is read the page turn unlocks."""
    tag = "375px touch" if mobile else "1280px desktop"
    ctx, page, errors = open_reader(br, url, mobile=mobile)
    try:
        s1 = "El drac estava trist perquè no tenia amics."
        script = {
            "attempt": 1,
            # sentence 0 (11 words): attempt 1 misses 5,7,9,10; attempt 2 live hears them, final hears nothing useful
            "preview_text": {1: "Hi havia una", 2: "drac que al bosc", 3: s1},
            "final_text": {1: "Hi havia una vegada un petit vivia", 2: "Gràcies", 3: s1},
            "final_fetes": {},
        }

        def forward(endpoint: str):
            def handler(route):
                body = route.request.post_data_buffer or b""
                att = script["attempt"]
                fetes = parse_field(body, "fetes")
                text = script["preview_text" if endpoint == "segueix" else "final_text"][att]
                if endpoint == "intent":
                    script["final_fetes"][att] = fetes
                form = {"conte": parse_field(body, "conte") or "drac-petit",
                        "frase": parse_field(body, "frase") or "0", "text": text}
                if fetes:
                    form["fetes"] = fetes
                real = ctx.request.post(f"{url}/api/llegir/{endpoint}", multipart=form)
                route.fulfill(status=real.status, content_type="application/json", body=real.body())
            return handler

        page.route("**/api/llegir/segueix", forward("segueix"))
        page.route("**/api/llegir/intent", forward("intent"))
        goto_drac_petit(page, url)

        def attempt(n: int, live_js: str) -> None:
            script["attempt"] = n
            toggle_mic(page, mobile)
            wait_recording(page, True)
            page.wait_for_function(live_js, timeout=8000)
            # a completed live reading may auto-stop by itself (#277); otherwise stop by hand
            for _ in range(20):
                if n in script["final_fetes"]:
                    break
                page.wait_for_timeout(200)
            if n not in script["final_fetes"] and page.locator("#llegeix").get_attribute("aria-pressed") == "true":
                with page.expect_response("**/api/llegir/intent", timeout=10000):
                    toggle_mic(page, mobile)
            wait_recording(page, False)
            page.wait_for_timeout(300)

        attempt(1, "document.querySelectorAll('#frase span[data-frase=\"0\"].ok').length >= 1")
        page.wait_for_function("document.querySelectorAll('#frase span[data-frase=\"0\"].falta').length === 4", timeout=5000)
        attempt(2, "document.querySelectorAll('#frase span[data-frase=\"0\"].ok').length === 11")
        page.wait_for_function("document.querySelector('#frase span[data-frase=\"1\"][data-fase=\"actual\"]')", timeout=5000)
        done = page.evaluate(SNAP_SENTENCE, 0)
        check(script["final_fetes"].get(2) == ",".join(str(k) for k in range(11)),
              f"live-kept ({tag}): final intent carries the live words in fetes (got {script['final_fetes'].get(2)!r})")
        check(done["ok"] == list(range(11)) and not done["amber"],
              f"live-kept ({tag}): a lost final transcript keeps sentence 0 complete ({done})")
        check(page.locator("button.passa.endavant").is_disabled(),
              f"live-kept ({tag}): page still locked while sentence 1 is unread")

        page.wait_for_timeout(800)
        attempt(3, "document.querySelectorAll('#frase span[data-frase=\"1\"].ok').length >= 5")
        page.wait_for_function("(b => !b.disabled && b.getAttribute('aria-disabled') !== 'true')(document.querySelector('button.passa.endavant'))", timeout=5000)
        check(not page.locator("button.passa.endavant").is_disabled(),
              f"live-kept ({tag}): reading the last sentence unlocks the page turn")
        check(not errors, f"live-kept ({tag}): zero console/JS errors ({errors[:3]})")
        shot(page, f"live-kept-{'mobile' if mobile else 'desktop'}.png")
    finally:
        ctx.close()


def run_full_sentence_retry(br, url: str, mobile: bool, check, shot) -> None:
    """>=50% missed words -> full-sentence retry (resets greens/ambers, cursor at word 1, no `fetes`)."""
    tag = "375px touch" if mobile else "1280px desktop"
    ctx, page, errors = open_reader(br, url, mobile=mobile)
    try:
        script = {
            "attempt": 1,
            "preview_text": {1: "Hi", 2: "Hi havia una"},
            "final_text": {
                1: "Hi havia",
                2: "Hi havia una vegada un drac petit que vivia al bosc.",
            },
            "preview_fetes": {1: [], 2: []},
            "final_fetes": {},
        }

        def forward(endpoint: str):
            def handler(route):
                body = route.request.post_data_buffer or b""
                att = script["attempt"]
                fetes = parse_field(body, "fetes")
                if endpoint == "segueix":
                    script["preview_fetes"][att].append(fetes)
                    text = script["preview_text"][att]
                else:
                    script["final_fetes"][att] = fetes
                    text = script["final_text"][att]
                form = {
                    "conte": parse_field(body, "conte") or "drac-petit",
                    "frase": parse_field(body, "frase") or "0",
                    "text": text,
                }
                if fetes:
                    form["fetes"] = fetes
                dur = parse_field(body, "durada_ms")
                if dur:
                    form["durada_ms"] = dur
                real = ctx.request.post(f"{url}/api/llegir/{endpoint}", multipart=form)
                route.fulfill(status=real.status, content_type="application/json", body=real.body())
            return handler

        page.route("**/api/llegir/segueix", forward("segueix"))
        page.route("**/api/llegir/intent", forward("intent"))
        goto_drac_petit(page, url)

        # Attempt 1: only 2/11 words read (9 missed = 82% >= 50%) -> full-sentence retry
        toggle_mic(page, mobile)
        wait_recording(page, True)
        page.wait_for_timeout(750)
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            toggle_mic(page, mobile)
        wait_recording(page, False)
        page.wait_for_function("document.querySelectorAll('#frase span[data-frase=\"0\"].falta').length === 9", timeout=5000)

        s1 = page.evaluate(SNAP_SENTENCE, 0)
        check(
            s1["ok"] == [0, 1] and s1["amber"] == list(range(2, 11)),
            f"full-retry ({tag}): attempt 1 marks 2 green + 9 amber ({s1})",
        )
        check(
            "Tornem-hi amb tota la frase" in s1["msg"],
            f"full-retry ({tag}): attempt 1 prompts full-sentence retry ({s1['msg']!r})",
        )
        ov1 = page.evaluate(CHECK_OVERFLOW)
        check(not ov1["overflowX"] and ov1["micVisible"], f"full-retry ({tag}): no overflow after attempt 1 ({ov1})")
        shot(page, f"full-1-after-attempt1-{ 'mobile' if mobile else 'desktop' }.png")

        # Attempt 2: starts completely clean at word 1 (no carried-over greens or ambers)
        script["attempt"] = 2
        toggle_mic(page, mobile)
        wait_recording(page, True)
        s2_start = page.evaluate(SNAP_SENTENCE, 0)
        check(
            not s2_start["ok"] and not s2_start["amber"] and s2_start["actual"] == 0,
            f"full-retry ({tag}): attempt 2 resets clean to word 1 ({s2_start})",
        )
        check(
            "Llegeix la frase en veu alta" in s2_start["msg"],
            f"full-retry ({tag}): attempt 2 start message asks for full sentence ({s2_start['msg']!r})",
        )

        # Wait for live preview during attempt 2 -> must send empty fetes and advance from word 1
        deadline = 8000
        while not script["preview_fetes"][2] and deadline > 0:
            page.wait_for_timeout(200)
            deadline -= 200
        page.wait_for_function("document.querySelectorAll('#frase span[data-frase=\"0\"].ok').length >= 3", timeout=5000)
        s2_live = page.evaluate(SNAP_SENTENCE, 0)
        check(
            bool(script["preview_fetes"][2]) and all(f == "" for f in script["preview_fetes"][2]),
            f"full-retry ({tag}): live preview sent empty fetes (got {script['preview_fetes'][2]})",
        )
        check(
            s2_live["ok"] == [0, 1, 2] and not s2_live["amber"] and s2_live["actual"] == 3,
            f"full-retry ({tag}): live preview advances from word 1 ({s2_live})",
        )

        # Finish attempt 2 with the full sentence -> completes sentence 0 and advances to sentence 1
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            toggle_mic(page, mobile)
        wait_recording(page, False)
        page.wait_for_function("document.querySelector('#frase span[data-frase=\"1\"][data-fase=\"actual\"]')", timeout=5000)
        s2_done = page.evaluate(SNAP_SENTENCE, 0)
        check(
            script["final_fetes"].get(2) == "",
            f"full-retry ({tag}): final intent sent empty fetes (got {script['final_fetes'].get(2)!r})",
        )
        check(
            s2_done["ok"] == list(range(11)) and not s2_done["amber"] and "frase següent" in s2_done["msg"],
            f"full-retry ({tag}): full sentence completes sentence 0 and advances ({s2_done})",
        )
        ov2 = page.evaluate(CHECK_OVERFLOW)
        check(not ov2["overflowX"] and ov2["micVisible"], f"full-retry ({tag}): no overflow after completion ({ov2})")
        check(not errors, f"full-retry ({tag}): zero console/JS errors ({errors[:3]})")
        shot(page, f"full-2-done-{ 'mobile' if mobile else 'desktop' }.png")
    finally:
        ctx.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8021)
    ap.add_argument("--out", help="optional folder for screenshots")
    ap.add_argument("--chromium", help="path to a Chromium binary (default: Playwright's own)")
    a = ap.parse_args()
    srv, url = None, a.url
    if not url:
        url = f"http://127.0.0.1:{a.port}"
        env = {**os.environ, "DOTENV": "0", "PUBLIC": "0"}
        for k in ("ASR", "LLM", "MT", "TTS"):
            env[f"{k}_PROVIDER"] = "mock"
        srv = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(a.port)],
            cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    def shot(page, name: str) -> None:
        if a.out:
            Path(a.out).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(a.out) / name))

    try:
        wait_up(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=a.chromium, args=FAKE_MIC)
            run_stale_preview_check(br, url, check, shot)
            for mobile in (False, True):
                run_targeted_retry(br, url, mobile, check, shot)
                run_live_kept_retry(br, url, mobile, check, shot)
                run_full_sentence_retry(br, url, mobile, check, shot)
            br.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader retry: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
