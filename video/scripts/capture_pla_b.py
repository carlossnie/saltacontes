"""Record the live Saltacontes browser flows with a synthetic demo reader."""

import argparse
import json
import subprocess
import tempfile
import time
import wave
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


VIDEO = Path(__file__).resolve().parents[1]
TALE = "drac-petit"
STORY = "El drac vola per sobre del castell."
VIEWPORT = {"width": 960, "height": 720}
FPS = 30


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def frame():
    return round(time.monotonic() * FPS)


def record_reading(page, sentences, voice):
    page.goto("/static/llegir/index.html")
    page.locator("#frase span").first.wait_for()
    page.locator("#conte").select_option(TALE)
    expect(page.locator("#frase")).to_have_text(sentences[0]["text"])
    page.locator("summary").click()
    for sentence in sentences[:2]:
        page.locator("#text").fill(sentence["text"])
        page.locator("#escrit button").click()
        page.locator("#seguent").click()
    page.locator("summary").click()
    page.evaluate("window.scrollTo(0, 0)")
    page.locator("#llegeix").hover()
    start = frame()
    page.wait_for_timeout(1450)
    page.mouse.down()
    page.locator('#llegeix[aria-pressed="true"]').wait_for()
    speech = frame()
    with wave.open(str(voice)) as wav:
        page.wait_for_timeout(1000 * wav.getnframes() / wav.getframerate() + 300)
    with page.expect_response(lambda response: response.url.endswith("/api/llegir/intent")) as reading:
        page.mouse.up()
    result = reading.value.json()
    if not result.get("llegida") or not result.get("escena"):
        raise RuntimeError("Whisper did not recognise the Matxa reading")
    page.locator("#frase .ok").first.wait_for()
    scene = frame()
    page.wait_for_timeout(3600)
    with page.expect_response(lambda response: response.url.endswith("/api/llegir/pista")) as hint:
        page.locator("#frase").get_by_text("bosc.", exact=True).click()
    translation = hint.value.json()
    if translation.get("via") != "model" or not translation.get("traduccio"):
        raise RuntimeError("Expected a SalamandraTA hint from the live gateway")
    page.locator(".bombolla").wait_for()
    translated = frame()
    page.wait_for_timeout(3800)
    return start, frame(), {"veu": speech - start, "escena": scene - start, "pista": translated - start,
                            "traduccio": translation["traduccio"]}


def record_writing(page):
    page.goto("/static/escriure/index.html")
    field = page.locator("#text")
    field.fill("")
    start = frame()
    page.wait_for_timeout(800)
    field.press_sequentially(STORY, delay=64)
    page.wait_for_timeout(1200)
    submitted = frame()
    with page.expect_response(lambda response: response.url.endswith("/api/escriure/escenes")) as writing:
        page.locator("#form button").click()
    result = writing.value.json()
    if not any(action["qui"] == "drac" and action["fa"] == "volar"
               and action["relacio"] == "sobre" and action["desti"] == "castell"
               for scene in result["escenes"] for action in scene["accions"]):
        raise RuntimeError("The scene script did not include the dragon's flight over the castle")
    page.locator("#escenari .actor").first.wait_for()
    animated = frame()
    page.wait_for_timeout(4900)
    return start, frame(), {"enviat": submitted - start, "animacio": animated - start}


def capture(browser, base_url, staging, name, record, voice=None):
    context = browser.new_context(base_url=base_url, viewport=VIEWPORT,
                                  record_video_dir=staging, record_video_size=VIEWPORT)
    context.add_init_script("localStorage.setItem('llengua', 'uk')")
    origin = frame()
    try:
        page = context.new_page()
        recording = page.video
        start, end, marks = record(page)
    finally:
        context.close()

    duration = end - start
    inputs = []
    if voice:
        delay = round(marks["veu"] * 1000 / FPS)
        inputs = ["-i", voice, "-af", f"volume=12dB,adelay={delay}:all=1,apad", "-c:a", "aac"]
    # Playwright can stop between output frames. Hold the final image through the cut.
    ffmpeg("-ss", (start - origin) / FPS, "-i", recording.path(), *inputs,
           "-vf", f"fps={FPS},tpad=stop_mode=clone:stop_duration=0.25",
           "-t", duration / FPS, "-c:v", "libx264", "-crf", 21, "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", staging / f"{name}.mp4")
    return {"durada": duration, **marks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Local Saltacontes server with live AINA providers")
    args = parser.parse_args()
    if urlparse(args.url).hostname not in ("localhost", "127.0.0.1", "::1"):
        parser.error("Use a local Saltacontes server")

    with tempfile.TemporaryDirectory() as temp_dir, sync_playwright() as playwright:
        staging = Path(temp_dir)
        api = playwright.request.new_context(base_url=args.url)
        providers = api.get("/api/estat").json()["models"]
        if any(providers[model] == "mock" for model in ("asr", "mt", "tts")):
            parser.error("The recording needs live Whisper, SalamandraTA and Matxa")
        sentences = api.get(f"/api/llegir/contes/{TALE}").json()["frases"]
        raw_voice = staging / "matxa.wav"
        response = api.post("/api/tts", data={"text": sentences[2]["text"]})
        if not response.ok:
            raise RuntimeError(f"Matxa request failed with HTTP {response.status}")
        raw_voice.write_bytes(response.body())
        voice = staging / "mic.wav"
        ffmpeg("-i", raw_voice, "-af", "adelay=350:all=1", "-ac", "1", "-ar", "48000", voice)

        with playwright.chromium.launch(args=[
            "--use-fake-device-for-media-stream",
            "--use-fake-ui-for-media-stream",
            f"--use-file-for-fake-audio-capture={voice}",
        ]) as browser:
            reading = capture(browser, args.url, staging, "llegir",
                              lambda page: record_reading(page, sentences, voice), voice)
            writing = capture(browser, args.url, staging, "escriure", record_writing)

        assets = VIDEO / "public" / "pla-b"
        assets.mkdir(exist_ok=True)
        for name in ("llegir.mp4", "escriure.mp4"):
            (assets / name).write_bytes((staging / name).read_bytes())
        timeline = VIDEO / "src" / "conte" / "pla-b" / "timeline.json"
        timeline.parent.mkdir(exist_ok=True)
        timeline.write_text(json.dumps({"llegir": reading, "escriure": writing}, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")


if __name__ == "__main__":
    main()
