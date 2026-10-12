# Proyek Pangkalan Data (Kelas B) - Universitas Udayana

Repositori ini digunakan untuk pengerjaan tugas dan proyek praktikum mata kuliah **Pangkalan Data (Kelas B)**, Universitas Udayana.

Proyek ini berfokus pada implementasi basis data relasional (*Relational Database Management System*) untuk sistem **E-Commerce**, mencakup pemodelan skema relasi (*DDL*), pengisian data transaksi dummy masif (*Data Seeding* puluhan ribu record), skrip Python, serta pengujian query transaksional (*DML*).

---

## ⚠️ Aturan Repositori & Workflow Tim

> [!IMPORTANT]
> **PERHATIAN UNTUK SEMUA ANGGOTA TIM:**
> 1. **Branch `main` DIBIARKAN TETAP KOSONG** (hanya berisi file `README.md` dan `.gitignore` sebagai dokumentasi repositori). **JANGAN PERNAH** melakukan commit/push kode pengerjaan langsung ke branch `main`.
> 2. **Seluruh pengerjaan dan kode proyek DILAKUKAN DI BRANCH**:
>    - Branch [**`UTS`**](https://github.com/Luxionis/UTS-Pangkalan-Data-B/tree/UTS) untuk arsip pengerjaan tugas UTS.
>    - Branch [**`UAS`**](https://github.com/Luxionis/UTS-Pangkalan-Data-B/tree/UAS) untuk pengerjaan aktif dan progres tugas UAS.

---

## 📌 Struktur Branch

| Branch | Deskripsi | Status |
| :--- | :--- | :--- |
| [**`main`**](https://github.com/Luxionis/UTS-Pangkalan-Data-B/tree/main) | Portal dokumentasi utama repositori (tidak berisi kode tugas). | Arsip / Readme Only |
| [**`UTS`**](https://github.com/Luxionis/UTS-Pangkalan-Data-B/tree/UTS) | Berisi perancangan awal skema basis data e-commerce, script generator data puluhan ribu transaksi (`generate_data.py`), dan file dump SQL (`db_ecommerce.sql`, `insert_data_massive.sql`) via Git LFS. | Selesai / Terarsip |
| [**`UAS`**](https://github.com/Luxionis/UTS-Pangkalan-Data-B/tree/UAS) | Ruang pengerjaan aktif dan progres tugas akhir semester (UAS). | **Aktif (Tempat Pengerjaan)** |

---

## 📥 Panduan Clone & Akses Kode untuk Anggota Tim

Silakan ikuti skenario yang sesuai dengan kondisi komputer masing-masing:

### Skenario 1: Baru Pertama Kali Clone & Ingin Langsung ke Branch Tertentu

Jika belum pernah meng-clone repo ini dan ingin langsung mendownload branch tertentu saja (tanpa branch lain):

#### A. Clone Branch `UAS` Saja (Untuk Lanjut Pengerjaan UAS):
```bash
git clone -b UAS --single-branch https://github.com/Luxionis/UTS-Pangkalan-Data-B.git
```

#### B. Clone Branch `UTS` Saja (Untuk Melihat Materi/Tugas UTS):
```bash
git clone -b UTS --single-branch https://github.com/Luxionis/UTS-Pangkalan-Data-B.git
```

---

### Skenario 2: Sudah Pernah Clone Biasa (Posisi Awal di Branch `main`)

Jika Anda sudah terlanjur meng-clone repo secara normal (sehingga saat dibuka filenya hanya berisi `README.md`), Anda **TIDAK PERLU** clone ulang. Cukup lakukan langkah berikut untuk beralih (*switch*) ke branch pengerjaan tanpa ketinggalan progress:

1. **Buka terminal di folder repositori:**
   ```bash
   cd UTS-Pangkalan-Data-B
   ```

2. **Ambil seluruh informasi branch terbaru dari GitHub:**
   ```bash
   git fetch --all
   ```

3. **Pindah (*switch*) ke branch yang diinginkan:**
   - **Untuk Pengerjaan UAS (Rekomendasi):**
     ```bash
     git switch UAS
     # atau jika menggunakan git versi lama:
     git checkout UAS
     ```
   - **Untuk Melihat Pengerjaan UTS:**
     ```bash
     git switch UTS
     # atau jika menggunakan git versi lama:
     git checkout UTS
     ```

4. **Pastikan mendapatkan update commit paling baru dari tim:**
   ```bash
   git pull origin UAS   # (sesuaikan dengan nama branch yang aktif)
   ```

---

## 📦 Catatan Penting Git LFS (Khusus Branch `UTS`)

Branch `UTS` menyimpan file database SQL berukuran besar (>100MB) menggunakan **Git LFS** (*Large File Storage*). Jika Anda berada di branch `UTS` dan file `.sql` hanya berukuran beberapa byte atau tidak terbaca:

1. Pastikan Git LFS sudah terinstal di sistem:
   ```bash
   git lfs install
   ```
2. Unduh file SQL yang sebenarnya:
   ```bash
   git lfs pull
   ```

---

## 🚀 Workflow Harian Pengerjaan UAS untuk Tim

Agar progress tim tidak bentrok dan selalu sinkron, gunakan alur kerja berikut:

1. **Sebelum mulai ngoding, selalu tarik update terbaru:**
   ```bash
   git checkout UAS
   git pull origin UAS
   ```
2. **Lakukan perubahan kode / tugas pangkalan data.**
3. **Commit dan push hasil kerja ke branch `UAS`:**
   ```bash
   git add .
   git commit -m "feat: [deskripsi pekerjaan yang kamu selesaikan]"
   git push origin UAS
   ```

> [!TIP]
> Jika ingin membuat sub-branch fitur sendiri sebelum digabung ke `UAS`:
> ```bash
> git checkout -b feature/nama-fitur-kamu UAS
> # kerjakan perubahan, lalu push:
> git push origin feature/nama-fitur-kamu
> ```

---

## 🛠️ Stack & Teknologi
- **DBMS**: MySQL / MariaDB (Laragon Environment)
- **Bahasa Skrip**: Python 3 (PyMySQL, Random Generator)
- **Version Control**: Git & Git LFS

