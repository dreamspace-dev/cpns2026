# Sumber Berita Kabar CPNS

Daftar sumber yang diperiksa untuk bagian **Kabar CPNS** (`data/news.json`) oleh skrip `scripts/fetch_news.py`.

## Sumber Aktif

1. **Badan Kepegawaian Negara (BKN)**
   - Situs: https://www.bkn.go.id
   - Endpoint: WordPress REST API publik (`https://www.bkn.go.id/wp-json/wp/v2/posts`)
   - Status `robots.txt`: Diizinkan (`https://www.bkn.go.id/robots.txt` tidak membatasi akses).
   - Catatan: Diambil untuk kata kunci pencarian `CPNS` dan `CASN`, lalu disaring agar hanya berita terkait seleksi CPNS/CASN.

2. **Tempo.co**
   - Situs: https://www.tempo.co
   - Endpoint: Umpan RSS resmi (`https://rss.tempo.co/nasional`, `https://rss.tempo.co/bisnis`)
   - Status `robots.txt`: Diizinkan untuk bot penarik RSS standar (`MinaFormasiCPNS-Bot/1.0`).
   - Catatan: Disaring dengan kata kunci CPNS/CASN/SSCASN/seleksi ASN. Jika tidak ada berita bertopik CPNS di umpan terkini, tidak ada item yang ditambahkan.

## Sumber yang Dilewati (Dengan Alasan)

1. **SSCASN BKN** (`https://sscasn.bkn.go.id`)
   - Alasan: `robots.txt` menerapkan `Disallow: /` (hanya mengizinkan halaman statis `/`, `/daftar-formasi`, `/faq`, `/dasar-hukum`, `/buku-petunjuk`) dan tidak menyediakan umpan RSS berita.

2. **Bisnis.com / Kabar24 Bisnis.com** (`https://www.bisnis.com`, `https://kabar24.bisnis.com`)
   - Alasan: `robots.txt` secara eksplisit melarang `/rss/` dan `/feed/` (`Disallow: /rss/`, `Disallow: /feed/`). Karena itu umpan RSS tidak diambil.

3. **Kementerian PANRB** (`https://www.menpan.go.id`)
   - Alasan: Tidak menyediakan umpan RSS publik (hanya halaman HTML `/site/categories/berita-utama`), dan pemeriksaan TLS/SSL di lingkungan Python standar mengalami kegagalan verifikasi rantai sertifikat (`CERTIFICATE_VERIFY_FAILED`). Dilewati daripada menonaktifkan verifikasi keamanan atau melakukan scraping HTML tanpa RSS.

## Prinsip Penulisan

- Setiap item wajib memiliki judul, tautan asli, nama sumber, tanggal terbit (`YYYY-MM-DD`), dan ringkasan maksimal 2 kalimat dengan kata-kata sendiri (tidak menyalin kalimat artikel).
- Jika pengambilan gagal atau menghasilkan 0 item valid, `data/news.json` lama dipertahankan.
