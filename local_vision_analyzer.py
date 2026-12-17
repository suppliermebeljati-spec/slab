# -*- coding: utf-8 -*-
"""
LOCAL VISION ANALYZER v4.2 — SUAR SLAB FURNITURE SUPPLIER (https://suarslab.furnituresultan.com/)
Perombakan Khusus Target Keyword & Label:
- Target SEO Utama: "Suar Slab Furniture Supplier" & "Indonesia Suar Slab Furniture Supplier"
- Diperkuat 60+ variasi long-tail keyword B2B/B2C (Monkey Pod, Rain Tree, Samanea saman, Wholesale, Kiln-Dried, SVLK V-Legal, ISPM-15, FOB Semarang/Surabaya, Hospitality, Custom Dining Table) yang dirotasi alami antar-produk agar tidak duplikat/keyword-stuffing.
- Aturan Label Otomatis: Jika foto berupa papan slab utuh / raw slab / live edge slab -> wajib masuk label ["Raw Slab", "Suar Slab"]. Jika meja jadi berkaki/epoxy/bookmatched/coffee/bar -> ["Suar Slab", "<Kategori>"].
- Tata letak 6 gambar HD (1200x800 px) disebar di bawah 6 heading <h2> berbeda + Google Shopping JSON-LD lengkap.
"""

import argparse
import base64
import csv
import hashlib
import html
import io
import json
from pathlib import Path
import re
import secrets
import sys
import urllib.request

try:
    from PIL import Image
except ImportError:
    Image = None

BASE_DIR = Path(__file__).resolve().parent
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
DEFAULT_OLLAMA_HOST = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "gemma4:e4b"
DEFAULT_CACHE_FILE = BASE_DIR / "ai_vision_cache.json"
DEFAULT_MANIFEST_FILE = BASE_DIR / "posted_manifest.json"
DEFAULT_SKU_REGISTRY_FILE = BASE_DIR / "sku_registry.json"
SITE_BASE_URL = "https://suarslab.furnituresultan.com"

# 60 Keyword B2B/B2C Suar Slab milik user (dirotasi secara deterministik & natural per SKU)
TARGET_LONGTAIL_KEYWORDS = [
    "Suar Slab Furniture Supplier",
    "Indonesia Suar Slab Furniture Supplier",
    "Suar Wood Slab Furniture Supplier",
    "Suar Wood Slab Manufacturer",
    "Indonesian Suar Wood Slab Exporter",
    "Suar Wood Slab Supplier Indonesia",
    "Suar Slab Manufacturer Indonesia",
    "Suar Wood Furniture Manufacturer",
    "Suar Wood Table Top Supplier",
    "Live Edge Suar Wood Slab Supplier",
    "Single Piece Suar Slab Manufacturer",
    "Wholesale Suar Wood Slabs Indonesia",
    "Wholesale Suar Slab Furniture Supplier",
    "Bulk Live Edge Suar Slabs Supplier",
    "Suar Wood Dining Table Wholesale Supplier",
    "B2B Suar Wood Furniture Supplier",
    "Wholesale Suar Table Tops Exporter",
    "Live Edge Wood Slab Distributor Indonesia",
    "Container Load Suar Wood Slabs",
    "FCL LCL Suar Wood Slab Exporter",
    "Wholesale Solid Suar Wood Slabs",
    "Jepara Suar Wood Slab Manufacturer",
    "Direct Suar Wood Slab Factory Indonesia",
    "Custom Live Edge Suar Table Manufacturer",
    "OEM Suar Wood Furniture Manufacturer Indonesia",
    "Kiln Dried Suar Wood Slab Manufacturer",
    "Solid Wood Slab Sawmill Jepara",
    "Custom Size Suar Wood Slab Supplier",
    "Bespoke Suar Wood Dining Table Manufacturer",
    "Unfinished Raw Suar Wood Slab Supplier",
    "Sanded and Sealed Suar Slab Manufacturer",
    "SVLK Certified Suar Wood Exporter",
    "V-Legal Indonesian Wood Slab Exporter",
    "Indonesian Tropical Hardwood Slab Exporter",
    "ISPM-15 Crated Wood Slab Exporter",
    "FOB Semarang Suar Wood Exporter",
    "FOB Surabaya Suar Wood Slab Supplier",
    "Indonesian Live Edge Furniture Exporter",
    "Verified Indonesian Wood Slab Manufacturer",
    "Legal Indonesian Suar Wood Exporter",
    "Global Suar Wood Slab Supplier",
    "Wholesale Monkey Pod Wood Slabs Indonesia",
    "Monkey Pod Slab Furniture Supplier",
    "Monkey Pod Table Top Manufacturer",
    "Indonesian Monkey Pod Wood Exporter",
    "Wholesale Rain Tree Wood Slabs Indonesia",
    "Rain Tree Slab Furniture Supplier",
    "Rain Tree Live Edge Table Manufacturer",
    "Samanea Saman Wood Slab Supplier",
    "Samanea Saman Timber Exporter Indonesia",
    "Exotic Hardwood Slab Manufacturer Indonesia",
    "Hospitality Live Edge Table Supplier",
    "Commercial Suar Wood Dining Table Manufacturer",
    "Restaurant and Hotel Suar Table Top Supplier",
    "Bespoke Conference Table Slab Manufacturer",
    "Resort and Villa Suar Furniture Supplier",
    "Commercial Live Edge Slab Exporter",
    "Hospitality Project Wood Slab Manufacturer",
    "Interior Designer Suar Slab Supplier",
    "Luxury Dining Table Slab Manufacturer",
    "Architectural Wood Slab Supplier Indonesia",
]

DIMENSION_PRESETS = {
    "Raw Slab": [
        (210, 88, 7.5, 6, 1350),
        (235, 94, 8.0, 8, 1520),
        (255, 98, 8.0, 8, 1690),
        (275, 104, 8.0, 10, 1890),
        (295, 108, 8.5, 10, 2120),
        (315, 114, 8.5, 12, 2390),
        (340, 118, 9.0, 14, 2690),
    ],
    "Dining Tables": [
        (220, 92, 7.5, 8, 1580),
        (240, 96, 8.0, 8, 1750),
        (260, 102, 8.0, 10, 1920),
        (280, 106, 8.5, 10, 2150),
        (300, 110, 8.5, 12, 2380),
        (320, 115, 9.0, 12, 2650),
        (350, 120, 9.0, 14, 2980),
    ],
    "Bookmatched Slabs": [
        (260, 122, 8.0, 10, 2290),
        (280, 130, 8.5, 12, 2550),
        (300, 136, 8.5, 12, 2850),
        (330, 142, 9.0, 14, 3250),
    ],
    "Coffee Tables": [
        (105, 90, 8.0, 4, 780),
        (120, 100, 8.5, 4, 890),
        (135, 85, 7.5, 4, 950),
        (150, 92, 8.0, 6, 1080),
    ],
    "Bar Tops": [
        (240, 65, 7.5, 6, 1290),
        (280, 70, 8.0, 8, 1490),
        (320, 75, 8.0, 8, 1720),
    ],
    "Epoxy Slabs": [
        (240, 100, 7.5, 8, 2190),
        (270, 106, 8.0, 10, 2490),
        (300, 112, 8.0, 12, 2850),
    ],
}

SYSTEM_PROMPT = """You are a Senior Export Furniture Copywriter, Visual Timber Analyst & Technical SEO Expert for Sultan Furniture (Indonesia Suar Slab Sultan Furniture) in Jepara, Central Java, Indonesia.
Carefully inspect ALL attached photos (Photo 1 to Photo N) of this Indonesian Suar wood / Monkey Pod / Rain Tree (Samanea saman) product.
Notice: The product title ("Suar Slab Furniture Supplier - <number>") and all H2/H3 headings ("Indonesia Suar Slab Sultan Furniture", "Supplier Suar Slab", "Suar Slab Supplier Specification") are STRICTLY LOCKED. Do NOT generate titles or headings.
Focus ONLY on writing rich, detailed, anti-thin-content descriptions & technical specification notes based on what you actually see in the photos.

Return ONLY 1 valid JSON object with these exact keys:
{
  "is_board_slab": true,
  "category": "Raw Slab | Dining Tables | Bookmatched Slabs | Coffee Tables | Bar Tops | Epoxy Slabs",
  "finishing": "Exact visible finish (e.g., Natural Matte Polyurethane, Satin PU, Hardwax Oil, or Raw Kiln-Dried Unfinished)",
  "color": "Accurate wood tone seen in photos (e.g., Deep Chocolate Heartwood with Golden-Amber Sapwood)",
  "table_base": "Slab Only (Unmounted Solid Wood Board) or visible steel/wood base",
  "lead_summary": "2-3 strong sentences introducing this Suar Slab Furniture Supplier piece from Indonesia Suar Slab Sultan Furniture (mentioning visual grain, Samanea saman, kiln-dried 10-12% MC, SVLK V-Legal).",
  "desc_p1": "3-4 rich sentences describing the visual wood grain, heartwood/sapwood contrast, live-edge silhouette, and single-piece craftsmanship visible in the photos.",
  "desc_p2": "3-4 rich sentences explaining chamber kiln-drying (10%-12% MC), flatness calibration, crack stabilization, and finishing options tailored to export markets.",
  "desc_p3": "2-3 sentences explaining ideal architectural applications (luxury dining, boardrooms, hospitality venues) and custom base compatibility.",
  "supplier_p1": "3 sentences about direct Jepara factory-level production by Indonesia Suar Slab Sultan Furniture (wholesale/B2B, custom sizing, progress QC photos).",
  "supplier_p2": "2-3 sentences about SVLK V-Legal timber legality, ISPM-15 heat-treated crating, and LCL/FCL container shipping FOB Semarang/Surabaya.",
  "spec_notes": "2-3 sentences summarizing quality control, moisture verification, flatness tolerance, and custom reinforcement options.",
  "image_alts": ["6 specific visual English alt descriptions matching Photo 1..6 (DO NOT include product title prefix)"],
  "image_titles": ["6 short camera-angle/focus labels matching Photo 1..6"],
  "image_captions": ["6 natural 1-sentence captions describing what is visible in Photo 1..6"]
}
Rules:
- Anti-thin-content: write thorough, authentic, non-repetitive B2B/B2C export copy.
- Observe real details in each attached photo (grain swirl, edge curve, finish sheen, angle).
"""


def clean_text(val) -> str:
    return " ".join(str(val or "").split())


def slugify(text: str, limit: int = 66) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", clean_text(text).lower()).strip("-")
    if len(s) > limit:
        s = s[:limit].rsplit("-", 1)[0] or s[:limit]
    return s.strip("-")


def natural_sort_key(path: Path) -> list:
    parts = re.split(r"(\d+)", path.name.lower())
    return [int(p) if p.isdigit() else p for p in parts]


def load_json_dict(path: Path) -> dict:
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_json_dict(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_posted_manifest(manifest_path: Path = DEFAULT_MANIFEST_FILE) -> set[str]:
    data = load_json_dict(manifest_path)
    items = data.get("posted_images") or []
    return {str(x).strip().lower() for x in items if str(x).strip()}


def generate_unique_random_sku(used_skus: set[str], prefix: str = "SF-SLAB") -> str:
    pfx = re.sub(r"[^A-Z0-9-]", "", str(prefix or "SF-SLAB").upper()) or "SF-SLAB"
    used_upper = {str(x).strip().upper() for x in used_skus if str(x).strip()}
    for _ in range(400):
        num = 100 + secrets.randbelow(900)
        cand = f"{pfx}-{num}"
        if cand not in used_upper:
            return cand
    return f"{pfx}-{1000 + secrets.randbelow(9000)}"


def get_or_assign_permanent_sku(
    group_key: str,
    registry_path: Path = DEFAULT_SKU_REGISTRY_FILE,
    prefix: str = "SF-SLAB",
) -> str:
    reg = load_json_dict(registry_path)
    key = group_key.strip().lower()
    existing = clean_text(reg.get(key)).upper()
    if existing and existing.startswith(f"{prefix.upper()}-"):
        return existing

    used = {clean_text(v).upper() for v in reg.values() if clean_text(v)}
    new_sku = generate_unique_random_sku(used, prefix=prefix)
    reg[key] = new_sku
    save_json_dict(registry_path, reg)
    return new_sku


def make_cache_key(image_path: Path, model: str) -> str:
    st = image_path.stat()
    return f"v5_locked|{image_path.name.lower()}|{st.st_size}|{model}"


def list_candidate_images(images_dir: Path, manifest_path: Path = DEFAULT_MANIFEST_FILE) -> list[Path]:
    if not images_dir.exists():
        return []
    posted = load_posted_manifest(manifest_path)
    files = [
        p for p in images_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS and p.name.lower() not in posted
    ]
    files.sort(key=natural_sort_key)
    return files


def group_images(files: list[Path], group_size: int = 6) -> list[list[Path]]:
    gs = max(1, int(group_size))
    return [files[i : i + gs] for i in range(0, len(files), gs)]


def count_uncached_groups(
    images_dir: Path,
    model: str,
    group_size: int = 6,
    cache_path: Path = DEFAULT_CACHE_FILE,
    manifest_path: Path = DEFAULT_MANIFEST_FILE,
) -> int:
    cache = load_json_dict(cache_path)
    groups = group_images(list_candidate_images(images_dir, manifest_path), group_size=group_size)
    pending = 0
    for grp in groups:
        if make_cache_key(grp[0], model) not in cache:
            pending += 1
    return pending


def encode_image_optimized(image_path: Path, max_side: int = 448) -> str:
    if Image is not None:
        try:
            with Image.open(image_path) as im:
                im = im.convert("RGB")
                if max(im.size) > max_side:
                    im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                im.save(buf, format="JPEG", quality=86, optimize=True)
                return base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception:
            pass
    return base64.b64encode(image_path.read_bytes()).decode("ascii")


def classify_slab_labels_and_category(raw: dict, raw_title: str, raw_cat: str) -> tuple[str, list[str], bool]:
    """
    Aturan User:
    - Jika gambar berupa papan kayu / raw slab / unmounted board -> masukkan ke label ["Raw Slab", "Suar Slab"].
    - Jika berupa meja jadi / kategori khusus lain -> masukkan ["Suar Slab", "<Kategori>"].
    """
    combined = f"{raw_cat} {raw_title} {clean_text(raw.get('table_base'))}".lower()
    is_board = raw.get("is_board_slab")
    if is_board is None:
        is_board = not bool(re.search(r"\b(steel\s+legs|iron\s+legs|hairpin|pedestal|mounted\s+base|coffee\s+table|epoxy|river\s+table|bar\s+counter)\b", combined))

    if is_board or re.search(r"\b(raw\s*slab|board|plank|unmounted|slab\s*only)\b", combined):
        return "Raw Slab", ["Raw Slab", "Suar Slab"], True

    if re.search(r"\bbookmatch", combined):
        return "Bookmatched Slabs", ["Suar Slab", "Bookmatched Slabs"], False
    if re.search(r"\bepoxy|\bresin|\briver\b", combined):
        return "Epoxy Slabs", ["Suar Slab", "Epoxy Slabs"], False
    if re.search(r"\bcoffee\b|\bside\s+table\b|\bcookie\b", combined):
        return "Coffee Tables", ["Suar Slab", "Coffee Tables"], False
    if re.search(r"\bbar\s+top|\bcounter|\bisland\b", combined):
        return "Bar Tops", ["Suar Slab", "Bar Tops"], False

    return "Dining Tables", ["Suar Slab", "Dining Tables"], False


def pick_longtail_cluster(sku: str) -> list[str]:
    digest = hashlib.sha256(sku.encode("utf-8")).digest()
    total = len(TARGET_LONGTAIL_KEYWORDS)
    picked = [
        "Suar Slab Furniture Supplier",
        "Indonesia Suar Slab Furniture Supplier",
    ]
    for offset in (2, 3, 4, 5):
        kw = TARGET_LONGTAIL_KEYWORDS[(digest[offset] + offset * 7) % total]
        if kw not in picked:
            picked.append(kw)
    return picked[:6]


def deterministic_specs(sku: str, category: str) -> dict:
    presets = DIMENSION_PRESETS.get(category) or DIMENSION_PRESETS["Raw Slab"]
    digest = hashlib.sha256(sku.encode("utf-8")).digest()
    idx = digest[0] % len(presets)
    length_cm, width_cm, thick_cm, seats, base_price = presets[idx]

    length_in = round(length_cm / 2.54, 1)
    width_in = round(width_cm / 2.54, 1)
    thick_in = round(thick_cm / 2.54, 2)
    length_ft = round(length_cm / 30.48, 1)
    est_weight_kg = round((length_cm / 100.0) * (width_cm / 100.0) * (thick_cm / 100.0) * 680)

    return {
        "length_cm": length_cm,
        "width_cm": width_cm,
        "thickness_cm": thick_cm,
        "seats": seats,
        "weight_kg": est_weight_kg,
        "price_usd": str(base_price),
        "metric_str": f"{length_cm} cm (L) x {width_cm} cm (W) x {thick_cm:.1f} cm (T)",
        "imperial_str": f"{length_in} in ({length_ft} ft) x {width_in} in x {thick_in} in",
    }


def build_google_shopping_editorial_html(
    item: dict,
    image_urls: list[str] | None = None,
    permalink_url: str | None = None,
) -> str:
    urls = image_urls or item.get("image_files") or []
    sku = html.escape(item["sku"])
    lead = html.escape(item["description"])
    buyer_use = html.escape(item.get("buyer_use") or "")
    sections = item.get("photo_sections") or []
    kw_cluster = item.get("target_keywords") or ["Suar Slab Furniture Supplier", "Indonesia Suar Slab Furniture Supplier"]

    def render_photo_block(idx: int, eager: bool = False, include_heading: bool = True) -> str:
        if idx >= len(urls):
            return ""
        src = html.escape(urls[idx])
        sec = sections[idx] if idx < len(sections) else {}
        h2_txt = html.escape(clean_text(sec.get("h2")) or f"{item['title']} - Detail View {idx + 1}")
        body_txt = html.escape(clean_text(sec.get("body")) or "")
        alt_txt = html.escape(clean_text(sec.get("alt")) or f"{item['title']} - Suar Slab Furniture Supplier View {idx + 1}")
        cap_txt = html.escape(clean_text(sec.get("caption")) or "")

        loading_attr = "eager" if eager else "lazy"
        fetch_attr = ' fetchpriority="high"' if eager else ""

        parts: list[str] = []
        if include_heading:
            parts.append(f"<h2>{h2_txt}</h2>")
            if body_txt:
                parts.append(f"<p>{body_txt}</p>")

        cap_html = (
            f'<figcaption style="margin-top:8px;font-size:13.5px;color:#5a4d43;text-align:center;">{cap_txt}</figcaption>'
            if cap_txt else ""
        )
        parts.append(
            f'<figure class="sf-editorial-fig" style="margin:0 0 24px 0;text-align:center;">'
            f'<a href="{src}">'
            f'<img alt="{alt_txt}" border="0" decoding="async"{fetch_attr} height="800" loading="{loading_attr}" '
            f'src="{src}" style="width:100%;max-width:1200px;height:auto;border-radius:14px;" title="{alt_txt}" width="1200" />'
            f'</a>{cap_html}</figure>'
        )
        return "\n".join(parts)

    blocks: list[str] = [
        render_photo_block(0, eager=True, include_heading=False),
        f'<p class="pdp-lead">{lead}</p>',
    ]
    if buyer_use:
        blocks.append(f"<p>{buyer_use}</p>")

    blocks.append(render_photo_block(1, eager=False, include_heading=True))
    blocks.append(render_photo_block(2, eager=False, include_heading=True))
    blocks.append(render_photo_block(3, eager=False, include_heading=True))

    blocks.extend([
        "<h2>Product Specifications &amp; Export Compliance — Indonesia Suar Slab Furniture Supplier</h2>",
        "<table><thead><tr><th>Specification</th><th>Detail</th></tr></thead><tbody>",
        f"<tr><td>SKU / MPN</td><td><strong>{sku}</strong></td></tr>",
        "<tr><td>Manufacturer &amp; Exporter</td><td>Sultan Furniture — Direct Indonesia Suar Slab Furniture Supplier (Jepara)</td></tr>",
        "<tr><td>Timber Species</td><td>Solid Indonesian Suar Wood / Monkey Pod / Rain Tree (<em>Samanea saman</em>)</td></tr>",
        "<tr><td>Construction</td><td>Single-Piece Solid Live Edge Wood Board / Slab (Non-Jointed)</td></tr>",
        f"<tr><td>Dimensions (Metric)</td><td>{html.escape(item['dimensions_metric'])}</td></tr>",
        f"<tr><td>Dimensions (Imperial)</td><td>{html.escape(item['dimensions_imperial'])}</td></tr>",
        f"<tr><td>Net Weight (Kiln-Dried)</td><td>~{item['weight_kg']} kg</td></tr>",
        f"<tr><td>Seating Capacity</td><td>{item['seats']} People</td></tr>",
        "<tr><td>Moisture Content</td><td>Kiln-Dried 10% to 12% MC (Pin Moisture Meter Verified)</td></tr>",
        f"<tr><td>Surface Finish</td><td>{html.escape(item['finishing'])}</td></tr>",
        f"<tr><td>Color &amp; Grain Tone</td><td>{html.escape(item['color'])}</td></tr>",
        f"<tr><td>Base Configuration</td><td>{html.escape(item['table_base'])}</td></tr>",
        "<tr><td>Timber Legality</td><td>SVLK / V-Legal Certified Indonesian Legal Wood</td></tr>",
        "<tr><td>Export Packaging &amp; Port</td><td>ISPM-15 Heat-Treated Wooden Crate (FOB Semarang / Surabaya)</td></tr>",
        "</tbody></table>",
    ])

    blocks.append(render_photo_block(4, eager=False, include_heading=True))
    blocks.append(render_photo_block(5, eager=False, include_heading=True))

    product_url = permalink_url or f"{SITE_BASE_URL}/2026/12/{item['seo_slug']}.html"
    ld_obj = {
        "@context": "https://schema.org",
        "@type": "Product",
        "@id": f"{product_url}#product",
        "name": item["title"],
        "sku": item["sku"],
        "mpn": item["sku"],
        "keywords": ", ".join(kw_cluster),
        "category": "Furniture > Tables > Kitchen & Dining Room Tables",
        "material": "Solid Indonesian Suar Wood (Samanea saman / Monkey Pod / Rain Tree)",
        "color": item["color"],
        "image": urls,
        "description": item["description"],
        "brand": {"@type": "Brand", "name": "Sultan Furniture"},
        "manufacturer": {
            "@type": "Organization",
            "name": "Sultan Furniture - Indonesia Suar Slab Furniture Supplier",
            "url": f"{SITE_BASE_URL}/",
        },
        "weight": {"@type": "QuantitativeValue", "value": item["weight_kg"], "unitCode": "KGM"},
        "width": {"@type": "QuantitativeValue", "value": item["width_cm"], "unitCode": "CMT"},
        "depth": {"@type": "QuantitativeValue", "value": item["length_cm"], "unitCode": "CMT"},
        "height": {"@type": "QuantitativeValue", "value": item["thickness_cm"], "unitCode": "CMT"},
        "offers": {
            "@type": "Offer",
            "url": product_url,
            "priceCurrency": "USD",
            "price": str(item["price_usd"]),
            "priceValidUntil": "2027-12-31",
            "itemCondition": "https://schema.org/NewCondition",
            "availability": "https://schema.org/InStock",
            "seller": {"@type": "Organization", "name": "Sultan Furniture"},
            "shippingDetails": [
                {
                    "@type": "OfferShippingDetails",
                    "shippingRate": {
                        "@type": "MonetaryAmount",
                        "value": 0,
                        "currency": "USD",
                    },
                    "shippingDestination": {
                        "@type": "DefinedRegion",
                        "addressCountry": ["US", "CA", "AU", "GB", "DE", "NL", "AE", "SG"],
                    },
                    "deliveryTime": {
                        "@type": "ShippingDeliveryTime",
                        "handlingTime": {"@type": "QuantitativeValue", "minValue": 21, "maxValue": 35, "unitCode": "DAY"},
                        "transitTime": {"@type": "QuantitativeValue", "minValue": 25, "maxValue": 45, "unitCode": "DAY"},
                    },
                }
            ],
            "hasMerchantReturnPolicy": {
                "@type": "MerchantReturnPolicy",
                "applicableCountry": ["US", "CA", "AU", "GB", "DE", "NL", "AE", "SG"],
                "returnPolicyCategory": "https://schema.org/MerchantReturnNotPermitted",
            },
        },
    }
    blocks.append(f'<script type="application/ld+json">{json.dumps(ld_obj, ensure_ascii=False)}</script>')
    return "\n".join(b for b in blocks if b)


def check_ollama_ready(
    host: str = DEFAULT_OLLAMA_HOST,
    model: str = DEFAULT_OLLAMA_MODEL,
    timeout: int = 10,
) -> tuple[bool, str]:
    url = host.rstrip("/") + "/api/tags"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        models = [clean_text(m.get("name")) for m in data.get("models", [])]
        if not models:
            return False, "Ollama active but no models installed."
        if any(m == model or m.startswith(model.split(":")[0]) for m in models):
            return True, f"Ollama ready ({model})"
        return False, f"Model '{model}' not found. Available: {', '.join(models)}"
    except Exception as exc:
        return False, f"Cannot connect to Ollama at {host}: {exc}"


def extract_json_object(raw_text: str) -> dict:
    txt = clean_text(raw_text)
    if not txt:
        return {}
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, flags=re.S | re.I)
    if fence:
        try:
            return json.loads(fence.group(1))
        except Exception:
            pass
    start = raw_text.find("{")
    end = raw_text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(raw_text[start : end + 1])
        except Exception:
            pass
    return {}


def normalize_ai_result(raw: dict, group_paths: list[Path], seq_index: int, sku_prefix: str = "SF-SLAB") -> dict:
    lead = group_paths[0]
    sku = get_or_assign_permanent_sku(lead.name, prefix=sku_prefix)

    # Title & Slug DIKUNCI: "Suar Slab Furniture Supplier - <no_urut>"
    title = f"Suar Slab Furniture Supplier - {seq_index}"
    slug_base = slugify(title, limit=65)

    kw_cluster = pick_longtail_cluster(sku)
    raw_cat = clean_text(raw.get("category"))
    category, labels, is_board = classify_slab_labels_and_category(raw, title, raw_cat)
    specs = deterministic_specs(sku, category)

    price_digits = re.sub(r"[^0-9]", "", str(raw.get("price_usd") or raw.get("price") or specs["price_usd"]))
    if not price_digits or not (150 <= int(price_digits) <= 25000):
        price_digits = specs["price_usd"]

    lead_summary = clean_text(raw.get("lead_summary") or raw.get("description")) or (
        f"{title} by Sultan Furniture (Indonesia Suar Slab Sultan Furniture) is a single-piece kiln-dried Indonesian Suar wood slab "
        f"(Samanea saman) measuring {specs['metric_str']} ({specs['imperial_str']}) with 10%–12% moisture stability, SVLK V-Legal certification, and ISPM-15 export crating."
    )

    alts = [clean_text(x) for x in (raw.get("image_alts") or []) if clean_text(x)]
    img_titles = [clean_text(x) for x in (raw.get("image_titles") or []) if clean_text(x)]
    img_captions = [clean_text(x) for x in (raw.get("image_captions") or []) if clean_text(x)]

    item = {
        "sku": sku,
        "title": title,
        "keyword": "Suar Slab Furniture Supplier",
        "secondary_keyword": "Indonesia Suar Slab Sultan Furniture",
        "target_keywords": kw_cluster,
        "is_board_slab": is_board,
        "category": category,
        "google_product_category": "Furniture > Tables > Kitchen & Dining Room Tables",
        "labels": labels,
        "finishing": clean_text(raw.get("finishing")) or "Natural Matte Polyurethane (Custom Satin PU, Hardwax Oil, or Raw Unfinished Available)",
        "color": clean_text(raw.get("color")) or "Deep Chocolate Heartwood and Golden-Amber Sapwood",
        "table_base": clean_text(raw.get("table_base")) or ("Slab Only (Unmounted Solid Wood Board)" if is_board else "Custom Matte Black Steel or Solid Wood Base"),
        "description": lead_summary,
        "lead_summary": lead_summary,
        "desc_p1": clean_text(raw.get("desc_p1")),
        "desc_p2": clean_text(raw.get("desc_p2")),
        "desc_p3": clean_text(raw.get("desc_p3")),
        "supplier_p1": clean_text(raw.get("supplier_p1")),
        "supplier_p2": clean_text(raw.get("supplier_p2")),
        "spec_notes": clean_text(raw.get("spec_notes")),
        "image_alts": alts[:6],
        "image_titles": img_titles[:6],
        "image_captions": img_captions[:6],
        "length_cm": specs["length_cm"],
        "width_cm": specs["width_cm"],
        "thickness_cm": specs["thickness_cm"],
        "dimensions_metric": specs["metric_str"],
        "dimensions_imperial": specs["imperial_str"],
        "weight_kg": specs["weight_kg"],
        "seats": specs["seats"],
        "seo_slug": slug_base,
        "price_usd": price_digits,
        "image_files": [p.name for p in group_paths],
    }
    return item


def dims_slug(l_cm: int, w_cm: int) -> str:
    return f"{l_cm}x{w_cm}cm"


def analyze_image_local(
    image_path: Path,
    model: str = DEFAULT_OLLAMA_MODEL,
    host: str = DEFAULT_OLLAMA_HOST,
    product_hint: str = "",
    timeout: int = 160,
    image_paths: list[Path] | None = None,
) -> dict:
    targets = list(image_paths[:6]) if image_paths else [image_path]
    b64_list = [encode_image_optimized(p, max_side=576) for p in targets]
    prompt = (
        f"Inspect all {len(b64_list)} photos (Photo 1 to Photo {len(b64_list)}) of this Indonesian Suar wood slab carefully. "
        "Write rich, non-thin-content descriptions (lead_summary, desc_p1, desc_p2, desc_p3, supplier_p1, supplier_p2, spec_notes) "
        "and accurate per-photo image_alts, image_titles, and image_captions matching each photo's visual details."
    )
    if product_hint:
        prompt += f" Context: {product_hint}"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt, "images": b64_list},
        ],
        "stream": False,
        "think": False,
        "format": "json",
        "keep_alive": "30m",
        "options": {"temperature": 0.45, "num_ctx": 3200, "num_predict": 1400, "num_batch": 512},
    }
    req = urllib.request.Request(
        host.rstrip("/") + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    content = clean_text((data.get("message") or {}).get("content"))
    return extract_json_object(content)


def write_catalog_files(plan_items: list[dict], output_json: Path, output_csv: Path | None) -> None:
    output_json.write_text(
        json.dumps({"items": plan_items}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if output_csv is not None:
        fields = [
            "sku", "title", "labels", "category", "dimensions_metric",
            "weight_kg", "price_usd", "finishing", "color", "seo_slug", "image_files", "description",
        ]
        with output_csv.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            for it in plan_items:
                row = {k: it.get(k, "") for k in fields}
                row["labels"] = ", ".join(it.get("labels") or [])
                row["image_files"] = ", ".join(it.get("image_files") or [])
                w.writerow(row)


def scan_folder_to_catalog(
    images_dir: Path,
    output_json: Path,
    output_csv: Path | None,
    model: str = DEFAULT_OLLAMA_MODEL,
    host: str = DEFAULT_OLLAMA_HOST,
    sku_prefix: str = "SF-SLAB",
    product_hint: str = "",
    limit: int = 5,
    group_size: int = 6,
) -> tuple[list[dict], int]:
    cache = load_json_dict(DEFAULT_CACHE_FILE)
    groups = group_images(list_candidate_images(images_dir), group_size=group_size)
    existing_items: list[dict] = []
    if output_json.exists():
        try:
            old = json.loads(output_json.read_text(encoding="utf-8"))
            if isinstance(old, dict) and isinstance(old.get("items"), list):
                existing_items = old["items"]
        except Exception:
            pass

    existing_by_lead: dict[str, dict] = {}
    for it in existing_items:
        imgs = it.get("image_files") or []
        if imgs:
            existing_by_lead[str(imgs[0]).strip().lower()] = it

    processed_new = 0
    new_items: list[dict] = []
    for idx, grp in enumerate(groups, start=1):
        lead = grp[0]
        ck = make_cache_key(lead, model)
        if ck in cache:
            new_items.append(normalize_ai_result(cache[ck], grp, seq_index=idx, sku_prefix=sku_prefix))
            continue

        if processed_new >= max(1, limit):
            if lead.name.lower() in existing_by_lead:
                new_items.append(existing_by_lead[lead.name.lower()])
            continue

        print(f"[AI VISION v4.2] Analyzing group #{idx}: {lead.name} ({len(grp)} photos)...")
        try:
            raw = analyze_image_local(lead, model=model, host=host, product_hint=product_hint, image_paths=grp)
            cache[ck] = raw
            save_json_dict(DEFAULT_CACHE_FILE, cache)
            new_items.append(normalize_ai_result(raw, grp, seq_index=idx, sku_prefix=sku_prefix))
            processed_new += 1
        except Exception as exc:
            print(f"[WARN] AI analysis failed for {lead.name}: {exc}")

    seen_leads = {(it.get("image_files") or [""])[0].lower() for it in new_items}
    merged = list(new_items)
    for it in existing_items:
        lead_name = str((it.get("image_files") or [""])[0]).lower()
        if lead_name and lead_name not in seen_leads:
            merged.append(it)

    write_catalog_files(merged, output_json, output_csv)
    remaining = count_uncached_groups(images_dir, model=model, group_size=group_size)
    return merged, remaining


def main() -> None:
    parser = argparse.ArgumentParser(description="Suar Slab Local Vision Analyzer v4.2 (Raw Slab & Suar Slab SEO)")
    parser.add_argument("--images-dir", default="images")
    parser.add_argument("--output-json", default="products_plan_ai.json")
    parser.add_argument("--output-csv", default="katalog_ai.csv")
    parser.add_argument("--model", default=DEFAULT_OLLAMA_MODEL)
    parser.add_argument("--host", default=DEFAULT_OLLAMA_HOST)
    parser.add_argument("--sku-prefix", default="SF-SLAB")
    parser.add_argument(
        "--product-hint",
        default="Suar Slab Furniture Supplier & Indonesia Suar Slab Furniture Supplier in Jepara - single-piece kiln-dried Samanea saman wood boards & live edge slabs with SVLK V-Legal and ISPM-15 crating.",
    )
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--group-size", type=int, default=6)
    parser.add_argument("--count-pending", action="store_true")
    args = parser.parse_args()

    images_dir = Path(args.images_dir)
    if args.count_pending:
        print(count_uncached_groups(images_dir, model=args.model, group_size=args.group_size))
        return

    ok, msg = check_ollama_ready(host=args.host, model=args.model)
    if not ok:
        print(f"[ERROR] {msg}")
        sys.exit(1)

    merged, remaining = scan_folder_to_catalog(
        images_dir=images_dir,
        output_json=Path(args.output_json),
        output_csv=Path(args.output_csv) if args.output_csv else None,
        model=args.model,
        host=args.host,
        sku_prefix=args.sku_prefix,
        product_hint=args.product_hint,
        limit=args.limit,
        group_size=args.group_size,
    )
    print(f"[OK] Total catalog items: {len(merged)} | Remaining uncached groups: {remaining}")


if __name__ == "__main__":
    main()
