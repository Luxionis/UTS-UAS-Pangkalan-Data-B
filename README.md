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

## 📌 1. Ringkasan Proyek

Repositori branch **`UAS`** ini memuat implementasi *end-to-end* arsitektur basis data untuk platform **GrabMart Now** (*Quick Commerce* belanja instan kebutuhan harian bergaransi $\le 30$ menit). 

Fokus teknis proyek mencakup:
1. **Sistem Operasional (OLTP)**: 
   - Database `grabmart_now` (10 tabel 3NF) yang mengelola transaksi toko mikro (*Dark Stores*), kurir, alokasi stok **FEFO (*First Expired, First Out*)**, kepatuhan suhu dingin (*Cold Chain*), serta log limbah/kerugian (*Spoilage*).
   - Skrip injeksi anomali operasional `DIRTY-INJECT.sql` pada `grabmart_now_dirty` untuk mensimulasikan 16 jenis kotoran data nyata (*real-world dirty data*).
2. **Gudang Data Analitis (DWH) — Tiga Spektrum Pipeline ETL**:
   - **Mode Clean (`grabmart_now_dwh`)**: Pipeline ETL standar industri dengan *strict filtering* (hanya transaksi sukses `delivered`), menghasilkan omzet kas riil 100% dan bebas nilai `NULL`.
   - **Mode Data Swamp (`grabmart_now_dwh_swamp`)**: Simulasi kegagalan ETL akibat *weak filtering* yang menyerap transaksi batal, memicu **Ghost Revenue Rp 6,08 Miliar** dan anomali **The SLA Paradox**.
   - **Mode Cleansed Enterprise (`grabmart_now_dwh_cleansed`)**: Pipeline ETL tingkat lanjut dengan *Staging Area*, tabel karantina baris rusak (`etl_rejected_rows`), *Audit Trail Logging* (`etl_cleansing_log`), dan penanganan *Kimball Unknown Member* (`customer_key = -1`).
3. **Data Seeder Masif & Deterministik**: Skrip generator berbasis Python yang menginjeksi **~1.685.000+ baris data transaksi (2020–2025)** dengan output yang dijamin **100% identik di setiap perangkat** menggunakan seed konstan `2026`.
4. **Analitik Tingkat Lanjut (OLAP)**: 7 kueri SQL analitis kompleks (Window Functions, CTE, Partisi) serta dokumen studi komparasi empiris [`DWH_COMPARISON_CONTEXT.md`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DWH_COMPARISON_CONTEXT.md).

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
        ETL_SWAMP["<b>2. Data Swamp Simulator</b><br/>(swamp/DWH-RUN-ME.py)<br/>• Weak Filtering (Semua Status Diserap)<br/>• Ghost Revenue (+Rp 6.08 Miliar)<br/>• The SLA Paradox (Batal = On-Time)"]
        ETL_CLEANSED["<b>3. Enterprise Cleansing ETL</b><br/>(cleansed/DWH-RUN-ME.py)<br/>• Staging Area: stg_order_lines<br/>• Karantina: etl_rejected_rows<br/>• Audit Log: etl_cleansing_log<br/>• Unknown Member: customer_key = -1"]
    end

    subgraph TARGETS ["📊 Gudang Data Multi-Model (Star Schema)"]
        direction TB
        DWH_CLEAN[("<b>grabmart_now_dwh</b><br/>Star Schema Bersih & Audit-Ready<br/>(900.453 Baris Fakta)")]
        DWH_SWAMP[("<b>grabmart_now_dwh_swamp</b><br/>Data Swamp Terpolusi<br/>(1.000.465 Baris Fakta)")]
        DWH_CLEANSED[("<b>grabmart_now_dwh_cleansed</b><br/>Star Schema Tervalidasi Enterprise<br/>(Tabel Fakta + Log Karantina)")]
    end

    subgraph BI ["📈 Konsumsi Analitis & Pelaporan (OLAP)"]
        direction LR
        OLAP_QUERIES["7 Advanced OLAP Queries<br/>(olap_queries.sql)"]
        COMPARE_DOC["Komparasi Clean vs Swamp<br/>(DWH_COMPARISON_CONTEXT.md)"]
        POWERBI["Power BI / Streamlit Dashboard<br/>(Presentation Layer)"]
    end

    OLTP_CLEAN ==> ETL_CLEAN ==> DWH_CLEAN
    OLTP_CLEAN ==> ETL_SWAMP ==> DWH_SWAMP
    OLTP_DIRTY ==> ETL_CLEANSED ==> DWH_CLEANSED

    DWH_CLEAN -.-> OLAP_QUERIES
    DWH_SWAMP -.-> COMPARE_DOC
    DWH_CLEANSED -.-> POWERBI
```

---

## 📂 3. Struktur Direktori Lengkap `/DBMS`

```text
UTS&UAS/
├── DBMS/
│   ├── oltp/
│   │   ├── dump/
│   │   │   ├── table/
│   │   │   │   └── ddl_grabmart_now.sql              # DDL & Skema 10 Tabel OLTP (grabmart_now)
│   │   │   └── data/                                 # Direktori Dump Data Masif (>100MB, via Releases)
│   │   ├── DB-RUN-ME.py                              # Generator Data Masif OLTP (1.68M+ baris, Seed 2026)
│   │   └── DIRTY-INJECT.sql                          # Skrip Injeksi 16 Kotoran Data ke grabmart_now_dirty
│   │
│   ├── dwh/
│   │   ├── clean/                                    # [SPEKTRUM 1] PIPELINE DWH BERSIH
│   │   │   ├── dump/
│   │   │   │   ├── table/
│   │   │   │   │   └── ddl_grabmart_now_dwh.sql      # DDL 8 Tabel Star Schema Clean
│   │   │   │   └── data/                             # Berkas Dump Berdata DWH Clean
│   │   │   └── DWH-RUN-ME.py                         # Engine ETL Strict Filtering (Target: grabmart_now_dwh)
│   │   │
│   │   ├── swamp/                                    # [SPEKTRUM 2] SIMULATOR DATA SWAMP
│   │   │   ├── dump/
│   │   │   │   ├── table/
│   │   │   │   │   └── ddl_grabmart_now_dwh_swamp.sql# DDL 8 Tabel Star Schema Swamp
│   │   │   │   └── data/                             # Berkas Dump Berdata DWH Swamp
│   │   │   └── DWH-RUN-ME.py                         # Engine ETL Weak Filtering (Target: grabmart_now_dwh_swamp)
│   │   │
│   │   └── cleansed/                                 # [SPEKTRUM 3] PIPELINE ENTERPRISE CLEANSING
│   │       ├── dump/
│   │       │   └── table/
│   │       │       └── ddl_grabmart_now_dwh_cleansed.sql # DDL DWH Cleansed + Staging + Karantina
│   │       ├── DWH-RUN-ME.py                         # Engine ETL Enterprise Cleansing (Target: grabmart_now_dwh_cleansed)
│   │       └── README.md                             # Dokumentasi Teknis Aturan Pembersihan C01 - F03
│   │
│   ├── analytics/
│   │   ├── olap_queries.sql                          # 7 Kueri Analitis OLAP Tingkat Lanjut (SQL)
│   │   └── ANALISIS_OLAP.md                          # Laporan Komprehensif Hasil Eksekusi & Wawasan Manajerial
│   │
│   ├── pdm_grabmart_now.drawio                       # Diagram PDM Draw.io (OLTP & DWH Multi-page)
│   └── pdm_grabmart_now_dwh.drawio                   # Diagram PDM Draw.io (Khusus DWH Galaxy Schema)
│
├── DWH_COMPARISON_CONTEXT.md                         # Dokumen Konteks Komparasi Master Clean vs Swamp
├── .gitignore                                        # Konfigurasi Ignored Large Data Dumps (>100MB)
└── README.md                                         # Dokumentasi Resmi Proyek UAS
```

---

## 🗄️ 4. Bedah Mendalam Database OLTP (`grabmart_now`)

Database operasional `grabmart_now` dinormalisasi penuh ke standar **Third Normal Form (3NF)** untuk menjamin konsistensi data transaksi pesanan kilat, pelacakan inventaris, dan telemetri suhu tas kurir.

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

1. **`dark_stores`** (15 baris): Hub pemenuhan barang instan di area Denpasar, Badung, Gianyar, Tabanan, Klungkung, dan Singaraja (`store_id`, `store_code`, `city`, `district`, `max_storage_volume_m3`, `latitude`, `longitude`).
2. **`product_categories`** (8 baris): Menentukan klasifikasi barang dan batas suhu aman:
   - `ambient`: 20.0°C s/d 30.0°C (Sembako, biskuit, perawatan tubuh).
   - `chilled`: 2.0°C s/d 8.0°C (Sayur, buah segar, susu pasteurisasi, yogurt).
   - `frozen`: -20.0°C s/d -18.0°C (Daging sapi, ayam fillet, seafood, nugget, es krim).
3. **`products`** (73 SKU): Master barang kebutuhan harian (`sku`, `cost_price`, `selling_price`, `shelf_life_days`).
4. **`customers`** (25.000 baris): Pengguna platform unik di area Bali (`full_name`, `email`, `phone_number`, koordinat GPS).
5. **`couriers`** (600 kurir): Armada pengantar motor listrik (EV) & standar dengan tas termal (`thermal_chilled`, `thermal_frozen`, `standard`).
6. **`inventory_batches`** (~27.000 batch): Manajemen stok FEFO berindeks `idx_fefo_expiry` mencatat `received_date` dan `expiry_date`.
7. **`orders`** (250.000 transaksi): Header pesanan dengan status operasional: **90% delivered (225.024), 5% cancelled (12.533), 2% dispatched (5.014), 2% picking (4.884), 1% pending (2.545)**.
8. **`order_items`** (1.000.465 baris): Rincian 2–6 item per pesanan belanja, terikat langsung ke `batch_id` FEFO.
9. **`delivery_logs`** (250.000 baris): Audit waktu kronologis (*placed ➔ picking ➔ packed ➔ picked ➔ delivered*), jarak tempuh km, dan sensor suhu tas kurir.
10. **`spoilage_logs`** (8.000 insiden): Catatan kerugian bahan rusak/basi (`expired`, `temperature_abuse`, `damaged_packaging`, `pest_contamination`).

---

## 🧪 5. Simulasi Anomali Data Mentah (`DIRTY-INJECT.sql`)

Untuk menguji keandalan pipeline pembersih (*data cleansing*), skrip [`DBMS/oltp/DIRTY-INJECT.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/oltp/DIRTY-INJECT.sql) menyuntikkan **16 jenis kotoran operasional** secara deterministik ke dalam database `grabmart_now_dirty`:

| Kode | Kategori Masalah | Contoh Anomali yang Disuntikkan |
|:---:|:---|:---|
| **D01–D02** | Format Teks Nama | Nama pelanggan huruf besar semua + spasi berlebih (`'  WAYAN PRATAMA  '`), huruf kecil + spasi ganda. |
| **D03–D04** | Format Telepon & Email | Nomor HP berformat lokal `08xx` (bukan `+628xx`), email UPPERCASE. |
| **D05** | Inkonsistensi Kota | Nama kota tidak baku (misal: `"denpasar"` huruf kecil atau `" GIANYAR "` berlebih spasi). |
| **D06** | Inkonsistensi Matematika | Nilai `total_amount` diubah berselisih +Rp 5.000 dari subtotal + ongkir - diskon. |
| **D07** | Anomali Waktu Masa Depan | Tanggal pesanan `created_at` melonjak ke 3 tahun mendatang (di luar rentang 2020–2025). |
| **D08–D10** | Kuantitas & Harga Ilegal | Kuantitas negatif (`quantity = -2`), kuantitas nol, dan harga satuan nol. |
| **D11** | Outlier Sensor Suhu | Suhu tas kurir melonjak ekstrem akibat error sensor: **`999.0°C`** dan **`-99.0°C`**. |
| **D12–D13** | Kerusakan Kronologis & NULL | Pesanan diterima sebelum dipesan (`delivered_at < placed_at`), atau pesanan delivered tanpa tanggal delivered. |
| **D14–D15** | Integritas Referensial (Orphan)| Pesanan menunjuk ID pelanggan fiktif (`customer_id = 9999999`) atau batch fiktif. |
| **D16** | Duplikasi Transaksi | Baris belanjaan terduplikasi ganda (*double insert*). |

---

## 📊 6. Bedah Tiga Spektrum Data Warehouse (DWH)

Proyek ini menghadirkan tiga arsitektur DWH untuk membandingkan efektivitas rekayasa data secara nyata:

```mermaid
flowchart LR
    subgraph S1 ["1. Clean DWH (Star Schema)"]
        DWH1[("grabmart_now_dwh")]
        M1["• 900.453 Baris Fakta<br/>• Realized Sales Rp 54,95 Miliar<br/>• Zero-NULL Duration<br/>• Strict Cleansing Gate"]
    end

    subgraph S2 ["2. Data Swamp (Polusi Data)"]
        DWH2[("grabmart_now_dwh_swamp")]
        M2["• 1.000.465 Baris Fakta<br/>• Ghost Revenue Rp 6,08 Miliar<br/>• 100.012 Baris NULL<br/>• The SLA Paradox (Batal = Tepat Waktu)"]
    end

    subgraph S3 ["3. Cleansed DWH (Enterprise)"]
        DWH3[("grabmart_now_dwh_cleansed")]
        M3["• Staging: stg_order_lines<br/>• Karantina: etl_rejected_rows<br/>• Audit Log: etl_cleansing_log<br/>• Unknown Member: customer_key = -1"]
    end
```

### Matriks Komparasi Karakteristik Tiga DWH:

| Dimensi Evaluasi | 1. Clean DWH (`grabmart_now_dwh`) | 2. Data Swamp (`grabmart_now_dwh_swamp`) | 3. Cleansed DWH (`grabmart_now_dwh_cleansed`) |
| :--- | :--- | :--- | :--- |
| **Database Sumber** | `grabmart_now` (OLTP Murni) | `grabmart_now` (OLTP Murni) | `grabmart_now_dirty` (OLTP Terinjeksi) |
| **Penyaringan Status** | **Strict Gate:** Hanya `order_status = 'delivered'` | **Weak/None:** Semua status diserap mentah-mentah | **Staging Gate:** Disaring & divalidasi di `stg_order_lines` |
| **Total Baris Fakta** | **900.453 baris** | **1.000.465 baris** (+100.012 baris polusi) | **Baris tervalidasi lolos staging** |
| **Integritas Omzet** | **Rp 54.952.924.000,00** (Kas Riil) | **Rp 61.037.770.000,00** (+Rp 6,08M Ghost Revenue) | **Rp 54.952.924.000,00** (Bebas Ghost Revenue) |
| **Metrik Durasi NULL** | **0 baris NULL (100% Bersih)** | **100.012 baris bernilai NULL** | Baris waktu invalid ditolak ke karantina |
| **The SLA Paradox** | Tidak terjadi (Evaluasi objektif) | Terjadi (12.533 pesanan batal dianggap on-time) | Ditangkal oleh aturan validasi V02 & V03 |
| **Penanganan Orphan** | Terjamin oleh FK OLTP | Membiarkan relasi longgar | Diarahkan ke **Unknown Member (`key = -1`)** |
| **Audit & Logging** | Rekonsiliasi Matematika OLTP vs DWH | Laporan diagnostik polusi data | `etl_cleansing_log` & `etl_rejected_rows` |

---

## ⚡ 7. Bedah Teknis Skrip Seeder Masif (`DB-RUN-ME.py`)

Skrip [`DBMS/oltp/DB-RUN-ME.py`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/oltp/DB-RUN-ME.py) adalah engine otomatis untuk sintesis dan injeksi data masif ke database OLTP `grabmart_now`:
- **Prinsip Deterministik (`RANDOM_SEED = 2026`)**: Menghasilkan deret angka, nama pelanggan, invoice, dan transaksi yang **100% identik di setiap perangkat**.
- **Validator Checkup & Safety Locks**: Memindai status seluruh 10 tabel sebelum eksekusi dan menyediakan menu konfirmasi ganda (*safe truncate vs append*).
- **High-Performance Multi-Row Chunking**: Menginjeksi **1.685.000+ baris data hanya dalam ~60–120 detik** dengan konsumsi memori rendah (~150 MB RAM).

---

## 📈 8. Kueri Analitis OLAP (Business Intelligence)

Database DWH menyediakan **7 kueri analitis tingkat lanjut** untuk menjawab pertanyaan manajerial eksekutif:

> 📖 **Dokumentasi Lengkap & Analisis Bisnis**: [`DBMS/analytics/ANALISIS_OLAP.md`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/ANALISIS_OLAP.md)  
> 🔬 **Studi Komparasi Empiris Clean vs Swamp**: [`DWH_COMPARISON_CONTEXT.md`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DWH_COMPARISON_CONTEXT.md)  
> 📜 **Katalog Kueri SQL Siap Eksekusi**: [`DBMS/analytics/olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql)

| No | Kueri Analitis | Teknik SQL Tingkat Lanjut | Pertanyaan Bisnis Manajerial |
|:---:|:---|:---|:---|
| **1** | **Tren Finansial & YoY Growth** | `CTE`, `LAG() OVER()`, `SUM()` | Mengukur tren omzet, COGS, laba kotor, dan pertumbuhan tahunan 2020–2025. |
| **2** | **Audit SLA Keterlambatan (≤ 30 Menit)** | `DENSE_RANK()`, Conditional Aggregation | Mengetahui toko mikro terburuk dan mendeteksi bottleneck di gudang (*picking*) vs jalan (*courier*). |
| **3** | **Audit Rantai Dingin (*Cold Chain*)** | Telemetry Filtering, Group Aggregations | Mengukur tingkat kebocoran suhu es krim/daging berdasarkan jenis tas kurir dan armada. |
| **4** | **Analisis Limbah Makanan & FEFO** | Multi-Dim Join, Preventable Loss Ratio | Menghitung kerugian rupiah akibat kedaluwarsa vs kelalaian operasional gudang. |
| **5** | **Segmentasi Pelanggan RFM** | `NTILE(4) OVER()`, Scoring Partisi | Mengelompokkan pelanggan ke kuadran *Champions*, *Loyal*, *At Risk*, dan *Hibernating*. |
| **6** | **Peringkat Kinerja Kurir (*Leaderboard*)** | `DENSE_RANK() OVER (PARTITION BY store)` | Meranking kurir terbaik dengan tingkat ketepatan waktu (*on-time rate*) tertinggi per hub. |
| **7** | **Pola Jam Sibuk (*Hourly Rush Heatmap*)** | Time-bucket Grouping, Average Basket Size | Mengetahui jam puncak (*peak hour*) belanja untuk manajemen jadwal shift kerja gudang. |

---

## 🚀 9. Panduan Menjalankan Proyek (Quickstart)

### 1. Prasyarat Lingkungan
- MySQL Server 8.0+ / MariaDB aktif pada port `3306` (User: `root`, Password default: `""`).
- Python versi 3.10 s/d 3.13 dengan virtual environment (`.venv`).

### 2. Eksekusi Generator Data Masif (OLTP)
Jalankan generator data transaksional murni:
```powershell
python DBMS/oltp/DB-RUN-ME.py
```

### 3. (Opsional) Injeksi Data Kotor ke `grabmart_now_dirty`
Jika ingin menguji pipeline pembersihan Enterprise (*Cleansed DWH*):
```powershell
# 1. Pastikan database grabmart_now_dirty sudah dibuat di MySQL
# 2. Jalankan skrip injeksi kotoran:
mysql -u root -p grabmart_now_dirty < DBMS/oltp/DIRTY-INJECT.sql
```

### 4. Eksekusi Pipeline ETL Engine (Pilih Spektrum yang Diinginkan)

#### A. Mode Clean Warehouse (Standard Industry)
```powershell
python DBMS/dwh/clean/DWH-RUN-ME.py
```
*(Menghasilkan `grabmart_now_dwh` yang bersih 100%, omzet riil Rp 54,95 Miliar).*

#### B. Mode Data Swamp Simulator (Bahan Uji Komparasi)
```powershell
python DBMS/dwh/swamp/DWH-RUN-ME.py
```
*(Menghasilkan `grabmart_now_dwh_swamp` terpolusi, Ghost Revenue Rp 6,08 Miliar).*

#### C. Mode Cleansed Enterprise (Staging + Karantina Baris)
```powershell
python DBMS/dwh/cleansed/DWH-RUN-ME.py
```
*(Menghasilkan `grabmart_now_dwh_cleansed` dengan tabel karantina `etl_rejected_rows` dan audit log).*

### 5. Eksekusi Kueri Analitik
Buka berkas [`DBMS/analytics/olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql) di DBeaver / MySQL Workbench, arahkan ke target database yang diinginkan (`grabmart_now_dwh`, `grabmart_now_dwh_swamp`, atau `grabmart_now_dwh_cleansed`), lalu eksekusi kueri 1 s/d 7.

---

## 👥 10. Aturan Repositori & Workflow Tim

> [!IMPORTANT]
> - **Branch `main` Readme-Only**: Branch `main` dikunci khusus dokumentasi portal utama repo. **Dilarang keras melakukan commit atau push kode tugas ke `main`**.
> - **Semua Progres di Branch `UAS`**: Seluruh pengerjaan fitur, skrip ETL, dan kueri analitik dikembangkan di branch `UAS`.

```bash
# Workflow Harian Anggota Tim:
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
