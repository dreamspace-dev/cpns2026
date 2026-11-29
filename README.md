# Mina Formasi CPNS

Situs satu halaman yang menampilkan formasi CPNS 2026 untuk lulusan S-1 Perikanan dari beberapa kementerian, lengkap dengan peta sebaran penempatan dan kabar CPNS terbaru.

## Struktur Proyek

```
index.html                  Halaman utama (HTML + CSS + JS dalam satu file)
data/
  data.json                 Data formasi (869 entri dari 4 kementerian)
  peta.json                 Garis pantai SVG dan koordinat lokasi penempatan
  news.json                 Kabar CPNS terbaru (diambil otomatis)
  SUMBER_BERITA.md          Daftar sumber berita resmi & alasan sumber yang dilewati
scripts/
  validate_data.py          Skrip validasi data formasi dan peta
  fetch_news.py             Skrip pengambil kabar CPNS terbaru
.github/workflows/
  fetch-news.yml            Jadwal harian GitHub Actions untuk memperbarui news.json
PROMPT_ANTIGRAVITY.md       Prompt instruksi pengembangan
README.md                   File ini
```

## Cara Menjalankan

### 1. Situs Lokal

Data dimuat lewat `fetch`, jadi harus dijalankan lewat server lokal:

```bash
# dari folder proyek
python -m http.server 8000
```

Lalu buka `http://localhost:8000` di browser.

### 2. Validasi Data

```bash
python scripts/validate_data.py
```

### 3. Pembaruan Kabar CPNS

```bash
python scripts/fetch_news.py
```

## Sumber Data

Data formasi direkap dari lampiran pengumuman resmi:

- **Kemenhut** – Lampiran Rincian Kebutuhan CPNS 2026
- **Kemenkop** – Pengumuman Nomor 12/Pum/SM.KOP/2026 (986 kebutuhan)
- **Kemenkum** – Pengumuman Nomor SEK.2-KP.02.01-326 (1.297 alokasi)
- **KKP** – Rekap formasi S-1 Perikanan dari dokumen pengumuman KKP

## Sumber Kabar CPNS & Kepatuhan `robots.txt`

Skrip `scripts/fetch_news.py` memeriksa `robots.txt` sebelum mengakses setiap domain dan memberi jeda antar permintaan:

- **Diambil:** REST API publik BKN (`https://www.bkn.go.id/wp-json/wp/v2/posts`) dan umpan RSS Tempo.co (`https://rss.tempo.co/nasional`, `https://rss.tempo.co/bisnis`).
- **Dilewati:**
  - **SSCASN BKN** (`sscasn.bkn.go.id`): `robots.txt` melarang crawling (`Disallow: /` kecuali beberapa halaman statis) dan tidak ada umpan RSS berita.
  - **Bisnis.com** (`bisnis.com` / `kabar24.bisnis.com`): `robots.txt` melarang `/rss/` dan `/feed/`.
  - **Kementerian PANRB** (`menpan.go.id`): Tidak memiliki umpan RSS publik dan sertifikat TLS-nya gagal verifikasi di Python standar.

Detail lengkap dicatat di `data/SUMBER_BERITA.md`.

> **Peringatan:** Rekapan manual bisa salah ketik atau tertinggal. Selalu cek ulang ke pengumuman resmi dan portal [SSCASN](https://sscasn.bkn.go.id) sebelum mendaftar.
