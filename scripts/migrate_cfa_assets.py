#!/usr/bin/env python3
"""Migrate public CFA Google-hosted image references into this repository."""
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PAGES = [ROOT / name for name in ("index.html", "admin-dashboard.html", "member-dashboard.html")]
LOGO_ID = "1Z4w-xN9vSUtDHm41PbHW6TDB6d59yVK5"
URL_RE = re.compile(r"https://lh3\\.googleusercontent\\.com/d/([A-Za-z0-9_-]+)(?:=w[0-9]+)?")

def download(file_id: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://lh3.googleusercontent.com/d/{file_id}=w1200"
    req = urllib.request.Request(url, headers={"User-Agent": "CFA-Website-Asset-Migration/1.0"})
    with urllib.request.urlopen(req, timeout=45) as response:
        data = response.read(12 * 1024 * 1024 + 1)
        content_type = response.headers.get("Content-Type", "").lower()
    if len(data) > 12 * 1024 * 1024:
        raise RuntimeError(f"Image too large: {file_id}")
    if not content_type.startswith("image/"):
        raise RuntimeError(f"Google Drive did not return an image for {file_id}: {content_type}")
    if not (data.startswith(b"\\xff\\xd8\\xff") or data.startswith(b"\\x89PNG\\r\\n\\x1a\\n") or data.startswith(b"RIFF") or data.startswith(b"GIF8") or data.startswith(b"\\x00\\x00\\x01\\x00")):
        raise RuntimeError(f"Unrecognized image data for {file_id}")
    target.write_bytes(data)

def main():
    texts = {p: p.read_text(encoding="utf-8") for p in PAGES}
    ids = sorted({m.group(1) for text in texts.values() for m in URL_RE.finditer(text)})
    if LOGO_ID not in ids:
        raise RuntimeError("Expected CFA logo source was not found.")
    for file_id in ids:
        if file_id == LOGO_ID:
            target = ROOT / "assets/logos/cfa-logo.jpg"
            replacement = "./assets/logos/cfa-logo.jpg"
        else:
            target = ROOT / f"assets/images/member-{file_id}.jpg"
            replacement = f"./assets/images/member-{file_id}.jpg"
        download(file_id, target)
        for page, text in texts.items():
            text = re.sub(r"https://lh3\\.googleusercontent\\.com/d/" + re.escape(file_id) + r"(?:=w[0-9]+)?", replacement, text)
            texts[page] = text
    for page, text in texts.items():
        # Replace the old Google Drive fallback chain with the local member asset.
        text = re.sub(
            r'function chain\\(id\\)\\{return \\[.*?\\]\\}',
            'function chain(id){return ["./assets/images/member-"+id+".jpg"]}',
            text,
            flags=re.DOTALL,
        )
        page.write_text(text, encoding="utf-8")
    print(f"Migrated {len(ids)} Google-hosted images into the repository.")

if __name__ == "__main__":
    main()
