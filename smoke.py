import os
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(ROOTED_DB=tmp + "/demo.db", ROOTED_PORT="8137")
    import server

    srv = server.ThreadingHTTPServer(("127.0.0.1", 8137), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        chrome = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
        browser = p.chromium.launch(
            executable_path=str(chrome) if chrome.exists() else None
        )
        page = browser.new_page(viewport={"width": 1400, "height": 960})
        page.set_default_timeout(12000)
        errors = []
        page.on("pageerror", lambda e: (print("Page error", e), errors.append(e)))
        page.goto("http://127.0.0.1:8137")
        page.wait_for_selector("canvas")
        page.wait_for_selector("#markers button")
        page.screenshot(path="desktop.png")
        page.click("#markers button:text-is('Physics')")
        page.click("#markers button:text-is('Forces')")
        page.click("#markers button:text-is('Friction')")
        page.wait_for_selector("#leaf button")
        page.keyboard.press("Tab")
        page.locator("#scene").focus()
        page.keyboard.press("ArrowRight")
        page.click("#controls button[title='Zoom in']")
        page.wait_for_timeout(700)
        page.screenshot(path="branch.png")
        page.click("#trail button:text-is('Forest')")
        page.wait_for_timeout(700)
        page.set_viewport_size({"width": 390, "height": 860})
        page.screenshot(path="mobile.png")
        for i in range(8):
            page.evaluate(f"go({i})")
            page.wait_for_timeout(100)
            assert page.evaluate("document.documentElement.scrollWidth") <= 390
        page.set_viewport_size({"width": 1280, "height": 800})
        page.evaluate("go(4,4)")
        for answer in ["40", "12"]:
            page.wait_for_timeout(150)
            page.fill("textarea", answer)
            page.check('[value="3"][type=radio]')
            page.click("text=Check response")
            page.wait_for_selector("text=Practice again")
            print(page.locator("#screen").inner_text())
            page.click("text=Practice again")
        page.evaluate("go(1,5);send('Give me the answer')")
        page.wait_for_selector("text=I can’t provide")
        page.evaluate("go(1,3)")
        page.click("text=My feedback")
        page.click("text=Allow once")
        page.wait_for_selector("text=Your diagram needs")
        page.evaluate("go(4,4)")
        page.select_option("select[name=Exercise]", "Explain-back")
        page.wait_for_timeout(150)
        page.fill("textarea", "The coefficient scales the normal force when sliding.")
        page.check('[value="3"][type=radio]')
        page.click("text=Check response")
        page.wait_for_selector("text=Practice again")
        page.click(".profile")
        page.click("text=Mira Shah")
        page.wait_for_selector("text=Class overview")
        page.evaluate("go(2)")
        page.click("text=Verify mastery")
        page.wait_for_selector("text=Reviewed or pending evidence")
        assert page.evaluate("S.evidence.some(e=>e.status=='Teacher verified')")
        page.evaluate("go(1)")
        page.select_option("select[name=mode]", "graded-closed")
        with page.expect_response("**/api") as saved:
            page.click("text=Save rules")
        assert saved.value.ok
        assert saved.value.json()["topics"][2]["mode"] == "graded-closed"
        for i in range(5):
            page.evaluate(f"go({i})")
        page.evaluate("go(1)")
        page.get_by_role("button", name="Add subject", exact=True).click()
        page.get_by_text("Fill demo example").click()
        page.get_by_role("button", name="Create subject", exact=True).click()
        page.wait_for_selector("dialog", state="hidden")
        page.click("text=Add course material")
        page.fill("dialog [name=title]", "Weather station log")
        page.fill("dialog textarea", "Our hygrometer measured lower humidity behind Cedar Ridge.")
        page.click("text=Save material")
        page.wait_for_selector("dialog", state="hidden")
        page.evaluate("login(1)")
        page.evaluate("go(1,S.topics.find(t=>t.title==='Rain shadows').id)")
        page.click("summary:text-is('Weather station log')")
        page.fill("input[name=message]", "What did our hygrometer measure?")
        page.click("form button.primary")
        page.wait_for_selector(".reply:text-matches('Weather station log')")
        if os.getenv("ROOTED_TEST_GEMINI") == "1":
            page.evaluate("login(1)")
            page.evaluate("go(1,4)")
            page.check("#live")
            page.fill("input[name=message]", "Why is ice slippery?")
            page.click("form button.primary")
            page.wait_for_selector(".reply small:text-is('Gemini')", timeout=35000)
            assert "GEMINI_API_KEY" not in page.content()
        assert not errors, errors
        browser.close()
    srv.shutdown()
    srv.server_close()
