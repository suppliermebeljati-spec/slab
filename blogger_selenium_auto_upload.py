# -*- coding: utf-8 -*-
"""
BLOGGER SELENIUM AUTO UPLOADER v3.0 — SUAR SLAB FURNITURE SUPPLIER (GITHUB-FIRST EDITORIAL SEO)
- 100% mengikuti data products_plan_ai.json dari GitHub (title, seo_slug, description, labels, body_html).
- Otomatis menyuntikkan 6 URL gambar `blogger.googleusercontent.com` asli ke dalam `body_html` editorial
  (gambar tersebar di bawah H2 + figcaption + alt unik, bukan lagi grid .sf-slab-row).
- Label dinamis sesuai kategori AI ("Dining Tables", "Raw Slabs", "Bookmatched Slabs", dll.) + "Suar Slab".
- Mode Chrome Headless penuh + ringan + auto-restart jika koneksi WebDriver terputus.
"""

import argparse
import datetime
import html as html_lib
import json
import os
from pathlib import Path
import random
import re
import shutil
import time

from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    WebDriverException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

import full_auto_blogger as fab

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_USER_DATA_DIR = str(BASE_DIR / "chrome_bot_profile_suarslab")
DEFAULT_CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
MANIFEST_FILE = BASE_DIR / "posted_manifest.json"
SITE_BASE_URL = "https://suarslab.furnituresultan.com"

TARGET_LOCATIONS = [
    "Jepara, Central Java, Indonesia",
    "Semarang, Central Java, Indonesia",
    "Menteng, Jakarta Pusat",
    "Pondok Indah, Jakarta Selatan",
    "Pantai Indah Kapuk, Jakarta Utara",
    "BSD City, Tangerang",
    "Dago Pakar, Bandung",
    "Seminyak, Bali",
    "Uluwatu, Bali",
    "Canggu, Bali",
    "Ubud, Bali",
    "CitraLand, Surabaya",
]


def seed_bot_profile_if_needed(target_user_data_dir: str, seed_profile_dir: str, profile_name: str = "Default") -> None:
    target_root = Path(target_user_data_dir)
    target_profile = target_root / profile_name
    if (target_profile / "Preferences").exists():
        return
    if not seed_profile_dir:
        return
    src = Path(seed_profile_dir)
    if not src.exists():
        return
    target_profile.mkdir(parents=True, exist_ok=True)
    for item_name in ("Preferences", "Secure Preferences", "Cookies", "Network", "Login Data", "Web Data", "Local Storage"):
        s = src / item_name
        d = target_profile / item_name
        if s.exists() and not d.exists():
            try:
                if s.is_dir():
                    shutil.copytree(s, d, dirs_exist_ok=True)
                else:
                    shutil.copy2(s, d)
            except Exception:
                pass


def build_chrome_driver(
    user_data_dir: str,
    profile_dir: str = "Default",
    debugger_address: str = "",
    headless: bool = True,
    seed_profile: str = "",
) -> webdriver.Chrome:
    opts = Options()
    if debugger_address:
        opts.add_experimental_option("debuggerAddress", debugger_address)
        return webdriver.Chrome(options=opts)

    if os.path.exists(DEFAULT_CHROME_EXE):
        opts.binary_location = DEFAULT_CHROME_EXE

    seed_bot_profile_if_needed(user_data_dir, seed_profile, profile_name=profile_dir)
    Path(user_data_dir).mkdir(parents=True, exist_ok=True)

    opts.page_load_strategy = "eager"
    opts.add_argument(f"--user-data-dir={user_data_dir}")
    opts.add_argument(f"--profile-directory={profile_dir}")
    opts.add_argument("--no-first-run")
    opts.add_argument("--no-default-browser-check")
    opts.add_argument("--window-size=1280,1000")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--disable-extensions")
    opts.add_argument("--disable-background-networking")
    opts.add_argument("--disable-background-timer-throttling")
    opts.add_argument("--disable-backgrounding-occluded-windows")
    opts.add_argument("--disable-renderer-backgrounding")
    opts.add_argument("--disable-sync")
    opts.add_argument("--mute-audio")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    if headless:
        opts.add_argument("--headless=new")

    try:
        return webdriver.Chrome(options=opts)
    except WebDriverException as exc:
        raise RuntimeError(
            f"Gagal membuka Chrome Profile di '{user_data_dir}'. "
            "Pastikan tidak ada Chrome lain yang mengunci folder profil yang sama. "
            f"Detail: {exc}"
        ) from exc


def safe_click(driver: webdriver.Chrome, elem) -> None:
    try:
        elem.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", elem)


def find_first_visible(driver: webdriver.Chrome, locators: list[tuple[str, str]], timeout: float = 12.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        for by, sel in locators:
            try:
                for el in driver.find_elements(by, sel):
                    if el.is_displayed():
                        return el
            except Exception:
                pass
        time.sleep(0.25)
    return None


def wait_for_blogger_saved(driver: webdriver.Chrome, min_wait: float = 2.0, max_wait: float = 6.0) -> None:
    time.sleep(min_wait)
    deadline = time.time() + max(0.5, max_wait - min_wait)
    while time.time() < deadline:
        try:
            saved = driver.execute_script(
                "return Boolean(document.querySelector('[aria-label*="Disimpan"], [aria-label*="Saved"], [data-tooltip*="Disimpan"], [data-tooltip*="Saved"]'));"
            )
            if saved:
                return
        except Exception:
            pass
        time.sleep(0.4)


def click_new_post(driver: webdriver.Chrome, blog_id: str) -> None:
    posts_url = f"https://www.blogger.com/blog/posts/{blog_id}"
    driver.get(posts_url)
    time.sleep(2.0)

    if "accounts.google.com" in (driver.current_url or "") or "blogger.com/about" in (driver.current_url or ""):
        raise RuntimeError(
            f"Sesi login Google Blogger belum aktif di '{DEFAULT_USER_DATA_DIR}'. "
            "Jalankan sekali dengan --show-browser untuk login."
        )

    new_post_btn = find_first_visible(
        driver,
        [
            (By.XPATH, "//span[contains(., 'Postingan Baru') or contains(., 'New Post')]/ancestor::div[@role='button'][1]"),
            (By.XPATH, "//div[@role='button' and (@aria-label='Postingan Baru' or @aria-label='New Post')]"),
            (By.CSS_SELECTOR, "div[role='button'][aria-label*='Post'], div[role='button'][aria-label*='Postingan']"),
        ],
        timeout=18,
    )
    if new_post_btn is None:
        raise RuntimeError("Tombol 'Postingan Baru / New Post' tidak ditemukan di dashboard Blogger.")
    safe_click(driver, new_post_btn)
    WebDriverWait(driver, 25).until(lambda d: "/blog/post/edit/" in (d.current_url or ""))
    time.sleep(1.5)


def ensure_compose_view(driver: webdriver.Chrome) -> None:
    if not driver.execute_script('return Boolean(document.querySelector(".CodeMirror"));'):
        return
    mode_btn = find_first_visible(
        driver,
        [(By.CSS_SELECTOR, "div[role='button'][aria-label*='HTML'], div[role='button'][aria-label*='Tampilan']")],
        timeout=6,
    )
    if mode_btn is not None:
        safe_click(driver, mode_btn)
        time.sleep(0.5)
        compose_opt = find_first_visible(
            driver,
            [(By.XPATH, "//*[contains(text(),'Tampilan Menulis') or contains(text(),'Compose view')]")],
            timeout=4,
        )
        if compose_opt is not None:
            safe_click(driver, compose_opt)
            time.sleep(0.8)


def handle_all_layout_dialogs(
    driver: webdriver.Chrome,
    size_value: str = "original",
    align_value: str = "center",
    max_popups: int = 12,
    wait_first: float = 2.5,
) -> int:
    closed = 0
    first_deadline = time.time() + wait_first

    while closed < max_popups:
        visible_ok = None
        poll_end = first_deadline if closed == 0 else (time.time() + 0.8)
        while time.time() < poll_end:
            ok_btns = driver.find_elements(
                By.CSS_SELECTOR,
                "div[role='dialog'] div.XfpsVe div[role='button'][data-id='EBS5u'], "
                "div[role='dialog'] div[role='button'][data-id='EBS5u']",
            )
            for btn in ok_btns:
                try:
                    if btn.is_displayed() and btn.get_attribute("aria-disabled") != "true":
                        visible_ok = btn
                        break
                except Exception:
                    pass
            if visible_ok is not None:
                break
            time.sleep(0.15)

        if visible_ok is None:
            break

        clicked = driver.execute_script(
            """
            const btn = arguments[0];
            const dialog = btn.closest("div[role='dialog']");
            if (dialog) {
                const sizeEl = dialog.querySelector("div[jsname='evgKyf'] div[role='radio'][data-value='" + arguments[1] + "']");
                if (sizeEl) sizeEl.click();
                const alignEl = dialog.querySelector("div[jsname='P70Knb'] div[role='radio'][data-value='" + arguments[2] + "']");
                if (alignEl) alignEl.click();
            }
            btn.click();
            return true;
            """,
            visible_ok,
            size_value,
            align_value,
        )
        if not clicked:
            break
        closed += 1
        print(f"      [SELENIUM] Popup tata letak #{closed}: klik '{size_value}' + 'Oke'.")
        time.sleep(0.3)

    return closed


def _finish_upload_select_and_oke(driver: webdriver.Chrome, switched_iframe: bool, timeout: int = 45) -> None:
    xp = (
        "//div[@role='button' and (normalize-space()='Pilih' or normalize-space()='Select')] | "
        "//button[normalize-space()='Pilih' or normalize-space()='Select'] | "
        "//span[normalize-space()='Pilih' or normalize-space()='Select']/ancestor::div[@role='button'][1]"
    )
    wait_end = time.time() + timeout
    clicked_select = False

    while time.time() < wait_end:
        try:
            for btn in driver.find_elements(By.XPATH, xp):
                if btn.is_displayed() and btn.get_attribute("aria-disabled") != "true":
                    safe_click(driver, btn)
                    clicked_select = True
                    break
        except Exception:
            pass

        if clicked_select:
            time.sleep(0.4)
            break

        try:
            driver.switch_to.default_content()
            if driver.find_elements(By.CSS_SELECTOR, "div[role='dialog'] div[data-id='EBS5u']"):
                break
            for btn in driver.find_elements(By.XPATH, xp):
                if btn.is_displayed() and btn.get_attribute("aria-disabled") != "true":
                    safe_click(driver, btn)
                    clicked_select = True
                    break
            if clicked_select:
                time.sleep(0.4)
                break
            if switched_iframe:
                for fr in reversed(driver.find_elements(By.TAG_NAME, "iframe")):
                    if fr.is_displayed():
                        driver.switch_to.frame(fr)
                        if driver.find_elements(By.CSS_SELECTOR, "input[type='file']"):
                            break
                        driver.switch_to.default_content()
        except Exception:
            pass

        time.sleep(0.25)

    driver.switch_to.default_content()
    handle_all_layout_dialogs(driver, size_value="original", align_value="center", max_popups=12, wait_first=2.5)


def upload_images_batch_in_blogger_editor(driver: webdriver.Chrome, image_paths: list[Path], timeout: int = 60) -> None:
    if not image_paths:
        return
    abs_paths = [str(p.resolve()) for p in image_paths]

    insert_img_btn = find_first_visible(
        driver,
        [
            (By.XPATH, "//div[@role='button' and (contains(@aria-label,'Sisipkan gambar') or contains(@aria-label,'Insert image'))]"),
            (By.XPATH, "//button[contains(@aria-label,'Sisipkan gambar') or contains(@aria-label,'Insert image')]"),
            (By.CSS_SELECTOR, "[data-tooltip*='gambar'], [data-tooltip*='image']"),
        ],
        timeout=12,
    )
    if insert_img_btn is None:
        raise RuntimeError("Tombol 'Sisipkan gambar / Insert image' tidak ditemukan di toolbar Blogger.")
    safe_click(driver, insert_img_btn)
    time.sleep(0.5)

    upload_menu = find_first_visible(
        driver,
        [
            (By.XPATH, "//*[self::span or self::div][contains(text(),'Upload dari komputer') or contains(text(),'Upload from computer')]"),
            (By.XPATH, "//div[@role='menuitem'][contains(.,'komputer') or contains(.,'computer')]"),
        ],
        timeout=10,
    )
    if upload_menu is None:
        raise RuntimeError("Menu 'Upload dari komputer / Upload from computer' tidak muncul.")
    safe_click(driver, upload_menu)
    time.sleep(1.0)

    file_input = None
    switched_iframe = False
    deadline = time.time() + 18
    while time.time() < deadline and file_input is None:
        driver.switch_to.default_content()
        inputs = [el for el in driver.find_elements(By.CSS_SELECTOR, "input[type='file']") if el.is_enabled()]
        if inputs:
            file_input = inputs[0]
            break

        for fr in reversed(driver.find_elements(By.TAG_NAME, "iframe")):
            try:
                if not fr.is_displayed():
                    continue
                driver.switch_to.default_content()
                driver.switch_to.frame(fr)
                sub_inputs = [el for el in driver.find_elements(By.CSS_SELECTOR, "input[type='file']") if el.is_enabled()]
                if sub_inputs:
                    file_input = sub_inputs[0]
                    switched_iframe = True
                    break
            except Exception:
                continue
        if file_input is None:
            time.sleep(0.3)

    if file_input is None:
        driver.switch_to.default_content()
        raise RuntimeError("Elemen <input type='file'> di dialog Upload Blogger tidak ditemukan.")

    print(f"      [SELENIUM BATCH] Mengunggah {len(abs_paths)} foto sekaligus dalam 1x jalan...")
    file_input.send_keys("\n".join(abs_paths))
    _finish_upload_select_and_oke(driver, switched_iframe, timeout=max(timeout, 35 + len(abs_paths) * 8))


def switch_to_html_view_and_extract_urls(driver: webdriver.Chrome) -> list[str]:
    already_html = driver.execute_script("return Boolean(document.querySelector('.CodeMirror'));")
    if not already_html:
        mode_btn = find_first_visible(
            driver,
            [
                (By.XPATH, "//div[@role='button' and (contains(@aria-label,'Tampilan') or contains(@aria-label,'view') or contains(@aria-label,'Compose'))]"),
                (By.CSS_SELECTOR, "div[role='button'][aria-label*='HTML'], div[role='button'][aria-label*='Tampilan']"),
            ],
            timeout=10,
        )
        if mode_btn is not None:
            safe_click(driver, mode_btn)
            time.sleep(0.6)
            html_opt = find_first_visible(
                driver,
                [(By.XPATH, "//*[contains(text(),'Tampilan HTML') or contains(text(),'HTML view')]")],
                timeout=6,
            )
            if html_opt is not None:
                safe_click(driver, html_opt)
                time.sleep(1.2)

    for _ in range(15):
        raw_html = driver.execute_script(
            """
            const cm = document.querySelector('.CodeMirror');
            if (cm && cm.CodeMirror) return cm.CodeMirror.getValue();
            const ta = document.querySelector('textarea[aria-label*="HTML"], textarea.editable');
            if (ta) return ta.value;
            return document.body.innerHTML;
            """
        ) or ""
        urls = fab.extract_blogger_image_urls(raw_html, raise_if_empty=False)
        if urls:
            # Pastikan resolusi gambar selalu /s1600/ atau /w1200/ (hindari /s320/ thumbnail)
            clean_urls = [re.sub(r"/s320/", "/s1600/", u) for u in urls]
            return clean_urls
        time.sleep(0.8)

    raise RuntimeError("URL gambar googleusercontent.com belum ditemukan di Tampilan HTML Blogger.")


def set_html_content_in_editor(driver: webdriver.Chrome, html_str: str) -> None:
    ok = driver.execute_script(
        """
        const html = arguments[0];
        const cm = document.querySelector('.CodeMirror');
        if (cm && cm.CodeMirror) {
            cm.CodeMirror.setValue(html);
            cm.CodeMirror.save();
            return true;
        }
        const ta = document.querySelector('textarea[aria-label*="HTML"], textarea');
        if (ta) {
            ta.focus();
            ta.value = html;
            ta.dispatchEvent(new Event('input', { bubbles: true }));
            ta.dispatchEvent(new Event('change', { bubbles: true }));
            return true;
        }
        return false;
        """,
        html_str,
    )
    if not ok:
        raise RuntimeError("Gagal menyisipkan HTML SEO ke editor Blogger.")
    time.sleep(0.8)


def set_blogger_location(driver: webdriver.Chrome, location_name: str) -> None:
    loc = (location_name or "").strip()
    if not loc:
        return
    try:
        loc_toggle = find_first_visible(
            driver,
            [(By.XPATH, "//*[self::span or self::div][normalize-space()='Lokasi' or normalize-space()='Location']")],
            timeout=4,
        )
        if loc_toggle is None:
            return
        loc_input_locators = [
            (By.XPATH, "//input[contains(@aria-label,'Telusuri') or contains(@aria-label,'Search') or contains(@aria-label,'Lokasi') or contains(@aria-label,'Location')]"),
            (By.XPATH, "//*[self::span or self::div][normalize-space()='Lokasi' or normalize-space()='Location']/following::input[@type='text'][1]"),
        ]
        loc_input = find_first_visible(driver, loc_input_locators, timeout=1.5)
        if loc_input is None:
            safe_click(driver, loc_toggle)
            time.sleep(0.5)
            loc_input = find_first_visible(driver, loc_input_locators, timeout=4)
        if loc_input is None:
            return
        safe_click(driver, loc_input)
        loc_input.send_keys(Keys.CONTROL + "a")
        loc_input.send_keys(loc)
        time.sleep(0.3)
        loc_input.send_keys(Keys.ENTER)
        time.sleep(0.8)
        print(f"      [SELENIUM LOKASI OK] {loc}")
    except Exception:
        pass


def fill_labels_desc_location(driver: webdriver.Chrome, labels: list[str], meta_desc: str = "", location_name: str = "") -> None:
    if labels:
        label_str = ", ".join(labels)
        label_input = find_first_visible(
            driver,
            [
                (By.CSS_SELECTOR, "textarea[aria-label*='Label'], input[aria-label*='Label']"),
                (By.XPATH, "//*[contains(@aria-label,'Pisahkan label') or contains(@aria-label,'Separate labels')]"),
            ],
            timeout=8,
        )
        if label_input is not None:
            safe_click(driver, label_input)
            label_input.send_keys(Keys.CONTROL + "a")
            label_input.send_keys(label_str)
            label_input.send_keys(Keys.ENTER)
            time.sleep(0.4)
            print(f"      [SELENIUM LABEL OK] {label_str}")

    if meta_desc:
        desc_toggle = find_first_visible(
            driver,
            [(By.XPATH, "//*[contains(text(),'Deskripsi Penelusuran') or contains(text(),'Search Description')]")],
            timeout=3,
        )
        if desc_toggle is not None:
            try:
                safe_click(driver, desc_toggle)
                time.sleep(0.4)
                desc_box = find_first_visible(
                    driver,
                    [(By.XPATH, "//textarea[contains(@aria-label,'Deskripsi') or contains(@aria-label,'Search')]")],
                    timeout=3,
                )
                if desc_box is not None:
                    safe_click(driver, desc_box)
                    desc_box.send_keys(Keys.CONTROL + "a")
                    safe_desc = meta_desc if len(meta_desc) <= 150 else meta_desc[:147].rsplit(" ", 1)[0].rstrip(",;:") + "."
                    desc_box.send_keys(safe_desc)
            except Exception:
                pass

    if location_name:
        set_blogger_location(driver, location_name)


def publish_or_save_post(driver: webdriver.Chrome, publish: bool = True) -> None:
    if publish:
        wait_for_blogger_saved(driver, min_wait=2.0, max_wait=6.0)
        pub_btn = find_first_visible(
            driver,
            [
                (By.XPATH, "//span[normalize-space()='Publikasikan' or normalize-space()='Publish']/ancestor::div[@role='button'][1]"),
                (By.XPATH, "//div[@role='button' and (@aria-label='Publikasikan' or @aria-label='Publish')]"),
            ],
            timeout=12,
        )
        if pub_btn is None:
            raise RuntimeError("Tombol 'Publikasikan / Publish' tidak ditemukan.")
        safe_click(driver, pub_btn)
        time.sleep(1.0)

        confirm_btn = find_first_visible(
            driver,
            [
                (By.XPATH, "//span[normalize-space()='Konfirmasi' or normalize-space()='Confirm']/ancestor::div[@role='button'][1]"),
                (By.XPATH, "//button[normalize-space()='Konfirmasi' or normalize-space()='Confirm']"),
            ],
            timeout=8,
        )
        if confirm_btn is not None:
            safe_click(driver, confirm_btn)
        time.sleep(3.0)
    else:
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.CONTROL + "s")
        time.sleep(2.5)


def update_published_post_title(driver: webdriver.Chrome, edit_url: str, full_title: str) -> None:
    if not edit_url or "/blog/post/edit/" not in edit_url or not full_title:
        return
    try:
        driver.get(edit_url)
        time.sleep(2.0)
        title_el = find_first_visible(
            driver,
            [
                (By.CSS_SELECTOR, "input[aria-label='Judul'], input[aria-label='Title']"),
                (By.XPATH, "//input[contains(@aria-label,'Judul') or contains(@aria-label,'Title')]"),
            ],
            timeout=10,
        )
        if title_el is None:
            return
        safe_click(driver, title_el)
        title_el.send_keys(Keys.CONTROL + "a")
        title_el.send_keys(Keys.BACKSPACE)
        title_el.send_keys(full_title)
        title_el.send_keys(Keys.TAB)
        time.sleep(1.0)

        upd_btn = find_first_visible(
            driver,
            [
                (By.XPATH, "//span[normalize-space()='Perbarui' or normalize-space()='Update']/ancestor::div[@role='button'][1]"),
                (By.XPATH, "//div[@role='button' and (@aria-label='Perbarui' or @aria-label='Update')]"),
            ],
            timeout=8,
        )
        if upd_btn is not None:
            safe_click(driver, upd_btn)
            time.sleep(2.5)
            print(f"      [UPDATE JUDUL OK] {full_title}")
    except Exception as exc:
        print(f"      [UPDATE JUDUL WARN] {exc}")


def get_latest_published_post_url(driver: webdriver.Chrome, blog_id: str, post_id: str = "") -> str:
    try:
        driver.get(f"https://www.blogger.com/blog/posts/{blog_id}")
        time.sleep(2.0)
        link = driver.execute_script(
            """
            const pid = arguments[0];
            const anchors = Array.from(document.querySelectorAll('a[href*=".html"]'));
            if (pid) {
                const row = document.querySelector(`[data-post-id="${pid}"]`) || document.querySelector(`a[href*="${pid}"]`)?.closest('[role="listitem"], div');
                if (row) {
                    const a = row.querySelector('a[href*=".html"]');
                    if (a) return a.href;
                }
            }
            return anchors.length ? anchors[0].href : '';
            """,
            post_id,
        )
        return str(link or "").strip()
    except Exception:
        return ""


def update_manifest_from_posted_log(log_data: dict) -> None:
    names: set[str] = set()
    for entry in log_data.get("posted", []):
        for key in ("original_images", "source_images", "moved_images"):
            for v in entry.get(key) or []:
                n = Path(str(v)).name.strip().lower()
                if n:
                    names.add(n)
    MANIFEST_FILE.write_text(
        json.dumps(
            {
                "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
                "posted_images": sorted(names),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def render_v3_editorial_html(item: dict, image_urls: list[str], live_url: str, fallback_builder) -> tuple[str, list[str], dict]:
    """
    Jika `products_plan_ai.json` sudah memakai format v3.0 (`body_html` tersedia),
    ganti placeholder nama file lokal di `body_html` dengan URL asli `blogger.googleusercontent.com`
    dan arahkan `offers.url` ke `live_url` spesifik produk.
    """
    raw_body = str(item.get("body_html") or "").strip()
    orig_files = [str(x).strip() for x in (item.get("image_files") or []) if str(x).strip()]
    title = fab.clean(item.get("title")) or "Single-Piece Live Edge Indonesian Suar Wood Slab"
    sku = fab.clean(item.get("sku")) or "SF-SLAB-999"
    slug = fab.slugify(fab.clean(item.get("seo_slug")) or title, limit=65)
    meta_desc = fab.clean(item.get("description"))

    raw_labels = [fab.clean(x) for x in (item.get("labels") or []) if fab.clean(x)]
    if not raw_labels:
        raw_labels = [fab.clean(item.get("category")) or "Raw Slabs"]
    if not any(x.lower() == "suar slab" for x in raw_labels):
        raw_labels.append("Suar Slab")

    if raw_body and orig_files:
        rendered = raw_body
        for idx, fname in enumerate(orig_files):
            target_url = image_urls[idx] if idx < len(image_urls) else image_urls[-1]
            escaped_fname = html_lib.escape(fname)
            rendered = rendered.replace(f'href="{escaped_fname}"', f'href="{target_url}"')
            rendered = rendered.replace(f'src="{escaped_fname}"', f'src="{target_url}"')
            rendered = rendered.replace(f'"{fname}"', f'"{target_url}"')

        # Pastikan URL penawaran JSON-LD mengarah tepat ke URL postingan ini
        rendered = re.sub(
            r'("offers"\s*:\s*\{[^}]*?"url"\s*:\s*)"[^"]*"',
            rf'\1"{live_url}"',
            rendered,
            count=1,
            flags=re.S,
        )
        meta_bundle = {
            "title": title,
            "sku": sku,
            "slug": slug,
            "labels": raw_labels,
            "meta_description": meta_desc,
            "warnings": [],
        }
        return rendered, [], meta_bundle

    # Fallback jika item JSON lama belum punya body_html v3
    html_str, warns, meta_bundle = fallback_builder()
    meta_bundle["labels"] = raw_labels
    return html_str, warns, meta_bundle



def render_v4_google_shopping_html(item: dict, image_urls: list[str], live_url: str, fallback_builder) -> tuple[str, list[str], dict]:
    import html as _html
    raw_body = str(item.get("body_html") or "").strip()
    orig_files = [str(x).strip() for x in (item.get("image_files") or []) if str(x).strip()]
    title = fab.clean(item.get("title")) or "Single-Piece Live Edge Indonesian Suar Wood Slab"
    sku = fab.clean(item.get("sku")) or "SF-SLAB-999"
    slug = fab.slugify(fab.clean(item.get("seo_slug")) or title, limit=65)
    meta_desc = fab.clean(item.get("description"))

    raw_labels = [fab.clean(x) for x in (item.get("labels") or []) if fab.clean(x)]
    if not raw_labels:
        raw_labels = [fab.clean(item.get("category")) or "Raw Slabs"]
    if not any(x.lower() == "suar slab" for x in raw_labels):
        raw_labels.append("Suar Slab")

    hd_urls = [re.sub(r"/s320/", "/s1600/", u) for u in image_urls if "/s320/" not in u] or [
        re.sub(r"/s320/", "/s1600/", u) for u in image_urls
    ]

    if raw_body and orig_files and hd_urls:
        rendered = raw_body
        for idx, fname in enumerate(orig_files):
            target_url = hd_urls[idx] if idx < len(hd_urls) else hd_urls[-1]
            esc_fn = _html.escape(fname)
            rendered = rendered.replace(f'href="{esc_fn}"', f'href="{target_url}"')
            rendered = rendered.replace(f'src="{esc_fn}"', f'src="{target_url}"')
            rendered = rendered.replace(f'"{fname}"', f'"{target_url}"')

        rendered = re.sub(
            r'("@id"\s*:\s*)"[^"]*#product"',
            rf'\1"{live_url}#product"',
            rendered,
            count=1,
        )
        rendered = re.sub(
            r'("offers"\s*:\s*\{[^}]*?"url"\s*:\s*)"[^"]*"',
            rf'\1"{live_url}"',
            rendered,
            count=1,
            flags=re.S,
        )
        meta_bundle = {
            "title": title,
            "sku": sku,
            "slug": slug,
            "labels": raw_labels,
            "meta_description": meta_desc,
            "warnings": [],
        }
        return rendered, [], meta_bundle

    html_str, warns, meta_bundle = fallback_builder()
    meta_bundle["labels"] = raw_labels
    return html_str, warns, meta_bundle


def main() -> None:
    if hasattr(fab, "load_dotenv"):
        fab.load_dotenv()
    elif hasattr(fab, "load_dotenv_file"):
        fab.load_dotenv_file()

    parser = argparse.ArgumentParser(
        description="Blogger Selenium Auto Uploader v3.0 — Suar Slab Furniture Supplier"
    )
    parser.add_argument("--plan", default="products_plan_ai.json")
    parser.add_argument("--image", default="")
    parser.add_argument("--profile", default="suarslab")
    parser.add_argument("--blog-id", default="")
    parser.add_argument("--chrome-user-data", default=DEFAULT_USER_DATA_DIR)
    parser.add_argument("--chrome-profile", default="Default")
    parser.add_argument("--seed-profile", default="")
    parser.add_argument("--slug", default="")
    parser.add_argument("--location", default="")
    parser.add_argument("--debugger-address", default="")
    parser.add_argument("--images-dir", default=str(fab.DEFAULT_IMAGES_DIR))
    parser.add_argument("--posted-images-dir", default=str(fab.DEFAULT_POSTED_IMAGES_DIR))
    parser.add_argument("--limit", type=int, default=1)
    parser.add_argument("--group-size", type=int, default=6)
    parser.add_argument("--draft-only", action="store_true")
    parser.add_argument("--monitor", default="left")
    parser.add_argument("--headless", action="store_true", help="Default sudah headless penuh")
    parser.add_argument("--show-browser", action="store_true", help="Tampilkan jendela Chrome (mis. saat login pertama)")
    args, _ = parser.parse_known_args()

    use_headless = not args.show_browser

    blog_id = fab.sanitize_env_value(args.blog_id or os.getenv("BLOG_ID") or "")
    if not blog_id:
        raise ValueError("BLOG_ID belum diatur di .env!")

    plan_path = Path(args.plan)
    if not plan_path.is_absolute():
        plan_path = BASE_DIR / plan_path
    if not plan_path.exists():
        raise FileNotFoundError(f"File plan GitHub tidak ditemukan: {plan_path}")

    raw_plan = json.loads(plan_path.read_text(encoding="utf-8"))
    items = raw_plan.get("items", raw_plan) if isinstance(raw_plan, dict) else raw_plan
    if not isinstance(items, list) or not items:
        print("[INFO] Tidak ada item di products_plan_ai.json.")
        return

    seller = fab.load_seller_profile(args.profile)
    log_data = fab.load_posted_log()
    url_map = fab.load_url_map()
    done_image_names = fab.extract_used_image_names(log_data)
    images_dir = Path(args.images_dir)
    posted_images_dir = Path(args.posted_images_dir)
    drafts_dir = fab.DEFAULT_DRAFTS_DIR
    drafts_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(random.SystemRandom().getrandbits(64))

    def find_matching_local_files(item_dict: dict, max_files: int = 6) -> list[Path]:
        found: list[Path] = []
        seen: set[Path] = set()
        candidates: list[str] = [str(x).strip() for x in (item_dict.get("image_files") or []) if str(x).strip()]
        slug_val = fab.slugify(fab.clean(item_dict.get("seo_slug")) or fab.clean(item_dict.get("title")), limit=60)
        if slug_val:
            for ext in (".webp", ".jpg", ".jpeg", ".png", ".gif"):
                candidates.append(f"{slug_val}{ext}")
                for n in range(1, max_files + 1):
                    candidates.append(f"{slug_val}-{n}{ext}")
        for cand in candidates:
            fp = images_dir / cand
            if fp.exists() and fp.is_file():
                res = fp.resolve()
                if res not in seen:
                    seen.add(res)
                    found.append(fp)
                    if len(found) >= max_files:
                        break
        return found

    queue: list[tuple[dict, list[Path]]] = []
    max_per_post = max(1, args.group_size)
    if args.image.strip():
        target_path = Path(args.image.strip())
        if not target_path.exists():
            target_path = images_dir / args.image.strip()
        if not target_path.exists():
            raise FileNotFoundError(f"Gambar '{args.image}' tidak ditemukan di {images_dir}.")
        matched = next(
            (dict(it) for it in items if target_path.name.lower() in [str(x).strip().lower() for x in (it.get("image_files") or [])]),
            {"title": target_path.stem.replace("-", " ").title(), "seo_slug": target_path.stem, "image_files": [target_path.name]},
        )
        queue.append((matched, [target_path]))
    else:
        for item in items:
            img_paths = find_matching_local_files(item, max_files=max_per_post)
            if not img_paths:
                continue
            orig_names = [str(x).strip().lower() for x in (item.get("image_files") or [])]
            if any(p.name.lower() in done_image_names for p in img_paths) or any(n in done_image_names for n in orig_names):
                continue
            queue.append((dict(item), img_paths))
            if len(queue) >= max(1, args.limit):
                break

    if not queue:
        print("[SELESAI] Tidak ada foto baru yang siap diposting.")
        return

    mode_label = "HEADLESS PENUH + RINGAN" if use_headless else "TAMPIL + RINGAN"
    print(f"[SELENIUM v3] Membuka Chrome ({args.chrome_profile}) [{mode_label} | BATCH {max_per_post} FOTO] ({len(queue)} post)...")

    def make_driver() -> webdriver.Chrome:
        return build_chrome_driver(
            user_data_dir=args.chrome_user_data,
            profile_dir=args.chrome_profile,
            debugger_address=args.debugger_address,
            headless=use_headless,
            seed_profile=args.seed_profile,
        )

    driver = make_driver()
    try:
        for idx, (item, orig_img_paths) in enumerate(queue, start=1):
            title = fab.clean(item.get("title"))
            github_slug = fab.slugify(fab.clean(item.get("seo_slug")) or re.sub(r"^jual\s+", "", title, flags=re.I), limit=65)
            custom_slug = fab.slugify(args.slug.strip(), limit=65) if args.slug.strip() else github_slug

            orig_names = [p.name for p in orig_img_paths]
            renamed_paths = [
                fab.rename_image_for_seo(p, seo_slug=custom_slug or "suar-slab", index=i)
                for i, p in enumerate(orig_img_paths)
            ]

            print(f"\n[{idx}/{len(queue)}] Memproses: {title} ({len(renamed_paths)} foto)")
            print(f"      [TARGET SLUG GITHUB] {custom_slug}.html")

            for _try in range(2):
                try:
                    click_new_post(driver, blog_id)

                    slug_seed_title = custom_slug.replace("-", " ") if not args.draft_only else title
                    early_title_el = find_first_visible(
                        driver,
                        [
                            (By.CSS_SELECTOR, "input[aria-label='Judul'], input[aria-label='Title']"),
                            (By.XPATH, "//input[contains(@aria-label,'Judul') or contains(@aria-label,'Title')]"),
                        ],
                        timeout=12,
                    )
                    if early_title_el is None:
                        raise RuntimeError("Kolom Judul artikel Blogger tidak ditemukan.")
                    safe_click(driver, early_title_el)
                    early_title_el.send_keys(Keys.CONTROL + "a")
                    early_title_el.send_keys(slug_seed_title)
                    early_title_el.send_keys(Keys.TAB)
                    wait_for_blogger_saved(driver, min_wait=2.0, max_wait=5.0)

                    ensure_compose_view(driver)
                    upload_images_batch_in_blogger_editor(driver, renamed_paths)
                    image_urls = switch_to_html_view_and_extract_urls(driver)
                    print(f"      [URL BLOGGER OK] {len(image_urls)} URL HD diekstrak.")

                    used_skus_set = {fab.clean(e.get("sku")).upper() for e in log_data.get("posted", []) if fab.clean(e.get("sku"))}
                    cur_sku = fab.clean(item.get("sku"))
                    if not cur_sku or cur_sku.upper() in used_skus_set or cur_sku.isdigit():
                        item["sku"] = fab.generate_unique_random_sku(used_skus_set, prefix=fab.clean(seller.get("sku_brand")) or "SF-SLAB")

                    _now_dt = datetime.datetime.now()
                    _site_base = (fab.clean(seller.get("website")) or SITE_BASE_URL).rstrip("/")
                    expected_live_url = f"{_site_base}/{_now_dt.year}/{_now_dt.month:02d}/{custom_slug}.html"
                    item["live_url"] = expected_live_url

                    posted_entries = log_data.get("posted", [])
                    used_titles_set = {fab.clean(e.get("title")) for e in posted_entries if fab.clean(e.get("title"))}

                    html_str, html_warns, meta_bundle = render_v3_editorial_html(
                        item=item,
                        image_urls=image_urls,
                        live_url=expected_live_url,
                        fallback_builder=lambda: fab.build_product_html(
                            item, seller, image_urls, rng, posted_items=posted_entries, used_titles=used_titles_set
                        ),
                    )
                    meta_bundle["warnings"] = html_warns
                    meta_bundle["slug"] = custom_slug
                    post_labels = meta_bundle.get("labels") or ["Raw Slabs", "Suar Slab"]
                    print(f"      [LABEL DINAMIS] {', '.join(post_labels)}")

                    html_path, _ = fab.save_draft_files(drafts_dir, html_str, meta_bundle)
                    set_html_content_in_editor(driver, html_str)

                    picked_location = args.location.strip() if args.location.strip() else rng.choice(TARGET_LOCATIONS)
                    fill_labels_desc_location(
                        driver,
                        labels=post_labels,
                        meta_desc=meta_bundle.get("meta_description", ""),
                        location_name=picked_location,
                    )

                    post_edit_url = driver.current_url or ""
                    publish_or_save_post(driver, publish=not args.draft_only)
                    live_post_url = ""
                    if not args.draft_only:
                        update_published_post_title(driver, post_edit_url, meta_bundle["title"])
                        post_id = post_edit_url.rstrip("/").split("/")[-1].split("?")[0] if "/blog/post/edit/" in post_edit_url else ""
                        live_post_url = get_latest_published_post_url(driver, blog_id, post_id=post_id)
                        print(f"      [URL TAYANG FINAL] {live_post_url or expected_live_url}")

                    for idx_rp, rp in enumerate(renamed_paths):
                        url_map[rp.name] = image_urls[idx_rp] if idx_rp < len(image_urls) else image_urls[0]
                    fab.save_url_map(url_map)
                    moved_paths = fab.move_posted_images(renamed_paths, posted_images_dir)

                    record = {
                        "title": meta_bundle["title"],
                        "sku": meta_bundle["sku"],
                        "slug": meta_bundle["slug"],
                        "live_url": live_post_url or expected_live_url,
                        "location": picked_location,
                        "labels": list(post_labels),
                        "original_images": orig_names,
                        "source_images": [rp.name for rp in renamed_paths],
                        "moved_images": moved_paths,
                        "images": image_urls,
                        "html_file": str(html_path),
                        "is_draft": bool(args.draft_only),
                        "method": "selenium_suarslab_v3_editorial",
                        "posted_at": datetime.datetime.now().isoformat(timespec="seconds"),
                    }
                    log_data["posted"].append(record)
                    fab.save_posted_log(log_data)
                    update_manifest_from_posted_log(log_data)
                    try:
                        import generate_merchant_feed as _gmf
                        _gmf.generate_feed()
                    except Exception:
                        pass
                    fab.append_text_log(
                        f"SELENIUM_{'DRAFT' if args.draft_only else 'PUBLISHED'} | "
                        f"Title={meta_bundle['title']} | Slug={custom_slug} | Labels={','.join(post_labels)}"
                    )
                    print(f"      [BERHASIL] '{meta_bundle['title']}' selesai!")
                    break
                except WebDriverException as _we:
                    if _try == 1:
                        raise
                    print(f"      [RETRY] Sesi Chrome terputus ({_we}), membuka ulang Chrome...")
                    try:
                        driver.quit()
                    except Exception:
                        pass
                    time.sleep(1.5)
                    driver = make_driver()
    finally:
        try:
            if driver is not None:
                driver.quit()
        except Exception:
            pass


if __name__ == "__main__":
    main()
