import random
from datetime import date, timedelta
import pymysql

# --- KONFIGURASI KONEKSI LARAGON ---
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '', # Default Laragon kosong
    'database': 'db_ecommerce',
    'charset': 'utf8mb4'
}

# --- KONFIGURASI SKALA DATA ---
START_DATE = date(2020, 1, 1)
END_DATE = date(2026, 1, 1)
NUM_CUSTOMERS = 50000  # Sesuaikan jumlah pelanggan (bisa dinaikkan nanti)
ORDERS_PER_DAY_MIN = 300
ORDERS_PER_DAY_MAX = 700

# --- DATA DUMMY HELPER ---
first_names_L = ["Wayan", "Made", "Nyoman", "Ketut", "Gede", "Putu", "Agus", "Budi", "Andi", "Bagus", "Ida Bagus", "Dalem"]
first_names_P = ["Ayu", "Kadek", "Komang", "Sari", "Dewi", "Lestari", "Siti", "Putri", "Ni Luh", "Dian"]
last_names = ["Sudarma", "Santoso", "Pratama", "Setiawan", "Wijaya", "Budiarta", "Adnyana", "Pangestu", "Werda"]
cities_provinces = [
    ("Denpasar", "Bali"), ("Badung", "Bali"), ("Gianyar", "Bali"), ("Singaraja", "Bali"),
    ("Surabaya", "Jawa Timur"), ("Malang", "Jawa Timur"), ("Bandung", "Jawa Barat"), 
    ("Jakarta Selatan", "DKI Jakarta"), ("Yogyakarta", "DI Yogyakarta"), ("Semarang", "Jawa Tengah")
]

products_data = [
    (1, "Acer Nitro V16 (i5-14450HX, RTX 4050)", "Acer", 15500000.00, 13500000.00, 2500),
    (1, "Asus ROG Zephyrus G14", "Asus", 25000000.00, 22000000.00, 1700),
    (1, "Lenovo ThinkPad X1 Carbon", "Lenovo", 30000000.00, 26000000.00, 1200),
    (1, "Custom PC Build (i7, RTX 4070)", "Generic", 22000000.00, 19500000.00, 8000),
    (2, "ESP32 Development Board WiFi+Bluetooth", "Espressif", 75000.00, 45000.00, 50),
    (2, "Sensor Suhu & Kelembaban DHT22", "Generic", 45000.00, 20000.00, 20),
    (2, "HX711 Load Cell Amplifier Module", "Generic", 15000.00, 7000.00, 10),
    (2, "Modul Sensor Ultrasonik HC-SR04", "Generic", 12000.00, 6000.00, 15),
    (2, "WS2812B NeoPixel LED Strip 1M", "Generic", 65000.00, 35000.00, 100),
    (2, "Arduino Uno R3 Compatible", "Generic", 85000.00, 40000.00, 150),
    (3, "Steam Wallet Code IDR 100K", "Steam", 100000.00, 95000.00, 0),
    (3, "Wuthering Waves Lunite Subscription", "Kuro Games", 79000.00, 75000.00, 0),
    (3, "PUBG Mobile UC 600", "Tencent", 150000.00, 140000.00, 0),
    (3, "Mobile Legends 1000 Diamonds", "Moonton", 250000.00, 235000.00, 0),
    (3, "Valorant Points 1000", "Riot Games", 150000.00, 145000.00, 0),
    (3, "ARK: Survival Evolved (Steam Key)", "Studio Wildcard", 200000.00, 150000.00, 0),
    (4, "Zeus65 Custom Mechanical Keyboard", "Zeus", 1850000.00, 1400000.00, 1200),
    (4, "Logitech G Pro X Superlight", "Logitech", 2100000.00, 1750000.00, 63),
    (4, "Razer BlackShark V2 Pro", "Razer", 2500000.00, 2100000.00, 320),
    (4, "Kingston Fury Beast 16GB DDR5", "Kingston", 1200000.00, 900000.00, 100),
    (4, "Samsung 980 PRO 1TB NVMe", "Samsung", 1800000.00, 1450000.00, 50),
    (5, "Cisco Catalyst 2960 Switch", "Cisco", 4500000.00, 3800000.00, 3000),
    (5, "Ubiquiti UniFi AP AC Pro", "Ubiquiti", 2800000.00, 2400000.00, 450),
    (5, "Kabel UTP Cat6 Belden 1 Roll", "Belden", 1500000.00, 1200000.00, 15000),
    (5, "MikroTik hEX RB750Gr3", "MikroTik", 950000.00, 800000.00, 300),
    (5, "TP-Link Archer AX50 WiFi 6", "TP-Link", 1100000.00, 900000.00, 600)
]

def random_date(start, end):
    return start + timedelta(days=random.randint(0, max(0, (end - start).days)))

def main():
    print("Menghubungkan ke database MySQL...")
    connection = pymysql.connect(**DB_CONFIG)
    cursor = connection.cursor()

    try:
        # Nonaktifkan kunci sementara agar proses jauh lebih cepat
        cursor.execute("SET autocommit = 0;")
        cursor.execute("SET unique_checks = 0;")
        cursor.execute("SET foreign_key_checks = 0;")
        
        print("Membersihkan tabel lama (Truncate)...")
        cursor.execute("TRUNCATE TABLE order_items;")
        cursor.execute("TRUNCATE TABLE shipments;")
        cursor.execute("TRUNCATE TABLE orders;")
        cursor.execute("TRUNCATE TABLE customers;")
        cursor.execute("TRUNCATE TABLE products;")
        cursor.execute("TRUNCATE TABLE categories;")
        connection.commit()

        # 1. INSERT CATEGories
        print("Memasukkan data Categories...")
        categories = ["Laptops & PCs", "IoT & Microcontrollers", "Gaming & Vouchers", "Peripherals", "Networking"]
        for i, cat in enumerate(categories, 1):
            cursor.execute("INSERT INTO categories (category_id, category_name) VALUES (%s, %s)", (i, cat))
        connection.commit()

        # 2. INSERT PRODUCTS
        print("Memasukkan data Products...")
        for i, p in enumerate(products_data, 1):
            cursor.execute(
                "INSERT INTO products (product_id, category_id, product_name, brand, price, cost_price, weight_gram) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (i, p[0], p[1], p[2], p[3], p[4], p[5])
            )
        connection.commit()

        # 3. INSERT CUSTOMERS (Tanpa duplikasi dengan ID Unik)
        print(f"Memasukkan {NUM_CUSTOMERS} data Customers...")
        reg_start = date(2018, 1, 1)
        reg_end = START_DATE
        
        cust_batch = []
        for i in range(1, NUM_CUSTOMERS + 1):
            gender = random.choice(['L', 'P'])
            first_name = random.choice(first_names_L) if gender == 'L' else random.choice(first_names_P)
            last_name = random.choice(last_names)
            email = f"{first_name.lower()}.{last_name.lower().replace(' ', '')}.uid{i}@email.com"
            phone = "08" + "".join([str(random.randint(0,9)) for _ in range(10)])
            city, province = random.choice(cities_provinces)
            segment = random.choices(['New', 'Regular', 'VIP'], weights=[20, 60, 20])[0]
            reg_date = random_date(reg_start, reg_end)
            
            cust_batch.append((i, first_name, last_name, gender, email, phone, city, province, segment, reg_date))
            
            if len(cust_batch) >= 5000:
                cursor.executemany(
                    "INSERT INTO customers (customer_id, first_name, last_name, gender, email, phone, city, province, customer_segment, registration_date) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    cust_batch
                )
                connection.commit()
                cust_batch = []
        
        if cust_batch:
            cursor.executemany(
                "INSERT INTO customers (customer_id, first_name, last_name, gender, email, phone, city, province, customer_segment, registration_date) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                cust_batch
            )
            connection.commit()

        # 4. INSERT TRANSACTIONS (Orders, Shipments, Order Items)
        print("Memasukkan jutaan data Transaksi secara bertahap (Harian)...")
        order_id = 1
        order_item_id = 1
        shipment_id = 1
        current_date = START_DATE

        while current_date <= END_DATE:
            num_orders = random.randint(ORDERS_PER_DAY_MIN, ORDERS_PER_DAY_MAX)
            orders_batch = []
            shipments_batch = []
            items_batch = []

            for _ in range(num_orders):
                cust_id = random.randint(1, NUM_CUSTOMERS)
                status = random.choices(['Completed', 'Shipped', 'Pending', 'Cancelled'], weights=[85, 5, 5, 5])[0]
                pay_method = random.choice(['Transfer Bank', 'Credit Card', 'E-Wallet', 'Virtual Account', 'QRIS'])

                orders_batch.append((order_id, cust_id, current_date, status, pay_method))

                if status in ['Completed', 'Shipped']:
                    ship_d = current_date + timedelta(days=random.randint(1, 3))
                    ship_method = random.choice(['JNE', 'SiCepat', 'GoSend', 'J&T'])
                    ship_cost = random.choice([15000, 25000, 50000, 0])
                    shipments_batch.append((shipment_id, order_id, ship_method, ship_cost, ship_d))
                    shipment_id += 1

                num_items = random.randint(1, 3)
                chosen_product_indices = random.sample(range(len(products_data)), num_items)

                for p_idx in chosen_product_indices:
                    prod = products_data[p_idx]
                    p_id = p_idx + 1
                    unit_price = prod[3]
                    qty = random.randint(1, 2)
                    is_discounted = random.random() > 0.9
                    discount_amt = (unit_price * qty * random.choice([0.05, 0.10])) if is_discounted else 0.00

                    items_batch.append((order_item_id, order_id, p_id, qty, unit_price, discount_amt))
                    order_item_id += 1

                order_id += 1

            # Eksekusi batch harian ke database
            if orders_batch:
                cursor.executemany("INSERT INTO orders (order_id, customer_id, order_date, status, payment_method) VALUES (%s, %s, %s, %s, %s)", orders_batch)
            if shipments_batch:
                cursor.executemany("INSERT INTO shipments (shipment_id, order_id, shipping_method, shipping_cost, shipped_date) VALUES (%s, %s, %s, %s, %s)", shipments_batch)
            if items_batch:
                cursor.executemany("INSERT INTO order_items (order_item_id, order_id, product_id, quantity, unit_price, discount_amount) VALUES (%s, %s, %s, %s, %s, %s)", items_batch)
            
            connection.commit()
            current_date += timedelta(days=1)

            if current_date.day == 1 and current_date.month == 1:
                print(f"  Progress: Tahun {current_date.year} selesai di-insert...")

        # Aktifkan kembali pengaturan database
        cursor.execute("SET autocommit = 1;")
        cursor.execute("SET unique_checks = 1;")
        cursor.execute("SET foreign_key_checks = 1;")
        print("\nSUKSES! Seluruh data masif berhasil dimasukkan langsung ke database.")

    except Exception as e:
        connection.rollback()
        print(f"Terjadi kesalahan: {e}")
    finally:
        cursor.close()
        connection.close()

if __name__ == "__main__":
    main()