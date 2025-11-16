-- Электронный дневник - SQL схема базы данных
-- Совместима с PostgreSQL, MySQL и SQLite

-- ==================== Users Table (Extended) ====================
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    class_name VARCHAR(50) NOT NULL,
    phone VARCHAR(20),
    avatar_url TEXT,
    role VARCHAR(50) DEFAULT 'user' CHECK(role IN ('user', 'admin')),
    is_active BOOLEAN DEFAULT TRUE,
    preferences JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ==================== Subjects Table ====================
CREATE TABLE IF NOT EXISTS subjects (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ==================== Grades Table ====================
CREATE TABLE IF NOT EXISTS grades (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    subject VARCHAR(255) NOT NULL,
    value VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_date (user_id, date DESC)
);

-- ==================== Homework Table ====================
CREATE TABLE IF NOT EXISTS homework (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    subject VARCHAR(255) NOT NULL,
    text TEXT NOT NULL,
    deadline DATE NOT NULL,
    status ENUM('pending', 'completed', 'overdue') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_deadline (user_id, deadline)
);

-- ==================== Timetable Table ====================
CREATE TABLE IF NOT EXISTS timetable (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    day VARCHAR(20) NOT NULL,
    time VARCHAR(10) NOT NULL,
    subject VARCHAR(255) NOT NULL,
    room VARCHAR(10),
    teacher VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_day (user_id, day)
);

-- ==================== Attendance Table ====================
CREATE TABLE IF NOT EXISTS attendance (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    date DATE NOT NULL,
    subject VARCHAR(255) NOT NULL,
    status ENUM('present', 'absent', 'late') NOT NULL,
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE(user_id, date, subject)
);

-- ==================== Индексы для оптимизации ====================
CREATE INDEX IF NOT EXISTS idx_grades_subject ON grades(subject);
CREATE INDEX IF NOT EXISTS idx_homework_subject ON homework(subject);
CREATE INDEX IF NOT EXISTS idx_homework_status ON homework(status);
CREATE INDEX IF NOT EXISTS idx_timetable_subject ON timetable(subject);

-- ==================== Views для аналитики ====================

-- Средние оценки по предметам
CREATE VIEW IF NOT EXISTS grade_statistics AS
SELECT 
    u.id as user_id,
    u.name,
    u.class_name,
    g.subject,
    COUNT(*) as grade_count,
    ROUND(AVG(CAST(g.value as DECIMAL)), 2) as average_grade,
    MAX(CAST(g.value as DECIMAL)) as max_grade,
    MIN(CAST(g.value as DECIMAL)) as min_grade,
    MAX(g.date) as last_grade_date
FROM users u
LEFT JOIN grades g ON u.id = g.user_id
GROUP BY u.id, u.name, u.class_name, g.subject;

-- Статус домашних заданий
CREATE VIEW IF NOT EXISTS homework_status AS
SELECT 
    u.id as user_id,
    u.name,
    u.class_name,
    COUNT(*) as total_homework,
    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
    SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending,
    SUM(CASE WHEN status = 'overdue' THEN 1 ELSE 0 END) as overdue
FROM users u
LEFT JOIN homework h ON u.id = h.user_id
GROUP BY u.id, u.name, u.class_name;

-- ==================== Stored Procedures / Functions ====================

-- Функция для подсчета среднего балла ученика
CREATE FUNCTION IF NOT EXISTS get_student_average(p_user_id INT)
RETURNS DECIMAL(5,2)
DETERMINISTIC
READS SQL DATA
BEGIN
    DECLARE v_average DECIMAL(5,2);
    SELECT ROUND(AVG(CAST(value as DECIMAL)), 2))
    INTO v_average
    FROM grades
    WHERE user_id = p_user_id;
    RETURN COALESCE(v_average, 0);
END;

-- Функция для получения просроченных домашних заданий
CREATE FUNCTION IF NOT EXISTS get_overdue_homework(p_user_id INT)
RETURNS INT
DETERMINISTIC
READS SQL DATA
BEGIN
    DECLARE v_count INT;
    SELECT COUNT(*)
    INTO v_count
    FROM homework
    WHERE user_id = p_user_id 
    AND deadline < CURDATE()
    AND status != 'completed';
    RETURN COALESCE(v_count, 0);
END;

-- ==================== Products Table ====================
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    category VARCHAR(100) NOT NULL,
    image_url TEXT,
    stock INTEGER DEFAULT 0,
    created_by INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(created_by) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_category (category),
    INDEX idx_price (price)
);

-- ==================== Cart Items Table ====================
CREATE TABLE IF NOT EXISTS cart_items (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER DEFAULT 1,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE,
    UNIQUE(user_id, product_id)
);

-- ==================== Orders Table ====================
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    status VARCHAR(50) DEFAULT 'pending' CHECK(status IN ('pending', 'confirmed', 'shipped', 'delivered', 'cancelled')),
    delivery_address TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_status (user_id, status)
);

-- ==================== Order Items Table ====================
CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
);

-- ==================== Feedback Table ====================
CREATE TABLE IF NOT EXISTS feedback (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    subject VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    rating INTEGER CHECK(rating BETWEEN 1 AND 5),
    status VARCHAR(50) DEFAULT 'new' CHECK(status IN ('new', 'read', 'closed')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_status (status)
);

-- ==================== Support Tickets Table ====================
CREATE TABLE IF NOT EXISTS support_tickets (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    category VARCHAR(100),
    priority VARCHAR(50) DEFAULT 'medium' CHECK(priority IN ('low', 'medium', 'high')),
    status VARCHAR(50) DEFAULT 'open' CHECK(status IN ('open', 'in_progress', 'resolved', 'closed')),
    assigned_to INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY(assigned_to) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_status (status),
    INDEX idx_priority (priority)
);

-- ==================== Notifications Table ====================
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT,
    type VARCHAR(50),
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_read (is_read)
);

-- ==================== Search History Table ====================
CREATE TABLE IF NOT EXISTS search_history (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    query VARCHAR(255) NOT NULL,
    results_count INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ==================== Примеры данных ====================

-- Пример: Добавление пользователя с ролью
-- INSERT INTO users (email, password_hash, name, class_name, role) 
-- VALUES ('user@example.com', 'hashed_password', 'Иван', '9А', 'user');

-- Пример: Добавление продукта
-- INSERT INTO products (name, description, price, category, created_by) 
-- VALUES ('Учебник математики', 'Для 9 класса', 450.00, 'books', 1);

-- Пример: Добавление товара в корзину
-- INSERT INTO cart_items (user_id, product_id, quantity) VALUES (1, 1, 2);

-- Пример: Обратная связь
-- INSERT INTO feedback (user_id, subject, message, rating) 
-- VALUES (1, 'Отличное приложение', 'Очень удобно использовать', 5);

-- Пример: Получение статистики
-- SELECT * FROM grade_statistics WHERE user_id = 1;

-- Пример: Обновление статуса домашнего задания
-- UPDATE homework SET status = 'completed' WHERE id = 1;
