# Task Manager — FastAPI + SQLite + JWT

A full-stack personal task management web application built with Python and FastAPI on the backend, SQLite3 for data storage, JWT-based authentication, and a plain HTML/Bootstrap/JavaScript frontend. Developed as a laboratory project for TWA.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Local Development](#local-development)
- [Environment Variables](#environment-variables)
- [API Reference](#api-reference)
- [Frontend Guide](#frontend-guide)
- [Deployment to Render.com](#deployment-to-rendercom)
- [Security Notes](#security-notes)
- [Known Limitations](#known-limitations)

---

## Features

- **User registration** with email and password validation
- **JWT authentication** — secure token-based login, no sessions
- **Personal task management** — each user sees only their own tasks
- **Full CRUD** — create, read, update, delete tasks
- **Quick complete** endpoint — mark a task as done with one click
- **Filter** — show only unfinished tasks
- **Responsive frontend** — Bootstrap 5, no build step required
- **XSS-safe rendering** — user content inserted via DOM `textContent` API
- **Environment-variable-driven** configuration (`.env` locally, Render env vars in production)

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI |
| Validation | Pydantic v2 |
| Database | SQLite3 (built-in) |
| Auth tokens | PyJWT |
| Password hashing | passlib + bcrypt |
| Frontend | HTML5, Bootstrap 5 (CDN), Vanilla JS |
| Token storage | `localStorage` |
| Env config | python-dotenv |
| Deployment | Render.com |

---

## Project Structure

```
fastapi-task-manager/
├── main.py               # FastAPI app — all backend logic
├── requirements.txt      # Python dependencies
├── render.yaml           # Render.com deployment config
├── README.md             # This file
├── .gitignore            # Excludes .env, *.db, venv/, __pycache__/
├── .env                  # Local environment variables (NOT committed)
└── static/
    └── index.html        # Single-page frontend
```

**Files that must NOT be committed to GitHub:**
- `.env` — contains your local secret key
- `sarcini.db` — local database file
- `venv/` / `.venv/` — virtual environment

---

## Local Development

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/fastapi-task-manager.git
cd fastapi-task-manager
```

### 2. Create and activate a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root (copy the example below):

```env
SECRET_KEY=local-development-secret-key
ALGORITHM=HS256
EXPIRARE_TOKEN_MINUTE=30
DATABASE_PATH=sarcini.db
```

> **Important:** Use a strong random value for `SECRET_KEY` in production. Never commit this file.

### 5. Run the application

```bash
uvicorn main:app --reload
```

The app starts on **http://127.0.0.1:8000**.

### 6. Open in browser

| URL | Description |
|-----|-------------|
| http://127.0.0.1:8000 | Frontend application |
| http://127.0.0.1:8000/docs | Swagger UI — interactive API docs |
| http://127.0.0.1:8000/redoc | ReDoc API documentation |

The SQLite database file (`sarcini.db`) is automatically created on first startup.

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Secret used to sign JWT tokens | `change-me-in-production` |
| `ALGORITHM` | JWT signing algorithm | `HS256` |
| `EXPIRARE_TOKEN_MINUTE` | Token lifetime in minutes | `30` |
| `DATABASE_PATH` | Path to the SQLite database file | `sarcini.db` |

On **Render.com**, `SECRET_KEY` is auto-generated per deployment via `generateValue: true` in `render.yaml`, and `DATABASE_PATH` is set to `/tmp/sarcini.db`.

---

## API Reference

### Public Endpoints

#### Register a new user

```
POST /inregistrare
Content-Type: application/json
```

Request body:
```json
{
  "email": "user@example.com",
  "parola": "password123"
}
```

Successful response (201 Created):
```json
{
  "mesaj": "Utilizatorul user@example.com a fost înregistrat cu succes."
}
```

Error responses:
- `400 Bad Request` — email already registered
- `422 Unprocessable Entity` — validation failed (email format, password length, etc.)

---

#### Authenticate (login)

```
POST /autentificare
Content-Type: application/x-www-form-urlencoded
```

Form fields:
```
username=user@example.com
password=password123
```

Successful response (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

Error responses:
- `401 Unauthorized` — invalid credentials

---

### Protected Task Endpoints

All protected endpoints require the header:
```
Authorization: Bearer <access_token>
```

Returns `401 Unauthorized` if the token is missing, invalid, or expired.

---

#### List tasks

```
GET /sarcini
GET /sarcini?doar_nefinalizate=true
```

Returns all tasks of the current user. With `doar_nefinalizate=true`, returns only tasks where `finalizata = 0`.

Response (200 OK):
```json
[
  {
    "id": 1,
    "titlu": "Prepare laboratory project",
    "descriere": "Finish FastAPI task manager and deploy it",
    "finalizata": 0,
    "utilizator_id": 1
  }
]
```

---

#### Get single task

```
GET /sarcini/{sarcina_id}
```

Response (200 OK): task object (same structure as above)

Error: `404 Not Found` if task does not exist or belongs to another user.

---

#### Create task

```
POST /sarcini
Content-Type: application/json
```

Request body:
```json
{
  "titlu": "My new task",
  "descriere": "Optional description"
}
```

Response (201 Created): created task object

---

#### Update task

```
PUT /sarcini/{sarcina_id}
Content-Type: application/json
```

All fields are optional. Only provided fields are updated.

Request body (partial example):
```json
{
  "titlu": "Updated title"
}
```

Response (200 OK): updated task object

---

#### Mark task as completed

```
PATCH /sarcini/{sarcina_id}/finalizeaza
```

Sets `finalizata = 1` for the specified task.

Response (200 OK): updated task object

---

#### Delete task

```
DELETE /sarcini/{sarcina_id}
```

Response (200 OK):
```json
{
  "mesaj": "Sarcina cu ID-ul 1 a fost ștearsă."
}
```

---

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Resource created |
| 400 | Bad request (e.g. duplicate email) |
| 401 | Unauthorized (bad/missing/expired token or wrong credentials) |
| 404 | Not found (task doesn't exist or belongs to another user) |
| 422 | Validation error (invalid input format) |
| 500 | Internal server error |

---

## Frontend Guide

The frontend is a single HTML page served at `/`. No build step, no framework — just Bootstrap 5 via CDN and vanilla JavaScript.

### Authentication flow

1. **Register** — fill in email + password, submit. On success, a confirmation message is shown and the login form opens automatically.
2. **Login** — fill in email + password, submit. The JWT token is saved to `localStorage`. The task dashboard is displayed.
3. **Auto-login** — on page refresh, if a valid (non-expired) token exists in `localStorage`, the dashboard is shown immediately without requiring re-login.
4. **Logout** — the token is removed from `localStorage` and the auth forms are shown.

### Task management

| Action | How |
|--------|-----|
| Add task | Fill title (required) + description (optional), click "Adaugă sarcină" |
| Edit task | Click "Editează" on a task card, modify fields, click "Salvează" |
| Complete task | Click "✓ Finalizează" — task card becomes dimmed |
| Delete task | Click "Șterge" — confirmation dialog appears |
| Filter unfinished | Toggle the checkbox "Arată doar sarcinile nefinalizate" |

### Security

User-provided content (task titles, descriptions) is rendered using the DOM `textContent` API — never via `innerHTML`. This prevents XSS injection attacks.

---

## Deployment to Render.com

### Prerequisites

- A [GitHub](https://github.com) account
- A [Render.com](https://render.com) account (free tier is sufficient)
- The project pushed to a **public** GitHub repository

### Step-by-step

1. **Push to GitHub**

   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/<your-username>/fastapi-task-manager.git
   git push -u origin main
   ```

   > Make sure `.env` and `sarcini.db` are listed in `.gitignore` and are NOT pushed.

2. **Create a Render service**

   - Go to [Render Dashboard](https://dashboard.render.com/) → **New** → **Web Service**
   - Connect your GitHub account and select the repository
   - Render will detect `render.yaml` automatically if you use **Blueprint** (New → Blueprint), or you can configure manually:
     - **Build Command:** `pip install -r requirements.txt`
     - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
     - **Environment:** Python

3. **Configure environment variables** (if not using Blueprint)

   In the Render service settings → **Environment**, add:

   | Key | Value |
   |-----|-------|
   | `SECRET_KEY` | Generate a random string (e.g., `openssl rand -hex 32`) |
   | `ALGORITHM` | `HS256` |
   | `EXPIRARE_TOKEN_MINUTE` | `30` |
   | `DATABASE_PATH` | `/tmp/sarcini.db` |

4. **Deploy**

   Click **Create Web Service**. Render will install dependencies and start the app. After a minute or two, your app will be live at:
   ```
   https://<your-service-name>.onrender.com
   ```

5. **Verify**

   - Open the public URL — the frontend should load.
   - Test registration, login, and task operations.

> **Note:** Render's free tier uses ephemeral storage. The SQLite database at `/tmp/sarcini.db` is reset when the service restarts or is redeployed. For persistent storage on Render, a PostgreSQL add-on would be needed.

---

## Security Notes

- **Passwords** are never stored in plain text. bcrypt hashing via `passlib` is used.
- **JWT tokens** are signed with `SECRET_KEY`, include the user email in the `sub` claim, and carry an expiration timestamp.
- **Authorization** — every task query is filtered by `utilizator_id = current_user.id`. Users cannot access or modify each other's tasks.
- **Secret key** — loaded from environment variables. Never hardcoded. Never committed to Git.
- **XSS prevention** — the frontend uses `textContent` and DOM element creation instead of `innerHTML` for all user-generated content.

---

## Known Limitations

These limitations are acceptable for the scope of a laboratory project:

- SQLite on Render free tier is not persistent across deployments
- No password reset or email verification
- No role-based access control
- No refresh token mechanism
- No pagination for large task lists
- No automated test suite
- No rate limiting on authentication endpoints
- Bootstrap loaded from CDN (requires internet connection)

---

## License

This project is developed for educational purposes as part of TWA laboratory work.


## Examples

![Application example](./img/i1.png)


![Application example](./img/i2.png)