#!/usr/bin/env python3
"""
server_launcher.py — Wrapper do dev_server.py para o App Desktop Editor (Tauri v2).

Permite iniciar o dev_server.py apontando para qualquer pasta de projeto (--root)
e servindo a interface do Editor a partir dos recursos empacotados (--web),
mantendo 100% da API transacional intacta (/api/db, /api/save, /api/validate,
/api/images/upload, /api/backups, etc.).
"""
from __future__ import annotations

import argparse
import os
import sys
from functools import partial
from http.server import ThreadingHTTPServer

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import db_tool as dbt          # noqa: E402
import image_tool as imgt      # noqa: E402
import dev_server as ds        # noqa: E402


def rebind_paths(project_root: str) -> None:
    root = os.path.abspath(project_root)

    # Rebind db_tool
    dbt.DB_PATH = os.path.join(root, "db.js")
    dbt.BACKUP_PATH = os.path.join(root, "db.backup.js")

    # Rebind image_tool
    imgt.ROOT = root
    imgt.DB_PATH = os.path.join(root, "db.js")
    imgt.ADAPTER_PATH = os.path.join(root, "db-adapter.js")
    imgt.ADAPTER_BACKUP = os.path.join(root, "db-adapter.backup.js")
    imgt.IMG_DIR = os.path.join(root, "images")
    imgt.TRANS_DIR = os.path.join(root, "images", "transformations")

    # Rebind dev_server
    ds.ROOT = root
    ds.DB_PATH = os.path.join(root, "db.js")
    ds.ADAPTER_PATH = os.path.join(root, "db-adapter.js")
    ds.FILTERS_PATH = os.path.join(root, "filters.js")
    ds.EXTRAS_PATH = os.path.join(root, "extras.js")
    ds.BACKUP_DIR = os.path.join(root, "_backups")
    ds.IMG_SCOPES = {
        "chars": os.path.join(root, "images"),
        "trans": os.path.join(root, "images", "transformations"),
        "worlds": os.path.join(root, "images", "worlds"),
    }
    ds.REV_FILES = {
        "db": ds.DB_PATH,
        "adapter": ds.ADAPTER_PATH,
        "filters": ds.FILTERS_PATH,
    }


def make_handler(web_dir: str, project_root: str):
    class DesktopEditorHandler(ds.DevHandler):
        def do_GET(self):
            path_only = self.path.split("?", 1)[0]

            # Bridge JS exclusiva do app desktop (botão Trocar Pasta + Auto-Updater)
            if path_only == "/_desktop/editor-bridge.js":
                bridge_path = os.path.join(web_dir, "editor-bridge.js")
                if os.path.isfile(bridge_path):
                    with open(bridge_path, "rb") as f:
                        data = f.read()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/javascript; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return

            # Serve Editor.html com o bridge desktop injetado
            if path_only in ("/", "/Editor.html"):
                editor_path = os.path.join(web_dir, "Editor.html")
                if not os.path.isfile(editor_path):
                    editor_path = os.path.join(project_root, "Editor.html")
                with open(editor_path, "r", encoding="utf-8") as f:
                    html = f.read()
                tag = '<script src="/_desktop/editor-bridge.js"></script>'
                if tag not in html:
                    html = html.replace("</body>", f"  {tag}\n</body>") if "</body>" in html else html + tag
                data = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

            # Fallback de shared.css do pacote web se não existir na pasta alvo
            if path_only == "/shared.css" and not os.path.isfile(os.path.join(project_root, "shared.css")):
                css_path = os.path.join(web_dir, "shared.css")
                if os.path.isfile(css_path):
                    with open(css_path, "rb") as f:
                        data = f.read()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/css; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return

            return super().do_GET()

    return DesktopEditorHandler


def main():
    ap = argparse.ArgumentParser(description="Launcher desktop do Compêndio Z Editor")
    ap.add_argument("--root", required=True, help="Pasta raiz do Compêndio Z (contendo db.js)")
    ap.add_argument("--web", required=True, help="Pasta com Editor.html e assets web do app")
    ap.add_argument("--port", type=int, default=8766)
    args = ap.parse_args()

    rebind_paths(args.root)
    ds.PORT = args.port
    os.makedirs(ds.BACKUP_DIR, exist_ok=True)

    handler_cls = make_handler(os.path.abspath(args.web), os.path.abspath(args.root))
    handler = partial(handler_cls, directory=os.path.abspath(args.root))
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        httpd.server_close()


if __name__ == "__main__":
    main()
