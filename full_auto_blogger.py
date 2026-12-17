# -*- coding: utf-8 -*-
"""
FULL AUTO BLOGGER SYSTEM v1.0 — SUAR SLAB SULTAN FURNITURE (https://suarslab.furnituresultan.com/)
Helper & Builder untuk:
- Profil penjual `suarslab` (Sultan Furniture Jepara, https://suarslab.furnituresultan.com/, WA +62 851-1139-5677, Email suppliermebeljati@gmail.com)
- Kategori label resmi v7: Dining Tables, Raw Slabs, Bookmatched Slabs, Coffee Tables, Bar Tops, Epoxy Slabs
- SKU unik: SF-SLAB-XXX
- HTML Builder: 6-photo .sf-slab-row + <p class="pdp-lead"> + H2 + Table + Product JSON-LD
"""

import datetime
import json
import os
from pathlib import Path
import random
import re
import secrets
import shutil

import seo_copywriting_engine as sce

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_IMAGES_DIR = BASE_DIR / "images"
DEFAULT_POSTED_IMAGES_DIR = BASE_DIR / "images_posted"
DEFAULT_DRAFTS_DIR = BASE_DIR / "drafts"
LOG_FILE = BASE_DIR / "posted_log.json"
TEXT_LOG_FILE = BASE_DIR / "posted_history.log"
PROFILES_FILE = BASE_DIR / "seller_profiles.json"
URL_MAP_FILE = BASE_DIR / "image_urls_map.json"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

BUILTIN_PROFILES = {
    "suarslab": {
        "company": "Sultan Furniture",
        "address": "Jl. Dr. Sutomo No. 26, Jepara, Central Java 59417, Indonesia",
        "city": "Jepara",
        "whatsapp": "+62 851-1139-5677",
        "email": "suppliermebeljati@gmail.com",
        "website": "https://suarslab.furnituresultan.com/",
        "website_label": "Sultan Furniture · Suar Slab",
        "return_policy": "https://suarslab.furnituresultan.com/p/return-and-warranty-policy.html",
        "availability": "MadeToOrder",
        "sku_brand": "SF-SLAB",
    },
}

SUAR_ITEM_LABEL_RULES = [
    (r"\bbookmatch", "Bookmatched Slabs"),
    (r"\bepoxy|\bresin|\briver\b", "Epoxy Slabs"),
    (r"\bcoffee\b|\bside\s+table\b", "Coffee Tables"),
    (r"\bbar\s+top|\bcounter|\bisland\b", "Bar Tops"),
    (r"\braw\s+slab|\bunfinished|\brough\b", "Raw Slabs"),
    (r"\bdining|\bconference|\btable\b|\bslab\b", "Dining Tables"),
]


def clean(val) -> str:
    return " ".join(str(val or "").split())


def slugify(text: str, limit: int = 60) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", clean(text).lower()).strip("-")
    if len(s) > limit:
        s = s[:limit].rsplit("-", 1)[0] or s[:limit]
    return s.strip("-")


def sanitize_env_value(val: str) -> str:
    return clean(str(val or "").strip().strip('"').strip("'"))


def load_dotenv_file(env_path: Path | None = None) -> None:
    p = env_path or (BASE_DIR / ".env")
    if not p.exists():
        return
    try:
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = sanitize_env_value(v)
            if k and k not in os.environ:
                os.environ[k] = v
    except Exception:
        pass


def load_seller_profile(profile_key: str = "suarslab") -> dict:
    profiles = {k: dict(v) for k, v in BUILTIN_PROFILES.items()}
    if PROFILES_FILE.exists():
        try:
            loaded = json.loads(PROFILES_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for k, v in loaded.items():
                    if isinstance(v, dict):
                        base = dict(profiles.get(k.lower(), BUILTIN_PROFILES["suarslab"]))
                        base.update(v)
                        profiles[k.lower()] = base
        except Exception:
            pass
    key = (profile_key or "suarslab").strip().lower()
    return profiles.get(key, dict(BUILTIN_PROFILES["suarslab"]))


def build_product_item_labels(item: dict, title: str = "", category: str = "") -> list[str]:
    text = f"{category} {title} {' '.join(item.get('labels') or [])} {clean(item.get('table_base'))}".lower()
    is_board = item.get("is_board_slab")
    if is_board is None:
        is_board = not bool(re.search(r"\b(steel\s+legs|iron\s+legs|hairpin|pedestal|mounted\s+base|coffee\s+table|epoxy|river\s+table|bar\s+counter)\b", text))
    if is_board or re.search(r"\b(raw\s*slab|board|plank|unmounted|slab\s*only)\b", text):
        return ["Raw Slab", "Suar Slab"]
    for pat, lbl in SUAR_ITEM_LABEL_RULES:
        if re.search(pat, text, flags=re.I):
            return ["Suar Slab", lbl] if lbl != "Suar Slab" else ["Suar Slab"]
    return ["Raw Slab", "Suar Slab"]



LOCKED_TITLE_PREFIX = "Suar Slab Furniture Supplier"


def next_locked_suar_number(log_data: dict) -> int:
    max_num = 0
    for entry in (log_data or {}).get("posted", []):
        t = clean(entry.get("title"))
        m = re.match(r"^Suar\s+Slab\s+Furniture\s+Supplier\s*-\s*(\d+)$", t, flags=re.I)
        if m:
            max_num = max(max_num, int(m.group(1)))
    return max_num + 1

def generate_unique_random_sku(used_skus: set[str], prefix: str = "SF-SLAB") -> str:
    pfx = re.sub(r"[^A-Z0-9-]", "", str(prefix or "SF-SLAB").upper()) or "SF-SLAB"
    used_upper = {str(x).strip().upper() for x in used_skus if str(x).strip()}
    for _ in range(300):
        num = 100 + secrets.randbelow(900)
        cand = f"{pfx}-{num}"
        if cand not in used_upper:
            return cand
    return f"{pfx}-{1000 + secrets.randbelow(9000)}"


def extract_blogger_image_urls(raw_html: str, raise_if_empty: bool = True) -> list[str]:
    urls = re.findall(
        r"https://blogger\.googleusercontent\.com/img/[^\s\"'<>]+",
        raw_html or "",
        flags=re.I,
    )
    deduped: list[str] = []
    seen: set[str] = set()
    for u in urls:
        u_clean = u.rstrip("\\").strip()
        if u_clean and u_clean not in seen:
            seen.add(u_clean)
            deduped.append(u_clean)
    if raise_if_empty and not deduped:
        raise RuntimeError("URL gambar blogger.googleusercontent.com tidak ditemukan di editor.")
    return deduped


def rename_image_for_seo(img_path: Path, seo_slug: str, index: int = 0) -> Path:
    slug = slugify(seo_slug, limit=55) or "suar-wood-slab"
    suffix = f"-{index + 1}" if index > 0 else ""
    target_name = f"{slug}{suffix}{img_path.suffix.lower()}"
    target_path = img_path.parent / target_name
    if img_path.name == target_name:
        return img_path
    if target_path.exists():
        rand_tag = secrets.token_hex(2)
        target_path = img_path.parent / f"{slug}{suffix}-{rand_tag}{img_path.suffix.lower()}"
    try:
        img_path.rename(target_path)
        return target_path
    except Exception:
        return img_path


def load_url_map() -> dict:
    if URL_MAP_FILE.exists():
        try:
            data = json.loads(URL_MAP_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_url_map(data: dict) -> None:
    URL_MAP_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_posted_log() -> dict:
    if LOG_FILE.exists():
        try:
            data = json.loads(LOG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("posted"), list):
                return data
        except Exception:
            pass
    return {"posted": []}


def save_posted_log(data: dict) -> None:
    LOG_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def extract_used_image_names(log_data: dict) -> set[str]:
    names: set[str] = set()
    for entry in log_data.get("posted", []):
        for key in ("original_images", "source_images", "moved_images"):
            for val in entry.get(key) or []:
                n = Path(str(val)).name.strip().lower()
                if n:
                    names.add(n)
    return names


def move_posted_images(paths: list[Path], posted_images_dir: Path) -> list[str]:
    posted_images_dir.mkdir(parents=True, exist_ok=True)
    moved: list[str] = []
    for p in paths:
        if not p.exists():
            continue
        dest = posted_images_dir / p.name
        if dest.exists():
            dest = posted_images_dir / f"{p.stem}-{secrets.token_hex(2)}{p.suffix}"
        shutil.move(str(p), str(dest))
        moved.append(str(dest.name))
    return moved


def save_draft_files(drafts_dir: Path, html_str: str, meta_bundle: dict) -> tuple[Path, Path]:
    drafts_dir.mkdir(parents=True, exist_ok=True)
    slug = slugify(meta_bundle.get("slug") or meta_bundle.get("title") or "suar-slab", limit=55)
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    html_path = drafts_dir / f"{slug}-{ts}.html"
    json_path = drafts_dir / f"{slug}-{ts}.json"
    html_path.write_text(html_str, encoding="utf-8")
    json_path.write_text(json.dumps(meta_bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    return html_path, json_path


def append_text_log(msg: str) -> None:
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with TEXT_LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(f"[{ts}] {msg}\n")


def build_product_html(
    item: dict,
    seller: dict,
    image_urls: list[str],
    rng: random.Random,
    posted_items: list[dict] | None = None,
    used_titles: set[str] | None = None,
) -> tuple[str, list[str], dict]:
    html_str, meta_bundle = sce.build_suar_slab_html(
        item=item,
        seller=seller,
        image_urls=image_urls,
        rng=rng,
        used_titles=used_titles,
    )
    meta_bundle["labels"] = build_product_item_labels(
        item, meta_bundle.get("title", ""), clean(item.get("category"))
    )
    return html_str, [], meta_bundle
