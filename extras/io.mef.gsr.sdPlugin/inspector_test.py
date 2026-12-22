"""uv run --with playwright python inspector_test.py"""

import json
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium")
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.add_init_script("""
    window.sent=[];
    window.WebSocket=class {
      constructor(){window.socket=this; this.readyState=1}
      send(msg){sent.push(JSON.parse(msg))}
    }
    """)
    for action in json.loads(Path("assets/manifest.json").read_text())["Actions"]:
        page.goto((Path("assets") / action["PropertyInspectorPath"]).resolve().as_uri())
        page.evaluate(
            """action=>{
          connectElgatoStreamDeckSocket(123,'pi','registerPropertyInspector','{}',
            JSON.stringify({action,context:'key',payload:{settings:{}}}))
          socket.onopen()
        }""",
            action["UUID"],
        )
        assert page.evaluate("sent[0].event") == "registerPropertyInspector"
        page.evaluate(
            """()=>socket.onmessage({data:JSON.stringify({payload:{status:"replay",error:"",sources:{usb:"USB"}}})})"""
        )
        kind = action["UUID"].split(".")[-1]
        assert page.locator("output").text_content() == "replay"
        if kind in ("pause", "overlay", "reload"):
            assert page.locator("select").is_hidden()
        else:
            page.locator("select").select_option(index=1)
            assert page.evaluate("sent.at(-1).event") == "setSettings"
            if kind in ("mic", "talk"):
                assert page.evaluate("sent.at(-1).payload.source") == "usb"
    assert not errors, errors
    browser.close()
    print("PASS: all GPU Screen Recorder inspectors")
