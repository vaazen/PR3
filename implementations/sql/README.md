# SQL версия - Электронный дневник

Полная схема базы данных для PostgreSQL, MySQL и SQLite

## 📚 Содержание

- [Таблицы](#таблицы)
- [Индексы](#индексы)
- [Views](#views)
- [Примеры запросов](#примеры-запросов)
- [Использование](#использование)

## 🗄️ Таблицы

### users
Хранит информацию об учениках

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    class_name VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name, class_name)
);
```

**Поля:**
- `id` - Уникальный идентификатор (PK)
- `name` - ФИ ученика
- `class_name` - Класс (9А, 10Б, и т.д.)
- `created_at` - Дата создания учетной записи

### subjects
Список предметов ученика

```sql
CREATE TABLE subjects (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

### grades
Оценки ученика

```sql
CREATE TABLE grades (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    subject VARCHAR(255) NOT NULL,
    value VARCHAR(10) NOT NULL,        -- '5', '4', 'A+', и т.д.
    date DATE NOT NULL,
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

**Примеры value:**
- `1`, `2`, `3`, `4`, `5` - Цифровые оценки
- `A`, `B`, `C`, `D`, `F` - Буквенные оценки
- `зачет`, `не зачет` - Зачет/незачет система

### homework
Домашние задания

```sql
CREATE TABLE homework (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    subject VARCHAR(255) NOT NULL,
    text TEXT NOT NULL,
    deadline DATE NOT NULL,
    status ENUM('pending', 'completed', 'overdue') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

**Статусы:**
- `pending` - В процессе
- `completed` - Выполнено
- `overdue` - Просрочено

### timetable
Расписание уроков

```sql
CREATE TABLE timetable (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    day VARCHAR(20) NOT NULL,          -- 'Пн', 'Вт', и т.д.
    time VARCHAR(10) NOT NULL,         -- '8:00', '9:45'
    subject VARCHAR(255) NOT NULL,
    room VARCHAR(10),                  -- Кабинет
    teacher VARCHAR(255),              -- ФИ учителя
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

### attendance (опционально)
Посещаемость

```sql
CREATE TABLE attendance (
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
```

## 🔍 Индексы

Оптимизация производительности:

```sql
-- Индексы по часто используемым полям
CREATE INDEX idx_grades_subject ON grades(subject);
CREATE INDEX idx_grades_user_date ON grades(user_id, date DESC);
CREATE INDEX idx_homework_subject ON homework(subject);
CREATE INDEX idx_homework_status ON homework(status);
CREATE INDEX idx_homework_user_deadline ON homework(user_id, deadline);
CREATE INDEX idx_timetable_subject ON timetable(subject);
CREATE INDEX idx_timetable_user_day ON timetable(user_id, day);
```

## 📊 Views

Предвычисленные представления для аналитики

### grade_statistics
Статистика по оценкам

```sql
CREATE VIEW grade_statistics AS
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
```

### homework_status
Статус домашних заданий

```sql
CREATE VIEW homework_status AS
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
```

## 📝 Примеры запросов

### Получить все оценки ученика
```sql
SELECT subject, value, date, comment
FROM grades
WHERE user_id = 1
ORDER BY date DESC;
```

### Средний балл по каждому предмету
```sql
SELECT * FROM grade_statistics
WHERE user_id = 1;
```

### Просроченные домашние задания
```sql
SELECT subject, text, deadline
FROM homework
WHERE user_id = 1 
  AND status IN ('pending', 'overdue')
ORDER BY deadline ASC;
```

### Расписание на неделю
```sql
SELECT day, time, subject, room
FROM timetable
WHERE user_id = 1
ORDER BY 
    CASE WHEN day = 'Пн' THEN 1
         WHEN day = 'Вт' THEN 2
         WHEN day = 'Ср' THEN 3
         WHEN day = 'Чт' THEN 4
         WHEN day = 'Пт' THEN 5
    END,
    time;
```

### Статистика по предметам
```sql
SELECT 
    subject,
    COUNT(*) as grade_count,
    ROUND(AVG(CAST(value as DECIMAL)), 2) as average,
    MAX(CAST(value as DECIMAL)) as max,
    MIN(CAST(value as DECIMAL)) as min
FROM grades
WHERE user_id = 1
GROUP BY subject
ORDER BY average DESC;
```

### Общая статистика ученика
```sql
SELECT * FROM homework_status
WHERE user_id = 1;
```

### Ученики с отличным средним баллом (4.5+)
```sql
SELECT DISTINCT u.name, u.class_name
FROM users u
JOIN grades g ON u.id = g.user_id
WHERE ROUND(AVG(CAST(g.value as DECIMAL)), 2) >= 4.5
GROUP BY u.id, u.name, u.class_name;
```

### Задания к выполнению на сегодня
```sql
SELECT subject, text, deadline
FROM homework
WHERE user_id = 1
  AND deadline = CURDATE()
  AND status != 'completed';
```

## 🚀 Использование

### PostgreSQL

```bash
# Создание БД
createdb diary

# Запуск схемы
psql -U postgres -d diary -f schema.sql

# Подключение
psql -U postgres -d diary
```

### MySQL

```bash
# Создание БД
mysql -u root -p -e "CREATE DATABASE diary;"

# Запуск схемы
mysql -u root -p diary < schema.sql

# Подключение
mysql -u root -p diary
```

### SQLite

```bash
# Создание БД
sqlite3 diary.db

# Запуск схемы
sqlite3 diary.db < schema.sql
```

## 🔧 Операции

### Вставка данных

```sql
-- Добавить пользователя
INSERT INTO users (name, class_name)
VALUES ('Иван', '9А');

-- Добавить оценку
INSERT INTO grades (user_id, subject, value, date, comment)
VALUES (1, 'Математика', '5', CURDATE(), 'Контрольная');

-- Добавить домашнее задание
INSERT INTO homework (user_id, subject, text, deadline)
VALUES (1, 'История', 'Прочитать главу 5', DATE_ADD(CURDATE(), INTERVAL 3 DAY));

-- Добавить в расписание
INSERT INTO timetable (user_id, day, time, subject, room, teacher)
VALUES (1, 'Пн', '8:00', 'Математика', '302', 'И.И. Иванов');
```

### Обновление данных

```sql
-- Обновить статус домашнего задания
UPDATE homework
SET status = 'completed'
WHERE id = 1;

-- Обновить комментарий к оценке
UPDATE grades
SET comment = 'Очень хорошо!'
WHERE id = 1;
```

### Удаление данных

```sql
-- Удалить оценку
DELETE FROM grades WHERE id = 1;

-- Удалить все просроченные ДЗ ученика
DELETE FROM homework
WHERE user_id = 1 AND status = 'overdue';

-- Удалить пользователя (все связанные данные удалятся автоматически)
DELETE FROM users WHERE id = 1;
```

## 📊 Производительность

### Query Optimization Tips

1. **Используйте индексы** для часто запрашиваемых полей
2. **Предпочитайте JOINs** вложенным SELECT'ам
3. **Используйте EXPLAIN** для анализа запросов
4. **Ограничивайте результаты** с LIMIT

### EXPLAIN пример

```sql
EXPLAIN ANALYZE
SELECT * FROM grades
WHERE user_id = 1
ORDER BY date DESC
LIMIT 10;
```

## 🔒 Безопасность

### Защита от SQL Injection

❌ **Плохо:**
```sql
SELECT * FROM users WHERE name = '" + userName + "'
```

✅ **Хорошо:**
```sql
SELECT * FROM users WHERE name = ?
-- Используйте prepared statements
```

### Резервное копирование

```bash
# PostgreSQL
pg_dump diary > backup.sql

# MySQL
mysqldump -u root -p diary > backup.sql

# SQLite
.backup backup.db
```

## 📚 Дополнительные ресурсы

- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [MySQL Documentation](https://dev.mysql.com/doc/)
- [SQLite Documentation](https://www.sqlite.org/docs.html)

---

**Версия**: 1.0.0  
**Последняя редакция**: 2025-11-14  
**Статус**: ✅ Production Ready
