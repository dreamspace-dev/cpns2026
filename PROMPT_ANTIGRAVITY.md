# Prompt untuk Antigravity: Mina Formasi CPNS

Salin seluruh isi file ini ke chat agent Antigravity setelah proyek dibuat dan keempat file sudah ada di foldernya (index.html, data.json, peta.json, file ini). Kerjakan per tahap. Setelah tiap tahap, baca ringkasan agent dan jalankan sendiri hasilnya sebelum lanjut.

---

## Konteks

Saya sedang membangun situs "Mina Formasi CPNS". Fungsinya: menampilkan formasi CPNS 2026 untuk lulusan S-1 Perikanan dari beberapa kementerian, peta sebaran penempatan, dan kabar CPNS terbaru. Pengunjungnya pencari kerja, jadi data yang salah bisa merugikan mereka.

Prototipe sudah ada dan berjalan: satu halaman `index.html` yang membaca `data.json` (formasi) dan `peta.json` (garis pantai dan koordinat lokasi) lewat `fetch`.

### Skema data.json (array objek, satu per formasi)
- `k`: kode kementerian (`kehutanan`, `koperasi`, `hukum`)
- `n`: nomor urut di dokumen asli (0 jika dokumen tidak memberi nomor per formasi)
- `ref`: rujukan di dokumen, misalnya "No. 982" atau "Lampiran I, no. 20"
- `j`: nama jabatan
- `i`: unit utama; `u`: unit penempatan (bagian dalam kurung dipisah " – ")
- `a`: kuota umum; `l`: lulusan terbaik; `d`: disabilitas; `p`: putra/i Papua
- `s`: 1 jika kuota umum bertanda * di dokumen asli
- `x`: id lokasi di `peta.json` (string kosong jika lokasi belum terverifikasi)

### Skema peta.json
`{ w, h, d, locs }`. `d` adalah path SVG garis pantai (viewBox 0 0 w h). `locs[id] = { n: nama, x, y: koordinat piksel, t: "k" lokasi pasti atau "w" perkiraan tingkat wilayah }`. Koordinat piksel berasal dari proyeksi equirectangular dengan batas bujur 94,5 sampai 141,5 dan lintang -11,5 sampai 6,5.

## Aturan keras (berlaku di semua tahap)

1. **Jangan mengarang data.** Tidak boleh ada formasi, kuota, berita, tanggal, atau lokasi yang tidak punya sumber. Kalau tidak tahu, kosongkan atau tulis belum tersedia.
2. **Lokasi hanya yang terverifikasi.** Titik di peta hanya boleh ditambah kalau ada sumber resmi (peraturan menteri, situs resmi unit). Catat sumbernya di `data/SUMBER_LOKASI.md`. Unit yang lokasinya belum pasti tetap tidak punya titik.
3. **Berita ditulis ulang, bukan disalin.** Simpan judul, tautan, sumber, tanggal terbit, dan ringkasan satu sampai dua kalimat dengan kata-kata sendiri. Jangan menyalin paragraf artikel.
4. **Setiap angka formasi harus bisa ditelusuri** ke lampiran pengumuman resmi. Jangan mengubah angka tanpa dokumen sumber.
5. **Jangan mengubah tampilan** (warna, tata letak, font) kecuali saya minta.
6. Tanyakan dulu sebelum menghapus file atau mengubah skema data.

## Tahap 1: Jalankan dan periksa

1. Buat struktur proyek: `index.html`, folder `data/` (pindahkan `data.json` dan `peta.json` ke sana dan perbarui path di `fetch`), `README.md`.
2. Jalankan lewat server lokal, misalnya `python -m http.server 8000`. Jangan membuka `index.html` langsung dari file, karena `fetch` ke JSON tidak jalan lewat `file://`.
3. Uji di browser: filter jabatan, unit utama, kementerian, pencarian, tombol kuota, urutan, tombol "Tampilkan lebih banyak", klik titik di peta, tombol kota, dan tombol atur ulang.
4. Uji tampilan di lebar 375 px (HP). Peta boleh digeser ke samping.
5. Laporkan temuan masalah dalam daftar. **Jangan memperbaiki apa pun dulu.** Saya yang memilih mana yang diperbaiki.

## Tahap 2: Skrip validasi data

Buat `scripts/validate_data.py` yang gagal (exit code 1) kalau:
- ada field wajib yang hilang atau tipe angka salah,
- `x` menunjuk id yang tidak ada di `peta.json`,
- ada kombinasi `k` + `n` + `j` + `u` yang ganda (untuk `n` = 0 cukup cek `k` + `j` + `u`),
- kuota (`a`+`l`+`d`+`p`) sama dengan 0.

Cetak ringkasan per kementerian: jumlah formasi, total kuota, dan jumlah formasi tanpa titik peta.

## Tahap 3: Kabar CPNS otomatis

1. Buat `scripts/fetch_news.py` yang mengambil berita dari sumber resmi atau umpan RSS yang tersedia (BKN, SSCASN, Kementerian PANRB, dan situs berita terpercaya). Patuhi `robots.txt` dan beri jeda antar permintaan. Kalau suatu sumber tidak punya RSS dan tidak boleh di-scrape, lewati dan catat di README.
2. Hasilkan `data/news.json`: `[{ judul, url, sumber, terbit (YYYY-MM-DD), ringkasan }]`, maksimal 20 item terbaru, tanpa duplikat.
3. Ubah bagian "Kabar CPNS" di `index.html` agar membaca `data/news.json`. Kalau file kosong atau gagal dimuat, tampilkan pesan "Belum ada kabar terbaru" dan tautan ke situs resmi. Tampilkan tanggal terbit dan nama sumber di tiap kartu.
4. Jadwalkan skrip itu sekali sehari dengan GitHub Actions (cron). Hasilnya di-commit otomatis ke repo.

## Tahap 4: Menambah kementerian lain

Buat alur yang bisa saya ulangi untuk tiap kementerian baru:
1. `scripts/extract_pdf.py <file.pdf> <kode_kementerian>`: baca tabel lampiran PDF pengumuman, ambil baris yang kualifikasinya memuat "S-1 Perikanan" (juga "S-1 Ilmu Perikanan" jika ada), dan tulis kandidat ke `data/kandidat_<kode>.json`.
2. Saya cek kandidat itu manual terhadap PDF. Setelah saya setujui, `scripts/merge_candidates.py` menambahkannya ke `data/data.json` lalu menjalankan validasi.
3. Kolom di tabel PDF berbeda antar instansi (misalnya ada atau tidak ada kolom lulusan terbaik). Jangan menebak arti kolom: tampilkan header yang terbaca dan minta saya memastikan pemetaannya.

## Tahap 5: Publikasi

1. Siapkan penayangan gratis lewat GitHub Pages (atau Netlify atau Cloudflare Pages kalau lebih mudah). Beri langkah yang jelas, karena saya bukan programmer.
2. Tambahkan di footer: sumber data, tanggal pembaruan terakhir (diambil otomatis dari data), dan peringatan bahwa pengunjung harus mengecek ulang ke pengumuman resmi dan portal SSCASN sebelum mendaftar.
3. Tambahkan judul halaman, deskripsi, dan gambar pratinjau untuk berbagi ke WhatsApp.

## Cara melapor

Di akhir tiap tahap, tulis: apa yang selesai, file yang berubah, cara menjalankan, dan hal yang belum yakin. Jangan menyatakan selesai kalau belum dijalankan.
