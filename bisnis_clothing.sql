-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: localhost
-- Generation Time: Dec 24, 2025 at 08:32 AM
-- Server version: 8.0.30
-- PHP Version: 8.1.10

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `bisnis_clothing`
--

-- --------------------------------------------------------

--
-- Table structure for table `alembic_version`
--

CREATE TABLE `alembic_version` (
  `version_num` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `alembic_version`
--

INSERT INTO `alembic_version` (`version_num`) VALUES
('45fcd63efd29');

-- --------------------------------------------------------

--
-- Table structure for table `cash_denominations`
--

CREATE TABLE `cash_denominations` (
  `id` int NOT NULL,
  `cash_drawer_id` int NOT NULL,
  `denomination` int NOT NULL,
  `quantity` int NOT NULL,
  `total` float NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `cash_drawers`
--

CREATE TABLE `cash_drawers` (
  `id` int NOT NULL,
  `drawer_number` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cashier_id` int NOT NULL,
  `opening_balance` float NOT NULL,
  `closing_balance` float DEFAULT NULL,
  `expected_cash` float DEFAULT NULL,
  `actual_cash` float DEFAULT NULL,
  `cash_in` float NOT NULL,
  `cash_out` float NOT NULL,
  `difference` float DEFAULT NULL,
  `status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `notes` text COLLATE utf8mb4_unicode_ci,
  `opened_at` datetime NOT NULL,
  `closed_at` datetime DEFAULT NULL,
  `reconciled_at` datetime DEFAULT NULL,
  `active_cashier_id` int GENERATED ALWAYS AS ((case when (`status` = _utf8mb4'open') then `cashier_id` else NULL end)) STORED,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `active_flag` tinyint GENERATED ALWAYS AS ((case when (`is_active` = 1) then 1 else NULL end)) STORED,
  `duration_minutes` int DEFAULT '0'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `cash_drawers`
--

INSERT INTO `cash_drawers` (`id`, `drawer_number`, `cashier_id`, `opening_balance`, `closing_balance`, `expected_cash`, `actual_cash`, `cash_in`, `cash_out`, `difference`, `status`, `notes`, `opened_at`, `closed_at`, `reconciled_at`, `is_active`, `duration_minutes`) VALUES
(39, 'SHIFT-2-20251223110519', 2, 100000, 0, 100000, 0, 0, 0, -100000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 11:05:19', '2025-12-23 11:06:38', NULL, 1, 1),
(40, 'SHIFT-2-20251223110810', 2, 100000, 0, 100000, 0, 0, 0, -100000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 11:08:10', '2025-12-23 11:33:22', NULL, 1, 25),
(41, 'SHIFT-2-20251223113713', 2, 100000, 0, 100000, 0, 0, 0, -100000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 11:37:13', '2025-12-23 11:37:21', NULL, 1, 0),
(42, 'SHIFT-2-20251223114431', 2, 100000, 0, 100000, 0, 0, 0, -100000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 11:44:31', '2025-12-23 11:44:43', NULL, 1, 0),
(43, 'SHIFT-2-20251223120752', 2, 100000, 0, 100000, 0, 0, 0, -100000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 12:07:53', '2025-12-23 12:32:35', NULL, 1, 24),
(44, '1', 2, 2000000, 0, 2000000, 0, 0, 0, -2000000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 13:38:02', '2025-12-23 13:46:53', NULL, 1, 8),
(45, 'SHIFT-2-20251223134703', 2, 100000, 0, 100000, 0, 0, 0, -100000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 13:47:03', '2025-12-23 13:47:24', NULL, 1, 0),
(46, 'SHIFT-2-20251223162716', 2, 100000, 0, 100000, 0, 0, 0, -100000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 16:27:17', '2025-12-23 16:27:50', NULL, 1, 0),
(47, 'SHIFT-2-20251223162757', 2, 100000, 1095000, 100000, 1095000, 0, 0, 995000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 16:27:57', '2025-12-23 16:41:48', NULL, 1, 13),
(48, 'SHIFT-2-20251223172322', 2, 100000, 399000, 399000, 399000, 299000, 0, 0, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 17:23:22', '2025-12-23 17:37:22', NULL, 1, 14),
(49, 'SHIFT-2-20251223182941', 2, 100000, 787000, 488000, 787000, 388000, 0, 299000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 18:29:42', '2025-12-23 18:38:21', NULL, 1, 8),
(50, 'SHIFT-2-20251223184241', 2, 100000, 1037000, 350000, 1037000, 250000, 0, 687000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 18:42:41', '2025-12-23 18:43:13', NULL, 1, 0),
(51, 'SHIFT-2-20251223184651', 2, 100000, 1287000, 350000, 1287000, 250000, 0, 937000, 'completed', 'Shift ditutup dari dashboard', '2025-12-23 18:46:51', '2025-12-23 18:47:16', NULL, 1, 0),
(52, 'SHIFT-2-20251224064834', 2, 100000, 1537000, 350000, 1537000, 250000, 0, 1187000, 'completed', 'Shift ditutup dari dashboard', '2025-12-24 06:48:35', '2025-12-24 08:31:29', NULL, 1, 102);

-- --------------------------------------------------------

--
-- Table structure for table `cash_drawer_logs`
--

CREATE TABLE `cash_drawer_logs` (
  `id` int NOT NULL,
  `cash_drawer_id` int NOT NULL,
  `transaction_type` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `amount` float NOT NULL,
  `description` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `user_id` int DEFAULT NULL,
  `created_at` datetime NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `cash_drawer_logs`
--

INSERT INTO `cash_drawer_logs` (`id`, `cash_drawer_id`, `transaction_type`, `amount`, `description`, `user_id`, `created_at`) VALUES
(49, 39, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 11:05:19'),
(50, 39, 'closing', 0, 'Shift closed. Expected: 100000.0, Actual: 0.0', 2, '2025-12-23 11:06:38'),
(51, 40, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 11:08:10'),
(52, 40, 'closing', 0, 'Shift closed. Expected: 100000.0, Actual: 0.0', 2, '2025-12-23 11:33:22'),
(53, 41, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 11:37:13'),
(54, 41, 'closing', 0, 'Shift closed. Expected: 100000.0, Actual: 0.0', 2, '2025-12-23 11:37:21'),
(55, 42, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 11:44:31'),
(56, 42, 'closing', 0, 'Shift closed. Expected: 100000.0, Actual: 0.0', 2, '2025-12-23 11:44:43'),
(57, 43, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 12:07:53'),
(58, 43, 'closing', 0, 'Shift closed. Expected: 100000.0, Actual: 0.0', 2, '2025-12-23 12:32:35'),
(59, 44, 'opening', 2000000, 'Opening balance', 1, '2025-12-23 13:38:02'),
(60, 44, 'closing', 0, 'Shift closed. Expected: 2000000.0, Actual: 0.0', 2, '2025-12-23 13:46:53'),
(61, 45, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 13:47:03'),
(62, 45, 'closing', 0, 'Shift closed. Expected: 100000.0, Actual: 0.0', 2, '2025-12-23 13:47:24'),
(63, 46, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 16:27:17'),
(64, 46, 'closing', 0, 'Shift closed. Expected: 100000.0, Actual: 0.0', 2, '2025-12-23 16:27:50'),
(65, 47, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 16:27:57'),
(66, 47, 'closing', 1095000, 'Shift closed. Expected: 100000.0, Actual: 1095000.0', 2, '2025-12-23 16:41:48'),
(67, 48, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 17:23:22'),
(68, 48, 'sale', 299000, 'Transaksi TRX202512240001', 2, '2025-12-23 17:37:03'),
(69, 48, 'closing', 399000, 'Shift closed. Expected: 399000.0, Actual: 399000.0', 2, '2025-12-23 17:37:22'),
(70, 49, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 18:29:42'),
(71, 49, 'sale', 299000, 'Transaksi TRX202512240002', 2, '2025-12-23 18:29:58'),
(72, 49, 'sale', 89000, 'Transaksi TRX202512240003', 2, '2025-12-23 18:38:02'),
(73, 49, 'closing', 787000, 'Shift closed. Expected: 488000.0, Actual: 787000.0', 2, '2025-12-23 18:38:21'),
(74, 50, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 18:42:41'),
(75, 50, 'sale', 250000, 'Transaksi TRX202512240004', 2, '2025-12-23 18:42:52'),
(76, 50, 'closing', 1037000, 'Shift closed. Expected: 350000.0, Actual: 1037000.0', 2, '2025-12-23 18:43:13'),
(77, 51, 'opening', 100000, 'Buka shift baru', 2, '2025-12-23 18:46:51'),
(78, 51, 'sale', 250000, 'Transaksi TRX202512240005', 2, '2025-12-23 18:47:03'),
(79, 51, 'closing', 1287000, 'Shift closed. Expected: 350000.0, Actual: 1287000.0', 2, '2025-12-23 18:47:16'),
(80, 52, 'opening', 100000, 'Buka shift baru', 2, '2025-12-24 06:48:35'),
(81, 52, 'sale', 250000, 'Transaksi TRX202512240006', 2, '2025-12-24 07:30:18'),
(82, 52, 'closing', 1537000, 'Shift closed. Expected: 350000.0, Actual: 1537000.0', 2, '2025-12-24 08:31:29');

-- --------------------------------------------------------

--
-- Table structure for table `categories`
--

CREATE TABLE `categories` (
  `id` int NOT NULL,
  `name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` text COLLATE utf8mb4_unicode_ci,
  `created_at` datetime NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `categories`
--

INSERT INTO `categories` (`id`, `name`, `description`, `created_at`) VALUES
(6, 'Jaket', 'Jaket dan Outerwear', '2025-12-17 14:16:33'),
(7, 'T-Shirt', 'Kaos dan T-Shirt', '2025-12-17 14:16:33'),
(8, 'Jeans', 'Celana Jeans', '2025-12-17 14:16:33'),
(9, 'Dress', 'Gaun dan Dress', '2025-12-17 14:16:33'),
(10, 'Accessories', 'Aksesoris Fashion', '2025-12-17 14:16:33'),
(11, 'Kemeja', 'Flane;', '2025-12-21 03:27:36'),
(12, 'Sweater', '', '2025-12-22 15:31:42');

-- --------------------------------------------------------

--
-- Table structure for table `products`
--

CREATE TABLE `products` (
  `id` int NOT NULL,
  `name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `price` float NOT NULL,
  `stock` int NOT NULL DEFAULT '0',
  `category` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime NOT NULL,
  `sku` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `description` text COLLATE utf8mb4_unicode_ci,
  `category_id` int DEFAULT NULL,
  `brand` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `status` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT 'active',
  `tax_rate` float DEFAULT '0',
  `requires_prescription` tinyint(1) DEFAULT '0',
  `has_expiry_date` tinyint(1) DEFAULT '0',
  `track_inventory` tinyint(1) DEFAULT '1',
  `main_stock` int DEFAULT NULL,
  `low_stock_alert` int DEFAULT '10',
  `track_cogs` tinyint(1) DEFAULT '0',
  `image` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_by` int DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `products`
--

INSERT INTO `products` (`id`, `name`, `price`, `stock`, `category`, `created_at`, `sku`, `description`, `category_id`, `brand`, `status`, `tax_rate`, `requires_prescription`, `has_expiry_date`, `track_inventory`, `main_stock`, `low_stock_alert`, `track_cogs`, `image`, `created_by`, `updated_at`) VALUES
(2, 'Dress Casual', 299000, 28, 'Wanita', '2025-12-17 13:39:55', NULL, '', 9, NULL, 'active', 0, 0, 0, 1, NULL, 10, 0, NULL, NULL, '2025-12-23 11:29:58'),
(3, 'Kaos Polos', 89000, 95, 'Unisex', '2025-12-17 13:39:55', NULL, NULL, NULL, NULL, 'active', 0, 0, 0, 1, NULL, 10, 0, NULL, NULL, '2025-12-23 11:38:02'),
(4, 'Celana Jeans', 250000, 40, 'Pria', '2025-12-17 13:39:55', NULL, NULL, NULL, NULL, 'active', 0, 0, 0, 1, NULL, 10, 0, NULL, NULL, '2025-12-24 00:30:18'),
(5, 'Blazer Formal', 450000, 26, 'Wanita', '2025-12-17 13:39:55', NULL, NULL, NULL, NULL, 'active', 0, 0, 0, 1, NULL, 10, 0, NULL, NULL, '2025-12-22 09:48:24'),
(8, 'kaos', 0, 0, NULL, '2025-12-21 14:58:06', NULL, '', 7, NULL, 'active', 0, 0, 0, 1, NULL, 10, 0, NULL, 1, '2025-12-22 13:47:18'),
(9, 'Hodie', 0, 1, NULL, '2025-12-22 15:35:39', NULL, '', 12, NULL, 'active', 0, 0, 0, 1, NULL, 10, 0, NULL, 1, '2025-12-23 09:16:16'),
(10, 'kaos', 0, 0, NULL, '2025-12-22 15:37:33', NULL, '', 7, NULL, 'active', 0, 0, 0, 1, NULL, 10, 0, NULL, 1, '2025-12-22 08:37:33'),
(11, 'fitted Tee', 50000, 3, NULL, '2025-12-23 08:04:26', NULL, '', 7, '', 'active', 0, 0, 0, 1, NULL, 10, 0, NULL, 1, '2025-12-23 21:45:36'),
(12, 'Polo', 0, 0, NULL, '2025-12-24 04:52:28', NULL, '', 7, NULL, 'active', 0, 0, 0, 1, NULL, 10, 0, NULL, 1, '2025-12-23 21:52:28');

-- --------------------------------------------------------

--
-- Table structure for table `product_variants`
--

CREATE TABLE `product_variants` (
  `id` int NOT NULL,
  `product_id` int NOT NULL,
  `name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `price` float NOT NULL,
  `sku` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `barcode` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `stock` int DEFAULT NULL,
  `alert_at` int DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `weight` int DEFAULT NULL,
  `dimensions` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `product_variants`
--

INSERT INTO `product_variants` (`id`, `product_id`, `name`, `price`, `sku`, `barcode`, `stock`, `alert_at`, `created_at`, `weight`, `dimensions`, `updated_at`) VALUES
(1, 2, 'L', 75000, 'Dress-L', NULL, 3, 5, '2025-12-21 09:31:27', NULL, NULL, '2025-12-22 21:57:31'),
(2, 8, 'XL', 45000, 'KAOS-XL-YQKZ', NULL, NULL, 5, '2025-12-21 14:58:06', NULL, NULL, '2025-12-21 07:58:06'),
(3, 9, 'xl', 60000, 'HODIE-XL-WKAL', NULL, 1, 5, '2025-12-22 15:35:39', NULL, NULL, '2025-12-23 09:16:16'),
(4, 9, 'L', 55000, 'HODIE-L-M0T1', NULL, NULL, 5, '2025-12-22 15:35:39', NULL, NULL, '2025-12-22 08:35:39'),
(5, 9, 'M', 50000, 'HODIE-M-XXIP', NULL, NULL, 5, '2025-12-22 15:35:39', NULL, NULL, '2025-12-22 08:35:39'),
(6, 10, 'fit to l', 30000, 'KAOS-FIT-TO-L-27FC', NULL, NULL, 5, '2025-12-22 15:37:33', NULL, NULL, '2025-12-22 08:37:33'),
(7, 11, 'XL', 50000, 'FITTED-TEE-XL-AR6X', NULL, 4, 5, '2025-12-23 08:04:26', NULL, NULL, '2025-12-23 21:45:36'),
(8, 11, 'L', 50000, 'FITTED-TEE-L-UV50', NULL, 0, 5, '2025-12-23 08:04:26', NULL, NULL, '2025-12-23 01:09:33'),
(9, 12, 'XL', 100000, 'POLO-XL-1F6V', NULL, NULL, 5, '2025-12-24 04:52:28', NULL, NULL, '2025-12-23 21:52:28'),
(10, 12, 'M', 50000, 'POLO-M-4A24', NULL, NULL, 5, '2025-12-24 04:52:28', NULL, NULL, '2025-12-23 21:52:28');

-- --------------------------------------------------------

--
-- Table structure for table `purchase_orders`
--

CREATE TABLE `purchase_orders` (
  `id` int NOT NULL,
  `po_number` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `outlet` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `supplier` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `total_amount` float NOT NULL,
  `note` text COLLATE utf8mb4_unicode_ci,
  `created_by` int NOT NULL,
  `created_at` datetime NOT NULL,
  `expected_delivery` date DEFAULT NULL,
  `fulfilled_at` datetime DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `purchase_orders`
--

INSERT INTO `purchase_orders` (`id`, `po_number`, `outlet`, `supplier`, `status`, `total_amount`, `note`, `created_by`, `created_at`, `expected_delivery`, `fulfilled_at`) VALUES
(2, 'PO-20251221-221850', 'Outlet 1', 'RIZAL J', 'pending', 275000, '', 1, '2025-12-21 15:18:50', NULL, NULL),
(3, 'PO-20251222-233432', 'Outlet 1', 'RIZAL J', 'fulfilled', 592900, '', 1, '2025-12-22 16:34:32', NULL, '2025-12-23 08:15:39'),
(4, 'PO-20251222-234907', 'Outlet 1', 'RIZAL J', 'fulfilled', 1375000, '', 1, '2025-12-22 16:49:08', NULL, '2025-12-22 16:50:02'),
(5, 'PO-20251223-115723', 'Outlet 1', 'RIZAL J', 'fulfilled', 986700, '', 1, '2025-12-23 04:57:23', NULL, '2025-12-23 04:57:54'),
(6, 'PO-20251223-151101', 'Outlet 1', 'RIZAL J', 'fulfilled', 165000, '', 1, '2025-12-23 08:11:02', NULL, NULL),
(7, 'PO-20251223-151922', 'Outlet 1', 'RIZAL J', 'fulfilled', 55000, '', 1, '2025-12-23 08:19:23', NULL, '2025-12-23 08:19:34'),
(12, 'PO-20251223-95D9767F', 'Main Outlet', 'RIZAL J', 'approved', 60000, '', 1, '2025-12-23 16:15:21', NULL, '2025-12-23 16:16:16'),
(13, 'PO-20251223-5F10347D', 'Main Outlet', 'RIZAL J', 'pending', 55000, '', 1, '2025-12-23 16:19:45', NULL, NULL),
(14, 'PO-20251224-D35BA01D', 'Main Outlet', 'RIZAL J', 'fulfilled', 150000, '', 1, '2025-12-24 04:45:24', NULL, '2025-12-24 04:45:43');

-- --------------------------------------------------------

--
-- Table structure for table `purchase_order_items`
--

CREATE TABLE `purchase_order_items` (
  `id` int NOT NULL,
  `purchase_order_id` int NOT NULL,
  `product_id` int NOT NULL,
  `quantity` int NOT NULL,
  `unit_price` float NOT NULL,
  `total_price` float NOT NULL,
  `received_quantity` int NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `purchase_order_items`
--

INSERT INTO `purchase_order_items` (`id`, `purchase_order_id`, `product_id`, `quantity`, `unit_price`, `total_price`, `received_quantity`) VALUES
(1, 2, 4, 1, 0, 0, 0),
(2, 3, 5, 1, 0, 0, 0),
(3, 3, 3, 1, 0, 0, 0),
(4, 4, 4, 5, 0, 0, 0),
(5, 5, 2, 3, 75000, 225000, 0),
(6, 6, 11, 3, 50000, 150000, 0),
(7, 7, 11, 1, 50000, 50000, 0),
(8, 12, 9, 1, 60000, 60000, 0),
(9, 13, 9, 1, 55000, 55000, 0),
(10, 14, 11, 3, 50000, 150000, 0);

-- --------------------------------------------------------

--
-- Table structure for table `stock_logs`
--

CREATE TABLE `stock_logs` (
  `id` int NOT NULL,
  `product_id` int NOT NULL,
  `product_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `amount` int NOT NULL,
  `reason` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `previous_stock` int NOT NULL,
  `new_stock` int NOT NULL,
  `note` text COLLATE utf8mb4_unicode_ci,
  `created_by` int DEFAULT NULL,
  `created_at` datetime NOT NULL,
  `variant_id` int DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `stock_logs`
--

INSERT INTO `stock_logs` (`id`, `product_id`, `product_name`, `type`, `amount`, `reason`, `previous_stock`, `new_stock`, `note`, `created_by`, `created_at`, `variant_id`) VALUES
(1, 2, 'Dress Casual', 'reduce', 1, 'sale', 30, 29, 'Penjualan transaksi TRX20251220150734', 2, '2025-12-20 08:07:34', NULL),
(2, 2, 'Dress Casual', 'reduce', 1, 'sale', 28, 27, 'Penjualan TRX202512220007', 2, '2025-12-22 13:46:45', NULL),
(3, 5, 'Blazer Formal', 'add', 1, 'purchase_order_approval', 25, 26, 'PO: PO-20251222-233432', 1, '2025-12-22 16:48:24', NULL),
(4, 3, 'Kaos Polos', 'add', 1, 'purchase_order_approval', 100, 101, 'PO: PO-20251222-233432', 1, '2025-12-22 16:48:24', NULL),
(5, 4, 'Celana Jeans', 'add', 5, 'purchase_order_approval', 40, 45, 'PO: PO-20251222-234907', 1, '2025-12-22 16:49:13', NULL),
(6, 2, 'Dress Casual', 'add', 3, 'purchase_order_approval', 27, 30, 'PO: PO-20251223-115723', 1, '2025-12-23 04:57:31', NULL),
(7, 11, 'fitted Tee', 'add', 1, 'purchase_order_approval', 0, 1, 'PO: PO-20251223-151922', 1, '2025-12-23 08:19:29', NULL),
(8, 11, 'fitted Tee', 'reduce', 1, 'sale', 1, 0, 'Penjualan TRX202512230001', 2, '2025-12-23 08:22:10', NULL),
(9, 4, 'Celana Jeans', 'reduce', 1, 'sale', 45, 44, 'Penjualan TRX202512230002', 2, '2025-12-23 08:23:54', NULL),
(10, 4, 'Celana Jeans', 'reduce', 1, 'sale', 44, 43, 'Penjualan TRX202512230003', 2, '2025-12-23 08:24:35', NULL),
(11, 3, 'Kaos Polos', 'reduce', 1, 'sale', 101, 100, 'Penjualan TRX202512230004', 2, '2025-12-23 08:32:43', NULL),
(12, 3, 'Kaos Polos', 'reduce', 1, 'sale', 100, 99, 'Penjualan TRX202512230005', 2, '2025-12-23 08:37:31', NULL),
(13, 3, 'Kaos Polos', 'reduce', 1, 'sale', 99, 98, 'Penjualan TRX202512230006', 2, '2025-12-23 08:39:34', NULL),
(14, 3, 'Kaos Polos', 'reduce', 1, 'sale', 98, 97, 'Penjualan TRX202512230007', 2, '2025-12-23 08:40:05', NULL),
(15, 3, 'Kaos Polos', 'reduce', 1, 'sale', 97, 96, 'Penjualan TRX202512230008', 2, '2025-12-23 10:09:05', NULL),
(16, 9, 'Hodie', 'add', 1, 'purchase_order_approval', 0, 1, 'PO: PO-20251223-95D9767F', 1, '2025-12-23 16:16:16', NULL),
(17, 2, 'Dress Casual', 'reduce', 1, 'sale', 30, 29, 'Penjualan TRX202512240001', 2, '2025-12-23 17:37:03', NULL),
(18, 2, 'Dress Casual', 'reduce', 1, 'sale', 29, 28, 'Penjualan TRX202512240002', 2, '2025-12-23 18:29:58', NULL),
(19, 3, 'Kaos Polos', 'reduce', 1, 'sale', 96, 95, 'Penjualan TRX202512240003', 2, '2025-12-23 18:38:02', NULL),
(20, 4, 'Celana Jeans', 'reduce', 1, 'sale', 43, 42, 'Penjualan TRX202512240004', 2, '2025-12-23 18:42:52', NULL),
(21, 4, 'Celana Jeans', 'reduce', 1, 'sale', 42, 41, 'Penjualan TRX202512240005', 2, '2025-12-23 18:47:03', NULL),
(22, 11, 'fitted Tee', 'add', 3, 'purchase_order_approval', 0, 3, 'PO: PO-20251224-D35BA01D', 1, '2025-12-24 04:45:36', NULL),
(23, 4, 'Celana Jeans', 'reduce', 1, 'sale', 41, 40, 'Penjualan TRX202512240006', 2, '2025-12-24 07:30:18', NULL);

-- --------------------------------------------------------

--
-- Table structure for table `suppliers`
--

CREATE TABLE `suppliers` (
  `id` int NOT NULL,
  `name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `phone` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `email` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `address` text COLLATE utf8mb4_unicode_ci,
  `status` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `suppliers`
--

INSERT INTO `suppliers` (`id`, `name`, `phone`, `email`, `address`, `status`, `created_at`) VALUES
(1, 'RIZAL J', '8970876', 'rizal.j@moka.com', 'jl. golf', 'Active', '2025-12-19 13:58:48');

-- --------------------------------------------------------

--
-- Table structure for table `transactions`
--

CREATE TABLE `transactions` (
  `id` int NOT NULL,
  `transaction_code` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cashier_id` int NOT NULL,
  `subtotal` float NOT NULL,
  `discount` float NOT NULL,
  `total_amount` float NOT NULL,
  `amount_paid` float NOT NULL,
  `change_amount` float NOT NULL,
  `payment_method` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `transactions`
--

INSERT INTO `transactions` (`id`, `transaction_code`, `cashier_id`, `subtotal`, `discount`, `total_amount`, `amount_paid`, `change_amount`, `payment_method`, `status`, `created_at`) VALUES
(1, 'TRX20251220150734', 2, 299000, 0, 299000, 299000, 0, 'cash', 'completed', '2025-12-20 08:07:34'),
(3, 'TRX202512220001', 2, 89000, 0, 89000, 100000, 11000, 'cash', 'completed', '2025-12-22 11:43:39'),
(4, 'TRX202512220002', 2, 299000, 0, 299000, 300000, 1000, 'cash', 'completed', '2025-12-22 11:46:10'),
(5, 'TRX202512220003', 2, 450000, 0, 450000, 500000, 50000, 'cash', 'completed', '2025-12-22 12:27:19'),
(6, 'TRX202512220004', 2, 299000, 0, 299000, 300000, 1000, 'cash', 'completed', '2025-12-22 12:52:29'),
(7, 'TRX202512220005', 2, 299000, 0, 299000, 300000, 1000, 'cash', 'completed', '2025-12-22 13:21:06'),
(8, 'TRX202512220006', 2, 299000, 0, 299000, 300000, 1000, 'cash', 'completed', '2025-12-22 13:31:43'),
(12, 'TRX202512220007', 2, 299000, 0, 299000, 300000, 1000, 'cash', 'completed', '2025-12-22 13:46:45'),
(13, 'TRX202512230001', 2, 50000, 0, 50000, 100000, 50000, 'cash', 'completed', '2025-12-23 08:22:10'),
(14, 'TRX202512230002', 2, 250000, 0, 250000, 250000, 0, 'cash', 'completed', '2025-12-23 08:23:54'),
(15, 'TRX202512230003', 2, 250000, 0, 250000, 250000, 0, 'cash', 'completed', '2025-12-23 08:24:35'),
(16, 'TRX202512230004', 2, 89000, 0, 89000, 100000, 11000, 'cash', 'completed', '2025-12-23 08:32:43'),
(17, 'TRX202512230005', 2, 89000, 0, 89000, 100000, 11000, 'cash', 'completed', '2025-12-23 08:37:31'),
(18, 'TRX202512230006', 2, 89000, 0, 89000, 100000, 11000, 'cash', 'completed', '2025-12-23 08:39:34'),
(19, 'TRX202512230007', 2, 89000, 0, 89000, 100000, 11000, 'cash', 'completed', '2025-12-23 08:40:05'),
(20, 'TRX202512230008', 2, 89000, 0, 89000, 100000, 11000, 'cash', 'completed', '2025-12-23 10:09:05'),
(21, 'TRX202512240001', 2, 299000, 0, 299000, 300000, 1000, 'cash', 'completed', '2025-12-23 17:37:02'),
(22, 'TRX202512240002', 2, 299000, 0, 299000, 300000, 1000, 'cash', 'completed', '2025-12-23 18:29:58'),
(23, 'TRX202512240003', 2, 89000, 0, 89000, 100000, 11000, 'cash', 'completed', '2025-12-23 18:38:02'),
(24, 'TRX202512240004', 2, 250000, 0, 250000, 300000, 50000, 'cash', 'completed', '2025-12-23 18:42:52'),
(25, 'TRX202512240005', 2, 250000, 0, 250000, 300000, 50000, 'cash', 'completed', '2025-12-23 18:47:03'),
(26, 'TRX202512240006', 2, 250000, 0, 250000, 250000, 0, 'cash', 'completed', '2025-12-24 07:30:18');

-- --------------------------------------------------------

--
-- Table structure for table `transaction_items`
--

CREATE TABLE `transaction_items` (
  `id` int NOT NULL,
  `transaction_id` int NOT NULL,
  `product_id` int NOT NULL,
  `product_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `quantity` int NOT NULL,
  `price` float NOT NULL,
  `subtotal` float NOT NULL,
  `variant_id` int DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `transaction_items`
--

INSERT INTO `transaction_items` (`id`, `transaction_id`, `product_id`, `product_name`, `quantity`, `price`, `subtotal`, `variant_id`) VALUES
(1, 1, 2, 'Dress Casual', 1, 299000, 299000, NULL),
(2, 3, 3, 'Kaos Polos', 1, 89000, 89000, NULL),
(3, 4, 2, 'Dress Casual', 1, 299000, 299000, NULL),
(4, 5, 5, 'Blazer Formal', 1, 450000, 450000, NULL),
(5, 6, 2, 'Dress Casual', 1, 299000, 299000, NULL),
(6, 7, 2, 'Dress Casual', 1, 299000, 299000, NULL),
(7, 8, 2, 'Dress Casual', 1, 299000, 299000, NULL),
(8, 12, 2, 'Dress Casual', 1, 299000, 299000, NULL),
(9, 13, 11, 'fitted Tee', 1, 50000, 50000, NULL),
(10, 14, 4, 'Celana Jeans', 1, 250000, 250000, NULL),
(11, 15, 4, 'Celana Jeans', 1, 250000, 250000, NULL),
(12, 16, 3, 'Kaos Polos', 1, 89000, 89000, NULL),
(13, 17, 3, 'Kaos Polos', 1, 89000, 89000, NULL),
(14, 18, 3, 'Kaos Polos', 1, 89000, 89000, NULL),
(15, 19, 3, 'Kaos Polos', 1, 89000, 89000, NULL),
(16, 20, 3, 'Kaos Polos', 1, 89000, 89000, NULL),
(17, 21, 2, 'Dress Casual', 1, 299000, 299000, NULL),
(18, 22, 2, 'Dress Casual', 1, 299000, 299000, NULL),
(19, 23, 3, 'Kaos Polos', 1, 89000, 89000, NULL),
(20, 24, 4, 'Celana Jeans', 1, 250000, 250000, NULL),
(21, 25, 4, 'Celana Jeans', 1, 250000, 250000, NULL),
(22, 26, 4, 'Celana Jeans', 1, 250000, 250000, NULL);

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE `users` (
  `id` int NOT NULL,
  `username` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `users`
--

INSERT INTO `users` (`id`, `username`, `email`, `password_hash`, `role`, `created_at`) VALUES
(1, 'admin', 'admin@bisnisclothing.com', '$2b$12$jYx.HWClSI7L7YDYxPXRUOGTIezApxVbKBDR67SqceRsNbuLevc2.', 'admin', '2025-12-17 13:39:55'),
(2, 'kasir', 'kasir@bisnisclothing.com', '$2b$12$Vq3q0u70H/IrMslxPhZcr.gtsaBcmHP856.GB4YMe9EoEK2/8LITC', 'cashier', '2025-12-17 13:39:55');

--
-- Indexes for dumped tables
--

--
-- Indexes for table `alembic_version`
--
ALTER TABLE `alembic_version`
  ADD PRIMARY KEY (`version_num`);

--
-- Indexes for table `cash_denominations`
--
ALTER TABLE `cash_denominations`
  ADD PRIMARY KEY (`id`),
  ADD KEY `cash_drawer_id` (`cash_drawer_id`);

--
-- Indexes for table `cash_drawers`
--
ALTER TABLE `cash_drawers`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_cash_drawers_cashier_id` (`cashier_id`);

--
-- Indexes for table `cash_drawer_logs`
--
ALTER TABLE `cash_drawer_logs`
  ADD PRIMARY KEY (`id`),
  ADD KEY `cash_drawer_id` (`cash_drawer_id`),
  ADD KEY `user_id` (`user_id`);

--
-- Indexes for table `categories`
--
ALTER TABLE `categories`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `name` (`name`);

--
-- Indexes for table `products`
--
ALTER TABLE `products`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `sku` (`sku`),
  ADD KEY `ix_products_name` (`name`);

--
-- Indexes for table `product_variants`
--
ALTER TABLE `product_variants`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `sku` (`sku`),
  ADD KEY `product_id` (`product_id`);

--
-- Indexes for table `purchase_orders`
--
ALTER TABLE `purchase_orders`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `ix_purchase_orders_po_number` (`po_number`),
  ADD KEY `created_by` (`created_by`);

--
-- Indexes for table `purchase_order_items`
--
ALTER TABLE `purchase_order_items`
  ADD PRIMARY KEY (`id`),
  ADD KEY `ix_purchase_order_items_product_id` (`product_id`),
  ADD KEY `ix_purchase_order_items_purchase_order_id` (`purchase_order_id`);

--
-- Indexes for table `stock_logs`
--
ALTER TABLE `stock_logs`
  ADD PRIMARY KEY (`id`),
  ADD KEY `product_id` (`product_id`),
  ADD KEY `created_by` (`created_by`),
  ADD KEY `fk_stock_logs_variant` (`variant_id`);

--
-- Indexes for table `suppliers`
--
ALTER TABLE `suppliers`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `transactions`
--
ALTER TABLE `transactions`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `ix_transactions_transaction_code` (`transaction_code`),
  ADD KEY `cashier_id` (`cashier_id`);

--
-- Indexes for table `transaction_items`
--
ALTER TABLE `transaction_items`
  ADD PRIMARY KEY (`id`),
  ADD KEY `transaction_id` (`transaction_id`),
  ADD KEY `product_id` (`product_id`),
  ADD KEY `variant_id` (`variant_id`);

--
-- Indexes for table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `ix_users_username` (`username`),
  ADD UNIQUE KEY `ix_users_email` (`email`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `cash_denominations`
--
ALTER TABLE `cash_denominations`
  MODIFY `id` int NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `cash_drawers`
--
ALTER TABLE `cash_drawers`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=53;

--
-- AUTO_INCREMENT for table `cash_drawer_logs`
--
ALTER TABLE `cash_drawer_logs`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=83;

--
-- AUTO_INCREMENT for table `categories`
--
ALTER TABLE `categories`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=13;

--
-- AUTO_INCREMENT for table `products`
--
ALTER TABLE `products`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=13;

--
-- AUTO_INCREMENT for table `product_variants`
--
ALTER TABLE `product_variants`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=11;

--
-- AUTO_INCREMENT for table `purchase_orders`
--
ALTER TABLE `purchase_orders`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=15;

--
-- AUTO_INCREMENT for table `purchase_order_items`
--
ALTER TABLE `purchase_order_items`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=11;

--
-- AUTO_INCREMENT for table `stock_logs`
--
ALTER TABLE `stock_logs`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=24;

--
-- AUTO_INCREMENT for table `suppliers`
--
ALTER TABLE `suppliers`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `transactions`
--
ALTER TABLE `transactions`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=27;

--
-- AUTO_INCREMENT for table `transaction_items`
--
ALTER TABLE `transaction_items`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=23;

--
-- AUTO_INCREMENT for table `users`
--
ALTER TABLE `users`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `cash_denominations`
--
ALTER TABLE `cash_denominations`
  ADD CONSTRAINT `cash_denominations_ibfk_1` FOREIGN KEY (`cash_drawer_id`) REFERENCES `cash_drawers` (`id`);

--
-- Constraints for table `cash_drawer_logs`
--
ALTER TABLE `cash_drawer_logs`
  ADD CONSTRAINT `cash_drawer_logs_ibfk_2` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`);

--
-- Constraints for table `product_variants`
--
ALTER TABLE `product_variants`
  ADD CONSTRAINT `product_variants_ibfk_1` FOREIGN KEY (`product_id`) REFERENCES `products` (`id`);

--
-- Constraints for table `purchase_orders`
--
ALTER TABLE `purchase_orders`
  ADD CONSTRAINT `purchase_orders_ibfk_1` FOREIGN KEY (`created_by`) REFERENCES `users` (`id`);

--
-- Constraints for table `purchase_order_items`
--
ALTER TABLE `purchase_order_items`
  ADD CONSTRAINT `purchase_order_items_ibfk_1` FOREIGN KEY (`purchase_order_id`) REFERENCES `purchase_orders` (`id`),
  ADD CONSTRAINT `purchase_order_items_ibfk_2` FOREIGN KEY (`product_id`) REFERENCES `products` (`id`);

--
-- Constraints for table `stock_logs`
--
ALTER TABLE `stock_logs`
  ADD CONSTRAINT `fk_stock_logs_variant` FOREIGN KEY (`variant_id`) REFERENCES `product_variants` (`id`),
  ADD CONSTRAINT `stock_logs_ibfk_1` FOREIGN KEY (`product_id`) REFERENCES `products` (`id`),
  ADD CONSTRAINT `stock_logs_ibfk_2` FOREIGN KEY (`created_by`) REFERENCES `users` (`id`);

--
-- Constraints for table `transactions`
--
ALTER TABLE `transactions`
  ADD CONSTRAINT `transactions_ibfk_1` FOREIGN KEY (`cashier_id`) REFERENCES `users` (`id`);

--
-- Constraints for table `transaction_items`
--
ALTER TABLE `transaction_items`
  ADD CONSTRAINT `transaction_items_ibfk_1` FOREIGN KEY (`transaction_id`) REFERENCES `transactions` (`id`),
  ADD CONSTRAINT `transaction_items_ibfk_2` FOREIGN KEY (`product_id`) REFERENCES `products` (`id`),
  ADD CONSTRAINT `transaction_items_ibfk_3` FOREIGN KEY (`variant_id`) REFERENCES `product_variants` (`id`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
