# -*- coding: utf-8 -*-
"""
LOCAL VISION ANALYZER v4.0 — SUAR SLAB FURNITURE SUPPLIER (https://suarslab.furnituresultan.com/)
Rombak Total v4.0:
- Google Merchant Center / Google Shopping Ready (GTIN/MPN, SKU unik, Condition, Availability, ShippingDetails, MerchantReturnPolicy, Price USD, High-Res 1200x800 Image).
- Google Images Domination ("Moncer di Google Images"):
  * Menyebar 6 gambar HD (1200x800 px) ke dalam 6 sub-bagian editorial ber-heading <h2> dengan teks unik di sekitar tiap gambar.
  * Setiap gambar memakai <figure> + <figcaption> + atribut alt & title panjang dan spesifik (angle, ukuran cm & inci, spesies Samanea saman, sertifikasi SVLK).
  * Mengubah semua URL gambar ke resolusi penuh /s1600/ (1200x800 px) dan menghilangkan grid penumpuk .sf-slab-row.
- Anti-Scaled Content / Anti-Duplicate:
  * Judul, slug, dimensi pasti (cm & inci), berat estimasi, sudut pandang copywriting, dan harga unik dihitung deterministik per SKU + analisis visual AI Vision.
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

SUAR_LABEL_RULES = [
    (r"\bbookmatch", "Bookmatched Slabs"),
    (r"\bepoxy|\bresin|\briver\b", "Epoxy Slabs"),
    (r"\bcoffee\b|\bside\s+table\b|\bcookie\b", "Coffee Tables"),
    (r"\bbar\s+top|\bcounter|\bisland\b", "Bar Tops"),
    (r"\braw\s+slab|\bunfinished|\brough\b", "Raw Slabs"),
    (r"\bdining|\bconference|\btable\b|\bslab\b", "Dining Tables"),
]

# Dimensi & harga FOB realistis per kategori (unik per slab untuk Google Shopping & SEO)
DIMENSION_PRESETS = {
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
    "Raw Slabs": [
        (210, 88, 7.5, 6, 1350),
        (235, 94, 8.0, 8, 1520),
        (255, 98, 8.0, 8, 1690),
        (275, 104, 8.0, 10, 1890),
        (295, 108, 8.5, 10, 2120),
        (315, 114, 8.5, 12, 2390),
        (340, 118, 9.0, 14, 2690),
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

BUYER_INTENT_ANGLES = [
    {
        "tag": "Wholesale Live Edge Dining Slab",
        "lead_hook": "Milled from a single continuous trunk in Jepara, Central Java, this solid kiln-dried Indonesian Suar wood slab (Samanea saman) delivers high-contrast chocolate heartwood and golden sapwood for bespoke dining rooms and hospitality spaces.",
        "buyer_use": "Ideal for custom dining table makers, boutique hotels, and wholesale slab importers seeking ready-to-finish or matte-sealed tropical hardwood tops.",
    },
    {
        "tag": "Kiln-Dried Monkey Pod Conference Top",
        "lead_hook": "Engineered for commercial boardrooms, luxury villas, and architectural interiors, this single-piece Monkey Pod (Rain Tree) live edge tabletop is chamber kiln-dried to 10%–12% moisture content for four-season dimensional stability.",
        "buyer_use": "Supplied direct from our Jepara factory with precision-planed flatness, optional butterfly key stabilization, and custom steel or solid wood base pairing.",
    },
    {
        "tag": "Export-Grade Samanea Saman Wood Slab",
        "lead_hook": "Hand-selected by Sultan Furniture in Jepara, this heavy-gauge solid Suar slab preserves authentic organic live edge contours and interlocking grain figure without finger-joints or glued seams.",
        "buyer_use": "Prepared for international LCL and FCL container shipments with full SVLK V-Legal timber legality documentation and ISPM-15 heat-treated crating.",
    },
    {
        "tag": "Custom Live Edge Rain Tree Tabletop",
        "lead_hook": "Showcasing dramatic natural edge movement and warm amber-to-espresso grain transitions, this solid Indonesian Rain Tree slab brings organic sculptural presence to residential and commercial interiors.",
        "buyer_use": "Available in natural matte polyurethane, satin PU, hardwax oil, or raw kiln-dried surfaces for global furniture retailers and interior contractors.",
    },
]

SYSTEM_PROMPT = """You are a Senior Export Furniture Copywriter, Google Shopping Feed Specialist & Technical SEO Expert for Sultan Furniture (https://suarslab.furnituresultan.com/) in Jepara, Central Java, Indonesia.
Inspect the uploaded Indonesian Suar wood / Monkey Pod / Rain Tree (Samanea saman) product photo and return ONLY 1 valid JSON object.

STRICT GOOGLE SHOPPING & GOOGLE IMAGES SEO RULES:
1. NEVER generate numbered generic titles like "Suar Slab Furniture Supplier - 1" or keyword-stuffed spam.
2. Create a UNIQUE, descriptive, high-converting Google Shopping product title (50-72 chars) based on visible visual traits in the photo (wood grain contrast, live edge contour, slab shape, base presence, finish). Example: "Single-Piece Live Edge Suar Wood Dining Slab with Golden Sapwood" or "Kiln-Dried Monkey Pod Conference Tabletop Slab Natural Matte Finish".
3. Timber species is ALWAYS Solid Indonesian Suar Wood / Monkey Pod / Rain Tree (Samanea saman), kiln-dried 10%-12% MC, SVLK V-Legal certified, ISPM-15 export crated in Jepara, Indonesia.
4. Category MUST be strictly one of: "Dining Tables", "Raw Slabs", "Bookmatched Slabs", "Coffee Tables", "Bar Tops", "Epoxy Slabs".
5. Provide 6 distinct editorial image sections ("photo_sections")—one for each of the 6 photos—with a unique H2 heading, 2-sentence contextual paragraph, descriptive alt text (rich in visual & product search terms for Google Images), and short caption so Google Images indexes all 6 photos independently.

Required JSON schema:
{
  "unique_title": "Unique descriptive product title without numbers (50-72 chars)",
  "category": "Dining Tables | Raw Slabs | Bookmatched Slabs | Coffee Tables | Bar Tops | Epoxy Slabs",
  "finishing": "Visible surface finish (e.g., Natural Matte Polyurethane, Satin PU, Hardwax Oil, or Raw Kiln-Dried Unfinished)",
  "color": "Accurate wood tone visible in photo (e.g., Deep Chocolate Brown Heartwood with Golden-Amber Sapwood)",
  "table_base": "Slab Only or visible base (e.g., Slab Only — Custom Matte Black Powder-Coated Steel or Solid Wood Bases Available)",
  "google_product_category": "Furniture > Tables > Kitchen & Dining Room Tables",
  "lead_summary": "2 crisp, authoritative English sentences introducing this specific slab by Sultan Furniture Jepara, highlighting its visual character, 10-12% kiln-dried stability, SVLK V-Legal legality, and worldwide ISPM-15 export shipping.",
  "photo_sections": [
    {
      "h2": "Full Top View & Organic Live Edge Silhouette",
      "body": "2 natural sentences describing the full slab silhouette, natural edge contour, and proportions visible in photo 1.",
      "alt": "Descriptive Google Images alt text for photo 1 including Samanea saman, live edge suar slab, and Jepara Indonesia",
      "caption": "Full top view showcasing the single-piece live edge contour and natural proportions."
    },
    {
      "h2": "Contrasting Heartwood and Golden Sapwood Grain Pattern",
      "body": "2 natural sentences describing the close-up interlocking wood grain, color transition, and figure in photo 2.",
      "alt": "Close-up Indonesian Suar wood Monkey Pod Samanea saman heartwood and sapwood grain detail",
      "caption": "Macro detail of natural dark heartwood contrasted against warm golden sapwood."
    },
    {
      "h2": "Solid Single-Piece Trunk Thickness & Hand-Sanded Edge Profile",
      "body": "2 natural sentences describing the solid non-jointed slab thickness and smooth hand-sanded bark-free live edge in photo 3.",
      "alt": "Solid thick live edge Rain Tree dining tabletop profile hand-sanded finish",
      "caption": "Side profile highlighting solid single-piece trunk thickness and smooth live edge."
    },
    {
      "h2": "Precision Surface Planing & Protective Polyurethane Finish",
      "body": "2 natural sentences describing the multi-grit sanding smoothness, protective coating, and custom finish options in photo 4.",
      "alt": "Natural matte polyurethane finish on kiln-dried Suar wood tabletop surface",
      "caption": "Multi-grit sanded surface sealed with low-VOC natural matte polyurethane."
    },
    {
      "h2": "Chamber Kiln-Dried 10%-12% Moisture Stability & Underside Prep",
      "body": "2 natural sentences explaining chamber kiln-drying to 10%-12% MC, pin moisture meter verification, and warp resistance for US/EU/AU climates in photo 5.",
      "alt": "Kiln-dried 10-12 percent moisture content Indonesian Suar slab underside flatness inspection",
      "caption": "Kiln-dried underside verified at 10%-12% moisture content for four-season stability."
    },
    {
      "h2": "SVLK V-Legal Timber Certification & ISPM-15 Export Crating",
      "body": "2 natural sentences detailing SVLK V-Legal export compliance and custom heat-treated ISPM-15 wooden crate packaging for LCL/FCL container shipping in photo 6.",
      "alt": "SVLK V-Legal certified Suar slab packed in ISPM-15 heat-treated export wooden crate",
      "caption": "Export-ready packaging with SVLK V-Legal certification and ISPM-15 heat-treated crating."
    }
  ]
}"""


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
    return f"v4_shopping|{image_path.name.lower()}|{st.st_size}|{model}"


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


def extract_suar_labels(category: str, title: str) -> list[str]:
    text = f"{category} {title}".lower()
    for pat, lbl in SUAR_LABEL_RULES:
        if re.search(pat, text, flags=re.I):
            return [lbl]
    return ["Raw Slabs"]


def deterministic_specs(sku: str, category: str) -> dict:
    presets = DIMENSION_PRESETS.get(category) or DIMENSION_PRESETS["Raw Slabs"]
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
    """
    Menyusun HTML produk berstruktur editorial (6 foto HD tersebar di bawah 6 heading <h2> berbeda)
    + spesifikasi Google Merchant Center / Shopping + JSON-LD Product lengkap.
    """
    urls = image_urls or item.get("image_files") or []
    sku = html.escape(item["sku"])
    lead = html.escape(item["description"])
    buyer_use = html.escape(item.get("buyer_use") or "")
    sections = item.get("photo_sections") or []

    def render_photo_block(idx: int, eager: bool = False, include_heading: bool = True) -> str:
        if idx >= len(urls):
            return ""
        src = html.escape(urls[idx])
        sec = sections[idx] if idx < len(sections) else {}
        h2_txt = html.escape(clean_text(sec.get("h2")) or f"{item['title']} - Detail View {idx + 1}")
        body_txt = html.escape(clean_text(sec.get("body")) or "")
        alt_txt = html.escape(clean_text(sec.get("alt")) or f"{item['title']} - View {idx + 1} Indonesian Suar Slab")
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

    # Sebar foto #2, #3, #4 masing-masing dengan H2 + paragraf konteks unik (kunci agar semua foto masuk Google Images)
    blocks.append(render_photo_block(1, eager=False, include_heading=True))
    blocks.append(render_photo_block(2, eager=False, include_heading=True))
    blocks.append(render_photo_block(3, eager=False, include_heading=True))

    # Tabel Spesifikasi Google Shopping & Ekspor B2B
    blocks.extend([
        "<h2>Product Specifications &amp; Export Compliance</h2>",
        "<table><thead><tr><th>Specification</th><th>Detail</th></tr></thead><tbody>",
        f"<tr><td>SKU / MPN</td><td><strong>{sku}</strong></td></tr>",
        "<tr><td>Brand &amp; Manufacturer</td><td>Sultan Furniture (Jepara, Central Java, Indonesia)</td></tr>",
        "<tr><td>Timber Species</td><td>Solid Indonesian Suar Wood / Monkey Pod / Rain Tree (<em>Samanea saman</em>)</td></tr>",
        "<tr><td>Construction</td><td>Single-Piece Solid Live Edge Slab (Non-Jointed)</td></tr>",
        f"<tr><td>Dimensions (Metric)</td><td>{html.escape(item['dimensions_metric'])}</td></tr>",
        f"<tr><td>Dimensions (Imperial)</td><td>{html.escape(item['dimensions_imperial'])}</td></tr>",
        f"<tr><td>Net Weight (Kiln-Dried)</td><td>~{item['weight_kg']} kg</td></tr>",
        f"<tr><td>Seating Capacity</td><td>{item['seats']} People</td></tr>",
        "<tr><td>Moisture Content</td><td>Kiln-Dried 10% to 12% MC (Pin Moisture Meter Verified)</td></tr>",
        f"<tr><td>Surface Finish</td><td>{html.escape(item['finishing'])}</td></tr>",
        f"<tr><td>Color &amp; Grain Tone</td><td>{html.escape(item['color'])}</td></tr>",
        f"<tr><td>Base Configuration</td><td>{html.escape(item['table_base'])}</td></tr>",
        "<tr><td>Condition &amp; Availability</td><td>Brand New — Made to Order (Lead Time 3–5 Weeks)</td></tr>",
        "<tr><td>Timber Legality</td><td>SVLK / V-Legal Certified Indonesian Legal Wood</td></tr>",
        "<tr><td>Export Packaging &amp; Port</td><td>ISPM-15 Heat-Treated Wooden Crate (FOB Semarang / Surabaya)</td></tr>",
        "</tbody></table>",
    ])

    # Sebar foto #5 dan #6 di bawah tabel spesifikasi dengan H2 + paragraf unik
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
        "category": item.get("google_product_category") or "Furniture > Tables > Kitchen & Dining Room Tables",
        "material": "Solid Indonesian Suar Wood (Samanea saman / Monkey Pod / Rain Tree)",
        "color": item["color"],
        "image": urls,
        "description": item["description"],
        "brand": {"@type": "Brand", "name": "Sultan Furniture"},
        "manufacturer": {
            "@type": "Organization",
            "name": "Sultan Furniture",
            "url": f"{SITE_BASE_URL}/",
        },
        "weight": {
            "@type": "QuantitativeValue",
            "value": item["weight_kg"],
            "unitCode": "KGM",
        },
        "width": {
            "@type": "QuantitativeValue",
            "value": item["width_cm"],
            "unitCode": "CMT",
        },
        "depth": {
            "@type": "QuantitativeValue",
            "value": item["length_cm"],
            "unitCode": "CMT",
        },
        "height": {
            "@type": "QuantitativeValue",
            "value": item["thickness_cm"],
            "unitCode": "CMT",
        },
        "offers": {
            "@type": "Offer",
            "url": product_url,
            "priceCurrency": "USD",
            "price": str(item["price_usd"]),
            "priceValidUntil": "2027-12-31",
            "itemCondition": "https://schema.org/NewCondition",
            "availability": "https://schema.org/MadeToOrder",
            "seller": {"@type": "Organization", "name": "Sultan Furniture"},
            "shippingDetails": [
                {
                    "@type": "OfferShippingDetails",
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
    sku_num = sku.split("-")[-1]

    digest = hashlib.sha256(sku.encode("utf-8")).digest()
    variant = BUYER_INTENT_ANGLES[digest[1] % len(BUYER_INTENT_ANGLES)]

    raw_cat = clean_text(raw.get("category"))
    raw_title = clean_text(raw.get("unique_title") or raw.get("title"))
    if not raw_title or re.match(r"^suar slab furniture supplier\s*[-#]?\s*\d*$", raw_title, flags=re.I):
        raw_title = f"Single-Piece Live Edge Indonesian Suar Wood Slab ({variant['tag']})"

    labels = extract_suar_labels(raw_cat, raw_title)
    category = labels[0]
    specs = deterministic_specs(sku, category)

    dim_tag = f"{specs['length_cm']}x{specs['width_cm']} cm"
    if dim_tag not in raw_title.lower():
        title = f"{raw_title} {dim_tag} ({sku})"
    else:
        title = f"{raw_title} ({sku})"

    slug_base = f"{slugify(raw_title, limit=48)}-{specs['length_cm']}x{specs['width_cm']}cm-{sku_num}"

    price_digits = re.sub(r"[^0-9]", "", str(raw.get("price_usd") or raw.get("price") or specs["price_usd"]))
    if not price_digits or not (150 <= int(price_digits) <= 25000):
        price_digits = specs["price_usd"]

    lead_summary = clean_text(raw.get("lead_summary") or raw.get("description"))
    if not lead_summary:
        lead_summary = (
            f"{variant['lead_hook']} Measuring {specs['metric_str']} ({specs['imperial_str']}), "
            f"this piece ships worldwide from Sultan Furniture Jepara with SVLK V-Legal certification and ISPM-15 export crating."
        )

    raw_sections = raw.get("photo_sections") if isinstance(raw.get("photo_sections"), list) else []
    default_sections = [
        {
            "h2": f"Full Top View & Live Edge Contour ({dim_tag})",
            "body": f"This single-piece Indonesian Suar wood slab ({specs['metric_str']}) retains the authentic organic contour of a mature Samanea saman trunk, hand-planed to a level surface ready for residential dining or commercial hospitality projects.",
            "alt": f"{raw_title} {dim_tag} full top view Indonesian Suar wood slab Jepara",
            "caption": f"Full top view of {raw_title} ({dim_tag}) showing natural live edge silhouette.",
        },
        {
            "h2": "Contrasting Heartwood and Golden Sapwood Grain Figure",
            "body": "Close inspection reveals the signature two-tone contrast of Indonesian Suar (Monkey Pod), pairing rich chocolate-brown heartwood with warm golden-amber sapwood and swirling tropical grain movement.",
            "alt": f"Close-up Samanea saman Monkey Pod heartwood and sapwood grain on {raw_title}",
            "caption": "Close-up detail of interlocking dark heartwood and golden sapwood grain.",
        },
        {
            "h2": f"Solid {specs['thickness_cm']} cm Single-Piece Thickness & Hand-Sanded Edge",
            "body": f"Milled from one continuous slab without finger-joints or laminated strips, the {specs['thickness_cm']} cm thick profile is carefully debarked and hand-sanded smooth while preserving natural edge curves.",
            "alt": f"Solid {specs['thickness_cm']} cm thick live edge Rain Tree tabletop side profile {sku}",
            "caption": f"Side edge profile demonstrating solid {specs['thickness_cm']} cm single-piece slab thickness.",
        },
        {
            "h2": "Multi-Grit Sanding & Protective Polyurethane Surface Finish",
            "body": "Each tabletop is sanded through progressive fine grits and sealed with low-VOC natural matte polyurethane to highlight wood depth while resisting moisture, heat, and daily wear.",
            "alt": f"Natural matte polyurethane surface finish detail on {raw_title} {dim_tag}",
            "caption": "Smooth multi-grit sanded tabletop finished in natural matte polyurethane.",
        },
        {
            "h2": "Chamber Kiln-Dried 10%–12% Moisture Stability",
            "body": "Before export finishing, every slab undergoes controlled kiln-drying to 10%–12% moisture content and pin-meter verification to prevent warping or splitting in four-season climates across North America, Europe, and Australia.",
            "alt": f"Kiln-dried 10-12 percent moisture content Suar slab underside flatness check {sku}",
            "caption": "Precision-planed flat underside verified to 10%–12% kiln-dried moisture content.",
        },
        {
            "h2": "SVLK V-Legal Certification & ISPM-15 Export Crating",
            "body": "Supplied directly by Sultan Furniture in Jepara, every shipment includes official Indonesian SVLK V-Legal timber legality documents and custom heat-treated ISPM-15 wooden crating for safe LCL or FCL ocean freight.",
            "alt": f"SVLK V-Legal certified Suar slab in ISPM-15 heat-treated export crate {sku}",
            "caption": "Export-grade packaging with SVLK V-Legal documentation and ISPM-15 wooden crate.",
        },
    ]

    photo_sections = []
    for i in range(len(group_paths)):
        src_s = raw_sections[i] if i < len(raw_sections) and isinstance(raw_sections[i], dict) else {}
        def_s = default_sections[i] if i < len(default_sections) else default_sections[-1]
        photo_sections.append({
            "h2": clean_text(src_s.get("h2")) or def_s["h2"],
            "body": clean_text(src_s.get("body")) or def_s["body"],
            "alt": clean_text(src_s.get("alt")) or def_s["alt"],
            "caption": clean_text(src_s.get("caption")) or def_s["caption"],
        })

    g_cat = clean_text(raw.get("google_product_category"))
    if not g_cat.startswith("Furniture"):
        g_cat = "Furniture > Tables > Kitchen & Dining Room Tables"

    item = {
        "sku": sku,
        "title": title,
        "keyword": "Indonesia Suar Slab Furniture Supplier",
        "category": category,
        "google_product_category": g_cat,
        "labels": labels,
        "finishing": clean_text(raw.get("finishing")) or "Natural Matte Polyurethane (Custom Satin PU, Hardwax Oil, or Raw Unfinished Available)",
        "color": clean_text(raw.get("color")) or "Deep Chocolate Heartwood and Golden-Amber Sapwood",
        "table_base": clean_text(raw.get("table_base")) or "Slab Only (Custom Matte Black Steel or Solid Wood Bases Available)",
        "description": lead_summary,
        "buyer_use": variant["buyer_use"],
        "extra": photo_sections[1]["body"],
        "length_cm": specs["length_cm"],
        "width_cm": specs["width_cm"],
        "thickness_cm": specs["thickness_cm"],
        "dimensions_metric": specs["metric_str"],
        "dimensions_imperial": specs["imperial_str"],
        "weight_kg": specs["weight_kg"],
        "seats": specs["seats"],
        "photo_sections": photo_sections,
        "seo_slug": slug_base,
        "price_usd": price_digits,
        "image_files": [p.name for p in group_paths],
    }
    item["body_html"] = build_google_shopping_editorial_html(item)
    return item


def analyze_image_local(
    image_path: Path,
    model: str = DEFAULT_OLLAMA_MODEL,
    host: str = DEFAULT_OLLAMA_HOST,
    product_hint: str = "",
    timeout: int = 120,
) -> dict:
    b64 = encode_image_optimized(image_path, max_side=448)
    user_prompt = (
        "Inspect this Indonesian Suar wood / Monkey Pod / Rain Tree (Samanea saman) photo and generate unique Google Shopping & Google Images SEO metadata in JSON."
        + (f" Context: {product_hint}" if product_hint else "")
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt, "images": [b64]},
        ],
        "stream": False,
        "think": False,
        "format": "json",
        "keep_alive": "30m",
        "options": {"temperature": 0.45, "num_ctx": 1800, "num_predict": 850, "num_batch": 512},
    }
    req = urllib.request.Request(
        host.rstrip("/") + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        resp_data = json.loads(resp.read().decode("utf-8", errors="replace"))
    content = clean_text((resp_data.get("message") or {}).get("content"))
    return extract_json_object(content)


def write_catalog_files(plan_items: list[dict], output_json: Path, output_csv: Path | None) -> None:
    output_json.write_text(
        json.dumps({"items": plan_items}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if output_csv is not None:
        fields = [
            "sku", "title", "category", "google_product_category", "dimensions_metric",
            "weight_kg", "price_usd", "finishing", "color", "seo_slug", "image_files", "description",
        ]
        with output_csv.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            for it in plan_items:
                row = {k: it.get(k, "") for k in fields}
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

        print(f"[AI VISION v4] Analyzing group #{idx}: {lead.name} ({len(grp)} photos)...")
        try:
            raw = analyze_image_local(lead, model=model, host=host, product_hint=product_hint)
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
    parser = argparse.ArgumentParser(description="Suar Slab Local Vision Analyzer v4.0 (Google Shopping & Images SEO)")
    parser.add_argument("--images-dir", default="images")
    parser.add_argument("--output-json", default="products_plan_ai.json")
    parser.add_argument("--output-csv", default="katalog_ai.csv")
    parser.add_argument("--model", default=DEFAULT_OLLAMA_MODEL)
    parser.add_argument("--host", default=DEFAULT_OLLAMA_HOST)
    parser.add_argument("--sku-prefix", default="SF-SLAB")
    parser.add_argument(
        "--product-hint",
        default="Direct Jepara export manufacturer (Indonesia Suar Slab Furniture Supplier) of single-piece kiln-dried Samanea saman live edge slabs with SVLK V-Legal and ISPM-15 crating.",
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
