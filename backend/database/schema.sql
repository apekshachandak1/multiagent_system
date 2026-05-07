-- ============================================================
-- Multi-Agent RAG System - Database Schema + Seed Data
-- ============================================================

-- Drop tables if they exist (clean slate)
DROP TABLE IF EXISTS sales CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS employees CASCADE;
DROP TABLE IF EXISTS customers CASCADE;

-- ============================================================
-- TABLE 1: customers
-- ============================================================
CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    email       VARCHAR(150) UNIQUE NOT NULL,
    city        VARCHAR(100),
    country     VARCHAR(100) DEFAULT 'India',
    created_at  DATE NOT NULL
);

-- ============================================================
-- TABLE 2: employees
-- ============================================================
CREATE TABLE employees (
    employee_id   SERIAL PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    department    VARCHAR(100),
    role          VARCHAR(100),
    salary        NUMERIC(10,2),
    hire_date     DATE NOT NULL
);

-- ============================================================
-- TABLE 3: products
-- ============================================================
CREATE TABLE products (
    product_id   SERIAL PRIMARY KEY,
    name         VARCHAR(150) NOT NULL,
    category     VARCHAR(100),
    price        NUMERIC(10,2),
    stock        INTEGER DEFAULT 0
);

-- ============================================================
-- TABLE 4: orders
-- ============================================================
CREATE TABLE orders (
    order_id      SERIAL PRIMARY KEY,
    customer_id   INTEGER REFERENCES customers(customer_id),
    employee_id   INTEGER REFERENCES employees(employee_id),
    order_date    DATE NOT NULL,
    status        VARCHAR(50) DEFAULT 'pending'  -- pending, completed, cancelled
);

-- ============================================================
-- TABLE 5: sales
-- ============================================================
CREATE TABLE sales (
    sale_id     SERIAL PRIMARY KEY,
    order_id    INTEGER REFERENCES orders(order_id),
    product_id  INTEGER REFERENCES products(product_id),
    quantity    INTEGER NOT NULL,
    unit_price  NUMERIC(10,2) NOT NULL,
    total_price NUMERIC(10,2) GENERATED ALWAYS AS (quantity * unit_price) STORED,
    sale_date   DATE NOT NULL
);

-- ============================================================
-- SEED DATA: customers (50 rows)
-- ============================================================
INSERT INTO customers (name, email, city, country, created_at) VALUES
('Alice Johnson','alice.johnson@email.com','Mumbai','India','2022-01-15'),
('Bob Smith','bob.smith@email.com','Delhi','India','2022-02-20'),
('Carol White','carol.white@email.com','Bangalore','India','2022-03-10'),
('David Brown','david.brown@email.com','Chennai','India','2022-04-05'),
('Eva Davis','eva.davis@email.com','Hyderabad','India','2022-05-18'),
('Frank Miller','frank.miller@email.com','Pune','India','2022-06-22'),
('Grace Wilson','grace.wilson@email.com','Kolkata','India','2022-07-30'),
('Henry Moore','henry.moore@email.com','Ahmedabad','India','2022-08-14'),
('Iris Taylor','iris.taylor@email.com','Jaipur','India','2022-09-25'),
('Jack Anderson','jack.anderson@email.com','Surat','India','2022-10-12'),
('Karen Thomas','karen.thomas@email.com','Lucknow','India','2022-11-08'),
('Leo Jackson','leo.jackson@email.com','Kanpur','India','2022-12-19'),
('Mia Harris','mia.harris@email.com','Nagpur','India','2023-01-07'),
('Noah Martin','noah.martin@email.com','Indore','India','2023-02-14'),
('Olivia Garcia','olivia.garcia@email.com','Thane','India','2023-03-21'),
('Paul Martinez','paul.martinez@email.com','Bhopal','India','2023-04-03'),
('Quinn Robinson','quinn.robinson@email.com','Visakhapatnam','India','2023-05-17'),
('Rachel Clark','rachel.clark@email.com','Pimpri','India','2023-06-29'),
('Sam Rodriguez','sam.rodriguez@email.com','Patna','India','2023-07-11'),
('Tina Lewis','tina.lewis@email.com','Vadodara','India','2023-08-23'),
('Uma Lee','uma.lee@email.com','Ghaziabad','India','2023-09-04'),
('Victor Walker','victor.walker@email.com','Ludhiana','India','2023-10-16'),
('Wendy Hall','wendy.hall@email.com','Agra','India','2023-11-28'),
('Xander Allen','xander.allen@email.com','Nashik','India','2023-12-09'),
('Yara Young','yara.young@email.com','Faridabad','India','2024-01-20'),
('Zane Hernandez','zane.hernandez@email.com','Meerut','India','2024-02-01'),
('Amy King','amy.king@email.com','Rajkot','India','2024-02-15'),
('Brian Wright','brian.wright@email.com','Varanasi','India','2024-03-03'),
('Cathy Lopez','cathy.lopez@email.com','Srinagar','India','2024-03-18'),
('Derek Hill','derek.hill@email.com','Aurangabad','India','2024-04-07'),
('Elena Scott','elena.scott@email.com','Dhanbad','India','2024-04-22'),
('Felix Green','felix.green@email.com','Amritsar','India','2024-05-09'),
('Gina Adams','gina.adams@email.com','Allahabad','India','2024-05-24'),
('Hank Baker','hank.baker@email.com','Ranchi','India','2024-06-10'),
('Isla Gonzalez','isla.gonzalez@email.com','Coimbatore','India','2024-06-25'),
('James Nelson','james.nelson@email.com','Vijayawada','India','2024-07-12'),
('Kelly Carter','kelly.carter@email.com','Jodhpur','India','2024-07-27'),
('Liam Mitchell','liam.mitchell@email.com','Madurai','India','2024-08-14'),
('Maya Perez','maya.perez@email.com','Raipur','India','2024-08-29'),
('Nate Roberts','nate.roberts@email.com','Kochi','India','2024-09-15'),
('Ora Turner','ora.turner@email.com','Chandigarh','India','2024-10-02'),
('Pete Phillips','pete.phillips@email.com','Guwahati','India','2024-10-17'),
('Rita Campbell','rita.campbell@email.com','Solapur','India','2024-11-03'),
('Steve Parker','steve.parker@email.com','Hubli','India','2024-11-18'),
('Tara Evans','tara.evans@email.com','Mysuru','India','2024-12-05'),
('Uday Edwards','uday.edwards@email.com','Tiruchirappalli','India','2024-12-20'),
('Vera Collins','vera.collins@email.com','Bareilly','India','2025-01-08'),
('Will Stewart','will.stewart@email.com','Aligarh','India','2025-01-22'),
('Xena Sanchez','xena.sanchez@email.com','Moradabad','India','2025-02-09'),
('Yusuf Morris','yusuf.morris@email.com','Jabalpur','India','2025-02-24');

-- ============================================================
-- SEED DATA: employees (20 rows)
-- ============================================================
INSERT INTO employees (name, department, role, salary, hire_date) VALUES
('Rajesh Kumar','Sales','Sales Manager',85000,'2020-01-10'),
('Priya Sharma','Sales','Sales Executive',55000,'2020-03-15'),
('Amit Patel','Engineering','Software Engineer',95000,'2019-06-20'),
('Sunita Rao','Engineering','Senior Engineer',120000,'2018-11-05'),
('Vikram Singh','Marketing','Marketing Manager',80000,'2021-02-28'),
('Neha Gupta','Marketing','Marketing Executive',50000,'2021-07-12'),
('Arjun Mehta','Finance','Finance Manager',90000,'2019-09-01'),
('Pooja Nair','Finance','Accountant',60000,'2020-08-17'),
('Ravi Iyer','HR','HR Manager',75000,'2020-04-22'),
('Ananya Desai','HR','HR Executive',48000,'2022-01-30'),
('Karan Malhotra','Sales','Sales Executive',52000,'2022-05-18'),
('Divya Bose','Engineering','Junior Engineer',70000,'2023-02-14'),
('Suresh Pillai','Marketing','Content Writer',42000,'2023-06-09'),
('Lakshmi Menon','Finance','Finance Analyst',65000,'2021-10-25'),
('Rohan Verma','Sales','Account Manager',72000,'2020-12-03'),
('Meena Joshi','HR','Recruiter',45000,'2022-09-14'),
('Aditya Shah','Engineering','DevOps Engineer',105000,'2019-03-07'),
('Shruti Chavan','Marketing','SEO Specialist',55000,'2023-08-20'),
('Nikhil Kapoor','Sales','Sales Executive',53000,'2024-01-15'),
('Kavya Reddy','Engineering','Data Analyst',88000,'2021-05-19');

-- ============================================================
-- SEED DATA: products (30 rows)
-- ============================================================
INSERT INTO products (name, category, price, stock) VALUES
('Laptop Pro 15','Electronics',75000,150),
('Wireless Mouse','Electronics',1200,500),
('Mechanical Keyboard','Electronics',4500,300),
('USB-C Hub','Electronics',2200,400),
('Monitor 27 inch','Electronics',22000,100),
('Noise Cancelling Headphones','Electronics',15000,200),
('Webcam HD 1080p','Electronics',3500,250),
('External SSD 1TB','Electronics',8000,180),
('Smartphone X12','Electronics',45000,120),
('Tablet Pro 10','Electronics',30000,90),
('Office Chair','Furniture',18000,60),
('Standing Desk','Furniture',35000,40),
('Bookshelf 5-Tier','Furniture',8500,80),
('Filing Cabinet','Furniture',12000,50),
('Whiteboard Large','Furniture',6000,70),
('Notebook A4 Pack','Stationery',250,2000),
('Ball Pen Set 10','Stationery',120,5000),
('Sticky Notes Pack','Stationery',80,3000),
('Stapler Heavy Duty','Stationery',350,600),
('Scientific Calculator','Stationery',900,400),
('Coffee Maker','Appliances',8000,100),
('Water Purifier','Appliances',15000,60),
('Air Purifier','Appliances',18000,45),
('Mini Fridge','Appliances',22000,35),
('Microwave 20L','Appliances',10000,55),
('Python Programming Book','Books',599,300),
('Data Science Handbook','Books',799,250),
('Clean Code','Books',499,400),
('System Design Interview','Books',699,350),
('Machine Learning Basics','Books',649,280);

-- ============================================================
-- SEED DATA: orders (100 rows)
-- ============================================================
INSERT INTO orders (customer_id, employee_id, order_date, status) VALUES
(1,1,'2023-01-05','completed'),(2,2,'2023-01-12','completed'),(3,1,'2023-01-20','completed'),
(4,11,'2023-02-03','completed'),(5,15,'2023-02-14','completed'),(6,2,'2023-02-28','completed'),
(7,1,'2023-03-07','completed'),(8,11,'2023-03-19','completed'),(9,15,'2023-03-25','cancelled'),
(10,2,'2023-04-02','completed'),(11,1,'2023-04-15','completed'),(12,11,'2023-04-28','completed'),
(13,15,'2023-05-10','completed'),(14,2,'2023-05-22','completed'),(15,1,'2023-06-01','completed'),
(16,11,'2023-06-14','cancelled'),(17,15,'2023-06-27','completed'),(18,2,'2023-07-08','completed'),
(19,1,'2023-07-19','completed'),(20,11,'2023-07-30','completed'),(21,15,'2023-08-11','completed'),
(22,2,'2023-08-22','completed'),(23,1,'2023-09-02','completed'),(24,11,'2023-09-14','cancelled'),
(25,15,'2023-09-25','completed'),(26,2,'2023-10-06','completed'),(27,1,'2023-10-18','completed'),
(28,11,'2023-10-29','completed'),(29,15,'2023-11-09','completed'),(30,2,'2023-11-20','completed'),
(31,1,'2023-12-01','completed'),(32,11,'2023-12-13','completed'),(33,15,'2023-12-24','completed'),
(34,2,'2024-01-04','completed'),(35,1,'2024-01-16','completed'),(36,11,'2024-01-27','completed'),
(37,15,'2024-02-07','completed'),(38,2,'2024-02-18','completed'),(39,1,'2024-02-29','completed'),
(40,11,'2024-03-11','completed'),(41,15,'2024-03-22','completed'),(42,2,'2024-04-02','completed'),
(43,1,'2024-04-13','completed'),(44,11,'2024-04-24','cancelled'),(45,15,'2024-05-05','completed'),
(46,2,'2024-05-16','completed'),(47,1,'2024-05-27','completed'),(48,11,'2024-06-07','completed'),
(49,15,'2024-06-18','completed'),(50,2,'2024-06-29','completed'),(1,1,'2024-07-10','completed'),
(3,15,'2024-07-21','completed'),(5,2,'2024-08-01','completed'),(7,11,'2024-08-12','completed'),
(9,1,'2024-08-23','completed'),(11,15,'2024-09-03','completed'),(13,2,'2024-09-14','cancelled'),
(15,11,'2024-09-25','completed'),(17,1,'2024-10-06','completed'),(19,15,'2024-10-17','completed'),
(21,2,'2024-10-28','completed'),(23,11,'2024-11-08','completed'),(25,1,'2024-11-19','completed'),
(27,15,'2024-11-30','completed'),(29,2,'2024-12-11','completed'),(31,11,'2024-12-22','completed'),
(33,1,'2025-01-02','completed'),(35,15,'2025-01-13','completed'),(37,2,'2025-01-24','completed'),
(39,11,'2025-02-04','completed'),(41,1,'2025-02-15','completed'),(43,15,'2025-02-26','completed'),
(45,2,'2025-03-09','completed'),(47,11,'2025-03-20','completed'),(49,1,'2025-03-31','completed'),
(2,15,'2024-01-08','completed'),(4,2,'2024-02-12','completed'),(6,11,'2024-03-17','completed'),
(8,1,'2024-04-21','completed'),(10,15,'2024-05-25','completed'),(12,2,'2024-06-15','completed'),
(14,11,'2024-07-19','completed'),(16,1,'2024-08-23','completed'),(18,15,'2024-09-27','completed'),
(20,2,'2024-10-31','cancelled'),(22,11,'2024-11-15','completed'),(24,1,'2024-12-03','completed'),
(26,15,'2025-01-07','completed'),(28,2,'2025-01-21','completed'),(30,11,'2025-02-04','completed'),
(32,1,'2025-02-18','completed'),(34,15,'2025-03-05','completed'),(36,2,'2025-03-19','completed'),
(38,11,'2025-04-02','completed'),(40,1,'2025-04-16','completed'),(42,15,'2025-04-30','completed');

-- ============================================================
-- SEED DATA: sales (150 rows)
-- ============================================================
INSERT INTO sales (order_id, product_id, quantity, unit_price, sale_date) VALUES
(1,1,1,75000,'2023-01-05'),(1,2,2,1200,'2023-01-05'),
(2,5,1,22000,'2023-01-12'),(2,6,1,15000,'2023-01-12'),
(3,3,1,4500,'2023-01-20'),(3,16,5,250,'2023-01-20'),
(4,7,1,3500,'2023-02-03'),(4,8,1,8000,'2023-02-03'),
(5,9,1,45000,'2023-02-14'),(5,4,1,2200,'2023-02-14'),
(6,10,1,30000,'2023-02-28'),(6,17,10,120,'2023-02-28'),
(7,11,1,18000,'2023-03-07'),(7,12,1,35000,'2023-03-07'),
(8,1,2,75000,'2023-03-19'),(8,2,3,1200,'2023-03-19'),
(10,13,1,8500,'2023-04-02'),(10,18,20,80,'2023-04-02'),
(11,6,1,15000,'2023-04-15'),(11,3,2,4500,'2023-04-15'),
(12,26,2,599,'2023-04-28'),(12,27,1,799,'2023-04-28'),
(13,5,1,22000,'2023-05-10'),(13,7,2,3500,'2023-05-10'),
(14,9,1,45000,'2023-05-22'),(14,2,5,1200,'2023-05-22'),
(15,21,1,8000,'2023-06-01'),(15,22,1,15000,'2023-06-01'),
(17,1,1,75000,'2023-06-27'),(17,4,2,2200,'2023-06-27'),
(18,8,2,8000,'2023-07-08'),(18,16,10,250,'2023-07-08'),
(19,10,1,30000,'2023-07-19'),(19,6,1,15000,'2023-07-19'),
(20,3,1,4500,'2023-07-30'),(20,17,15,120,'2023-07-30'),
(21,5,2,22000,'2023-08-11'),(21,7,1,3500,'2023-08-11'),
(22,9,1,45000,'2023-08-22'),(22,11,1,18000,'2023-08-22'),
(23,28,3,499,'2023-09-02'),(23,29,2,699,'2023-09-02'),
(25,1,1,75000,'2023-09-25'),(25,2,4,1200,'2023-09-25'),
(26,12,1,35000,'2023-10-06'),(26,13,1,8500,'2023-10-06'),
(27,6,2,15000,'2023-10-18'),(27,4,1,2200,'2023-10-18'),
(28,9,1,45000,'2023-10-29'),(28,8,1,8000,'2023-10-29'),
(29,10,1,30000,'2023-11-09'),(29,16,8,250,'2023-11-09'),
(30,5,1,22000,'2023-11-20'),(30,7,2,3500,'2023-11-20'),
(31,3,2,4500,'2023-12-01'),(31,21,1,8000,'2023-12-01'),
(32,1,1,75000,'2023-12-13'),(32,30,2,649,'2023-12-13'),
(33,9,2,45000,'2023-12-24'),(33,6,1,15000,'2023-12-24'),
(34,11,1,18000,'2024-01-04'),(34,2,6,1200,'2024-01-04'),
(35,5,1,22000,'2024-01-16'),(35,8,1,8000,'2024-01-16'),
(36,1,1,75000,'2024-01-27'),(36,4,3,2200,'2024-01-27'),
(37,10,1,30000,'2024-02-07'),(37,7,1,3500,'2024-02-07'),
(38,9,1,45000,'2024-02-18'),(38,3,1,4500,'2024-02-18'),
(39,6,2,15000,'2024-02-29'),(39,17,20,120,'2024-02-29'),
(40,5,1,22000,'2024-03-11'),(40,26,3,599,'2024-03-11'),
(41,1,2,75000,'2024-03-22'),(41,2,5,1200,'2024-03-22'),
(42,12,1,35000,'2024-04-02'),(42,16,15,250,'2024-04-02'),
(43,9,1,45000,'2024-04-13'),(43,7,2,3500,'2024-04-13'),
(45,8,2,8000,'2024-05-05'),(45,4,2,2200,'2024-05-05'),
(46,10,1,30000,'2024-05-16'),(46,6,1,15000,'2024-05-16'),
(47,1,1,75000,'2024-05-27'),(47,3,2,4500,'2024-05-27'),
(48,5,2,22000,'2024-06-07'),(48,11,1,18000,'2024-06-07'),
(49,9,1,45000,'2024-06-18'),(49,27,2,799,'2024-06-18'),
(50,2,8,1200,'2024-06-29'),(50,7,2,3500,'2024-06-29'),
(51,1,1,75000,'2024-07-10'),(51,8,1,8000,'2024-07-10'),
(52,6,1,15000,'2024-07-21'),(52,16,12,250,'2024-07-21'),
(53,10,1,30000,'2024-08-01'),(53,4,1,2200,'2024-08-01'),
(54,9,2,45000,'2024-08-12'),(54,3,1,4500,'2024-08-12'),
(55,5,1,22000,'2024-08-23'),(55,7,3,3500,'2024-08-23'),
(56,1,1,75000,'2024-09-03'),(56,2,10,1200,'2024-09-03'),
(58,12,1,35000,'2024-09-25'),(58,21,1,8000,'2024-09-25'),
(59,9,1,45000,'2024-10-06'),(59,6,2,15000,'2024-10-06'),
(60,8,1,8000,'2024-10-17'),(60,17,25,120,'2024-10-17'),
(61,1,2,75000,'2024-10-28'),(61,4,2,2200,'2024-10-28'),
(62,5,1,22000,'2024-11-08'),(62,3,2,4500,'2024-11-08'),
(63,10,1,30000,'2024-11-19'),(63,28,4,499,'2024-11-19'),
(64,9,1,45000,'2024-11-30'),(64,7,2,3500,'2024-11-30'),
(65,6,1,15000,'2024-12-11'),(65,16,10,250,'2024-12-11'),
(66,1,1,75000,'2024-12-22'),(66,2,6,1200,'2024-12-22'),
(67,5,2,22000,'2025-01-02'),(67,8,1,8000,'2025-01-02'),
(68,9,1,45000,'2025-01-13'),(68,4,1,2200,'2025-01-13'),
(69,1,1,75000,'2025-01-24'),(69,3,1,4500,'2025-01-24'),
(70,10,1,30000,'2025-02-04'),(70,7,2,3500,'2025-02-04'),
(71,6,2,15000,'2025-02-15'),(71,26,3,599,'2025-02-15'),
(72,9,1,45000,'2025-02-26'),(72,2,8,1200,'2025-02-26'),
(73,5,1,22000,'2025-03-09'),(73,11,1,18000,'2025-03-09'),
(74,1,2,75000,'2025-03-20'),(74,8,1,8000,'2025-03-20'),
(75,9,1,45000,'2025-03-31'),(75,7,1,3500,'2025-03-31');

-- ============================================================
-- Useful VIEWs for quick querying
-- ============================================================
CREATE OR REPLACE VIEW v_sales_summary AS
SELECT
    s.sale_id,
    c.name AS customer_name,
    c.city,
    p.name AS product_name,
    p.category,
    s.quantity,
    s.total_price,
    s.sale_date,
    e.name AS employee_name,
    e.department,
    o.status AS order_status
FROM sales s
JOIN orders o    ON s.order_id    = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
JOIN products  p ON s.product_id  = p.product_id
JOIN employees e ON o.employee_id = e.employee_id;
