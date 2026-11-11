# ETL Cleansing — `grabmart_now_dirty` → `grabmart_now_dwh_cleansed`

Pipeline ETL dengan tahap **data cleansing**. Sumbernya data ori OLTP (`grabmart_now_dirty`), yang mengandung masalah kualitas data. Hasilnya star schema yang bersih dan bisa diaudit. Data sumber tidak pernah diubah: pembersihan terjadi di staging area di dalam database DWH.

## Menjalankan

Dari folder utama repo, dengan venv aktif:

```bash
export DB_PORT=8889 DB_PASSWORD=root      # sesuaikan dengan server MySQL (MAMP: 8889/root)
python DBMS/dwh/cleansed/DWH-RUN-ME.py    # tambahkan --yes untuk melewati menu konfirmasi
```

Database target dan seluruh tabelnya dibuat otomatis dari `dump/table/ddl_grabmart_now_dwh_cleansed.sql`. Nama database bisa diganti lewat `OLTP_DB_NAME` dan `DWH_DB_NAME`. Satu kali jalan memakan sekitar 2–3 menit untuk ±1,6 juta baris sumber.

## Tahapan pipeline

| Tahap | Isi | Jejak |
| --- | --- | --- |
| 0 Setup | Membuat database + tabel, menu konfirmasi, full reload | — |
| 1 Profiling | Menghitung masalah kualitas data di sumber | `etl_cleansing_log` (stage `PROFILING`) |
| 2 Dimensi | Memuat 6 dimensi, membersihkan nama/telepon/email/kota, membuat *unknown member* (`key = -1`) | `etl_cleansing_log` (stage `CLEANSING`) |
| 3 Staging + cleansing | Menyalin item pesanan delivered ke `stg_order_lines`, lalu validasi, perbaikan, deduplikasi | `etl_rejected_rows`, `etl_cleansing_log` |
| 4 Load | Memuat baris yang lolos ke `fact_order_fulfillment` dan `fact_inventory_spoilage` | `etl_cleansing_log` (stage `LOAD`) |
| 5 Audit | Rekonsiliasi, kualitas data, integritas referensial | `etl_audit_log` |

## Aturan pembersihan

| Kode | Masalah | Tindakan |
| --- | --- | --- |
| C01 | Nama pelanggan berspasi berlebih / huruf tidak seragam | Diperbaiki: TRIM, spasi dirapatkan, Title Case |
| C02 | Telepon format `08xx` | Diperbaiki: `+628xx` |
| C03 | Email huruf besar / berspasi | Diperbaiki: TRIM + huruf kecil |
| C04 | Kota / kecamatan tidak baku | Diperbaiki: TRIM + Title Case |
| F00 | Pesanan bukan `delivered` | Disaring (bukan pendapatan riil) |
| V01 | Tanggal pesanan di luar 2020–2025 | Ditolak ke karantina |
| V02 | Pesanan delivered tanpa `delivered_at` | Ditolak ke karantina |
| V03 | Diterima sebelum dipesan / diambil kurir | Ditolak ke karantina |
| V04 | Kuantitas ≤ 0 | Ditolak ke karantina |
| D01 | Item duplikat (pesanan + produk sama) | Salinan ditolak, baris pertama dipertahankan |
| F01 | Harga satuan 0 | Diperbaiki: `total_price / quantity` |
| F02 | Suhu tas di luar −30 s/d 60 °C | Diperbaiki: jadi NULL, tidak dihitung sebagai cold chain breach |
| F03 | `total_amount` tidak konsisten | Ditandai: tidak dipakai, `net_sales` dihitung dari komponennya |
| R01 | Pelanggan tidak ada (orphan) | Diarahkan ke Unknown Customer (`customer_key = -1`) |
| R02 | Batch tidak ada (orphan) | Ditandai: penjualan tetap dimuat |

Juga diperbaiki: `is_preventable_loss` kini memakai nilai ENUM sumber (`temperature_abuse`, `damaged_packaging`).

## Kueri untuk dokumentasi

```sql
USE grabmart_now_dwh_cleansed;
SELECT * FROM etl_cleansing_log ORDER BY log_id;                          -- jejak per aturan
SELECT rule_code, reason, COUNT(*) AS baris, SUM(gross_amount) AS omzet
FROM etl_rejected_rows GROUP BY rule_code, reason;                        -- ringkasan karantina
SELECT * FROM etl_rejected_rows LIMIT 20;                                 -- contoh baris ditolak
SELECT check_group, check_name, expected_value, actual_value, status
FROM etl_audit_log ORDER BY audit_id;                                     -- hasil audit
```

Kueri OLAP di `DBMS/analytics/olap_queries.sql` bisa dijalankan ke DWH ini dengan mengganti baris `USE grabmart_now_dwh;` menjadi `USE grabmart_now_dwh_cleansed;`.
