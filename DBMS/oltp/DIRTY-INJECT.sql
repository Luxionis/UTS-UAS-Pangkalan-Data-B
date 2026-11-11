-- =============================================================================
-- DIRTY-INJECT.sql  -  Injeksi Kotoran Data ke OLTP GrabMart Now (salinan)
-- Target  : grabmart_now_dirty   (BUKAN grabmart_now yang bersih!)
-- Sifat   : Deterministik - baris yang dikotori dipilih dengan MOD(id, n),
--           jadi hasilnya identik di setiap laptop (sama seperti seed 2026).
-- Log     : Setiap jenis kotoran dicatat di tabel _dirty_injection_log
--           (kode, tabel, jenis, jumlah baris) untuk bahan dokumentasi ETL.
-- Jalankan: SEKALI saja, setelah DB-RUN-ME.py mengisi grabmart_now_dirty.
-- =============================================================================

USE grabmart_now_dirty;          -- pengaman: semua perubahan hanya ke DB ini
SET SQL_SAFE_UPDATES = 0;        -- Workbench memblokir UPDATE massal tanpa ini

DROP TABLE IF EXISTS `_dirty_injection_log`;
CREATE TABLE `_dirty_injection_log` (
  `id`            INT AUTO_INCREMENT PRIMARY KEY,
  `kode`          VARCHAR(5),
  `tabel`         VARCHAR(40),
  `kategori`      VARCHAR(40),
  `jenis_kotoran` VARCHAR(160),
  `rows_affected` INT,
  `injected_at`   DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- -----------------------------------------------------------------------------
-- KATEGORI 1: FORMAT TIDAK KONSISTEN (inconsistent formatting)
-- -----------------------------------------------------------------------------

-- D01 Nama pelanggan HURUF BESAR + spasi di depan/belakang
UPDATE customers
SET full_name = CONCAT('  ', UPPER(full_name), '  ')
WHERE MOD(customer_id, 40) = 0;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D01','customers','Format','Nama UPPERCASE + leading/trailing spaces', ROW_COUNT());

-- D02 Nama pelanggan huruf kecil + spasi ganda di tengah
UPDATE customers
SET full_name = REPLACE(LOWER(full_name), ' ', '  ')
WHERE MOD(customer_id, 40) = 1;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D02','customers','Format','Nama lowercase + spasi ganda', ROW_COUNT());

-- D03 Nomor telepon format lokal 08xx (seharusnya +62xx)
UPDATE customers
SET phone_number = CONCAT('0', SUBSTRING(phone_number, 4))
WHERE MOD(customer_id, 25) = 2 AND phone_number LIKE '+62%';
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D03','customers','Format','Telepon format 08xx, bukan +62xx', ROW_COUNT());

-- D04 Email huruf besar
UPDATE customers
SET email = UPPER(email)
WHERE MOD(customer_id, 30) = 3;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D04','customers','Format','Email UPPERCASE', ROW_COUNT());

-- D05 Nama kota toko tidak seragam (huruf kecil / huruf besar + spasi)
UPDATE dark_stores SET city = LOWER(city) WHERE store_id IN (2, 7);
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D05','dark_stores','Format','Kota lowercase (mis. "denpasar")', ROW_COUNT());

UPDATE dark_stores SET city = CONCAT(' ', UPPER(city), ' ') WHERE store_id IN (4, 11);
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D05','dark_stores','Format','Kota UPPERCASE + spasi (mis. " GIANYAR ")', ROW_COUNT());

-- -----------------------------------------------------------------------------
-- KATEGORI 2: NILAI TIDAK VALID / TIDAK LOGIS
-- -----------------------------------------------------------------------------

-- D06 total_amount tidak sama dengan subtotal + delivery_fee - discount
UPDATE orders
SET total_amount = total_amount + 5000
WHERE order_status = 'delivered' AND MOD(order_id, 400) = 0;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D06','orders','Nilai tidak valid','total_amount != subtotal + fee - discount (+Rp5.000)', ROW_COUNT());

-- D07 Tanggal pesanan di masa depan (di luar rentang dim_date 2020-2025)
UPDATE orders
SET created_at = created_at + INTERVAL 3 YEAR
WHERE order_status = 'delivered' AND MOD(order_id, 5000) = 17;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D07','orders','Nilai tidak valid','created_at di masa depan (+3 tahun)', ROW_COUNT());

-- D08 Kuantitas negatif
UPDATE order_items SET quantity = -quantity WHERE MOD(order_item_id, 1500) = 0;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D08','order_items','Nilai tidak valid','quantity negatif', ROW_COUNT());

-- D09 Kuantitas nol
UPDATE order_items SET quantity = 0 WHERE MOD(order_item_id, 1500) = 1;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D09','order_items','Nilai tidak valid','quantity = 0', ROW_COUNT());

-- D10 Harga satuan nol (total_price jadi tidak cocok)
UPDATE order_items SET unit_price = 0 WHERE MOD(order_item_id, 2000) = 5;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D10','order_items','Nilai tidak valid','unit_price = 0', ROW_COUNT());

-- D11 Suhu tas kurir tidak masuk akal (sensor error)
UPDATE delivery_logs SET courier_bag_temp_celsius = 999.0
WHERE courier_bag_temp_celsius IS NOT NULL AND MOD(order_id, 900) = 0;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D11','delivery_logs','Outlier','Suhu tas 999.0 C (sensor error)', ROW_COUNT());

UPDATE delivery_logs SET courier_bag_temp_celsius = -99.0
WHERE courier_bag_temp_celsius IS NOT NULL AND MOD(order_id, 900) = 1;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D11','delivery_logs','Outlier','Suhu tas -99.0 C (sensor error)', ROW_COUNT());

-- -----------------------------------------------------------------------------
-- KATEGORI 3: URUTAN WAKTU SALAH & DATA HILANG
-- -----------------------------------------------------------------------------

-- D12 Pesanan "diterima" sebelum dipesan (delivered_at < placed_at)
UPDATE delivery_logs dl
JOIN orders o ON o.order_id = dl.order_id
SET dl.delivered_at = dl.placed_at - INTERVAL 15 MINUTE
WHERE o.order_status = 'delivered' AND MOD(dl.order_id, 600) = 0;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D12','delivery_logs','Urutan waktu','delivered_at lebih awal dari placed_at', ROW_COUNT());

-- D13 Pesanan berstatus delivered tetapi delivered_at kosong
UPDATE delivery_logs dl
JOIN orders o ON o.order_id = dl.order_id
SET dl.delivered_at = NULL
WHERE o.order_status = 'delivered' AND MOD(dl.order_id, 800) = 7;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D13','delivery_logs','Data hilang','delivered_at NULL pada pesanan delivered', ROW_COUNT());

-- -----------------------------------------------------------------------------
-- KATEGORI 4: INTEGRITAS REFERENSIAL & DUPLIKAT
-- (FK dimatikan sementara, meniru sistem sumber yang tidak menjaga relasi)
-- -----------------------------------------------------------------------------
SET FOREIGN_KEY_CHECKS = 0;

-- D14 Pesanan menunjuk pelanggan yang tidak ada (orphan)
UPDATE orders SET customer_id = 9999999
WHERE order_status = 'delivered' AND MOD(order_id, 10000) = 29;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D14','orders','Referensial','customer_id tidak ada di customers (orphan)', ROW_COUNT());

-- D15 Item menunjuk batch yang tidak ada (orphan)
UPDATE order_items SET batch_id = 99999999 WHERE MOD(order_item_id, 7000) = 11;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D15','order_items','Referensial','batch_id tidak ada di inventory_batches (orphan)', ROW_COUNT());

SET FOREIGN_KEY_CHECKS = 1;

-- D16 Baris item terduplikasi (mis. tombol "pesan" terklik dua kali)
INSERT INTO order_items (order_id, product_id, batch_id, quantity, unit_price, total_price)
SELECT order_id, product_id, batch_id, quantity, unit_price, total_price
FROM order_items
WHERE MOD(order_item_id, 3000) = 13;
INSERT INTO _dirty_injection_log (kode, tabel, kategori, jenis_kotoran, rows_affected)
VALUES ('D16','order_items','Duplikat','Baris item tercatat dua kali', ROW_COUNT());

SET SQL_SAFE_UPDATES = 1;

-- =============================================================================
-- LAPORAN: ringkasan kotoran yang disuntikkan (screenshot untuk laporan)
-- =============================================================================
SELECT kode, tabel, kategori, jenis_kotoran, rows_affected
FROM _dirty_injection_log ORDER BY id;
