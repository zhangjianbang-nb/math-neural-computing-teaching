#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 deep_body.html 的占位符替换成实验表格/图，写入 content/algs/<id>/long.html。"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
from deep_tables import all_snippets  # noqa: E402

CARDS = [
    "alg-universal-approx",
    "alg-reverse-denoising",
    "alg-flash-tiling",
]


def main():
    snippets = all_snippets()
    for cid in CARDS:
        d = os.path.join(ROOT, "content", "algs", cid)
        body_path = os.path.join(d, "deep_body.html")
        out_path = os.path.join(d, "long.html")
        with open(body_path, encoding="utf-8") as f:
            html = f.read()

        def repl(m):
            key = m.group(1)
            if key not in snippets:
                raise KeyError("unknown placeholder %s in %s" % (key, cid))
            return snippets[key]

        html = re.sub(r"\{\{([A-Z0-9_]+)\}\}", repl, html)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(cid, "->", out_path, len(html), "chars")


if __name__ == "__main__":
    main()
