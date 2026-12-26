#!/usr/bin/env python3
"""Serve built Jekyll output locally while honoring the production /content mount."""
import argparse
import functools
import http.server
from pathlib import Path


class ContentPrefixHandler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path == "/content":
            path = "/"
        elif path.startswith("/content/"):
            path = path[len("/content"):]
        return super().translate_path(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=4000)
    parser.add_argument("--directory", default="_site")
    args = parser.parse_args()

    directory = Path(args.directory).resolve()
    if not directory.is_dir():
        raise SystemExit(f"built site directory does not exist: {directory}")

    handler = functools.partial(ContentPrefixHandler, directory=str(directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Serving {directory} at http://127.0.0.1:{args.port} with /content prefix rewriting")
    server.serve_forever()


if __name__ == "__main__":
    main()
