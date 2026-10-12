# Proyek Pangkalan Data (Kelas B) - Universitas Udayana

Repositori ini digunakan untuk pengerjaan tugas dan proyek praktikum mata kuliah **Pangkalan Data (Kelas B)**, Universitas Udayana.

Proyek ini berfokus pada implementasi basis data relasional (*Relational Database Management System*) untuk sistem **E-Commerce**, mencakup pemodelan skema relasi (*DDL*), pengisian data transaksi dummy masif (*Data Seeding*), serta pengujian query transaksional (*DML*).

---

## 📌 Struktur Branch

Proyek ini dipisahkan ke dalam branch terdedikasi sesuai tahapan evaluasi akademik:

| Branch | Deskripsi | Status |
| :--- | :--- | :--- |
| [**`UTS`**](https://github.com/Luxionis/UTS-Pangkalan-Data-B/tree/UTS) | Berisi perancangan awal skema basis data e-commerce, script generator data puluhan ribu transaksi (`generate_data.py`), dan file dump SQL (`db_ecommerce.sql`, `insert_data_massive.sql`) via Git LFS. | Selesai / Terarsip |
| [**`UAS`**](https://github.com/Luxionis/UTS-Pangkalan-Data-B/tree/UAS) | Ruang pengerjaan dan pengembangan kelanjutan tugas akhir semester (UAS). | Aktif |

---

## 🚀 Panduan Akses Branch

Untuk melihat kode atau melanjutkan pengerjaan, silakan beralih ke branch yang bersangkutan:

### 1. Pindah ke Branch UTS
```bash
git checkout UTS
```
> **Catatan Git LFS**: File dump database SQL di branch `UTS` disimpan menggunakan **Git LFS** karena ukurannya yang besar (>100MB). Pastikan Git LFS sudah diaktifkan di komputer Anda:
> ```bash
> git lfs install
> git lfs pull
> ```

### 2. Pindah ke Branch UAS
```bash
git checkout UAS
```

---

## 🛠️ Stack & Teknologi
- **DBMS**: MySQL / MariaDB (Laragon Environment)
- **Bahasa Skrip**: Python 3 (PyMySQL, Random Generator)
- **Version Control**: Git & Git LFS
