"""Serve the PowerShell hint finder on the loopback address."""

import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import webbrowser

from assistant import CommandFinder, load_catalog


class HintHandler(BaseHTTPRequestHandler):
    def reply(self, status, kind, payload):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def json_reply(self, status, obj):
        payload = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.reply(status, "application/json; charset=utf-8", payload)

    def do_GET(self):
        if self.path == "/":
            self.reply(200, "text/html; charset=utf-8", self.server.page)
        elif self.path == "/examples":
            self.json_reply(200, self.server.examples)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/ask":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            query = data["query"]
            if not isinstance(query, str) or not 1 <= len(query.strip()) <= 500:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            self.json_reply(400, {"error": "Введи запит довжиною від 1 до 500 символів."})
            return
        result = self.server.finder.find(query)
        if result.entry is None:
            self.json_reply(200, {"entry": None})
            return
        self.json_reply(200, {"entry": {
            key: result.entry[key] for key in ("title", "command", "note")
        }})


def make_server(port):
    catalog = load_catalog()
    finder = CommandFinder(catalog)
    page = Path(__file__).with_name("index.html").read_bytes()
    server = HTTPServer(("127.0.0.1", port), HintHandler)
    server.finder = finder
    server.page = page
    server.examples = [{"title": item["title"], "query": item["examples"][0]} for item in catalog]
    return server


def main():
    parser = argparse.ArgumentParser(description="Відкрити підказувач PowerShell у браузері")
    parser.add_argument("--port", type=int, default=8765, help="порт локальної сторінки")
    parser.add_argument("--no-browser", action="store_true", help="тільки надрукувати адресу")
    args = parser.parse_args()
    try:
        server = make_server(args.port)
    except OSError as error:
        parser.exit(1, f"Не вдалося відкрити локальну сторінку: {error}\nСпробуй інший порт через --port.\n")
    with server:
        address = f"http://127.0.0.1:{server.server_port}/"
        print(f"Підказувач відкрито за адресою {address}  |  Ctrl+C для зупинки", flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
