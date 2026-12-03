# AutoClip Gemini Edition — Google AI Studio

AutoClip Gemini Edition memakai Google AI Studio (Gemini API) sebagai provider analisis AI bawaan untuk instalasi baru.

## 1. Buat API Key

1. Buka https://aistudio.google.com/apikey
2. Masuk dengan akun Google.
3. Buat API key baru dan salin nilainya.
4. Simpan API key secara privat. Jangan kirim ke chat, commit Git, atau unggah ke repositori.

## 2. Konfigurasi

### Mode server / Termux / Docker

Salin `env.example` menjadi `.env`, lalu isi:

```dotenv
LLM_PROVIDER=gemini
API_GEMINI_API_KEY=PASTE_API_KEY_DI_SINI
API_MODEL_NAME=gemini-3.8-flash
```

Contoh perintah:

```bash
cp env.example .env
nano .env
```

Setelah menyimpan `.env`, restart backend agar variabel lingkungan dibaca ulang.

### Mode desktop

Buka **Settings → Providers & Models / 服务商与模型**, pilih **Google Gemini**, masukkan API Key AI Studio, pilih model Gemini yang tersedia pada akun, lalu gunakan tombol **Test connection** dan simpan.

Jika pengaturan provider lama sudah pernah disimpan, pengaturan lama itu tetap diprioritaskan. Pilih Gemini dan simpan secara eksplisit pada halaman pengaturan untuk berpindah dari provider lama. Mengubah `.env` saja tidak menimpa provider yang sudah tersimpan di `settings.json`.

## 3. Model

Default paket ini adalah `gemini-3.8-flash`, mengikuti katalog model yang sudah disertakan di source AutoClip ini. Ketersediaan model bergantung pada akun, wilayah, dan status API Google. Jika model default tidak tersedia, buka daftar model di pengaturan, ambil daftar model terbaru, lalu pilih model Gemini yang memang tersedia di akun Anda.

## 4. Alur kerja yang dipertahankan

- Analisis teks/subtitle dan pemilihan Golden Moments melalui Gemini.
- Scoring, pengelompokan/cluster, rekomendasi klip, serta pembuatan judul tetap memakai alur pipeline AutoClip.
- FFmpeg tetap melakukan pemotongan dan rendering video.
- Deteksi wajah, speaker framing, tracking, serta crop vertikal 9:16 tetap menggunakan modul lokal AutoClip.
- Upload video, file SRT, preview, dan ekspor MP4 tetap menggunakan fitur aplikasi yang sudah ada.

## 5. Batas integrasi yang perlu diketahui

Gemini menjadi provider utama untuk analisis bahasa/visi yang dikonfigurasi melalui sistem provider AutoClip. Ini tidak otomatis mengganti mesin transkripsi audio (Whisper/SenseVoice atau provider ASR yang dipilih) maupun layanan pembuatan gambar/cover yang dikonfigurasi terpisah. Fitur tersebut tetap dapat memakai opsi yang sudah tersedia pada aplikasi.

Gemini API tidak membuat FFmpeg, deteksi wajah, atau rendering berjalan di cloud. Proses media tetap berjalan pada mesin/server tempat AutoClip dijalankan.

## 6. Peran Google AI Studio dan deployment backend

Google AI Studio menyediakan pembuatan API key Gemini dan lingkungan Build untuk membantu mengembangkan aplikasi. Namun, mengimpor repository ke AI Studio tidak otomatis menjalankan seluruh backend AutoClip. Proyek ini membutuhkan proses Python, FFmpeg, Redis/Celery untuk pekerjaan latar, dan penyimpanan file.

Untuk menjalankan aplikasi secara online, deploy backend dan worker pada layanan container seperti Google Cloud Run (atau server container lain), siapkan Redis yang dapat diakses kedua layanan, serta persistent/object storage untuk video, hasil render, dan database. Jangan menyimpan video pengguna hanya pada filesystem sementara instance Cloud Run. Frontend dapat dibangun sebagai aset statis dan diarahkan ke URL backend yang telah dipublikasikan.

Jika hanya ingin mengedit kode melalui AI Studio, gunakan AI Studio sebagai lingkungan pengembangan; lakukan build dan deployment layanan backend secara terpisah.

## 7. Verifikasi

Setelah backend aktif:

1. Buka halaman pengaturan provider.
2. Pastikan provider aktif tertulis Google Gemini.
3. Pastikan model yang dipilih merupakan model Gemini yang tersedia.
4. Jalankan **Test connection**.
5. Uji satu video contoh dengan subtitle sebelum memproses video besar.

Jangan masukkan API Key ke perintah terminal yang akan tersimpan di riwayat shell jika perangkat digunakan bersama. Jika key pernah terunggah atau terbuka, cabut key tersebut di Google AI Studio dan buat key baru.
