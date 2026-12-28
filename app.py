"""Локальный сервер LightRecSystem."""
import argparse
import csv
import io
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

import data
from engine import Recommender

WEB = Path(__file__).with_name("web")
ASSETS = {"": ("index.html", "text/html"), "app.js": ("app.js", "text/javascript"),
          "style.css": ("style.css", "text/css")}


class Handler(BaseHTTPRequestHandler):
    def reply(self, content, mime="application/json", status=200):
        if not isinstance(content, bytes):
            content = json.dumps(content, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if mime == "text/csv":
            self.send_header("Content-Disposition", 'attachment; filename="recommendations.csv"')
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        url = urlsplit(self.path)
        key = url.path.lstrip("/")
        if key in ASSETS:
            filename, mime = ASSETS[key]
            return self.reply((WEB / filename).read_bytes(), mime)
        if key not in ("api", "export"):
            return self.reply({"error": "Нет такой страницы"}, status=404)
        try:
            q = {k: v[-1] for k, v in parse_qs(url.query).items()}
            names, matrix = data.read()
            u, k = int(q.get("u", 0)), int(q.get("k", 3))
            t, cutoff = float(q.get("t", .4)), float(q.get("cut", .85))
            minimum, budget = float(q.get("min", 0)), int(q.get("budget", 0))
            mode = q.get("mode", "hybrid")
            if (not 0 <= u < len(names) or not 1 <= k <= 100 or not 0 <= t <= 1
                    or not 0 <= cutoff <= 1 or not 0 <= minimum <= 5 or budget < 0
                    or mode not in ("user", "item", "hybrid", "average")):
                raise ValueError
        except (ValueError, OverflowError):
            return self.reply({"error": "Проверьте профиль, пороги, число соседей и цену."}, status=400)
        model = Recommender(matrix)
        result = []
        for rec in model.rank(u, mode, k, t):
            product = data.PRODUCTS[rec["index"]]
            if (not budget or product[3] <= budget) and (not q.get("cat") or product[1] == q["cat"]):
                result.append(rec)
        if key == "export":
            buf = io.StringIO()
            writer = csv.writer(buf, delimiter=";")
            writer.writerow(["Место", "Товар", "Цена", "Метод", "Прогноз", "КУ"])
            for rank, rec in enumerate(result, 1):
                item = data.PRODUCTS[rec["index"]]
                writer.writerow([rank, item[0], item[3], rec["source"],
                                 round(rec["score"], 4), round(rec["ku"], 4)])
            return self.reply(buf.getvalue().encode("utf-8-sig"), "text/csv")
        self.reply(dict(names=names, products=data.PRODUCTS, matrix=matrix,
                        avg=model.avg, pop=model.pop, results=result,
                        analysis=model.analysis(cutoff, minimum)))

    def do_POST(self):
        if self.path not in ("/rate", "/profile"):
            return self.reply({"error": "Нет такой операции"}, status=404)
        host = self.headers.get("Host", "")
        if (host not in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}")
                or self.headers.get("Origin") not in (None, "http://" + host)
                or self.headers.get_content_type() != "application/json"):
            return self.reply({"error": "Недопустимый запрос"}, status=403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2048:
                raise ValueError
            post = json.loads(self.rfile.read(size))
            if self.path == "/profile" and isinstance(post["name"], str):
                return self.reply(dict(u=data.create(post["name"])))
            if self.path != "/rate" or any(type(post[x]) is not int for x in ("u", "i", "r")):
                raise ValueError
            data.rate(post["u"], post["i"], post["r"])
            self.reply({"ok": True})
        except (KeyError, ValueError, TypeError) as e:
            self.reply({"error": str(e) or "Некорректный запрос"}, status=400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    data.initialize()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as app:
        print(f"Откройте http://127.0.0.1:{app.server_port} в браузере", flush=True)
        try:
            app.serve_forever()
        except KeyboardInterrupt:
            pass
