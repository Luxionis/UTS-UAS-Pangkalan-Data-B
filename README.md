# 🛒 GrabMart Now — Quick Commerce & Cold Chain Analytics
### Proyek Praktikum Pangkalan Data (Kelas B) • Universitas Udayana

<p align="left">
  <img src="https://img.shields.io/badge/Branch-UAS-blue?style=for-the-badge&logo=git" alt="Branch UAS" />
  <img src="https://img.shields.io/badge/Database-MySQL%208.0+-4479A1?style=for-the-badge&logo=mysql&logoColor=white" alt="MySQL" />
  <img src="https://img.shields.io/badge/Python-3.10%20--%203.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Architecture-Star%20Schema%20(Kimball)-orange?style=for-the-badge" alt="Kimball Star Schema" />
  <img src="https://img.shields.io/badge/Dataset-1.68M%2B%20Rows-success?style=for-the-badge" alt="Dataset Scale" />
</p>

---

## 📖 1. Latar Belakang & Domain Bisnis

**GrabMart Now** adalah layanan belanja kebutuhan harian instan (*Quick Commerce*) dengan jaminan pengiriman kilat (SLA ≤ 30 menit). Bisnis ini bergantung pada jaringan toko mikro (*Dark Stores*) yang tersebar di titik strategis perkotaan, sistem logistik rantai dingin (*Cold Chain Logistics*) untuk menjaga kesegaran bahan makanan, serta manajemen stok berbasis **FEFO (*First Expired, First Out*)**.

Tantangan utama dari model bisnis ini mencakup:
1. **Ketepatan SLA Pengiriman**: Memantau setiap tahapan *order lifecycle* (*picking*, *packing*, *dispatch*, hingga *delivery*).
2. **Integritas Rantai Dingin (*Cold Chain Compliance*)**: Memastikan produk *chilled* dan *frozen* tetap berada di ambang batas suhu aman selama perjalanan kurir.
3. **Pengendalian Limbah Bahan Makanan (*Spoilage Control*)**: Mencegah dan melacak kerugian akibat produk kedaluwarsa atau rusak suhu.

Untuk menjawab tantangan tersebut, proyek pada branch **`UAS`** ini membangun **Arsitektur Data Ganda**:
- **Sistem Transaksional (OLTP)**: Database operasional `grabmart_now` untuk melayani transaksi kasir, kurir, dan pergerakan stok harian.
- **Gudang Data Analitis (DWH/OLAP)**: Database analitik `grabmart_now_dwh` berbasis *Star Schema* untuk Business Intelligence, pengukuran KPI, dan evaluasi performa bisnis multi-tahun (2020–2025).

---

## 🏛️ 2. Arsitektur Data & Alur Pipeline

Berikut adalah gambaran umum aliran data dari pencatatan transaksi di OLTP hingga pemodelan analitik di DWH:

```mermaid
flowchart LR
    subgraph OLTP ["🗄️ Sumber Data Operasional: grabmart_now (3NF)"]
        direction TB
        DS["Dark Stores & Couriers"]
        CAT["Katalog Produk & Kategori"]
        BAT["Batch Inventaris (FEFO)"]
        ORD["Pesanan & Order Items"]
        LOG["Log Pengiriman (SLA & Suhu)"]
        SPO["Log Limbah / Spoilage"]
    end

    subgraph ETL ["⚙️ Pipeline Engine (In-Development)"]
        direction TB
        EXT["Extract & Validate"] --> TRF["Transform & Enrich\n(KPI, SCD-2, SLA)"] --> LOD["Load ke Star Schema"]
    end

    subgraph DWH ["📊 Data Warehouse: grabmart_now_dwh (Star Schema)"]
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

## 📂 3. Struktur Direktori `/DBMS`

Seluruh artefak basis data proyek UAS tersimpan rapi dan terisolasi di dalam folder `DBMS`:

```text
UTS&UAS/
├── DBMS/
│   ├── oltp/
│   │   └── _localhost-2026_10_14_13_05_45-dump.sql   # DDL & Schema Database OLTP (grabmart_now)
│   ├── dwh/
│   │   └── _localhost-2026_10_14_13_11_17-dump.sql   # DDL & Schema Database DWH (grabmart_now_dwh)
│   └── RUN-ME.py                                     # Skrip Generator Data Masif (1.68M+ baris) & Validator
├── .gitignore
└── README.md                                         # Dokumentasi Proyek UAS
```

---

## 🗄️ 4. Spesifikasi Database OLTP (`grabmart_now`)

Database OLTP dinormalisasi secara ketat (3NF) dengan relasi *foreign key* dan *index* komprehensif yang memuat **10 tabel**:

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

### Ringkasan Tabel OLTP:
| # | Nama Tabel | Kategori | Penjelasan Bisnis & Atribut Utama |
|---|---|---|---|
| 1 | `dark_stores` | Master Hub | Gudang mikro perkotaan (kode store, kota, kecamatan, koordinat GPS, kapasitas volume m³). |
| 2 | `product_categories` | Master Katalog | Klasifikasi bahan belanjaan beserta batasan suhu penyimpanan (`ambient`, `chilled`, `frozen`). |
| 3 | `products` | Master Katalog | Katalog SKU produk, unit kemasan, harga beli (*cost*), harga jual, dan masa simpan (*shelf life*). |
| 4 | `customers` | Master Pengguna | Data pelanggan dengan email unik, nomor telepon unik, alamat pengiriman default, dan koordinat GPS. |
| 5 | `couriers` | Master Logistik | Armada kurir yang terikat pada *dark store*, jenis motor (standar/EV), dan tipe tas termal. |
| 6 | `inventory_batches` | Operasional Stok | **Sistem FEFO**: Batch penerimaan barang dengan tanggal masuk, tanggal kedaluwarsa, dan sisa stok. |
| 7 | `orders` | Transaksi Header | Header pesanan belanja (status: `pending` s/d `delivered`/`cancelled`), metode bayar, diskon, dan total tagihan. |
| 8 | `order_items` | Transaksi Detail | Rincian produk belanja yang **terhubung langsung ke `batch_id`** inventaris yang terpotong. |
| 9 | `delivery_logs` | Telemetri & SLA | Rangkaian waktu penanganan (*placed ➔ picking ➔ packed ➔ courier picked ➔ delivered*) dan telemetri suhu tas kurir. |
| 10 | `spoilage_logs` | Audit Limbah | Pencatatan barang terbuang per batch akibat kedaluwarsa, *temperature abuse*, kemasan rusak, atau hama. |

---

## 📊 5. Spesifikasi Database DWH (`grabmart_now_dwh`)

Gudang data dirancang menggunakan model dimensional **Star Schema (Kimball Methodology)** yang dioptimasi untuk kueri agregasi OLAP berkecepatan tinggi:

```mermaid
flowchart TD
    subgraph DWH_STAR ["⭐ Star Schema: grabmart_now_dwh"]
        FACT1["<b>fact_order_fulfillment</b><br/>• Metrik Finansial (Omzet, COGS, Laba, Diskon)<br/>• Durasi Picking & Delivery<br/>• Flag SLA Breach & Cold Chain Breach"]
        FACT2["<b>fact_inventory_spoilage</b><br/>• Kuantitas Limbah Rusak/Basi<br/>• Total Kerugian Biaya Inventaris<br/>• Remaining Shelf Life"]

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

### Komponen Dimensi (6 Tabel):
- **`dim_date`**: Kalender terperinci untuk analisis tren bulanan, musiman, dan pola belanja akhir pekan.
- **`dim_time`**: Dimensi waktu per menit untuk analisis jam sibuk (*Rush Hour*: pagi, makan siang, makan malam).
- **`dim_customer`**: Dimensi pelanggan dengan *Surrogate Key* (`customer_key`) dan pemetaan ke *Natural Key* OLTP.
- **`dim_courier`**: Dimensi kurir dengan denormalisasi nama dark store penugasan.
- **`dim_dark_store`**: Dimensi gudang dengan klasifikasi skala kapasitas (*Small, Medium, Large*).
- **`dim_product` (SCD Type 2)**: Melacak riwayat perubahan atribut produk dari waktu ke waktu via `row_effective_date`, `row_expired_date`, dan `is_current`.

### Komponen Fakta (2 Tabel):
1. **`fact_order_fulfillment`** (Granularitas: 1 baris per produk terjual per pesanan):
   - **Metrik Finansial**: `gross_sales_amount`, `cogs_amount`, `gross_profit_amount`, alokasi diskon, dan `net_sales_amount`.
   - **Metrik SLA & Waktu**: Durasi proses picking, durasi perjalanan kurir, total waktu fulfillment, dan flag `is_sla_breached` (jika > 30 menit).
   - **Metrik Kualitas**: Suhu tas pengantaran kurir dan flag `is_cold_chain_breached` (jika suhu produk dingin/beku melanggar ambang batas).
2. **`fact_inventory_spoilage`** (Granularitas: 1 baris per kejadian limbah barang):
   - **Metrik Kerugian**: Jumlah barang rusak, biaya kerugian finansial, sisa masa simpan (*shelf life remaining*), lama penyimpanan batch, dan flag `is_preventable_loss`.

---

## ⚡ 6. Generator Data Masif & Deterministik (`RUN-ME.py`)

Skrip [`DBMS/RUN-ME.py`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/RUN-ME.py) adalah engine otomatis untuk menginjeksi **~1,685,000+ baris data** ke database OLTP `grabmart_now`.

### 🎯 Fitur Unggulan Skrip:
1. **🔒 Data Deterministik (`RANDOM_SEED = 2026`)**:
   - Seluruh anggota tim dijamin menghasilkan **data yang 100% IDENTIK** (hingga angka rupiah dan desimalnya). Mau di-truncate atau di-run di laptop siapa pun, hasilnya selalu konsisten untuk analisa bersama.
2. **🛡️ Validator Checkup Otomatis**:
   - Mengecek `COUNT(*)` ke 10 tabel sebelum eksekusi untuk mencegah tumpang tindih data.
3. **📋 Menu Interaktif & Safety First**:
   - Pilihan aman: Mulai Generate (jika kosong), Truncate Bersih dengan konfirmasi ganda, Lanjut Insert (*Append*), atau Keluar.
4. **🚀 Performa Tinggi (Bulk Chunking)**:
   - Data dikirim dalam batch 5.000 baris per transaksi. Proses insert jutaan data selesai hanya dalam **~1-2 menit** dengan penggunaan RAM hemat (~150MB).
5. **🧠 Logika Bisnis Nyata**:
   - Siklus stok FEFO berkala (2020–2025).
   - Pola belanja realistis pada jam sibuk (*morning grocery*, *lunch*, *evening stock*).
   - Variasi keterlambatan SLA (7%) dan anomali kebocoran suhu rantai dingin (6%).

### ⚙️ Parameter Kontrol Terpusat:
```python
RANDOM_SEED = 2026               # Kunci acak: hasil 100% identik di semua laptop tim!
START_DATE = date(2020, 1, 1)    # Awal rentang waktu data
END_DATE = date(2025, 12, 31)    # Akhir rentang waktu data (6 tahun penuh)
NUM_CUSTOMERS = 25000            # Jumlah pelanggan unik
NUM_COURIERS = 600               # Jumlah kurir operasional
TARGET_ORDERS = 250000           # Jumlah transaksi pesanan (menghasilkan ~1.1M item)
TARGET_SPOILAGE = 8000           # Jumlah catatan log limbah/kerugian
SLA_BREACH_RATE = 0.07           # 7% pesanan terlambat (> 30 menit)
COLD_CHAIN_BREACH_RATE = 0.06    # 6% suhu tas kurir bocor/naik
CHUNK_SIZE = 5000                # Ukuran batch insert per transaksi DB
```

### 📈 Estimasi Distribusi Volume Data:
| Nama Tabel | Perkiraan Baris | Keterangan |
|---|---|---|
| `dark_stores` | 15 baris | Titik gudang mikro perkotaan Bali |
| `product_categories` | 8 baris | Klasifikasi suhu (Ambient, Chilled, Frozen) |
| `products` | 65 baris | Katalog SKU produk kebutuhan harian |
| `customers` | 25.000 baris | Data pelanggan unik |
| `couriers` | 600 baris | Armada kurir tas termal & motor EV |
| `inventory_batches` | ~27.000 baris | Siklus suplai stok berkala FEFO (2020-2025) |
| `orders` | **250.000 baris** | Transaksi pemesanan belanja instan |
| `order_items` | **~1.125.000 baris** | **Tabel Terbesar** (Rata-rata 4.5 item per order) |
| `delivery_logs` | **250.000 baris** | Milestone waktu pengiriman & sensor suhu |
| `spoilage_logs` | **8.000 baris** | Catatan barang basi/rusak di gudang |
| **TOTAL DATA** | **~1.685.000+ Baris** | **Skala Masif Siap Uji Performa DWH** |

---

## 🚀 7. Panduan Cepat Menjalankan Proyek (Quickstart)

Ikuti langkah-langkah berikut untuk menyiapkan dan menjalankan proyek di laptop Anda:

### Langkah 1: Pastikan MySQL Aktif
Pastikan service MySQL (melalui Laragon, XAMPP, atau MySQL Server lokal) sudah aktif pada port default `3306`.

### Langkah 2: Buat Database & Import Skema
Buka HeidiSQL, DBeaver, phpMyAdmin, atau MySQL CLI, lalu buat kedua database:
```sql
CREATE DATABASE IF NOT EXISTS grabmart_now;
CREATE DATABASE IF NOT EXISTS grabmart_now_dwh;
```
Impor file DDL dari folder `DBMS`:
1. File [`DBMS/oltp/_localhost-2026_10_14_13_05_45-dump.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/oltp/_localhost-2026_10_14_13_05_45-dump.sql) ➔ Impor ke database **`grabmart_now`**.
2. File [`DBMS/dwh/_localhost-2026_10_14_13_11_17-dump.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/dwh/_localhost-2026_10_14_13_11_17-dump.sql) ➔ Impor ke database **`grabmart_now_dwh`**.

### Langkah 3: Eksekusi Generator Data Masif
Buka terminal di root repository (pastikan virtual environment `.venv` aktif):
```powershell
# Jalankan dari root proyek:
python DBMS/RUN-ME.py

# Atau jika berada di dalam folder DBMS:
cd DBMS
python RUN-ME.py
```
> [!NOTE]
> Di Windows PowerShell, pastikan memanggil `python` (milik virtual environment `.venv`), bukan `py -3.13` (karena launcher `py` menjalankan Python global yang belum memiliki library `pymysql`).

### Langkah 4: Interaksi Menu Terminal
1. Skrip akan otomatis memindai seluruh 10 tabel dan menampilkan tabel status.
2. Jika database bersih, ketik `1` untuk langsung memulai proses injeksi.
3. Tunggu ~1-2 menit hingga proses pengisian data selesai secara otomatis.

---

## 👥 8. Aturan Kolaborasi Tim di Branch UAS

> [!IMPORTANT]
> - **Branch `main` Dibiarkan Bersih**: Hanya berisi dokumentasi portal utama repo. **Dilarang keras** melakukan push kode tugas langsung ke `main`.
> - **Seluruh Progres di Branch `UAS`**: Semua anggota tim bekerja, menguji kueri, dan mem-push fitur di branch `UAS`.

```bash
# Workflow Harian Anggota Tim:
git checkout UAS
git pull origin UAS

# Kerjakan fitur / kueri ETL...
git add .
git commit -m "feat: [deskripsi pekerjaan Anda]"
git push origin UAS
```

---

<p align="center">
  <b>Mata Kuliah Pangkalan Data (Kelas B) • Semester 3 • Universitas Udayana</b><br/>
  <i>Dikelola bersama oleh Tim Proyek UAS Pangkalan Data</i>
</p>
