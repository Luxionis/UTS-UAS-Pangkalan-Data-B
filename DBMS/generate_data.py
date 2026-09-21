import random
from datetime import datetime, timedelta

# Konfigurasi ID maksimal berdasarkan data INSERT di atas
MAX_CUSTOMERS = 10
MAX_PRODUCTS = 15
TOTAL_ORDERS_TO_GENERATE = 5000

# Fungsi helper untuk random tanggal
def random_date(start, end):
    return start + timedelta(days=random.randint(0, int((end - start).days)))

start_date = datetime.strptime('2025-10-01', '%Y-%m-%d')
end_date = datetime.strptime('2026-08-31', '%Y-%m-%d')
statuses = ['Completed', 'Completed', 'Completed', 'Pending', 'Shipped', 'Processing']

with open("insert_ribuan_data.sql", "w") as f:
    f.write("USE db_ecommerce;\n\n")
    
    # Generate Orders
    f.write("-- GENERATE 5000 ORDERS\n")
    f.write("INSERT INTO orders (customer_id, order_date, status) VALUES\n")
    
    order_values = []
    for i in range(TOTAL_ORDERS_TO_GENERATE):
        cust_id = random.randint(1, MAX_CUSTOMERS)
        o_date = random_date(start_date, end_date).strftime('%Y-%m-%d')
        status = random.choice(statuses)
        order_values.append(f"({cust_id}, '{o_date}', '{status}')")
    
    f.write(",\n".join(order_values) + ";\n\n")
    
    # Generate Order Items (1 to 3 items per order)
    f.write("-- GENERATE ORDER ITEMS\n")
    f.write("INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES\n")
    
    item_values = []
    for order_id in range(16, 16 + TOTAL_ORDERS_TO_GENERATE): # Mulai dari order_id setelah manual insert
        num_items = random.randint(1, 3)
        for _ in range(num_items):
            prod_id = random.randint(1, MAX_PRODUCTS)
            qty = random.randint(1, 5)
            # Harga statis untuk kemudahan, di real-case bisa ambil DB
            price = 50000.00 
            item_values.append(f"({order_id}, {prod_id}, {qty}, {price})")
            
    f.write(",\n".join(item_values) + ";\n")
    
print("File insert_ribuan_data.sql berhasil dibuat!")