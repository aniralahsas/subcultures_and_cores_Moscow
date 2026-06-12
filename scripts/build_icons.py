#!/usr/bin/env python3
"""Copy icons from source folder and build iconMap for the map."""
import json
import re
import shutil
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
SRC = Path("/Users/aniralahsas/Desktop/курсач/ииконки")
ICONS_DIR = ROOT / "icons"
DATA_JSON = ROOT / "data.json"
DATA_JS = ROOT / "data.js"


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def slugify(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"[^\w\s/-]", "", s, flags=re.UNICODE)
    s = re.sub(r"[/\s]+", "_", s)
    return s[:80] or "icon"


def collect_source_files():
    """Map normalized names -> source path."""
    by_norm = {}
    if not SRC.exists():
        return by_norm
    for path in SRC.rglob("*"):
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            continue
        rel = path.relative_to(SRC)
        stem = str(rel.with_suffix(""))
        by_norm[norm(stem)] = path
        # also match by filename only if unique
        base = norm(path.stem)
        if base not in by_norm or len(stem) > len(by_norm[base].stem):
            by_norm[base] = path
    return by_norm


# Explicit aliases: data name -> source stem (relative to SRC)
ALIASES = {
    "dark academia": "dark academia",
    "бохо": "бохо",
    "ваби саби": "ваби саби",
    "альтушки": "альтушки",
    "анимешники": "анимешники",
    "квадроберы/фурри": "квадроберы/фурри",
    "панки/эмо": "панки/эмо",
    "hope/dream core": "hope/dream core",
    "indie kid/kidcore": "indie kid/kidcore",
    "mediaeval/castle core": "mediaeval/castle core",
    "model off duty (минимализм 90-х)": "model off duty (минимализм 90-х)",
    "нишевая эстетика": "нишевая эстетика",
    "clean girls": "clean girls",
}


def find_icon_path(name: str, by_norm: dict) -> Optional[Path]:
    key = norm(name)
    if key in ALIASES:
        key = norm(ALIASES[key])
    if key in by_norm:
        return by_norm[key]
    # try without trailing issues
    for k, p in by_norm.items():
        if k == key or k.replace(" ", "") == key.replace(" ", ""):
            return p
    return None


def main():
    ICONS_DIR.mkdir(exist_ok=True)
    by_norm = collect_source_files()
    data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    icon_map = {}
    copied = 0
    missing = []

    for item in data["items"]:
        src = find_icon_path(item["name"], by_norm)
        if not src:
            missing.append(item["name"])
            continue
        ext = src.suffix.lower()
        dest_name = f"{item['id']}{ext}"
        dest = ICONS_DIR / dest_name
        shutil.copy2(src, dest)
        icon_map[item["id"]] = dest_name
        copied += 1

    data["iconMap"] = icon_map
    DATA_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    payload = "const DATA = " + json.dumps(data, ensure_ascii=False) + ";\n"
    DATA_JS.write_text(payload, encoding="utf-8")
    print(f"Copied {copied} icons to {ICONS_DIR}")
    if missing:
        print(f"Missing ({len(missing)}):", ", ".join(missing))


if __name__ == "__main__":
    main()
