# API для системы авторизации пользователей

Курсовая работа по теме **«Разработка и тестирование API для системы авторизации пользователей»**.

REST API для регистрации, аутентификации (JWT) и управления профилем. Включает автоматизированные тесты (Pytest) и клиентский интерфейс для демонстрации работы.

## Стек технологий

- **Backend:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), asyncpg
- **База данных:** PostgreSQL 15
- **Безопасность:** JWT (python-jose), хеширование Bcrypt (passlib)
- **Тестирование:** pytest, pytest-asyncio, httpx, aiosqlite
- **Инфраструктура:** Docker, Docker Compose
- **Frontend:** HTML, CSS, Vanilla JavaScript

## Структура проекта

```text
Coursework/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py        # Зависимости (проверка JWT)
│   │   │   └── v1/
│   │   │       ├── auth.py    # Эндпоинты /register и /login
│   │   │       └── users.py   # Эндпоинты /me и /change-password
│   │   ├── core/
│   │   │   ├── config.py      # Настройки (Pydantic Settings, чтение .env)
│   │   │   └── security.py    # JWT и хеширование паролей
│   │   ├── crud/
│   │   │   └── user.py        # Функции работы с БД
│   │   ├── db/
│   │   │   ├── base.py        # DeclarativeBase для моделей
│   │   │   ├── init_db.py     # Создание таблиц при старте
│   │   │   └── session.py     # Асинхронный движок и сессии
│   │   ├── models/
│   │   │   └── user.py        # SQLAlchemy-модель User
│   │   ├── schemas/
│   │   │   ├── token.py       # Схема Token
│   │   │   └── user.py        # Схемы UserCreate, UserUpdate, UserResponse
│   │   ├── __init__.py
│   │   └── main.py            # Точка входа FastAPI
│   ├── tests/
│   │   ├── conftest.py        # Фикстуры (SQLite in-memory, AsyncClient)
│   │   ├── test_auth.py       # Тесты регистрации и входа
│   │   ├── test_security.py   # Тесты JWT и хеширования
│   │   └── test_users.py      # Тесты профиля и смены пароля
│   ├── pytest.ini             # Настройки Pytest
│   └── requirements.txt
├── deploy/
│   ├── .env.example           # Шаблон переменных окружения
│   ├── Dockerfile
│   └── docker-compose.yaml
└── frontend/
    ├── index.html
    ├── script.js
    └── styles.css
```

## Запуск через Docker Compose (рекомендуется)

### 1. Подготовка переменных окружения

Скопируйте шаблон и заполните значения:

```bash
cp deploy/.env.example deploy/.env
```

Откройте `deploy/.env` и укажите свои данные:

```env
PROJECT_NAME="Coursework Auth API"
SECRET_KEY="super_secret_key_change_me_in_production_1234567890"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=30

POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=coursework

POSTGRES_HOST=localhost
POSTGRES_PORT=5433
```

### 2. Запуск контейнеров

```bash
cd deploy
docker-compose up --build
```

Что произойдет:
- Поднимется контейнер `coursework_db` (PostgreSQL 15).
- Поднимется контейнер `coursework_backend` (FastAPI).
- Скрипт `init_db.py` создаст таблицы в БД.
- Запустится `uvicorn` на порту `8000`.

### 3. Проверка работоспособности

- Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Health-check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

### 4. Остановка контейнеров

```bash
docker-compose down -v
```

Флаг `-v` удаляет volume с данными PostgreSQL (чистая БД при следующем запуске).

## Локальный запуск (без Docker)

### 1. Установка зависимостей

```bash
cd backend
python -m venv .venv

# Windows:
.venv\Scripts\activate

# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
python -m pip install -r requirements.txt
```

### 2. Настройка переменных окружения

Создайте файл `.env` в папке `deploy/` (или скопируйте `.env.example`). Убедитесь, что PostgreSQL запущен и в `.env` указаны актуальные `POSTGRES_HOST` и `POSTGRES_PORT`.

### 3. Инициализация БД и запуск сервера

```bash
cd backend
python -m app.db.init_db
uvicorn app.main:app --reload
```

Сервер будет доступен по адресу: [http://127.0.0.1:8000](http://127.0.0.1:8000)

## Запуск автотестов

Тесты используют изолированную in-memory БД SQLite (`aiosqlite`) и не требуют запущенного PostgreSQL:

```bash
cd backend
pytest -v
```

```bash
cd deploy
docker-compose run --rm backend pytest -v
```

Ожидаемый результат: **18 passed** за ~7 секунд.

## Основные эндпоинты API

| Метод | Путь | Описание | Коды ответов |
|-------|------|----------|--------------|
| POST | `/auth/register` | Регистрация нового пользователя | 201, 400 (дубликат email), 422 |
| POST | `/auth/login` | Вход по email/паролю, выдача JWT | 200, 401 (неверные данные), 403 (неактивен) |
| GET | `/users/me` | Получение профиля текущего пользователя | 200, 401 |
| PATCH | `/users/me` | Обновление username и/или email | 200, 400 (email занят), 401 |
| POST | `/users/change-password` | Смена пароля с проверкой старого | 204, 400, 401 |
| GET | `/health` | Проверка работоспособности сервиса | 200 |

## Безопасность

- Пароли хешируются **Bcrypt** (с солью, адаптивная сложность).
- JWT подписывается HS256 секретным ключом, срок жизни — 30 минут.
- В ответах API **никогда** не возвращается `hashed_password`.
- Защищённые эндпоинты требуют JWT в заголовке `Authorization: Bearer <token>`.
- Валидация входных данных через Pydantic (длина пароля, формат email).

