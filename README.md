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

Repositori branch **`UAS`** ini memuat implementasi *end-to-end* sistem basis data untuk platform **GrabMart Now** (*Quick Commerce* belanja instan kebutuhan harian bergaransi ≤ 30 menit). 

Fokus teknis proyek mencakup:
1. **Sistem Operasional (OLTP)**: Database `grabmart_now` (10 tabel 3NF) yang mengelola transaksi toko mikro (*Dark Stores*), kurir, alokasi stok **FEFO (*First Expired, First Out*)**, kepatuhan suhu dingin (*Cold Chain*), serta log limbah/kerugian (*Spoilage*).
2. **Gudang Data Analitis (DWH/OLAP)**: Database `grabmart_now_dwh` berbasis **Kimball Star Schema** (6 dimensi termasuk *SCD Type 2* & 2 tabel fakta) untuk evaluasi metrik laba, SLA keterlambatan, dan anomali rantai dingin.
3. **Data Seeder Masif & Deterministik**: Skrip generator otomatis berbasis Python yang menginjeksi **~1,685,000+ baris data transaksi (2020–2025)** dengan output yang dijamin **100% identik di setiap perangkat**.

---

## 🏛️ 2. Arsitektur Data & Alur Pipeline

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

## 📂 3. Struktur Direktori `/DBMS`

```text
UTS&UAS/
├── DBMS/
│   ├── oltp/
│   │   ├── dump/
│   │   │   ├── table/
│   │   │   │   └── ddl_grabmart_now.sql              # DDL & Skema 10 Tabel OLTP (grabmart_now)
│   │   │   └── data/                                 # Berkas Dump Berdata OLTP (data_grabmart_now.sql)
│   │   └── DB-RUN-ME.py                              # Generator Data Masif OLTP (1.68M+ baris)
│   ├── dwh/
│   │   ├── clean/
│   │   │   ├── dump/
│   │   │   │   ├── table/
│   │   │   │   │   └── ddl_grabmart_now_dwh.sql      # DDL & Skema 8 Tabel DWH Clean (Star Schema)
│   │   │   │   └── data/                             # Berkas Dump Berdata DWH Clean
│   │   │   └── DWH-RUN-ME.py                         # Pipeline ETL Clean Engine (Strict Filtering -> grabmart_now_dwh)
│   │   ├── swamp/
│   │   │   ├── dump/
│   │   │   │   ├── table/
│   │   │   │   │   └── ddl_grabmart_now_dwh_swamp.sql# DDL & Skema 8 Tabel DWH Swamp
│   │   │   │   └── data/                             # Berkas Dump Berdata DWH Swamp
│   │   │   └── DWH-RUN-ME.py                         # Pipeline ETL Swamp Simulator (Weak Filtering -> grabmart_now_dwh_swamp)
│   ├── analytics/
│   │   ├── olap_queries.sql                          # 7 Kueri Analitis OLAP Tingkat Lanjut (SQL)
│   │   └── ANALISIS_OLAP.md                          # Laporan & Hasil Analisis Bisnis Lengkap
│   ├── pdm_grabmart_now.drawio                       # Diagram PDM Draw.io (OLTP & DWH Multi-page)
│   └── pdm_grabmart_now_dwh.drawio                   # Diagram PDM Draw.io (Khusus DWH Galaxy Schema)
├── .gitignore
└── README.md                                         # Dokumentasi Resmi Proyek UAS
```

---

## 🗄️ 4. Bedah Mendalam Database OLTP (`grabmart_now`)

Database transaksional `grabmart_now` dinormalisasi ke *Third Normal Form* (3NF) untuk menjamin konsistensi data transaksi pesanan kilat, pelacakan inventaris, dan telemetri suhu tas kurir.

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

#### 1. `dark_stores` (Master Hub Gudang Mikro)
Menyimpan data hub pemenuhan barang instan di area perkotaan Bali.
- **Kolom Utama**: `store_id` (PK), `store_code` (UNIQUE), `store_name`, `city`, `district`, `address`, `latitude`, `longitude`, `max_storage_volume_m3`, `is_active`, `created_at`.
- **Indeks**: `idx_stores_city` pada kolom `city`.
- **Karakteristik Data**: 15 titik gudang strategis mencakup Denpasar, Badung, Gianyar, Tabanan, Klungkung, dan Singaraja.

#### 2. `product_categories` (Master Kategori & Suhu)
Menentukan klasifikasi barang belanjaan beserta rentang suhu aman (*Cold Chain Policy*).
- **Kolom Utama**: `category_id` (PK), `category_code` (UNIQUE), `category_name`, `storage_temp_type` (`ambient`, `chilled`, `frozen`), `min_temp_celsius`, `max_temp_celsius`, `description`.
- **Aturan Bisnis Suhu**:
  - `ambient`: 20.0°C s/d 30.0°C (Sembako, biskuit, perawatan tubuh).
  - `chilled`: 2.0°C s/d 8.0°C (Sayur, buah segar, susu pasteurisasi, yogurt).
  - `frozen`: -20.0°C s/d -18.0°C (Daging sapi, ayam fillet, seafood, nugget, es krim).

#### 3. `products` (Master SKU Produk)
Katalog produk belanjaan harian.
- **Kolom Utama**: `product_id` (PK), `category_id` (FK ➔ `product_categories`), `sku` (UNIQUE), `product_name`, `unit`, `cost_price`, `selling_price`, `standard_shelf_life_days`, `is_active`, `created_at`, `updated_at`.
- **Aturan Bisnis**: Margin keuntungan kotor di-set realistis (15% - 40%), masa simpan (*shelf life*) produk sayur (4-7 hari) berbanding produk frozen/ambient (90-720 hari).

#### 4. `customers` (Master Pelanggan)
Profil pengguna platform GrabMart Now.
- **Kolom Utama**: `customer_id` (PK), `full_name`, `email` (UNIQUE), `phone_number` (UNIQUE), `default_delivery_address`, `latitude`, `longitude`, `created_at`.
- **Integritas Unik**: Email dan nomor telepon berformat deterministik unik untuk mencegah redudansi data.

#### 5. `couriers` (Master Armada Pengantar)
Data kurir yang bertugas mengantarkan belanjaan dari dark store ke pelanggan.
- **Kolom Utama**: `courier_id` (PK), `assigned_store_id` (FK ➔ `dark_stores`), `courier_code` (UNIQUE), `full_name`, `phone_number` (UNIQUE), `vehicle_plate`, `vehicle_type` (`motorcycle_standard`, `motorcycle_ev`), `bag_type` (`thermal_chilled`, `thermal_frozen`, `standard`), `courier_status`, `created_at`.
- **Logika Rantai Dingin**: Kurir yang membawa produk beku/dingin idealnya dilengkapi tas termal berinsulasi (*thermal chilled / frozen*).

#### 6. `inventory_batches` (Manajemen Stok FEFO)
Mencatat batch fisik kedatangan barang masuk ke gudang.
- **Kolom Utama**: `batch_id` (PK), `product_id` (FK ➔ `products`), `store_id` (FK ➔ `dark_stores`), `batch_code` (UNIQUE), `received_date`, `expiry_date`, `initial_quantity`, `current_quantity`, `unit_cost_at_received`, `created_at`.
- **Indeks Kritis**: `idx_fefo_expiry (product_id, store_id, expiry_date)` untuk mempercepat kueri pengambilan stok berdasarkan tanggal kedaluwarsa terdekat.

#### 7. `orders` (Header Transaksi)
Mencatat informasi transaksi pesanan belanja.
- **Kolom Utama**: `order_id` (PK), `order_invoice` (UNIQUE), `customer_id` (FK ➔ `customers`), `store_id` (FK ➔ `dark_stores`), `courier_id` (FK ➔ `couriers`), `order_status` (`pending`, `picking`, `dispatched`, `delivered`, `cancelled`), `payment_method` (`grabpay`, `ovo`, `credit_card`, `cash_on_delivery`), `subtotal_amount`, `delivery_fee`, `discount_amount`, `total_amount`, `created_at`.
- **Formula Finansial**: `total_amount = subtotal_amount + delivery_fee - discount_amount`.

#### 8. `order_items` (Detail Keranjang Belanja)
Rincian item produk yang dibeli pada setiap pesanan.
- **Kolom Utama**: `order_item_id` (PK), `order_id` (FK ➔ `orders` ON DELETE CASCADE), `product_id` (FK ➔ `products`), `batch_id` (FK ➔ `inventory_batches`), `quantity`, `unit_price`, `total_price`.
- **Integritas FEFO**: Setiap baris item belanja **terhubung langsung ke `batch_id`** spesifik di gudang terkait, memungkinkan audit asal-usul stok.

#### 9. `delivery_logs` (Telemetri Pengiriman & Audit SLA)
Mencatat audit waktu penanganan pesanan dan kondisi lingkungan pengantaran.
- **Kolom Utama**: `delivery_log_id` (PK), `order_id` (UNIQUE, FK ➔ `orders`), `placed_at`, `picking_started_at`, `packed_ready_at`, `courier_picked_at`, `delivered_at`, `delivery_distance_km`, `max_ambient_temp_celsius`, `courier_bag_temp_celsius`, `delivery_notes`.
- **Logika SLA**: Waktu pengiriman berurutan secara kronologis (*placed ➔ picking ➔ packed ➔ picked ➔ delivered*). Keterlambatan terdeteksi bila total durasi > 30 menit.

#### 10. `spoilage_logs` (Pencatatan Limbah & Barang Rusak)
Mencatat kerugian finansial akibat barang tidak layak jual.
- **Kolom Utama**: `spoilage_id` (PK), `batch_id` (FK ➔ `inventory_batches`), `store_id` (FK ➔ `dark_stores`), `product_id` (FK ➔ `products`), `waste_quantity`, `waste_reason` (`expired`, `temperature_abuse`, `damaged_packaging`, `pest_contamination`), `total_loss_amount`, `logged_at`, `notes`.
- **Kalkulasi Kerugian**: `total_loss_amount = waste_quantity * unit_cost_at_received`.

---

## 📊 5. Bedah Mendalam Database DWH (`grabmart_now_dwh`)

Gudang data `grabmart_now_dwh` mengadopsi metodologi pemodelan dimensional **Kimball Star Schema**. Seluruh tabel relasional OLTP diringkas menjadi tabel dimensi dan tabel fakta yang dioptimasi untuk kueri analitis performa tinggi (*OLAP*).

```mermaid
flowchart TD
    subgraph DWH_STAR ["⭐ Arsitektur Star Schema (Kimball)"]
        FACT1["<b>fact_order_fulfillment</b><br/>• Metrik Finansial (Sales, COGS, Profit, Net)<br/>• Durasi Picking, Packing, & Delivery<br/>• Flag SLA Breach (>30 mnt) & Cold Chain Breach"]
        FACT2["<b>fact_inventory_spoilage</b><br/>• Kuantitas Limbah Rusak/Kedaluwarsa<br/>• Total Biaya Kerugian Finansial<br/>• Sisa Shelf Life & Batch Holding Days"]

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

### Tabel Dimensi (Dimension Tables):

1. **`dim_date`** (Dimensi Tanggal / Kalender):
   - Atribut: `date_key` (Format integer YYYYMMDD, PK), `full_date`, `day_of_week` (1-7), `day_name`, `day_of_month`, `month_num` (1-12), `month_name`, `quarter` (1-4), `year`, `is_weekend` (0/1).
   - Manfaat Analisis: Memungkinkan agregasi tren penjualan musiman, kuartalan, perbandingan performa hari kerja (*weekdays*) vs akhir pekan (*weekend*).

2. **`dim_time`** (Dimensi Waktu Transaksional):
   - Atribut: `time_key` (Integer HHMM, PK), `hour_24` (0-23), `minute` (0-59), `time_bucket` (`Morning Grocery`, `Lunch Rush`, `Afternoon`, `Evening Dinner`, `Night`), `is_rush_hour` (0/1).
   - Manfaat Analisis: Menganalisis lonjakan pesanan kilat pada jam-jam sibuk belanja dapur.

3. **`dim_customer`** (Dimensi Pelanggan):
   - Atribut: `customer_key` (Surrogate Key, PK), `customer_id_oltp` (Natural Key), `full_name`, `email`, `phone_number`, `default_delivery_address`.

4. **`dim_courier`** (Dimensi Armada Kurir):
   - Atribut: `courier_key` (Surrogate Key, PK), `courier_id_oltp` (Natural Key), `courier_code`, `full_name`, `vehicle_type`, `bag_type`, `assigned_store_name` (Denormalisasi).

5. **`dim_dark_store`** (Dimensi Hub Toko Mikro):
   - Atribut: `store_key` (Surrogate Key, PK), `store_id_oltp` (Natural Key), `store_code`, `store_name`, `city`, `district`, `storage_capacity_category` (`Small`, `Medium`, `Large`), `latitude`, `longitude`.

6. **`dim_product` (Dimensi Produk — SCD Type 2)**:
   - Atribut: `product_key` (Surrogate Key, PK), `product_id_oltp` (Natural Key), `sku`, `product_name`, `category_name`, `storage_temp_type`, `min_temp_celsius`, `max_temp_celsius`, `unit`, `base_cost_price`, `base_selling_price`, `shelf_life_days`, `row_effective_date`, `row_expired_date` (Default: `9999-12-31`), `is_current` (0/1).
   - **Mekanisme SCD Type 2**: Melacak histori perubahan harga jual atau formula produk dari waktu ke waktu tanpa menimpa (*overwrite*) data historis lama.

---

### Tabel Fakta (Fact Tables):

#### 1. `fact_order_fulfillment` (Fakta Pemenuhan Pesanan)
- **Granularitas**: 1 baris per produk yang terjual per transaksi pesanan.
- **Foreign Keys**: `date_key`, `time_key`, `store_key`, `customer_key`, `courier_key`, `product_key`.
- **Degenerate Dimensions**: `order_id_oltp`, `order_invoice`, `order_status`, `payment_method`.
- **Metrik Finansial**:
  $$\text{gross\_sales\_amount} = \text{quantity\_sold} \times \text{unit\_price}$$
  $$\text{cogs\_amount} = \text{quantity\_sold} \times \text{base\_cost\_price}$$
  $$\text{gross\_profit\_amount} = \text{gross\_sales\_amount} - \text{cogs\_amount}$$
  $$\text{net\_sales\_amount} = \text{gross\_sales\_amount} - \text{allocated\_discount\_amount} + \text{allocated\_delivery\_fee}$$
- **Metrik SLA & Logistik**:
  - `picking_duration_minutes` = Durasi picking barang di dark store.
  - `delivery_duration_minutes` = Durasi kurir melaju di jalan.
  - `total_fulfillment_minutes` = Total waktu sejak pesanan dibuat hingga diterima di tangan pelanggan.
  - `is_sla_breached`: Bernilai `1` jika `total_fulfillment_minutes > 30` menit, sebaliknya `0`.
  - `is_cold_chain_breached`: Bernilai `1` jika suhu sensor tas kurir melanggar ambang batas maksimal kategori produk dingin/beku.

#### 2. `fact_inventory_spoilage` (Fakta Kerugian Limbah Produk)
- **Granularitas**: 1 baris per peristiwa pencatatan barang rusak/basi di gudang.
- **Foreign Keys**: `date_key`, `store_key`, `product_key`.
- **Metrik Terukur**:
  - `waste_quantity`: Jumlah unit produk terbuang.
  - `unit_cost_at_spoilage`: Nilai harga pokok produk saat dibuang.
  - `total_loss_amount` = $\text{waste\_quantity} \times \text{unit\_cost\_at\_spoilage}$.
  - `shelf_life_days_remaining`: Sisa hari kedaluwarsa saat produk dinyatakan rusak.
  - `batch_holding_days`: Lama produk tersimpan di gudang sejak diterima.
  - `is_preventable_loss`: Bernilai `1` jika kerusakan disebabkan oleh kelalaian suhu (*temperature abuse*) atau kemasan rusak (*damaged packaging*).

---

## ⚡ 6. Bedah Teknis Skrip Seeder Masif (`RUN-ME.py`)

Skrip [`DBMS/RUN-ME.py`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/RUN-ME.py) adalah engine otomatis yang bertugas melakukan sintesis dan injeksi data berskala masif ke database OLTP `grabmart_now`.

```mermaid
flowchart TD
    START(["Jalankan: python DBMS/RUN-ME.py"]) --> CONNECT["1. Buka Koneksi MySQL (Port 3306)"]
    CONNECT --> SCAN["2. Validator Checkup (Scan COUNT(*) 10 Tabel)"]
    SCAN --> RENDER["3. Tampilkan Tabel Status Visual CLI"]
    
    RENDER --> COND{Kondisi Database?}
    
    COND -- "Database Bersih (0 Baris)" --> PROCEED["Menu: 1. Mulai Generate | 2. Keluar"]
    COND -- "Database Terisi (>0 Baris)" --> WARN["Menu: 1. Truncate | 2. Append | 3. Keluar"]
    
    WARN -- "Pilih 1 (Truncate)" --> TRUNC["Nonaktifkan FK -> TRUNCATE 10 Tabel -> Aktifkan FK"]
    TRUNC --> CONFIRM2{"Konfirmasi Pasca-Truncate:\nLanjut Generate Sekarang?"}
    CONFIRM2 -- "Ya (1)" --> SEED_INIT
    CONFIRM2 -- "Hanya Truncate (2)" --> EXIT_SAFE(["Tutup Skrip Bersih"])
    
    PROCEED -- "Pilih 1 (Mulai)" --> SEED_INIT["Inisialisasi Seed Deterministik: random.seed(2026)"]
    WARN -- "Pilih 2 (Append)" --> SEED_INIT
    
    SEED_INIT --> BULK_OPT["SET FOREIGN_KEY_CHECKS = 0;\nSET UNIQUE_CHECKS = 0;"]
    BULK_OPT --> EXEC_SEED["Eksekusi Bulk Multi-Row Insert (Chunk 5.000 Baris):\n• Dark Stores & Kategori\n• Produk & Pelanggan\n• Kurir & Batch FEFO\n• Orders, Items, & Logs\n• Spoilage Logs"]
    EXEC_SEED --> RESTORE["SET FOREIGN_KEY_CHECKS = 1;\nSET UNIQUE_CHECKS = 1;"]
    RESTORE --> FINAL_SCAN["Scan Akhir & Tampilkan Laporan Total Baris (~1.685.000+)"]
    FINAL_SCAN --> FINISH(["Selesai (Waktu Tempuh ~1-2 Menit)"])
```

### 1. Prinsip Deterministik (`RANDOM_SEED = 2026`)
Menggunakan algoritma *Pseudo-Random Number Generator* (Mersenne Twister) dengan seed konstan `2026`.
- **Manfaat**: Menghasilkan deret angka, urutan nama, invoice, dan nilai nominal rupiah yang **100% identik di setiap komputer**.
- Tidak ada deviasi data antar anggota tim, sehingga hasil pengujian kueri SQL dan pengujian pipeline ETL akan selalu konsisten.

### 2. Validator Checkup & Safety Locks
- Saat pertama kali dipanggil, skrip menjalankan kueri `SELECT COUNT(*) FROM tabel` ke seluruh 10 tabel.
- Mencegah duplikasi data yang tidak disengaja jika skrip pernah dijalankan sebelumnya.
- Menyediakan mekanisme Truncate aman dengan konfirmasi ganda (*safety confirmation*) sebelum menghapus data.

### 3. Optimasi Performa Bulk Loading (Multi-Row Chunking)
- Menggunakan `cursor.executemany` dengan *chunk size* 5.000 baris per transaksi.
- Selama proses penyuntikan data masif, integritas konstrain dinonaktifkan sementara (`SET FOREIGN_KEY_CHECKS = 0; SET UNIQUE_CHECKS = 0;`) untuk memangkas overhead I/O, kemudian diaktifkan kembali secara otomatis di dalam blok `finally`.
- **Hasil**: Mampu menyuntikkan **1,685,000+ baris data hanya dalam waktu ~60 s/d 120 detik** dengan konsumsi RAM yang sangat rendah (~150 MB).

### 4. Algoritma Simulasi Bisnis Nyata:
1. **Distribusi Waktu & Jam Belanja**:
   - Rentang data: **01/01/2020 s/d 31/12/2025** (6 tahun penuh).
   - Memodelkan pertumbuhan volume transaksi tahunan serta lonjakan pesanan pada jam sibuk harian:
     - *Morning Grocery* (08.00–11.00)
     - *Lunch Rush* (12.00–14.00)
     - *Evening Dinner Stock* (16.30–20.30)
2. **Siklus Suplai Stok FEFO**:
   - Batch inventaris di-generate dalam siklus pengiriman berkala setiap 14–21 hari sepanjang 2020–2025.
   - Pesanan di tahun tertentu selalu memotong batch inventaris yang masih aktif dan valid pada tanggal transaksi tersebut.
3. **Simulasi Anomali Rantai Dingin (*Cold Chain Breach Rate = 6%*)**:
   - Untuk pesanan yang memuat produk dingin/beku, suhu tas termal kurir disimulasikan terjaga normal pada rentang 2.5°C–5.0°C.
   - Sebanyak ~6% pesanan disimulasikan mengalami kebocoran suhu tas (11.0°C–18.0°C) sebagai bahan pengujian metrik analitik DWH.
4. **Simulasi Keterlambatan Pengiriman (*SLA Breach Rate = 7%*)**:
   - Durasi perjalanan kurir dihitung berdasarkan jarak tempuh ke pelanggan (`dist_km * 2.5 menit + buffer lalu lintas`).
   - Sebanyak ~7% pesanan diberikan anomali keterlambatan pengiriman sehingga total waktu fulfillment > 30 menit.

---

### Parameter Kontrol Skrip:
Parameter di bawah dapat dikonfigurasi langsung pada baris teratas file `DBMS/RUN-ME.py`:

```python
# ==============================================================================
# PARAMETER KONTROL DATA (DETERMINISTIC & REPRODUCIBLE)
# ==============================================================================
RANDOM_SEED = 2026               # Seed pengunci konsistensi data antar anggota tim
START_DATE = date(2020, 1, 1)    # Tanggal awal transaksi
END_DATE = date(2025, 12, 31)    # Tanggal akhir transaksi (6 tahun data)
NUM_CUSTOMERS = 25000            # Jumlah populasi pelanggan unik
NUM_COURIERS = 600               # Jumlah armada kurir pengantaran
TARGET_ORDERS = 250000           # Target transaksi pesanan
TARGET_SPOILAGE = 8000           # Target pencatatan log limbah/kerugian
CHUNK_SIZE = 5000                # Batch insert per eksekusi query
SLA_BREACH_RATE = 0.07           # Rasio keterlambatan pengantaran (>30 mnt)
COLD_CHAIN_BREACH_RATE = 0.06    # Rasio anomali suhu tas kurir
```

### Distribusi Volume Data yang Dihasilkan:
| Nama Tabel | Peran Entitas | Jumlah Baris |
|---|---|:---:|
| `dark_stores` | Master Gudang Mikro | 15 baris |
| `product_categories` | Master Klasifikasi Suhu | 8 baris |
| `products` | Master Katalog Produk SKU | 65 baris |
| `customers` | Master Pelanggan | 25.000 baris |
| `couriers` | Master Armada Kurir | 600 baris |
| `inventory_batches` | Siklus Stok Kedatangan FEFO | ~27.000 baris |
| `orders` | Transaksi Pesanan Belanja | **250.000 baris** |
| `order_items` | Detail Belanja per Item Batch | **~1.125.000 baris** |
| `delivery_logs` | Audit Waktu & Telemetri Suhu | **250.000 baris** |
| `spoilage_logs` | Log Kerugian Bahan Makanan Rusak | **8.000 baris** |
| **TOTAL DATA** | **Akumulasi Seluruh Tabel OLTP** | **~1.685.000+ Baris** |

---

## 📈 7. Kueri Analitis OLAP (Business Intelligence Dashboard)

Setelah database `grabmart_now_dwh` terisi data analitis via pipeline ETL, sistem menyediakan **7 kueri analitis tingkat lanjut** untuk menjawab pertanyaan manajerial eksekutif.

> 📖 **Dokumentasi Lengkap & Hasil Analisis Nyata**:  
> Silakan baca laporan lengkap di: [`DBMS/analytics/ANALISIS_OLAP.md`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/ANALISIS_OLAP.md)  
> Berkas kueri SQL siap eksekusi: [`DBMS/analytics/olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql)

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

## 🚀 8. Panduan Menjalankan Proyek (Quickstart)

### 1. Prasyarat Lingkungan
- MySQL Server 8.0+ / MariaDB aktif pada port `3306` (User: `root`, Password default: `""`).
- Python versi 3.10 s/d 3.13 dengan virtual environment (`.venv`).

### 2. Setup Basis Data
Buat kedua basis data pada MySQL:
```sql
CREATE DATABASE IF NOT EXISTS grabmart_now;
CREATE DATABASE IF NOT EXISTS grabmart_now_dwh;
```

Impor struktur skema DDL dari sub-folder `table`:
1. Berkas [`DBMS/oltp/dump/table/ddl_grabmart_now.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/oltp/dump/table/ddl_grabmart_now.sql) ➔ Impor ke database **`grabmart_now`**.
2. Berkas [`DBMS/dwh/clean/dump/table/ddl_grabmart_now_dwh.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/dwh/clean/dump/table/ddl_grabmart_now_dwh.sql) ➔ Impor ke database **`grabmart_now_dwh`**.

### 3. Eksekusi Generator Data Masif (OLTP)
Pastikan terminal berada di direktori proyek dengan virtual environment aktif:
```powershell
# Jalankan generator data OLTP:
python DBMS/oltp/DB-RUN-ME.py

# Atau jika berada di dalam folder DBMS/oltp:
cd DBMS/oltp
python DB-RUN-ME.py
```

### 4. Eksekusi Pipeline ETL Engine (Clean vs Data Swamp)

Proyek ini menyediakan dua engine ETL terpisah untuk tujuan studi komparatif integritas data:

#### A. ETL Clean Warehouse (`grabmart_now_dwh`) — Mode Standar / Bersih
Menerapkan penyaringan ketat (*strict filtering* hanya pesanan `delivered`), eliminasi *ghost revenue*, dan integritas data bebas nilai NULL:
```powershell
# Jalankan pipeline ETL Clean dari root direktori:
python DBMS/dwh/clean/DWH-RUN-ME.py
```

#### B. ETL Data Swamp Simulator (`grabmart_now_dwh_swamp`) — Mode Komparasi Eksperimental
Mensimulasikan kegagalan data engineering bila filtering longgar (*weak filtering*), menyerap 25.000 pesanan batal, mengakui Rp 6,1 Miliar *ghost revenue*, dan membiarkan polusi durasi NULL (Auto-DDL disertakan):
```powershell
# Jalankan pipeline ETL Swamp dari root direktori:
python DBMS/dwh/swamp/DWH-RUN-ME.py
```

> [!NOTE]
> Pada Windows PowerShell, selalu gunakan perintah `python`, **bukan `py -3.13`** (agar terpaut langsung ke lingkungan `.venv` lokal yang memuat library `pymysql` dan `faker`).

### 5. Navigasi Menu Interaktif CLI & Audit Rekonsiliasi
1. Skrip secara otomatis memindai seluruh tabel dan menyajikan tabel status saat ini (`TERISI` / `KOSONG`).
2. Jika database bersih (0 baris), masukkan input `1` untuk memulai proses data.
3. Jika database sudah terisi, Anda dapat memilih opsi `1` untuk Truncate bersih, atau opsi `2` untuk Append / Load.
4. Pipeline ETL mengeksekusi pemuatan bertahap (*chunked batching*) per 25.000 pesanan dengan progress bar dan laporan throughput real-time.
5. Pada akhir proses ETL, sistem menjalankan **Audit Rekonsiliasi Otomatis** untuk memvalidasi keselarasan total transaksi, unit item, dan nilai omzet antara OLTP dan DWH (dijamin 100% konsisten).

---

## 👥 9. Aturan Repositori & Workflow Tim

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
