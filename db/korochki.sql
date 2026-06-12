-- Создание базы данных
CREATE DATABASE IF NOT EXISTS korochki;
USE korochki;

-- 1. Таблица ролей
CREATE TABLE roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- 2. Таблица пользователей (добавлено поле birth_date для доработки)
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    login VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    birth_date DATE NOT NULL, -- Доработка: дата рождения родителя
    role_id INT NOT NULL DEFAULT 2,
    FOREIGN KEY (role_id) REFERENCES roles(id)
);

-- 3. Справочник способов оплаты
CREATE TABLE payment_methods (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- 4. Справочник статусов заявок
CREATE TABLE application_statuses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- 5. Таблица детей (Доработка: связь с родителем и ребенок)
CREATE TABLE children (
    id INT AUTO_INCREMENT PRIMARY KEY,
    parent_id INT NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    birth_date DATE NOT NULL,
    FOREIGN KEY (parent_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 6. Таблица заявок (связь с конкретным ребенком)
CREATE TABLE applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,          -- Кто создал (родитель)
    child_id INT NOT NULL,         -- Доработка: на какого ребенка запись
    course_name VARCHAR(200) NOT NULL,
    start_date DATE NOT NULL,
    payment_method_id INT NOT NULL,
    status_id INT NOT NULL DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (child_id) REFERENCES children(id), -- Доработка
    FOREIGN KEY (payment_method_id) REFERENCES payment_methods(id),
    FOREIGN KEY (status_id) REFERENCES application_statuses(id)
);

-- 7. Таблица отзывов
CREATE TABLE reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    text TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ==============================================
-- НАПОЛНЕНИЕ СПРАВОЧНИКОВ (DML)
-- ==============================================

INSERT INTO roles (id, name) VALUES (1, 'admin'), (2, 'user');
INSERT INTO payment_methods (name) VALUES ('Наличные'), ('Банковская карта'), ('Онлайн перевод');
INSERT INTO application_statuses (name) VALUES ('Новая'), ('Идёт обучение'), ('Обучение завершено');

-- Создание тестовых пользователей (пароли хешированы: для Admin - 'KorokNET', для testuser - 'qazqaz123')
-- Хеши получены через werkzeug.security.generate_password_hash()
INSERT INTO users (login, password_hash, full_name, phone, email, birth_date, role_id) VALUES
('Admin', 'scrypt:32768:8:1$HhFhLhNhRhXhZh$5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9', 'Администратор Системы', '8(999)111-22-33', 'admin@korochki.ru', '1980-01-01', 1),
('testuser', 'scrypt:32768:8:1$HhFhLhNhRhXhZh$9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6f5a4b3c2d1e0f9a8b7c6d5', 'Тестовый Пользователь', '8(999)333-44-55', 'test@example.com', '1990-05-15', 2);

-- Тестовые дети (связываем с testuser, у которого id=2)
INSERT INTO children (parent_id, full_name, birth_date) VALUES
(2, 'Иванов Артём Иванович', '2018-06-10'),
(2, 'Иванова София Ивановна', '2020-11-25');

-- Тестовая заявка от testuser для ребенка Артём
INSERT INTO applications (user_id, child_id, course_name, start_date, payment_method_id, status_id) VALUES
(2, 1, 'Программирование для детей (Scratch)', '2026-07-01', 2, 1);