"""One delayed forwarding hop, scoped to a single synthetic GET."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from time import monotonic, sleep
from urllib.request import urlopen


class Proxy(BaseHTTPRequestHandler):
    def do_GET(self):
        with urlopen("http://api:8080/api/tickets", timeout=3) as response:
            body = response.read()
        sleep(.5)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)


with HTTPServer(("127.0.0.1", 9999), Proxy) as server:
    Thread(target=server.handle_request, daemon=True).start()
    start = monotonic()
    with urlopen("http://127.0.0.1:9999/", timeout=5) as response:
        response.read()
    print("Delayed round trip seconds", monotonic()-start)
