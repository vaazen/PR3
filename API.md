# 🚀 API Documentation - Электронный дневник v2.0

**Версия**: 2.0.0  
**Тип**: REST API  
**Базовый URL**: `http://localhost:8000`  
**Аутентификация**: JWT Bearer Token  

---

## 📋 Содержание

1. [Аутентификация](#-аутентификация)
2. [Профиль пользователя](#-профиль-пользователя)
3. [Оценки](#-оценки)
4. [Домашние задания](#-домашние-задания)
5. [Расписание](#-расписание)
6. [Товары](#-товары)
7. [Корзина](#-корзина)
8. [Заказы](#-заказы)
9. [Поиск](#-поиск)
10. [Обратная связь](#-обратная-связь)
11. [Техническая поддержка](#-техническая-поддержка)
12. [Уведомления](#-уведомления)

---

## 🔐 Аутентификация

### Регистрация

```http
POST /auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword",
  "name": "Иван Сидоров",
  "class_name": "9А"
}
```

**Ответ (200 OK)**:
```json
{
  "id": 1,
  "email": "user@example.com",
  "name": "Иван Сидоров",
  "class_name": "9А",
  "role": "user",
  "is_active": true
}
```

### Вход

```http
POST /auth/login
Content-Type: application/x-www-form-urlencoded

username=user@example.com&password=securepassword
```

**Ответ (200 OK)**:
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "name": "Иван Сидоров",
    "class_name": "9А",
    "role": "user",
    "is_active": true
  }
}
```

### Использование токена

Добавьте токен в заголовок `Authorization`:

```http
GET /users/me
Authorization: Bearer eyJhbGc...
```

---

## 👤 Профиль пользователя

### Получить профиль

```http
GET /users/me
Authorization: Bearer {token}
```

**Ответ**:
```json
{
  "id": 1,
  "email": "user@example.com",
  "name": "Иван Сидоров",
  "class_name": "9А",
  "phone": "+7 999 123-45-67",
  "role": "user",
  "is_active": true
}
```

### Обновить профиль

```http
PUT /users/me
Authorization: Bearer {token}
Content-Type: application/json

{
  "name": "Иван Петров",
  "phone": "+7 999 987-65-43",
  "preferences": {
    "theme": "dark",
    "notifications": true
  }
}
```

### Изменить пароль

```http
POST /users/me/change-password
Authorization: Bearer {token}
Content-Type: application/json

{
  "old_password": "oldpassword",
  "new_password": "newpassword123"
}
```

---

## 📝 Оценки

### Получить все оценки

```http
GET /grades
Authorization: Bearer {token}
```

**Ответ**:
```json
[
  {
    "id": 1,
    "subject": "Математика",
    "value": "5",
    "date": "2024-11-15",
    "comment": "Контрольная работа"
  },
  {
    "id": 2,
    "subject": "Русский язык",
    "value": "4",
    "date": "2024-11-14",
    "comment": "Диктант"
  }
]
```

### Добавить оценку

```http
POST /grades
Authorization: Bearer {token}
Content-Type: application/json

{
  "subject": "Физика",
  "value": "5",
  "comment": "Лабораторная работа"
}
```

### Получить статистику оценок

```http
GET /grades/statistics
Authorization: Bearer {token}
```

**Ответ**:
```json
{
  "Математика": {
    "average": 4.5,
    "count": 4,
    "max": 5,
    "min": 4
  },
  "Русский язык": {
    "average": 4.2,
    "count": 5,
    "max": 5,
    "min": 3
  }
}
```

---

## 📚 Домашние задания

### Получить все ДЗ

```http
GET /homework
Authorization: Bearer {token}
```

**Параметры**:
- `status` (опционально): `pending`, `completed`, `overdue`

```http
GET /homework?status=pending
Authorization: Bearer {token}
```

**Ответ**:
```json
[
  {
    "id": 1,
    "subject": "Математика",
    "text": "Решить задачи 1-10 на странице 45",
    "deadline": "2024-11-20",
    "status": "pending"
  }
]
```

### Добавить ДЗ

```http
POST /homework
Authorization: Bearer {token}
Content-Type: application/json

{
  "subject": "Математика",
  "text": "Решить задачи 1-10 на странице 45",
  "deadline": "2024-11-20"
}
```

### Обновить статус ДЗ

```http
PUT /homework/{hw_id}/status?new_status=completed
Authorization: Bearer {token}
```

---

## 📅 Расписание

### Получить расписание

```http
GET /timetable
Authorization: Bearer {token}
```

**Параметры**:
- `day` (опционально): день недели

```http
GET /timetable?day=Понедельник
Authorization: Bearer {token}
```

**Ответ**:
```json
[
  {
    "id": 1,
    "day": "Понедельник",
    "time": "09:00",
    "subject": "Математика",
    "room": "301",
    "teacher": "Иван Иванович"
  }
]
```

### Добавить урок

```http
POST /timetable
Authorization: Bearer {token}
Content-Type: application/json

{
  "day": "Вторник",
  "time": "10:30",
  "subject": "Физика",
  "room": "205",
  "teacher": "Петр Петрович"
}
```

---

## 🛍️ Товары

### Получить товары

```http
GET /products
Authorization: Bearer {token}
```

**Параметры фильтрации**:
- `category`: категория товара
- `min_price`: минимальная цена
- `max_price`: максимальная цена

```http
GET /products?category=books&min_price=100&max_price=500
Authorization: Bearer {token}
```

**Ответ**:
```json
[
  {
    "id": 1,
    "name": "Учебник математики",
    "description": "Для 9 класса",
    "price": 450.0,
    "category": "books",
    "stock": 25
  }
]
```

### Получить товар

```http
GET /products/{product_id}
Authorization: Bearer {token}
```

### Создать товар (только администратор)

```http
POST /products
Authorization: Bearer {admin_token}
Content-Type: application/json

{
  "name": "Тетрадь",
  "description": "Тетрадь 48 листов",
  "price": 75.0,
  "category": "stationery",
  "stock": 100
}
```

---

## 🛒 Корзина

### Получить корзину

```http
GET /cart
Authorization: Bearer {token}
```

**Ответ**:
```json
[
  {
    "id": 1,
    "product_id": 5,
    "quantity": 2
  },
  {
    "id": 2,
    "product_id": 10,
    "quantity": 1
  }
]
```

### Добавить товар в корзину

```http
POST /cart
Authorization: Bearer {token}
Content-Type: application/json

{
  "product_id": 5,
  "quantity": 2
}
```

### Удалить товар из корзины

```http
DELETE /cart/{item_id}
Authorization: Bearer {token}
```

### Оформить заказ (Checkout)

```http
POST /cart/checkout?delivery_address=Ул.%20Пушкина,%20д.%201
Authorization: Bearer {token}
```

**Ответ**:
```json
{
  "order_id": 42,
  "total_amount": 1500.0,
  "status": "pending"
}
```

---

## 📦 Заказы

### Получить заказы пользователя

Получить конкретный заказ можно через API Swagger UI или добавив endpoint для получения истории заказов.

---

## 🔍 Поиск

### Глобальный поиск

```http
GET /search?q=математика
Authorization: Bearer {token}
```

**Параметры**:
- `q` (обязательно): поисковый запрос
- `category` (опционально): категория для фильтрации товаров

**Ответ**:
```json
{
  "grades": [
    {
      "id": 1,
      "subject": "Математика",
      "value": "5"
    }
  ],
  "homework": [
    {
      "id": 2,
      "subject": "Математика",
      "text": "Решить задачи..."
    }
  ],
  "timetable": [
    {
      "id": 3,
      "subject": "Математика",
      "day": "Понедельник"
    }
  ],
  "products": [
    {
      "id": 1,
      "name": "Учебник математики",
      "price": 450.0
    }
  ]
}
```

---

## 💬 Обратная связь

### Отправить отзыв

```http
POST /feedback
Authorization: Bearer {token}
Content-Type: application/json

{
  "subject": "Отличное приложение",
  "message": "Очень удобно использовать, спасибо за разработку",
  "rating": 5
}
```

### Получить все отзывы (только администратор)

```http
GET /feedback
Authorization: Bearer {admin_token}
```

**Ответ**:
```json
[
  {
    "id": 1,
    "subject": "Отличное приложение",
    "message": "Очень удобно использовать",
    "rating": 5,
    "status": "new",
    "created_at": "2024-11-16T10:30:00"
  }
]
```

---

## 🆘 Техническая поддержка

### Создать тикет

```http
POST /support/tickets
Authorization: Bearer {token}
Content-Type: application/json

{
  "title": "Не могу войти в аккаунт",
  "description": "При попытке входа выдает ошибку 500",
  "category": "account",
  "priority": "high"
}
```

### Получить тикеты

```http
GET /support/tickets
Authorization: Bearer {token}
```

**Ответ**:
```json
[
  {
    "id": 1,
    "title": "Не могу войти",
    "status": "open",
    "priority": "high",
    "created_at": "2024-11-16T09:15:00"
  }
]
```

### Обновить статус тикета (только администратор)

```http
PUT /support/tickets/{ticket_id}/status?new_status=resolved
Authorization: Bearer {admin_token}
```

---

## 🔔 Уведомления

### Получить уведомления

```http
GET /notifications
Authorization: Bearer {token}
```

**Параметры**:
- `unread_only` (опционально): `true` для получения только непрочитанных

```http
GET /notifications?unread_only=true
Authorization: Bearer {token}
```

**Ответ**:
```json
[
  {
    "id": 1,
    "title": "Новая оценка",
    "message": "Вам выставлена оценка по математике",
    "is_read": false
  }
]
```

### Отметить уведомление как прочитанное

```http
PUT /notifications/{notification_id}/read
Authorization: Bearer {token}
```

---

## 🔑 Коды ошибок

| Код | Описание |
|-----|----------|
| `200` | OK - Успешный запрос |
| `201` | Created - Ресурс создан |
| `400` | Bad Request - Неверный запрос |
| `401` | Unauthorized - Требуется аутентификация |
| `403` | Forbidden - Доступ запрещен |
| `404` | Not Found - Ресурс не найден |
| `500` | Internal Server Error - Ошибка сервера |

---

## 📝 Примеры использования (cURL)

### Регистрация

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "password123",
    "name": "Иван",
    "class_name": "9А"
  }'
```

### Вход

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d 'username=user@example.com&password=password123'
```

### Получить профиль

```bash
curl -X GET http://localhost:8000/users/me \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### Добавить оценку

```bash
curl -X POST http://localhost:8000/grades \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "subject": "Математика",
    "value": "5",
    "comment": "Контрольная"
  }'
```

### Добавить товар в корзину

```bash
curl -X POST http://localhost:8000/cart \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": 1,
    "quantity": 2
  }'
```

### Оформить заказ

```bash
curl -X POST "http://localhost:8000/cart/checkout?delivery_address=Ул.%20Пушкина,%20д.%201" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

---

## 🚀 Запуск API сервера

### Python (FastAPI)

```bash
cd implementations/python
pip install -r requirements.txt
python app.py
# или
uvicorn app:app --reload --port 8000
```

Документация Swagger UI доступна по адресу: `http://localhost:8000/docs`

---

## 📊 Типы данных

### User
```json
{
  "id": 1,
  "email": "string",
  "name": "string",
  "class_name": "string",
  "phone": "string",
  "role": "user|admin",
  "is_active": true
}
```

### Grade
```json
{
  "id": 1,
  "subject": "string",
  "value": "string",
  "date": "date",
  "comment": "string"
}
```

### Homework
```json
{
  "id": 1,
  "subject": "string",
  "text": "string",
  "deadline": "date",
  "status": "pending|completed|overdue"
}
```

### Product
```json
{
  "id": 1,
  "name": "string",
  "description": "string",
  "price": 0.00,
  "category": "string",
  "stock": 0
}
```

### Order
```json
{
  "id": 1,
  "total_amount": 0.00,
  "status": "pending|confirmed|shipped|delivered|cancelled",
  "delivery_address": "string",
  "created_at": "datetime"
}
```

---

## 🔒 Безопасность

- Все API endpoints требуют JWT токен в заголовке `Authorization`
- Пароли хешируются с использованием bcrypt
- Токены имеют срок действия 24 часа
- CORS включен для разработки (должен быть ограничен в production)

---

## 📚 Дополнительные ресурсы

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

---

**Версия документации**: 2.0.0  
**Последнее обновление**: Ноябрь 2024
