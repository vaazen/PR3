// Электронный дневник - Rust версия (Actix-web + SQLite)
// REST API с высокой производительностью

use actix_web::{web, App, HttpServer, HttpResponse, middleware};
use serde::{Deserialize, Serialize};
use sqlx::sqlite::{SqlitePool, SqlitePoolOptions};
use chrono::{Date, Utc};
use std::sync::Mutex;

// ==================== Модели ====================
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct User {
    pub id: i64,
    pub name: String,
    pub class_name: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Grade {
    pub id: i64,
    pub user_id: i64,
    pub subject: String,
    pub value: String,
    pub date: String,
    pub comment: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Homework {
    pub id: i64,
    pub user_id: i64,
    pub subject: String,
    pub text: String,
    pub deadline: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Timetable {
    pub id: i64,
    pub user_id: i64,
    pub day: String,
    pub time: String,
    pub subject: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Subject {
    pub id: i64,
    pub user_id: i64,
    pub name: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Statistics {
    pub subject: String,
    pub average: f64,
    pub count: i64,
}

// ==================== Request/Response Models ====================
#[derive(Debug, Deserialize)]
pub struct CreateUserReq {
    pub name: String,
    pub class_name: String,
}

#[derive(Debug, Deserialize)]
pub struct CreateGradeReq {
    pub subject: String,
    pub value: String,
    pub date: String,
    pub comment: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct CreateHomeworkReq {
    pub subject: String,
    pub text: String,
    pub deadline: String,
}

#[derive(Debug, Deserialize)]
pub struct CreateTimetableReq {
    pub day: String,
    pub time: String,
    pub subject: String,
}

#[derive(Debug, Deserialize)]
pub struct CreateSubjectReq {
    pub name: String,
}

#[derive(Debug, Serialize)]
pub struct ApiResponse<T> {
    pub status: String,
    pub data: Option<T>,
    pub error: Option<String>,
}

impl<T: Serialize> ApiResponse<T> {
    fn success(data: T) -> Self {
        ApiResponse {
            status: "success".to_string(),
            data: Some(data),
            error: None,
        }
    }

    fn error(msg: &str) -> ApiResponse<()> {
        ApiResponse {
            status: "error".to_string(),
            data: None,
            error: Some(msg.to_string()),
        }
    }
}

#[derive(Debug, Serialize)]
pub struct HealthResponse {
    pub status: String,
    pub message: String,
}

// ==================== Handlers ====================

// User Handlers
pub async fn create_user(
    pool: web::Data<SqlitePool>,
    req: web::Json<CreateUserReq>,
) -> HttpResponse {
    let result = sqlx::query(
        "INSERT INTO users (name, class_name) VALUES (?, ?)"
    )
    .bind(&req.name)
    .bind(&req.class_name)
    .execute(pool.get_ref())
    .await;

    match result {
        Ok(_) => {
            let user = sqlx::query_as::<_, User>(
                "SELECT id, name, class_name FROM users WHERE name = ? LIMIT 1"
            )
            .bind(&req.name)
            .fetch_one(pool.get_ref())
            .await;

            match user {
                Ok(u) => HttpResponse::Ok().json(ApiResponse::success(u)),
                Err(_) => HttpResponse::InternalServerError()
                    .json(ApiResponse::<()>::error("Failed to retrieve user")),
            }
        }
        Err(_) => HttpResponse::BadRequest()
            .json(ApiResponse::<()>::error("Failed to create user")),
    }
}

pub async fn get_user(
    pool: web::Data<SqlitePool>,
    user_id: web::Path<i64>,
) -> HttpResponse {
    let result = sqlx::query_as::<_, User>(
        "SELECT id, name, class_name FROM users WHERE id = ?"
    )
    .bind(user_id.into_inner())
    .fetch_optional(pool.get_ref())
    .await;

    match result {
        Ok(Some(user)) => HttpResponse::Ok().json(ApiResponse::success(user)),
        Ok(None) => HttpResponse::NotFound()
            .json(ApiResponse::<()>::error("User not found")),
        Err(_) => HttpResponse::InternalServerError()
            .json(ApiResponse::<()>::error("Database error")),
    }
}

// Grade Handlers
pub async fn add_grade(
    pool: web::Data<SqlitePool>,
    user_id: web::Path<i64>,
    req: web::Json<CreateGradeReq>,
) -> HttpResponse {
    let result = sqlx::query(
        "INSERT INTO grades (user_id, subject, value, date, comment) VALUES (?, ?, ?, ?, ?)"
    )
    .bind(user_id.into_inner())
    .bind(&req.subject)
    .bind(&req.value)
    .bind(&req.date)
    .bind(&req.comment)
    .execute(pool.get_ref())
    .await;

    match result {
        Ok(result) => {
            let grade = sqlx::query_as::<_, Grade>(
                "SELECT id, user_id, subject, value, date, comment FROM grades WHERE id = ?"
            )
            .bind(result.last_insert_rowid())
            .fetch_one(pool.get_ref())
            .await;

            match grade {
                Ok(g) => HttpResponse::Ok().json(ApiResponse::success(g)),
                Err(_) => HttpResponse::InternalServerError()
                    .json(ApiResponse::<()>::error("Failed to retrieve grade")),
            }
        }
        Err(_) => HttpResponse::BadRequest()
            .json(ApiResponse::<()>::error("Failed to add grade")),
    }
}

pub async fn get_grades(
    pool: web::Data<SqlitePool>,
    user_id: web::Path<i64>,
) -> HttpResponse {
    let result = sqlx::query_as::<_, Grade>(
        "SELECT id, user_id, subject, value, date, comment FROM grades WHERE user_id = ? ORDER BY date DESC"
    )
    .bind(user_id.into_inner())
    .fetch_all(pool.get_ref())
    .await;

    match result {
        Ok(grades) => HttpResponse::Ok().json(ApiResponse::success(grades)),
        Err(_) => HttpResponse::InternalServerError()
            .json(ApiResponse::<()>::error("Failed to fetch grades")),
    }
}

pub async fn get_statistics(
    pool: web::Data<SqlitePool>,
    user_id: web::Path<i64>,
) -> HttpResponse {
    let grades = sqlx::query_as::<_, Grade>(
        "SELECT id, user_id, subject, value, date, comment FROM grades WHERE user_id = ?"
    )
    .bind(user_id.into_inner())
    .fetch_all(pool.get_ref())
    .await;

    match grades {
        Ok(grades_list) => {
            let mut stats: std::collections::HashMap<String, Vec<f64>> = std::collections::HashMap::new();

            for grade in grades_list {
                if let Ok(val) = grade.value.parse::<f64>() {
                    stats.entry(grade.subject).or_insert_with(Vec::new).push(val);
                }
            }

            let result: Vec<Statistics> = stats
                .into_iter()
                .map(|(subject, values)| {
                    let average = values.iter().sum::<f64>() / values.len() as f64;
                    Statistics {
                        subject,
                        average: (average * 100.0).round() / 100.0,
                        count: values.len() as i64,
                    }
                })
                .collect();

            HttpResponse::Ok().json(ApiResponse::success(result))
        }
        Err(_) => HttpResponse::InternalServerError()
            .json(ApiResponse::<()>::error("Failed to fetch statistics")),
    }
}

// Homework Handlers
pub async fn add_homework(
    pool: web::Data<SqlitePool>,
    user_id: web::Path<i64>,
    req: web::Json<CreateHomeworkReq>,
) -> HttpResponse {
    let result = sqlx::query(
        "INSERT INTO homework (user_id, subject, text, deadline) VALUES (?, ?, ?, ?)"
    )
    .bind(user_id.into_inner())
    .bind(&req.subject)
    .bind(&req.text)
    .bind(&req.deadline)
    .execute(pool.get_ref())
    .await;

    match result {
        Ok(_) => HttpResponse::Ok().json(ApiResponse::success("Homework added")),
        Err(_) => HttpResponse::BadRequest()
            .json(ApiResponse::<()>::error("Failed to add homework")),
    }
}

pub async fn get_homework(
    pool: web::Data<SqlitePool>,
    user_id: web::Path<i64>,
) -> HttpResponse {
    let result = sqlx::query_as::<_, Homework>(
        "SELECT id, user_id, subject, text, deadline FROM homework WHERE user_id = ? ORDER BY deadline ASC"
    )
    .bind(user_id.into_inner())
    .fetch_all(pool.get_ref())
    .await;

    match result {
        Ok(homework) => HttpResponse::Ok().json(ApiResponse::success(homework)),
        Err(_) => HttpResponse::InternalServerError()
            .json(ApiResponse::<()>::error("Failed to fetch homework")),
    }
}

// Health check
pub async fn health_check() -> HttpResponse {
    HttpResponse::Ok().json(HealthResponse {
        status: "ok".to_string(),
        message: "Сервер работает".to_string(),
    })
}

// ==================== Main ====================
#[actix_web::main]
async fn main() -> std::io::Result<()> {
    println!("🚀 Электронный дневник (Rust версия)");
    println!("Инициализация БД...");

    // Создание пула подключений
    let database_url = "sqlite://diary.db";
    let pool = SqlitePoolOptions::new()
        .max_connections(5)
        .connect(database_url)
        .await
        .expect("Failed to create pool");

    // Создание таблиц
    init_database(&pool).await.expect("Failed to initialize database");

    let pool = web::Data::new(pool);

    println!("Запуск сервера на http://0.0.0.0:8080");

    HttpServer::new(move || {
        App::new()
            .app_data(pool.clone())
            .wrap(middleware::Logger::default())
            .wrap(middleware::DefaultHeaders::new())
            // User routes
            .route("/api/users", web::post().to(create_user))
            .route("/api/users/{id}", web::get().to(get_user))
            // Grade routes
            .route("/api/users/{user_id}/grades", web::post().to(add_grade))
            .route("/api/users/{user_id}/grades", web::get().to(get_grades))
            .route("/api/users/{user_id}/grades/statistics", web::get().to(get_statistics))
            // Homework routes
            .route("/api/users/{user_id}/homework", web::post().to(add_homework))
            .route("/api/users/{user_id}/homework", web::get().to(get_homework))
            // Health check
            .route("/api/health", web::get().to(health_check))
    })
    .bind("0.0.0.0:8080")?
    .run()
    .await
}

async fn init_database(pool: &SqlitePool) -> Result<(), sqlx::Error> {
    sqlx::query(
        "CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            class_name TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )"
    )
    .execute(pool)
    .await?;

    sqlx::query(
        "CREATE TABLE IF NOT EXISTS grades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            value TEXT NOT NULL,
            date TEXT NOT NULL,
            comment TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )"
    )
    .execute(pool)
    .await?;

    sqlx::query(
        "CREATE TABLE IF NOT EXISTS homework (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            text TEXT NOT NULL,
            deadline TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )"
    )
    .execute(pool)
    .await?;

    Ok(())
}
