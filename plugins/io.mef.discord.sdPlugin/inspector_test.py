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
        assert page.evaluate("sent.at(-1).payload.authorize")
        if action["UUID"].endswith((".stats", ".alerts")):
            assert page.evaluate("sent.at(-1).payload.alerts")
            page.locator("select").last.select_option("none")
            assert page.evaluate("sent.at(-1).payload.hold") == "none"
        if action["UUID"].endswith(".device"):
            page.locator("select").first.select_option("both")
            assert page.evaluate("sent.at(-1).payload.side") == "both"
            assert page.get_by_text("Browse", exact=True).last.is_visible()
        if action["UUID"].endswith(".voice"):
            page.get_by_text("Browse", exact=True).first.click()
            page.evaluate(
                """()=>socket.onmessage({data:JSON.stringify({payload:{list:'server',items:[['123','Example']]}})})"""
            )
            page.locator("body > select").select_option("123")
            assert page.evaluate("sent.at(-1).payload.server") == "123"
    assert not errors, errors
    browser.close()
    print("PASS: all property inspectors and server picker")
