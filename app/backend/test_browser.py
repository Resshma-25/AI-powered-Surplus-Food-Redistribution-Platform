"""Run as a standalone process with a disposable MySQL server and a built frontend."""
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import time
import uvicorn
from playwright.sync_api import sync_playwright
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from alembic import command
from alembic.config import Config
from db import engine
import documents
from main import app


if __name__ == "__main__":
    if engine.url.host != "127.0.0.1" or engine.url.port != 33791:
        raise RuntimeError("Expected disposable test instance")
    command.upgrade(Config("alembic.ini"), "head")
    from test_accounts import test_accounts
    test_accounts()
    dist = Path("../frontend/dist").resolve()
    app.mount("/assets", StaticFiles(directory=dist / "assets"))

    @app.get("/{route:path}")
    def page(route: str):
        return FileResponse(dist / "index.html")

    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        documents.ROOT = Path(tmp)
        server = uvicorn.Server(uvicorn.Config(app, port=18782, log_level="warning"))
        Thread(target=server.run, daemon=True).start()
        for _ in range(100):
            if server.started:
                break
            time.sleep(.05)
        assert server.started
        browser = pw.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width":390,"height":844})
        page.set_default_timeout(20000)
        page.on("pageerror", lambda e: print(str(e)))
        page.goto("http://127.0.0.1:18782/")
        page.get_by_role("heading",name="How it works",exact=True).wait_for()
        for width in (390,768,1440):
            page.set_viewport_size({"width":width,"height":920})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
            page.screenshot(path=f".venv/home-{width}.png")
            for section in ("home","about-us","how","impact","assistant","contact"):
                if width<1141:
                    page.get_by_role("button",name="Menu",exact=True).click()
                page.locator(f'.fr-links a[href="#{section}"]').click()
                page.wait_for_url("**/#"+section)
                assert page.locator("#"+section).count()==1
        assert page.locator(".fr-impact strong").count()==4
        page.get_by_text("Explore AI Assistant").click()
        page.get_by_text("Close chat",exact=True).count()
        page.get_by_role("button",name="Close chat").click()
        for label in ("Privacy policy","Terms and conditions"):
            page.get_by_role("button",name=label).click()
            page.locator(".fr-info").wait_for()
        urls=page.locator(".landing a").evaluate_all("links=>[...new Set(links.map(a=>a.href).filter(url=>!url.includes('#')&&url.startsWith(location.origin)))]")
        for url in urls:
            page.goto(url)
            page.locator("form").wait_for() if "/register" in url or "/login" in url else page.locator("main").wait_for()
        page.set_viewport_size({"width":390,"height":844})
        page.goto("http://127.0.0.1:18782/")
        page.locator(".fr-hero").get_by_text("Join as Volunteer").click()
        page.get_by_role("button", name="Volunteer").click()
        for key, value in dict(full_name="Test Volunteer", phone="+919999999999",
                               email="browser@example.com", password="Example phrase 124",
                               address="Mumbai", service_area="South", availability="Sunday",
                               transport="Bike").items():
            page.locator(f"[name={key}]").fill(value)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_text("Create account").click()
        page.get_by_text("Volunteer dashboard").wait_for()
        page.get_by_role("button",name="Pickups",exact=True).click()
        page.get_by_text("No requests or assignments yet.").wait_for()
        page.get_by_role("button",name="Profile",exact=True).click()
        page.locator(".leaflet-container").wait_for()
        page.locator("[name=latitude]").fill("19.076")
        page.locator("[name=longitude]").fill("72.877")
        page.get_by_text("Save changes").click()
        page.get_by_text("Changes saved.").wait_for()
        page.reload()
        page.get_by_text("Sign out").click()
        page.set_viewport_size({"width":1280,"height":900})
        page.locator("[name=email]").fill("browser@example.com")
        page.locator("[name=password]").fill("Example phrase 124")
        page.locator("form button").click()
        page.get_by_text("Volunteer dashboard").wait_for()
        page.goto("http://127.0.0.1:18782/status")
        page.get_by_text("Connected", exact=True).wait_for()
        for role in ["ADMIN","NGO","FOOD_PROVIDER","VOLUNTEER"]:
            page.goto("http://127.0.0.1:18782/login")
            page.locator("[name=email]").fill(role.lower()+"@example.com")
            page.locator("[name=password]").fill("A test phrase 123")
            page.locator("form button").click()
            page.wait_for_url("**/dashboard/"+role)
            page.locator(".metrics").wait_for()
            page.get_by_role("button",name="Open AI assistant").click()
            page.get_by_role("button",name="How many meals were distributed this month?").click()
            page.locator(".reply").wait_for()
            assert "0 meals" in page.locator(".reply").inner_text()
        browser.close()
        server.should_exit = True
        print("Browser smoke passed")
