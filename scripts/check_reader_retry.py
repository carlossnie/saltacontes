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
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]

SNAP_SENTENCE = """(frase) => {
  const s = [...document.querySelectorAll(`#frase span[data-frase="${frase}"]`)];
  const has = (e, c) => e.classList.contains(c);
  const ok = [], amber = [], pendent = [];
  s.forEach((e, k) => {
    if (has(e, 'ok') || has(e, 'aprox')) ok.push(k);
    if (has(e, 'falta') || has(e, 'escolta')) amber.push(k);
    if (has(e, 'pendent')) pendent.push(k);
  });
  const live = [...document.querySelectorAll('div.visualment-amagat[aria-live]')].pop();
  const active = s.find(e => has(e, 'pendent') && has(e, 'actual'));
  const nonActivePendent = s.filter(e => has(e, 'pendent') && !has(e, 'actual'));
  return {
    total: s.length,
    ok,
    amber,
    pendent,
    actual: s.findIndex(e => has(e, 'actual')),
    ariaCurrent: s.map((e, k) => e.getAttribute('aria-current') === 'step' ? k : -1).filter(k => k >= 0),
    activeOutline: active ? getComputedStyle(active).outlineStyle : null,
    otherOutlines: nonActivePendent.map(e => getComputedStyle(e).outlineStyle),
    msg: (document.getElementById('missatge')?.textContent || '').trim(),
    live: (live?.textContent || '').trim(),
  };
}"""

CHECK_CUE_CLEAR = """() => {
  const target = document.querySelector('#frase span.pendent.actual');
  if (!target) return { ok: false, reason: 'no .pendent.actual' };
  const r = target.getBoundingClientRect();
  const fs = parseFloat(getComputedStyle(target).fontSize) || 20;
  // expand box by the ::after mic cue (top -.55em, right -.35em)
  const cue = { left: r.left, top: r.top - fs * 0.55, right: r.right + fs * 0.35, bottom: r.bottom };
  const overlaps = (a, b) => !(a.right <= b.left + 1 || a.left >= b.right - 1 || a.bottom <= b.top + 1 || a.top >= b.bottom - 1);
  const mic = document.getElementById('llegeix')?.getBoundingClientRect();
  if (mic && mic.width > 0 && overlaps(cue, mic)) return { ok: false, reason: 'overlaps mic', cue, mic };
  for (const btn of document.querySelectorAll('.llibre-nav .passa')) {
    const cs = getComputedStyle(btn);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    const br = btn.getBoundingClientRect();
    if (br.width > 0 && overlaps(cue, br)) return { ok: false, reason: 'overlaps corner ' + btn.className, cue, br };
  }
  return { ok: true };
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


def toggle_mic(page, mobile: bool, keyboard: bool = False) -> None:
    if keyboard:
        page.keyboard.press("Space")
        return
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
            reply(route, {"paraules": [{"text": w, "estat": "ok" if k < 2 else "pendent"} for k, w in enumerate(ws)],
                          "actual": 2 if n > 2 else n, "acabada": False, "encerts": min(2, n), "total": n,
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

        # 2) attempt B on the same sentence (#479: preserves confirmed word 0, targets pending word 1)
        who["now"] = "B"
        touch("touchStart")
        wait_recording(page, True)
        b0 = page.evaluate(SNAP_SENTENCE, 0)
        check(pressed() and b0["ok"] == [0] and b0["actual"] == 1 and 1 in b0["pendent"] and b0["msg"] == "",
              f"stale-preview: attempt B preserves confirmed word 0 and targets word 2 ({b0})")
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
        check(pressed() and b1["ok"] == b0["ok"] and b1["pendent"] == b0["pendent"] and b1["actual"] == b0["actual"],
              f"stale-preview: stale A preview changed nothing in B (before {b0}, after {b1})")
        shot(page, "retry-3-after-stale.png")

        # 4) fresh B preview advances normally (confirms word 1 -> moves target to word 2)
        state["mode"] = "live"
        for route, w in held["B"]:
            reply(route, {"paraules": [{"text": t, "estat": "ok" if k < 2 else "pendent"} for k, t in enumerate(w)],
                          "actual": 2, "acabada": False, "encerts": 2, "total": len(w), "llegida": False, "sentit": ""})
        try:
            page.wait_for_function(
                "[...document.querySelectorAll('#frase span[data-frase=\"0\"]')].findIndex(s => s.classList.contains('actual')) === 2",
                timeout=8000,
            )
        except Exception:
            pass
        b2 = page.evaluate(SNAP_SENTENCE, 0)
        check(b2["actual"] == 2 and b2["ok"] == [0, 1] and 1 not in b2["pendent"],
              f"stale-preview: fresh B preview clears word 2 and advances to word 3 ({b2})")
        shot(page, "retry-4-B-advanced.png")

        # 5) B final scoring preserves confirmed words [0, 1] and keeps remaining words pending with no written list
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            touch("touchEnd")
        page.wait_for_function("document.querySelector('#frase span[data-frase=\"0\"].pendent.actual')", timeout=5000)
        page.wait_for_timeout(100)
        b3 = page.evaluate(SNAP_SENTENCE, 0)
        check(b3["ok"] == [0, 1] and b3["actual"] == 2 and b3["msg"] == "" and b3["live"] == "una",
              f"stale-preview: B final preserves [0,1], clears #missatge, announces only active word ({b3})")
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
            s1["ok"] == expected_ok and s1["pendent"] == expected_missed and s1["actual"] == 5 and s1["ariaCurrent"] == [5],
            f"targeted ({tag}): attempt 1 marks 7 green + 4 pending, single active target ({s1})",
        )
        check(
            s1["msg"] == "" and s1["live"] == "drac",
            f"targeted ({tag}): attempt 1 hides written instructions and announces only active word ({s1})",
        )
        check(
            s1["activeOutline"] == "solid" and all(o == "none" for o in s1["otherOutlines"]),
            f"targeted ({tag}): outline only on active pending word ({s1['activeOutline']}, {s1['otherOutlines']})",
        )
        cue1 = page.evaluate(CHECK_CUE_CLEAR)
        check(cue1["ok"], f"targeted ({tag}): active cue stays clear of mic and corners ({cue1})")
        check(
            script["final_fetes"].get(1) == "",
            f"targeted ({tag}): attempt 1 sent empty fetes ({script['final_fetes'].get(1)!r})",
        )
        ov1 = page.evaluate(CHECK_OVERFLOW)
        check(not ov1["overflowX"] and ov1["micVisible"], f"targeted ({tag}): no overflow after attempt 1 ({ov1})")
        shot(page, f"targeted-1-after-attempt1-{ 'mobile' if mobile else 'desktop' }.png")

        # Attempt 2: start recording -> greens must stay intact, cursor on first missed word, no written retry text
        script["attempt"] = 2
        toggle_mic(page, mobile)
        wait_recording(page, True)
        s2_start = page.evaluate(SNAP_SENTENCE, 0)
        check(
            s2_start["ok"] == expected_ok and s2_start["pendent"] == expected_missed and s2_start["actual"] == 5,
            f"targeted ({tag}): attempt 2 keeps 7 green words intact at start ({s2_start})",
        )
        check(
            s2_start["msg"] == "",
            f"targeted ({tag}): attempt 2 start keeps #missatge clear ({s2_start['msg']!r})",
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


def run_middle_omission_retry(br, url: str, mobile: bool, check, shot) -> None:
    """#479: one middle omission on a tolerant sentence pass (>=70%) stays pending; saying it clears immediately."""
    tag = "375px touch" if mobile else "1280px keyboard"
    ctx, page, errors = open_reader(br, url, mobile=mobile)
    try:
        # Sentence 0 (11 words): omit word 5 ("drac") -> 10/11 = 91% (backend returns llegida=True)
        script = {
            "attempt": 1,
            "final_text": {1: "Hi havia una vegada un petit que vivia al bosc.", 2: "drac"},
        }

        def forward(endpoint: str):
            def handler(route):
                body = route.request.post_data_buffer or b""
                att = script["attempt"]
                fetes = parse_field(body, "fetes")
                text = "" if endpoint == "segueix" else script["final_text"][att]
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

        toggle_mic(page, mobile, keyboard=not mobile)
        wait_recording(page, True)
        page.wait_for_timeout(750)
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            toggle_mic(page, mobile, keyboard=not mobile)
        wait_recording(page, False)
        page.wait_for_function("document.querySelectorAll('#frase span[data-frase=\"0\"].pendent').length === 1", timeout=5000)
        page.wait_for_timeout(100)
        s1 = page.evaluate(SNAP_SENTENCE, 0)
        check(
            s1["ok"] == [0, 1, 2, 3, 4, 6, 7, 8, 9, 10] and s1["pendent"] == [5] and s1["actual"] == 5
            and s1["ariaCurrent"] == [5] and s1["msg"] == "" and s1["live"] == "drac",
            f"middle-omission ({tag}): tolerant pass keeps omitted word pending, no written prompt, announces only 'drac' ({s1})",
        )
        cue = page.evaluate(CHECK_CUE_CLEAR)
        check(cue["ok"], f"middle-omission ({tag}): cue stays clear of mic and corners ({cue})")
        shot(page, f"middle-omission-{'mobile' if mobile else 'desktop'}.png")

        script["attempt"] = 2
        toggle_mic(page, mobile, keyboard=not mobile)
        wait_recording(page, True)
        page.wait_for_timeout(750)
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            toggle_mic(page, mobile, keyboard=not mobile)
        wait_recording(page, False)
        page.wait_for_function("document.querySelector('#frase span[data-frase=\"1\"][data-fase=\"actual\"]')", timeout=5000)
        s2 = page.evaluate(SNAP_SENTENCE, 0)
        check(s2["ok"] == list(range(11)) and not s2["pendent"],
              f"middle-omission ({tag}): saying 'drac' completes sentence 0 ({s2})")
        check(not errors, f"middle-omission ({tag}): zero console/JS errors ({errors[:3]})")
    finally:
        ctx.close()


def run_half_missed_gradual_retry(br, url: str, mobile: bool, check, shot) -> None:
    """#479: >=50% missed preserves confirmed words and allows gradual word-by-word corrections beyond 4 turns."""
    tag = "375px touch" if mobile else "1280px keyboard"
    ctx, page, errors = open_reader(br, url, mobile=mobile)
    try:
        # Sentence 0 (11 words): attempt 1 confirms 5 words [0..4], misses 6 [5..10] (55% >= 50%).
        # Turns 2..7 confirm 1 word per turn (6 turns total > MAX_INTENTS=4) -> stall budget resets each turn.
        pending_words = ["drac", "petit", "que", "vivia", "al", "bosc"]
        script = {"attempt": 1}

        def forward(endpoint: str):
            def handler(route):
                body = route.request.post_data_buffer or b""
                att = script["attempt"]
                fetes = parse_field(body, "fetes")
                if endpoint == "segueix":
                    text = ""
                elif att == 1:
                    text = "Hi havia una vegada un"
                else:
                    text = pending_words[att - 2]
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

        def do_turn(att: int) -> None:
            script["attempt"] = att
            toggle_mic(page, mobile, keyboard=not mobile)
            wait_recording(page, True)
            page.wait_for_timeout(750)
            with page.expect_response("**/api/llegir/intent", timeout=10000):
                toggle_mic(page, mobile, keyboard=not mobile)
            wait_recording(page, False)

        # Turn 1: 5 confirmed, 6 missed (>=50%)
        do_turn(1)
        page.wait_for_function("document.querySelectorAll('#frase span[data-frase=\"0\"].pendent').length === 6", timeout=5000)
        page.wait_for_timeout(100)
        s1 = page.evaluate(SNAP_SENTENCE, 0)
        check(
            s1["ok"] == [0, 1, 2, 3, 4] and s1["pendent"] == [5, 6, 7, 8, 9, 10]
            and s1["actual"] == 5 and s1["ariaCurrent"] == [5] and s1["msg"] == "" and s1["live"] == "drac",
            f"half-missed ({tag}): >=50% missed preserves 5 greens and targets first pending word ({s1})",
        )
        check(
            s1["activeOutline"] == "solid" and all(o == "none" for o in s1["otherOutlines"]),
            f"half-missed ({tag}): outline only on active target ({s1['activeOutline']}, {s1['otherOutlines']})",
        )
        cue = page.evaluate(CHECK_CUE_CLEAR)
        check(cue["ok"], f"half-missed ({tag}): cue stays clear of mic and corners ({cue})")
        shot(page, f"half-missed-1-{'mobile' if mobile else 'desktop'}.png")

        # Turns 2..6: correct one word per turn (5 more turns -> 6 total > 4!)
        for idx, next_word in enumerate(pending_words[1:], start=2):
            do_turn(idx)
            expected_pend = list(range(4 + idx, 11))
            page.wait_for_function(
                f"document.querySelectorAll('#frase span[data-frase=\"0\"].pendent').length === {len(expected_pend)}",
                timeout=5000,
            )
            page.wait_for_timeout(80)
            st = page.evaluate(SNAP_SENTENCE, 0)
            check(
                st["pendent"] == expected_pend and st["actual"] == expected_pend[0]
                and st["msg"] == "" and st["live"] == next_word,
                f"half-missed ({tag}): turn {idx} clears target, resets stall budget, advances to '{next_word}' ({st})",
            )

        # Turn 7: last word completes sentence 0 cleanly
        do_turn(7)
        page.wait_for_function("document.querySelector('#frase span[data-frase=\"1\"][data-fase=\"actual\"]')", timeout=5000)
        done = page.evaluate(SNAP_SENTENCE, 0)
        check(done["ok"] == list(range(11)) and not done["pendent"],
              f"half-missed ({tag}): turn 7 completes sentence 0 cleanly after >4 turns ({done})")
        ov = page.evaluate(CHECK_OVERFLOW)
        check(not ov["overflowX"] and ov["micVisible"], f"half-missed ({tag}): no overflow ({ov})")
        check(not errors, f"half-missed ({tag}): zero console/JS errors ({errors[:3]})")
    finally:
        ctx.close()


def run_stalls_and_asr_failures(br, url: str, mobile: bool, check, shot) -> None:
    """#479: repeated misses exit after 4 stalls without crediting unheard words; 2 ASR 503 failures also unlock."""
    tag = "375px touch" if mobile else "1280px desktop"
    ctx, page, errors = open_reader(br, url, mobile=mobile)
    try:
        mode = {"kind": "stall"}

        def handle_segueix(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "paraules": [{"text": w, "estat": "pendent"} for w in words(page, 0 if mode["kind"] == "stall" else 1)],
                "actual": 0, "acabada": False, "encerts": 0, "total": 1, "llegida": False, "sentit": "",
            }))

        def handle_intent(route):
            if mode["kind"] == "asr503":
                route.fulfill(status=503, content_type="application/json", body=json.dumps({"detail": "ASR down"}))
                return
            body = route.request.post_data_buffer or b""
            fetes = parse_field(body, "fetes")
            # Always omit word 5 ("drac") on sentence 0
            form = {"conte": "drac-petit", "frase": "0", "text": "Hi havia una vegada un petit que vivia al bosc."}
            if fetes:
                form["fetes"] = fetes
            real = ctx.request.post(f"{url}/api/llegir/intent", multipart=form)
            route.fulfill(status=real.status, content_type="application/json", body=real.body())

        page.route("**/api/llegir/segueix", handle_segueix)
        page.route("**/api/llegir/intent", handle_intent)
        goto_drac_petit(page, url)

        def do_turn() -> None:
            toggle_mic(page, mobile)
            wait_recording(page, True)
            page.wait_for_timeout(750)
            with page.expect_response("**/api/llegir/intent", timeout=10000):
                toggle_mic(page, mobile)
            wait_recording(page, False)

        # 3 stalled attempts keep word 5 pending
        for attempt in (1, 2, 3):
            do_turn()
            page.wait_for_function("document.querySelectorAll('#frase span[data-frase=\"0\"].pendent').length === 1", timeout=5000)
            st = page.evaluate(SNAP_SENTENCE, 0)
            check(st["pendent"] == [5] and 5 not in st["ok"] and st["msg"] == "",
                  f"stalls ({tag}): attempt {attempt} keeps word 5 pending without credit ({st})")

        # Locked corner tap during retry gives gentle feedback
        corner = page.locator(".llibre-nav .passa.endavant")
        if mobile:
            corner.tap(force=True)
        else:
            corner.click(force=True)
        page.locator("#missatge", has_text="Primer").wait_for(timeout=3000)
        check(True, f"stalls ({tag}): locked corner gives gentle feedback during retry")

        # 4th stalled attempt triggers emergency exit to sentence 1 without giving word 5 credit
        do_turn()
        page.wait_for_function("document.querySelector('#frase span[data-frase=\"1\"][data-fase=\"actual\"]')", timeout=5000)
        s0 = page.evaluate(SNAP_SENTENCE, 0)
        check(5 not in s0["ok"], f"stalls ({tag}): emergency exit never gives unheard word 5 reading credit ({s0})")

        # Two consecutive ASR 503 failures on sentence 1 unlock the page without crediting unheard words
        mode["kind"] = "asr503"
        do_turn()
        page.locator("#missatge", has_text="no et puc escoltar").wait_for(timeout=3000)
        check(page.locator(".llibre-nav .passa.endavant").get_attribute("aria-disabled") == "true",
              f"asr-503 ({tag}): first ASR failure keeps page locked")
        do_turn()
        page.locator("#missatge", has_text="Seguim igualment").wait_for(timeout=5000)
        page.wait_for_function(
            "(b => !b.disabled && b.getAttribute('aria-disabled') !== 'true')(document.querySelector('button.passa.endavant'))",
            timeout=5000,
        )
        s1 = page.evaluate(SNAP_SENTENCE, 1)
        check(not s1["ok"], f"asr-503 ({tag}): second ASR failure unlocks page without crediting unheard words ({s1})")
        # ignore the two expected 503 resource console errors
        real_errors = [e for e in errors if "503" not in e]
        check(not real_errors, f"stalls+asr ({tag}): zero unexpected console/JS errors ({real_errors[:3]})")
        shot(page, f"stalls-asr-{'mobile' if mobile else 'desktop'}.png")
    finally:
        ctx.close()


def _make_speech_silence_wav() -> str:
    """Create a 3.5 s 16 kHz mono WAV: 0.9 s 440 Hz tone (speech) + 2.6 s silence (end-of-speech grace)."""
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()
    sr = 16000
    tone = [int(0.25 * 32767 * math.sin(2 * math.pi * 440 * i / sr)) for i in range(int(sr * 0.9))]
    silence = [0] * int(sr * 2.6)
    with wave.open(tmp.name, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(tone) + len(silence)}h", *(tone + silence)))
    return tmp.name


def run_autostop_retry_check(pw, chromium: str | None, url: str, check, shot) -> None:
    """#487: completing a missed-word retry (middle word) or a full-sentence retry (0 confirmed words) automatically
    stops the mic after the end-of-speech grace without any manual tap, while incomplete previews never auto-stop."""
    wav_path = _make_speech_silence_wav()
    br = pw.chromium.launch(
        executable_path=chromium,
        args=FAKE_MIC + [f"--use-file-for-fake-audio-capture={wav_path}"],
    )
    ctx, page, errors = open_reader(br, url, mobile=False)
    try:
        state = {
            "phase": "s0_miss",
            "s0_previews": 0,
            "s1_previews": 0,
            "intents": [],
        }

        def forward(endpoint: str):
            def handler(route):
                body = route.request.post_data_buffer or b""
                fetes = parse_field(body, "fetes")
                frase = parse_field(body, "frase") or "0"
                phase = state["phase"]
                if endpoint == "segueix":
                    if phase == "s0_miss":
                        text = "Hi havia"
                    elif phase == "s0_retry":
                        state["s0_previews"] += 1
                        # First preview is unrelated/incomplete (must NOT auto-stop); second confirms "drac"
                        text = "bosc" if state["s0_previews"] == 1 else "drac"
                    elif phase == "s1_zero":
                        text = "zzz"
                    else:  # s1_full_retry
                        state["s1_previews"] += 1
                        # First preview skips middle word "estava" (must NOT auto-stop); second rescues it at tail
                        text = (
                            "El drac trist perquè no tenia amics."
                            if state["s1_previews"] == 1
                            else "El drac trist perquè no tenia amics estava"
                        )
                else:
                    state["intents"].append((phase, frase, fetes))
                    if phase == "s0_miss":
                        text = "Hi havia una vegada un petit que vivia al bosc."
                    elif phase == "s0_retry":
                        text = "drac"
                    elif phase == "s1_zero":
                        text = "zzz"
                    else:
                        text = "El drac trist perquè no tenia amics estava"
                form = {"conte": parse_field(body, "conte") or "drac-petit", "frase": frase, "text": text}
                if fetes:
                    form["fetes"] = fetes
                real = ctx.request.post(f"{url}/api/llegir/{endpoint}", multipart=form)
                route.fulfill(status=real.status, content_type="application/json", body=real.body())
            return handler

        page.route("**/api/llegir/segueix", forward("segueix"))
        page.route("**/api/llegir/intent", forward("intent"))
        goto_drac_petit(page, url)

        # 1) Sentence 0: miss middle word "drac" (index 5) -> enters missed-word retry
        toggle_mic(page, False)
        wait_recording(page, True)
        page.wait_for_timeout(800)
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            toggle_mic(page, False)
        wait_recording(page, False)
        page.wait_for_function("document.querySelectorAll('#frase span[data-frase=\"0\"].pendent').length === 1", timeout=5000)

        # 2) Missed-word retry: DO NOT tap mic to stop! First preview is incomplete, second completes -> auto-stop!
        state["phase"] = "s0_retry"
        toggle_mic(page, False)
        wait_recording(page, True)
        # Wait for the 1st (incomplete) preview and verify mic is still recording after grace
        deadline = 6000
        while state["s0_previews"] < 1 and deadline > 0:
            page.wait_for_timeout(150)
            deadline -= 150
        page.wait_for_timeout(800)
        check(
            page.get_attribute("#llegeix", "aria-pressed") == "true" and len(state["intents"]) == 1,
            f"autostop-retry: incomplete middle-word preview does not prematurely auto-stop (previews={state['s0_previews']}, intents={len(state['intents'])})",
        )
        # Wait for the 2nd preview ("drac") + end-of-speech grace to auto-stop the mic on its own
        page.wait_for_function("document.querySelector('#frase span[data-frase=\"1\"][data-fase=\"actual\"]')", timeout=12000)
        wait_recording(page, False, timeout=5000)
        check(
            len(state["intents"]) == 2 and state["intents"][1][0] == "s0_retry",
            f"autostop-retry: middle-word retry auto-stopped mic and completed sentence 0 ({state['intents']})",
        )
        shot(page, "autostop-1-middle-retry.png")

        # 3) Sentence 1: 0 confirmed words -> full-sentence retry (all 8 words pending)
        page.wait_for_timeout(700)
        state["phase"] = "s1_zero"
        toggle_mic(page, False)
        wait_recording(page, True)
        page.wait_for_timeout(800)
        with page.expect_response("**/api/llegir/intent", timeout=10000):
            toggle_mic(page, False)
        wait_recording(page, False)
        page.wait_for_function("document.querySelectorAll('#frase span[data-frase=\"1\"].pendent').length === 8", timeout=5000)

        # 4) Full-sentence retry: DO NOT tap mic to stop! 1st preview skips "estava", 2nd rescues it -> auto-stop!
        state["phase"] = "s1_full_retry"
        toggle_mic(page, False)
        wait_recording(page, True)
        deadline = 6000
        while state["s1_previews"] < 1 and deadline > 0:
            page.wait_for_timeout(150)
            deadline -= 150
        page.wait_for_timeout(800)
        check(
            page.get_attribute("#llegeix", "aria-pressed") == "true" and len(state["intents"]) == 3,
            f"autostop-retry: full-sentence retry with skipped middle word does not prematurely auto-stop (previews={state['s1_previews']}, intents={len(state['intents'])})",
        )
        page.wait_for_function(
            "(b => !b.disabled && b.getAttribute('aria-disabled') !== 'true')(document.querySelector('button.passa.endavant'))",
            timeout=12000,
        )
        wait_recording(page, False, timeout=5000)
        check(
            len(state["intents"]) == 4 and state["intents"][3][0] == "s1_full_retry",
            f"autostop-retry: full-sentence retry auto-stopped mic and unlocked page ({state['intents']})",
        )
        check(not errors, f"autostop-retry: zero console/JS errors ({errors[:3]})")
        shot(page, "autostop-2-full-retry.png")
    finally:
        ctx.close()
        br.close()
        try:
            os.unlink(wav_path)
        except OSError:
            pass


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
                run_middle_omission_retry(br, url, mobile, check, shot)
                run_targeted_retry(br, url, mobile, check, shot)
                run_half_missed_gradual_retry(br, url, mobile, check, shot)
                run_live_kept_retry(br, url, mobile, check, shot)
                run_stalls_and_asr_failures(br, url, mobile, check, shot)
            br.close()
            run_autostop_retry_check(pw, a.chromium, url, check, shot)
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader retry: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
