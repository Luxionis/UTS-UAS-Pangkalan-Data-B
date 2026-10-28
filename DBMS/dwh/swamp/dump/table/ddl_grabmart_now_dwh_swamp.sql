-- MySQL dump 10.13  Distrib 8.0.30, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: grabmart_now_dwh_swamp
-- ------------------------------------------------------
-- Server version	8.0.30

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `dim_courier`
--

DROP TABLE IF EXISTS `dim_courier`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_courier` (
  `courier_key` int NOT NULL AUTO_INCREMENT,
  `courier_id_oltp` int NOT NULL,
  `courier_code` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `full_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `vehicle_type` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `bag_type` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `assigned_store_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`courier_key`),
  KEY `idx_dim_courier_oltp` (`courier_id_oltp`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_courier`
--

LOCK TABLES `dim_courier` WRITE;
/*!40000 ALTER TABLE `dim_courier` DISABLE KEYS */;
/*!40000 ALTER TABLE `dim_courier` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dim_customer`
--

DROP TABLE IF EXISTS `dim_customer`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_customer` (
  `customer_key` int NOT NULL AUTO_INCREMENT,
  `customer_id_oltp` int NOT NULL,
  `full_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `phone_number` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `default_delivery_address` text COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`customer_key`),
  KEY `idx_dim_customer_oltp` (`customer_id_oltp`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_customer`
--

LOCK TABLES `dim_customer` WRITE;
/*!40000 ALTER TABLE `dim_customer` DISABLE KEYS */;
/*!40000 ALTER TABLE `dim_customer` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dim_dark_store`
--

DROP TABLE IF EXISTS `dim_dark_store`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_dark_store` (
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
  KEY `idx_dim_store_oltp` (`store_id_oltp`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_dark_store`
--

LOCK TABLES `dim_dark_store` WRITE;
/*!40000 ALTER TABLE `dim_dark_store` DISABLE KEYS */;
/*!40000 ALTER TABLE `dim_dark_store` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dim_date`
--

DROP TABLE IF EXISTS `dim_date`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_date` (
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
  KEY `idx_dim_date_year_month` (`year`,`month_num`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_date`
--

LOCK TABLES `dim_date` WRITE;
/*!40000 ALTER TABLE `dim_date` DISABLE KEYS */;
/*!40000 ALTER TABLE `dim_date` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dim_product`
--

DROP TABLE IF EXISTS `dim_product`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_product` (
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
  KEY `idx_dim_product_oltp` (`product_id_oltp`),
  KEY `idx_dim_product_current` (`is_current`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_product`
--

LOCK TABLES `dim_product` WRITE;
/*!40000 ALTER TABLE `dim_product` DISABLE KEYS */;
/*!40000 ALTER TABLE `dim_product` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dim_time`
--

DROP TABLE IF EXISTS `dim_time`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `dim_time` (
  `time_key` int NOT NULL,
  `hour_24` tinyint NOT NULL,
  `minute` tinyint NOT NULL,
  `time_bucket` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `is_rush_hour` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`time_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dim_time`
--

LOCK TABLES `dim_time` WRITE;
/*!40000 ALTER TABLE `dim_time` DISABLE KEYS */;
/*!40000 ALTER TABLE `dim_time` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `fact_inventory_spoilage`
--

DROP TABLE IF EXISTS `fact_inventory_spoilage`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `fact_inventory_spoilage` (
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
  KEY `fk_spoilage_store` (`store_key`),
  KEY `fk_spoilage_product` (`product_key`),
  KEY `idx_spoilage_composite` (`date_key`,`store_key`,`product_key`),
  CONSTRAINT `fk_spoilage_date` FOREIGN KEY (`date_key`) REFERENCES `dim_date` (`date_key`),
  CONSTRAINT `fk_spoilage_product` FOREIGN KEY (`product_key`) REFERENCES `dim_product` (`product_key`),
  CONSTRAINT `fk_spoilage_store` FOREIGN KEY (`store_key`) REFERENCES `dim_dark_store` (`store_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `fact_inventory_spoilage`
--

LOCK TABLES `fact_inventory_spoilage` WRITE;
/*!40000 ALTER TABLE `fact_inventory_spoilage` DISABLE KEYS */;
/*!40000 ALTER TABLE `fact_inventory_spoilage` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `fact_order_fulfillment`
--

DROP TABLE IF EXISTS `fact_order_fulfillment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `fact_order_fulfillment` (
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
  KEY `fk_fact_time` (`time_key`),
  KEY `fk_fact_store` (`store_key`),
  KEY `fk_fact_customer` (`customer_key`),
  KEY `fk_fact_courier` (`courier_key`),
  KEY `fk_fact_product` (`product_key`),
  KEY `idx_fact_composite` (`date_key`,`store_key`,`product_key`),
  CONSTRAINT `fk_fact_courier` FOREIGN KEY (`courier_key`) REFERENCES `dim_courier` (`courier_key`),
  CONSTRAINT `fk_fact_customer` FOREIGN KEY (`customer_key`) REFERENCES `dim_customer` (`customer_key`),
  CONSTRAINT `fk_fact_date` FOREIGN KEY (`date_key`) REFERENCES `dim_date` (`date_key`),
  CONSTRAINT `fk_fact_product` FOREIGN KEY (`product_key`) REFERENCES `dim_product` (`product_key`),
  CONSTRAINT `fk_fact_store` FOREIGN KEY (`store_key`) REFERENCES `dim_dark_store` (`store_key`),
  CONSTRAINT `fk_fact_time` FOREIGN KEY (`time_key`) REFERENCES `dim_time` (`time_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `fact_order_fulfillment`
--

LOCK TABLES `fact_order_fulfillment` WRITE;
/*!40000 ALTER TABLE `fact_order_fulfillment` DISABLE KEYS */;
/*!40000 ALTER TABLE `fact_order_fulfillment` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping routines for database 'grabmart_now_dwh'
--
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-10-14 13:11:17
