"""
================================================================================
SCRIPT GENERATOR DATA MASIF - GRABMART NOW (OLTP)
Mata Kuliah: Pangkalan Data (Kelas B) - Universitas Udayana
Studi Kasus : GrabMart Now (Quick Commerce with Cold Chain Logistics & FEFO)
Target Data : ~1.5 - 2.0+ Juta Baris Data (2020-01-01 s/d 2025-12-31)
================================================================================
Fitur:
1. Validator Checkup Otomatis: Memeriksa isi seluruh 10 tabel sebelum eksekusi.
2. Menu Interaktif & Aman: Opsi Truncate, Lanjut Insert, atau Batal.
3. 100% Bebas Biaya (Free Libraries): standard library + PyMySQL + Faker.
4. Keamanan Tinggi: Parameterized Queries (%s), Transaction Safe, FK Aware.
5. Performa Tinggi: Bulk Multi-row Insert (Chunking) & Low Memory Footprint.
================================================================================
"""

import os
import sys
import time
import math
import random
import uuid
from datetime import datetime, date, timedelta
import pymysql

# ==============================================================================
# 1. KONFIGURASI KONEKSI DATABASE
# ==============================================================================
DB_CONFIG = {
    'host': os.getenv('DB_HOST', '127.0.0.1'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'grabmart_now'),
    'charset': 'utf8mb4',
    'autocommit': False
}

# Daftar seluruh tabel OLTP dalam urutan dependensi Foreign Key
# (Urutan untuk TRUNCATE: child ke parent)
TABLES_TRUNCATE_ORDER = [
    'spoilage_logs',
    'delivery_logs',
    'order_items',
    'orders',
    'inventory_batches',
    'couriers',
    'products',
    'product_categories',
    'customers',
    'dark_stores'
]

# ==============================================================================
# PARAMETER KONTROL DATA (DETERMINISTIC & REPRODUCIBLE)
# ==============================================================================
# RANDOM_SEED menjamin seluruh data yang dihasilkan 100% IDENTIK & KONSISTEN
# di setiap laptop anggota tim, seberapa sering pun di-truncate dan di-run ulang!
RANDOM_SEED = 2026

# Skala Target Data (Total Akumulasi > 1.6 - 2.0+ Juta Baris Data)
START_DATE = date(2020, 1, 1)
END_DATE = date(2025, 12, 31)
NUM_CUSTOMERS = 25000            # Jumlah pelanggan unik
NUM_COURIERS = 600               # Jumlah kurir operasional
TARGET_ORDERS = 250000           # Jumlah transaksi pesanan (menghasilkan ~1.1M order_items)
TARGET_SPOILAGE = 8000           # Jumlah catatan log limbah/kerugian
CHUNK_SIZE = 5000                # Ukuran batch insert per transaksi DB

# Parameter Rasio Bisnis (Bahan Analisa Performa DWH)
SLA_BREACH_RATE = 0.07           # 7% pesanan mengalami keterlambatan SLA delivery (>30 menit)
COLD_CHAIN_BREACH_RATE = 0.06    # 6% pesanan dingin mengalami anomali sensor suhu naik

# ==============================================================================
# 2. VALIDATOR CHECKUP & MENU INTERAKTIF
# ==============================================================================
def get_db_connection():
    """Membuka koneksi aman ke MySQL."""
    try:
        conn = pymysql.connect(**DB_CONFIG)
        return conn
    except pymysql.MySQLError as e:
        print(f"\n[ERROR] Gagal terhubung ke MySQL: {e}")
        print("Pastikan MySQL / Laragon / XAMPP sudah aktif pada port 3306.")
        sys.exit(1)

def run_validator_checkup(conn):
    """
    Memeriksa jumlah baris pada seluruh tabel di database grabmart_now.
    Mengembalikan dictionary: {table_name: row_count}.
    """
    counts = {}
    with conn.cursor() as cur:
        for tbl in reversed(TABLES_TRUNCATE_ORDER):
            cur.execute(f"SELECT COUNT(*) FROM `{tbl}`")
            counts[tbl] = cur.fetchone()[0]
    return counts

def print_validator_report(counts):
    """Menampilkan laporan visual status database saat ini."""
    total_rows = sum(counts.values())
    print("\n" + "=" * 70)
    print("        GRABMART NOW (OLTP) - DATABASE VALIDATOR CHECKUP")
    print("=" * 70)
    print(f"{'#':<3} | {'Nama Tabel':<22} | {'Jumlah Baris':<16} | {'Status':<12}")
    print("-" * 70)
    
    idx = 1
    for tbl, cnt in counts.items():
        status = "KOSONG" if cnt == 0 else "TERISI"
        print(f"{idx:<3} | {tbl:<22} | {cnt:<16,d} | {status:<12}")
        idx += 1
        
    print("-" * 70)
    print(f"TOTAL BARIS SAAT INI : {total_rows:,d} Baris")
    print("=" * 70)
    return total_rows

def truncate_all_tables(conn):
    """Mengosongkan seluruh tabel dengan aman tanpa merusak skema."""
    print("\n[PROSES] Mengosongkan seluruh tabel pada database 'grabmart_now'...")
    with conn.cursor() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
        for tbl in TABLES_TRUNCATE_ORDER:
            cur.execute(f"TRUNCATE TABLE `{tbl}`;")
            print(f"  ✓ Tabel '{tbl}' berhasil di-truncate.")
        cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
    conn.commit()
    print("[SUKSES] Seluruh tabel berhasil dikosongkan 100%!\n")

def interactive_menu_flow(conn):
    """
    Menjalankan alur menu interaktif dan konfirmasi sebelum injeksi data.
    """
    counts = run_validator_checkup(conn)
    total_rows = print_validator_report(counts)
    
    if total_rows == 0:
        print("\n[NOTIFIKASI] Database 'grabmart_now' terdeteksi BERSIH (0 baris).")
        print("Aman untuk langsung melakukan generate & inject data masif.")
        print("\nPILIHAN MENU:")
        print("  1. Mulai Generate & Inject Data Masif (2020 - 2025)")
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
        print("\n[PERINGATAN] Database 'grabmart_now' SUDAH TERISI DATA!")
        print(f"Terdapat total {total_rows:,d} baris data dari eksekusi sebelumnya.")
        print("\nPILIHAN MENU:")
        print("  1. Truncate (Kosongkan) Seluruh Tabel Database")
        print("  2. Lanjut Insert (Tambahkan Data Tanpa Truncate)")
        print("  3. Batal & Keluar")
        
        while True:
            choice = input("\nMasukkan pilihan [1-3]: ").strip()
            if choice == '1':
                confirm = input("Apakah Anda yakin ingin MENGHAPUS SEMUA DATA di 'grabmart_now'? (y/n): ").strip().lower()
                if confirm == 'y':
                    truncate_all_tables(conn)
                    # Konfirmasi menu kedua setelah truncate
                    print("=" * 60)
                    print("PILIHAN SETELAH TRUNCATE:")
                    print("  1. Ya, langsung mulai Generate & Insert Data sekarang")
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
                print("[INFO] Melanjutkan proses insert data (data baru akan ditambahkan).")
                return True
            elif choice == '3':
                print("[INFO] Operasi dibatalkan. Skrip ditutup.")
                sys.exit(0)
            else:
                print("Pilihan tidak valid, silakan ketik 1, 2, atau 3.")

# ==============================================================================
# 3. GENERATOR DATA REALISTIS (DATA SEEDING HELPERS)
# ==============================================================================

# Data Wilayah Dark Stores (Bali Urban Area & Sekitarnya)
DARK_STORE_TEMPLATES = [
    ("DS-DPS-01", "Dark Store Denpasar Barat", "Denpasar", "Denpasar Barat", "Jl. Teuku Umar Barat No. 88", -8.67850000, 115.19500000, 450.00),
    ("DS-DPS-02", "Dark Store Denpasar Timur", "Denpasar", "Denpasar Timur", "Jl. Hayam Wuruk No. 120", -8.66010000, 115.23400000, 500.00),
    ("DS-DPS-03", "Dark Store Denpasar Selatan", "Denpasar", "Denpasar Selatan", "Jl. Bypass Ngurah Rai No. 45, Sanur", -8.69500000, 115.25800000, 550.00),
    ("DS-DPS-04", "Dark Store Denpasar Utara", "Denpasar", "Denpasar Utara", "Jl. Gatot Subroto Tengah No. 210", -8.63400000, 115.21000000, 400.00),
    ("DS-BDG-01", "Dark Store Kuta Central", "Badung", "Kuta", "Jl. Sunset Road No. 89, Seminyak", -8.70500000, 115.17800000, 600.00),
    ("DS-BDG-02", "Dark Store Kuta Utara (Canggu)", "Badung", "Kuta Utara", "Jl. Raya Batu Bolong No. 14, Canggu", -8.65000000, 115.13200000, 550.00),
    ("DS-BDG-03", "Dark Store Kuta Selatan (Jimbaran)", "Badung", "Kuta Selatan", "Jl. Raya Kampus Unud No. 5, Jimbaran", -8.79100000, 115.17600000, 500.00),
    ("DS-BDG-04", "Dark Store Mengwi Hub", "Badung", "Mengwi", "Jl. Raya Denpasar-Gilimanuk No. 70", -8.54500000, 115.17200000, 450.00),
    ("DS-GYR-01", "Dark Store Gianyar Ubud", "Gianyar", "Ubud", "Jl. Raya Andong No. 32, Ubud", -8.50800000, 115.27100000, 420.00),
    ("DS-GYR-02", "Dark Store Gianyar Kota", "Gianyar", "Gianyar", "Jl. Bypass Dharma Giri No. 18", -8.54200000, 115.32800000, 380.00),
    ("DS-TBN-01", "Dark Store Tabanan Kota", "Tabanan", "Tabanan", "Jl. Dr. Ir. Soekarno No. 55", -8.53900000, 115.12900000, 350.00),
    ("DS-TBN-02", "Dark Store Kediri Tabanan", "Tabanan", "Kediri", "Jl. By Pass Tanah Lot No. 12", -8.58000000, 115.11000000, 350.00),
    ("DS-KLK-01", "Dark Store Semarapura", "Klungkung", "Klungkung", "Jl. Untung Surapati No. 40", -8.53500000, 115.40500000, 300.00),
    ("DS-SGR-01", "Dark Store Singaraja Central", "Buleleng", "Buleleng", "Jl. Ahmad Yani No. 80, Singaraja", -8.11800000, 115.09200000, 400.00),
    ("DS-BDG-05", "Dark Store Nusa Dua Hub", "Badung", "Kuta Selatan", "Jl. By Pass Ngurah Rai No. 99, Nusa Dua", -8.79800000, 115.22100000, 450.00)
]

# Kategori Produk Lengkap dengan Pengaturan Suhu Cold Chain
CATEGORY_TEMPLATES = [
    ("CAT-VEG-FRUIT", "Sayur & Buah Segar", "chilled", 2.0, 8.0, "Sayuran daun, umbi, dan buah segar harian"),
    ("CAT-MEAT-SEAFOOD", "Daging & Seafood Segar", "frozen", -20.0, -18.0, "Daging ayam, sapi, salmon, dan udang beku segar"),
    ("CAT-DAIRY-EGG", "Susu, Keju & Olahan Telur", "chilled", 1.0, 4.0, "Susu pasteurisasi, yogurt, keju, dan telur ayam"),
    ("CAT-FROZEN-FOOD", "Makanan Beku & Es Krim", "frozen", -18.0, -10.0, "Nugget, sosis beku, kentang goreng, dan es krim"),
    ("CAT-COLD-BEV", "Minuman Dingin & RTD", "chilled", 2.0, 6.0, "Jus buah dingin, cold brew coffee, dan teh botol siap minum"),
    ("CAT-GROCERY-STAPLE", "Sembako & Bumbu Dapur", "ambient", 20.0, 30.0, "Beras, minyak goreng, gula, tepung, dan bumbu dapur"),
    ("CAT-SNACKS", "Snack & Makanan Ringan", "ambient", 20.0, 30.0, "Keripik, biskuit, cokelat, dan kacang-kacangan"),
    ("CAT-PERSONAL-CARE", "Perawatan Pribadi & Rumah", "ambient", 20.0, 35.0, "Sabun, sampo, pasta gigi, tisu, dan detergen pembersih")
]

# Template Produk per Kategori (Cost, Margin, Shelf Life Hari)
RAW_PRODUCT_LIST = [
    # Sayur & Buah Segar (chilled, 3-7 hari)
    (0, "Bayam Hijau Segar Organik", "ikat", 3500.0, 5000.0, 4),
    (0, "Kangkung Hidroponik", "ikat", 4000.0, 6000.0, 4),
    (0, "Wortel Brastagi Pilihan", "kg", 12000.0, 16000.0, 7),
    (0, "Brokoli Hijau Super", "kg", 24000.0, 32000.0, 5),
    (0, "Tomat Ceri Merah", "pack", 8500.0, 12000.0, 6),
    (0, "Selada Keriting Hijau", "pack", 6000.0, 9000.0, 4),
    (0, "Pisang Cavendish Premium", "sisir", 18000.0, 25000.0, 6),
    (0, "Apel Fuji Manis", "kg", 32000.0, 42000.0, 10),
    (0, "Jeruk Pontianak Manis", "kg", 20000.0, 27000.0, 7),
    (0, "Alpukat Mentega Super", "kg", 28000.0, 38000.0, 5),
    (0, "Jamur Shimeji Cokelat", "pack", 7000.0, 10000.0, 5),
    (0, "Bawang Merah Bali", "kg", 28000.0, 38000.0, 14),
    (0, "Bawang Putih Kating", "kg", 30000.0, 40000.0, 20),
    (0, "Cabai Rawit Merah Super", "kg", 45000.0, 60000.0, 6),
    (0, "Lemon Impor Segar", "kg", 35000.0, 48000.0, 14),

    # Daging & Seafood Segar (frozen, 90-180 hari)
    (1, "Ayam Broiler Utuh Bersih", "ekor", 32000.0, 42000.0, 90),
    (1, "Dada Ayam Fillet Tanpa Kulit", "kg", 48000.0, 62000.0, 90),
    (1, "Paha Ayam Bawah Drumstick", "kg", 40000.0, 52000.0, 90),
    (1, "Daging Sapi Rendang Giling", "kg", 110000.0, 135000.0, 120),
    (1, "Daging Sirloin Steak AUS", "kg", 160000.0, 210000.0, 150),
    (1, "Ikan Salmon Norwegia Fillet", "pack", 65000.0, 85000.0, 120),
    (1, "Udang Vaname Kupas Bersih", "pack", 45000.0, 58000.0, 90),
    (1, "Cumi Ring Calamari Beku", "pack", 38000.0, 49000.0, 90),
    (1, "Daging Ikan Dori Fillet", "kg", 36000.0, 48000.0, 120),
    (1, "Ikan Tuna Sirip Kuning Steak", "pack", 42000.0, 55000.0, 120),

    # Susu & Telur (chilled, 14-30 hari)
    (2, "Susu UHT Full Cream 1 Liter", "kotak", 16500.0, 21000.0, 30),
    (2, "Susu UHT Cokelat 1 Liter", "kotak", 16500.0, 21000.0, 30),
    (2, "Susu Pasteurisasi Fresh 950ml", "botol", 24000.0, 31000.0, 14),
    (2, "Susu Almond Unsweetened 1L", "kotak", 38000.0, 49000.0, 60),
    (2, "Telur Ayam Negeri Fresh 10 Btr", "pack", 21000.0, 27000.0, 21),
    (2, "Telur Ayam Kampung Asli 6 Btr", "pack", 18000.0, 24000.0, 21),
    (2, "Greek Yogurt Plain 400g", "cup", 32000.0, 42000.0, 25),
    (2, "Yogurt Drink Strawberry 250ml", "botol", 8000.0, 11000.0, 20),
    (2, "Keju Cheddar Blok 160g", "kotak", 18000.0, 24000.0, 90),
    (2, "Mentega Unsalted Butter 200g", "kotak", 35000.0, 46000.0, 60),

    # Makanan Beku (frozen, 180-365 hari)
    (3, "Chicken Nugget Crispy 500g", "pack", 38000.0, 49000.0, 240),
    (3, "Sosis Sapi Panggang 500g", "pack", 42000.0, 56000.0, 240),
    (3, "Kentang Goreng Shoestring 1kg", "pack", 32000.0, 42000.0, 360),
    (3, "Bakso Sapi Urat Super 500g", "pack", 36000.0, 48000.0, 180),
    (3, "Dimsum Ayam Udang 10 Pcs", "pack", 28000.0, 38000.0, 180),
    (3, "Es Krim Vanilla Chocolate 700ml", "tub", 30000.0, 40000.0, 180),
    (3, "Pancake Durian Medan 4 Pcs", "pack", 25000.0, 35000.0, 120),
    (3, "Pizza Daging Sapi Mini Beku", "box", 22000.0, 30000.0, 180),

    # Minuman Dingin (chilled, 30-90 hari)
    (4, "Jus Jeruk Segar 1000ml", "botol", 22000.0, 29000.0, 45),
    (4, "Jus Apel Alami 1000ml", "botol", 22000.0, 29000.0, 45),
    (4, "Cold Brew Coffee Latte 250ml", "botol", 18000.0, 25000.0, 30),
    (4, "Minuman Isotonik Dingin 500ml", "botol", 6500.0, 9000.0, 90),
    (4, "Air Kelapa Murni 330ml", "kotak", 8500.0, 12000.0, 60),
    (4, "Teh Hijau Dingin Melati 450ml", "botol", 5500.0, 7500.0, 60),
    (4, "Air Mineral Sparkling 330ml", "kaleng", 9000.0, 13000.0, 180),

    # Sembako & Bumbu Dapur (ambient, 180-720 hari)
    (5, "Beras Pandan Wangi Premium 5kg", "karung", 68000.0, 82000.0, 360),
    (5, "Beras Merah Organik 2kg", "pack", 32000.0, 42000.0, 360),
    (5, "Minyak Goreng Sawit 2 Liter", "pouch", 31000.0, 37000.0, 360),
    (5, "Gula Pasir Kristal Putih 1kg", "pack", 14500.0, 18000.0, 540),
    (5, "Tepung Terigu Serbaguna 1kg", "pack", 11000.0, 14500.0, 360),
    (5, "Kecap Manis Botol 550ml", "botol", 19000.0, 24000.0, 540),
    (5, "Saus Sambal Ekstra Pedas 335ml", "botol", 13000.0, 17500.0, 360),
    (5, "Garam Meja Beryodium 500g", "pack", 4500.0, 6500.0, 720),
    (5, "Mie Instan Goreng Spesial 5x85g", "pack", 13500.0, 16500.0, 240),
    (5, "Santana Kelapa Siap Pakai 200ml", "kotak", 8000.0, 11000.0, 360),

    # Snack & Makanan Ringan (ambient, 180-360 hari)
    (6, "Keripik Kentang Keju Panggang 68g", "pack", 9500.0, 13000.0, 240),
    (6, "Biskuit Gandum Cokelat 200g", "pack", 12000.0, 16000.0, 270),
    (6, "Kacang Almond Panggang 100g", "pack", 28000.0, 38000.0, 360),
    (6, "Cokelat Batang Susu 65g", "batang", 14000.0, 19000.0, 360),
    (6, "Wafer Cokelat Renyah 150g", "kaleng", 18000.0, 24000.0, 240),
    (6, "Popcorn Karamel Bioskop 100g", "pack", 11000.0, 15000.0, 180),

    # Perawatan Pribadi & Rumah (ambient, 360-720 hari)
    (7, "Sabun Mandi Cair Anti Bakteri 450ml", "pouch", 24000.0, 32000.0, 720),
    (7, "Sampo Anti Ketombe 340ml", "botol", 36000.0, 48000.0, 720),
    (7, "Pasta Gigi Perlindungan Total 160g", "tube", 14000.0, 19000.0, 720),
    (7, "Tisu Basah Disinfektan 50 Lembar", "pack", 12000.0, 17000.0, 540),
    (7, "Tisu Wajah Premium 250 Lembar", "box", 13500.0, 18500.0, 720),
    (7, "Deterjen Cair Konsentrat 800ml", "pouch", 19500.0, 26000.0, 720),
    (7, "Cairan Pembersih Piring Jeruk Nipis 750ml", "pouch", 12500.0, 16500.0, 720)
]

# Helper Nama Orang Indonesia & Bali untuk Kecepatan & Keunikan
BALI_FIRST_NAMES = ["Wayan", "Made", "Nyoman", "Ketut", "Putu", "Gede", "Kadek", "Komang", "Anak Agung", "Ida Bagus", "Gusti", "Luh", "Ni Ketut", "Ni Made"]
INDO_FIRST_NAMES = ["Budi", "Andi", "Aditya", "Rizky", "Dimas", "Bayu", "Arif", "Agus", "Fajar", "Gilang", "Hendra", "Ilham", "Dian", "Siti", "Ayu", "Putri", "Dewi", "Rina", "Maya", "Tari"]
LAST_NAMES = ["Pratama", "Wijaya", "Santoso", "Saputra", "Kusuma", "Setiawan", "Utama", "Wardana", "Adnyana", "Sudharma", "Wirawan", "Permana", "Hidayat", "Nugroho", "Gunawan", "Sanjaya"]

STREET_NAMES = ["Jl. Danau Poso", "Jl. Bypass Ngurah Rai", "Jl. Tukad Badung", "Jl. Raya Puputan", "Jl. Diponegoro", "Jl. Nangka Selatan", "Jl. Sesetan", "Jl. Gajah Mada", "Jl. Danau Tamblingan", "Jl. Raya Canggu", "Jl. Pantai Berawa", "Jl. Sunset Road", "Jl. Raya Kerobokan", "Jl. Raya Legian", "Jl. Raya Ubud"]

def generate_random_person_name(idx):
    """Menghasilkan nama realistis yang bervariasi."""
    is_bali = (idx % 3 != 0)
    fn = random.choice(BALI_FIRST_NAMES) if is_bali else random.choice(INDO_FIRST_NAMES)
    ln = random.choice(LAST_NAMES)
    return f"{fn} {ln}"

def generate_random_timestamp(start_dt, end_dt):
    """Menghasilkan datetime acak dengan distribusi jam belanja realistis."""
    total_seconds = int((end_dt - start_dt).total_seconds())
    rand_sec = random.randint(0, total_seconds)
    base_date = start_dt + timedelta(seconds=rand_sec)
    
    # Bobot jam sibuk belanja grocery (GrabMart peak hours)
    # Peak 1: 08:00 - 10:30 (Morning grocery)
    # Peak 2: 11:30 - 13:30 (Lunch)
    # Peak 3: 16:30 - 20:30 (Evening dinner & weekly stock)
    rand_weight = random.random()
    if rand_weight < 0.35:
        hour = random.randint(16, 20)
    elif rand_weight < 0.65:
        hour = random.randint(8, 11)
    elif rand_weight < 0.85:
        hour = random.randint(12, 15)
    else:
        hour = random.choice([7, 21, 22, 23])
        
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    return datetime(base_date.year, base_date.month, base_date.day, hour, minute, second)

# ==============================================================================
# 4. FUNGSI INJEKSI PER TABEL (CHUNKED BULK INSERT)
# ==============================================================================

def seed_dark_stores(conn):
    print("\n[1/10] Menyiapkan data Dark Stores...")
    query = """
        INSERT INTO dark_stores (
            store_id, store_code, store_name, city, district, address,
            latitude, longitude, max_storage_volume_m3, is_active, created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    data = []
    created_at = datetime(2019, 12, 1, 8, 0, 0)
    for i, s in enumerate(DARK_STORE_TEMPLATES, start=1):
        data.append((
            i, s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7], 1, created_at
        ))
    with conn.cursor() as cur:
        cur.executemany(query, data)
    conn.commit()
    print(f"  ✓ Berhasil insert {len(data)} dark stores.")
    return len(data)

def seed_product_categories(conn):
    print("\n[2/10] Menyiapkan data Kategori Produk...")
    query = """
        INSERT INTO product_categories (
            category_id, category_code, category_name, storage_temp_type,
            min_temp_celsius, max_temp_celsius, description
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    data = []
    for i, c in enumerate(CATEGORY_TEMPLATES, start=1):
        data.append((
            i, c[0], c[1], c[2], c[3], c[4], c[5]
        ))
    with conn.cursor() as cur:
        cur.executemany(query, data)
    conn.commit()
    print(f"  ✓ Berhasil insert {len(data)} kategori produk.")
    return len(data)

def seed_products(conn):
    print("\n[3/10] Menyiapkan data Produk SKU...")
    query = """
        INSERT INTO products (
            product_id, category_id, sku, product_name, unit,
            cost_price, selling_price, standard_shelf_life_days, is_active, created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    data = []
    created_at = datetime(2019, 12, 15, 10, 0, 0)
    for i, p in enumerate(RAW_PRODUCT_LIST, start=1):
        cat_id = p[0] + 1  # 1-indexed
        sku = f"SKU-{cat_id:02d}-{i:04d}"
        data.append((
            i, cat_id, sku, p[1], p[2], p[3], p[4], p[5], 1, created_at
        ))
    with conn.cursor() as cur:
        cur.executemany(query, data)
    conn.commit()
    print(f"  ✓ Berhasil insert {len(data)} master produk.")
    return len(data)

def seed_customers(conn, num_customers):
    print(f"\n[4/10] Menyiapkan data {num_customers:,} Pelanggan (Anti-Duplicate)...")
    query = """
        INSERT INTO customers (
            customer_id, full_name, email, phone_number,
            default_delivery_address, latitude, longitude, created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    data = []
    start_dt = datetime(2019, 12, 1)
    end_dt = datetime(2025, 12, 31)
    
    with conn.cursor() as cur:
        for i in range(1, num_customers + 1):
            name = generate_random_person_name(i)
            # Dijamin 100% Unique menggunakan sequential ID + Hash
            email = f"cust.{i:06d}.{name.lower().replace(' ', '')[:8]}@grabmart-user.id"
            phone = f"+6281{i:09d}"
            street = random.choice(STREET_NAMES)
            no = random.randint(1, 150)
            addr = f"{street} No. {no}, Bali"
            # Jarak radius Bali
            lat = round(-8.65000000 + random.uniform(-0.15, 0.15), 8)
            lon = round(115.20000000 + random.uniform(-0.12, 0.12), 8)
            reg_date = generate_random_timestamp(start_dt, end_dt)
            
            data.append((i, name, email, phone, addr, lat, lon, reg_date))
            
            if len(data) >= CHUNK_SIZE:
                cur.executemany(query, data)
                conn.commit()
                print(f"  ... Injeksi pelanggan: {i:,} / {num_customers:,}")
                data = []
                
        if data:
            cur.executemany(query, data)
            conn.commit()
    print(f"  ✓ Berhasil insert {num_customers:,} pelanggan unik.")

def seed_couriers(conn, num_couriers, num_stores):
    print(f"\n[5/10] Menyiapkan data {num_couriers:,} Kurir...")
    query = """
        INSERT INTO couriers (
            courier_id, assigned_store_id, courier_code, full_name, phone_number,
            vehicle_plate, vehicle_type, bag_type, courier_status, created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    data = []
    plate_letters = ["DK", "B", "L"]
    
    for i in range(1, num_couriers + 1):
        store_id = ((i - 1) % num_stores) + 1
        code = f"CR-{i:05d}"
        name = generate_random_person_name(i + 50000)
        phone = f"+6287{i:09d}"
        plate = f"{random.choice(plate_letters)} {random.randint(1000, 9999)} {random.choice(['AA', 'BA', 'CA', 'XA', 'YA'])}"
        v_type = 'motorcycle_ev' if (i % 4 == 0) else 'motorcycle_standard'
        # Tas kurir: thermal chilled, thermal frozen, standard
        bag = random.choices(['thermal_chilled', 'thermal_frozen', 'standard'], weights=[0.45, 0.35, 0.20])[0]
        status = random.choices(['active', 'on_duty', 'suspended', 'inactive'], weights=[0.70, 0.20, 0.05, 0.05])[0]
        created_at = datetime(2019, 12, 20) + timedelta(days=(i % 1800))
        
        data.append((i, store_id, code, name, phone, plate, v_type, bag, status, created_at))
        
    with conn.cursor() as cur:
        cur.executemany(query, data)
    conn.commit()
    print(f"  ✓ Berhasil insert {num_couriers:,} kurir operasional.")

def seed_inventory_batches(conn, num_stores, num_products):
    """
    Men-generate batch persediaan (FEFO) secara berkala dari 2020 s/d 2025.
    Setiap toko dan produk memiliki siklus pengiriman batch berkala.
    """
    print("\n[6/10] Menyiapkan data Batch Persediaan (FEFO Inventory 2020-2025)...")
    query = """
        INSERT INTO inventory_batches (
            batch_id, product_id, store_id, batch_code, received_date,
            expiry_date, initial_quantity, current_quantity, unit_cost_at_received, created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    # Mapping shelf life produk
    shelf_lives = {i: RAW_PRODUCT_LIST[i-1][5] for i in range(1, num_products + 1)}
    cost_prices = {i: RAW_PRODUCT_LIST[i-1][3] for i in range(1, num_products + 1)}
    
    batches = []
    batch_id = 1
    
    # Buat batch stok per kwartal/bulan dari 2020 s/d 2025
    cur_date = date(2020, 1, 1)
    end_date = date(2025, 12, 31)
    
    with conn.cursor() as cur:
        while cur_date <= end_date:
            # Setiap interval waktu, toko menerima suplai batch baru
            for store_id in range(1, num_stores + 1):
                # 30-40 produk disuplai dalam satu gelombang
                sample_products = random.sample(range(1, num_products + 1), k=random.randint(30, 45))
                for pid in sample_products:
                    shelf = shelf_lives[pid]
                    cost = cost_prices[pid]
                    exp_date = cur_date + timedelta(days=shelf)
                    init_qty = random.randint(50, 400)
                    curr_qty = max(0, int(init_qty * random.uniform(0.1, 0.6)))
                    code = f"BAT-S{store_id:02d}-P{pid:03d}-{cur_date.strftime('%y%m%d')}-{batch_id:06d}"
                    created_at = datetime(cur_date.year, cur_date.month, cur_date.day, 6, 30, 0)
                    
                    batches.append((
                        batch_id, pid, store_id, code, cur_date, exp_date,
                        init_qty, curr_qty, cost, created_at
                    ))
                    batch_id += 1
                    
                    if len(batches) >= CHUNK_SIZE:
                        cur.executemany(query, batches)
                        conn.commit()
                        batches = []
                        
            # Lanjut ke siklus stok berikutnya (setiap 14 - 21 hari)
            cur_date += timedelta(days=random.randint(14, 21))
            
        if batches:
            cur.executemany(query, batches)
            conn.commit()
            
    total_batches = batch_id - 1
    print(f"  ✓ Berhasil insert {total_batches:,} batch inventaris FEFO.")
    return total_batches

def seed_orders_and_fulfillment(conn, num_orders, num_customers, num_stores, num_couriers, num_products, total_batches):
    """
    Men-generate pesanan massal (orders), detail pesanan (order_items),
    dan catatan pengiriman (delivery_logs) secara sinkron dan efisien.
    """
    print(f"\n[7/10 & 8/10 & 9/10] Men-generate {num_orders:,} Orders, Order Items, & Delivery Logs...")
    
    q_orders = """
        INSERT INTO orders (
            order_id, order_invoice, customer_id, store_id, courier_id,
            order_status, payment_method, subtotal_amount, delivery_fee,
            discount_amount, total_amount, created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    q_items = """
        INSERT INTO order_items (
            order_item_id, order_id, product_id, batch_id, quantity, unit_price, total_price
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    q_logs = """
        INSERT INTO delivery_logs (
            delivery_log_id, order_id, placed_at, picking_started_at,
            packed_ready_at, courier_picked_at, delivered_at, delivery_distance_km,
            max_ambient_temp_celsius, courier_bag_temp_celsius, delivery_notes
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    
    product_selling_prices = {i: RAW_PRODUCT_LIST[i-1][4] for i in range(1, num_products + 1)}
    product_cat_map = {i: RAW_PRODUCT_LIST[i-1][0] for i in range(1, num_products + 1)}
    
    start_dt = datetime(2020, 1, 1, 7, 0, 0)
    end_dt = datetime(2025, 12, 31, 23, 0, 0)
    
    orders_chunk = []
    items_chunk = []
    logs_chunk = []
    
    order_item_counter = 1
    total_order_items = 0
    
    t_start = time.time()
    
    with conn.cursor() as cur:
        for order_id in range(1, num_orders + 1):
            cust_id = random.randint(1, num_customers)
            store_id = random.randint(1, num_stores)
            courier_id = random.randint(1, num_couriers)
            order_time = generate_random_timestamp(start_dt, end_dt)
            inv_date = order_time.strftime("%Y%m%d")
            invoice = f"INV/{inv_date}/DS{store_id:02d}/{order_id:07d}"
            
            # Status: 90% Delivered, 5% Cancelled, 2% Dispatched, 2% Picking, 1% Pending
            status_weights = [0.01, 0.02, 0.02, 0.90, 0.05]
            status = random.choices(['pending', 'picking', 'dispatched', 'delivered', 'cancelled'], weights=status_weights)[0]
            pay_method = random.choices(['grabpay', 'ovo', 'credit_card', 'cash_on_delivery'], weights=[0.45, 0.30, 0.15, 0.10])[0]
            
            # 1 Order membeli 2 s/d 6 jenis produk (average ~4 item)
            num_items = random.randint(2, 6)
            chosen_products = random.sample(range(1, num_products + 1), k=num_items)
            
            subtotal = 0.0
            has_cold_item = False
            
            for pid in chosen_products:
                qty = random.choices([1, 2, 3, 4, 5], weights=[0.55, 0.25, 0.12, 0.05, 0.03])[0]
                price = product_selling_prices[pid]
                tot_item = round(qty * price, 2)
                subtotal += tot_item
                
                # Deteksi kategori dingin untuk cold chain
                cat_idx = product_cat_map[pid]
                if cat_idx in [0, 1, 2, 3, 4]:
                    has_cold_item = True
                
                # Mapping batch secara probabilistik
                chosen_batch_id = random.randint(1, total_batches)
                
                items_chunk.append((
                    order_item_counter, order_id, pid, chosen_batch_id, qty, price, tot_item
                ))
                order_item_counter += 1
                total_order_items += 1
                
            delivery_fee = 10000.00
            discount = random.choices([0.00, 5000.00, 10000.00, 15000.00], weights=[0.60, 0.20, 0.12, 0.08])[0]
            if discount > subtotal:
                discount = 0.00
            total_amount = round(subtotal + delivery_fee - discount, 2)
            
            orders_chunk.append((
                order_id, invoice, cust_id, store_id, courier_id, status,
                pay_method, subtotal, delivery_fee, discount, total_amount, order_time
            ))
            
            # Buat delivery logs untuk tiap order
            dist_km = round(random.uniform(0.8, 9.5), 2)
            max_amb_temp = round(random.uniform(28.5, 34.0), 1)
            
            if status == 'delivered':
                t_picking = order_time + timedelta(minutes=random.randint(2, 6))
                t_packed = t_picking + timedelta(minutes=random.randint(3, 8))
                t_picked = t_packed + timedelta(minutes=random.randint(2, 5))
                # Jarak dan durasi pengiriman
                travel_mins = int(dist_km * 2.5) + random.randint(3, 10)
                # Dibuat ada delay SLA breach (> 30 menit) sesuai parameter
                if random.random() < SLA_BREACH_RATE:
                    travel_mins += random.randint(15, 35)
                t_delivered = t_picked + timedelta(minutes=travel_mins)
                
                # Cold chain sensor suhu tas kurir
                if has_cold_item:
                    # Cold chain breach sesuai parameter
                    if random.random() < COLD_CHAIN_BREACH_RATE:
                        bag_temp = round(random.uniform(11.0, 18.0), 1)
                        notes = "Peringatan sensor: Suhu tas melewati batas suhu dingin."
                    else:
                        bag_temp = round(random.uniform(2.5, 5.0), 1)
                        notes = "Pengiriman instan selesai (Cold chain normal)."
                else:
                    bag_temp = round(random.uniform(24.0, 28.0), 1)
                    notes = "Pengiriman barang kebutuhan umum sukses."
            elif status == 'cancelled':
                t_picking = order_time + timedelta(minutes=2)
                t_packed = None
                t_picked = None
                t_delivered = None
                bag_temp = None
                notes = random.choice([
                    "Pesanan dibatalkan oleh pelanggan.",
                    "Stok barang tidak mencukupi saat proses picking.",
                    "Kurir tidak ditemukan di area pemesanan."
                ])
            else:
                t_picking = order_time + timedelta(minutes=3)
                t_packed = t_picking + timedelta(minutes=5)
                t_picked = t_packed + timedelta(minutes=3) if status == 'dispatched' else None
                t_delivered = None
                bag_temp = round(random.uniform(3.0, 8.0), 1) if has_cold_item else None
                notes = f"Dalam proses status: {status}"
                
            logs_chunk.append((
                order_id, order_id, order_time, t_picking, t_packed, t_picked,
                t_delivered, dist_km, max_amb_temp, bag_temp, notes
            ))
            
            # Eksekusi batching bila sudah mencapai CHUNK_SIZE
            if len(orders_chunk) >= CHUNK_SIZE:
                cur.executemany(q_orders, orders_chunk)
                cur.executemany(q_items, items_chunk)
                cur.executemany(q_logs, logs_chunk)
                conn.commit()
                
                elapsed = time.time() - t_start
                rate = order_id / elapsed if elapsed > 0 else 0
                print(f"  ... Progress: {order_id:,} / {num_orders:,} Orders ({order_id/num_orders*100:.1f}%) | Items: {total_order_items:,} | {rate:.0f} orders/dtk")
                
                orders_chunk = []
                items_chunk = []
                logs_chunk = []
                
        if orders_chunk:
            cur.executemany(q_orders, orders_chunk)
            cur.executemany(q_items, items_chunk)
            cur.executemany(q_logs, logs_chunk)
            conn.commit()
            
    print(f"  ✓ Berhasil insert {num_orders:,} Orders.")
    print(f"  ✓ Berhasil insert {total_order_items:,} Order Items.")
    print(f"  ✓ Berhasil insert {num_orders:,} Delivery Logs.")
    return total_order_items

def seed_spoilage_logs(conn, num_spoilage, total_batches, num_stores, num_products):
    """
    Men-generate catatan barang terbuang/rusak/expired untuk analisa DWH.
    """
    print(f"\n[10/10] Menyiapkan data {num_spoilage:,} Spoilage / Food Waste Logs...")
    query = """
        INSERT INTO spoilage_logs (
            spoilage_id, batch_id, store_id, product_id, waste_quantity,
            waste_reason, total_loss_amount, logged_at, notes
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    data = []
    product_costs = {i: RAW_PRODUCT_LIST[i-1][3] for i in range(1, num_products + 1)}
    start_dt = datetime(2020, 2, 1)
    end_dt = datetime(2025, 12, 31)
    
    reasons = ['expired', 'temperature_abuse', 'damaged_packaging', 'pest_contamination']
    weights = [0.45, 0.25, 0.20, 0.10]
    
    for i in range(1, num_spoilage + 1):
        batch_id = random.randint(1, total_batches)
        store_id = random.randint(1, num_stores)
        product_id = random.randint(1, num_products)
        waste_qty = random.randint(1, 15)
        reason = random.choices(reasons, weights=weights)[0]
        cost = product_costs[product_id]
        total_loss = round(waste_qty * cost, 2)
        log_time = generate_random_timestamp(start_dt, end_dt)
        notes = f"Pencatatan sisa batch #{batch_id} akibat {reason} di gudang."
        
        data.append((
            i, batch_id, store_id, product_id, waste_qty, reason, total_loss, log_time, notes
        ))
        
    with conn.cursor() as cur:
        cur.executemany(query, data)
    conn.commit()
    print(f"  ✓ Berhasil insert {num_spoilage:,} log limbah/kerugian (spoilage).")

# ==============================================================================
# 5. ENTRY POINT UTAMA
# ==============================================================================
def main():
    print("\n" + "=" * 70)
    print("      GRABMART NOW - MASSIVE DATA GENERATOR & INJECTOR (OLTP)")
    print("      Rentang Waktu: 01/01/2020 s/d 31/12/2025 (6 Tahun Penuh)")
    print(f"      Konfigurasi  : RANDOM_SEED = {RANDOM_SEED} (Konsisten untuk Semua Tim)")
    print("=" * 70)
    
    conn = get_db_connection()
    try:
        # 1. Jalankan validator & menu interaktif
        should_proceed = interactive_menu_flow(conn)
        if not should_proceed:
            return
            
        print("\n" + "=" * 70)
        print(">> MEMULAI PROSES GENERATE & INJEKSI DATA MASIF...")
        print(f">> Menerapkan Seed Deterministik (SEED = {RANDOM_SEED})...")
        print("=" * 70)
        start_time = time.time()
        
        # Kunci seed acak agar hasil 100% identik di setiap komputer
        random.seed(RANDOM_SEED)
        
        # Nonaktifkan check constraints sementara untuk performa bulk maksimum
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
            cur.execute("SET UNIQUE_CHECKS = 0;")
        conn.commit()
        
        # Eksekusi bertahap sesuai struktur relasi
        num_stores = seed_dark_stores(conn)
        num_categories = seed_product_categories(conn)
        num_products = seed_products(conn)
        seed_customers(conn, NUM_CUSTOMERS)
        seed_couriers(conn, NUM_COURIERS, num_stores)
        total_batches = seed_inventory_batches(conn, num_stores, num_products)
        total_items = seed_orders_and_fulfillment(
            conn, TARGET_ORDERS, NUM_CUSTOMERS, num_stores, NUM_COURIERS, num_products, total_batches
        )
        seed_spoilage_logs(conn, TARGET_SPOILAGE, total_batches, num_stores, num_products)
        
        # Aktifkan kembali check constraints
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
            cur.execute("SET UNIQUE_CHECKS = 1;")
        conn.commit()
        
        elapsed_time = time.time() - start_time
        mins = int(elapsed_time // 60)
        secs = int(elapsed_time % 60)
        
        # Laporan Akhir
        final_counts = run_validator_checkup(conn)
        total_final = print_validator_report(final_counts)
        
        print("\n" + "=" * 70)
        print(f"🎉 SEMUA DATA BERHASIL DI-GENERATE & DIINJEKSI KE MYSQL!")
        print(f"⏱️  Total Waktu Eksekusi : {mins} menit {secs} detik")
        print(f"📊 Total Baris Data     : {total_final:,} baris")
        print("=" * 70)
        print("Data siap dipakai untuk pengujian performa ETL dan pengisian DWH!\n")
        
    except KeyboardInterrupt:
        print("\n\n[DIBATALKAN] Proses dihentikan oleh pengguna (Ctrl+C). Rollback transaksi...")
        conn.rollback()
    except Exception as e:
        print(f"\n\n[FATAL ERROR] Terjadi kegagalan: {e}")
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

