import random
from datetime import date, timedelta

# --- KONFIGURASI ---
START_DATE = date(2020, 1, 1)
END_DATE = date(2026, 1, 1)
NUM_CUSTOMERS = 3000
ORDERS_PER_DAY_MIN = 8
ORDERS_PER_DAY_MAX = 25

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
    # 1. Laptops & PCs
    (1, "Acer Nitro V16 (i5-14450HX, RTX 4050)", "Acer", 15500000.00, 13500000.00, 2500),
    (1, "Asus ROG Zephyrus G14", "Asus", 25000000.00, 22000000.00, 1700),
    (1, "Lenovo ThinkPad X1 Carbon", "Lenovo", 30000000.00, 26000000.00, 1200),
    (1, "Custom PC Build (i7, RTX 4070)", "Generic", 22000000.00, 19500000.00, 8000),
    # 2. IoT & Microcontrollers
    (2, "ESP32 Development Board WiFi+Bluetooth", "Espressif", 75000.00, 45000.00, 50),
    (2, "Sensor Suhu & Kelembaban DHT22", "Generic", 45000.00, 20000.00, 20),
    (2, "HX711 Load Cell Amplifier Module", "Generic", 15000.00, 7000.00, 10),
    (2, "Modul Sensor Ultrasonik HC-SR04", "Generic", 12000.00, 6000.00, 15),
    (2, "WS2812B NeoPixel LED Strip 1M", "Generic", 65000.00, 35000.00, 100),
    (2, "Arduino Uno R3 Compatible", "Generic", 85000.00, 40000.00, 150),
    # 3. Gaming & Vouchers
    (3, "Steam Wallet Code IDR 100K", "Steam", 100000.00, 95000.00, 0),
    (3, "Wuthering Waves Lunite Subscription", "Kuro Games", 79000.00, 75000.00, 0),
    (3, "PUBG Mobile UC 600", "Tencent", 150000.00, 140000.00, 0),
    (3, "Mobile Legends 1000 Diamonds", "Moonton", 250000.00, 235000.00, 0),
    (3, "Valorant Points 1000", "Riot Games", 150000.00, 145000.00, 0),
    (3, "ARK: Survival Evolved (Steam Key)", "Studio Wildcard", 200000.00, 150000.00, 0),
    # 4. Peripherals
    (4, "Zeus65 Custom Mechanical Keyboard", "Zeus", 1850000.00, 1400000.00, 1200),
    (4, "Logitech G Pro X Superlight", "Logitech", 2100000.00, 1750000.00, 63),
    (4, "Razer BlackShark V2 Pro", "Razer", 2500000.00, 2100000.00, 320),
    (4, "Kingston Fury Beast 16GB DDR5", "Kingston", 1200000.00, 900000.00, 100),
    (4, "Samsung 980 PRO 1TB NVMe", "Samsung", 1800000.00, 1450000.00, 50),
    # 5. Networking
    (5, "Cisco Catalyst 2960 Switch", "Cisco", 4500000.00, 3800000.00, 3000),
    (5, "Ubiquiti UniFi AP AC Pro", "Ubiquiti", 2800000.00, 2400000.00, 450),
    (5, "Kabel UTP Cat6 Belden 1 Roll", "Belden", 1500000.00, 1200000.00, 15000),
    (5, "MikroTik hEX RB750Gr3", "MikroTik", 950000.00, 800000.00, 300),
    (5, "TP-Link Archer AX50 WiFi 6", "TP-Link", 1100000.00, 900000.00, 600)
]

def random_date(start, end):
    return start + timedelta(days=random.randint(0, max(0, (end - start).days)))

def main():
    print("Memulai proses generate data (100% Vanilla)...")
    with open('insert_data.sql', 'w', encoding='utf-8') as f:
        f.write("USE db_ecommerce;\n\n")
        f.write("SET FOREIGN_KEY_CHECKS = 0;\n")
        f.write("TRUNCATE TABLE order_items;\nTRUNCATE TABLE orders;\nTRUNCATE TABLE customers;\nTRUNCATE TABLE products;\nTRUNCATE TABLE categories;\n")
        f.write("SET FOREIGN_KEY_CHECKS = 1;\n\n")
        
        # 1. CATEGORIES
        categories = ["Laptops & PCs", "IoT & Microcontrollers", "Gaming & Vouchers", "Peripherals", "Networking"]
        f.write("-- INSERT CATEGORIES\n")
        for i, cat in enumerate(categories, 1):
            f.write(f"INSERT INTO categories (category_id, category_name) VALUES ({i}, '{cat}');\n")
        f.write("\n")

        # 2. PRODUCTS
        f.write("-- INSERT PRODUCTS\n")
        f.write("INSERT INTO products (product_id, category_id, product_name, brand, price, cost_price, weight_gram) VALUES\n")
        prod_inserts = []
        for i, p in enumerate(products_data, 1):
            prod_inserts.append(f"({i}, {p[0]}, '{p[1]}', '{p[2]}', {p[3]:.2f}, {p[4]:.2f}, {p[5]})")
        f.write(",\n".join(prod_inserts) + ";\n\n")

        # 3. CUSTOMERS
        f.write("-- INSERT CUSTOMERS\n")
        cust_inserts = []
        generated_emails = set()
        
        # Asumsi semua daftar sebelum transaksi pertama
        reg_start = date(2018, 1, 1)
        reg_end = date(2019, 12, 31) 

        for i in range(1, NUM_CUSTOMERS + 1):
            gender = random.choice(['L', 'P'])
            first_name = random.choice(first_names_L) if gender == 'L' else random.choice(first_names_P)
            last_name = random.choice(last_names)
            
            email_base = f"{first_name.lower()}.{last_name.lower().replace(' ', '')}{random.randint(1,999)}@email.com"
            while email_base in generated_emails:
                email_base = f"{first_name.lower()}.{last_name.lower().replace(' ', '')}{random.randint(1000,9999)}@email.com"
            generated_emails.add(email_base)
            
            phone = "08" + "".join([str(random.randint(0,9)) for _ in range(10)])
            city, province = random.choice(cities_provinces)
            segment = random.choices(['New', 'Regular', 'VIP'], weights=[20, 60, 20])[0]
            reg_date = random_date(reg_start, reg_end)
            
            cust_inserts.append(f"({i}, '{first_name}', '{last_name}', '{gender}', '{email_base}', '{phone}', '{city}', '{province}', '{segment}', '{reg_date}')")
            
            # Batch write per 500 rows 
            if i % 500 == 0 or i == NUM_CUSTOMERS:
                f.write("INSERT INTO customers (customer_id, first_name, last_name, gender, email, phone, city, province, customer_segment, registration_date) VALUES\n")
                f.write(",\n".join(cust_inserts) + ";\n\n")
                cust_inserts = []

        # 4. ORDERS & ORDER ITEMS
        f.write("-- INSERT ORDERS & ITEMS\n")
        order_id = 1
        order_item_id = 1
        
        current_date = START_DATE
        while current_date <= END_DATE:
            num_orders = random.randint(ORDERS_PER_DAY_MIN, ORDERS_PER_DAY_MAX)
            order_inserts = []
            item_inserts = []
            
            for _ in range(num_orders):
                cust_id = random.randint(1, NUM_CUSTOMERS)
                status = random.choices(['Completed', 'Shipped', 'Pending', 'Cancelled'], weights=[85, 5, 5, 5])[0]
                
                shipped_date_val = "NULL"
                if status in ['Completed', 'Shipped']:
                    ship_d = current_date + timedelta(days=random.randint(1, 3))
                    shipped_date_val = f"'{ship_d}'"

                ship_method = random.choice(['JNE', 'SiCepat', 'GoSend', 'J&T'])
                ship_cost = random.choice([15000, 25000, 50000, 0])
                pay_method = random.choice(['Transfer Bank', 'Credit Card', 'E-Wallet', 'Virtual Account', 'QRIS'])
                
                order_inserts.append(f"({order_id}, {cust_id}, '{current_date}', {shipped_date_val}, '{status}', '{ship_method}', {ship_cost:.2f}, '{pay_method}')")
                
                num_items = random.randint(1, 3)
                # Ambil ID produk acak (1 s/d panjang data produk)
                chosen_product_indices = random.sample(range(len(products_data)), num_items)
                
                for p_idx in chosen_product_indices:
                    prod = products_data[p_idx]
                    p_id = p_idx + 1
                    unit_price = prod[3]
                    qty = random.randint(1, 2)
                    
                    # Logika diskon (10% peluang dapat diskon 5%-10%)
                    is_discounted = random.random() > 0.9
                    discount_amt = (unit_price * qty * random.choice([0.05, 0.10])) if is_discounted else 0.00
                    
                    item_inserts.append(f"({order_item_id}, {order_id}, {p_id}, {qty}, {unit_price:.2f}, {discount_amt:.2f})")
                    order_item_id += 1
                
                order_id += 1
                
            if order_inserts:
                f.write("INSERT INTO orders (order_id, customer_id, order_date, shipped_date, status, shipping_method, shipping_cost, payment_method) VALUES\n")
                f.write(",\n".join(order_inserts) + ";\n")
                
                f.write("INSERT INTO order_items (order_item_id, order_id, product_id, quantity, unit_price, discount_amount) VALUES\n")
                f.write(",\n".join(item_inserts) + ";\n")
            
            current_date += timedelta(days=1)

    print(f"Selesai! Berhasil membuat {order_id-1} Data Orders dan {order_item_id-1} Detail Items di file 'insert_data.sql'.")

if __name__ == "__main__":
    main()