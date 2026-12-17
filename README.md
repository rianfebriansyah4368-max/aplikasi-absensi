# SmartAttend

Aplikasi absensi dan monitoring keterlambatan mahasiswa berbasis Python + Streamlit
(Proyek Akhir Dasar-Dasar Pemrograman, STT Terpadu Nurul Fikri, Kelompok XII – TI02).

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

Uji logika: `python -m unittest test_logic -v`

## Akun bawaan

| Peran     | Login                         |
|-----------|-------------------------------|
| Admin     | username `admin`, sandi `admin123` |
| Dosen     | username `dosen`, sandi `dosen123` |
| Mahasiswa | NIM yang sudah didaftarkan admin   |

**Ganti sandi bawaan** lewat Admin → Kelola Data → Pengaturan, atau saat deploy isi
`ADMIN_PASSWORD` dan `DOSEN_PASSWORD` di Streamlit Secrets (berlaku saat data pertama dibuat).

## Cara kerja

- Admin mengisi mahasiswa, mata kuliah, hari, jam mulai, durasi, toleransi, dan peserta.
- Mahasiswa login dengan NIM, memilih mata kuliah hari ini, lalu menekan **Absen sekarang**.
  Absensi dibuka 15 menit sebelum kuliah dan ditutup saat kuliah selesai.
- Status: **Tepat Waktu** jika absen paling lambat jam mulai + toleransi; selain itu
  **Terlambat** dengan jumlah menit dihitung sejak jam mulai.
- Rekap menandai **Tidak Hadir** bagi yang tidak absen setelah kuliah selesai
  (sebelumnya **Belum Absen**).
- Waktu memakai WIB. Menu Pengaturan punya *waktu simulasi* untuk demo/pengujian.
- Untuk demo cepat: Admin → Pengaturan → **Isi data contoh**, lalu login sebagai mahasiswa
  (mis. NIM `0110226003`).

## Struktur

| File | Isi |
|------|-----|
| `logic.py` | class `Mahasiswa`, `MataKuliah`, `Absensi`; `kelola_jadwal()`, `hitung_keterlambatan()`, `validasi_data()`, `buat_rekap()` |
| `app.py` | tampilan Streamlit (login, absensi, dashboard, kelola data) |
| `ui.py` | tema dan komponen tampilan (CSS, kartu statistik, tabel berwarna) |
| `.streamlit/config.toml` | pengaturan tema warna Streamlit |
| `test_logic.py` | unit test logika |

Data disimpan di `data/smartattend.json`. Catatan: di Streamlit Community Cloud
penyimpanan file bersifat sementara dan bisa ter-reset saat aplikasi di-restart.
