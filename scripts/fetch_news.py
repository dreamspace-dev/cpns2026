#!/usr/bin/env python3
"""Ambil kabar CPNS terbaru dari sumber resmi & media arus utama ke data/news.json."""

import email.utils
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

USER_AGENT = "MinaFormasiCPNS-Bot/1.0 (+https://github.com/)"
REQUEST_DELAY_SEC = 1.5
MAX_ITEMS = 20
TIMEOUT_SEC = 15

KEYWORD_RE = re.compile(
    r"\b(cpns|casn|sscasn|seleksi\s+asn|seleksi\s+pns|rekrutmen\s+asn|pendaftaran\s+asn|pns\s+baru)\b",
    re.IGNORECASE,
)

MONTHS_ID = {
    1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
    5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
    9: "September", 10: "Oktober", 11: "November", 12: "Desember",
}

_robots_cache = {}


def can_fetch(url: str) -> bool:
    """Periksa robots.txt domain sebelum melakukan permintaan."""
    parsed = urllib.parse.urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    if base not in _robots_cache:
        rp = urllib.robotparser.RobotFileParser()
        robots_url = f"{base}/robots.txt"
        try:
            req = urllib.request.Request(robots_url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
            rp.parse(raw.splitlines())
        except Exception as exc:
            print(f"[INFO] Gagal membaca {robots_url} ({exc}); lewati demi kehati-hatian.")
            rp = None
        _robots_cache[base] = rp
        time.sleep(REQUEST_DELAY_SEC)

    rp = _robots_cache[base]
    if rp is None:
        return False
    return rp.can_fetch(USER_AGENT, url)


def fetch_url(url: str) -> str:
    """Ambil isi URL jika diizinkan oleh robots.txt."""
    if not can_fetch(url):
        raise PermissionError(f"Diblokir oleh robots.txt: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
        data = resp.read().decode("utf-8", errors="replace")
    time.sleep(REQUEST_DELAY_SEC)
    return data


def clean_text(text: str) -> str:
    """Bersihkan tag HTML dan entitas dari teks."""
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def format_date_id(iso_date: str) -> str:
    """Ubah YYYY-MM-DD menjadi format Indonesia (mis. 25 November 2026)."""
    dt = datetime.strptime(iso_date, "%Y-%m-%d")
    return f"{dt.day} {MONTHS_ID[dt.month]} {dt.year}"


def is_relevant(judul: str, extra: str = "") -> bool:
    """Pastikan berita berkaitan dengan CPNS/CASN/seleksi ASN (word boundary)."""
    return bool(KEYWORD_RE.search(f"{judul} {extra}"))


def summarize(judul: str, sumber: str, terbit: str) -> str:
    """Buat ringkasan faktual 2 kalimat dengan kata-kata sendiri tanpa menyalin isi artikel."""
    tgl = format_date_id(terbit)
    low = judul.lower()

    if re.search(r"\b(hoaks|palsu|waspada)\b", low):
        kalimat1 = f"{sumber} mengingatkan pelamar agar mewaspadai kabar tidak benar terkait rekrutmen CPNS/CASN pada {tgl}."
    elif re.search(r"\b(daftar|pendaftaran|portal|sscasn|dibuka)\b", low):
        kalimat1 = f"{sumber} menerbitkan informasi terkait persiapan dan alur pendaftaran seleksi CASN pada {tgl}."
    elif re.search(r"\b(cat|ujian|seleksi|tahapan|jadwal)\b", low):
        kalimat1 = f"{sumber} menyampaikan pembaruan seputar pelaksanaan dan kesiapan tahapan seleksi CASN pada {tgl}."
    elif re.search(r"\b(formasi|alokasi|kebutuhan|pppk)\b", low):
        kalimat1 = f"{sumber} melaporkan perkembangan mengenai alokasi dan kebijakan formasi CASN pada {tgl}."
    else:
        kalimat1 = f"{sumber} mempublikasikan informasi resmi terkait kepegawaian dan seleksi ASN pada {tgl}."

    kalimat2 = "Periksa rincian dan ketentuan lengkapnya langsung melalui tautan sumber asli."
    return f"{kalimat1} {kalimat2}"


def fetch_bkn() -> list:
    """Ambil berita CPNS/CASN dari WordPress REST API resmi BKN."""
    items = []
    for query in ("CPNS", "CASN"):
        url = f"https://www.bkn.go.id/wp-json/wp/v2/posts?search={urllib.parse.quote(query)}&per_page=15"
        try:
            raw = fetch_url(url)
            posts = json.loads(raw)
        except Exception as exc:
            print(f"[WARN] BKN ({query}) gagal: {exc}")
            continue

        for post in posts:
            judul = clean_text(post.get("title", {}).get("rendered", ""))
            link = (post.get("link") or "").strip()
            date_raw = (post.get("date") or "").strip()
            excerpt = clean_text(post.get("excerpt", {}).get("rendered", ""))

            if not (judul and link and date_raw):
                continue
            try:
                terbit = datetime.strptime(date_raw[:10], "%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                continue

            if not is_relevant(judul, excerpt):
                continue

            items.append({
                "judul": judul,
                "url": link,
                "sumber": "BKN",
                "terbit": terbit,
                "ringkasan": summarize(judul, "BKN", terbit),
            })
    return items


def fetch_tempo_rss() -> list:
    """Ambil berita CPNS dari RSS resmi Tempo.co jika tersedia."""
    items = []
    feeds = [
        "https://rss.tempo.co/nasional",
        "https://rss.tempo.co/bisnis",
    ]
    for feed_url in feeds:
        try:
            raw = fetch_url(feed_url)
            root = ET.fromstring(raw)
        except Exception as exc:
            print(f"[WARN] Tempo RSS ({feed_url}) gagal: {exc}")
            continue

        for entry in root.findall("./channel/item"):
            judul = clean_text(entry.findtext("title") or "")
            link = (entry.findtext("link") or "").strip()
            pub_raw = (entry.findtext("pubDate") or "").strip()
            desc = clean_text(entry.findtext("description") or "")

            if not (judul and link and pub_raw):
                continue
            try:
                dt = email.utils.parsedate_to_datetime(pub_raw)
                terbit = dt.strftime("%Y-%m-%d")
            except Exception:
                continue

            if not is_relevant(judul, desc):
                continue

            items.append({
                "judul": judul,
                "url": link,
                "sumber": "Tempo.co",
                "terbit": terbit,
                "ringkasan": summarize(judul, "Tempo.co", terbit),
            })
    return items


def normalize_url(u: str) -> str:
    parsed = urllib.parse.urlparse(u.strip())
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}".lower()


def validate_and_dedupe(raw_items: list) -> list:
    """Buang item yang tidak lengkap dan hilangkan duplikat."""
    seen_urls = set()
    seen_titles = set()
    clean = []

    for item in raw_items:
        judul = (item.get("judul") or "").strip()
        url = (item.get("url") or "").strip()
        sumber = (item.get("sumber") or "").strip()
        terbit = (item.get("terbit") or "").strip()
        ringkasan = (item.get("ringkasan") or "").strip()

        if not (judul and url and sumber and terbit and ringkasan):
            continue
        if not url.startswith(("http://", "https://")):
            continue
        try:
            datetime.strptime(terbit, "%Y-%m-%d")
        except ValueError:
            continue

        u_key = normalize_url(url)
        t_key = judul.lower()
        if u_key in seen_urls or t_key in seen_titles:
            continue

        seen_urls.add(u_key)
        seen_titles.add(t_key)
        clean.append({
            "judul": judul,
            "url": url,
            "sumber": sumber,
            "terbit": terbit,
            "ringkasan": ringkasan,
        })

    clean.sort(key=lambda x: x["terbit"], reverse=True)
    return clean[:MAX_ITEMS]


def main():
    root = Path(__file__).resolve().parent.parent
    out_path = root / "data" / "news.json"

    collected = []
    collected.extend(fetch_bkn())
    collected.extend(fetch_tempo_rss())

    result = validate_and_dedupe(collected)

    if not result:
        print("[WARN] Tidak ada berita valid yang berhasil diambil; data/news.json lama dipertahankan.")
        sys.exit(0)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"Berhasil menyimpan {len(result)} berita ke {out_path}")


if __name__ == "__main__":
    main()
