import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from chatbot import Chatbot


WEB_DIRECTORY = Path(__file__).resolve().parent.parent
MAX_MESSAGE_LENGTH = 2000
MAX_REQUEST_SIZE = 16_384
HOST = "127.0.0.1"
PORT = 8000
bot = Chatbot("PyBot")


class ChatRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIRECTORY), **kwargs)

    def end_headers(self):
        origin = self.headers.get("Origin")
        if self._is_loopback_origin(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        super().end_headers()

    @staticmethod
    def _is_loopback_origin(origin):
        if not origin:
            return False

        try:
            parsed_origin = urlsplit(origin)
        except ValueError:
            return False

        return (
            parsed_origin.scheme in {"http", "https"}
            and parsed_origin.hostname in {"localhost", "127.0.0.1", "::1"}
            and parsed_origin.username is None
            and parsed_origin.password is None
        )

    def do_GET(self):
        if urlsplit(self.path).path == "/api/hello":
            self.send_json(
                200,
                {"name": bot.name, "greeting": bot.greeting()},
            )
            return
        super().do_GET()

    def do_OPTIONS(self):
        if urlsplit(self.path).path != "/api/chat":
            self.send_json(404, {"error": "Not found."})
            return

        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "600")
        self.end_headers()

    def do_POST(self):
        if urlsplit(self.path).path != "/api/chat":
            self.send_json(404, {"error": "Not found."})
            return

        content_length = self.headers.get("Content-Length")
        if content_length is None:
            self.send_json(411, {"error": "A request body is required."})
            return

        try:
            request_size = int(content_length)
        except ValueError:
            self.send_json(400, {"error": "Invalid content length."})
            return

        if request_size < 0 or request_size > MAX_REQUEST_SIZE:
            self.send_json(413, {"error": "The request is too large."})
            return

        try:
            payload = json.loads(self.rfile.read(request_size).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "Send a valid JSON request."})
            return

        if not isinstance(payload, dict) or not isinstance(payload.get("message"), str):
            self.send_json(400, {"error": "The request must include a message."})
            return

        message = payload["message"].strip()
        if not message:
            self.send_json(400, {"error": "Enter a message before sending."})
            return
        if len(message) > MAX_MESSAGE_LENGTH:
            self.send_json(
                413,
                {"error": "Messages must be 2000 characters or fewer."},
            )
            return

        is_exit = bot.should_exit(message)
        reply = "Goodbye!" if is_exit else bot.reply(message)
        self.send_json(
            200,
            {"name": bot.name, "reply": reply, "is_exit": is_exit},
        )

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main():
    server = ThreadingHTTPServer((HOST, PORT), ChatRequestHandler)
    print("PyBot website is running at http://{}:{}/".format(HOST, PORT))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping PyBot website.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
