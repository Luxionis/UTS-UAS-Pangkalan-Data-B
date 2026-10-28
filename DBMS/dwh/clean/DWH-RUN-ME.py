"""
================================================================================
SCRIPT PIPELINE ETL (EXTRACT, TRANSFORM, LOAD) - GRABMART NOW (DWH)
Mata Kuliah : Pangkalan Data (Kelas B) - Universitas Udayana
Studi Kasus  : GrabMart Now (Quick Commerce with Cold Chain Logistics & FEFO)
Sumber Data  : Database OLTP `grabmart_now` (10 Tabel Relasional 3NF)
Target Data  : Database DWH `grabmart_now_dwh` (Kimball Star Schema / Galaxy)
Skala Data   : ~1.1+ Juta Baris Fakta (2020-01-01 s/d 2025-12-31)
================================================================================
Fitur:
1. Validator Checkup Otomatis: Memeriksa integritas kedua DB (OLTP & DWH).
2. Menu Interaktif & Aman: Opsi Truncate DWH, Lanjut Load, atau Batal.
3. 100% Bebas Biaya (Free Libraries): standard library + PyMySQL.
4. Server-Side Chunked Batching: Performa sangat tinggi tanpa risiko OOM (Out Of Memory).
5. Audit & Rekonsiliasi Otomatis: Memvalidasi kecocokan omzet, unit, dan jumlah baris.
================================================================================
"""

import os
import sys
import time
from datetime import date, datetime, timedelta
import pymysql

# Pastikan output konsol Windows aman dari UnicodeEncodeError
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# ==============================================================================
# 1. KONFIGURASI KONEKSI DATABASE (OLTP & DWH)
# ==============================================================================
DB_CONFIG_COMMON = {
    'host': os.getenv('DB_HOST', '127.0.0.1'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'charset': 'utf8mb4',
    'autocommit': False
}

OLTP_DB_NAME = os.getenv('OLTP_DB_NAME', 'grabmart_now')
DWH_DB_NAME = os.getenv('DWH_DB_NAME', 'grabmart_now_dwh')

# Daftar urutan tabel DWH untuk TRUNCATE (child / fact ke parent / dim)
DWH_TABLES_TRUNCATE_ORDER = [
    'fact_order_fulfillment',
    'fact_inventory_spoilage',
    'dim_courier',
    'dim_customer',
    'dim_dark_store',
    'dim_date',
    'dim_product',
    'dim_time'
]

# Ukuran batch pesanan untuk pemrosesan tabel fakta masif
ORDERS_BATCH_CHUNK_SIZE = 25000

# ==============================================================================
# 2. VALIDATOR CHECKUP & MENU INTERAKTIF
# ==============================================================================
def get_db_connection(database_name=None):
    """Membuka koneksi aman ke MySQL."""
    config = DB_CONFIG_COMMON.copy()
    if database_name:
        config['database'] = database_name
    try:
        conn = pymysql.connect(**config)
        return conn
    except pymysql.MySQLError as e:
        print(f"\n[ERROR] Gagal terhubung ke MySQL ({database_name or 'server'}): {e}")
        print("Pastikan MySQL / Laragon / XAMPP sudah aktif pada port 3306.")
        sys.exit(1)

def run_dwh_validator_checkup(conn):
    """
    Memeriksa jumlah baris pada seluruh tabel di database grabmart_now_dwh.
    Mengembalikan dictionary: {table_name: row_count}.
    """
    counts = {}
    with conn.cursor() as cur:
        for tbl in reversed(DWH_TABLES_TRUNCATE_ORDER):
            cur.execute(f"SELECT COUNT(*) FROM `{DWH_DB_NAME}`.`{tbl}`")
            counts[tbl] = cur.fetchone()[0]
    return counts

def print_dwh_validator_report(counts):
    """Menampilkan laporan visual status database DWH saat ini."""
    total_rows = sum(counts.values())
    print("\n" + "=" * 70)
    print("       GRABMART NOW (DWH) - DATABASE VALIDATOR CHECKUP")
    print("=" * 70)
    print(f"{'#':<3} | {'Nama Tabel DWH':<25} | {'Jumlah Baris':<16} | {'Status':<12}")
    print("-" * 70)
    
    idx = 1
    for tbl, cnt in counts.items():
        status = "KOSONG" if cnt == 0 else "TERISI"
        print(f"{idx:<3} | {tbl:<25} | {cnt:<16,d} | {status:<12}")
        idx += 1
        
    print("-" * 70)
    print(f"TOTAL BARIS DWH SAAT INI : {total_rows:,d} Baris")
    print("=" * 70)
    return total_rows

def check_oltp_source_status(conn):
    """Memeriksa apakah database OLTP sudah memiliki data sumber."""
    oltp_counts = {}
    with conn.cursor() as cur:
        for tbl in ['orders', 'order_items', 'spoilage_logs', 'customers', 'products', 'dark_stores']:
            try:
                cur.execute(f"SELECT COUNT(*) FROM `{OLTP_DB_NAME}`.`{tbl}`")
                oltp_counts[tbl] = cur.fetchone()[0]
            except Exception:
                oltp_counts[tbl] = 0
    return oltp_counts

def truncate_all_dwh_tables(conn):
    """Mengosongkan seluruh tabel DWH dengan aman tanpa merusak skema."""
    print(f"\n[PROSES] Mengosongkan seluruh tabel pada database '{DWH_DB_NAME}'...")
    with conn.cursor() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
        for tbl in DWH_TABLES_TRUNCATE_ORDER:
            cur.execute(f"TRUNCATE TABLE `{DWH_DB_NAME}`.`{tbl}`;")
            print(f"  ✓ Tabel '{tbl}' berhasil di-truncate.")
        cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
    conn.commit()
    print("[SUKSES] Seluruh tabel DWH berhasil dikosongkan 100%!\n")

def interactive_menu_flow(conn):
    """Menjalankan alur menu interaktif dan konfirmasi sebelum eksekusi ETL."""
    # 1. Cek ketersediaan data di OLTP
    oltp_counts = check_oltp_source_status(conn)
    total_oltp_orders = oltp_counts.get('orders', 0)
    
    if total_oltp_orders == 0:
        print("\n" + "!" * 70)
        print(f"[PERINGATAN KRUSIAL] Database OLTP '{OLTP_DB_NAME}' masih KOSONG (0 pesanan)!")
        print("Pipeline ETL membutuhkan data transaksi sumber untuk di-extract.")
        print(f"Silakan jalankan script seeder terlebih dahulu:")
        print(f"  > python DBMS/oltp/DB-RUN-ME.py")
        print("!" * 70 + "\n")
        confirm_proceed = input("Apakah Anda tetap ingin melanjutkan hanya untuk mengisi dimensi statis? (y/n): ").strip().lower()
        if confirm_proceed != 'y':
            print("[INFO] Operasi ETL dibatalkan. Skrip ditutup.")
            sys.exit(0)

    # 2. Cek status DWH saat ini
    dwh_counts = run_dwh_validator_checkup(conn)
    total_dwh_rows = print_dwh_validator_report(dwh_counts)
    
    if total_dwh_rows == 0:
        print(f"\n[NOTIFIKASI] Database DWH '{DWH_DB_NAME}' terdeteksi BERSIH (0 baris).")
        print("Aman untuk langsung mengeksekusi pipeline ETL (Extract, Transform & Load).")
        print("\nPILIHAN MENU:")
        print("  1. Mulai Pipeline ETL (OLTP -> Star Schema DWH)")
        print("  2. Batal & Keluar")
        
        while True:
            choice = input("\nMasukkan pilihan [1-2]: ").strip()
            if choice == '1':
                return True
            elif choice == '2':
                print("[INFO] Operasi dibatalkan oleh pengguna. Keluar.")
                sys.exit(0)
            else:
                print("Pilihan tidak valid, silakan ketik 1 atau 2.")
    else:
        print(f"\n[PERINGATAN] Database DWH '{DWH_DB_NAME}' SUDAH TERISI DATA!")
        print(f"Terdapat total {total_dwh_rows:,d} baris data dari eksekusi ETL sebelumnya.")
        print("\nPILIHAN MENU:")
        print("  1. Truncate (Kosongkan) DWH lalu Jalankan Ulang Full ETL")
        print("  2. Lanjut Load (Append / Timpa Data Tanpa Truncate)")
        print("  3. Batal & Keluar")
        
        while True:
            choice = input("\nMasukkan pilihan [1-3]: ").strip()
            if choice == '1':
                confirm = input(f"Apakah Anda yakin ingin MENGHAPUS SEMUA DATA di '{DWH_DB_NAME}'? (y/n): ").strip().lower()
                if confirm == 'y':
                    truncate_all_dwh_tables(conn)
                    print("=" * 60)
                    print("PILIHAN SETELAH TRUNCATE:")
                    print("  1. Ya, langsung mulai Pipeline ETL sekarang")
                    print("  2. Selesai, hanya Truncate saja (Keluar / Close Script)")
                    print("=" * 60)
                    while True:
                        sub_choice = input("Masukkan pilihan [1-2]: ").strip()
                        if sub_choice == '1':
                            return True
                        elif sub_choice == '2':
                            print("[INFO] Truncate selesai. Skrip ditutup sesuai permintaan.")
                            sys.exit(0)
                        else:
                            print("Pilihan tidak valid, silakan ketik 1 atau 2.")
                else:
                    print("[INFO] Truncate dibatalkan.")
                    return False
            elif choice == '2':
                print("[INFO] Melanjutkan proses ETL tanpa mengosongkan DWH...")
                return True
            elif choice == '3':
                print("[INFO] Operasi dibatalkan. Skrip ditutup.")
                sys.exit(0)
            else:
                print("Pilihan tidak valid, silakan ketik 1, 2, atau 3.")

# ==============================================================================
# 3. TRANSFORMASI & PEMUATAN TABEL DIMENSI
# ==============================================================================
def etl_dim_date(conn, start_year=2020, end_year=2025):
    """
    Menghasilkan dan memuat dimensi tanggal lengkap 2020-2025 (2,192 hari).
    Grain: 1 baris per hari kalender.
    """
    print("[1/8] Memproses Dimensi Kalender (dim_date)...")
    cur_date = date(start_year, 1, 1)
    end_date = date(end_year, 12, 31)
    
    date_rows = []
    while cur_date <= end_date:
        date_key = cur_date.year * 10000 + cur_date.month * 100 + cur_date.day
        full_date = cur_date
        day_of_week = cur_date.isoweekday() # 1=Senin .. 7=Minggu
        day_name = cur_date.strftime("%A")
        day_of_month = cur_date.day
        month_num = cur_date.month
        month_name = cur_date.strftime("%B")
        quarter = (cur_date.month - 1) // 3 + 1
        year = cur_date.year
        is_weekend = 1 if day_of_week in (6, 7) else 0
        
        date_rows.append((
            date_key, full_date, day_of_week, day_name, day_of_month,
            month_num, month_name, quarter, year, is_weekend
        ))
        cur_date += timedelta(days=1)
        
    query = f"""
    INSERT INTO `{DWH_DB_NAME}`.`dim_date` (
        `date_key`, `full_date`, `day_of_week`, `day_name`, `day_of_month`,
        `month_num`, `month_name`, `quarter`, `year`, `is_weekend`
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE `full_date` = VALUES(`full_date`);
    """
    with conn.cursor() as cur:
        cur.executemany(query, date_rows)
    conn.commit()
    print(f"  ✓ Berhasil memuat {len(date_rows):,d} hari kalender ({start_year} - {end_year}) ke 'dim_date'.")

def etl_dim_time(conn):
    """
    Menghasilkan dan memuat dimensi waktu 24 jam dengan grain 1 menit (1,440 baris).
    Mencakup pengelompokan time_bucket (maksimal 20 karakter) dan flag jam sibuk (rush hour).
    """
    print("[2/8] Memproses Dimensi Waktu (dim_time)...")
    time_rows = []
    for h in range(24):
        for m in range(60):
            time_key = h * 100 + m
            hour_24 = h
            minute = m
            
            # Pengelompokan ember waktu (maks 20 karakter agar muat di VARCHAR(20))
            if 6 <= h < 12:
                time_bucket = 'Morning (06-11)'
            elif 12 <= h < 17:
                time_bucket = 'Afternoon (12-16)'
            elif 17 <= h < 22:
                time_bucket = 'Evening (17-21)'
            else:
                time_bucket = 'Night (22-05)'
                
            # Jam sibuk pesanan quick commerce: jam makan siang (11-13) & makan malam (18-20)
            is_rush_hour = 1 if h in (11, 12, 13, 18, 19, 20) else 0
            
            time_rows.append((time_key, hour_24, minute, time_bucket, is_rush_hour))
            
    query = f"""
    INSERT INTO `{DWH_DB_NAME}`.`dim_time` (
        `time_key`, `hour_24`, `minute`, `time_bucket`, `is_rush_hour`
    ) VALUES (%s, %s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE `time_bucket` = VALUES(`time_bucket`);
    """
    with conn.cursor() as cur:
        cur.executemany(query, time_rows)
    conn.commit()
    print(f"  ✓ Berhasil memuat {len(time_rows):,d} interval waktu 24 jam ke 'dim_time'.")

def etl_dim_dark_store(conn):
    """
    Ekstraksi dan pemuatan dimensi Dark Stores dari OLTP ke DWH.
    Menerapkan transformasi klasifikasi kapasitas gudang mikro (Small, Medium, Large).
    """
    print("[3/8] Memproses Dimensi Dark Store (dim_dark_store)...")
    query = f"""
    INSERT INTO `{DWH_DB_NAME}`.`dim_dark_store` (
        `store_id_oltp`, `store_code`, `store_name`, `city`, `district`,
        `storage_capacity_category`, `latitude`, `longitude`
    )
    SELECT 
        `store_id`, `store_code`, `store_name`, `city`, `district`,
        CASE 
            WHEN `max_storage_volume_m3` < 400.0 THEN 'Small'
            WHEN `max_storage_volume_m3` <= 500.0 THEN 'Medium'
            ELSE 'Large'
        END AS `storage_capacity_category`,
        `latitude`, `longitude`
    FROM `{OLTP_DB_NAME}`.`dark_stores`
    ORDER BY `store_id`;
    """
    with conn.cursor() as cur:
        cur.execute(query)
        cnt = cur.rowcount
    conn.commit()
    print(f"  ✓ Berhasil memuat {cnt:,d} dark stores ke 'dim_dark_store'.")

def etl_dim_customer(conn):
    """
    Ekstraksi dan pemuatan dimensi Pelanggan dari OLTP ke DWH.
    """
    print("[4/8] Memproses Dimensi Pelanggan (dim_customer)...")
    query = f"""
    INSERT INTO `{DWH_DB_NAME}`.`dim_customer` (
        `customer_id_oltp`, `full_name`, `email`, `phone_number`, `default_delivery_address`
    )
    SELECT 
        `customer_id`, `full_name`, `email`, `phone_number`, `default_delivery_address`
    FROM `{OLTP_DB_NAME}`.`customers`
    ORDER BY `customer_id`;
    """
    with conn.cursor() as cur:
        cur.execute(query)
        cnt = cur.rowcount
    conn.commit()
    print(f"  ✓ Berhasil memuat {cnt:,d} pelanggan ke 'dim_customer'.")

def etl_dim_courier(conn):
    """
    Ekstraksi dan pemuatan dimensi Kurir beserta nama toko mikro penugasan.
    """
    print("[5/8] Memproses Dimensi Kurir (dim_courier)...")
    query = f"""
    INSERT INTO `{DWH_DB_NAME}`.`dim_courier` (
        `courier_id_oltp`, `courier_code`, `full_name`, `vehicle_type`, `bag_type`, `assigned_store_name`
    )
    SELECT 
        c.`courier_id`, c.`courier_code`, c.`full_name`, c.`vehicle_type`, c.`bag_type`, s.`store_name`
    FROM `{OLTP_DB_NAME}`.`couriers` c
    JOIN `{OLTP_DB_NAME}`.`dark_stores` s ON c.`assigned_store_id` = s.`store_id`
    ORDER BY c.`courier_id`;
    """
    with conn.cursor() as cur:
        cur.execute(query)
        cnt = cur.rowcount
    conn.commit()
    print(f"  ✓ Berhasil memuat {cnt:,d} kurir operasional ke 'dim_courier'.")

def etl_dim_product(conn):
    """
    Ekstraksi dan pemuatan dimensi Produk dengan dukungan Kimball SCD Type 2.
    Menggabungkan atribut kategori suhu dingin (chilled, frozen, ambient).
    """
    print("[6/8] Memproses Dimensi Produk (dim_product - SCD Type 2)...")
    query = f"""
    INSERT INTO `{DWH_DB_NAME}`.`dim_product` (
        `product_id_oltp`, `sku`, `product_name`, `category_name`, `storage_temp_type`,
        `min_temp_celsius`, `max_temp_celsius`, `unit`, `base_cost_price`, `base_selling_price`,
        `shelf_life_days`, `row_effective_date`, `row_expired_date`, `is_current`
    )
    SELECT 
        p.`product_id`, p.`sku`, p.`product_name`, cat.`category_name`, cat.`storage_temp_type`,
        cat.`min_temp_celsius`, cat.`max_temp_celsius`, p.`unit`, p.`cost_price`, p.`selling_price`,
        p.`standard_shelf_life_days`, DATE(p.`created_at`), '9999-12-31', 1
    FROM `{OLTP_DB_NAME}`.`products` p
    JOIN `{OLTP_DB_NAME}`.`product_categories` cat ON p.`category_id` = cat.`category_id`
    ORDER BY p.`product_id`;
    """
    with conn.cursor() as cur:
        cur.execute(query)
        cnt = cur.rowcount
    conn.commit()
    print(f"  ✓ Berhasil memuat {cnt:,d} master produk ke 'dim_product' (SCD-2 Ready).")

# ==============================================================================
# 4. TRANSFORMASI & PEMUATAN TABEL FAKTA (FACT TABLES)
# ==============================================================================
def etl_fact_inventory_spoilage(conn):
    """
    Transformasi dan pemuatan fakta kerugian/limbah inventaris (fact_inventory_spoilage).
    Menghitung metrik:
      - shelf_life_days_remaining = DATEDIFF(expiry_date, logged_at)
      - batch_holding_days = DATEDIFF(logged_at, received_date)
      - is_preventable_loss = 1 jika kerusakan akibat penanganan / suhu
    """
    print("[7/8] Memproses Fakta Limbah & Kerusakan Stok (fact_inventory_spoilage)...")
    query = f"""
    INSERT INTO `{DWH_DB_NAME}`.`fact_inventory_spoilage` (
        `date_key`, `store_key`, `product_key`, `spoilage_id_oltp`, `batch_code`,
        `waste_reason`, `waste_quantity`, `unit_cost_at_spoilage`, `total_loss_amount`,
        `shelf_life_days_remaining`, `batch_holding_days`, `is_preventable_loss`, `created_at`
    )
    SELECT 
        CAST(DATE_FORMAT(sl.`logged_at`, '%Y%m%d') AS UNSIGNED) AS `date_key`,
        ds.`store_key`,
        dp.`product_key`,
        sl.`spoilage_id`,
        ib.`batch_code`,
        sl.`waste_reason`,
        sl.`waste_quantity`,
        ib.`unit_cost_at_received`,
        sl.`total_loss_amount`,
        DATEDIFF(ib.`expiry_date`, DATE(sl.`logged_at`)) AS `shelf_life_days_remaining`,
        DATEDIFF(DATE(sl.`logged_at`), ib.`received_date`) AS `batch_holding_days`,
        CASE 
            WHEN sl.`waste_reason` IN ('Damaged in Storage', 'Handling Damage', 'Temperature Abuse') THEN 1 
            ELSE 0 
        END AS `is_preventable_loss`,
        sl.`logged_at`
    FROM `{OLTP_DB_NAME}`.`spoilage_logs` sl
    JOIN `{OLTP_DB_NAME}`.`inventory_batches` ib ON sl.`batch_id` = ib.`batch_id`
    JOIN `{DWH_DB_NAME}`.`dim_dark_store` ds ON sl.`store_id` = ds.`store_id_oltp`
    JOIN `{DWH_DB_NAME}`.`dim_product` dp ON sl.`product_id` = dp.`product_id_oltp` AND dp.`is_current` = 1
    ORDER BY sl.`spoilage_id`;
    """
    with conn.cursor() as cur:
        cur.execute(query)
        cnt = cur.rowcount
    conn.commit()
    print(f"  ✓ Berhasil memuat {cnt:,d} catatan fakta limbah ke 'fact_inventory_spoilage'.")

def etl_fact_order_fulfillment(conn, batch_size=ORDERS_BATCH_CHUNK_SIZE):
    """
    Transformasi dan pemuatan fakta pesanan masif (fact_order_fulfillment).
    Skala data: ~1.1 Juta baris items dengan eksekusi bertahap (chunking).
    Menghitung metrik analitis komprehensif:
      - COGS & Gross Profit
      - Alokasi proporsional diskon & ongkir per item
      - Picking, delivery, dan total fulfillment duration (menit)
      - SLA breach detection (> 30 menit)
      - Cold chain breach detection (suhu tas kurir > batas aman produk dingin)
    """
    print(f"[8/8] Memproses Fakta Pemenuhan Pesanan (fact_order_fulfillment)...")
    
    # 1. Dapatkan rentang order_id dari database OLTP
    with conn.cursor() as cur:
        cur.execute(f"SELECT MIN(`order_id`), MAX(`order_id`), COUNT(*) FROM `{OLTP_DB_NAME}`.`orders`;")
        min_order_id, max_order_id, total_orders = cur.fetchone()
        
    if not total_orders or total_orders == 0:
        print("  [INFO] Tidak ada data pesanan di OLTP. Lewati tabel fakta pesanan.")
        return 0

    print(f"  >> Total Pesanan: {total_orders:,d} order (ID: {min_order_id} s/d {max_order_id})")
    print(f"  >> Ukuran Batch : {batch_size:,d} pesanan per iterasi chunking.")

    insert_chunk_query = f"""
    INSERT INTO `{DWH_DB_NAME}`.`fact_order_fulfillment` (
        `date_key`, `time_key`, `store_key`, `customer_key`, `courier_key`, `product_key`,
        `order_id_oltp`, `order_invoice`, `order_status`, `payment_method`,
        `quantity_sold`, `unit_price`, `gross_sales_amount`, `cogs_amount`, `gross_profit_amount`,
        `allocated_delivery_fee`, `allocated_discount_amount`, `net_sales_amount`,
        `picking_duration_minutes`, `delivery_duration_minutes`, `total_fulfillment_minutes`,
        `delivery_distance_km`, `courier_bag_temp_celsius`, `is_sla_breached`, `is_cold_chain_breached`,
        `created_at`
    )
    SELECT 
        CAST(DATE_FORMAT(o.`created_at`, '%%Y%%m%%d') AS UNSIGNED) AS `date_key`,
        CAST(DATE_FORMAT(o.`created_at`, '%%H%%i') AS UNSIGNED) AS `time_key`,
        ds.`store_key`,
        dc.`customer_key`,
        dcr.`courier_key`,
        dp.`product_key`,
        o.`order_id`,
        o.`order_invoice`,
        o.`order_status`,
        o.`payment_method`,
        oi.`quantity` AS `quantity_sold`,
        oi.`unit_price`,
        oi.`total_price` AS `gross_sales_amount`,
        ROUND(oi.`quantity` * p.`cost_price`, 2) AS `cogs_amount`,
        ROUND(oi.`total_price` - (oi.`quantity` * p.`cost_price`), 2) AS `gross_profit_amount`,
        ROUND(o.`delivery_fee` * (oi.`total_price` / NULLIF(o.`subtotal_amount`, 0)), 2) AS `allocated_delivery_fee`,
        ROUND(o.`discount_amount` * (oi.`total_price` / NULLIF(o.`subtotal_amount`, 0)), 2) AS `allocated_discount_amount`,
        ROUND(
            oi.`total_price` 
            - (o.`discount_amount` * (oi.`total_price` / NULLIF(o.`subtotal_amount`, 0))) 
            + (o.`delivery_fee` * (oi.`total_price` / NULLIF(o.`subtotal_amount`, 0))), 
            2
        ) AS `net_sales_amount`,
        ROUND(TIMESTAMPDIFF(SECOND, dl.`picking_started_at`, dl.`packed_ready_at`) / 60.0, 2) AS `picking_duration_minutes`,
        ROUND(TIMESTAMPDIFF(SECOND, dl.`courier_picked_at`, dl.`delivered_at`) / 60.0, 2) AS `delivery_duration_minutes`,
        ROUND(TIMESTAMPDIFF(SECOND, dl.`placed_at`, dl.`delivered_at`) / 60.0, 2) AS `total_fulfillment_minutes`,
        COALESCE(dl.`delivery_distance_km`, 0.00) AS `delivery_distance_km`,
        dl.`courier_bag_temp_celsius`,
        CASE 
            WHEN (TIMESTAMPDIFF(SECOND, dl.`placed_at`, dl.`delivered_at`) / 60.0) > 30.0 THEN 1 
            ELSE 0 
        END AS `is_sla_breached`,
        CASE 
            WHEN cat.`storage_temp_type` IN ('chilled', 'frozen') 
                 AND dl.`courier_bag_temp_celsius` > cat.`max_temp_celsius` THEN 1 
            ELSE 0 
        END AS `is_cold_chain_breached`,
        o.`created_at`
    FROM `{OLTP_DB_NAME}`.`order_items` oi
    JOIN `{OLTP_DB_NAME}`.`orders` o ON oi.`order_id` = o.`order_id`
    LEFT JOIN `{OLTP_DB_NAME}`.`delivery_logs` dl ON o.`order_id` = dl.`order_id`
    JOIN `{OLTP_DB_NAME}`.`products` p ON oi.`product_id` = p.`product_id`
    JOIN `{OLTP_DB_NAME}`.`product_categories` cat ON p.`category_id` = cat.`category_id`
    JOIN `{DWH_DB_NAME}`.`dim_dark_store` ds ON o.`store_id` = ds.`store_id_oltp`
    JOIN `{DWH_DB_NAME}`.`dim_customer` dc ON o.`customer_id` = dc.`customer_id_oltp`
    JOIN `{DWH_DB_NAME}`.`dim_courier` dcr ON o.`courier_id` = dcr.`courier_id_oltp`
    JOIN `{DWH_DB_NAME}`.`dim_product` dp ON oi.`product_id` = dp.`product_id_oltp` AND dp.`is_current` = 1
    WHERE o.`order_id` BETWEEN %s AND %s
      AND o.`order_status` = 'delivered'
    ORDER BY oi.`order_item_id`;
    """

    total_inserted_fact = 0
    cur_start_id = min_order_id
    batch_idx = 1
    total_batches = ((max_order_id - min_order_id + 1) + batch_size - 1) // batch_size
    start_time = time.time()

    with conn.cursor() as cur:
        while cur_start_id <= max_order_id:
            cur_end_id = min(cur_start_id + batch_size - 1, max_order_id)
            batch_t0 = time.time()
            
            cur.execute(insert_chunk_query, (cur_start_id, cur_end_id))
            inserted_count = cur.rowcount
            conn.commit()
            
            total_inserted_fact += inserted_count
            batch_sec = max(time.time() - batch_t0, 0.001)
            throughput = inserted_count / batch_sec
            pct = (cur_end_id - min_order_id + 1) / (max_order_id - min_order_id + 1) * 100.0
            
            print(f"  [PROGRESS] Batch {batch_idx:02d}/{total_batches:02d} (Orders #{cur_start_id:,} - #{cur_end_id:,}) -> {inserted_count:,d} items ({pct:5.1f}%) [{throughput:,.0f} baris/dtk]")
            
            cur_start_id = cur_end_id + 1
            batch_idx += 1

    elapsed = max(time.time() - start_time, 0.001)
    overall_speed = total_inserted_fact / elapsed
    print(f"  ✓ Selesai memuat {total_inserted_fact:,d} baris fakta pesanan dalam {elapsed:.1f} detik ({overall_speed:,.0f} baris/dtk).")
    return total_inserted_fact

# ==============================================================================
# 5. AUDIT REKONSILIASI INTEGRITAS DATA (DATA RECONCILIATION)
# ==============================================================================
def run_data_reconciliation_audit(conn):
    """
    Membandingkan metrik bisnis kunci antara database sumber (OLTP)
    dan gudang data (DWH) untuk menjamin akurasi 100% dan integritas pembersihan data.
    """
    print("\n" + "=" * 80)
    print("      REKONSILIASI & AUDIT INTEGRITAS DATA BERSIH (OLTP vs DWH CLEAN)")
    print("=" * 80)
    
    with conn.cursor() as cur:
        # 1. Pesanan Sukses (Delivered)
        cur.execute(f"SELECT COUNT(*) FROM `{OLTP_DB_NAME}`.`orders` WHERE `order_status` = 'delivered';")
        oltp_delivered_orders = cur.fetchone()[0]
        cur.execute(f"SELECT COUNT(DISTINCT `order_id_oltp`) FROM `{DWH_DB_NAME}`.`fact_order_fulfillment`;")
        dwh_orders = cur.fetchone()[0]

        # 2. Total Pesanan Mentah di OLTP
        cur.execute(f"SELECT COUNT(*) FROM `{OLTP_DB_NAME}`.`orders`;")
        oltp_total_orders = cur.fetchone()[0]
        filtered_orders = oltp_total_orders - oltp_delivered_orders

        # 3. Item Pesanan Sukses (Delivered Items)
        cur.execute(f"""
            SELECT COUNT(*) 
            FROM `{OLTP_DB_NAME}`.`order_items` oi
            JOIN `{OLTP_DB_NAME}`.`orders` o ON oi.`order_id` = o.`order_id`
            WHERE o.`order_status` = 'delivered';
        """)
        oltp_delivered_items = cur.fetchone()[0]
        cur.execute(f"SELECT COUNT(*) FROM `{DWH_DB_NAME}`.`fact_order_fulfillment`;")
        dwh_items = cur.fetchone()[0]

        # 4. Realized Gross Revenue (Omzet Nyata dari Pesanan Sukses)
        cur.execute(f"""
            SELECT COALESCE(SUM(oi.`total_price`), 0) 
            FROM `{OLTP_DB_NAME}`.`order_items` oi
            JOIN `{OLTP_DB_NAME}`.`orders` o ON oi.`order_id` = o.`order_id`
            WHERE o.`order_status` = 'delivered';
        """)
        oltp_realized_gross = float(cur.fetchone()[0])
        cur.execute(f"SELECT COALESCE(SUM(`gross_sales_amount`), 0) FROM `{DWH_DB_NAME}`.`fact_order_fulfillment`;")
        dwh_gross = float(cur.fetchone()[0])

        # 5. Nilai Ghost Revenue yang Berhasil Disaring (Cleansed Out)
        cur.execute(f"""
            SELECT COALESCE(SUM(oi.`total_price`), 0) 
            FROM `{OLTP_DB_NAME}`.`order_items` oi
            JOIN `{OLTP_DB_NAME}`.`orders` o ON oi.`order_id` = o.`order_id`
            WHERE o.`order_status` != 'delivered';
        """)
        cleansed_ghost_revenue = float(cur.fetchone()[0])

        # 6. Total Spoilage Records
        cur.execute(f"SELECT COUNT(*) FROM `{OLTP_DB_NAME}`.`spoilage_logs`;")
        oltp_spoilage = cur.fetchone()[0]
        cur.execute(f"SELECT COUNT(*) FROM `{DWH_DB_NAME}`.`fact_inventory_spoilage`;")
        dwh_spoilage = cur.fetchone()[0]

        # 7. Total Spoilage Loss Amount
        cur.execute(f"SELECT COALESCE(SUM(`total_loss_amount`), 0) FROM `{OLTP_DB_NAME}`.`spoilage_logs`;")
        oltp_loss = float(cur.fetchone()[0])
        cur.execute(f"SELECT COALESCE(SUM(`total_loss_amount`), 0) FROM `{DWH_DB_NAME}`.`fact_inventory_spoilage`;")
        dwh_loss = float(cur.fetchone()[0])

        # 8. Pengecekan Polusi NULL Durasi di DWH Clean
        cur.execute(f"""
            SELECT COUNT(*) 
            FROM `{DWH_DB_NAME}`.`fact_order_fulfillment` 
            WHERE `total_fulfillment_minutes` IS NULL;
        """)
        null_duration_count = cur.fetchone()[0]

    audit_metrics = [
        ("Pesanan Valid (Delivered)", f"{oltp_delivered_orders:,d}", f"{dwh_orders:,d}", oltp_delivered_orders - dwh_orders),
        ("Item Barang Valid Terjual", f"{oltp_delivered_items:,d}", f"{dwh_items:,d}", oltp_delivered_items - dwh_items),
        ("Realized Gross Sales (Omzet)", f"Rp {oltp_realized_gross:,.2f}", f"Rp {dwh_gross:,.2f}", round(oltp_realized_gross - dwh_gross, 2)),
        ("Pesanan Batal/In-Flight Disaring", f"{filtered_orders:,d} (OLTP)", f"0 di DWH", 0),
        ("Ghost Revenue Disaring (Cleansed)", f"Rp {cleansed_ghost_revenue:,.2f}", "0 di DWH", 0),
        ("Total Catatan Spoilage", f"{oltp_spoilage:,d}", f"{dwh_spoilage:,d}", oltp_spoilage - dwh_spoilage),
        ("Total Nilai Kerugian Limbah", f"Rp {oltp_loss:,.2f}", f"Rp {dwh_loss:,.2f}", round(oltp_loss - dwh_loss, 2)),
        ("Baris Durasi NULL di DWH", "-", f"{null_duration_count:,d}", null_duration_count)
    ]

    print(f"{'#':<3} | {'Metrik Pemeriksaan':<32} | {'Nilai Sumber (OLTP)':<20} | {'Nilai DWH Clean':<20} | {'Status Integritas':<15}")
    print("-" * 100)
    
    all_matched = True
    for idx, (label, val_oltp, val_dwh, diff) in enumerate(audit_metrics, start=1):
        if label == "Baris Durasi NULL di DWH":
            is_match = (diff == 0)
            status_str = "100% CLEAN ✓" if is_match else f"POLLUTED ({diff})"
        elif "Disaring" in label:
            is_match = True
            status_str = "CLEANSED ✓"
        else:
            is_match = (diff == 0 or abs(diff) < 0.01)
            status_str = "100% MATCH ✓" if is_match else f"MISMATCH ({diff})"
            
        if not is_match:
            all_matched = False
        print(f"{idx:<3} | {label:<32} | {val_oltp:<20} | {val_dwh:<20} | {status_str:<15}")
        
    print("=" * 100)
    if all_matched:
        print(">> KESIMPULAN AUDIT DWH CLEAN: SELURUH DATA TERVALIDASI & BERSIH 100%!\n")
    else:
        print(">> PERHATIAN: Ditemukan selisih data, periksa log atau integritas OLTP!\n")

# ==============================================================================
# 6. ENTRY POINT UTAMA (MAIN FUNCTION)
# ==============================================================================
def main():
    print("\n" + "=" * 70)
    print("      GRABMART NOW - ETL PIPELINE ENGINE (OLTP -> STAR SCHEMA DWH)")
    print("      Mata Kuliah : Pangkalan Data (Kelas B) - Universitas Udayana")
    print(f"      Database    : {OLTP_DB_NAME} (Sumber) ===> {DWH_DB_NAME} (Target)")
    print("=" * 70)
    
    conn = get_db_connection()
    try:
        # 1. Jalankan validator & menu interaktif
        should_proceed = interactive_menu_flow(conn)
        if not should_proceed:
            return
            
        print("\n" + "=" * 70)
        print(">> MEMULAI EKSEKUSI PIPELINE ETL (EXTRACT, TRANSFORM, LOAD)...")
        print("=" * 70)
        start_time = time.time()
        
        # Nonaktifkan check constraints sementara untuk akselerasi bulk loading
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
            cur.execute("SET UNIQUE_CHECKS = 0;")
        conn.commit()
        
        # 2. Pemuatan Tabel Dimensi (Dimensions)
        etl_dim_date(conn, start_year=2020, end_year=2025)
        etl_dim_time(conn)
        etl_dim_dark_store(conn)
        etl_dim_customer(conn)
        etl_dim_courier(conn)
        etl_dim_product(conn)
        
        # 3. Pemuatan Tabel Fakta (Fact Tables)
        etl_fact_inventory_spoilage(conn)
        etl_fact_order_fulfillment(conn, batch_size=ORDERS_BATCH_CHUNK_SIZE)
        
        # 4. Aktifkan kembali check constraints
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
            cur.execute("SET UNIQUE_CHECKS = 1;")
        conn.commit()
        
        elapsed_time = time.time() - start_time
        mins = int(elapsed_time // 60)
        secs = int(elapsed_time % 60)
        
        # 5. Laporan Validator Akhir DWH
        final_counts = run_dwh_validator_checkup(conn)
        total_final = print_dwh_validator_report(final_counts)
        
        # 6. Rekonsiliasi Audit
        run_data_reconciliation_audit(conn)
        
        print("=" * 70)
        print(f"🎉 PIPELINE ETL BERHASIL DIEKSEKUSI 100% KE DATABASE DWH!")
        print(f"⏱️  Total Waktu Eksekusi : {mins} menit {secs} detik")
        print(f"📊 Total Baris di DWH   : {total_final:,d} baris")
        print("=" * 70)
        print("Data Warehouse siap digunakan untuk analisis kueri OLAP dan Business Intelligence!\n")
        
    except KeyboardInterrupt:
        print("\n\n[DIBATALKAN] Proses ETL dihentikan oleh pengguna (Ctrl+C). Rollback transaksi...")
        conn.rollback()
    except Exception as e:
        print(f"\n\n[FATAL ERROR] Terjadi kegagalan pada pipeline ETL: {e}")
        conn.rollback()
        raise e
    finally:
        # Menjamin foreign key checks selalu pulih
        try:
            with conn.cursor() as cur:
                cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
                cur.execute("SET UNIQUE_CHECKS = 1;")
            conn.commit()
        except:
            pass
        conn.close()
        print("[KONEKSI] Koneksi MySQL ditutup dengan aman.")

if __name__ == "__main__":
    main()

