"""Run against a loopback build mounted at /omni-audit/ with HTTP Range support."""
import hashlib
import json
import os
from pathlib import Path
import sys
from urllib.request import build_opener, ProxyHandler, Request

import build
from playwright.sync_api import sync_playwright

base = f"http://127.0.0.1:{int(sys.argv[1])}/omni-audit/"
output = Path(sys.argv[2])
output.mkdir(exist_ok=True)
opener = build_opener(ProxyHandler({}))
lock = json.loads(Path(__file__).with_name("manifest.json").read_text())
pins = build.publications()
if pins:
    payload = {"index.html": build.read(build.WEB / "index.html")}
    build.add_publications(payload)
    lock.update({k: hashlib.sha256(v).hexdigest() for k, v in payload.items()})
for name, digest in lock.items():
    with opener.open(base + name) as reply:
        data = reply.read()
        assert reply.status == 200 and hashlib.sha256(data).hexdigest() == digest
        print(name, reply.headers.get_content_type(), len(data))
        if name in pins:
            assert reply.headers.get_content_type() == "application/pdf"
        if name.endswith(".mp4"):
            request = Request(base + name, headers={"Range": "bytes=12000000-12001023"})
            with opener.open(request) as part:
                assert part.status == 206 and part.read() == data[12000000:12001024]
                print("Range", part.status)

with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path=os.environ.get("CHROME"))
    print("Chromium", browser.version)
    for width in (1440, 390, 320, 768, 900):
        page = browser.new_page(viewport={"width": width, "height": 900},
                                is_mobile=width < 500, has_touch=width < 500,
                                reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.status) if r.status >= 400 else None)
        page.set_default_timeout(12000)
        page.goto(base)
        page.screenshot(path=output / f"{width}.png", full_page=True)
        assert page.evaluate("document.body.scrollWidth") == width
        assert page.evaluate("document.querySelector('video').paused")
        assert page.locator("#jump [data-t]").count() == 34
        assert page.locator("#jump [data-t]:visible").count() == 9
        assert page.locator('a[href$=".pdf"]').count() == len(pins)
        for name in pins:
            with page.expect_download() as doc:
                page.locator(f'a[download][href="{name}"]').click()
            assert hashlib.sha256(doc.value.path().read_bytes()).hexdigest() == pins[name]
        page.locator("summary").focus()
        page.keyboard.press("Enter")
        assert "32.94" in page.locator("table").inner_text()
        assert "34.92" in page.locator("table").inner_text()
        assert "36 environmental sound pairs and 108 synthetic beep-count pairs" in page.locator("details").inner_text()
        for source, count in (("embedded", 5), ("separate", 423), ("embedded", 5)):
            page.locator(f'label[for="{source}"]').click()
            assert page.locator("fieldset strong:visible").inner_text() == f"{count} of 432"
            assert page.evaluate("document.documentElement.scrollWidth") == width
            if source == "separate" or not (output / f"study-{width}-{source}.png").exists():
                page.locator("details").screenshot(path=output / f"study-{width}-{source}.png")
        print(width, "Study P 5 -> 423 -> 5, PDF downloads", len(pins))
        page.locator("summary").focus()
        page.keyboard.press("Enter")
        page.evaluate("scrollTo(0,0)")
        page.get_by_text("All chapters").click()
        assert page.locator("[data-t]:visible").count() == 34
        page.get_by_text("Fewer chapters").click()
        assert page.evaluate("""Array.from(document.links).every(a =>
            !a.hash || document.querySelector(a.hash))""")
        print(width, "layout and keyboard OK")
        if width in (1440, 390):
            page.locator('[data-t="0"]').click()
            page.wait_for_function("location.hash==='#film39' && document.querySelector('video').currentTime>.1")
            page.evaluate("document.querySelector('video').pause()")
            if width == 1440:
                box = page.locator("video").bounding_box()
                y = box["y"] + box["height"] - 22
                page.mouse.move(box["x"] + 28, y)
                page.mouse.down()
                page.mouse.move(box["x"] + box["width"] * .6, y, steps=12)
                page.mouse.up()
                page.wait_for_function("document.querySelector('video').currentTime>210")
                print("Native seek bar drag OK")
            page.goto(base + "?start=328#film39")
            page.evaluate("window.v=document.querySelector('video'); v.textTracks[0].mode='showing'")
            page.wait_for_function("v.readyState>=2 && v.currentTime===328 && v.duration===476 && v.textTracks[0].cues?.length===26")
            page.reload()
            page.evaluate("window.v=document.querySelector('video'); v.textTracks[0].mode='showing'")
            page.wait_for_function("v.readyState>=2 && v.currentTime===328")
            page.get_by_text("All chapters").click()
            page.locator('[data-t="415"]').click()
            page.wait_for_function("v.currentTime>=415 && !v.paused")
            page.evaluate("v.pause();v.currentTime=415")
            page.wait_for_function("v.currentTime===415 && !v.seeking")
            page.go_back()
            page.wait_for_function("v.currentTime===328 && !v.seeking")
            page.go_forward()
            page.wait_for_function("v.currentTime===415 && !v.seeking")
            page.locator("video").focus()
            page.keyboard.press("Space")
            page.wait_for_function("v.textTracks[0].activeCues[0]?.text.includes('bell') && !v.paused")
            page.evaluate("v.pause()")
            page.screenshot(path=output / f"caption-{width}.png")
            for t in (0, 88, 238, 450, 475):
                page.evaluate("t => {v.currentTime=t}", t)
                page.wait_for_function("!v.seeking && v.readyState>=2 && v.videoWidth===1920")
                page.evaluate("v.play()")
                page.wait_for_function("t => v.currentTime > t + .1", arg=t)
                page.evaluate("v.pause()")
            page.evaluate("v.play()")
            page.wait_for_function("v.ended")
            with page.expect_download() as download:
                page.get_by_text("Download MP4 ↓").click()
            assert hashlib.sha256(download.value.path().read_bytes()).hexdigest() == lock["media/film39.mp4"]
            page.goto(base + "#film38")
            assert page.locator("#legacy").is_visible()
            print(width, "deep links, history, playback, captions, EOF and download OK")
        assert not errors, errors
        page.close()
    browser.close()
