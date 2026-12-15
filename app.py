"""CitoNauta — servidor interactivo de uso personal, solo en 127.0.0.1."""
import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import threading
from urllib.parse import parse_qs, unquote, urlsplit
import webbrowser

from local_app.engine import ROOT, catalog
from local_app.progress import Progress
from local_app.laboratory import download, export_map, parameters, plot, visual_unit


PUBLIC = {"assets", "data", "ciencias-basicas", "biologicas-medicas", "ingenieria-biomedica",
          "gestion-etica-comunicacion", "evaluaciones", "mapa", "catalogo"}
EXTENSIONS = {".html", ".js", ".css", ".woff2", ".webp", ".svg", ".png", ".jpg",
              ".jpeg", ".gif", ".json", ".ico", ".csv", ".pdf", ".txt", ".xml"}
INJECT = """<link rel="stylesheet" href="/assets/css/missions.css">
<script src="/assets/js/missions.js" defer></script>
"""


LAB_ASSETS = """<link rel="stylesheet" href="/assets/css/laboratory.css">
<script src="/assets/js/laboratory.js" defer></script>
"""
DOWNLOADS = {"py": "text/x-python", "csv": "text/csv", "svg": "image/svg+xml"}


class LocalHandler(BaseHTTPRequestHandler):
    def respond(self, status, content, mime="application/json; charset=utf-8", filename=None):
        if not isinstance(content, bytes):
            content = json.dumps(content, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(content)

    def allowed(self):
        port = self.server.server_port
        host = self.headers.get("Host", "")
        return (host in (f"127.0.0.1:{port}", f"localhost:{port}") and
                self.headers.get("Origin", "http://" + host) == "http://" + host and
                (self.headers.get("Sec-Fetch-Site", "") != "cross-site" or
                 (self.command == "GET" and self.headers.get("Sec-Fetch-Mode") == "navigate")))

    def fail(self, status):
        self.respond(status, {"error": HTTPStatus(status).phrase})

    def do_GET(self):
        if not self.allowed():
            return self.fail(403)
        target = urlsplit(self.path)
        path = unquote(target.path)
        state = self.server.progress
        if path.startswith("/api/"):
            try:
                query = parse_qs(target.query)
                if path == "/api/mapa":
                    return self.respond(200, state.summary())
                if path == "/api/laboratorio":
                    info = state.catalog[query["key"][0]]
                    return self.respond(200, visual_unit(info["key"], info["path"], info["manual"]))
                if path == "/api/grafica":
                    return self.respond(200, plot(*parameters(query)))
                if path == "/api/mapa-conceptos":
                    info = state.catalog[query["key"][0]]
                    fmt = query["format"][0]
                    mime = DOWNLOADS[fmt]
                    filename = "mapa_" + info["key"].replace("/", "_") + "." + fmt
                    return self.respond(200, export_map(info, fmt), mime, filename)
                if path == "/api/exportar":
                    name, value, ref = parameters(query)
                    fmt = query["format"][0]
                    mime = DOWNLOADS[fmt]
                    data = download(name, value, ref, fmt)
                    return self.respond(200, data, mime, f"citonauta_{name}_{value}.{fmt}")
                if path == "/api/unidad":
                    return self.respond(200, state.unit(query["key"][0]))
                if path == "/api/mision":
                    card = state.packet(query["key"][0], int(query["topic"][0]), int(query["step"][0]))
                    return self.respond(200, card)
            except (KeyError, ValueError):
                return self.fail(400)
            return self.fail(404)

        if path in {"/misiones", "/misiones/"}:
            file = ROOT / "local_app" / "missions.html"
        else:
            if "\\" in path or ":" in path or "\0" in path:
                return self.fail(404)
            parts = path.strip("/").split("/")
            if any(part.startswith(".") for part in parts):
                return self.fail(404)
            if path not in {"/", "/index.html", "/404.html", "/robots.txt", "/sitemap.xml"} and parts[0] not in PUBLIC:
                return self.fail(404)
            file = ROOT.joinpath(*parts).resolve()
            if file.is_dir():
                if not path.endswith("/"):
                    self.send_response(301)
                    self.send_header("Location", target.path + "/")
                    self.end_headers()
                    return
                file = (file / "index.html").resolve()
            if not file.is_relative_to(ROOT) or file.suffix not in EXTENSIONS or not file.is_file():
                return self.fail(404)
        data = file.read_bytes()
        if file.suffix == ".html":
            assets = INJECT
            if file.parent.name == "unidades" and file.stem.startswith("unidad-"):
                assets += LAB_ASSETS
            data = data.replace(b"</head>", assets.encode() + b"</head>", 1)
        mime = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        self.respond(200, data, mime + ("; charset=utf-8" if mime.startswith("text/") else ""))

    do_HEAD = do_GET

    def do_POST(self):
        if not self.allowed():
            return self.fail(403)
        if self.path != "/api/resolver":
            return self.fail(404)
        if self.headers.get_content_type() != "application/json":
            return self.fail(415)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                return self.fail(413)
            data = json.loads(self.rfile.read(length))
            if type(data["topic"]) is not int or type(data["step"]) is not int:
                return self.fail(400)
            result = self.server.progress.check(data["key"], data["topic"], data["step"], data["picks"])
        except (KeyError, ValueError, TypeError, RecursionError):
            return self.fail(400)
        self.respond(200, result)


def make_server(port, database):
    progress = Progress(database, catalog())
    server = ThreadingHTTPServer(("127.0.0.1", port), LocalHandler)
    server.progress = progress
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--database", type=Path, default=Path.home() / ".citonauta" / "progreso.sqlite3")
    parser.add_argument("--open", action="store_true", help="Abrir el sitio en el navegador")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}/"
    try:
        server = make_server(args.port, args.database)
    except OSError as exc:
        if args.open and exc.errno in (48, 98, 10048):
            print("El puerto está ocupado. Comprueba si CitoNauta ya está abierto.")
            webbrowser.open(url)
            return
        raise
    print(f"CitoNauta disponible en {url}\nProgreso en {args.database}\nCtrl+C para detener.", flush=True)
    with server:
        if args.open:
            threading.Timer(.3, webbrowser.open, args=[url]).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
