# AutoClip Gemini Edition — Laporan Perbaikan

## Basis dan cakupan
Paket ini menggunakan `autoclip-gemini-edition.zip` sebagai basis. Perbaikan yang sudah terdapat pada `autoclip-main-fixed.zip` dan `autoclip-fixes.patch` dipertahankan; patch tidak perlu diterapkan ulang.

## Perubahan pada paket ini

1. Menyamakan default provider Docker dan Docker Compose development ke `gemini` serta model `gemini-3.8-flash`. Sebelumnya kedua compose file masih memaksa fallback `dashscope` / `qwen-plus`, sehingga konfigurasi Gemini Edition dapat tertimpa.
2. Memperbaiki konfigurasi proyek lama agar `ProjectConfigManager` dapat membaca provider aktif melalui `LLMManager`, termasuk Gemini, tanpa menghilangkan prioritas API key yang disimpan khusus di konfigurasi proyek atau variabel `DASHSCOPE_API_KEY` lama.
3. Memperbaiki pemeriksaan konfigurasi saat startup: aplikasi sekarang memeriksa provider aktif dan hanya mengekspor key ke `DASHSCOPE_API_KEY` jika provider yang aktif memang DashScope. Gemini key tidak lagi diperlakukan sebagai DashScope key.
4. Menambahkan pengujian regresi untuk konsistensi default Gemini pada `.env.example`, Docker Compose, dan pembacaan provider Gemini dari konfigurasi proyek.
5. Memperjelas dokumentasi bahwa Google AI Studio adalah lingkungan pengembangan dan penyedia Gemini API key, bukan host otomatis untuk backend Python, FFmpeg, Redis, Celery, database, dan penyimpanan video. Deployment online memerlukan layanan backend/container dan storage terpisah.
6. Mempertahankan seluruh perbaikan yang sudah ada pada versi Fixed: endpoint direktori data, migrasi direktori, preset billing probe, dan inisialisasi database.

## Hasil verifikasi yang dapat direproduksi di lingkungan pemeriksaan

- `python -m compileall -q backend`: **lulus**.
- `pytest` untuk `test_init_db.py`, `test_internal_references.py`, `test_quota_precheck_presets.py`, dan `test_gemini_edition_defaults.py`: **13 passed**.
- Parsing `docker-compose.yml` dan `docker-compose.dev.yml` dengan PyYAML: **lulus**.

## Batas verifikasi

- Seluruh test suite backend belum dapat dijalankan sampai selesai karena lingkungan pemeriksaan tidak memiliki beberapa dependency proyek, termasuk `pysrt`, `duckdb`, `openai`, `yt_dlp`, dan `celery`. Instalasi dependency gagal karena koneksi DNS ke package index tidak tersedia.
- Test yang mengimpor API utama juga terhenti oleh dependency `pysrt` yang belum tersedia.
- `npm ci` untuk frontend tidak selesai dalam batas waktu pemeriksaan karena proses pengunduhan dependency tidak tuntas. Karena itu build/typecheck frontend belum dinyatakan lulus.
- Pengujian runtime end-to-end (upload video, pemrosesan FFmpeg, Redis/Celery, preview, dan ekspor MP4) memerlukan backend runtime, Redis, FFmpeg, dependency lengkap, API key Gemini milik pengguna, dan file video uji. Hal tersebut belum bisa dibuktikan hanya dari pemeriksaan statis paket.

## Cara menjalankan
Lihat `docs/GOOGLE_AI_STUDIO_SETUP_ID.md` untuk konfigurasi Gemini dan penjelasan deployment. Jangan commit `.env` atau API key ke GitHub.

## Status
Perbaikan kode dan konfigurasi yang teridentifikasi sudah diterapkan pada arsip ini. Paket **belum boleh dianggap lulus seluruh test suite atau siap produksi** sebelum dependency lengkap dipasang dan pengujian end-to-end dijalankan pada lingkungan deployment.
