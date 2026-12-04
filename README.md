# 🛒 GrabMart Now — Quick Commerce & Cold Chain Analytics

> **Laporan & Implementasi UAS Pangkalan Data (Kelas B) • Program Studi Sarjana Teknologi Informasi • Fakultas Teknik • Universitas Udayana (2026)**  
> **Dosen Pengampu:** Dwi Putra Githa, S.T., M.T.

<p align="left">
  <img src="https://img.shields.io/badge/Branch-UAS-blue?style=flat-square&logo=git&logoColor=white" alt="Branch UAS" />
  <img src="https://img.shields.io/badge/Database-MySQL%208.0+-4479A1?style=flat-square&logo=mysql&logoColor=white" alt="MySQL" />
  <img src="https://img.shields.io/badge/Python-3.10%20--%203.13-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Architecture-Kimball%20Galaxy%20Schema-orange?style=flat-square" alt="Kimball Galaxy Schema" />
  <img src="https://img.shields.io/badge/OLTP%20Dataset-1.68M%2B%20Rows-success?style=flat-square" alt="Dataset Scale" />
  <img src="https://img.shields.io/badge/Deterministic%20Seed-2026-critical?style=flat-square" alt="Seed 2026" />
  <img src="https://img.shields.io/badge/Audit%20Check-25%2F25%20PASS-brightgreen?style=flat-square" alt="Audit 25/25 PASS" />
</p>

---

## 👨‍💻 Tim Pengembang

| No | Nama Lengkap | NIM | Program Studi |
|:---:|:---|:---:|:---|
| 1 | **Ida Bagus Dalem Werda Adnyana** | `2505551131` | Sarjana Teknologi Informasi |
| 2 | **Kadek Angga Dwiyana Putra** | `2505551130` | Sarjana Teknologi Informasi |
| 3 | **Ni Ketut Lela Berliani** | `2505551102` | Sarjana Teknologi Informasi |

---

## 📌 1. Ringkasan Proyek

Repositori branch **`UAS`** ini memuat implementasi *end-to-end* arsitektur basis data operasional (**OLTP**) dan gudang data analitis (**Data Warehouse / OLAP**) untuk studi kasus **GrabMart Now** (*Quick Commerce* belanja instan kebutuhan harian bergaransi pengiriman $\le 30$ menit dengan pemantauan rantai dingin/*Cold Chain*).

Cakupan teknis proyek meliputi:
1. **Sistem Operasional (OLTP — 3NF)**:
   - Basis data `grabmart_now_dirty` (10 tabel ternormalisasi 3NF) yang mengelola toko mikro (*Dark Stores*), kurir, alokasi stok **FEFO (*First Expired, First Out*)**, telemetri suhu tas kurir (*Cold Chain*), serta pencatatan limbah (*Spoilage*).
   - Skrip injeksi anomali [`DBMS/oltp/DIRTY-INJECT.sql`] pada basis data `grabmart_now_dirty` untuk mensimulasikan **16 jenis kotoran data nyata** (*real-world dirty data*).
2. **Gudang Data Analitis (DWH) — Tiga Spektrum Pipeline ETL**:
   - **Mode Clean (`grabmart_now_dwh`)**: Pipeline ETL standar dengan *strict filtering* (hanya transaksi `delivered`), menghasilkan omzet kas riil tanpa nilai `NULL`.
   - **Mode Data Swamp (`grabmart_now_dwh_swamp`)**: Simulasi kegagalan ETL akibat *weak filtering* yang menyerap transaksi batal/belum selesai, memicu **Ghost Revenue (+Rp 6,08 Miliar)** dan anomali **The SLA Paradox**.
   - **Mode Cleansed Enterprise (`grabmart_now_dwh_cleansed`)**: Pipeline ETL tingkat lanjut berlandaskan metodologi **Nine-Step Kimball** (*Fact Constellation / Galaxy Schema*) dengan *Staging Area* (`stg_order_lines`), karantina baris bermasalah (`etl_rejected_rows`), *Audit Trail* (`etl_cleansing_log` & `etl_audit_log`), serta penanganan *Kimball Unknown Member* (`key = -1`).
3. **Data Seeder Masif & Deterministik**: Skrip [`DBMS/oltp/DB-RUN-ME.py`] yang membangkitkan **~1.685.000+ baris data transaksi (2020–2025)** secara **100% identik di setiap perangkat** menggunakan `RANDOM_SEED = 2026`.
4. **Analitik Tingkat Lanjut (OLAP) & Dokumentasi Laporan**: 7 kueri SQL analitis kompleks ([`DBMS/analytics/olap_queries.sql`]), laporan analisis manajerial ([`DBMS/analytics/ANALISIS_OLAP.md`]), serta laporan akhir UAS ([`docs/2505551131_2505551102_2505551130_Laporan UAS Pangkalan Data (B).docx`]).

---

## 🏛️ 2. Arsitektur Data & Alur Pipeline

```mermaid
flowchart TD
    subgraph SOURCES ["🗄️ Sumber Transaksional (OLTP 3NF)"]
        direction TB
        OLTP_CLEAN["<b>grabmart_now</b><br/>10 Tabel 3NF Murni (~1.68M Baris)<br/>(Seeder: DB-RUN-ME.py)"]
        OLTP_DIRTY["<b>grabmart_now_dirty</b><br/>OLTP Terinjeksi 16 Anomali Data<br/>(Injeksi: DIRTY-INJECT.sql)"]
    end

    subgraph PIPELINES ["⚙️ Tiga Spektrum Pipeline ETL Engine"]
        direction TB
        ETL_CLEAN["<b>1. Clean ETL Engine</b><br/>(clean/DWH-RUN-ME.py)<br/>• Strict Filter: order_status = 'delivered'<br/>• Realized Revenue (100% Valid)<br/>• Zero-NULL Duration Metrics"]
        ETL_SWAMP["<b>2. Data Swamp Simulator</b><br/>(swamp/DWH-RUN-ME.py)<br/>• Weak Filtering (Semua Status Diserap)<br/>• Ghost Revenue (+Rp 6,08 Miliar)<br/>• The SLA Paradox (Batal = On-Time)"]
        ETL_CLEANSED["<b>3. Enterprise Cleansing ETL</b><br/>(cleansed/DWH-RUN-ME.py)<br/>• Staging Area: stg_order_lines<br/>• Karantina: etl_rejected_rows (3.998 baris)<br/>• Audit Log: etl_cleansing_log & etl_audit_log<br/>• Unknown Member: customer_key = -1"]
    end

    subgraph TARGETS ["📊 Gudang Data Multi-Model (Galaxy / Star Schema)"]
        direction TB
        DWH_CLEAN[("<b>grabmart_now_dwh</b><br/>DWH Bersih<br/>(900.453 Baris Fakta)")]
        DWH_SWAMP[("<b>grabmart_now_dwh_swamp</b><br/>Data Swamp Terpolusi<br/>(1.000.465 Baris Fakta)")]
        DWH_CLEANSED[("<b>grabmart_now_dwh_cleansed</b><br/>DWH Enterprise Tervalidasi<br/>(897.047 Fakta Order + 8.000 Spoilage)<br/>25/25 Audit Check PASS")]
    end

    subgraph BI ["📈 Konsumsi Analitis & Pelaporan (OLAP)"]
        direction LR
        OLAP_QUERIES["7 Advanced OLAP Queries<br/>(olap_queries.sql)"]
        OLAP_REPORT["Laporan Analisis Bisnis<br/>(ANALISIS_OLAP.md)"]
    end

    OLTP_CLEAN ==> ETL_CLEAN ==> DWH_CLEAN
    OLTP_CLEAN ==> ETL_SWAMP ==> DWH_SWAMP
    OLTP_DIRTY ==> ETL_CLEANSED ==> DWH_CLEANSED

    DWH_CLEAN -.-> OLAP_QUERIES
    DWH_CLEANSED -.-> OLAP_QUERIES
    OLAP_QUERIES -.-> OLAP_REPORT
```

---

## 📂 3. Struktur Direktori Repositori

```text
UTS&UAS/
├── DBMS/
│   ├── oltp/
│   │   ├── dump/
│   │   │   ├── table/                                # DDL 10 Tabel OLTP (grabmart_now)
│   │   │   └── data/                                 # Direktori Dump Data Masif (di-ignore Git)
│   │   ├── DB-RUN-ME.py                              # Generator Data Masif OLTP (1.68M+ baris, Seed 2026)
│   │   └── DIRTY-INJECT.sql                          # Skrip Injeksi 16 Anomali Data ke grabmart_now_dirty
│   │
│   ├── dwh/
│   │   ├── clean/                                    # [SPEKTRUM 1] PIPELINE DWH BERSIH
│   │   │   ├── dump/
│   │   │   │   ├── table/                            # DDL Star Schema Clean
│   │   │   │   └── data/                             # Berkas Dump DWH Clean
│   │   │   └── DWH-RUN-ME.py                         # Engine ETL Strict Filtering (grabmart_now_dwh)
│   │   │
│   │   ├── swamp/                                    # [SPEKTRUM 2] SIMULATOR DATA SWAMP
│   │   │   ├── dump/
│   │   │   │   ├── table/                            # DDL Star Schema Swamp
│   │   │   │   └── data/                             # Berkas Dump DWH Swamp
│   │   │   └── DWH-RUN-ME.py                         # Engine ETL Weak Filtering (grabmart_now_dwh_swamp)
│   │   │
│   │   └── cleansed/                                 # [SPEKTRUM 3] PIPELINE ENTERPRISE CLEANSING
│   │       ├── dump/
│   │       │   └── table/                            # DDL DWH Cleansed + Staging + Karantina + Audit
│   │       ├── DWH-RUN-ME.py                         # Engine ETL Enterprise Cleansing (grabmart_now_dwh_cleansed)
│   │       └── README.md                             # Dokumentasi Teknis Aturan Pembersihan
│   │
│   └── analytics/
│       ├── olap_queries.sql                          # 7 Kueri Analitis OLAP Tingkat Lanjut (SQL)
│       └── ANALISIS_OLAP.md                          # Laporan Hasil Eksekusi & Wawasan Manajerial
│
├── docs/
│   ├── 2505551131_2505551102_2505551130_Laporan UAS Pangkalan Data (B).docx  # Laporan Akhir UAS
│   ├── pdm_grabmart_now.drawio                       # Diagram PDM Draw.io (OLTP)
│   ├── pdm_grabmart_now_dwh.drawio                   # Diagram PDM Draw.io (DWH)
│   ├── pdm_grabmart_now_dwh_cleansed.drawio          # Diagram PDM Draw.io (DWH Cleansed)
│   └── png/
│       ├── pdm_grabmart_now.png                      # Ekspor PNG PDM OLTP
│       └── pdm_grabmart_now_dwh_cleansed.png         # Ekspor PNG PDM DWH Cleansed
│
├── .gitignore                                        # Konfigurasi Ignored Large Data Dumps
└── README.md                                         # Dokumentasi Utama Proyek
```

---

## 🗄️ 4. Basis Data Operasional (OLTP — `grabmart_now` & `grabmart_now_dirty`)

Basis data operasional dinormalisasi penuh ke standar **Third Normal Form (3NF)** dengan 10 tabel relasional untuk menjamin konsistensi transaksi pesanan kilat, pelacakan inventaris FEFO, serta telemetri suhu tas kurir.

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

### Rincian 10 Tabel OLTP:
1. **`dark_stores`** (15 baris): Hub pemenuhan barang instan di area Denpasar, Badung, Gianyar, Tabanan, Klungkung, dan Singaraja.
2. **`product_categories`** (8 baris): Klasifikasi barang beserta batas suhu aman (`ambient`: 20.0°C–30.0°C, `chilled`: 2.0°C–8.0°C, `frozen`: -20.0°C s/d -18.0°C).
3. **`products`** (73 SKU): Master barang kebutuhan harian (`sku`, `cost_price`, `selling_price`, `shelf_life_days`).
4. **`customers`** (25.000 baris): Pengguna platform di area Bali (`full_name`, `email`, `phone_number`, koordinat GPS).
5. **`couriers`** (600 kurir): Armada pengantar motor listrik (EV) & standar dengan tas termal (`thermal_chilled`, `thermal_frozen`, `standard`).
6. **`inventory_batches`** (~27.000 batch): Manajemen stok FEFO berindeks `idx_fefo_expiry` mencatat `received_date` dan `expiry_date`.
7. **`orders`** (250.000 transaksi): Header pesanan dengan distribusi status: **90% `delivered` (225.024)**, **5% `cancelled` (12.533)**, **2% `dispatched` (5.014)**, **2% `picking` (4.884)**, **1% `pending` (2.545)**.
8. **`order_items`** (1.000.465 baris): Rincian 2–6 item per pesanan belanja, terikat langsung ke `batch_id` FEFO.
9. **`delivery_logs`** (250.000 baris): Audit waktu kronologis (*placed ➔ picking ➔ packed ➔ picked ➔ delivered*), jarak tempuh km, dan sensor suhu tas kurir.
10. **`spoilage_logs`** (8.000 insiden): Catatan kerugian bahan rusak/basi (`expired`, `temperature_abuse`, `damaged_packaging`, `pest_contamination`) senilai **Rp 1.658.493.000,00**.

---

## 🧪 5. Simulasi Anomali Data Mentah (`DIRTY-INJECT.sql`)

Untuk menguji keandalan pipeline pembersihan (*data cleansing*), skrip [`DBMS/oltp/DIRTY-INJECT.sql`] menyuntikkan **16 jenis kotoran operasional** secara deterministik ke dalam `grabmart_now_dirty`:

| Kode | Kategori Masalah | Contoh Anomali yang Disuntikkan |
|:---:|:---|:---|
| **D01–D02** | Format Teks Nama | Nama pelanggan huruf besar semua + spasi berlebih (`'  WAYAN PRATAMA  '`), huruf kecil + spasi ganda. |
| **D03–D04** | Format Telepon & Email | Nomor HP berformat lokal `08xx` (bukan `+628xx`), email UPPERCASE. |
| **D05** | Inkonsistensi Kota | Nama kota tidak baku (misal: `"denpasar"` huruf kecil atau `" GIANYAR "` berlebih spasi). |
| **D06** | Inkonsistensi Matematika | Nilai `total_amount` diubah berselisih +Rp 5.000 dari subtotal + ongkir - diskon. |
| **D07** | Anomali Waktu Masa Depan | Tanggal pesanan `created_at` melonjak ke 3 tahun mendatang (di luar rentang 2020–2025). |
| **D08–D10** | Kuantitas & Harga Ilegal | Kuantitas negatif (`quantity = -2`), kuantitas nol, dan harga satuan nol. |
| **D11** | Outlier Sensor Suhu | Suhu tas kurir melonjak ekstrem akibat error sensor: **`999.0°C`** dan **`-99.0°C`**. |
| **D12–D13** | Kerusakan Kronologis & NULL | Pesanan diterima sebelum dipesan (`delivered_at < placed_at`), atau pesanan `delivered` tanpa `delivered_at`. |
| **D14–D15** | Integritas Referensial (Orphan) | Pesanan menunjuk ID pelanggan fiktif (`customer_id = 9999999`) atau `batch_id` fiktif. |
| **D16** | Duplikasi Transaksi | Baris belanjaan terduplikasi ganda (*double insert*). |

---

## 📊 6. Komparasi Tiga Spektrum Data Warehouse (DWH)

| Dimensi Evaluasi | 1. Clean DWH (`grabmart_now_dwh`) | 2. Data Swamp (`grabmart_now_dwh_swamp`) | 3. Cleansed DWH (`grabmart_now_dwh_cleansed`) |
| :--- | :--- | :--- | :--- |
| **Database Sumber** | `grabmart_now` (OLTP Murni) | `grabmart_now` (OLTP Murni) | `grabmart_now_dirty` (OLTP Terinjeksi 16 Anomali) |
| **Penyaringan Status** | **Strict Gate:** Hanya `order_status = 'delivered'` | **Weak/None:** Semua status diserap mentah-mentah | **Staging Gate:** Disaring & divalidasi di `stg_order_lines` |
| **Total Baris Fakta Order** | **900.453 baris** | **1.000.465 baris** (+100.012 baris polusi) | **897.047 baris** (3.998 baris ditolak ke karantina) |
| **Fakta Limbah (`spoilage`)** | **8.000 baris** | **8.000 baris** | **8.000 baris** (Rp 1.658.493.000,00) |
| **Integritas Omzet** | **Rp 54.952.924.000,00** (Kas Riil) | **Rp 61.037.770.000,00** (+Rp 6,08M Ghost Revenue) | **Rp 54.985.600.000,00** (Rekonsiliasi Staging = Dimuat + Ditolak) |
| **Metrik Durasi NULL** | **0 baris NULL** | **100.012 baris bernilai NULL** | **0 baris NULL** (Baris waktu invalid dikarantina) |
| **The SLA Paradox** | Tidak terjadi | Terjadi (12.533 pesanan batal dianggap on-time) | Ditangkal oleh aturan validasi `V02` & `V03` |
| **Penanganan Orphan** | Terjamin oleh FK OLTP | Membiarkan relasi longgar | Diarahkan ke **Unknown Member (`key = -1`)** |
| **Audit & Logging** | Rekonsiliasi Matematika | Laporan diagnostik polusi data | `etl_cleansing_log`, `etl_rejected_rows`, `etl_audit_log` (**25/25 PASS**) |

### Hasil Pengujian Aktual `grabmart_now_dwh_cleansed` (`RUN-20261204-025604`):
- **Waktu Eksekusi Pipeline**: **7 menit 4 detik** (6 tahap: Setup, Profiling, Load Dimensi, Staging & Cleansing, Load Fakta, Audit Otomatis).
- **Tabel Dimensi Terkonformasi (6 tabel)**: `dim_date` (2.192 hari), `dim_time` (1.440 menit), `dim_dark_store`, `dim_customer` (25.001 baris termasuk Unknown Member `-1`), `dim_courier` (termasuk Unknown Member `-1`), dan `dim_product` (SCD Type 2).
- **Tabel Fakta (2 tabel)**: `fact_order_fulfillment` (**897.047 baris**) dan `fact_inventory_spoilage` (**8.000 baris**).
- **Tabel Metadata ETL (3 tabel)**: `etl_cleansing_log`, `etl_rejected_rows` (**3.998 baris dikarantina**), dan `etl_audit_log` (**25 pemeriksaan otomatis — seluruhnya PASS** dengan 0 anomali tersisa dan 0 *orphan key*).

---

## 📈 7. Kueri Analitis OLAP (Business Intelligence)

Database DWH menyediakan **7 kueri analitis tingkat lanjut** pada [`DBMS/analytics/olap_queries.sql`] beserta pembahasan manajerial lengkap pada [`DBMS/analytics/ANALISIS_OLAP.md`]:

| No | Kueri Analitis | Teknik SQL Tingkat Lanjut | Pertanyaan Bisnis Manajerial |
|:---:|:---|:---|:---|
| **1** | **Tren Finansial & YoY Growth** | `CTE`, `LAG() OVER()`, `SUM()` | Mengukur tren omzet, COGS, laba kotor, dan pertumbuhan tahunan 2020–2025. |
| **2** | **Audit SLA Keterlambatan ($\le 30$ Menit)** | `DENSE_RANK()`, Conditional Aggregation | Mengetahui toko mikro terburuk dan mendeteksi *bottleneck* gudang (*picking*) vs jalan (*courier*). |
| **3** | **Audit Rantai Dingin (*Cold Chain*)** | Telemetry Filtering, Group Aggregations | Mengukur tingkat kebocoran suhu es krim/daging berdasarkan jenis tas kurir dan armada. |
| **4** | **Analisis Limbah Makanan & FEFO** | Multi-Dim Join, Preventable Loss Ratio | Menghitung kerugian rupiah akibat kedaluwarsa vs kelalaian operasional gudang. |
| **5** | **Segmentasi Pelanggan RFM** | `NTILE(4) OVER()`, Scoring Partisi | Mengelompokkan pelanggan ke kuadran *Champions*, *Loyal*, *At Risk*, dan *Hibernating*. |
| **6** | **Peringkat Kinerja Kurir (*Leaderboard*)** | `DENSE_RANK() OVER (PARTITION BY store)` | Meranking kurir terbaik dengan tingkat ketepatan waktu (*on-time rate*) tertinggi per hub. |
| **7** | **Pola Jam Sibuk (*Hourly Rush Heatmap*)** | Time-bucket Grouping, Average Basket Size | Mengetahui jam puncak (*peak hour*) belanja untuk manajemen jadwal shift kerja gudang. |

---

## 🚀 8. Panduan Menjalankan Proyek (Quickstart)

### 1. Prasyarat Lingkungan
- **MySQL Server 8.0+** / MariaDB aktif pada port `3306` (User: `root`, Password default: `""`).
- **Python 3.10 – 3.13** dengan virtual environment (`.venv`) yang memiliki `pymysql` dan `faker`.

### 2. Eksekusi Generator Data Masif (OLTP)
```powershell
python DBMS/oltp/DB-RUN-ME.py
```

### 3. (Opsional) Injeksi Data Kotor ke `grabmart_now_dirty`
```powershell
# Pastikan database grabmart_now_dirty sudah dibuat dan terisi data awal
mysql -u root -p grabmart_now_dirty < DBMS/oltp/DIRTY-INJECT.sql
```

### 4. Eksekusi Pipeline ETL Engine
- **Mode Clean Warehouse (`grabmart_now_dwh`)**:
  ```powershell
  python DBMS/dwh/clean/DWH-RUN-ME.py
  ```
- **Mode Data Swamp Simulator (`grabmart_now_dwh_swamp`)**:
  ```powershell
  python DBMS/dwh/swamp/DWH-RUN-ME.py
  ```
- **Mode Cleansed Enterprise (`grabmart_now_dwh_cleansed`)**:
  ```powershell
  python DBMS/dwh/cleansed/DWH-RUN-ME.py
  ```

### 5. Eksekusi Kueri Analitik
Buka [`DBMS/analytics/olap_queries.sql`] di DBeaver / MySQL Workbench, arahkan ke target database (`grabmart_now_dwh`, `grabmart_now_dwh_swamp`, atau `grabmart_now_dwh_cleansed`), lalu jalankan kueri 1 s/d 7.

---

<p align="center">
  <b>Universitas Udayana • Fakultas Teknik • Program Studi Sarjana Teknologi Informasi</b><br/>
  <i>Tugas UAS Pangkalan Data (Kelas B) — 2026</i>
</p>
