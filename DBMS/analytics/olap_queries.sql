-- ==============================================================================
-- 📊 KATALOG KUERI ANALITIS (OLAP) - GRABMART NOW DATA WAREHOUSE
-- Mata Kuliah : Pangkalan Data (Kelas B) • Semester 3 • Universitas Udayana
-- Database    : grabmart_now_dwh_cleansed (Star Schema / Fact Constellation)
-- Skala Data  : ~1.037.000+ Baris Data (2020 - 2025)
-- ==============================================================================
-- Berkas ini memuat 7 kueri analitis tingkat lanjut (Window Functions, CTE,
-- Ranking, Rollup, & Partisi Analitis) untuk menjawab pertanyaan bisnis eksekutif
-- terkait Quick Commerce, Kepatuhan Rantai Dingin (Cold Chain), dan Logistik.
-- ==============================================================================

USE grabmart_now_dwh_cleansed;

-- ==============================================================================
-- 📈 KUERI 1: ANALISIS TREN FINANSIAL & PERTUMBUHAN OMZET YEAR-OVER-YEAR (YoY)
-- ==============================================================================
-- 🎯 TUJUAN BISNIS:
-- Mengevaluasi performa finansial platform secara makro dari tahun 2020 hingga 2025.
-- Direksi ingin mengetahui total penjualan kotor (Gross Sales), Harga Pokok Penjualan
-- (COGS), Laba Kotor (Gross Profit), Margin Keuntungan (%), serta persentase
-- pertumbuhan omzet tahunan (Year-over-Year / YoY Revenue Growth).
--
-- 🔍 TEKNIK SQL YANG DIGUNAKAN:
-- 1. Common Table Expressions (CTE) untuk agregasi awal per tahun.
-- 2. Window Function LAG() untuk membandingkan omzet tahun berjalan vs tahun lalu.
-- 3. Kalkulasi margin keuntungan dan persentase kenaikan/penurunan YoY.
--
-- 📊 OUTPUT YANG DIHASILKAN:
-- - year                : Tahun fiskal transaksi (2020 s/d 2025).
-- - total_orders        : Jumlah pesanan unik yang diselesaikan.
-- - total_items_sold    : Total unit barang fisik yang terjual.
-- - gross_sales_rp      : Total omzet kotor belanjaan (Rupiah).
-- - cogs_rp             : Total modal / beban pokok belanjaan (Rupiah).
-- - gross_profit_rp     : Laba kotor bersih dari selisih omzet dan COGS (Rupiah).
-- - profit_margin_pct   : Rasio persentase margin laba kotor terhadap omzet.
-- - previous_year_sales : Omzet kotor pada tahun sebelumnya.
-- - yoy_growth_pct      : Persentase pertumbuhan penjualan dibanding tahun sebelumnya.
-- ==============================================================================

WITH AnnualFinancials AS (
    SELECT 
        dt.year,
        COUNT(DISTINCT f.order_id_oltp) AS total_orders,
        SUM(f.quantity_sold) AS total_items_sold,
        ROUND(SUM(f.gross_sales_amount), 2) AS gross_sales,
        ROUND(SUM(f.cogs_amount), 2) AS total_cogs,
        ROUND(SUM(f.gross_profit_amount), 2) AS gross_profit,
        ROUND((SUM(f.gross_profit_amount) / NULLIF(SUM(f.gross_sales_amount), 0)) * 100, 2) AS profit_margin_pct
    FROM fact_order_fulfillment f
    JOIN dim_date dt ON f.date_key = dt.date_key
    GROUP BY dt.year
)
SELECT 
    year,
    total_orders,
    total_items_sold,   
    gross_sales AS gross_sales_rp,
    total_cogs AS cogs_rp,
    gross_profit AS gross_profit_rp,
    profit_margin_pct,
    LAG(gross_sales, 1) OVER (ORDER BY year) AS previous_year_sales,
    ROUND(
        ((gross_sales - LAG(gross_sales, 1) OVER (ORDER BY year)) / 
        NULLIF(LAG(gross_sales, 1) OVER (ORDER BY year), 0)) * 100, 
        2
    ) AS yoy_growth_pct
FROM AnnualFinancials
ORDER BY year ASC;


-- ==============================================================================
-- ⏱️ KUERI 2: AUDIT KETERLAMBATAN PENGIRIMAN (SLA > 30 MENIT) PER TOKO MIKRO
-- ==============================================================================
-- 🎯 TUJUAN BISNIS:
-- Janji utama platform GrabMart Now adalah garansi pengantaran instan <= 30 menit.
-- Kueri ini mengidentifikasi toko mikro (Dark Store) mana yang paling banyak mengalami
-- keterlambatan (SLA Breach), serta mendeteksi bottleneck utama: apakah keterlambatan
-- disebabkan oleh proses pengambilan barang di dalam gudang (Picking Duration)
-- atau hambatan perjalanan kurir di jalan raya (Delivery Duration).
--
-- 🔍 TEKNIK SQL YANG DIGUNAKAN:
-- 1. Conditional Aggregation: COUNT(DISTINCT CASE WHEN is_sla_breached = 1 ...)
-- 2. DENSE_RANK() OVER (ORDER BY ...) untuk meranking dark store terburuk.
-- 3. Kalkulasi rata-rata durasi picking, delivery, dan jarak tempuh (km).
--
-- 📊 OUTPUT YANG DIHASILKAN:
-- - store_rank               : Peringkat toko berdasarkan tingginya angka keterlambatan.
-- - store_name               : Nama toko mikro (Dark Store).
-- - city                     : Kota / Kabupaten lokasi hub.
-- - capacity_category        : Kategori kapasitas gudang (Small / Medium / Large).
-- - total_orders             : Total pesanan yang ditangani toko tersebut.
-- - late_orders_count        : Jumlah pesanan yang terlambat (> 30 menit).
-- - late_orders_pct          : Persentase pesanan terlambat (SLA Breach Rate).
-- - avg_picking_min          : Rata-rata waktu staf mengambil & mengemas barang (menit).
-- - avg_courier_min          : Rata-rata waktu kurir mengantar barang ke customer (menit).
-- - avg_total_fulfillment_min: Rata-rata waktu pemenuhan menyeluruh dari order masuk (menit).
-- - avg_distance_km          : Rata-rata radius jarak pengantaran kurir (km).
-- ==============================================================================

SELECT 
    DENSE_RANK() OVER (ORDER BY (COUNT(DISTINCT CASE WHEN f.is_sla_breached = 1 THEN f.order_id_oltp END) * 1.0 / COUNT(DISTINCT f.order_id_oltp)) DESC) AS store_rank,
    s.store_name,
    s.city,
    s.storage_capacity_category AS capacity_category,
    COUNT(DISTINCT f.order_id_oltp) AS total_orders,
    COUNT(DISTINCT CASE WHEN f.is_sla_breached = 1 THEN f.order_id_oltp END) AS late_orders_count,
    ROUND((COUNT(DISTINCT CASE WHEN f.is_sla_breached = 1 THEN f.order_id_oltp END) * 100.0 / COUNT(DISTINCT f.order_id_oltp)), 2) AS late_orders_pct,
    ROUND(AVG(f.picking_duration_minutes), 2) AS avg_picking_min,
    ROUND(AVG(f.delivery_duration_minutes), 2) AS avg_courier_min,
    ROUND(AVG(f.total_fulfillment_minutes), 2) AS avg_total_fulfillment_min,
    ROUND(AVG(f.delivery_distance_km), 2) AS avg_distance_km
FROM fact_order_fulfillment f
JOIN dim_dark_store s ON f.store_key = s.store_key
GROUP BY s.store_key, s.store_name, s.city, s.storage_capacity_category
ORDER BY late_orders_pct DESC;


-- ==============================================================================
-- ❄️ KUERI 3: AUDIT KEPATUHAN RANTAI DINGIN (COLD CHAIN TELEMETRY AUDIT)
-- ==============================================================================
-- 🎯 TUJUAN BISNIS:
-- Produk segar dingin (chilled: 2-8°C) dan makanan beku (frozen: -20 s/d -18°C)
-- sangat sensitif terhadap perubahan suhu tropis Bali. Kueri ini menganalisis
-- efektivitas tas kurir (Thermal Box vs Insulated Bag) dan jenis kendaraan
-- dalam mempertahankan suhu rantai dingin agar makanan tidak rusak saat diterima.
--
-- 🔍 TEKNIK SQL YANG DIGUNAKAN:
-- 1. Filter spesifik kategori penyimpanan suhu dingin (chilled & frozen).
-- 2. Pengecekan insiden kebocoran suhu (is_cold_chain_breached = 1).
-- 3. Kalkulasi rata-rata deviasi kenaikan suhu di atas standar keamanan makanan.
--
-- 📊 OUTPUT YANG DIHASILKAN:
-- - storage_temp_type    : Kategori suhu produk (chilled / frozen).
-- - bag_type             : Tipe tas pembawa kurir (Thermal Box, Cooler Bag, dsb).
-- - vehicle_type         : Jenis kendaraan kurir (Motor matic, motor kargo, dsb).
-- - total_cold_items     : Total item produk dingin yang diantarkan.
-- - breach_incidents     : Jumlah insiden suhu tas melebihi batas aman produk.
-- - breach_rate_pct      : Persentase kegagalan suhu rantai dingin (%).
-- - avg_bag_temp_celsius : Rata-rata pembacaan sensor suhu tas kurir (°C).
-- - max_recorded_temp    : Suhu tertinggi yang tercatat pada tas kurir (°C).
-- ==============================================================================

SELECT 
    p.storage_temp_type,
    c.bag_type,
    c.vehicle_type,
    COUNT(*) AS total_cold_items,
    SUM(f.is_cold_chain_breached) AS breach_incidents,
    ROUND((SUM(f.is_cold_chain_breached) * 100.0 / COUNT(*)), 2) AS breach_rate_pct,
    ROUND(AVG(f.courier_bag_temp_celsius), 1) AS avg_bag_temp_celsius,
    MAX(f.courier_bag_temp_celsius) AS max_recorded_temp
FROM fact_order_fulfillment f
JOIN dim_product p ON f.product_key = p.product_key
JOIN dim_courier c ON f.courier_key = c.courier_key
WHERE p.storage_temp_type IN ('chilled', 'frozen')
GROUP BY p.storage_temp_type, c.bag_type, c.vehicle_type
ORDER BY p.storage_temp_type, breach_rate_pct DESC;


-- ==============================================================================
-- 🥦 KUERI 4: ANALISIS LIMBAH DAN KERUGIAN STOK (INVENTORY SPOILAGE & FEFO LOSS)
-- ==============================================================================
-- 🎯 TUJUAN BISNIS:
-- Mengetahui nilai rupiah kerugian akibat stok makanan rusak atau kedaluwarsa
-- pada tabel fakta `fact_inventory_spoilage`. Kueri ini membedakan mana kerugian
-- alami (kedaluwarsa normal) vs kerugian yang dapat dicegah (kelalaian penanganan
-- gudang / temperatur / rusak jatuh) untuk perbaikan manajemen persediaan FEFO.
--
-- 🔍 TEKNIK SQL YANG DIGUNAKAN:
-- 1. Agregasi multi-dimensi (Kategori Produk & Toko Mikro).
-- 2. Breakdown kerugian preventable (dapat dicegah) vs non-preventable.
-- 3. Rata-rata lama barang mengendap di gudang (Holding Days) sebelum terbuang.
--
-- 📊 OUTPUT YANG DIHASILKAN:
-- - category_name             : Nama kategori barang (Sayur & Buah, Daging, dsb).
-- - total_spoilage_events     : Jumlah insiden pembuangan barang basi/rusak.
-- - total_waste_units         : Total kuantitas barang fisik yang dibuang.
-- - total_loss_rp             : Total nilai uang kerugian modal yang hilang (Rupiah).
-- - preventable_loss_rp       : Nilai kerugian akibat kelalaian penanganan/suhu (Rp).
-- - preventable_loss_pct      : Persentase kerugian yang seharusnya bisa dicegah (%).
-- - avg_holding_days_at_waste : Rata-rata hari barang tersimpan di gudang sebelum rusak.
-- ==============================================================================

SELECT 
    p.category_name,
    COUNT(*) AS total_spoilage_events,
    SUM(s.waste_quantity) AS total_waste_units,
    ROUND(SUM(s.total_loss_amount), 2) AS total_loss_rp,
    ROUND(SUM(CASE WHEN s.is_preventable_loss = 1 THEN s.total_loss_amount ELSE 0 END), 2) AS preventable_loss_rp,
    ROUND(
        (SUM(CASE WHEN s.is_preventable_loss = 1 THEN s.total_loss_amount ELSE 0 END) * 100.0 / 
        NULLIF(SUM(s.total_loss_amount), 0)), 
        2
    ) AS preventable_loss_pct,
    ROUND(AVG(s.batch_holding_days), 1) AS avg_holding_days_at_waste
FROM fact_inventory_spoilage s
JOIN dim_product p ON s.product_key = p.product_key
GROUP BY p.category_name
ORDER BY total_loss_rp DESC;


-- ==============================================================================
-- 👑 KUERI 5: SEGMENTASI PELANGGAN RFM (RECENCY, FREQUENCY, MONETARY VALUE)
-- ==============================================================================
-- 🎯 TUJUAN BISNIS:
-- Mengelompokkan 25.000 pelanggan ke dalam segmen analitis berdasarkan pola transaksi
-- mereka: seberapa baru mereka berbelanja (Recency), seberapa sering belanja (Frequency),
-- dan berapa total uang yang mereka belanjakan di platform GrabMart Now (Monetary).
--
-- 🔍 TEKNIK SQL YANG DIGUNAKAN:
-- 1. CTE untuk menghitung metrik R, F, dan M per pelanggan unik.
-- 2. NTILE(4) Window Function untuk membagi pelanggan ke kuartil nilai 1-4.
-- 3. CASE WHEN untuk mengklasifikasikan segmen pelanggan (Champions, Loyal, At Risk).
--
-- 📊 OUTPUT YANG DIHASILKAN:
-- - customer_segment   : Kategori segmen (Champions, Loyal Active, At Risk, Hibernating).
-- - customer_count     : Jumlah pelanggan dalam segmen tersebut.
-- - avg_orders_per_cust: Rata-rata frekuensi transaksi belanja pelanggan.
-- - avg_spend_per_cust : Rata-rata total uang yang dibelanjakan pelanggan (Rupiah).
-- - total_segment_sales: Total omzet yang disumbangkan oleh segmen tersebut (Rupiah).
-- - sales_share_pct    : Persentase kontribusi segmen terhadap total omzet platform.
-- ==============================================================================

WITH CustomerRFM AS (
    SELECT 
        c.customer_key,
        c.customer_id_oltp,
        c.full_name,
        DATEDIFF('2025-12-31', MAX(dt.full_date)) AS recency_days,
        COUNT(DISTINCT f.order_id_oltp) AS frequency_orders,
        SUM(f.net_sales_amount) AS monetary_spend
    FROM fact_order_fulfillment f
    JOIN dim_customer c ON f.customer_key = c.customer_key
    JOIN dim_date dt ON f.date_key = dt.date_key
    GROUP BY c.customer_key, c.customer_id_oltp, c.full_name
),
ScoredRFM AS (
    SELECT 
        *,
        NTILE(4) OVER (ORDER BY recency_days ASC) AS r_score,      -- Semakin baru berbelanja, skor semakin tinggi
        NTILE(4) OVER (ORDER BY frequency_orders DESC) AS f_score, -- Semakin sering berbelanja, skor semakin tinggi
        NTILE(4) OVER (ORDER BY monetary_spend DESC) AS m_score    -- Semakin banyak belanja, skor semakin tinggi
    FROM CustomerRFM
),
SegmentedCustomers AS (
    SELECT 
        *,
        CASE 
            WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN '1. Champions (Pelanggan Utama)'
            WHEN r_score >= 2 AND f_score >= 2 THEN '2. Loyal Active (Pelanggan Setia)'
            WHEN r_score <= 2 AND f_score >= 3 THEN '3. At Risk (Pelanggan Setia yang Mulai Jarang Belanja)'
            ELSE '4. Hibernating / Low Value (Pelanggan Tidak Aktif)'
        END AS customer_segment
    FROM ScoredRFM
)
SELECT 
    customer_segment,
    COUNT(*) AS customer_count,
    ROUND(AVG(frequency_orders), 1) AS avg_orders_per_cust,
    ROUND(AVG(monetary_spend), 2) AS avg_spend_per_cust,
    ROUND(SUM(monetary_spend), 2) AS total_segment_sales,
    ROUND(SUM(monetary_spend) * 100.0 / SUM(SUM(monetary_spend)) OVER(), 2) AS sales_share_pct
FROM SegmentedCustomers
GROUP BY customer_segment
ORDER BY total_segment_sales DESC;


-- ==============================================================================
-- 🚴 KUERI 6: KINERJA & PERINGKAT KURIR TERBAIK PER TOKO MIKRO (COURIER RANKING)
-- ==============================================================================
-- 🎯 TUJUAN BISNIS:
-- Mengevaluasi produktivitas 600 kurir operasional dan tingkat keberhasilan mereka
-- dalam memenuhi janji pengiriman instan. Digunakan manajemen untuk program insentif
-- kurir teladan bulanan atau evaluasi kurir yang bermasalah.
--
-- 🔍 TEKNIK SQL YANG DIGUNAKAN:
-- 1. Agregasi per kurir berdasarkan order yang berhasil diantarkan.
-- 2. DENSE_RANK() OVER (PARTITION BY store_name ORDER BY on_time_rate DESC)
--    untuk meranking kurir terbaik di setiap dark store masing-masing.
-- 3. Kalkulasi rata-rata kecepatan pengantaran (km per menit).
--
-- 📊 OUTPUT YANG DIHASILKAN:
-- - assigned_store_name : Toko mikro tempat kurir bertugas.
-- - courier_rank_in_hub : Ranking kurir di toko tersebut berdasarkan persentase tepat waktu.
-- - courier_code        : Kode identitas resmi kurir (contoh: CR-00142).
-- - courier_name        : Nama lengkap kurir.
-- - vehicle_type        : Tipe kendaraan kurir.
-- - total_delivered     : Total pesanan yang berhasil diantar kurir.
-- - on_time_orders      : Jumlah pesanan yang sampai tepat waktu (<= 30 menit).
-- - on_time_rate_pct    : Persentase ketepatan waktu pengiriman kurir (%).
-- - avg_delivery_min    : Rata-rata durasi perjalanan kurir dari toko ke rumah (menit).
-- ==============================================================================

WITH CourierStats AS (
    SELECT 
        c.assigned_store_name,
        c.courier_code,
        c.full_name AS courier_name,
        c.vehicle_type,
        COUNT(DISTINCT f.order_id_oltp) AS total_delivered,
        COUNT(DISTINCT CASE WHEN f.is_sla_breached = 0 THEN f.order_id_oltp END) AS on_time_orders,
        ROUND(
            (COUNT(DISTINCT CASE WHEN f.is_sla_breached = 0 THEN f.order_id_oltp END) * 100.0 / 
            COUNT(DISTINCT f.order_id_oltp)), 
            2
        ) AS on_time_rate_pct,
        ROUND(AVG(f.delivery_duration_minutes), 2) AS avg_delivery_min
    FROM fact_order_fulfillment f
    JOIN dim_courier c ON f.courier_key = c.courier_key
    GROUP BY c.courier_key, c.assigned_store_name, c.courier_code, c.full_name, c.vehicle_type
    HAVING total_delivered >= 100 -- Hanya evaluasi kurir yang sudah menangani minimal 100 pesanan
)
SELECT 
    assigned_store_name,
    DENSE_RANK() OVER (PARTITION BY assigned_store_name ORDER BY on_time_rate_pct DESC, total_delivered DESC) AS courier_rank_in_hub,
    courier_code,
    courier_name,
    vehicle_type,
    total_delivered,
    on_time_orders,
    on_time_rate_pct,
    avg_delivery_min
FROM CourierStats
ORDER BY assigned_store_name, courier_rank_in_hub ASC;


-- ==============================================================================
-- ⏰ KUERI 7: POLA JAM SIBUK & ANALISIS KERANJANG BELANJA (HOURLY RUSH HEATMAP)
-- ==============================================================================
-- 🎯 TUJUAN BISNIS:
-- Mengetahui kapan lonjakan pesanan belanjaan harian paling tinggi terjadi.
-- Informasi ini penting bagi manajer logistik untuk mengatur jadwal shift staf gudang
-- (picker & packer) agar tidak terjadi penumpukan order saat jam makan siang/malam.
--
-- 🔍 TEKNIK SQL YANG DIGUNAKAN:
-- 1. Penggabungan dimensi waktu `dim_time` (hour_24 & time_bucket).
-- 2. Kalkulasi Average Order Value (AOV = Total Omzet / Total Order).
-- 3. Kalkulasi Basket Size (Rata-rata jumlah unit barang yang dibeli per pesanan).
--
-- 📊 OUTPUT YANG DIHASILKAN:
-- - hour_24              : Jam operasional transaksi (0 s/d 23).
-- - time_bucket          : Kelompok waktu (Morning, Afternoon, Evening, Night).
-- - is_rush_hour         : Penanda jam sibuk pesanan (1 = Rush Hour, 0 = Normal).
-- - total_orders         : Total transaksi pesanan pada jam tersebut.
-- - total_items_sold     : Total barang fisik yang dibeli pada jam tersebut.
-- - avg_basket_size      : Rata-rata jumlah item barang per keranjang belanja.
-- - total_revenue_rp     : Total omzet belanja pada jam tersebut (Rupiah).
-- - avg_order_value_rp   : Rata-rata uang yang dikeluarkan per satu pesanan / AOV (Rupiah).
-- ==============================================================================

SELECT 
    t.hour_24,
    t.time_bucket,
    t.is_rush_hour,
    COUNT(DISTINCT f.order_id_oltp) AS total_orders,
    SUM(f.quantity_sold) AS total_items_sold,
    ROUND(SUM(f.quantity_sold) * 1.0 / COUNT(DISTINCT f.order_id_oltp), 2) AS avg_basket_size,
    ROUND(SUM(f.gross_sales_amount), 2) AS total_revenue_rp,
    ROUND(SUM(f.gross_sales_amount) / COUNT(DISTINCT f.order_id_oltp), 2) AS avg_order_value_rp
FROM fact_order_fulfillment f
JOIN dim_time t ON f.time_key = t.time_key
GROUP BY t.hour_24, t.time_bucket, t.is_rush_hour
ORDER BY t.hour_24 ASC;

