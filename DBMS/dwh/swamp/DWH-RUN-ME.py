"""
================================================================================
SCRIPT PIPELINE ETL - DATA SWAMP SIMULATOR (GRABMART NOW)
Mata Kuliah : Pangkalan Data (Kelas B) - Universitas Udayana
Studi Kasus  : GrabMart Now (Quick Commerce with Cold Chain Logistics & FEFO)
Sumber Data  : Database OLTP `grabmart_now` (10 Tabel Relasional 3NF)
Target Data  : Database DWH `grabmart_now_dwh_swamp` (Data Swamp: Weak Filtering)
================================================================================
Tujuan Akademis & Eksperimental:
Skrip ini mensimulasikan dampak nyata ketika engine ETL memiliki tingkat pembersihan
dan penyaringan (filtering) yang LONGGAR / TIDAK KETAT:
1. Menyerap pesanan batal & belum selesai (cancelled, pending, picking, dispatched).
2. Memasukkan 'Ghost Revenue' (omzet fiktif dari transaksi batal ~Rp 6,1 Miliar).
3. Membiarkan polusi nilai NULL pada metrik durasi pengiriman (~100.000 baris fakta).
4. Memicu anomali logika SLA (The SLA Paradox: pesanan batal tercatat 'On-Time').
5. Dilengkapi fitur Auto-DDL: Otomatis membuat database & tabel bila belum ada!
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
# 1. KONFIGURASI KONEKSI DATABASE (OLTP & DATA SWAMP)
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
DWH_DB_NAME = os.getenv('DWH_SWAMP_DB_NAME', 'grabmart_now_dwh_swamp')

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

ORDERS_BATCH_CHUNK_SIZE = 25000

# ==============================================================================
# 2. AUTO-DDL: PEMBUATAN DATABASE & SKEMA TABEL OTOMATIS
# ==============================================================================
SWAMP_DDL_STATEMENTS = [
    f"""
    CREATE TABLE IF NOT EXISTS `{DWH_DB_NAME}`.`dim_courier` (
      `courier_key` int NOT NULL AUTO_INCREMENT,
      `courier_id_oltp` int NOT NULL,
      `courier_code` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
      `full_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
      `vehicle_type` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
      `bag_type` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
      `assigned_store_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
      PRIMARY KEY (`courier_key`),
      KEY `idx_swamp_dim_courier_oltp` (`courier_id_oltp`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    f"""
    CREATE TABLE IF NOT EXISTS `{DWH_DB_NAME}`.`dim_customer` (
      `customer_key` int NOT NULL AUTO_INCREMENT,
      `customer_id_oltp` int NOT NULL,
      `full_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
      `email` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
      `phone_number` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
      `default_delivery_address` text COLLATE utf8mb4_unicode_ci NOT NULL,
      PRIMARY KEY (`customer_key`),
      KEY `idx_swamp_dim_customer_oltp` (`customer_id_oltp`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    f"""
    CREATE TABLE IF NOT EXISTS `{DWH_DB_NAME}`.`dim_dark_store` (
      `store_key` int NOT NULL AUTO_INCREMENT,
      `store_id_oltp` int NOT NULL,
      `store_code` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
      `store_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
      `city` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
      `district` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
      `storage_capacity_category` enum('Small','Medium','Large') COLLATE utf8mb4_unicode_ci NOT NULL,
      `latitude` decimal(10,8) NOT NULL,
      `longitude` decimal(11,8) NOT NULL,
      PRIMARY KEY (`store_key`),
      KEY `idx_swamp_dim_store_oltp` (`store_id_oltp`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    f"""
    CREATE TABLE IF NOT EXISTS `{DWH_DB_NAME}`.`dim_date` (
      `date_key` int NOT NULL,
      `full_date` date NOT NULL,
      `day_of_week` tinyint NOT NULL,
      `day_name` varchar(15) COLLATE utf8mb4_unicode_ci NOT NULL,
      `day_of_month` tinyint NOT NULL,
      `month_num` tinyint NOT NULL,
      `month_name` varchar(15) COLLATE utf8mb4_unicode_ci NOT NULL,
      `quarter` tinyint NOT NULL,
      `year` int NOT NULL,
      `is_weekend` tinyint(1) NOT NULL DEFAULT '0',
      PRIMARY KEY (`date_key`),
      UNIQUE KEY `full_date` (`full_date`),
      KEY `idx_swamp_dim_date_year_month` (`year`,`month_num`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    f"""
    CREATE TABLE IF NOT EXISTS `{DWH_DB_NAME}`.`dim_product` (
      `product_key` int NOT NULL AUTO_INCREMENT,
      `product_id_oltp` int NOT NULL,
      `sku` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
      `product_name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
      `category_name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
      `storage_temp_type` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
      `min_temp_celsius` decimal(4,1) NOT NULL,
      `max_temp_celsius` decimal(4,1) NOT NULL,
      `unit` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
      `base_cost_price` decimal(12,2) NOT NULL,
      `base_selling_price` decimal(12,2) NOT NULL,
      `shelf_life_days` int NOT NULL,
      `row_effective_date` date NOT NULL,
      `row_expired_date` date NOT NULL DEFAULT '9999-12-31',
      `is_current` tinyint(1) NOT NULL DEFAULT '1',
      PRIMARY KEY (`product_key`),
      KEY `idx_swamp_dim_product_oltp` (`product_id_oltp`),
      KEY `idx_swamp_dim_product_current` (`is_current`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    f"""
    CREATE TABLE IF NOT EXISTS `{DWH_DB_NAME}`.`dim_time` (
      `time_key` int NOT NULL,
      `hour_24` tinyint NOT NULL,
      `minute` tinyint NOT NULL,
      `time_bucket` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
      `is_rush_hour` tinyint(1) NOT NULL DEFAULT '0',
      PRIMARY KEY (`time_key`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    f"""
    CREATE TABLE IF NOT EXISTS `{DWH_DB_NAME}`.`fact_order_fulfillment` (
      `fulfillment_fact_id` bigint NOT NULL AUTO_INCREMENT,
      `date_key` int NOT NULL,
      `time_key` int NOT NULL,
      `store_key` int NOT NULL,
      `customer_key` int NOT NULL,
      `courier_key` int NOT NULL,
      `product_key` int NOT NULL,
      `order_id_oltp` int NOT NULL,
      `order_invoice` varchar(35) COLLATE utf8mb4_unicode_ci NOT NULL,
      `order_status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
      `payment_method` varchar(25) COLLATE utf8mb4_unicode_ci NOT NULL,
      `quantity_sold` int NOT NULL,
      `unit_price` decimal(12,2) NOT NULL,
      `gross_sales_amount` decimal(12,2) NOT NULL,
      `cogs_amount` decimal(12,2) NOT NULL,
      `gross_profit_amount` decimal(12,2) NOT NULL,
      `allocated_delivery_fee` decimal(10,2) NOT NULL,
      `allocated_discount_amount` decimal(10,2) NOT NULL,
      `net_sales_amount` decimal(12,2) NOT NULL,
      `picking_duration_minutes` decimal(6,2) DEFAULT NULL,
      `delivery_duration_minutes` decimal(6,2) DEFAULT NULL,
      `total_fulfillment_minutes` decimal(6,2) DEFAULT NULL,
      `delivery_distance_km` decimal(5,2) NOT NULL,
      `courier_bag_temp_celsius` decimal(4,1) DEFAULT NULL,
      `is_sla_breached` tinyint(1) NOT NULL DEFAULT '0',
      `is_cold_chain_breached` tinyint(1) NOT NULL DEFAULT '0',
      `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (`fulfillment_fact_id`),
      KEY `fk_swamp_fact_time` (`time_key`),
      KEY `fk_swamp_fact_store` (`store_key`),
      KEY `fk_swamp_fact_customer` (`customer_key`),
      KEY `fk_swamp_fact_courier` (`courier_key`),
      KEY `fk_swamp_fact_product` (`product_key`),
      KEY `idx_swamp_fact_composite` (`date_key`,`store_key`,`product_key`),
      CONSTRAINT `fk_swamp_fact_courier` FOREIGN KEY (`courier_key`) REFERENCES `dim_courier` (`courier_key`),
      CONSTRAINT `fk_swamp_fact_customer` FOREIGN KEY (`customer_key`) REFERENCES `dim_customer` (`customer_key`),
      CONSTRAINT `fk_swamp_fact_date` FOREIGN KEY (`date_key`) REFERENCES `dim_date` (`date_key`),
      CONSTRAINT `fk_swamp_fact_product` FOREIGN KEY (`product_key`) REFERENCES `dim_product` (`product_key`),
      CONSTRAINT `fk_swamp_fact_store` FOREIGN KEY (`store_key`) REFERENCES `dim_dark_store` (`store_key`),
      CONSTRAINT `fk_swamp_fact_time` FOREIGN KEY (`time_key`) REFERENCES `dim_time` (`time_key`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    f"""
    CREATE TABLE IF NOT EXISTS `{DWH_DB_NAME}`.`fact_inventory_spoilage` (
      `spoilage_fact_id` bigint NOT NULL AUTO_INCREMENT,
      `date_key` int NOT NULL,
      `store_key` int NOT NULL,
      `product_key` int NOT NULL,
      `spoilage_id_oltp` int NOT NULL,
      `batch_code` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
      `waste_reason` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
      `waste_quantity` int NOT NULL,
      `unit_cost_at_spoilage` decimal(12,2) NOT NULL,
      `total_loss_amount` decimal(12,2) NOT NULL,
      `shelf_life_days_remaining` int NOT NULL,
      `batch_holding_days` int NOT NULL,
      `is_preventable_loss` tinyint(1) NOT NULL DEFAULT '0',
      `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (`spoilage_fact_id`),
      KEY `fk_swamp_spoilage_store` (`store_key`),
      KEY `fk_swamp_spoilage_product` (`product_key`),
      KEY `idx_swamp_spoilage_composite` (`date_key`,`store_key`,`product_key`),
      CONSTRAINT `fk_swamp_spoilage_date` FOREIGN KEY (`date_key`) REFERENCES `dim_date` (`date_key`),
      CONSTRAINT `fk_swamp_spoilage_product` FOREIGN KEY (`product_key`) REFERENCES `dim_product` (`product_key`),
      CONSTRAINT `fk_swamp_spoilage_store` FOREIGN KEY (`store_key`) REFERENCES `dim_dark_store` (`store_key`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """
]

def ensure_swamp_database_and_schema():
    """
    Memastikan database target `grabmart_now_dwh_swamp` beserta seluruh
    tabel skemanya terbuat otomatis secara idempotensial.
    """
    print(f"\n[AUTO-SETUP] Memeriksa database '{DWH_DB_NAME}'...")
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DWH_DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        print(f"  ✓ Database '{DWH_DB_NAME}' terverifikasi aktif.")
        
        cur.execute(f"USE `{DWH_DB_NAME}`;")
        cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
        for stmt in SWAMP_DDL_STATEMENTS:
            cur.execute(stmt)
        cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
    conn.commit()
    conn.close()
    print(f"  ✓ Skema 8 tabel DWH Swamp berhasil divalidasi/dibuat.\n")

# ==============================================================================
# 3. KONEKSI & VALIDATOR CHECKUP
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
    """Memeriksa jumlah baris pada seluruh tabel di grabmart_now_dwh_swamp."""
    counts = {}
    with conn.cursor() as cur:
        for tbl in reversed(DWH_TABLES_TRUNCATE_ORDER):
            cur.execute(f"SELECT COUNT(*) FROM `{DWH_DB_NAME}`.`{tbl}`")
            counts[tbl] = cur.fetchone()[0]
    return counts

def print_dwh_validator_report(counts):
    """Menampilkan laporan visual status database Data Swamp saat ini."""
    total_rows = sum(counts.values())
    print("\n" + "=" * 70)
    print("    GRABMART NOW (DATA SWAMP) - DATABASE VALIDATOR CHECKUP")
    print("=" * 70)
    print(f"{'#':<3} | {'Nama Tabel DWH Swamp':<27} | {'Jumlah Baris':<16} | {'Status':<12}")
    print("-" * 70)
    
    idx = 1
    for tbl, cnt in counts.items():
        status = "KOSONG" if cnt == 0 else "TERISI"
        print(f"{idx:<3} | {tbl:<27} | {cnt:<16,d} | {status:<12}")
        idx += 1
        
    print("-" * 70)
    print(f"TOTAL BARIS DWH SWAMP SAAT INI : {total_rows:,d} Baris")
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
    """Mengosongkan seluruh tabel DWH Swamp dengan aman."""
    print(f"\n[PROSES] Mengosongkan seluruh tabel pada database '{DWH_DB_NAME}'...")
    with conn.cursor() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
        for tbl in DWH_TABLES_TRUNCATE_ORDER:
            cur.execute(f"TRUNCATE TABLE `{DWH_DB_NAME}`.`{tbl}`;")
            print(f"  ✓ Tabel '{tbl}' berhasil di-truncate.")
        cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
    conn.commit()
    print("[SUKSES] Seluruh tabel DWH Swamp berhasil dikosongkan 100%!\n")

def interactive_menu_flow(conn):
    """Menjalankan alur menu interaktif dan konfirmasi sebelum eksekusi ETL."""
    oltp_counts = check_oltp_source_status(conn)
    total_oltp_orders = oltp_counts.get('orders', 0)
    
    if total_oltp_orders == 0:
        print("\n" + "!" * 70)
        print(f"[PERINGATAN KRUSIAL] Database OLTP '{OLTP_DB_NAME}' masih KOSONG!")
        print("Pipeline ETL membutuhkan data transaksi sumber untuk di-extract.")
        print(f"Silakan jalankan generator OLTP terlebih dahulu:")
        print(f"  > python DBMS/oltp/DB-RUN-ME.py")
        print("!" * 70 + "\n")
        confirm = input("Apakah Anda tetap ingin melanjutkan hanya untuk mengisi dimensi statis? (y/n): ").strip().lower()
        if confirm != 'y':
            print("[INFO] Operasi ETL Swamp dibatalkan. Skrip ditutup.")
            sys.exit(0)
    
    counts = run_dwh_validator_checkup(conn)
    total_dwh_rows = print_dwh_validator_report(counts)
    
    if total_dwh_rows == 0:
        print(f"\n[NOTIFIKASI] Database '{DWH_DB_NAME}' terdeteksi KOSONG (0 baris).")
        print("Aman untuk langsung mengeksekusi pipeline ETL Data Swamp.")
        print("\nPILIHAN MENU:")
        print("  1. Mulai Eksekusi ETL Swamp (Extract, Raw Transform, Load)")
        print("  2. Batal & Keluar")
        
        while True:
            choice = input("\nMasukkan pilihan [1-2]: ").strip()
            if choice == '1':
                return True
            elif choice == '2':
                print("[INFO] Operasi dibatalkan. Skrip ditutup.")
                sys.exit(0)
            else:
                print("Pilihan tidak valid, silakan ketik 1 atau 2.")
    else:
        print(f"\n[PERINGATAN] Database '{DWH_DB_NAME}' SUDAH BERISI DATA ({total_dwh_rows:,d} baris)!")
        print("PILIHAN MENU:")
        print("  1. Truncate (Kosongkan) Seluruh Tabel DWH Swamp Lalu Mulai ETL")
        print("  2. Truncate Khusus Tabel Fakta Saja (Dimensi Tetap Dipertahankan)")
        print("  3. Batal & Keluar")
        
        while True:
            choice = input("\nMasukkan pilihan [1-3]: ").strip()
            if choice == '1':
                confirm = input(f"Yakin ingin MENGHAPUS SEMUA DATA di '{DWH_DB_NAME}'? (y/n): ").strip().lower()
                if confirm == 'y':
                    truncate_all_dwh_tables(conn)
                    return True
                else:
                    print("[INFO] Truncate dibatalkan. Skrip ditutup.")
                    sys.exit(0)
            elif choice == '2':
                print(f"[PROSES] Mengosongkan tabel fakta pada '{DWH_DB_NAME}'...")
                with conn.cursor() as cur:
                    cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
                    cur.execute(f"TRUNCATE TABLE `{DWH_DB_NAME}`.`fact_order_fulfillment`;")
                    cur.execute(f"TRUNCATE TABLE `{DWH_DB_NAME}`.`fact_inventory_spoilage`;")
                    cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
                conn.commit()
                print("  ✓ Tabel fakta berhasil dikosongkan. Melanjutkan ETL fakta...")
                return True
            elif choice == '3':
                print("[INFO] Operasi dibatalkan. Skrip ditutup.")
                sys.exit(0)
            else:
                print("Pilihan tidak valid, silakan ketik 1, 2, atau 3.")

# ==============================================================================
# 4. FUNGSI TRANSFORMASI & PEMUATAN DIMENSI
# ==============================================================================
def etl_dim_date(conn, start_year=2020, end_year=2025):
    """Mengisi dimensi waktu kalender (dim_date)."""
    print("[1/8] Memproses Dimensi Tanggal (dim_date)...")
    cur_date = date(start_year, 1, 1)
    end_date = date(end_year, 12, 31)
    
    insert_query = f"""
        INSERT IGNORE INTO `{DWH_DB_NAME}`.`dim_date` (
            date_key, full_date, day_of_week, day_name,
            day_of_month, month_num, month_name, quarter, year, is_weekend
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    
    rows = []
    while cur_date <= end_date:
        d_key = int(cur_date.strftime("%Y%m%d"))
        d_dow = cur_date.isoweekday()
        d_name = cur_date.strftime("%A")
        d_dom = cur_date.day
        d_m = cur_date.month
        d_mname = cur_date.strftime("%B")
        d_q = (cur_date.month - 1) // 3 + 1
        d_y = cur_date.year
        d_wknd = 1 if d_dow in [6, 7] else 0
        
        rows.append((d_key, cur_date, d_dow, d_name, d_dom, d_m, d_mname, d_q, d_y, d_wknd))
        cur_date += timedelta(days=1)
        
    with conn.cursor() as cur:
        cur.executemany(insert_query, rows)
    conn.commit()
    print(f"  ✓ Berhasil memuat {len(rows):,d} tanggal ke 'dim_date'.")

def etl_dim_time(conn):
    """Mengisi dimensi waktu granular jam dan menit (dim_time)."""
    print("[2/8] Memproses Dimensi Waktu (dim_time)...")
    insert_query = f"""
        INSERT IGNORE INTO `{DWH_DB_NAME}`.`dim_time` (
            time_key, hour_24, minute, time_bucket, is_rush_hour
        ) VALUES (%s, %s, %s, %s, %s)
    """
    rows = []
    for h in range(24):
        for m in range(60):
            t_key = h * 100 + m
            if 6 <= h < 12:
                bucket = "Morning (06-11)"
            elif 12 <= h < 17:
                bucket = "Afternoon (12-16)"
            elif 17 <= h < 22:
                bucket = "Evening (17-21)"
            else:
                bucket = "Night (22-05)"
                
            is_rush = 1 if ((8 <= h <= 10) or (12 <= h <= 13) or (17 <= h <= 20)) else 0
            rows.append((t_key, h, m, bucket, is_rush))
            
    with conn.cursor() as cur:
        cur.executemany(insert_query, rows)
    conn.commit()
    print(f"  ✓ Berhasil memuat {len(rows):,d} menit ke 'dim_time'.")

def etl_dim_dark_store(conn):
    """Mengisi dimensi dark store."""
    print("[3/8] Memproses Dimensi Dark Store (dim_dark_store)...")
    query = f"""
        INSERT INTO `{DWH_DB_NAME}`.`dim_dark_store` (
            store_id_oltp, store_code, store_name, city, district,
            storage_capacity_category, latitude, longitude
        )
        SELECT 
            store_id, store_code, store_name, city, district,
            CASE 
                WHEN max_storage_volume_m3 >= 2000.0 THEN 'Large'
                WHEN max_storage_volume_m3 >= 1200.0 THEN 'Medium'
                ELSE 'Small'
            END AS storage_capacity_category,
            latitude, longitude
        FROM `{OLTP_DB_NAME}`.`dark_stores`
        ON DUPLICATE KEY UPDATE 
            store_name = VALUES(store_name),
            storage_capacity_category = VALUES(storage_capacity_category);
    """
    with conn.cursor() as cur:
        cur.execute(query)
        affected = cur.rowcount
    conn.commit()
    print(f"  ✓ Berhasil memuat {affected:,d} toko ke 'dim_dark_store'.")

def etl_dim_customer(conn):
    """Mengisi dimensi customer."""
    print("[4/8] Memproses Dimensi Pelanggan (dim_customer)...")
    query = f"""
        INSERT INTO `{DWH_DB_NAME}`.`dim_customer` (
            customer_id_oltp, full_name, email, phone_number, default_delivery_address
        )
        SELECT 
            customer_id, full_name, email, phone_number, default_delivery_address
        FROM `{OLTP_DB_NAME}`.`customers`
        ON DUPLICATE KEY UPDATE 
            full_name = VALUES(full_name),
            default_delivery_address = VALUES(default_delivery_address);
    """
    with conn.cursor() as cur:
        cur.execute(query)
        affected = cur.rowcount
    conn.commit()
    print(f"  ✓ Berhasil memuat {affected:,d} pelanggan ke 'dim_customer'.")

def etl_dim_courier(conn):
    """Mengisi dimensi kurir."""
    print("[5/8] Memproses Dimensi Kurir (dim_courier)...")
    query = f"""
        INSERT INTO `{DWH_DB_NAME}`.`dim_courier` (
            courier_id_oltp, courier_code, full_name, vehicle_type, bag_type, assigned_store_name
        )
        SELECT 
            c.courier_id, c.courier_code, c.full_name, c.vehicle_type, c.bag_type, ds.store_name
        FROM `{OLTP_DB_NAME}`.`couriers` c
        JOIN `{OLTP_DB_NAME}`.`dark_stores` ds ON c.assigned_store_id = ds.store_id
        ON DUPLICATE KEY UPDATE 
            assigned_store_name = VALUES(assigned_store_name),
            vehicle_type = VALUES(vehicle_type);
    """
    with conn.cursor() as cur:
        cur.execute(query)
        affected = cur.rowcount
    conn.commit()
    print(f"  ✓ Berhasil memuat {affected:,d} kurir ke 'dim_courier'.")

def etl_dim_product_scd2(conn):
    """Mengisi dimensi produk (SCD Type 2)."""
    print("[6/8] Memproses Dimensi Produk (dim_product - SCD Type 2)...")
    query = f"""
        INSERT INTO `{DWH_DB_NAME}`.`dim_product` (
            product_id_oltp, sku, product_name, category_name, storage_temp_type,
            min_temp_celsius, max_temp_celsius, unit, base_cost_price,
            base_selling_price, shelf_life_days, row_effective_date, row_expired_date, is_current
        )
        SELECT 
            p.product_id, p.sku, p.product_name, cat.category_name, cat.storage_temp_type,
            cat.min_temp_celsius, cat.max_temp_celsius, p.unit, p.cost_price,
            p.selling_price, p.standard_shelf_life_days, DATE(p.created_at), '9999-12-31', 1
        FROM `{OLTP_DB_NAME}`.`products` p
        JOIN `{OLTP_DB_NAME}`.`product_categories` cat ON p.category_id = cat.category_id
        ON DUPLICATE KEY UPDATE 
            base_selling_price = VALUES(base_selling_price),
            is_current = VALUES(is_current);
    """
    with conn.cursor() as cur:
        cur.execute(query)
        affected = cur.rowcount
    conn.commit()
    print(f"  ✓ Berhasil memuat {affected:,d} master SKU ke 'dim_product'.")

# ==============================================================================
# 5. FUNGSI TRANSFORMASI & PEMUATAN FAKTA (WEAK / LOOSE FILTERING)
# ==============================================================================
def etl_fact_inventory_spoilage(conn):
    """Mengisi tabel fakta kerugian limbah (fact_inventory_spoilage)."""
    print("[7/8] Memproses Fakta Limbah Inventaris (fact_inventory_spoilage)...")
    query = f"""
        INSERT INTO `{DWH_DB_NAME}`.`fact_inventory_spoilage` (
            date_key, store_key, product_key, spoilage_id_oltp, batch_code,
            waste_reason, waste_quantity, unit_cost_at_spoilage, total_loss_amount,
            shelf_life_days_remaining, batch_holding_days, is_preventable_loss, created_at
        )
        SELECT 
            CAST(DATE_FORMAT(sl.logged_at, '%Y%m%d') AS UNSIGNED) AS date_key,
            ds.store_key,
            dp.product_key,
            sl.spoilage_id,
            ib.batch_code,
            sl.waste_reason,
            sl.waste_quantity,
            ib.unit_cost_at_received AS unit_cost_at_spoilage,
            sl.total_loss_amount,
            DATEDIFF(ib.expiry_date, DATE(sl.logged_at)) AS shelf_life_days_remaining,
            DATEDIFF(DATE(sl.logged_at), ib.received_date) AS batch_holding_days,
            CASE 
                WHEN sl.waste_reason IN ('temperature_abuse', 'damaged_packaging', 'Damaged in Storage', 'Handling Damage', 'Temperature Abuse') THEN 1 
                ELSE 0 
            END AS is_preventable_loss,
            sl.logged_at
        FROM `{OLTP_DB_NAME}`.`spoilage_logs` sl
        JOIN `{OLTP_DB_NAME}`.`inventory_batches` ib ON sl.batch_id = ib.batch_id
        JOIN `{DWH_DB_NAME}`.`dim_dark_store` ds ON sl.store_id = ds.store_id_oltp
        JOIN `{DWH_DB_NAME}`.`dim_product` dp ON sl.product_id = dp.product_id_oltp AND dp.is_current = 1
        ORDER BY sl.spoilage_id;
    """
    with conn.cursor() as cur:
        cur.execute(query)
        affected = cur.rowcount
    conn.commit()
    print(f"  ✓ Berhasil memuat {affected:,d} catatan fakta limbah ke 'fact_inventory_spoilage'.")

def etl_fact_order_fulfillment(conn, batch_size=ORDERS_BATCH_CHUNK_SIZE):
    """
    ============================================================================
    [DATA SWAMP ENGINE: WEAK / LOOSE FILTERING SCENARIO]
    ============================================================================
    Karakteristik Data Swamp yang direplikasi di sini:
    1. TANPA FILTER STATUS: Seluruh pesanan diserap mentah-mentah (termasuk
       cancelled, pending, picking, dispatched).
    2. GHOST REVENUE: Omzet dari pesanan batal (~Rp 6,1 Miliar) ikut diakui.
    3. POLUSI NILAI NULL: Metrik waktu pengiriman (picking, delivery, total)
       dibiarkan NULL untuk seluruh pesanan batal / non-delivered.
    4. THE SLA PARADOX: Evaluasi durasi NULL > 30 menghasilkan NULL (falsy),
       sehingga pesanan yang batal dicatat 'SLA Aman / Tepat Waktu' (is_sla_breached=0).
    5. POLUSI TELEMETRI: Suhu tas kurir dibiarkan NULL.
    ============================================================================
    """
    print("[8/8] Memproses Fakta Pemenuhan Pesanan (fact_order_fulfillment - DATA SWAMP)...")
    
    with conn.cursor() as cur:
        cur.execute(f"SELECT MIN(order_id), MAX(order_id), COUNT(*) FROM `{OLTP_DB_NAME}`.`orders`;")
        min_order_id, max_order_id, total_orders = cur.fetchone()
        
    if not total_orders or total_orders == 0:
        print("  [INFO] Tidak ada data transaksi orders di OLTP. Lewati fakta pesanan.")
        return 0

    print(f"  >> Total Pesanan di OLTP : {total_orders:,d} order (ID: {min_order_id} s/d {max_order_id})")
    print(f"  >> Mode Ekstraksi        : RAW / WEAK FILTERING (Seluruh status diserap)")
    print(f"  >> Ukuran Batch          : {batch_size:,d} pesanan per iterasi chunking.\n")

    # PERHATIKAN: Query ini TIDAK memiliki klausul `AND o.order_status = 'delivered'`!
    insert_chunk_query = f"""
    INSERT INTO `{DWH_DB_NAME}`.`fact_order_fulfillment` (
        `date_key`,
        `time_key`,
        `store_key`,
        `customer_key`,
        `courier_key`,
        `product_key`,
        `order_id_oltp`,
        `order_invoice`,
        `order_status`,
        `payment_method`,
        `quantity_sold`,
        `unit_price`,
        `gross_sales_amount`,
        `cogs_amount`,
        `gross_profit_amount`,
        `allocated_delivery_fee`,
        `allocated_discount_amount`,
        `net_sales_amount`,
        `picking_duration_minutes`,
        `delivery_duration_minutes`,
        `total_fulfillment_minutes`,
        `delivery_distance_km`,
        `courier_bag_temp_celsius`,
        `is_sla_breached`,
        `is_cold_chain_breached`,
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
        ROUND(oi.`quantity` * dp.`base_cost_price`, 2) AS `cogs_amount`,
        ROUND(oi.`total_price` - (oi.`quantity` * dp.`base_cost_price`), 2) AS `gross_profit_amount`,
        ROUND(o.`delivery_fee` * (oi.`total_price` / NULLIF(o.`subtotal_amount`, 0)), 2) AS `allocated_delivery_fee`,
        ROUND(o.`discount_amount` * (oi.`total_price` / NULLIF(o.`subtotal_amount`, 0)), 2) AS `allocated_discount_amount`,
        ROUND(
            oi.`total_price` 
            - (o.`discount_amount` * (oi.`total_price` / NULLIF(o.`subtotal_amount`, 0))) 
            + (o.`delivery_fee` * (oi.`total_price` / NULLIF(o.`subtotal_amount`, 0))), 
            2
        ) AS `net_sales_amount`,
        -- Polusi Data Swamp: Durasi menjadi NULL jika delivered_at / packed_at tidak ada
        ROUND(TIMESTAMPDIFF(SECOND, dl.`picking_started_at`, dl.`packed_ready_at`) / 60.0, 2) AS `picking_duration_minutes`,
        ROUND(TIMESTAMPDIFF(SECOND, dl.`courier_picked_at`, dl.`delivered_at`) / 60.0, 2) AS `delivery_duration_minutes`,
        ROUND(TIMESTAMPDIFF(SECOND, dl.`placed_at`, dl.`delivered_at`) / 60.0, 2) AS `total_fulfillment_minutes`,
        COALESCE(dl.`delivery_distance_km`, 0.00) AS `delivery_distance_km`,
        dl.`courier_bag_temp_celsius`,
        -- The SLA Paradox: Evaluasi NULL > 30 menghasilkan 0 (dianggap tepat waktu!)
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
            
            print(f"  [SWAMP BATCH] {batch_idx:02d}/{total_batches:02d} (Orders #{cur_start_id:,} - #{cur_end_id:,}) -> {inserted_count:,d} items ({pct:5.1f}%) [{throughput:,.0f} baris/dtk]")
            
            cur_start_id = cur_end_id + 1
            batch_idx += 1

    elapsed = max(time.time() - start_time, 0.001)
    overall_speed = total_inserted_fact / elapsed
    print(f"  ✓ Selesai memuat {total_inserted_fact:,d} baris fakta Swamp dalam {elapsed:.1f} detik ({overall_speed:,.0f} baris/dtk).")
    return total_inserted_fact

# ==============================================================================
# 6. AUDIT DIAGNOSTIK ANOMALI DATA SWAMP (SWAMP TELEMETRY)
# ==============================================================================
def run_swamp_diagnostic_audit(conn):
    """
    Menampilkan audit komprehensif mengenai tingkat polusi data pada Data Swamp.
    Metrik ini adalah bukti ilmiah konkret untuk pembahasan laporan UAS!
    """
    print("\n" + "=" * 80)
    print("      DIAGNOSTIK & AUDIT POLUSI DATA SWAMP (DATA QUALITY ASSESSMENT)")
    print("=" * 80)
    
    with conn.cursor() as cur:
        # 1. Total Baris & Pesanan
        cur.execute(f"SELECT COUNT(*), COUNT(DISTINCT order_id_oltp) FROM `{DWH_DB_NAME}`.`fact_order_fulfillment`;")
        total_facts, total_orders = cur.fetchone()
        
        # 2. Total Ghost Revenue (dari pesanan cancelled/pending/picking/dispatched)
        cur.execute(f"""
            SELECT 
                COUNT(*),
                COUNT(DISTINCT order_id_oltp),
                COALESCE(SUM(gross_sales_amount), 0),
                COALESCE(SUM(net_sales_amount), 0)
            FROM `{DWH_DB_NAME}`.`fact_order_fulfillment`
            WHERE order_status != 'delivered';
        """)
        ghost_items, ghost_orders, ghost_gross, ghost_net = cur.fetchone()
        
        # 3. Baris dengan Durasi Pengiriman NULL (Data Polusi)
        cur.execute(f"""
            SELECT COUNT(*) 
            FROM `{DWH_DB_NAME}`.`fact_order_fulfillment` 
            WHERE total_fulfillment_minutes IS NULL;
        """)
        null_duration_facts = cur.fetchone()[0]
        
        # 4. The SLA Paradox (Pesanan Batal tapi dicatat 'Tepat Waktu' SLA=0)
        cur.execute(f"""
            SELECT COUNT(DISTINCT order_id_oltp)
            FROM `{DWH_DB_NAME}`.`fact_order_fulfillment`
            WHERE order_status = 'cancelled' AND is_sla_breached = 0;
        """)
        sla_paradox_orders = cur.fetchone()[0]

        # 5. Total Gross Revenue Total
        cur.execute(f"SELECT COALESCE(SUM(gross_sales_amount), 0) FROM `{DWH_DB_NAME}`.`fact_order_fulfillment`;")
        total_swamp_gross = float(cur.fetchone()[0])
        
        # 6. Realized Sales (Penjualan Nyata yang Sukses Diantar)
        cur.execute(f"""
            SELECT COALESCE(SUM(gross_sales_amount), 0) 
            FROM `{DWH_DB_NAME}`.`fact_order_fulfillment`
            WHERE order_status = 'delivered';
        """)
        realized_gross = float(cur.fetchone()[0])

    pollution_rate = (ghost_items / total_facts * 100.0) if total_facts > 0 else 0.0

    print(f"{'#':<3} | {'Indikator Anomali Data Swamp':<38} | {'Nilai Terukur':<25} | {'Kategori Dampak':<12}")
    print("-" * 85)
    print(f"{'1':<3} | {'Total Fakta Pesanan Terekstrak':<38} | {total_facts:<25,d} | {'Baseline':<12}")
    print(f"{'2':<3} | {'Item Pesanan Non-Delivered (Polusi)':<38} | {ghost_items:<25,d} | {'Kritis ⚠️':<12}")
    print(f"{'3':<3} | {'Pesanan Batal / In-Flight Lolos':<38} | {ghost_orders:<25,d} | {'Kritis ⚠️':<12}")
    print(f"{'4':<3} | {'Ghost Gross Revenue (Omzet Fiktif)':<38} | Rp {float(ghost_gross):<22,.2f} | {'Fatal Finansial':<12}")
    print(f"{'5':<3} | {'Omzet Riil yang Valid (Realized)':<38} | Rp {realized_gross:<22,.2f} | {'Omzet Nyata':<12}")
    print(f"{'6':<3} | {'Baris dengan Nilai Durasi NULL':<38} | {null_duration_facts:<25,d} | {'Kerusakan BI ⚠️':<12}")
    print(f"{'7':<3} | {'The SLA Paradox (Batal Tapi Tepat Waktu)':<38} | {sla_paradox_orders:<25,d} pesanan | {'Bias Metrik ⚠️':<12}")
    print(f"{'8':<3} | {'Tingkat Polusi Data (Data Pollution Rate)':<38} | {pollution_rate:<24.2f}% | {'Data Swamp':<12}")
    print("=" * 85)
    
    print("\n" + "!" * 80)
    print(">> KESIMPULAN AUDIT DATA SWAMP:")
    print(f"   Database '{DWH_DB_NAME}' terbukti terkontaminasi polusi sebesar {pollution_rate:.1f}%!")
    print(f"   Terdapat Rp {float(ghost_gross):,.2f} omzet palsu dari pesanan yang tidak pernah")
    print(f"   berhasil diantar ke konsumen. Data ini TIDAK DAPAT DIAUDIT untuk laporan keuangan.")
    print("!" * 80 + "\n")

# ==============================================================================
# 7. ENTRY POINT UTAMA
# ==============================================================================
def main():
    print("\n" + "=" * 80)
    print("   GRABMART NOW - DATA SWAMP PIPELINE ENGINE (WEAK FILTERING SIMULATION)")
    print("   Mata Kuliah : Pangkalan Data (Kelas B) - Universitas Udayana")
    print(f"   Database    : {OLTP_DB_NAME} (Sumber) ===> {DWH_DB_NAME} (Target Swamp)")
    print("=" * 80)
    
    # 1. Pastikan database dan skema target sudah ada (Auto-DDL)
    ensure_swamp_database_and_schema()
    
    conn = get_db_connection()
    try:
        # 2. Menu interaktif & validator
        should_proceed = interactive_menu_flow(conn)
        if not should_proceed:
            return
            
        print("\n" + "=" * 80)
        print(">> MEMULAI EKSEKUSI PIPELINE DATA SWAMP...")
        print("=" * 80)
        
        # 3. Eksekusi pemuatan dimensi
        etl_dim_date(conn)
        etl_dim_time(conn)
        etl_dim_dark_store(conn)
        etl_dim_customer(conn)
        etl_dim_courier(conn)
        etl_dim_product_scd2(conn)
        
        # 4. Eksekusi pemuatan fakta dengan weak filtering
        etl_fact_inventory_spoilage(conn)
        etl_fact_order_fulfillment(conn, batch_size=ORDERS_BATCH_CHUNK_SIZE)
        
        # 5. Jalankan audit diagnostik polusi Data Swamp
        run_swamp_diagnostic_audit(conn)
        
        print("[SUKSES] Seluruh alur simulasi Data Swamp berhasil dieksekusi 100%!")
        
    except Exception as e:
        conn.rollback()
        print(f"\n[FATAL ERROR] Terjadi kegagalan pada pipeline Data Swamp: {e}")
        raise e
    finally:
        conn.close()
        print("[KONEKSI] Koneksi MySQL ditutup dengan aman.\n")

if __name__ == '__main__':
    main()
