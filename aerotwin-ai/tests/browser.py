"""Run against the built UI and API using a dedicated test database."""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as tool:
    browser = tool.chromium.launch(
        executable_path=os.getenv("CHROME_BIN") or None,
        args=[
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
        ],
    )
    context = browser.new_context(viewport={"width": 1440, "height": 1000})
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://localhost:3000")
    page.get_by_label("Operator passphrase").fill("invalid-test-input")
    page.get_by_text("Open control room").click()
    expect(page.locator("p[role=alert]")).to_contain_text("Incorrect passphrase")
    page.get_by_label("Operator passphrase").fill(os.environ["OPERATOR_PASSWORD"])
    page.get_by_text("Open control room").click()
    expect(page.get_by_text("Stream connected")).to_be_visible()
    expect(page.locator("canvas")).to_be_visible()
    page.wait_for_function(
        "document.querySelector('canvas')?.getContext('webgl2')?.getParameter(7938)"
    )
    page.get_by_role("button", name="Trigger conflict").click()
    expect(
        page.get_by_text("Two synthetic stand requests", exact=False)
    ).to_be_visible()
    page.get_by_role("button", name="Withdraw request").click()
    page.get_by_role("button", name="Start", exact=True).click()
    page.wait_for_timeout(2500)
    page.get_by_role("button", name="Pause", exact=True).click()
    page.get_by_role("button", name="Flights", exact=True).click()
    page.get_by_label("Search flights").fill("SIM-100")
    expect(page.locator("tbody tr")).to_have_count(1)
    page.get_by_role("button", name="SIM-100").click()
    page.get_by_role("button", name="Delay turnaround 5 min").click()
    expect(page.get_by_text("5 min delay", exact=False)).to_be_visible()
    page.get_by_role("button", name="Surface", exact=True).click()
    page.get_by_label("Reset camera").click()
    page.get_by_label("Toggle day or night").click()
    page.wait_for_timeout(1200)
    out = Path(os.environ.get("SCREENSHOT_DIR", "docs"))
    out.mkdir(exist_ok=True, parents=True)
    page.screenshot(path=str(out / "control-room.png"))
    fps = page.evaluate(
        """() => new Promise(resolve => {const times=[]; function frame(t){times.push(t);if(times.length===31)resolve(30000/(t-times[0]));else requestAnimationFrame(frame)}requestAnimationFrame(frame)})"""
    )
    print("Renderer frame counter:", page.locator(".fps").inner_text())
    print(
        "Browser requestAnimationFrame rate with WebGL surface visible:",
        round(fps, 1),
        "FPS",
    )
    # Select a mesh using a real raycast, then verify inspector feedback.
    box = page.locator("canvas").bounding_box()
    picked = False
    for fx, fy in [
        (0.50, 0.52),
        (0.52, 0.54),
        (0.55, 0.53),
        (0.48, 0.55),
        (0.49, 0.58),
        (0.50, 0.47),
        (0.45, 0.46),
        (0.43, 0.5),
    ]:
        page.mouse.click(box["x"] + fx * box["width"], box["y"] + fy * box["height"])
        if page.locator("aside h2").first.inner_text() != "Object details":
            picked = True
            break
    assert picked, "No 3D object selected by pointer"
    page.get_by_label("Reset camera").click()
    page.get_by_role("button", name="Show 2D").click()
    expect(page.locator("svg.surface")).to_be_visible()
    page.get_by_role("button", name="Scenarios", exact=True).click()
    page.get_by_role("button", name="Run comparison").click()
    expect(page.get_by_text("queued passengers", exact=True)).to_be_visible()
    page.get_by_role("button", name="Discard result").click()
    page.get_by_role("button", name="Monitoring", exact=True).click()
    page.get_by_role("button", name="Check services").click()
    expect(page.get_by_text("snapshot_read_ms", exact=False)).to_be_visible()
    page.get_by_role("button", name="Restart", exact=True).click()
    page.get_by_label("Simulation speed").select_option("2")
    page.get_by_role("button", name="Predictions", exact=True).click()
    page.get_by_role("button", name="Start", exact=True).click()
    expect(page.get_by_role("button", name="Predict delay", exact=True)).to_be_enabled(
        timeout=15000
    )
    page.get_by_role("button", name="Pause", exact=True).click()
    page.get_by_role("button", name="Predict delay", exact=True).click()
    expect(page.get_by_text("surface-wait-1", exact=False)).to_be_visible()
    page.get_by_role("button", name="Optimization", exact=True).click()
    page.get_by_role("button", name="Recommend stands", exact=True).click()
    page.get_by_role("button", name="Reject", exact=True).click()
    page.get_by_role("button", name="Recommend stands", exact=True).click()
    page.get_by_role("button", name="Approve", exact=True).click()
    page.get_by_role("button", name="Replay", exact=True).click()
    page.get_by_role("slider").fill("1")
    expect(page.get_by_text("IST · Frame 1", exact=False)).to_be_visible()
    for tab, heading in [
        ("Passengers", "Queue history"),
        ("Baggage", "Bag processing"),
        ("Equipment", "Ground service"),
    ]:
        page.get_by_role("button", name=tab, exact=True).click()
        expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
    assert not errors, errors
    print(
        "Browser flow passed: sign-in, WebSocket state, WebGL, conflict, start/pause, search, delay, day mode, 2D."
    )
    fallback_page = page.context.new_page()
    fallback_page.add_init_script(
        """const original=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(kind,...args){if(kind==='webgl'||kind==='webgl2'||kind==='experimental-webgl')return null;return original.call(this,kind,...args)}"""
    )
    fallback_page.goto("http://localhost:3000")
    expect(fallback_page.locator("svg.surface")).to_be_visible(timeout=15000)
    print("WebGL-denied browser automatically displayed the synchronized surface map.")
    browser.close()
