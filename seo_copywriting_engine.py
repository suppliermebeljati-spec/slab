# -*- coding: utf-8 -*-
"""
SUAR SLAB SEO COPYWRITING ENGINE v4.0 — SULTAN FURNITURE (https://suarslab.furnituresultan.com/)
Rombak Total v4.0:
- Menghapus grid penumpuk .sf-slab-row yang menghambat pengindeksan multi-gambar di Google Images.
- Menyebar seluruh gambar (/s1600/ 1200x800 px) ke dalam 6 sub-bagian editorial ber-heading <h2> dengan teks unik.
- Mengoptimalkan JSON-LD Product untuk Google Shopping & Merchant Center (offers.url -> URL permalink produk, weight, width, depth, height, shippingDetails).
"""

import html as html_lib
import json
import random
import re

DEFAULT_SITE_URL = "https://suarslab.furnituresultan.com/"
DEFAULT_COMPANY = "Sultan Furniture"

PHOTO_SECTION_TEMPLATES = [
    (
        "Full Top Silhouette & Organic Live Edge Contour",
        "Milled from a single continuous Indonesian rain tree trunk, {title} preserves authentic natural live edges and balanced proportions for statement dining and hospitality tables.",
        "{title} full top view Indonesian Suar wood live edge slab Jepara",
        "Full top view of {title} showcasing organic live edge contour.",
    ),
    (
        "Contrasting Chocolate Heartwood & Golden Sapwood Grain",
        "Close-up grain inspection reveals the signature two-tone contrast of Samanea saman wood, pairing rich dark heartwood with warm golden-amber sapwood and swirling figure.",
        "Close-up Samanea saman Monkey Pod heartwood and sapwood grain detail {sku}",
        "Macro detail of natural dark heartwood and golden sapwood grain.",
    ),
    (
        "Solid Non-Jointed Trunk Thickness & Hand-Sanded Edge",
        "Cut from one solid slab without finger-joints or glued seams, the heavy-gauge edge profile is debarked and hand-sanded smooth to highlight natural trunk character.",
        "Solid thick live edge Rain Tree dining tabletop profile {title}",
        "Side profile highlighting solid single-piece trunk thickness and smooth edge.",
    ),
    (
        "Multi-Grit Sanding & Low-VOC Matte Polyurethane Finish",
        "The tabletop surface undergoes progressive fine-grit sanding and protective natural matte polyurethane sealing (with custom satin PU, hardwax oil, or raw unfinished options).",
        "Natural matte polyurethane finish on kiln-dried Suar wood tabletop {sku}",
        "Multi-grit sanded surface sealed with protective natural matte polyurethane.",
    ),
    (
        "Chamber Kiln-Dried 10%–12% Moisture Stability",
        "Every slab is chamber kiln-dried to 10%–12% moisture content and verified with a pin moisture meter to prevent warping or checking in four-season climates.",
        "Kiln-dried 10-12 percent moisture content Suar slab underside flatness {sku}",
        "Kiln-dried underside verified at 10%–12% moisture content for global climates.",
    ),
    (
        "SVLK V-Legal Timber Certification & ISPM-15 Export Crating",
        "Supplied direct from our Jepara factory with official Indonesian SVLK V-Legal timber legality documentation and custom heat-treated ISPM-15 wooden crates for LCL and FCL shipping.",
        "SVLK V-Legal certified Suar slab in ISPM-15 heat-treated export crate {sku}",
        "Export packaging with SVLK V-Legal certification and ISPM-15 wooden crate.",
    ),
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


def build_suar_slab_html(
    item: dict,
    seller: dict,
    image_urls: list[str],
    rng: random.Random | None = None,
    used_titles: set[str] | None = None,
) -> tuple[str, dict]:
    used_titles = used_titles or set()
    sku = clean_ws(item.get("sku")) or "SF-SLAB-501"
    final_title = clean_ws(item.get("title")) or f"Single-Piece Live Edge Indonesian Suar Wood Slab ({sku})"
    if final_title in used_titles:
        final_title = f"{final_title} ({sku})"

    category = clean_ws(item.get("category")) or "Dining Tables"
    finishing = clean_ws(item.get("finishing")) or "Natural Matte Polyurethane (Custom Satin PU, Hardwax Oil, or Raw Unfinished Available)"
    color = clean_ws(item.get("color")) or "Deep Chocolate Heartwood and Golden-Amber Sapwood"
    table_base = clean_ws(item.get("table_base")) or "Slab Only (Custom Matte Black Steel or Solid Wood Bases Available)"
    metric_dim = clean_ws(item.get("dimensions_metric")) or "280 cm (L) x 105 cm (W) x 8.0 cm (T)"
    imperial_dim = clean_ws(item.get("dimensions_imperial")) or "110.2 in (9.2 ft) x 41.3 in x 3.15 in"
    seating = clean_ws(item.get("seating_capacity") or item.get("seats")) or "10 People"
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

    lead_text = clean_ws(item.get("description")) or (
        f"Crafted in Jepara, Central Java by {company} (Indonesia Suar Slab Furniture Supplier), this single-piece "
        f"kiln-dried Indonesian Suar wood slab (Samanea saman) measures {metric_dim} with 10%–12% moisture stability, "
        f"SVLK V-Legal certification, and ISPM-15 export crating."
    )

    def render_fig(idx: int, eager: bool = False, with_h2: bool = True) -> str:
        if idx >= len(clean_urls):
            return ""
        u_esc = html_esc(clean_urls[idx])
        h2_tpl, body_tpl, alt_tpl, cap_tpl = PHOTO_SECTION_TEMPLATES[idx % len(PHOTO_SECTION_TEMPLATES)]
        h2_s = html_esc(h2_tpl.format(title=final_title, sku=sku))
        body_s = html_esc(body_tpl.format(title=final_title, sku=sku))
        alt_s = html_esc(alt_tpl.format(title=final_title, sku=sku))
        cap_s = html_esc(cap_tpl.format(title=final_title, sku=sku))
        l_attr = "eager" if eager else "lazy"
        f_attr = ' fetchpriority="high"' if eager else ""

        out_parts = []
        if with_h2:
            out_parts.append(f"<h2>{h2_s}</h2>")
            out_parts.append(f"<p>{body_s}</p>")
        out_parts.append(
            f'<figure class="sf-editorial-fig" style="margin:0 0 24px 0;text-align:center;">'
            f'<a href="{u_esc}"><img alt="{alt_s}" border="0" decoding="async"{f_attr} height="800" loading="{l_attr}" '
            f'src="{u_esc}" style="width:100%;max-width:1200px;height:auto;border-radius:14px;" title="{alt_s}" width="1200" /></a>'
            f'<figcaption style="margin-top:8px;font-size:13.5px;color:#5a4d43;text-align:center;">{cap_s}</figcaption>'
            f"</figure>"
        )
        return "\n".join(out_parts)

    blocks = [
        render_fig(0, eager=True, with_h2=False),
        f'<p class="pdp-lead">{html_esc(lead_text)}</p>',
        render_fig(1, with_h2=True),
        render_fig(2, with_h2=True),
        render_fig(3, with_h2=True),
        "<h2>Product Specifications &amp; Export Compliance</h2>",
        "<table><thead><tr><th>Specification</th><th>Detail</th></tr></thead><tbody>",
        f"<tr><td>SKU / MPN</td><td><strong>{html_esc(sku)}</strong></td></tr>",
        "<tr><td>Timber Species</td><td>Solid Indonesian Suar Wood / Monkey Pod / Rain Tree (<em>Samanea saman</em>)</td></tr>",
        "<tr><td>Construction</td><td>Single-Piece Solid Live Edge Slab (Non-Jointed)</td></tr>",
        f"<tr><td>Dimensions (Metric)</td><td>{html_esc(metric_dim)}</td></tr>",
        f"<tr><td>Dimensions (Imperial)</td><td>{html_esc(imperial_dim)}</td></tr>",
        f"<tr><td>Net Weight (Kiln-Dried)</td><td>~{weight_kg} kg</td></tr>",
        f"<tr><td>Seating Capacity</td><td>{html_esc(str(seating))}</td></tr>",
        "<tr><td>Moisture Content</td><td>Kiln-Dried 10% to 12% MC (Pin Moisture Meter Verified)</td></tr>",
        f"<tr><td>Surface Finish</td><td>{html_esc(finishing)}</td></tr>",
        f"<tr><td>Color &amp; Grain Tone</td><td>{html_esc(color)}</td></tr>",
        f"<tr><td>Base Configuration</td><td>{html_esc(table_base)}</td></tr>",
        "<tr><td>Timber Legality</td><td>SVLK / V-Legal Certified Indonesian Legal Wood</td></tr>",
        "<tr><td>Origin &amp; Export Port</td><td>Jepara, Central Java, Indonesia (FOB Semarang / Surabaya)</td></tr>",
        "</tbody></table>",
        render_fig(4, with_h2=True),
        render_fig(5, with_h2=True),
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

    meta_desc = f"{final_title} - Kiln-dried Indonesian Suar wood slab ({metric_dim}) by Sultan Furniture Jepara. SVLK V-Legal & ISPM-15 export."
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
