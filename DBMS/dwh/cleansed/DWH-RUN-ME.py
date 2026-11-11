"""
================================================================================
SCRIPT PIPELINE ETL + DATA CLEANSING - GRABMART NOW (DWH CLEANSED)
Mata Kuliah : Pangkalan Data (Kelas B) - Universitas Udayana
Studi Kasus : GrabMart Now (Quick Commerce with Cold Chain Logistics & FEFO)
Sumber Data : grabmart_now_dirty        (data ori OLTP 3NF, mengandung masalah kualitas)
Target Data : grabmart_now_dwh_cleansed (Kimball Star Schema + metadata ETL)
================================================================================
Alur pipeline (setiap tahap tercatat di tabel metadata ETL):

  [0] SETUP      Membuat database target + tabel (auto-DDL) dan menu konfirmasi.
  [1] PROFILING  Menghitung masalah kualitas data di sumber      -> etl_cleansing_log
  [2] DIMENSI    Memuat 6 dimensi + membersihkan nama, email,
                 telepon, kota + unknown member (key = -1)        -> etl_cleansing_log
  [3] STAGING    Menyalin baris pesanan delivered ke staging, lalu
                 validasi, perbaikan, dan deduplikasi             -> etl_rejected_rows
  [4] LOAD       Memuat baris yang lolos ke tabel fakta           -> etl_cleansing_log
  [5] AUDIT      Rekonsiliasi, kualitas data, integritas relasi   -> etl_audit_log

Prinsip: data sumber (OLTP) TIDAK PERNAH diubah. Pembersihan terjadi di staging
area di dalam database DWH, sehingga data ori tetap utuh untuk penelusuran.

Cara menjalankan (dari folder utama repo, venv aktif):
  export DB_PORT=8889 DB_PASSWORD=root        # sesuaikan dengan server MySQL
  python DBMS/dwh/cleansed/DWH-RUN-ME.py      # tambahkan --yes untuk lewati menu
================================================================================
"""

import os
import sys
import time
import re
from datetime import date, datetime, timedelta
import pymysql

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# ==============================================================================
# 1. KONFIGURASI
# ==============================================================================
DB_CONFIG_COMMON = {
    'host': os.getenv('DB_HOST', '127.0.0.1'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'charset': 'utf8mb4',
    'autocommit': False,
}

OLTP_DB_NAME = os.getenv('OLTP_DB_NAME', 'grabmart_now_dirty')
DWH_DB_NAME = os.getenv('DWH_DB_NAME', 'grabmart_now_dwh_cleansed')

DDL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'dump', 'table', 'ddl_grabmart_now_dwh_cleansed.sql')

# Aturan bisnis kualitas data
VALID_DATE_START = date(2020, 1, 1)      # rentang dim_date
VALID_DATE_END = date(2025, 12, 31)
TEMP_VALID_MIN = -30.0                   # rentang wajar sensor suhu tas kurir (C)
TEMP_VALID_MAX = 60.0
SLA_MINUTES = 30.0

ORDERS_BATCH_CHUNK_SIZE = 25000
AUTO_YES = '--yes' in sys.argv
RUN_ID = datetime.now().strftime('RUN-%Y%m%d-%H%M%S')

DWH_TABLES_TRUNCATE_ORDER = [
    'fact_order_fulfillment', 'fact_inventory_spoilage',
    'dim_courier', 'dim_customer', 'dim_dark_store', 'dim_date', 'dim_product', 'dim_time',
    'etl_cleansing_log', 'etl_rejected_rows', 'etl_audit_log',
]
STAR_TABLES = DWH_TABLES_TRUNCATE_ORDER[:8]

# ==============================================================================
# 2. UTILITAS
# ==============================================================================
def connect(database=None):
    cfg = DB_CONFIG_COMMON.copy()
    if database:
        cfg['database'] = database
    try:
        return pymysql.connect(**cfg)
    except pymysql.MySQLError as e:
        print(f"\n[ERROR] Gagal terhubung ke MySQL ({database or 'server'}) "
              f"di {cfg['host']}:{cfg['port']}: {e}")
        print("Pastikan server MySQL (MAMP/XAMPP/Laragon) aktif, lalu cek DB_PORT dan DB_PASSWORD.")
        sys.exit(1)


def run(conn, sql, params=None):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.rowcount


def scalar(conn, sql, params=None):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else None


def log_rule(conn, stage, code, table, description, action, rows, unit='baris item', orders=None):
    run(conn, f"""
        INSERT INTO `{DWH_DB_NAME}`.`etl_cleansing_log`
            (`run_id`, `stage`, `rule_code`, `target_table`, `description`, `action`, `rows_affected`,
             `unit`, `orders_affected`)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (RUN_ID, stage, code, table, description, action, int(rows or 0), unit,
          None if orders is None else int(orders)))


def fmt(n):
    return f"{int(n or 0):,d}".replace(',', '.')


def rupiah(x):
    return "Rp " + f"{float(x or 0):,.2f}".replace(',', '_').replace('.', ',').replace('_', '.')


def canonical_name(value):
    """Spasi dirapikan + Title Case: '  I MADE  SURYA ' -> 'I Made Surya'."""
    return ' '.join((value or '').split()).title()


def canonical_email(value):
    return (value or '').strip().lower()


def canonical_phone(value):
    """Standar internasional +62: '0812...' -> '+62812...', '62812...' -> '+62812...'."""
    p = re.sub(r'[\s\-()]', '', value or '')
    if p.startswith('+'):
        return p
    if p.startswith('0'):
        return '+62' + p[1:]
    if p.startswith('62'):
        return '+' + p
    return p

# ==============================================================================
# 3. TAHAP 0 - SETUP & MENU
# ==============================================================================
def ensure_schema():
    print(f"\n[0] SETUP: memastikan database '{DWH_DB_NAME}' dan seluruh tabelnya ada...")
    conn = connect()
    try:
        run(conn, f"CREATE DATABASE IF NOT EXISTS `{DWH_DB_NAME}` "
                  f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        run(conn, f"USE `{DWH_DB_NAME}`;")
        with open(DDL_PATH, encoding='utf-8') as f:
            lines = [ln for ln in f.read().splitlines() if not ln.strip().startswith('--')]
        statements = [s.strip() for s in '\n'.join(lines).split(';') if s.strip()]
        for stmt in statements:
            run(conn, stmt)
        conn.commit()
        print(f"  ✓ {len(statements)} perintah DDL dijalankan (CREATE TABLE IF NOT EXISTS).")
    finally:
        conn.close()


def interactive_menu(conn):
    oltp_orders = scalar(conn, f"SELECT COUNT(*) FROM `{OLTP_DB_NAME}`.`orders`")
    if not oltp_orders:
        print(f"\n[ERROR] Sumber '{OLTP_DB_NAME}' kosong. Jalankan generator data ori terlebih dahulu.")
        sys.exit(1)

    print("\n" + "=" * 70)
    print(f"  STATUS DWH '{DWH_DB_NAME}'")
    print("=" * 70)
    total = 0
    for tbl in DWH_TABLES_TRUNCATE_ORDER:
        cnt = scalar(conn, f"SELECT COUNT(*) FROM `{DWH_DB_NAME}`.`{tbl}`")
        total += cnt
        print(f"  {tbl:<28} {fmt(cnt):>12} baris")
    print("-" * 70)
    print(f"  Sumber OLTP '{OLTP_DB_NAME}': {fmt(oltp_orders)} pesanan")

    if AUTO_YES:
        return True
    if total == 0:
        ans = input("\nDWH masih kosong. Mulai pipeline ETL + cleansing? (y/n): ").strip().lower()
    else:
        ans = input("\nDWH sudah berisi. Kosongkan semua tabel lalu jalankan ulang (full reload)? (y/n): ").strip().lower()
    return ans == 'y'


def truncate_all(conn):
    print("\n[0] Mengosongkan tabel DWH untuk full reload...")
    run(conn, "SET FOREIGN_KEY_CHECKS = 0;")
    for tbl in DWH_TABLES_TRUNCATE_ORDER:
        run(conn, f"TRUNCATE TABLE `{DWH_DB_NAME}`.`{tbl}`;")
    run(conn, f"DROP TABLE IF EXISTS `{DWH_DB_NAME}`.`stg_order_lines`;")
    run(conn, "SET FOREIGN_KEY_CHECKS = 1;")
    conn.commit()
    print("  ✓ Seluruh tabel DWH dan staging dikosongkan.")

# ==============================================================================
# 4. TAHAP 1 - PROFILING DATA SUMBER
# ==============================================================================
def profile_source(conn):
    """Menghitung masalah kualitas data di seluruh sumber OLTP (sebelum ETL)."""
    print("\n[1] PROFILING: memeriksa kualitas data ori di sumber...")
    o = OLTP_DB_NAME
    results = []

    # Dimensi: dihitung di Python agar identik dengan aturan perbaikannya
    with conn.cursor() as cur:
        cur.execute(f"SELECT `full_name`, `email`, `phone_number` FROM `{o}`.`customers`")
        customers = cur.fetchall()
        cur.execute(f"SELECT `city`, `district` FROM `{o}`.`dark_stores`")
        stores = cur.fetchall()
    results.append(('C01', 'customers', 'Nama pelanggan tidak baku (spasi berlebih / huruf tidak seragam)',
                    sum(1 for n, _, _ in customers if n != canonical_name(n)), 'pelanggan'))
    results.append(('C02', 'customers', 'Nomor telepon tidak berformat +62',
                    sum(1 for _, _, p in customers if p != canonical_phone(p)), 'pelanggan'))
    results.append(('C03', 'customers', 'Email tidak huruf kecil / berspasi',
                    sum(1 for _, e, _ in customers if e != canonical_email(e)), 'pelanggan'))
    results.append(('C04', 'dark_stores', 'Nama kota / kecamatan tidak baku',
                    sum(1 for c, d in stores if c != canonical_name(c) or d != canonical_name(d)), 'toko'))

    sql_checks = [
        ('F00', 'orders', 'Pesanan berstatus selain delivered (pending/picking/dispatched/cancelled)', 'pesanan',
         f"SELECT COUNT(*) FROM `{o}`.`orders` WHERE `order_status` <> 'delivered'"),
        ('F03', 'orders', 'total_amount tidak sama dengan subtotal + ongkir - diskon', 'pesanan',
         f"SELECT COUNT(*) FROM `{o}`.`orders` "
         f"WHERE ABS(`total_amount` - (`subtotal_amount` + `delivery_fee` - `discount_amount`)) > 0.01"),
        ('V01', 'orders', 'Tanggal pesanan di luar rentang 2020-2025', 'pesanan',
         f"SELECT COUNT(*) FROM `{o}`.`orders` "
         f"WHERE `created_at` < '{VALID_DATE_START}' OR `created_at` >= '{VALID_DATE_END + timedelta(days=1)}'"),
        ('V02', 'delivery_logs', 'Pesanan delivered tanpa delivered_at (NULL)', 'pesanan',
         f"SELECT COUNT(*) FROM `{o}`.`delivery_logs` dl JOIN `{o}`.`orders` o2 ON o2.`order_id` = dl.`order_id` "
         f"WHERE o2.`order_status` = 'delivered' AND dl.`delivered_at` IS NULL"),
        ('V03', 'delivery_logs', 'Urutan waktu tidak logis (diterima sebelum dipesan / diambil kurir)', 'pesanan',
         f"SELECT COUNT(*) FROM `{o}`.`delivery_logs` "
         f"WHERE `delivered_at` < `placed_at` OR `delivered_at` < `courier_picked_at`"),
        ('V04', 'order_items', 'Kuantitas item <= 0', 'baris item',
         f"SELECT COUNT(*) FROM `{o}`.`order_items` WHERE `quantity` <= 0"),
        ('F01', 'order_items', 'Harga satuan = 0', 'baris item',
         f"SELECT COUNT(*) FROM `{o}`.`order_items` WHERE `unit_price` = 0"),
        ('F02', 'delivery_logs', f'Suhu tas kurir di luar {TEMP_VALID_MIN:g} s/d {TEMP_VALID_MAX:g} C (sensor error)',
         'pesanan',
         f"SELECT COUNT(*) FROM `{o}`.`delivery_logs` "
         f"WHERE `courier_bag_temp_celsius` < {TEMP_VALID_MIN} OR `courier_bag_temp_celsius` > {TEMP_VALID_MAX}"),
        ('D01', 'order_items', 'Baris item duplikat (pesanan + produk sama)', 'baris item',
         f"SELECT COALESCE(SUM(c - 1), 0) FROM (SELECT COUNT(*) AS c FROM `{o}`.`order_items` "
         f"GROUP BY `order_id`, `product_id` HAVING c > 1) x"),
        ('R01', 'orders', 'Pesanan dengan customer_id yang tidak ada (orphan)', 'pesanan',
         f"SELECT COUNT(*) FROM `{o}`.`orders` o2 LEFT JOIN `{o}`.`customers` c ON c.`customer_id` = o2.`customer_id` "
         f"WHERE c.`customer_id` IS NULL"),
        ('R02', 'order_items', 'Item dengan batch_id yang tidak ada (orphan)', 'baris item',
         f"SELECT COUNT(*) FROM `{o}`.`order_items` oi LEFT JOIN `{o}`.`inventory_batches` b ON b.`batch_id` = oi.`batch_id` "
         f"WHERE b.`batch_id` IS NULL"),
    ]
    for code, tbl, desc, unit, sql in sql_checks:
        results.append((code, tbl, desc, scalar(conn, sql), unit))

    print(f"  {'Kode':<5} {'Tabel sumber':<15} {'Masalah':<70} {'Jumlah':>9} Satuan")
    print("  " + "-" * 112)
    for code, tbl, desc, cnt, unit in results:
        print(f"  {code:<5} {tbl:<15} {desc:<70} {fmt(cnt):>9} {unit}")
        log_rule(conn, 'PROFILING', code, tbl, desc, 'DETECTED', cnt, unit=unit)
    conn.commit()
    return {r[0]: r[3] for r in results}

# ==============================================================================
# 5. TAHAP 2 - DIMENSI (DENGAN CLEANSING)
# ==============================================================================
def load_dim_date(conn):
    rows = []
    d = VALID_DATE_START
    while d <= VALID_DATE_END:
        dow = d.isoweekday()
        rows.append((d.year * 10000 + d.month * 100 + d.day, d, dow, d.strftime('%A'), d.day,
                     d.month, d.strftime('%B'), (d.month - 1) // 3 + 1, d.year, 1 if dow in (6, 7) else 0))
        d += timedelta(days=1)
    with conn.cursor() as cur:
        cur.executemany(f"""
            INSERT INTO `{DWH_DB_NAME}`.`dim_date` (`date_key`, `full_date`, `day_of_week`, `day_name`,
                `day_of_month`, `month_num`, `month_name`, `quarter`, `year`, `is_weekend`)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""", rows)
    return len(rows)


def load_dim_time(conn):
    rows = []
    for h in range(24):
        for m in range(60):
            if 6 <= h < 12:
                bucket = 'Morning (06-11)'
            elif 12 <= h < 17:
                bucket = 'Afternoon (12-16)'
            elif 17 <= h < 22:
                bucket = 'Evening (17-21)'
            else:
                bucket = 'Night (22-05)'
            rows.append((h * 100 + m, h, m, bucket, 1 if h in (11, 12, 13, 18, 19, 20) else 0))
    with conn.cursor() as cur:
        cur.executemany(f"""
            INSERT INTO `{DWH_DB_NAME}`.`dim_time` (`time_key`, `hour_24`, `minute`, `time_bucket`, `is_rush_hour`)
            VALUES (%s, %s, %s, %s, %s)""", rows)
    return len(rows)


def load_dim_dark_store(conn):
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT `store_id`, `store_code`, `store_name`, `city`, `district`, `max_storage_volume_m3`,
                   `latitude`, `longitude`
            FROM `{OLTP_DB_NAME}`.`dark_stores` ORDER BY `store_id`""")
        src = cur.fetchall()
    fixed = 0
    rows = []
    for sid, code, name, city, district, vol, lat, lon in src:
        c_city, c_dist = canonical_name(city), canonical_name(district)
        if c_city != city or c_dist != district:
            fixed += 1
        vol = float(vol)
        cap = 'Small' if vol < 400.0 else ('Medium' if vol <= 500.0 else 'Large')
        rows.append((sid, code.strip(), ' '.join(name.split()), c_city, c_dist, cap, lat, lon))
    with conn.cursor() as cur:
        cur.executemany(f"""
            INSERT INTO `{DWH_DB_NAME}`.`dim_dark_store` (`store_id_oltp`, `store_code`, `store_name`, `city`,
                `district`, `storage_capacity_category`, `latitude`, `longitude`)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""", rows)
    log_rule(conn, 'CLEANSING', 'C04', 'dim_dark_store',
             'Kota & kecamatan di-TRIM dan dijadikan Title Case', 'FIXED', fixed, unit='toko')
    return len(rows), fixed


def load_dim_customer(conn):
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT `customer_id`, `full_name`, `email`, `phone_number`, `default_delivery_address`
            FROM `{OLTP_DB_NAME}`.`customers` ORDER BY `customer_id`""")
        src = cur.fetchall()
    fx_name = fx_phone = fx_email = 0
    rows = []
    for cid, name, email, phone, addr in src:
        n, e, p = canonical_name(name), canonical_email(email), canonical_phone(phone)
        fx_name += n != name
        fx_email += e != email
        fx_phone += p != phone
        rows.append((cid, n, e, p, ' '.join((addr or '').split())))
    with conn.cursor() as cur:
        # Unknown member (Kimball): penampung transaksi yang pelanggannya tidak ditemukan
        cur.execute(f"""
            INSERT INTO `{DWH_DB_NAME}`.`dim_customer` (`customer_key`, `customer_id_oltp`, `full_name`,
                `email`, `phone_number`, `default_delivery_address`)
            VALUES (-1, -1, 'Unknown Customer', 'unknown@grabmart.invalid', '-', '-')""")
        cur.executemany(f"""
            INSERT INTO `{DWH_DB_NAME}`.`dim_customer` (`customer_id_oltp`, `full_name`, `email`,
                `phone_number`, `default_delivery_address`)
            VALUES (%s, %s, %s, %s, %s)""", rows)
    log_rule(conn, 'CLEANSING', 'C01', 'dim_customer', 'Nama di-TRIM, spasi ganda dirapatkan, Title Case',
             'FIXED', fx_name, unit='pelanggan')
    log_rule(conn, 'CLEANSING', 'C02', 'dim_customer', 'Telepon distandarkan ke format +62',
             'FIXED', fx_phone, unit='pelanggan')
    log_rule(conn, 'CLEANSING', 'C03', 'dim_customer', 'Email di-TRIM dan dijadikan huruf kecil',
             'FIXED', fx_email, unit='pelanggan')
    return len(rows), fx_name, fx_phone, fx_email


def load_dim_courier(conn):
    run(conn, f"""
        INSERT INTO `{DWH_DB_NAME}`.`dim_courier` (`courier_key`, `courier_id_oltp`, `courier_code`, `full_name`,
            `vehicle_type`, `bag_type`, `assigned_store_name`)
        VALUES (-1, -1, 'UNKNOWN', 'Unknown Courier', '-', '-', '-')""")
    return run(conn, f"""
        INSERT INTO `{DWH_DB_NAME}`.`dim_courier` (`courier_id_oltp`, `courier_code`, `full_name`,
            `vehicle_type`, `bag_type`, `assigned_store_name`)
        SELECT c.`courier_id`, TRIM(c.`courier_code`), TRIM(c.`full_name`), c.`vehicle_type`, c.`bag_type`,
               TRIM(s.`store_name`)
        FROM `{OLTP_DB_NAME}`.`couriers` c
        JOIN `{OLTP_DB_NAME}`.`dark_stores` s ON s.`store_id` = c.`assigned_store_id`
        ORDER BY c.`courier_id`""")


def load_dim_product(conn):
    return run(conn, f"""
        INSERT INTO `{DWH_DB_NAME}`.`dim_product` (`product_id_oltp`, `sku`, `product_name`, `category_name`,
            `storage_temp_type`, `min_temp_celsius`, `max_temp_celsius`, `unit`, `base_cost_price`,
            `base_selling_price`, `shelf_life_days`, `row_effective_date`, `row_expired_date`, `is_current`)
        SELECT p.`product_id`, p.`sku`, TRIM(p.`product_name`), cat.`category_name`, cat.`storage_temp_type`,
               cat.`min_temp_celsius`, cat.`max_temp_celsius`, p.`unit`, p.`cost_price`, p.`selling_price`,
               p.`standard_shelf_life_days`, DATE(p.`created_at`), '9999-12-31', 1
        FROM `{OLTP_DB_NAME}`.`products` p
        JOIN `{OLTP_DB_NAME}`.`product_categories` cat ON cat.`category_id` = p.`category_id`
        ORDER BY p.`product_id`""")


def load_dimensions(conn):
    print("\n[2] DIMENSI: memuat dimensi sambil membersihkan atribut...")
    print(f"  ✓ dim_date       : {fmt(load_dim_date(conn))} hari kalender (2020-2025)")
    print(f"  ✓ dim_time       : {fmt(load_dim_time(conn))} menit (24 jam)")
    n, fx = load_dim_dark_store(conn)
    print(f"  ✓ dim_dark_store : {fmt(n)} toko | kota/kecamatan diperbaiki: {fmt(fx)}")
    n, fn, fp, fe = load_dim_customer(conn)
    print(f"  ✓ dim_customer   : {fmt(n)} pelanggan + 1 unknown member | diperbaiki: "
          f"nama {fmt(fn)}, telepon {fmt(fp)}, email {fmt(fe)}")
    print(f"  ✓ dim_courier    : {fmt(load_dim_courier(conn))} kurir + 1 unknown member")
    print(f"  ✓ dim_product    : {fmt(load_dim_product(conn))} produk (SCD Type 2 siap)")
    conn.commit()

# ==============================================================================
# 6. TAHAP 3 - STAGING, VALIDASI, PERBAIKAN, DEDUPLIKASI
# ==============================================================================
def build_staging(conn):
    print("\n[3] STAGING: menyalin baris pesanan delivered dari sumber ke staging area...")
    o, w = OLTP_DB_NAME, DWH_DB_NAME
    t0 = time.time()
    run(conn, f"DROP TABLE IF EXISTS `{w}`.`stg_order_lines`;")
    run(conn, f"""
        CREATE TABLE `{w}`.`stg_order_lines` (
          `order_item_id` int NOT NULL, `order_id` int NOT NULL, `product_id` int NOT NULL,
          `batch_id` int NOT NULL, `quantity` int NOT NULL,
          `unit_price` decimal(12,2) NOT NULL, `total_price` decimal(12,2) NOT NULL,
          `order_invoice` varchar(35) NOT NULL, `customer_id` int NOT NULL, `store_id` int NOT NULL,
          `courier_id` int DEFAULT NULL, `order_status` varchar(20) NOT NULL, `payment_method` varchar(25) NOT NULL,
          `subtotal_amount` decimal(12,2) NOT NULL, `delivery_fee` decimal(10,2) NOT NULL,
          `discount_amount` decimal(10,2) NOT NULL, `total_amount` decimal(12,2) NOT NULL,
          `order_created_at` datetime NOT NULL,
          `placed_at` datetime DEFAULT NULL, `picking_started_at` datetime DEFAULT NULL,
          `packed_ready_at` datetime DEFAULT NULL, `courier_picked_at` datetime DEFAULT NULL,
          `delivered_at` datetime DEFAULT NULL, `delivery_distance_km` decimal(5,2) DEFAULT NULL,
          `courier_bag_temp_celsius` decimal(4,1) DEFAULT NULL,
          `cost_price` decimal(12,2) NOT NULL, `storage_temp_type` varchar(20) NOT NULL,
          `max_temp_celsius` decimal(4,1) NOT NULL,
          `reject_code` varchar(10) DEFAULT NULL, `reject_reason` varchar(150) DEFAULT NULL,
          PRIMARY KEY (`order_item_id`), KEY `idx_stg_order` (`order_id`), KEY `idx_stg_reject` (`reject_code`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""")
    staged = run(conn, f"""
        INSERT INTO `{w}`.`stg_order_lines`
        SELECT oi.`order_item_id`, oi.`order_id`, oi.`product_id`, oi.`batch_id`, oi.`quantity`,
               oi.`unit_price`, oi.`total_price`,
               o.`order_invoice`, o.`customer_id`, o.`store_id`, o.`courier_id`, o.`order_status`,
               o.`payment_method`, o.`subtotal_amount`, o.`delivery_fee`, o.`discount_amount`, o.`total_amount`,
               o.`created_at`,
               dl.`placed_at`, dl.`picking_started_at`, dl.`packed_ready_at`, dl.`courier_picked_at`,
               dl.`delivered_at`, dl.`delivery_distance_km`, dl.`courier_bag_temp_celsius`,
               p.`cost_price`, cat.`storage_temp_type`, cat.`max_temp_celsius`,
               NULL, NULL
        FROM `{o}`.`order_items` oi
        JOIN `{o}`.`orders` o ON o.`order_id` = oi.`order_id` AND o.`order_status` = 'delivered'
        LEFT JOIN `{o}`.`delivery_logs` dl ON dl.`order_id` = o.`order_id`
        JOIN `{o}`.`products` p ON p.`product_id` = oi.`product_id`
        JOIN `{o}`.`product_categories` cat ON cat.`category_id` = p.`category_id`""")
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT COUNT(*), COUNT(DISTINCT oi.`order_id`) FROM `{o}`.`order_items` oi
            JOIN `{o}`.`orders` o ON o.`order_id` = oi.`order_id` WHERE o.`order_status` <> 'delivered'""")
        filtered, filtered_orders = cur.fetchone()
    log_rule(conn, 'CLEANSING', 'F00', 'stg_order_lines',
             'Item dari pesanan non-delivered tidak diambil (bukan pendapatan riil)', 'FILTERED',
             filtered, orders=filtered_orders)
    conn.commit()
    print(f"  ✓ {fmt(staged)} baris item pesanan delivered masuk staging "
          f"({fmt(filtered)} item non-delivered disaring) [{time.time() - t0:.1f} dtk]")
    return staged


def validate_and_fix(conn):
    print("\n[3] CLEANSING: validasi, perbaikan, dan deduplikasi di staging...")
    w = DWH_DB_NAME
    stg = f"`{w}`.`stg_order_lines`"
    end_excl = VALID_DATE_END + timedelta(days=1)

    # --- Aturan penolakan (dijalankan berurutan, satu baris hanya diberi satu alasan) ---
    rejections = [
        ('V01', 'Tanggal pesanan di luar rentang dim_date (2020-2025)',
         f"`order_created_at` < '{VALID_DATE_START}' OR `order_created_at` >= '{end_excl}'"),
        ('V02', 'Pesanan delivered tanpa waktu diterima (delivered_at NULL)',
         "`delivered_at` IS NULL"),
        ('V03', 'Urutan waktu tidak logis (diterima sebelum dipesan / diambil kurir)',
         "`delivered_at` < `placed_at` OR `delivered_at` < `courier_picked_at`"),
        ('V04', 'Kuantitas item tidak valid (<= 0)',
         "`quantity` <= 0"),
    ]
    def lines_and_orders(cond):
        """Jumlah baris item dan pesanan berbeda yang memenuhi kondisi (dihitung sebelum diubah)."""
        with conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*), COUNT(DISTINCT `order_id`) FROM {stg} WHERE {cond}")
            return cur.fetchone()

    def report(code, label, lines, orders, text):
        print(f"  ✓ {code} {label:<12}: {fmt(lines):>7} baris item | {fmt(orders):>6} pesanan | {text}")

    for code, reason, cond in rejections:
        n = run(conn, f"UPDATE {stg} SET `reject_code` = %s, `reject_reason` = %s "
                      f"WHERE `reject_code` IS NULL AND ({cond})", (code, reason))
        orders = scalar(conn, f"SELECT COUNT(DISTINCT `order_id`) FROM {stg} WHERE `reject_code` = %s", (code,))
        log_rule(conn, 'CLEANSING', code, 'stg_order_lines', reason, 'REJECTED', n, orders=orders)
        report(code, 'ditolak', n, orders, reason)

    # Deduplikasi: satu produk hanya boleh muncul sekali per pesanan, simpan ID terkecil
    n = run(conn, f"""
        UPDATE {stg} s
        JOIN (SELECT `order_item_id`,
                     ROW_NUMBER() OVER (PARTITION BY `order_id`, `product_id` ORDER BY `order_item_id`) AS rn
              FROM {stg}) d ON d.`order_item_id` = s.`order_item_id`
        SET s.`reject_code` = 'D01', s.`reject_reason` = 'Baris item duplikat (pesanan + produk sama)'
        WHERE d.rn > 1 AND s.`reject_code` IS NULL""")
    orders = scalar(conn, f"SELECT COUNT(DISTINCT `order_id`) FROM {stg} WHERE `reject_code` = 'D01'")
    log_rule(conn, 'CLEANSING', 'D01', 'stg_order_lines', 'Baris item duplikat (pesanan + produk sama)',
             'REJECTED', n, orders=orders)
    report('D01', 'deduplikasi', n, orders, 'Salinan duplikat dibuang, baris pertama dipertahankan')

    # --- Aturan perbaikan (hanya untuk baris yang lolos) ---
    cond = "`reject_code` IS NULL AND `unit_price` = 0 AND `quantity` > 0 AND `total_price` > 0"
    _, orders = lines_and_orders(cond)
    n = run(conn, f"UPDATE {stg} SET `unit_price` = ROUND(`total_price` / `quantity`, 2) WHERE {cond}")
    log_rule(conn, 'CLEANSING', 'F01', 'stg_order_lines',
             'Harga satuan 0 dihitung ulang dari total_price / quantity', 'FIXED', n, orders=orders)
    report('F01', 'diperbaiki', n, orders, 'Harga satuan 0 dihitung ulang dari total / kuantitas')

    cond = (f"`reject_code` IS NULL AND (`courier_bag_temp_celsius` < {TEMP_VALID_MIN} "
            f"OR `courier_bag_temp_celsius` > {TEMP_VALID_MAX})")
    _, orders = lines_and_orders(cond)
    n = run(conn, f"UPDATE {stg} SET `courier_bag_temp_celsius` = NULL WHERE {cond}")
    log_rule(conn, 'CLEANSING', 'F02', 'stg_order_lines',
             'Suhu sensor tidak wajar diubah menjadi NULL (tidak dihitung sebagai cold chain breach)',
             'FIXED', n, orders=orders)
    report('F02', 'diperbaiki', n, orders, 'Suhu sensor tidak wajar -> NULL')

    # --- Aturan penandaan (tetap dimuat, dicatat) ---
    n, orders = lines_and_orders(
        "`reject_code` IS NULL AND ABS(`total_amount` - (`subtotal_amount` + `delivery_fee` - `discount_amount`)) > 0.01")
    log_rule(conn, 'CLEANSING', 'F03', 'stg_order_lines',
             'total_amount tidak konsisten: diabaikan, net_sales dihitung dari komponennya', 'FLAGGED', n, orders=orders)
    report('F03', 'ditandai', n, orders, 'total_amount tidak dipakai, net_sales dihitung dari komponen')

    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT COUNT(*), COUNT(DISTINCT s.`order_id`) FROM {stg} s
            LEFT JOIN `{OLTP_DB_NAME}`.`customers` c ON c.`customer_id` = s.`customer_id`
            WHERE s.`reject_code` IS NULL AND c.`customer_id` IS NULL""")
        n, orders = cur.fetchone()
    log_rule(conn, 'CLEANSING', 'R01', 'stg_order_lines',
             'Pelanggan tidak ditemukan: diarahkan ke unknown member (customer_key = -1)', 'DEFAULTED', n, orders=orders)
    report('R01', 'default', n, orders, 'Pelanggan tidak ada -> Unknown Customer (-1)')

    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT COUNT(*), COUNT(DISTINCT s.`order_id`) FROM {stg} s
            LEFT JOIN `{OLTP_DB_NAME}`.`inventory_batches` b ON b.`batch_id` = s.`batch_id`
            WHERE s.`reject_code` IS NULL AND b.`batch_id` IS NULL""")
        n, orders = cur.fetchone()
    log_rule(conn, 'CLEANSING', 'R02', 'stg_order_lines',
             'Batch tidak ditemukan: penjualan tetap dimuat (fakta tidak memakai batch)', 'FLAGGED', n, orders=orders)
    report('R02', 'ditandai', n, orders, 'Batch tidak ada, penjualan tetap dimuat')

    # --- Karantina: salin baris yang ditolak beserta nilai mentahnya ---
    n = run(conn, f"""
        INSERT INTO `{w}`.`etl_rejected_rows` (`run_id`, `source_table`, `source_pk`, `order_id`,
            `rule_code`, `reason`, `gross_amount`, `raw_values`)
        SELECT %s, 'order_items', `order_item_id`, `order_id`, `reject_code`, `reject_reason`, `total_price`,
               CONCAT_WS(' | ', CONCAT('qty=', `quantity`), CONCAT('unit_price=', `unit_price`),
                         CONCAT('created_at=', `order_created_at`), CONCAT('placed_at=', IFNULL(`placed_at`, 'NULL')),
                         CONCAT('delivered_at=', IFNULL(`delivered_at`, 'NULL')))
        FROM {stg} WHERE `reject_code` IS NOT NULL ORDER BY `order_item_id`""", (RUN_ID,))
    conn.commit()
    print(f"  ✓ Karantina       : {fmt(n):>7} baris ditolak disalin ke etl_rejected_rows")

# ==============================================================================
# 7. TAHAP 4 - LOAD TABEL FAKTA
# ==============================================================================
def load_fact_order_fulfillment(conn, batch_size=ORDERS_BATCH_CHUNK_SIZE):
    print("\n[4] LOAD: memuat baris bersih ke fact_order_fulfillment...")
    w = DWH_DB_NAME
    lo, hi = None, None
    with conn.cursor() as cur:
        cur.execute(f"SELECT MIN(`order_id`), MAX(`order_id`) FROM `{w}`.`stg_order_lines`")
        lo, hi = cur.fetchone()
    if lo is None:
        print("  [INFO] Staging kosong, tidak ada fakta yang dimuat.")
        return 0

    query = f"""
    INSERT INTO `{w}`.`fact_order_fulfillment` (
        `date_key`, `time_key`, `store_key`, `customer_key`, `courier_key`, `product_key`,
        `order_id_oltp`, `order_invoice`, `order_status`, `payment_method`,
        `quantity_sold`, `unit_price`, `gross_sales_amount`, `cogs_amount`, `gross_profit_amount`,
        `allocated_delivery_fee`, `allocated_discount_amount`, `net_sales_amount`,
        `picking_duration_minutes`, `delivery_duration_minutes`, `total_fulfillment_minutes`,
        `delivery_distance_km`, `courier_bag_temp_celsius`, `is_sla_breached`, `is_cold_chain_breached`,
        `created_at`)
    SELECT
        CAST(DATE_FORMAT(s.`order_created_at`, '%%Y%%m%%d') AS UNSIGNED),
        CAST(DATE_FORMAT(s.`order_created_at`, '%%H%%i') AS UNSIGNED),
        ds.`store_key`,
        COALESCE(dc.`customer_key`, -1),
        COALESCE(dcr.`courier_key`, -1),
        dp.`product_key`,
        s.`order_id`, s.`order_invoice`, s.`order_status`, s.`payment_method`,
        s.`quantity`, s.`unit_price`, s.`total_price`,
        ROUND(s.`quantity` * s.`cost_price`, 2),
        ROUND(s.`total_price` - s.`quantity` * s.`cost_price`, 2),
        ROUND(s.`delivery_fee` * (s.`total_price` / NULLIF(s.`subtotal_amount`, 0)), 2),
        ROUND(s.`discount_amount` * (s.`total_price` / NULLIF(s.`subtotal_amount`, 0)), 2),
        ROUND(s.`total_price`
              - s.`discount_amount` * (s.`total_price` / NULLIF(s.`subtotal_amount`, 0))
              + s.`delivery_fee` * (s.`total_price` / NULLIF(s.`subtotal_amount`, 0)), 2),
        ROUND(TIMESTAMPDIFF(SECOND, s.`picking_started_at`, s.`packed_ready_at`) / 60.0, 2),
        ROUND(TIMESTAMPDIFF(SECOND, s.`courier_picked_at`, s.`delivered_at`) / 60.0, 2),
        ROUND(TIMESTAMPDIFF(SECOND, s.`placed_at`, s.`delivered_at`) / 60.0, 2),
        COALESCE(s.`delivery_distance_km`, 0.00),
        s.`courier_bag_temp_celsius`,
        CASE WHEN TIMESTAMPDIFF(SECOND, s.`placed_at`, s.`delivered_at`) / 60.0 > {SLA_MINUTES} THEN 1 ELSE 0 END,
        CASE WHEN s.`storage_temp_type` IN ('chilled', 'frozen')
                  AND s.`courier_bag_temp_celsius` > s.`max_temp_celsius` THEN 1 ELSE 0 END,
        s.`order_created_at`
    FROM `{w}`.`stg_order_lines` s
    JOIN `{w}`.`dim_dark_store` ds ON ds.`store_id_oltp` = s.`store_id`
    LEFT JOIN `{w}`.`dim_customer` dc ON dc.`customer_id_oltp` = s.`customer_id` AND dc.`customer_key` > 0
    LEFT JOIN `{w}`.`dim_courier` dcr ON dcr.`courier_id_oltp` = s.`courier_id` AND dcr.`courier_key` > 0
    JOIN `{w}`.`dim_product` dp ON dp.`product_id_oltp` = s.`product_id` AND dp.`is_current` = 1
    WHERE s.`reject_code` IS NULL AND s.`order_id` BETWEEN %s AND %s
    ORDER BY s.`order_item_id`
    """
    total, start, idx = 0, lo, 1
    batches = (hi - lo + batch_size) // batch_size
    t0 = time.time()
    with conn.cursor() as cur:
        while start <= hi:
            end = min(start + batch_size - 1, hi)
            cur.execute(query, (start, end))
            conn.commit()
            total += cur.rowcount
            pct = (end - lo + 1) / (hi - lo + 1) * 100
            print(f"  [PROGRESS] Batch {idx:02d}/{batches:02d} (Orders #{start:,} - #{end:,}) "
                  f"-> {cur.rowcount:,} baris ({pct:5.1f}%)")
            start, idx = end + 1, idx + 1
    orders = scalar(conn, f"SELECT COUNT(DISTINCT `order_id_oltp`) FROM `{w}`.`fact_order_fulfillment`")
    log_rule(conn, 'LOAD', 'L01', 'fact_order_fulfillment', 'Baris fakta pesanan bersih dimuat', 'LOADED',
             total, orders=orders)
    conn.commit()
    print(f"  ✓ {fmt(total)} baris fakta dimuat dalam {time.time() - t0:.1f} detik.")
    return total


def load_fact_inventory_spoilage(conn):
    print("\n[4] LOAD: memuat fact_inventory_spoilage...")
    w, o = DWH_DB_NAME, OLTP_DB_NAME
    n = run(conn, f"""
        INSERT INTO `{w}`.`fact_inventory_spoilage` (`date_key`, `store_key`, `product_key`, `spoilage_id_oltp`,
            `batch_code`, `waste_reason`, `waste_quantity`, `unit_cost_at_spoilage`, `total_loss_amount`,
            `shelf_life_days_remaining`, `batch_holding_days`, `is_preventable_loss`, `created_at`)
        SELECT CAST(DATE_FORMAT(sl.`logged_at`, '%Y%m%d') AS UNSIGNED), ds.`store_key`, dp.`product_key`,
               sl.`spoilage_id`, ib.`batch_code`, sl.`waste_reason`, sl.`waste_quantity`,
               ib.`unit_cost_at_received`, sl.`total_loss_amount`,
               DATEDIFF(ib.`expiry_date`, DATE(sl.`logged_at`)),
               DATEDIFF(DATE(sl.`logged_at`), ib.`received_date`),
               CASE WHEN sl.`waste_reason` IN ('temperature_abuse', 'damaged_packaging') THEN 1 ELSE 0 END,
               sl.`logged_at`
        FROM `{o}`.`spoilage_logs` sl
        JOIN `{o}`.`inventory_batches` ib ON ib.`batch_id` = sl.`batch_id`
        JOIN `{w}`.`dim_dark_store` ds ON ds.`store_id_oltp` = sl.`store_id`
        JOIN `{w}`.`dim_product` dp ON dp.`product_id_oltp` = sl.`product_id` AND dp.`is_current` = 1
        ORDER BY sl.`spoilage_id`""")
    log_rule(conn, 'LOAD', 'L02', 'fact_inventory_spoilage',
             'Baris fakta limbah dimuat (is_preventable_loss memakai nilai ENUM sumber)', 'LOADED', n,
             unit='catatan limbah')
    conn.commit()
    print(f"  ✓ {fmt(n)} baris fakta limbah dimuat.")
    return n

# ==============================================================================
# 8. TAHAP 5 - AUDIT
# ==============================================================================
def run_audit(conn):
    print("\n[5] AUDIT: rekonsiliasi, kualitas data, dan integritas referensial...")
    w, o = DWH_DB_NAME, OLTP_DB_NAME
    f = f"`{w}`.`fact_order_fulfillment`"
    stg = f"`{w}`.`stg_order_lines`"
    checks = []

    def add(group, name, expected, actual, money=False):
        ok = abs(float(expected or 0) - float(actual or 0)) < 0.01
        show = rupiah if money else fmt
        checks.append((group, name, show(expected), show(actual), 'PASS' if ok else 'FAIL'))

    def info(group, name, actual):
        checks.append((group, name, '-', fmt(actual), 'INFO'))

    # --- Rekonsiliasi: setiap baris sumber harus terhitung (dimuat atau ditolak dengan alasan) ---
    src_lines = scalar(conn, f"""SELECT COUNT(*) FROM `{o}`.`order_items` oi
        JOIN `{o}`.`orders` o2 ON o2.`order_id` = oi.`order_id` WHERE o2.`order_status` = 'delivered'""")
    stg_lines = scalar(conn, f"SELECT COUNT(*) FROM {stg}")
    fact_lines = scalar(conn, f"SELECT COUNT(*) FROM {f}")
    rej_lines = scalar(conn, f"SELECT COUNT(*) FROM `{w}`.`etl_rejected_rows`")
    add('Rekonsiliasi', 'Item delivered di sumber = item di staging', src_lines, stg_lines)
    add('Rekonsiliasi', 'Item staging = dimuat ke fakta + ditolak', stg_lines, fact_lines + rej_lines)

    stg_rev = scalar(conn, f"SELECT COALESCE(SUM(`total_price`), 0) FROM {stg}")
    fact_rev = scalar(conn, f"SELECT COALESCE(SUM(`gross_sales_amount`), 0) FROM {f}")
    rej_rev = scalar(conn, f"SELECT COALESCE(SUM(`gross_amount`), 0) FROM `{w}`.`etl_rejected_rows`")
    add('Rekonsiliasi', 'Omzet staging = omzet dimuat + omzet ditolak', stg_rev, float(fact_rev) + float(rej_rev), money=True)

    src_orders = scalar(conn, f"SELECT COUNT(*) FROM `{o}`.`orders` WHERE `order_status` = 'delivered'")
    fact_orders = scalar(conn, f"SELECT COUNT(DISTINCT `order_id_oltp`) FROM {f}")
    full_rej = scalar(conn, f"""SELECT COUNT(*) FROM (SELECT `order_id` FROM {stg} GROUP BY `order_id`
        HAVING SUM(`reject_code` IS NULL) = 0) x""")
    add('Rekonsiliasi', 'Pesanan delivered = pesanan dimuat + pesanan ditolak penuh', src_orders, fact_orders + full_rej)

    add('Rekonsiliasi', 'Catatan limbah sumber = fakta limbah',
        scalar(conn, f"SELECT COUNT(*) FROM `{o}`.`spoilage_logs`"),
        scalar(conn, f"SELECT COUNT(*) FROM `{w}`.`fact_inventory_spoilage`"))
    add('Rekonsiliasi', 'Nilai kerugian limbah sumber = fakta limbah',
        scalar(conn, f"SELECT COALESCE(SUM(`total_loss_amount`), 0) FROM `{o}`.`spoilage_logs`"),
        scalar(conn, f"SELECT COALESCE(SUM(`total_loss_amount`), 0) FROM `{w}`.`fact_inventory_spoilage`"), money=True)
    add('Rekonsiliasi', 'Pelanggan sumber + 1 unknown = dim_customer',
        scalar(conn, f"SELECT COUNT(*) FROM `{o}`.`customers`") + 1,
        scalar(conn, f"SELECT COUNT(*) FROM `{w}`.`dim_customer`"))

    # --- Kualitas data di DWH (semua harus 0) ---
    dq = [
        ('Nama pelanggan tidak baku',
         f"SELECT COUNT(*) FROM `{w}`.`dim_customer` WHERE `customer_key` > 0 AND (`full_name` <> TRIM(`full_name`) "
         f"OR `full_name` LIKE '%%  %%' OR `full_name` COLLATE utf8mb4_bin = UPPER(`full_name`) "
         f"OR `full_name` COLLATE utf8mb4_bin = LOWER(`full_name`))"),
        ('Telepon tidak berformat +62',
         f"SELECT COUNT(*) FROM `{w}`.`dim_customer` WHERE `customer_key` > 0 AND `phone_number` NOT LIKE '+62%%'"),
        ('Email mengandung huruf besar / spasi',
         f"SELECT COUNT(*) FROM `{w}`.`dim_customer` WHERE `email` COLLATE utf8mb4_bin <> LOWER(TRIM(`email`))"),
        ('Kota toko tidak baku',
         f"SELECT COUNT(*) FROM `{w}`.`dim_dark_store` WHERE `city` <> TRIM(`city`) "
         f"OR `city` COLLATE utf8mb4_bin IN (LOWER(`city`), UPPER(`city`))"),
        ('Kuantitas <= 0', f"SELECT COUNT(*) FROM {f} WHERE `quantity_sold` <= 0"),
        ('Harga satuan <= 0', f"SELECT COUNT(*) FROM {f} WHERE `unit_price` <= 0"),
        ('Harga x kuantitas tidak sama dengan omzet baris',
         f"SELECT COUNT(*) FROM {f} WHERE ABS(`unit_price` * `quantity_sold` - `gross_sales_amount`) > 0.05"),
        ('Durasi pemenuhan negatif', f"SELECT COUNT(*) FROM {f} WHERE `total_fulfillment_minutes` < 0"),
        ('Durasi pemenuhan NULL', f"SELECT COUNT(*) FROM {f} WHERE `total_fulfillment_minutes` IS NULL"),
        ('Suhu tas di luar rentang wajar',
         f"SELECT COUNT(*) FROM {f} WHERE `courier_bag_temp_celsius` < {TEMP_VALID_MIN} "
         f"OR `courier_bag_temp_celsius` > {TEMP_VALID_MAX}"),
        ('Baris item duplikat (pesanan + produk)',
         f"SELECT COALESCE(SUM(c - 1), 0) FROM (SELECT COUNT(*) AS c FROM {f} "
         f"GROUP BY `order_id_oltp`, `product_key` HAVING c > 1) x"),
    ]
    for name, sql in dq:
        add('Kualitas data', name, 0, scalar(conn, sql))

    # --- Integritas referensial (FK dimatikan saat load, jadi dicek ulang) ---
    ri = [
        ('fact_order -> dim_date', f, 'date_key', 'dim_date', 'date_key'),
        ('fact_order -> dim_time', f, 'time_key', 'dim_time', 'time_key'),
        ('fact_order -> dim_dark_store', f, 'store_key', 'dim_dark_store', 'store_key'),
        ('fact_order -> dim_customer', f, 'customer_key', 'dim_customer', 'customer_key'),
        ('fact_order -> dim_courier', f, 'courier_key', 'dim_courier', 'courier_key'),
        ('fact_order -> dim_product', f, 'product_key', 'dim_product', 'product_key'),
        ('fact_spoilage -> dim_date', f"`{w}`.`fact_inventory_spoilage`", 'date_key', 'dim_date', 'date_key'),
    ]
    for name, ft, fk, dt, pk in ri:
        add('Integritas relasi', f'Kunci yatim {name}', 0, scalar(conn, f"""
            SELECT COUNT(*) FROM {ft} x LEFT JOIN `{w}`.`{dt}` d ON d.`{pk}` = x.`{fk}` WHERE d.`{pk}` IS NULL"""))

    info('Informasi', 'Baris fakta ke Unknown Customer (-1)',
         scalar(conn, f"SELECT COUNT(*) FROM {f} WHERE `customer_key` = -1"))
    info('Informasi', 'Baris fakta tanpa data suhu (sensor error)',
         scalar(conn, f"""SELECT COUNT(*) FROM {f} WHERE `courier_bag_temp_celsius` IS NULL"""))

    with conn.cursor() as cur:
        cur.executemany(f"""
            INSERT INTO `{w}`.`etl_audit_log` (`run_id`, `check_group`, `check_name`, `expected_value`,
                `actual_value`, `status`) VALUES (%s, %s, %s, %s, %s, %s)""",
            [(RUN_ID,) + c for c in checks])
    conn.commit()

    print(f"\n  {'Kelompok':<18} {'Pemeriksaan':<58} {'Harapan':>20} {'Aktual':>20}  Status")
    print("  " + "-" * 128)
    for group, name, exp, act, status in checks:
        print(f"  {group:<18} {name:<58} {exp:>20} {act:>20}  {status}")
    failed = [c for c in checks if c[4] == 'FAIL']
    print("  " + "-" * 128)
    if failed:
        print(f"  >> {len(failed)} pemeriksaan GAGAL. Periksa etl_audit_log dan etl_rejected_rows.")
    else:
        print("  >> SELURUH PEMERIKSAAN LULUS: setiap baris sumber terhitung dan DWH bebas masalah kualitas data.")
    return not failed


def print_summary(conn):
    print("\n" + "=" * 100)
    print("  RINGKASAN JEJAK PEMBERSIHAN (etl_cleansing_log)")
    print("=" * 100)
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT p.`rule_code`, p.`description`, p.`rows_affected`, p.`unit`,
                   c.`action`, c.`rows_affected`, c.`unit`, c.`orders_affected`
            FROM `{DWH_DB_NAME}`.`etl_cleansing_log` p
            LEFT JOIN `{DWH_DB_NAME}`.`etl_cleansing_log` c
                   ON c.`rule_code` = p.`rule_code` AND c.`stage` = 'CLEANSING' AND c.`run_id` = p.`run_id`
            WHERE p.`stage` = 'PROFILING' AND p.`run_id` = %s
            ORDER BY p.`log_id`""", (RUN_ID,))
        rows = cur.fetchall()
    print(f"  {'Kode':<5} {'Masalah di sumber':<72} {'Terdeteksi di sumber':>24}   {'Tindakan':<9} "
          f"{'Ditangani ETL':>24}")
    print("  " + "-" * 140)
    for code, desc, det, det_unit, action, handled, h_unit, h_orders in rows:
        det_s = f"{fmt(det)} {det_unit}"
        if h_unit in ('pelanggan', 'toko'):
            h_s = f"{fmt(handled)} {h_unit}"
        else:
            h_s = f"{fmt(h_orders)} pesanan" if det_unit == 'pesanan' else f"{fmt(handled)} baris item"
        print(f"  {code:<5} {desc[:72]:<72} {det_s:>24}   {(action or '-'):<9} {h_s:>24}")
    print("\n  Membaca tabel ini: 'Terdeteksi' menghitung seluruh sumber. Selisih dengan 'Ditangani' terjadi")
    print("  karena (1) masalah pada pesanan non-delivered sudah tersaring oleh F00, dan (2) baris yang sudah")
    print("  ditolak oleh aturan sebelumnya tidak dihitung lagi. Rincian per baris: etl_rejected_rows.")

# ==============================================================================
# 9. MAIN
# ==============================================================================
def main():
    print("\n" + "=" * 70)
    print("   GRABMART NOW - ETL PIPELINE + DATA CLEANSING (DWH CLEANSED)")
    print("   Mata Kuliah : Pangkalan Data (Kelas B) - Universitas Udayana")
    print(f"   Sumber      : {OLTP_DB_NAME}")
    print(f"   Target      : {DWH_DB_NAME}")
    print(f"   Run ID      : {RUN_ID}")
    print("=" * 70)

    ensure_schema()
    conn = connect()
    try:
        if not interactive_menu(conn):
            print("[INFO] Dibatalkan. Tidak ada perubahan.")
            return
        truncate_all(conn)
        t0 = time.time()
        run(conn, "SET FOREIGN_KEY_CHECKS = 0;")
        run(conn, "SET UNIQUE_CHECKS = 0;")

        profile_source(conn)
        load_dimensions(conn)
        build_staging(conn)
        validate_and_fix(conn)
        load_fact_order_fulfillment(conn)
        load_fact_inventory_spoilage(conn)

        run(conn, "SET FOREIGN_KEY_CHECKS = 1;")
        run(conn, "SET UNIQUE_CHECKS = 1;")
        conn.commit()

        passed = run_audit(conn)
        print_summary(conn)

        el = time.time() - t0
        print("\n" + "=" * 70)
        print(f"  PIPELINE SELESAI dalam {int(el // 60)} menit {int(el % 60)} detik | Run ID {RUN_ID}")
        print(f"  Status audit: {'LULUS' if passed else 'ADA YANG GAGAL'}")
        print("  Tabel jejak : etl_cleansing_log, etl_rejected_rows, etl_audit_log")
        print("=" * 70 + "\n")
    except KeyboardInterrupt:
        print("\n[DIBATALKAN] Dihentikan pengguna (Ctrl+C). Rollback...")
        conn.rollback()
    except Exception as e:
        print(f"\n[FATAL ERROR] Pipeline gagal: {e}")
        conn.rollback()
        raise
    finally:
        try:
            run(conn, "SET FOREIGN_KEY_CHECKS = 1;")
            run(conn, "SET UNIQUE_CHECKS = 1;")
            conn.commit()
        except Exception:
            pass
        conn.close()


if __name__ == '__main__':
    main()
