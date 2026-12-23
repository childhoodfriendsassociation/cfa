#!/usr/bin/env python3
"""Migrate public CFA Google-hosted image references into this repository."""
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PAGES = [ROOT / name for name in ("index.html", "admin-dashboard.html", "member-dashboard.html")]
LOGO_ID = "1Z4w-xN9vSUtDHm41PbHW6TDB6d59yVK5"
URL_RE = re.compile(r"https://lh3\.googleusercontent\.com/d/([A-Za-z0-9_-]+)(?:=w[0-9]+)?")

def download(file_id: str, target_stem: Path) -> Path:
    url = f"https://lh3.googleusercontent.com/d/{file_id}=w1200"
    req = urllib.request.Request(url, headers={"User-Agent": "CFA-Website-Asset-Migration/1.0"})
    with urllib.request.urlopen(req, timeout=45) as response:
        data = response.read(12 * 1024 * 1024 + 1)
        content_type = response.headers.get("Content-Type", "").lower()
    if len(data) > 12 * 1024 * 1024:
        raise RuntimeError(f"Image too large: {file_id}")
    if not content_type.startswith("image/"):
        raise RuntimeError(f"Google Drive did not return an image for {file_id}: {content_type}")
    signatures = [
        (b"\xff\xd8\xff", ".jpg"),
        (b"\x89PNG\r\n\x1a\n", ".png"),
        (b"GIF8", ".gif"),
        (b"RIFF", ".webp"),
    ]
    extension = next((ext for signature, ext in signatures if data.startswith(signature)), None)
    if not extension:
        raise RuntimeError(f"Unsupported image format for {file_id}: {content_type}")
    target = target_stem.with_suffix(extension)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target

def main():
    texts = {p: p.read_text(encoding="utf-8") for p in PAGES}
    ids = sorted({m.group(1) for text in texts.values() for m in URL_RE.finditer(text)})
    if LOGO_ID not in ids:
        raise RuntimeError("Expected CFA logo source was not found.")
    mapping = {}
    for file_id in ids:
        if file_id == LOGO_ID:
            stem = ROOT / "assets/logos/cfa-logo"
            relative = "assets/logos/"
        else:
            stem = ROOT / f"assets/images/member-{file_id}"
            relative = "assets/images/"
        target = download(file_id, stem)
        mapping[file_id] = "./" + target.relative_to(ROOT).as_posix()
        for page, text in texts.items():
            text = re.sub(
                r"https://lh3\.googleusercontent\.com/d/" + re.escape(file_id) + r"(?:=w[0-9]+)?",
                mapping[file_id],
                text,
            )
            texts[page] = text

    # Preserve a local-only fallback for legacy code paths that receive a Drive file ID.
    mapping_js = "const CFA_LOCAL_ASSETS = " + __import__("json").dumps(mapping, ensure_ascii=False) + ";"
    for page, text in texts.items():
        text = re.sub(
            r"function chain\(id\)\{return \[.*?\]\}",
            mapping_js + '\nfunction chain(id){return CFA_LOCAL_ASSETS[id] ? [CFA_LOCAL_ASSETS[id]] : []}',
            text,
            flags=re.DOTALL,
        )
        page.write_text(text, encoding="utf-8")
    print(f"Migrated {len(ids)} public Google-hosted images into the repository.")

if __name__ == "__main__":
    main()
