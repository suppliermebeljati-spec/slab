# -*- coding: utf-8 -*-
"""
SUAR SLAB SEO COPYWRITING ENGINE v5.0 — SUAR SLAB FURNITURE SUPPLIER
- Judul DIKUNCI: "Suar Slab Furniture Supplier - <no_urut>"
- Heading H2 & H3 DIKUNCI:
  - <h2>Indonesia Suar Slab Sultan Furniture</h2>
  - <h3>Supplier Suar Slab</h3>
  - <h2>Suar Slab Supplier Specification</h2>
- Anti-Thin Content: Deskripsi multi-paragraf mendalam + tabel spesifikasi 18 baris + catatan teknis QC & ekspor.
- Gambar (alt, title, baris pertama figcaption): selalu diawali judul produk, diikuti variasi pengamatan visual tiap foto.
"""

import html as html_lib
import json
import random
import re

DEFAULT_SITE_URL = "https://suarslab.furnituresultan.com/"
DEFAULT_COMPANY = "Sultan Furniture"
LOCKED_TITLE_PREFIX = "Suar Slab Furniture Supplier"

FALLBACK_DESC_P1 = [
    "Milled from a single continuous Indonesian rain tree trunk (Samanea saman), {title} delivers authentic natural live edges without finger-joints or laminated seams. The dramatic contrast between rich dark chocolate heartwood and warm golden-amber sapwood creates an unmistakable organic centerpiece for luxury dining rooms, executive boardrooms, and boutique hospitality interiors.",
    "Crafted at our Jepara timber mill from mature Indonesian Suar wood, {title} showcases flowing interlocking grain patterns and sculpted live-edge contours along both flanks. Every slab is carefully leveled on precision CNC planers and hand-sanded across progressive grits so the natural wood figure remains tactile, balanced, and visually commanding.",
    "Selected from sustainably sourced Central Java rain tree logs, {title} highlights the signature two-tone character that architects and custom furniture buyers seek worldwide. Its generous single-plank width and dense wood fiber structure support bold architectural proportions while retaining natural warmth and organic movement.",
]

FALLBACK_DESC_P2 = [
    "To ensure long-term dimensional stability across North American, European, Australian, and Middle Eastern climates, the slab undergoes controlled chamber kiln-drying to 10%–12% moisture content. Each board is inspected with calibrated pin moisture meters before surface sealing, minimizing seasonal movement, checking, or cupping after installation.",
    "Before any finish is applied, hairline natural checks are stabilized cleanly and edges are debarked by hand to preserve the tree's original silhouette without sharp splinters. Buyers may specify low-VOC natural matte polyurethane, satin PU, Rubio-style hardwax oil, or raw kiln-dried sanded preparation tailored to local finishing standards.",
    "Every tabletop is finished in a dust-controlled spray booth using durable commercial-grade coatings that resist daily moisture rings while keeping the wood grain clear and natural. Custom brass or matte-black butterfly inlays and recessed steel C-channels underneath can be added upon request for extra structural peace of mind.",
]

FALLBACK_DESC_P3 = [
    "Whether specified as an unmounted slab top for trade workshops or paired with powder-coated matte black steel, brushed brass, or solid Suar pedestal legs, {title} adapts effortlessly to residential dining spaces, luxury villas, and commercial restaurants.",
    "Architects and hospitality procurement teams rely on our consistent slab grading, uniform thickness calibration, and matched grain selection when outfitting multi-table dining halls, resort lobbies, and signature conference suites.",
    "Thanks to its thick single-slab profile and timeless organic edges, {title} pairs seamlessly with minimalist industrial steel legs, sculptural timber bases, or custom architectural metalwork.",
]

FALLBACK_SUPPLIER_P1 = [
    "As a direct factory Indonesia Suar Slab Sultan Furniture workshop in Jepara, Central Java, we control every stage from log selection and resawing to chamber kiln-drying, finishing, and export crating. Working directly with our mill eliminates middleman markups and gives wholesale importers, interior designers, and furniture retailers full transparency over slab dimensions, moisture logs, and pre-shipment photos.",
    "Operating from Jepara's established woodworking hub, our Supplier Suar Slab production team supports both single custom-slab orders and recurring 20ft/40ft FCL container programs. Clients receive clear SKU tracking, exact metric and imperial measurements, and live progress documentation prior to vessel loading at Semarang or Surabaya.",
]

FALLBACK_SUPPLIER_P2 = [
    "All export shipments include official Indonesian SVLK / V-Legal timber legality documentation and heat-treated ISPM-15 wooden crates engineered for safe LCL or FCL sea freight. Protective EPE foam wrapping, desiccant packs, and heavy-duty strapping safeguard every corner and live edge from workshop floor to destination warehouse.",
    "From hospitality project bids requiring 20+ matched dining tops to bespoke residential statement slabs, our export desk coordinates FOB Semarang/Surabaya or CIF port delivery with complete packing lists, SVLK V-Legal certificates, and ISPM-15 fumigation compliance.",
]

PHOTO_FALLBACKS = [
    ("Full top silhouette showcasing organic live-edge contour and heartwood-sapwood contrast", "Tampak Atas Penuh Live Edge", "Full top view displaying continuous single-piece grain flow and natural live edges."),
    ("Close-up Samanea saman interlocking chocolate heartwood and golden sapwood grain", "Detail Serat & Kontras Warna", "Macro grain inspection highlighting deep chocolate heartwood beside warm golden sapwood."),
    ("Solid non-jointed thick slab edge profile debarked and hand-sanded smooth", "Profil Ketebalan & Tepi Alami", "Side angle showing heavy-gauge single-plank thickness and smooth hand-sanded live edge."),
    ("Multi-grit sanded surface sealed with low-VOC natural matte protective coating", "Tekstur Finishing Permukaan", "Fine-sanded tabletop surface with natural matte protective finish."),
    ("Kiln-dried 10%-12% moisture content underside flatness and C-channel readiness", "Stabilitas Kiln-Dry 10-12% MC", "Underside flatness verified at 10%–12% kiln-dried moisture content."),
    ("SVLK V-Legal timber compliance and ISPM-15 heat-treated export wooden crating", "Standar Kemasan Ekspor ISPM-15", "Export-ready packaging with SVLK V-Legal documentation and ISPM-15 wooden crate."),
]


def clean_ws(val) -> str:
    return " ".join(str(val or "").split())


def html_esc(val) -> str:
    return html_lib.escape(clean_ws(val), quote=True)


def _to_s1600_url(url: str) -> str:
    u = clean_ws(url)
    if not u:
        return u
    return re.sub(r"/s\d+(?:-[a-zA-Z0-9_-]+)?/", "/s1600/", u)


def _parse_usd_price(val, default_price: str = "1850") -> str:
    raw = re.sub(r"[^0-9]", "", str(val or ""))
    if raw:
        n = int(raw)
        if 150 <= n <= 25000:
            return str(n)
    return default_price


def _extract_num(title: str, sku: str) -> int:
    m = re.search(r"-\s*(\d+)\s*$", title or "")
    if m:
        return int(m.group(1))
    m2 = re.search(r"(\d+)\s*$", sku or "")
    return int(m2.group(1)) if m2 else 1


def _strip_title_prefix(val: str, title: str) -> str:
    v = clean_ws(val)
    if not v:
        return ""
    v = re.sub(r"^" + re.escape(title) + r"\s*[-—:|]*\s*", "", v, flags=re.I).strip()
    v = re.sub(r"^" + re.escape(LOCKED_TITLE_PREFIX) + r"\s*(?:-\s*\d+)?\s*[-—:|]*\s*", "", v, flags=re.I).strip()
    return v


def build_suar_slab_html(
    item: dict,
    seller: dict,
    image_urls: list[str],
    rng: random.Random | None = None,
    used_titles: set[str] | None = None,
) -> tuple[str, dict]:
    sku = clean_ws(item.get("sku")) or "SF-SLAB-501"
    raw_title = clean_ws(item.get("title"))
    if raw_title.lower().startswith(LOCKED_TITLE_PREFIX.lower()):
        final_title = raw_title
    else:
        final_title = f"{LOCKED_TITLE_PREFIX} - 1"

    seed = _extract_num(final_title, sku)

    category = clean_ws(item.get("category")) or "Raw Slab"
    finishing = clean_ws(item.get("finishing")) or "Natural Matte Polyurethane (Custom Satin PU, Hardwax Oil, or Raw Unfinished Available)"
    color = clean_ws(item.get("color")) or "Deep Chocolate Heartwood and Golden-Amber Sapwood"
    table_base = clean_ws(item.get("table_base")) or "Slab Only (Custom Matte Black Steel or Solid Wood Bases Available)"
    metric_dim = clean_ws(item.get("dimensions_metric")) or "280 cm (L) x 105 cm (W) x 8.0 cm (T)"
    imperial_dim = clean_ws(item.get("dimensions_imperial")) or "110.2 in (9.2 ft) x 41.3 in x 3.15 in"
    seating = clean_ws(item.get("seating_capacity") or item.get("seats")) or "8–10 People"
    weight_kg = int(item.get("weight_kg") or 160)
    usd_price = _parse_usd_price(item.get("price_usd") or item.get("price"), "1850")

    site_url = clean_ws(seller.get("website")) or DEFAULT_SITE_URL
    if not site_url.endswith("/"):
        site_url += "/"
    live_url = clean_ws(item.get("live_url")) or site_url
    company = clean_ws(seller.get("company")) or DEFAULT_COMPANY

    clean_urls = [_to_s1600_url(u) for u in (image_urls or []) if clean_ws(u) and "/s320/" not in u]
    if not clean_urls:
        raise ValueError("Minimal 1 URL gambar HD Blogger diperlukan.")

    lead_text = clean_ws(item.get("lead_summary") or item.get("description")) or (
        f"{final_title} by {company} (Indonesia Suar Slab Sultan Furniture) is a single-piece kiln-dried Indonesian Suar wood slab "
        f"(Samanea saman) measuring {metric_dim}, engineered to 10%–12% moisture stability with SVLK V-Legal certification and ISPM-15 export crating."
    )

    desc_p1 = clean_ws(item.get("desc_p1")) or FALLBACK_DESC_P1[(seed - 1) % len(FALLBACK_DESC_P1)].format(title=final_title)
    desc_p2 = clean_ws(item.get("desc_p2")) or FALLBACK_DESC_P2[(seed - 1) % len(FALLBACK_DESC_P2)].format(title=final_title)
    desc_p3 = clean_ws(item.get("desc_p3")) or FALLBACK_DESC_P3[(seed - 1) % len(FALLBACK_DESC_P3)].format(title=final_title)

    supplier_p1 = clean_ws(item.get("supplier_p1")) or FALLBACK_SUPPLIER_P1[(seed - 1) % len(FALLBACK_SUPPLIER_P1)]
    supplier_p2 = clean_ws(item.get("supplier_p2")) or FALLBACK_SUPPLIER_P2[(seed - 1) % len(FALLBACK_SUPPLIER_P2)]

    spec_notes = clean_ws(item.get("spec_notes")) or (
        f"Every {final_title} unit undergoes full dimensional inspection, pin moisture meter verification (10%–12% MC), "
        f"flatness calibration, and SVLK V-Legal timber origin documentation before ISPM-15 heat-treated export crating at our Jepara facility."
    )

    raw_alts = item.get("image_alts") if isinstance(item.get("image_alts"), list) else []
    raw_titles = item.get("image_titles") if isinstance(item.get("image_titles"), list) else []
    raw_captions = item.get("image_captions") if isinstance(item.get("image_captions"), list) else []

    def render_fig(idx: int, eager: bool = False) -> str:
        if idx >= len(clean_urls):
            return ""
        u_esc = html_esc(clean_urls[idx])
        fb_alt, fb_title, fb_cap = PHOTO_FALLBACKS[idx % len(PHOTO_FALLBACKS)]

        alt_detail = _strip_title_prefix(raw_alts[idx], final_title) if idx < len(raw_alts) else ""
        title_detail = _strip_title_prefix(raw_titles[idx], final_title) if idx < len(raw_titles) else ""
        cap_detail = _strip_title_prefix(raw_captions[idx], final_title) if idx < len(raw_captions) else ""

        alt_full = html_esc(f"{final_title} — {alt_detail or fb_alt}")
        title_full = html_esc(f"{final_title} — {title_detail or fb_title}")
        cap_line2 = html_esc(cap_detail or fb_cap)
        pt_esc = html_esc(final_title)

        l_attr = "eager" if eager else "lazy"
        f_attr = ' fetchpriority="high"' if eager else ""

        return (
            f'<figure class="sf-editorial-fig" style="margin:0 0 24px 0;text-align:center;">'
            f'<a href="{u_esc}"><img alt="{alt_full}" border="0" decoding="async"{f_attr} height="800" loading="{l_attr}" '
            f'src="{u_esc}" style="width:100%;max-width:1200px;height:auto;border-radius:14px;" title="{title_full}" width="1200" /></a>'
            f'<figcaption style="margin-top:8px;font-size:13.5px;color:#5a4d43;text-align:center;"><strong>{pt_esc}</strong><br />{cap_line2}</figcaption>'
            f"</figure>"
        )

    blocks = [
        render_fig(0, eager=True),
        f'<p class="pdp-lead">{html_esc(lead_text)}</p>',
        "<h2>Indonesia Suar Slab Sultan Furniture</h2>",
        f"<p>{html_esc(desc_p1)}</p>",
        render_fig(1),
        f"<p>{html_esc(desc_p2)}</p>",
        render_fig(2),
        f"<p>{html_esc(desc_p3)}</p>",
        "<h3>Supplier Suar Slab</h3>",
        f"<p>{html_esc(supplier_p1)}</p>",
        "<ul>"
        "<li><strong>Factory-Direct Wholesale &amp; Custom Orders:</strong> Single statement slabs, bookmatched dining tops, or container-load (20ft/40ft FCL) hospitality programs.</li>"
        "<li><strong>Chamber Kiln-Dried 10%–12% MC:</strong> Stabilized for four-season indoor climates in the US, Europe, Australia, and Middle East.</li>"
        "<li><strong>SVLK V-Legal &amp; ISPM-15 Export Ready:</strong> Complete Indonesian legal timber certification and heat-treated crating FOB Semarang / Surabaya.</li>"
        "</ul>",
        render_fig(3),
        f"<p>{html_esc(supplier_p2)}</p>",
        "<h2>Suar Slab Supplier Specification</h2>",
        "<table><thead><tr><th>Specification</th><th>Detail</th></tr></thead><tbody>",
        f"<tr><td>Product Title</td><td><strong>{html_esc(final_title)}</strong></td></tr>",
        f"<tr><td>SKU / MPN</td><td><strong>{html_esc(sku)}</strong></td></tr>",
        "<tr><td>Supplier</td><td>Sultan Furniture — Jepara, Central Java, Indonesia</td></tr>",
        "<tr><td>Timber Species</td><td>Solid Indonesian Suar Wood / Monkey Pod / Rain Tree (<em>Samanea saman</em>)</td></tr>",
        "<tr><td>Construction</td><td>Single-Piece Solid Live Edge Slab (Non-Jointed, No Finger-Joints)</td></tr>",
        f"<tr><td>Dimensions (Metric)</td><td>{html_esc(metric_dim)}</td></tr>",
        f"<tr><td>Dimensions (Imperial)</td><td>{html_esc(imperial_dim)}</td></tr>",
        f"<tr><td>Net Weight (Kiln-Dried)</td><td>~{weight_kg} kg</td></tr>",
        f"<tr><td>Seating Capacity</td><td>{html_esc(str(seating))}</td></tr>",
        "<tr><td>Moisture Content</td><td>Kiln-Dried 10% to 12% MC (Pin Moisture Meter Verified)</td></tr>",
        f"<tr><td>Surface Finish</td><td>{html_esc(finishing)}</td></tr>",
        f"<tr><td>Color &amp; Grain Tone</td><td>{html_esc(color)}</td></tr>",
        f"<tr><td>Base Configuration</td><td>{html_esc(table_base)}</td></tr>",
        "<tr><td>Reinforcement Options</td><td>Recessed Steel C-Channels &amp; Custom Butterfly Keys (Optional)</td></tr>",
        "<tr><td>Timber Legality</td><td>SVLK / V-Legal Certified Indonesian Legal Wood</td></tr>",
        "<tr><td>Export Packaging</td><td>EPE Foam + Corrugated Wrap + ISPM-15 Heat-Treated Wooden Crate</td></tr>",
        "<tr><td>Origin &amp; Export Port</td><td>Jepara, Central Java, Indonesia (FOB Semarang / Surabaya)</td></tr>",
        "<tr><td>Production Lead Time</td><td>21–35 Days Custom Finishing &amp; Crating (LCL / 20ft / 40ft FCL)</td></tr>",
        "</tbody></table>",
        f"<p>{html_esc(spec_notes)}</p>",
        render_fig(4),
        render_fig(5),
    ]

    jsonld_obj = {
        "@context": "https://schema.org",
        "@type": "Product",
        "@id": f"{live_url}#product",
        "name": final_title,
        "sku": sku,
        "mpn": sku,
        "category": "Furniture > Tables > Kitchen & Dining Room Tables",
        "material": "Solid Indonesian Suar Wood (Samanea saman / Monkey Pod / Rain Tree)",
        "color": color,
        "image": clean_urls[:6],
        "description": lead_text,
        "brand": {"@type": "Brand", "name": company},
        "manufacturer": {"@type": "Organization", "name": company, "url": site_url},
        "weight": {"@type": "QuantitativeValue", "value": weight_kg, "unitCode": "KGM"},
        "offers": {
            "@type": "Offer",
            "url": live_url,
            "priceCurrency": "USD",
            "price": usd_price,
            "priceValidUntil": "2027-12-31",
            "itemCondition": "https://schema.org/NewCondition",
            "availability": "https://schema.org/MadeToOrder",
            "seller": {"@type": "Organization", "name": company},
            "shippingDetails": {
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
            },
            "hasMerchantReturnPolicy": {
                "@type": "MerchantReturnPolicy",
                "applicableCountry": ["US", "CA", "AU", "GB", "DE", "NL", "AE", "SG"],
                "returnPolicyCategory": "https://schema.org/MerchantReturnNotPermitted",
            },
        },
    }
    blocks.append(f'<script type="application/ld+json">{json.dumps(jsonld_obj, ensure_ascii=False, separators=(",", ":"))}</script>')

    meta_desc = f"{final_title} - Indonesia Suar Slab Sultan Furniture ({metric_dim}). Kiln-dried 10-12% MC, SVLK V-Legal & ISPM-15 export."
    if len(meta_desc) > 155:
        meta_desc = meta_desc[:152].rsplit(" ", 1)[0].rstrip(".,;:") + "."

    meta_bundle = {
        "title": final_title,
        "sku": sku,
        "meta_description": meta_desc,
        "labels": item.get("labels") or [category, "Suar Slab"],
        "price_usd": usd_price,
    }
    return "\n".join(b for b in blocks if b), meta_bundle
