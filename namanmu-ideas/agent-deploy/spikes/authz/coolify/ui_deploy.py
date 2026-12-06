# Phase B UI path: log in to the Coolify UI with a headless browser, open an
# application, press Deploy, and record what the deployment page shows.
# usage: ui_deploy.py APP_PATH OUT_PREFIX     (APP_PATH = /project/<p>/environment/<e>/application/<a>)
import re, sys, time
from playwright.sync_api import sync_playwright

BASE = "http://nmm-coolify-vm:8000"
app_path, out = sys.argv[1], sys.argv[2]
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.goto(BASE + "/login")
    pg.fill("input[name=email]", "nmm@example.com")
    pg.fill("input[name=password]", "Nmm-spike-Passw0rd!")
    pg.click("button:has-text('Login')")
    pg.wait_for_load_state("networkidle")
    print("after login:", pg.url)
    if "/onboarding" in pg.url:  # first login: skip the onboarding wizard
        pg.click("button:has-text('Skip setup')")
        pg.wait_for_url(lambda u: "/onboarding" not in u, timeout=30000)
        pg.wait_for_load_state("networkidle")
        print("after skipping onboarding:", pg.url)
    pg.goto(BASE + app_path)
    pg.wait_for_load_state("networkidle")
    buttons = [t.strip() for t in pg.locator("button").all_inner_texts() if t.strip()]
    print("buttons:", buttons[:40])
    btn = pg.locator("button", has_text=re.compile(r"^\s*(Deploy|Redeploy)\s*$")).first
    print("clicking:", btn.inner_text().strip())
    btn.click()
    # Coolify navigates to the deployment page and streams the log there.
    deadline = time.time() + 180
    text = ""
    while time.time() < deadline:
        time.sleep(2)
        text = pg.locator("body").inner_text()
        if re.search(r"authorization denied|Deployment failed|Rolling update completed|Deployment is Finished", text):
            time.sleep(3)
            text = pg.locator("body").inner_text()
            break
    print("final url:", pg.url)
    pg.screenshot(path=f"/out/{out}.png", full_page=True)
    open(f"/out/{out}.txt", "w").write(text)
    m = re.search(r"authorization denied by plugin[^\n]*", text)
    print("denial shown in UI:", m.group(0)[:300] if m else None)
    b.close()
