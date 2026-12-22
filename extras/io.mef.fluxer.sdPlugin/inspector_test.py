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
        page.click("#auth")
        assert page.evaluate("sent.at(-1).payload.login")
        page.evaluate("""()=>socket.onmessage({data:JSON.stringify({payload:{
        status:"Connected to Fluxer",connected:true,shortcut:"Ctrl+Shift+M",
        channels:[{name:"Team",id:"34"}]}})})""")
        assert not page.locator("#auth").is_visible()
        if action["UUID"].endswith(".message"):
            page.locator("input").first.fill("34")
            page.locator("input").last.fill("Hi")
            assert page.evaluate("sent.at(-1).payload.text") == "Hi"
        if action["UUID"].endswith(".status"):
            page.locator("select").select_option("idle")
            assert page.evaluate("sent.at(-1).payload.status") == "idle"
    assert not errors, errors
    browser.close()
    print("PASS: all 10 Fluxer property inspectors")
