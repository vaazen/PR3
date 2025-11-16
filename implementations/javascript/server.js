/**
 * Электронный дневник - Node.js версия (Express + SQLite)
 * REST API для управления оценками, ДЗ и расписанием
 */

const express = require('express');
const sqlite3 = require('sqlite3').verbose();
const cors = require('cors');
const bodyParser = require('body-parser');
const path = require('path');

// ==================== Конфигурация ====================
const app = express();
const PORT = 3000;
const DB_FILE = path.join(__dirname, 'diary.db');

// Middleware
app.use(cors());
app.use(bodyParser.json());
app.use(bodyParser.urlencoded({ extended: true }));

// ==================== Инициализация БД ====================
const db = new sqlite3.Database(DB_FILE, (err) => {
  if (err) console.error('Database error:', err.message);
  else console.log('Connected to SQLite database');
});

// Оборачиваем методы БД в Promise
const dbRun = (sql, params = []) => {
  return new Promise((resolve, reject) => {
    db.run(sql, params, function(err) {
      if (err) reject(err);
      else resolve(this);
    });
  });
};

const dbGet = (sql, params = []) => {
  return new Promise((resolve, reject) => {
    db.get(sql, params, (err, row) => {
      if (err) reject(err);
      else resolve(row);
    });
  });
};

const dbAll = (sql, params = []) => {
  return new Promise((resolve, reject) => {
    db.all(sql, params, (err, rows) => {
      if (err) reject(err);
      else resolve(rows || []);
    });
  });
};

// Создаем таблицы
const initDatabase = async () => {
  const tables = [
    `CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      class_name TEXT NOT NULL,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )`,
    
    `CREATE TABLE IF NOT EXISTS subjects (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      name TEXT NOT NULL,
      FOREIGN KEY(user_id) REFERENCES users(id)
    )`,
    
    `CREATE TABLE IF NOT EXISTS grades (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      subject TEXT NOT NULL,
      value TEXT NOT NULL,
      date DATE NOT NULL,
      comment TEXT,
      FOREIGN KEY(user_id) REFERENCES users(id)
    )`,
    
    `CREATE TABLE IF NOT EXISTS homework (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      subject TEXT NOT NULL,
      text TEXT NOT NULL,
      deadline DATE NOT NULL,
      FOREIGN KEY(user_id) REFERENCES users(id)
    )`,
    
    `CREATE TABLE IF NOT EXISTS timetable (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      day TEXT NOT NULL,
      time TEXT NOT NULL,
      subject TEXT NOT NULL,
      FOREIGN KEY(user_id) REFERENCES users(id)
    )`
  ];

  for (const table of tables) {
    try {
      await dbRun(table);
    } catch (err) {
      console.error('Error creating table:', err.message);
    }
  }
  console.log('Database initialized');
};

// ==================== User Routes ====================
app.post('/api/users', async (req, res) => {
  try {
    const { name, class_name } = req.body;
    const result = await dbRun(
      'INSERT INTO users (name, class_name) VALUES (?, ?)',
      [name, class_name]
    );
    const user = await dbGet('SELECT * FROM users WHERE id = ?', [result.lastID]);
    res.json(user);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get('/api/users/:id', async (req, res) => {
  try {
    const user = await dbGet('SELECT * FROM users WHERE id = ?', [req.params.id]);
    if (!user) return res.status(404).json({ error: 'User not found' });
    res.json(user);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get('/api/users/name/:name', async (req, res) => {
  try {
    const user = await dbGet('SELECT * FROM users WHERE name = ?', [req.params.name]);
    if (!user) return res.status(404).json({ error: 'User not found' });
    res.json(user);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ==================== Subject Routes ====================
app.post('/api/users/:user_id/subjects', async (req, res) => {
  try {
    const { name } = req.body;
    const result = await dbRun(
      'INSERT INTO subjects (user_id, name) VALUES (?, ?)',
      [req.params.user_id, name]
    );
    res.json({ id: result.lastID, name });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get('/api/users/:user_id/subjects', async (req, res) => {
  try {
    const subjects = await dbAll(
      'SELECT name FROM subjects WHERE user_id = ?',
      [req.params.user_id]
    );
    res.json(subjects.map(s => s.name));
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ==================== Grade Routes ====================
app.post('/api/users/:user_id/grades', async (req, res) => {
  try {
    const { subject, value, date, comment } = req.body;
    const result = await dbRun(
      'INSERT INTO grades (user_id, subject, value, date, comment) VALUES (?, ?, ?, ?, ?)',
      [req.params.user_id, subject, value, date, comment || null]
    );
    const grade = await dbGet('SELECT * FROM grades WHERE id = ?', [result.lastID]);
    res.json(grade);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get('/api/users/:user_id/grades', async (req, res) => {
  try {
    const grades = await dbAll(
      'SELECT * FROM grades WHERE user_id = ? ORDER BY date DESC',
      [req.params.user_id]
    );
    res.json(grades);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.delete('/api/users/:user_id/grades/:grade_id', async (req, res) => {
  try {
    await dbRun(
      'DELETE FROM grades WHERE id = ? AND user_id = ?',
      [req.params.grade_id, req.params.user_id]
    );
    res.json({ message: 'Grade deleted' });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get('/api/users/:user_id/grades/statistics', async (req, res) => {
  try {
    const grades = await dbAll(
      'SELECT * FROM grades WHERE user_id = ?',
      [req.params.user_id]
    );

    const stats = {};
    grades.forEach(grade => {
      if (!stats[grade.subject]) stats[grade.subject] = [];
      const value = parseFloat(grade.value);
      if (!isNaN(value)) stats[grade.subject].push(value);
    });

    const result = Object.entries(stats).map(([subject, values]) => ({
      subject,
      average: (values.reduce((a, b) => a + b, 0) / values.length).toFixed(2),
      count: values.length
    }));

    res.json(result);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ==================== Homework Routes ====================
app.post('/api/users/:user_id/homework', async (req, res) => {
  try {
    const { subject, text, deadline } = req.body;
    const result = await dbRun(
      'INSERT INTO homework (user_id, subject, text, deadline) VALUES (?, ?, ?, ?)',
      [req.params.user_id, subject, text, deadline]
    );
    const hw = await dbGet('SELECT * FROM homework WHERE id = ?', [result.lastID]);
    res.json(hw);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get('/api/users/:user_id/homework', async (req, res) => {
  try {
    const homework = await dbAll(
      'SELECT * FROM homework WHERE user_id = ? ORDER BY deadline ASC',
      [req.params.user_id]
    );
    res.json(homework);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.delete('/api/users/:user_id/homework/:hw_id', async (req, res) => {
  try {
    await dbRun(
      'DELETE FROM homework WHERE id = ? AND user_id = ?',
      [req.params.hw_id, req.params.user_id]
    );
    res.json({ message: 'Homework deleted' });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ==================== Timetable Routes ====================
app.post('/api/users/:user_id/timetable', async (req, res) => {
  try {
    const { day, time, subject } = req.body;
    const result = await dbRun(
      'INSERT INTO timetable (user_id, day, time, subject) VALUES (?, ?, ?, ?)',
      [req.params.user_id, day, time, subject]
    );
    const tt = await dbGet('SELECT * FROM timetable WHERE id = ?', [result.lastID]);
    res.json(tt);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get('/api/users/:user_id/timetable', async (req, res) => {
  try {
    const timetable = await dbAll(
      'SELECT * FROM timetable WHERE user_id = ?',
      [req.params.user_id]
    );
    res.json(timetable);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ==================== Health Check ====================
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', message: 'Сервер работает' });
});

// ==================== Запуск сервера ====================
initDatabase().then(() => {
  app.listen(PORT, () => {
    console.log(`🚀 Server running on http://localhost:${PORT}`);
    console.log(`📚 Электронный дневник (Node.js version)`);
  });
});

module.exports = app;
