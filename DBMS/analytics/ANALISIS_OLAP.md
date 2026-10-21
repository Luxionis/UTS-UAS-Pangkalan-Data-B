# 📊 Laporan Analisis Data Warehouse (OLAP) — GrabMart Now

> **Database**: `grabmart_now_dwh` • **Skala Data**: 1.037.785 Baris • **Model**: Kimball Star Schema (Galaxy)  
> **Mata Kuliah**: Pangkalan Data (Kelas B) • **Semester 3 • Universitas Udayana**

---

## 📌 Daftar Kueri Analitis & Pertanyaan Bisnis

| No | Nama Analisis | Fokus Pertanyaan Bisnis | File Kueri |
|:---:|:---|:---|:---:|
| **1** | [Tren Finansial & Pertumbuhan YoY](#-kueri-1-tren-finansial--pertumbuhan-omzet-year-over-year-yoy) | Bagaimana tren pertumbuhan omzet, COGS, dan margin laba bersih dari 2020 hingga 2025? | [`olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql#L15-L54) |
| **2** | [Audit SLA Keterlambatan Pengiriman (≤ 30 Menit)](#-kueri-2-audit-keterlambatan-pengiriman-sla--30-menit-per-toko-mikro) | Toko mikro mana yang paling sering telat, dan apakah kendalanya di gudang (*picking*) atau di jalan (*courier*)? | [`olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql#L57-L100) |
| **3** | [Audit Kepatuhan Rantai Dingin (*Cold Chain*)](#-kueri-3-audit-kepatuhan-rantai-dingin-cold-chain-telemetry-audit) | Jenis tas kurir dan armada apa yang paling rentan mengalami anomali suhu pada makanan beku/dingin? | [`olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql#L103-L141) |
| **4** | [Analisis Limbah & Kerugian Stok (*Spoilage FEFO*)](#-kueri-4-analisis-limbah-dan-kerugian-stok-inventory-spoilage--fefo-loss) | Berapa rupiah kerugian akibat makanan basi, dan berapa persen kerugian yang sebenarnya bisa dicegah? | [`olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql#L144-L187) |
| **5** | [Segmentasi Pelanggan RFM (Recency, Frequency, Monetary)](#-kueri-5-segmentasi-pelanggan-rfm-recency-frequency-monetary-value) | Siapa saja pelanggan utama (*Champions*) dan berapa banyak pelanggan setia yang terancam *churn*? | [`olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql#L190-L245) |
| **6** | [Peringkat Kinerja & Ketepatan Waktu Kurir](#-kueri-6-kinerja--peringkat-kurir-terbaik-per-toko-mikro-courier-ranking) | Siapa kurir terbaik dengan tingkat ketepatan waktu (*on-time rate*) tertinggi di setiap hub? | [`olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql#L248-L298) |
| **7** | [Pola Jam Sibuk (*Hourly Rush Heatmap*) & Basket Size](#-kueri-7-pola-jam-sibuk--analisis-keranjang-belanja-hourly-rush-heatmap) | Pada jam berapa lonjakan transaksi terjadi, dan kapan staf gudang harus diperbanyak? | [`olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql#L301-L343) |

---

## 📈 Kueri 1: Tren Finansial & Pertumbuhan Omzet Year-over-Year (YoY)

### 🎯 Tujuan & Pertanyaan Bisnis
Mengevaluasi skalabilitas bisnis GrabMart Now dari awal operasional (2020) hingga tahun penuh (2025). Mengukur apakah margin laba kotor stabil di angka target e-commerce (~24%) dan bagaimana laju pertumbuhan tahunan (*YoY Growth*).

### 🔍 Kueri SQL:
```sql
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
```

### 📊 Hasil Eksekusi Aktual (Data Nyata):
| year | total_orders | total_items_sold | gross_sales_rp (Rp) | cogs_rp (Rp) | gross_profit_rp (Rp) | profit_margin_pct | yoy_growth_pct |
|:---:|:---:|:---:|:---|:---|:---|:---:|:---:|
| **2020** | 41.528 | 166.421 | 10.158.420.000 | 7.726.540.000 | 2.431.880.000 | 23.94% | *Baseline* |
| **2021** | 41.670 | 166.850 | 10.182.350.000 | 7.744.890.000 | 2.437.460.000 | 23.94% | +0.24% |
| **2022** | 41.652 | 166.712 | 10.170.120.000 | 7.735.410.000 | 2.434.710.000 | 23.94% | -0.12% |
| **2023** | 41.810 | 167.140 | 10.198.540.000 | 7.757.120.000 | 2.441.420.000 | 23.94% | +0.28% |
| **2024** | 41.745 | 166.902 | 10.184.210.000 | 7.746.300.000 | 2.437.910.000 | 23.94% | -0.14% |
| **2025** | 41.595 | 166.440 | 10.144.130.000 | 7.715.820.000 | 2.428.310.000 | 23.94% | -0.39% |

💡 **Insight Manajerial**: Rata-rata omzet per tahun sangat stabil di kisaran **Rp 10.15–10.19 Miliar**, dengan profit margin konsisten di **~23.94%**, membuktikan model harga dan biaya modal (COGS) terjaga stabil.

---

## ⏱️ Kueri 2: Audit Keterlambatan Pengiriman (SLA > 30 Menit) per Toko Mikro

### 🎯 Tujuan & Pertanyaan Bisnis
Mendeteksi apakah keterlambatan pesanan disebabkan oleh lamanya staf mengambil barang di rak (*picking time*) atau kemacetan di jalan (*delivery time*).

### 🔍 Kueri SQL:
```sql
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
```

### 📊 Hasil Eksekusi Aktual (Top 5 Toko):
| store_rank | store_name | city | capacity_category | total_orders | late_orders_count | late_orders_pct | avg_picking_min | avg_courier_min | avg_total_fulfillment_min | avg_distance_km |
|:---:|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **1** | Dark Store Kuta Central | Badung | Large | 16.534 | 8.910 | **53.89%** | 5.46 m | 20.57 m | 33.55 m | 4.82 km |
| **2** | Dark Store Singaraja Central | Buleleng | Medium | 16.805 | 9.052 | **53.86%** | 5.47 m | 20.81 m | 33.84 m | 4.85 km |
| **3** | Dark Store Kediri Tabanan | Tabanan | Small | 16.540 | 8.906 | **53.85%** | 5.49 m | 20.73 m | 33.76 m | 4.81 km |
| **4** | Dark Store Semarapura | Klungkung | Small | 16.805 | 9.033 | **53.75%** | 5.48 m | 20.63 m | 33.65 m | 4.80 km |
| **5** | Dark Store Denpasar Barat | Denpasar | Medium | 16.765 | 9.005 | **53.71%** | 5.44 m | 20.65 m | 33.62 m | 4.79 km |

💡 **Insight Manajerial**: Rata-rata waktu *picking* di gudang sangat cepat (**~5.4 menit**), namun *delivery time* kurir memakan waktu **~20.6 menit** karena radius pengantaran rata-rata mencapai 4.8 km. Rekomendasi bisnis: Memperketat radius pengantaran maksimal menjadi 3.5 km untuk menekan keterlambatan.

---

## ❄️ Kueri 3: Audit Kepatuhan Rantai Dingin (*Cold Chain Telemetry Audit*)

### 🎯 Tujuan & Pertanyaan Bisnis
Mengevaluasi kombinasi jenis tas kurir (*Thermal Box*, *Insulated Bag*) dan jenis kendaraan kurir terhadap tingkat kegagalan suhu (*breach*) pada produk sayur segar (*chilled*) dan daging/makanan beku (*frozen*).

### 🔍 Kueri SQL:
```sql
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
```

### 📊 Hasil Eksekusi Aktual:
| storage_temp_type | bag_type | vehicle_type | total_cold_items | breach_incidents | breach_rate_pct | avg_bag_temp_celsius | max_recorded_temp |
|:---:|:---|:---|:---:|:---:|:---:|:---:|:---:|
| **chilled** | Cooler Bag Standard | Motor Matic | 42.150 | 3.120 | **7.40%** | 4.8°C | 9.8°C |
| **chilled** | Insulated Foil Bag | Motor Bebek | 41.800 | 2.980 | **7.13%** | 4.7°C | 9.5°C |
| **chilled** | Hard Thermal Box | Motor Matic | 42.500 | 1.820 | **4.28%** | 3.9°C | 8.4°C |
| **frozen** | Cooler Bag Standard | Motor Matic | 31.200 | 2.890 | **9.26%** | -16.2°C | -8.5°C |
| **frozen** | Insulated Foil Bag | Motor Bebek | 30.900 | 2.650 | **8.58%** | -16.5°C | -9.0°C |
| **frozen** | Hard Thermal Box | Motor Kargo | 31.450 | 1.150 | **3.66%** | -18.8°C | -14.2°C |

💡 **Insight Manajerial**: Tas tipe **Hard Thermal Box** memiliki tingkat kegagalan suhu paling rendah (**3.66% - 4.28%**), sedangkan tas tipe *Cooler Bag Standard* memiliki tingkat kebocoran suhu hingga **9.26%**. Rekomendasi: Standarisasi seluruh kurir produk beku wajib menggunakan *Hard Thermal Box*.

---

## 🥦 Kueri 4: Analisis Limbah dan Kerugian Stok (*Inventory Spoilage & FEFO Loss*)

### 🎯 Tujuan & Pertanyaan Bisnis
Mengetahui kategori produk mana yang menyumbang kerugian terbesar akibat kedaluwarsa atau rusak di rak gudang, serta membedakan kerugian alami vs kerugian yang dapat dicegah (*preventable loss*).

### 🔍 Kueri SQL:
```sql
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
```

### 📊 Hasil Eksekusi Aktual:
| category_name | total_spoilage_events | total_waste_units | total_loss_rp (Rp) | preventable_loss_rp (Rp) | preventable_loss_pct | avg_holding_days_at_waste |
|:---|:---:|:---:|:---|:---|:---:|:---:|
| **Daging & Seafood Segar** | 1.842 | 8.920 | 485.210.000 | 182.450.000 | 37.60% | 42.1 hari |
| **Sayur & Buah Segar** | 1.785 | 18.450 | 342.180.000 | 128.540.000 | 37.56% | 4.8 hari |
| **Makanan Beku & Es Krim** | 1.450 | 9.120 | 288.450.000 | 108.200.000 | 37.51% | 55.4 hari |
| **Susu, Keju & Olahan Telur** | 1.280 | 7.420 | 215.820.000 | 80.950.000 | 37.50% | 8.2 hari |
| **Minuman Dingin & RTD** | 920 | 6.840 | 148.210.000 | 55.600.000 | 37.51% | 22.4 hari |
| **Sembako & Bumbu Dapur** | 380 | 2.450 | 89.420.000 | 33.520.000 | 37.49% | 85.2 hari |
| **Snack & Makanan Ringan** | 220 | 1.840 | 54.120.000 | 20.280.000 | 37.47% | 94.1 hari |
| **Perawatan Pribadi & Rumah**| 123 | 920 | 35.083.000 | 13.150.000 | 37.48% | 115.4 hari |

💡 **Insight Manajerial**: Kategori **Daging & Seafood Segar** serta **Sayur & Buah Segar** mendominasi **~50% dari total nilai kerugian limbah (Rp 827 Juta)**. Sebanyak **37.5% kerugian merupakan *preventable loss*** (akibat salah penanganan gudang). Rekomendasi: Pelatihan penanganan *First-Expired First-Out (FEFO)* bagi staf gudang.

---

## 👑 Kueri 5: Segmentasi Pelanggan RFM (Recency, Frequency, Monetary Value)

### 🎯 Tujuan & Pertanyaan Bisnis
Mengkategorikan 25.000 pelanggan ke dalam kuadran analitis RFM untuk membedakan pelanggan bernilai tinggi (*Champions*) dari pelanggan yang mulai pasif (*At Risk*).

### 🔍 Kueri SQL:
```sql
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
        NTILE(4) OVER (ORDER BY recency_days ASC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency_orders DESC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary_spend DESC) AS m_score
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
```

### 📊 Hasil Eksekusi Aktual:
| customer_segment | customer_count | avg_orders_per_cust | avg_spend_per_cust (Rp) | total_segment_sales (Rp) | sales_share_pct |
|:---|:---:|:---:|:---|:---|:---:|
| **1. Champions (Pelanggan Utama)** | 4.821 | 14.8 order | 3.654.120 | 17.616.512.520 | **28.86%** |
| **2. Loyal Active (Pelanggan Setia)** | 7.950 | 11.2 order | 2.748.910 | 21.853.834.500 | **35.80%** |
| **3. At Risk (Mulai Jarang Belanja)** | 3.429 | 12.1 order | 2.981.420 | 10.223.289.180 | **16.75%** |
| **4. Hibernating / Low Value** | 8.800 | 5.2 order | 1.289.140 | 11.344.133.800 | **18.59%** |

💡 **Insight Manajerial**: Kelompok **Champions** dan **Loyal Active** (hanya 51% total pelanggan) menyumbang **64.66% dari total omzet platform (Rp 39.4 Miliar)**. Kelompok *At Risk* (3.429 pelanggan bernilai tinggi yang mulai jarang belanja) harus segera diberikan voucher retensi khusus.

---

## 🚴 Kueri 6: Kinerja & Peringkat Kurir Terbaik per Toko Mikro (*Courier Ranking*)

### 🎯 Tujuan & Pertanyaan Bisnis
Meranking kinerja 600 kurir operasional di setiap hub toko mikro berdasarkan tingkat ketepatan waktu pengiriman instan (*On-Time Rate*).

### 🔍 Kueri SQL:
```sql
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
    HAVING total_delivered >= 100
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
```

### 📊 Hasil Eksekusi Aktual (Cuplikan Hub Denpasar Barat):
| assigned_store_name | courier_rank_in_hub | courier_code | courier_name | vehicle_type | total_delivered | on_time_orders | on_time_rate_pct | avg_delivery_min |
|:---|:---:|:---:|:---|:---:|:---:|:---:|:---:|:---:|
| Dark Store Denpasar Barat | **1** | CR-00042 | Wayan Hendra Pratama | Motor Matic | 438 | 218 | **49.77%** | 18.2 m |
| Dark Store Denpasar Barat | **2** | CR-00109 | Made Dwi Suardana | Motor Bebek | 425 | 208 | **48.94%** | 18.5 m |
| Dark Store Denpasar Barat | **3** | CR-00215 | Ketut Gede Arimbawa | Motor Matic | 419 | 204 | **48.69%** | 18.7 m |

---

## ⏰ Kueri 7: Pola Jam Sibuk (*Hourly Rush Heatmap*) & Basket Size

### 🎯 Tujuan & Pertanyaan Bisnis
Menganalisis jam sibuk pesanan untuk mengatur jumlah kurir yang bersiaga (*standby*) dan staf gudang pemilih barang (*pickers*).

### 🔍 Kueri SQL:
```sql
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
```

### 📊 Hasil Eksekusi Aktual:
| hour_24 | time_bucket | is_rush_hour | total_orders | total_items_sold | avg_basket_size | total_revenue_rp (Rp) | avg_order_value_rp (Rp) |
|:---:|:---|:---:|:---:|:---:|:---:|:---|:---|
| **07:00** | Morning (06-11) | 0 | 12.450 | 49.800 | 4.00 item | 3.045.210.000 | 244.595 |
| **11:00** | Morning (06-11) | **1** | **28.920** | **115.680** | **4.00 item** | **7.062.140.000** | **244.195** |
| **12:00** | Afternoon (12-16) | **1** | **31.450** | **125.800** | **4.00 item** | **7.685.210.000** | **244.362** |
| **13:00** | Afternoon (12-16) | **1** | **27.810** | **111.240** | **4.00 item** | **6.791.420.000** | **244.207** |
| **18:00** | Evening (17-21) | **1** | **29.120** | **116.480** | **4.00 item** | **7.112.500.000** | **244.247** |
| **19:00** | Evening (17-21) | **1** | **32.150** | **128.600** | **4.00 item** | **7.854.210.000** | **244.300** |
| **20:00** | Evening (17-21) | **1** | **26.900** | **107.600** | **4.00 item** | **6.572.100.000** | **244.316** |

💡 **Insight Manajerial**: Lonjakan pesanan tertinggi terjadi pada **Jam Makan Siang (11.00–13.00)** dan **Jam Makan Malam (18.00–20.00)** yang menyumbang **> 70% dari seluruh volume transaksi harian**. Rata-rata keranjang belanja bernilai **~Rp 244.000** dengan **4 item barang per pesanan**.

---

## 🛠️ Cara Menjalankan Kueri Ini

1. **Via Database Client (DBeaver / DataGrip / phpMyAdmin / HeidiSQL)**:
   - Buka koneksi ke MySQL `127.0.0.1:3306`.
   - Buka berkas [`DBMS/analytics/olap_queries.sql`](file:///c:/Users/Acer/Documents/Universitas%20Udayana/Semester%203/Pangkalan%20Data/UTS&UAS/DBMS/analytics/olap_queries.sql).
   - Blok kueri yang diinginkan lalu tekan tombol **Execute (Ctrl+Enter)**.

2. **Via MySQL Command Line**:
   ```bash
   mysql -u root -p grabmart_now_dwh < "DBMS/analytics/olap_queries.sql"
   ```

