# 🛒 GrabMart Now — Quick Commerce & Cold Chain Analytics
> **Tugas Besar Pangkalan Data (Kelas B) • Semester 3 • Universitas Udayana**

<p align="left">
  <img src="https://img.shields.io/badge/Branch-UAS-blue?style=flat-square&logo=git&logoColor=white" alt="Branch UAS" />
  <img src="https://img.shields.io/badge/Database-MySQL%208.0+-4479A1?style=flat-square&logo=mysql&logoColor=white" alt="MySQL" />
  <img src="https://img.shields.io/badge/Python-3.10%20--%203.13-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Architecture-Kimball%20Star%20Schema-orange?style=flat-square" alt="Kimball Star Schema" />
  <img src="https://img.shields.io/badge/Dataset-1.68M%2B%20Rows-success?style=flat-square" alt="Dataset Scale" />
  <img src="https://img.shields.io/badge/Deterministic%20Seed-2026-critical?style=flat-square" alt="Seed 2026" />
</p>

---

## 👨‍💻 Tim Pengembang

| No | Nama Lengkap | NIM | Program Studi |
|:---:|:---|:---:|:---|
| 1 | **Ida Bagus Dalem Werda Adnyana** | `25055511311` | Teknologi Informasi / Informatika |
| 2 | **Kadek Angga Dwiyana Putra** | `2505551130` | Teknologi Informasi / Informatika |
| 3 | **Ni Ketut Lela Berliani** | `2505551102` | Teknologi Informasi / Informatika |

---

## 📌 Ringkasan Proyek

Repositori branch **`UAS`** ini memuat implementasi *end-to-end* sistem basis data untuk platform **GrabMart Now** (*Quick Commerce* belanja instan kebutuhan harian bergaransi ≤ 30 menit). 

Fokus teknis proyek mencakup:
1. **Sistem Operasional (OLTP)**: Database `grabmart_now` (10 tabel 3NF) yang mengelola transaksi toko mikro (*Dark Stores*), kurir, alokasi stok **FEFO (*First Expired, First Out*)**, kepatuhan suhu dingin (*Cold Chain*), serta log limbah/kerugian (*Spoilage*).
2. **Gudang Data Analitis (DWH/OLAP)**: Database `grabmart_now_dwh` berbasis **Kimball Star Schema** (6 dimensi termasuk *SCD Type 2* & 2 tabel fakta) untuk evaluasi metrik laba, SLA keterlambatan, dan anomali rantai dingin.
3. **Data Seeder Masif & Deterministik**: Skrip generator otomatis berbasis Python yang menginjeksi **~1,685,000+ baris data transaksi (2020–2025)** dengan output yang dijamin **100% identik di setiap perangkat**.

---

## 🏛️ Arsitektur Data

```mermaid
flowchart LR
    subgraph OLTP ["🗄️ Sumber OLTP: grabmart_now (3NF)"]
        direction TB
        M_STORE["dark_stores & couriers"]
        M_PROD["products & categories"]
        T_BATCH["inventory_batches (FEFO)"]
        T_ORDER["orders & order_items"]
        T_LOG["delivery_logs & spoilage_logs"]
    end

    subgraph ETL ["⚙️ Pipeline ETL Engine"]
        direction TB
        E["Extract & Validator"] --> T["Transform\n(KPI, SCD-2, SLA)"] --> L["Load ke Star Schema"]
    end

    subgraph DWH ["📊 Data Warehouse: grabmart_now_dwh"]
        direction TB
        subgraph DIMS ["Tabel Dimensi"]
            D1["dim_date"]
            D2["dim_time"]
            D3["dim_customer"]
            D4["dim_courier"]
            D5["dim_dark_store"]
            D6["dim_product (SCD-2)"]
        end
        subgraph FACTS ["Tabel Fakta"]
            F1["fact_order_fulfillment"]
            F2["fact_inventory_spoilage"]
        end
        DIMS -.-> FACTS
    end

    OLTP ==> ETL ==> DWH
```

---

## 📂 Struktur Direktori `/DBMS`

```text
UTS&UAS/
├── DBMS/
│   ├── oltp/
│   │   └── _localhost-2026_10_14_13_05_45-dump.sql   # DDL & Schema Database OLTP (grabmart_now)
│   ├── dwh/
│   │   └── _localhost-2026_10_14_13_11_17-dump.sql   # DDL & Schema Database DWH (grabmart_now_dwh)
│   └── RUN-ME.py                                     # Generator Data Masif (1.68M+ baris) & CLI Validator
├── .gitignore
└── README.md                                         # Dokumentasi Resmi Proyek UAS
```

---

## 🗄️ Database OLTP (`grabmart_now`)

Database transaksional dinormalisasi ke Third Normal Form (3NF) dengan relasi integritas referensial ketat:

```mermaid
erDiagram
    dark_stores ||--o{ couriers : "menugaskan"
    dark_stores ||--o{ inventory_batches : "menyimpan"
    dark_stores ||--o{ orders : "memproses"
    product_categories ||--o{ products : "mengelompokkan"
    products ||--o{ inventory_batches : "dipasok_dalam"
    products ||--o{ order_items : "dibeli_dalam"
    inventory_batches ||--o{ order_items : "memotong_stok"
    inventory_batches ||--o{ spoilage_logs : "mencatat_limbah"
    customers ||--o{ orders : "membuat"
    couriers ||--o{ orders : "mengantar"
    orders ||--|{ order_items : "memuat_detail"
    orders ||--|| delivery_logs : "memiliki_log"
```

### Katalog Tabel OLTP:
| Nama Tabel | Peran Bisnis | Estimasi Data |
|---|---|:---:|
| `dark_stores` | Hub gudang mikro perkotaan area Bali (Denpasar, Badung, Gianyar, Tabanan, dll) | 15 baris |
| `product_categories` | Kategori barang belanjaan & ambang batas suhu (`ambient`, `chilled`, `frozen`) | 8 baris |
| `products` | SKU produk, kemasan, harga beli (*cost*), harga jual, dan masa simpan (*shelf life*) | 65 baris |
| `customers` | Data pelanggan dengan email unik, telepon unik, dan koordinat alamat pengiriman | 25.000 baris |
| `couriers` | Kurir pengantar terikat store, tipe kendaraan (standar/EV), dan tipe tas termal | 600 baris |
| `inventory_batches` | **Batch FEFO**: Tanggal kedatangan, tanggal kedaluwarsa, dan sisa stok fisik | ~27.000 baris |
| `orders` | Header transaksi belanja, status pesanan, dan metode pembayaran | **250.000 baris** |
| `order_items` | Detail item per pesanan yang **terikat langsung ke `batch_id` stok gudang** | **~1.125.000 baris** |
| `delivery_logs` | Log waktu fulfillment (*placed ➔ picking ➔ packed ➔ delivery*) dan telemetri suhu tas | **250.000 baris** |
| `spoilage_logs` | Audit limbah barang rusak akibat kedaluwarsa atau *temperature abuse* | **8.000 baris** |
| **TOTAL DATA** | **Akumulasi Baris Data Transaksional OLTP** | **~1.685.000+ Baris** |

---

## 📊 Database DWH (`grabmart_now_dwh`)

Gudang data dirancang menggunakan model dimensional **Kimball Star Schema** untuk kueri agregasi analitis berkecepatan tinggi:

```mermaid
flowchart TD
    subgraph DWH_STAR ["⭐ Star Schema Model"]
        FACT1["<b>fact_order_fulfillment</b><br/>• Metrik Finansial (Sales, COGS, Gross Profit, Net)<br/>• Durasi Picking, Packing, & Delivery<br/>• Flag SLA Breach (>30 mnt) & Cold Chain Breach"]
        FACT2["<b>fact_inventory_spoilage</b><br/>• Kuantitas Limbah Rusak/Kedaluwarsa<br/>• Total Kerugian Biaya Inventaris<br/>• Sisa Shelf Life & Batch Holding Days"]

        D_DATE["<b>dim_date</b><br/>(Tanggal, Hari, Bulan, Kuartal, Tahun, Weekend)"]
        D_TIME["<b>dim_time</b><br/>(Jam, Menit, Time Bucket, Rush Hour)"]
        D_STORE["<b>dim_dark_store</b><br/>(Store, Kota, Kapasitas)"]
        D_CUST["<b>dim_customer</b><br/>(Pelanggan, Alamat)"]
        D_COUR["<b>dim_courier</b><br/>(Kurir, Kendaraan, Tas)"]
        D_PROD["<b>dim_product</b><br/>(Katalog, Harga, Suhu, <i>SCD Type 2</i>)"]

        D_DATE --> FACT1
        D_TIME --> FACT1
        D_STORE --> FACT1
        D_CUST --> FACT1
        D_COUR --> FACT1
        D_PROD --> FACT1

        D_DATE --> FACT2
        D_STORE --> FACT2
        D_PROD --> FACT2
    end
```

### Tabel Dimensi & Fakta:
- **`dim_date`**: Kalender harian lengkap (analisis tren musiman, kuartalan, dan belanja akhir pekan).
- **`dim_time`**: Dimensi per menit (analisis pola jam sibuk *Morning Grocery*, *Lunch*, dan *Evening Stock*).
- **`dim_customer`**: Profil konsumen dengan *Surrogate Key* (`customer_key`).
- **`dim_courier`**: Profil kurir dengan denormalisasi nama dark store penugasan.
- **`dim_dark_store`**: Gudang mikro dengan kategorisasi kapasitas penyimpanan (*Small, Medium, Large*).
- **`dim_product` (SCD Type 2)**: Melacak riwayat perubahan harga dasar dan batas suhu produk via `row_effective_date`, `row_expired_date`, dan `is_current`.
- **`fact_order_fulfillment`**: Mengukur omzet kotor, beban pokok penjualan (COGS), laba kotor, margin, SLA breach, dan cold chain breach per produk per pesanan.
- **`fact_inventory_spoilage`**: Mengukur kuantitas barang rusak/basi, total kerugian finansial, dan potensi pencegahan kerugian (*preventable loss*).

---

## ⚡ Generator Data Deterministik (`RUN-ME.py`)

Skrip [`DBMS/RUN-ME.py`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/RUN-ME.py) digunakan untuk menginjeksi **~1.685.000+ baris data** ke database `grabmart_now`.

### Parameter Kunci:
```python
RANDOM_SEED = 2026               # Seed pengunci: hasil 100% IDENTIK di semua laptop tim!
START_DATE = date(2020, 1, 1)    # Awal rentang waktu data
END_DATE = date(2025, 12, 31)    # Akhir rentang waktu data (6 tahun penuh)
NUM_CUSTOMERS = 25000            # Jumlah pelanggan unik
NUM_COURIERS = 600               # Jumlah armada kurir
TARGET_ORDERS = 250000           # Jumlah transaksi pesanan (~1.125M item)
TARGET_SPOILAGE = 8000           # Catatan log limbah/kerugian
SLA_BREACH_RATE = 0.07           # 7% pesanan terlambat (> 30 menit)
COLD_CHAIN_BREACH_RATE = 0.06    # 6% suhu tas kurir bocor/naik
CHUNK_SIZE = 5000                # Ukuran batch insert multi-row per transaksi
```

> [!TIP]
> **Keunggulan `RANDOM_SEED = 2026`**: Seluruh anggota tim dijamin menghasilkan data yang **persis sama sampai ke digit desimalnya**. Uji coba kueri SQL dan hasil agregasi DWH di setiap laptop akan selalu konsisten.

---

## 🚀 Panduan Eksekusi (Quickstart)

### 1. Prasyarat
- Layanan MySQL / MariaDB aktif di port `3306` (User: `root`, Password default: `""`).
- Python 3.10 – 3.13 dalam virtual environment (`.venv`).

### 2. Buat Database & Impor Skema
Jalankan kueri pembuatan database:
```sql
CREATE DATABASE IF NOT EXISTS grabmart_now;
CREATE DATABASE IF NOT EXISTS grabmart_now_dwh;
```

Impor file DDL dari folder `DBMS`:
```bash
# 1. Impor skema OLTP:
# DBMS/oltp/_localhost-2026_10_14_13_05_45-dump.sql -> ke database 'grabmart_now'

# 2. Impor skema DWH:
# DBMS/dwh/_localhost-2026_10_14_13_11_17-dump.sql -> ke database 'grabmart_now_dwh'
```

### 3. Eksekusi Skrip Seeder
Buka terminal pada direktori proyek (pastikan `.venv` aktif):
```powershell
# Jalankan skrip seeder:
python DBMS/RUN-ME.py

# Atau dari dalam folder DBMS:
cd DBMS
python RUN-ME.py
```

> [!NOTE]
> Pada Windows PowerShell, selalu gunakan perintah `python`, **bukan `py -3.13`** (agar terpaut langsung ke `.venv` lokal yang sudah terpasang library `pymysql` dan `faker`).

### 4. Alur Menu CLI
1. Skrip secara otomatis memvalidasi jumlah baris pada ke-10 tabel.
2. Jika database bersih, pilih opsi `1` untuk memulai injeksi data masif.
3. Proses insert multi-row chunking (~1.68M baris) selesai dalam waktu **~1–2 menit**.

---

## 👥 Aturan Repositori & Workflow Tim

> [!IMPORTANT]
> - **Branch `main` Readme-Only**: Branch `main` dikunci khusus dokumentasi portal utama repo. **Dilarang keras melakukan commit atau push kode tugas ke `main`**.
> - **Semua Progres di Branch `UAS`**: Seluruh pengerjaan fitur, skrip ETL, dan kueri analitik dikembangkan di branch `UAS`.

```bash
# Alur Kerja Harian:
git checkout UAS
git pull origin UAS

# Lakukan modifikasi kode / tugas...
git add .
git commit -m "feat: [deskripsi ringkas pekerjaan]"
git push origin UAS
```

---
<p align="center">
  <b>Universitas Udayana • Program Studi Teknologi Informasi / Informatika</b><br/>
  <i>Praktikum Sistem Basis Data — Semester Ganjil 2026/2026</i>
</p>
