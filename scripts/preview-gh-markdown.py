#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Screenshot a Markdown file the way GitHub draws it, before pushing it.

GitHub's own renderer (`gh api markdown`, GFM with the repository as context) turns the file
into HTML, which keeps exactly the tags GitHub keeps. github-markdown-css (light) styles it at
GitHub's README width, and headless Chrome takes the picture. Relative image paths load from the
file's folder, so unpushed figures show too.

Not shown: math ($...$) and Mermaid, which GitHub draws with JavaScript after the page loads.

usage: scripts/preview-gh-markdown.py <file.md> [--repo owner/name] [--out picture.png]
Default --repo: the file's git remote "origin". Default --out: /tmp/<file stem>-preview.png.
"""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

CSS = "https://cdn.jsdelivr.net/npm/github-markdown-css@5/github-markdown-light.css"
WIDTH = 1012  # README box on github.com: 980px article + 2 x 16px page margin
PAGE = """<!doctype html><meta charset="utf-8">
<base href="{base}">
<link rel="stylesheet" href="{css}">
<style>
html, body {{ margin: 0; background: #fff; }}
.markdown-body {{ box-sizing: border-box; width: 980px; margin: 16px; padding: 32px;
  border: 1px solid #d1d9e0; border-radius: 6px; }}
</style>
<article class="markdown-body">{body}</article>
"""


def origin_repo(folder):
    url = subprocess.run(
        ["git", "-C", str(folder), "remote", "get-url", "origin"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()  # fmt: skip
    match = re.search(r"github\.com[:/](.+?)(?:\.git)?$", url)
    if match is None:
        raise SystemExit(f"origin is not a GitHub URL: {url}")
    return match.group(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--repo")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    source = args.file.resolve()
    repo = args.repo or origin_repo(source.parent)
    out = args.out or Path(tempfile.gettempdir()) / f"{source.stem}-preview.png"

    body = subprocess.run(
        ["gh", "api", "-X", "POST", "markdown", "-f", "mode=gfm", "-f", f"context={repo}",
         "-F", f"text=@{source}"],
        check=True, capture_output=True, text=True,
    ).stdout  # fmt: skip
    page = PAGE.format(base=source.parent.as_uri() + "/", css=CSS, body=body)
    with tempfile.TemporaryDirectory() as folder:
        page_path = Path(folder) / "page.html"
        page_path.write_text(page, encoding="utf-8")
        subprocess.run(
            ["google-chrome", "--headless=new", "--hide-scrollbars", "--allow-file-access-from-files",
             "--virtual-time-budget=5000", f"--window-size={WIDTH},12000", f"--screenshot={out}",
             page_path.as_uri()],
            check=True, capture_output=True,
        )  # fmt: skip
    image = Image.open(out).convert("RGB")
    box = ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()
    if box is None:
        raise SystemExit("the screenshot is blank")
    image.crop((0, 0, image.width, box[3] + 16)).save(out)
    print(out)


if __name__ == "__main__":
    main()
