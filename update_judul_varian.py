import csv
import json
import os
import re

# Daftar variasi keyword judul utama (bisa ditambah atau diubah sesuka Anda)
TITLE_VARIANTS = [
    "Suar Slab Furniture Supplier",
    "Suar Wood Slab Supplier",
    "Wooden Suar Slab Supplier",
    "Solid Wood Suar Slab Supplier",
    "Live Edge Suar Slab Supplier",
    "Rain Tree Slab Furniture Supplier",
    "Suar Wood Table Slab Supplier",
    "Natural Edge Suar Slab Supplier",
    "Wholesale Suar Slab Supplier",
    "Indonesian Suar Slab Supplier",
]


def update_image_titles_in_html(html_content, base_title, num_code):
    """Mengubah atribut title='...' pada tag <img> menjadi:

    title='Suar Slab Furniture Supplier - 41a', 41b, 41c, dst.
    """
    if not html_content:
        return html_content

    counter = 0

    def replacer(match):
        nonlocal counter
        tag = match.group(0)
        # Konversi angka 0 -> 'a', 1 -> 'b', 2 -> 'c', dst.
        suffix = chr(97 + (counter % 26))
        if counter >= 26:
            suffix = f"{chr(97 + (counter // 26) - 1)}{chr(97 + (counter % 26))}"

        new_img_title = f"{base_title} - {num_code}{suffix}"
        counter += 1

        # Jika tag <img> sudah punya atribut title, ganti isinya
        if re.search(r'title="[^"]*"', tag):
            return re.sub(r'title="[^"]*"', f'title="{new_img_title}"', tag)
        elif re.search(r"title='[^']*'", tag):
            return re.sub(r"title='[^']*'", f'title="{new_img_title}"', tag)
        else:
            # Jika belum punya title, tambahkan sebelum '/>' atau '>'
            if tag.endswith("/>"):
                return tag[:-2] + f' title="{new_img_title}" />'
            return tag[:-1] + f' title="{new_img_title}">'

    return re.sub(r"<img\b[^>]*>", replacer, html_content, flags=re.IGNORECASE)


def process_products_json(filepath="products_plan_ai.json"):
    if not os.path.exists(filepath):
        print(f"[SKIP] {filepath} tidak ditemukan.")
        return

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Antisipasi jika struktur JSON berupa list atau dict
    items = (
        data
        if isinstance(data, list)
        else data.get("products", data.get("items", []))
    )

    # Mulai penomoran dari 41 (ubah sesuai kebutuhan Anda)
    start_num = 41

    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            continue

        num_code = start_num + idx
        variant_prefix = TITLE_VARIANTS[idx % len(TITLE_VARIANTS)]
        new_title = f"{variant_prefix} {num_code}"

        # 1. Update judul postingan
        if "title" in item:
            item["title"] = new_title
        if "post_title" in item:
            item["post_title"] = new_title

        # 2. Update title gambar di dalam HTML konten/body (41a, 41b, 41c...)
        for key in ["content", "html", "body", "description_html"]:
            if key in item and isinstance(item[key], str):
                item[key] = update_image_titles_in_html(
                    item[key], variant_prefix, num_code
                )

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(
        f"[OK] {filepath} berhasil diperbarui ({len(items)} item, mulai dari"
        f" nomor {start_num})."
    )


def process_katalog_csv(filepath="katalog_ai.csv"):
    if not os.path.exists(filepath):
        print(f"[SKIP] {filepath} tidak ditemukan.")
        return

    with open(filepath, "r", encoding="utf-8-sig", newline="") as f:
        reader = list(csv.DictReader(f))
        if not reader:
            return
        fieldnames = list(reader[0].keys())

    # Cari nama kolom judul di CSV (biasanya 'title', 'judul', atau 'name')
    title_col = next(
        (c for c in fieldnames if c.lower() in ["title", "judul", "name"]), None
    )
    if not title_col:
        print(
            f"[SKIP] Kolom judul tidak ditemukan di {filepath}. Kolom tersedia:"
            f" {fieldnames}"
        )
        return

    start_num = 41
    for idx, row in enumerate(reader):
        num_code = start_num + idx
        variant_prefix = TITLE_VARIANTS[idx % len(TITLE_VARIANTS)]
        row[title_col] = f"{variant_prefix} {num_code}"

    with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(reader)

    print(f"[OK] {filepath} berhasil diperbarui ({len(reader)} baris).")


if __name__ == "__main__":
    # Pastikan Anda sudah backup folder sebelum menjalankan script ini!
    process_products_json("products_plan_ai.json")
    process_katalog_csv("katalog_ai.csv")
    print("\nSelesai! Lanjutkan dengan update feed XML dan push ke GitHub.")