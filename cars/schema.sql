CREATE DATABASE IF NOT EXISTS cars DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE cars;

CREATE TABLE logistics_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(120),
    last_login_at DATETIME,
    is_active TINYINT(1) DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE vehicles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    fleet_name VARCHAR(120) NOT NULL,
    driver_name VARCHAR(120) NOT NULL,
    phone VARCHAR(32),
    primary_route VARCHAR(255),
    plate_number VARCHAR(32) NOT NULL UNIQUE,
    logistics_park VARCHAR(120),
    owner_id INT,
    created_by_role VARCHAR(32),
    created_by_name VARCHAR(64),
    updated_by_role VARCHAR(32),
    updated_by_name VARCHAR(64),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_vehicle_owner FOREIGN KEY (owner_id) REFERENCES logistics_users(id)
);

CREATE TABLE login_events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    role VARCHAR(32) NOT NULL,
    user_id INT,
    name VARCHAR(64) NOT NULL,
    logged_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_login_user FOREIGN KEY (user_id) REFERENCES logistics_users(id)
);

CREATE TABLE daily_registers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    register_date DATE NOT NULL,
    note VARCHAR(255),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_register_user FOREIGN KEY (user_id) REFERENCES logistics_users(id),
    CONSTRAINT uq_register UNIQUE KEY (user_id, register_date)
);

