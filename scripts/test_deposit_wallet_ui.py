"""Browser smoke for the admin deposit-wallet form against a local fake API."""
import json
import os
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ADMIN = Path(__file__).resolve().parents[1] / "apps" / "admin"

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def respond(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path == "/api/auth/login":
            self.respond({"access_token": "test-access", "refresh_token": "test-refresh", "expires_in": 3600})
        else:
            self.respond({}, 404)

    def do_GET(self):
        if self.path == "/api/auth/me":
            self.respond({"id": 1, "role": "superworker", "office_id": 1, "full_name": "Test Admin"})
        elif self.path == "/api/admin/offices":
            self.respond({"items": [{"id": 1, "name": "Oficina de prueba", "is_active": True}]})
        elif self.path == "/api/admin/deposit-wallets":
            self.respond({"items": []})
        else:
            self.respond({}, 404)

api = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=api.serve_forever, daemon=True).start()
env = {**os.environ, "API_INTERNAL_URL": f"http://127.0.0.1:{api.server_port}", "PORT": "3334", "ADMIN_COOKIE_SECURE": "false"}
server = subprocess.Popen(["node", "node_modules/next/dist/bin/next", "start"], cwd=ADMIN, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        for _ in range(40):
            try:
                page.goto("http://127.0.0.1:3334/admin/login", timeout=1000)
                break
            except Exception:
                time.sleep(0.25)
        page.get_by_label("Correo del equipo").fill("admin@example.com")
        page.get_by_label("Contraseña").fill("synthetic-test-password")
        page.get_by_role("button", name="Entrar al back-office").click()
        page.goto("http://127.0.0.1:3334/admin/deposit-wallets")
        expect(page.get_by_role("heading", name="Wallets de depósito")).to_be_visible()
        currency = page.locator(".admin-deposit-create select[name=currency]")
        network = page.locator(".admin-deposit-create select[name=network]")
        expect(network).to_have_value("TRC20")
        currency.select_option("BTC")
        expect(network).to_have_value("BITCOIN")
        assert network.locator("option").all_text_contents() == ["BITCOIN"]
        currency.select_option("ETH")
        assert network.locator("option").all_text_contents() == ["ERC20", "ARBITRUM", "OPTIMISM", "BASE"]
        assert page.locator(".admin-deposit-create input[name=address]").is_editable()
        assert page.locator(".admin-deposit-create input[name=label]").get_attribute("required") is None
        page.set_viewport_size({"width": 1600, "height": 1000})
        page.screenshot(path=str(ADMIN.parent.parent.parent / "wallet-preview.png"), full_page=True)
        browser.close()
    print("PASS: wallet form renders, BTC and ETH networks change, address editable, label optional")
finally:
    server.terminate()
    server.wait(timeout=10)
    api.shutdown()
