# Face Attendance AI System

A production-ready face recognition attendance system for schools and colleges.

## Features

- Real-time face detection and recognition via webcam
- Anti-spoofing (liveness) detection
- Automatic attendance marking with Late/Early Leave/Absent logic
- Daily absent-marking scheduler
- Modern React dashboard with charts and live feed
- CSV and PDF report generation
- Configurable school schedules

## Prerequisites

| Component | Version |
|---|---|
| Python | 3.10+ |
| Node.js | 18+ |
| Database | PostgreSQL 14+ or MySQL 8+ |

---

## Quick Start

### 1. Clone & configure

```bash
cd face_attendance_system
cp .env.example .env
# Edit .env with your database credentials and preferences
```

### 2. Backend setup

```bash
cd backend
python -m venv venv
# macOS / Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Database

Install PostgreSQL locally (see [postgres.org](https://www.postgresql.org/download/)) and create the database:

```sql
CREATE DATABASE face_attendance;
```

Then create a `.env` file with your connection details:

```env
DB_TYPE=postgresql
DB_HOST=localhost
DB_PORT=5432
DB_NAME=face_attendance
DB_USER=admin
DB_PASSWORD=yourpassword
```

Tables are created automatically on first backend start via SQLAlchemy's `create_all`.

### 4. Start the backend

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

API docs available at `http://localhost:8000/docs`.

### 5. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

The dashboard opens at `http://localhost:5173`.

---

## .env Configuration Guide

| Variable | Description | Default |
|---|---|---|
| `DB_TYPE` | `postgresql` or `mysql` | `postgresql` |
| `DB_HOST` | Database host | `localhost` |
| `DB_PORT` | Database port | `5432` |
| `DB_NAME` | Database name | `face_attendance` |
| `DB_USER` | Database username | `admin` |
| `DB_PASSWORD` | Database password | `yourpassword` |
| `SCHOOL_START_TIME` | Official school start | `08:30` |
| `LATE_THRESHOLD` | After this time = Late | `09:00` |
| `EARLY_LEAVE_THRESHOLD` | Leave before this = Early Leave | `15:00` |
| `CAMERA_INDEX` | Which webcam index to use | `0` |
| `FACE_MATCH_THRESHOLD` | Max distance for a match (lower = stricter) | `0.5` |
| `LIVENESS_THRESHOLD` | Min liveness confidence (0-1) | `0.85` |
| `PROCESS_EVERY_N_FRAMES` | Process every Nth frame (performance) | `3` |

---

## Registering Students

1. Navigate to **Students** page in the dashboard
2. Click **"+ Register Student"**
3. Fill in: Name, Roll Number, Class, Section, Email
4. Upload **at least 5 clear face photos** (front-facing, good lighting)
5. Click **Register** — the system automatically:
   - Detects faces in all photos
   - Computes individual face encodings (128-dimensional vectors)
   - Averages them for a robust single encoding
   - Stores the result in the database

---

## Daily Attendance Flow

1. Go to **Live Feed** page
2. Click **"Start Camera"**
3. The system continuously:
   - Captures frames from the webcam
   - Detects faces and matches them against the database
   - Verifies liveness (anti-spoofing)
   - Auto-marks attendance with timestamp and status
4. A daily cron job at **23:59** marks remaining students as **Absent**

### Attendance Status Logic

| Time Window | Status |
|---|---|
| Before `SCHOOL_START_TIME` | Present |
| `SCHOOL_START_TIME` → `LATE_THRESHOLD` | Present |
| After `LATE_THRESHOLD` | Late |
| Check-out before `EARLY_LEAVE_THRESHOLD` | Early Leave |
| No check-in by end of day | Absent |

---

## Architecture

```
┌─────────────┐      HTTP      ┌──────────────┐     SQL     ┌────────────┐
│  React UI   │ ◄──────────► │  FastAPI     │ ◄───────► │ PostgreSQL │
│  (Vite)     │              │  Backend     │          │  / MySQL   │
│  :5173      │              │  :8000       │          │            │
└─────────────┘              └──────┬───────┘          └────────────┘
                                    │
                              ┌─────▼──────┐
                              │   Webcam   │
                              │  (OpenCV)  │
                              └────────────┘
```

### Key Components

| File | Purpose |
|---|---|
| `backend/face_engine.py` | Face detection, encoding, and matching |
| `backend/anti_spoof.py` | Liveness detection (Silent-Face-Anti-Spoofing) |
| `backend/attendance.py` | Attendance marking orchestration |
| `backend/routes/stream.py` | MJPEG stream + camera control |
| `backend/reports.py` | CSV and PDF report generation |
| `backend/main.py` | FastAPI entry point with scheduler |

---

## Troubleshooting

**"Camera not found"**
- Change `CAMERA_INDEX` in `.env` (try `1`, `2`, etc.)
- Ensure no other application is using the webcam
- Check OS camera permissions

**"No face detected in photos"**
- Use well-lit, front-facing photos
- Ensure the face fills most of the frame
- Upload at least 5 photos for robust encoding

**Slow performance**
- Increase `PROCESS_EVERY_N_FRAMES` (e.g., `5`) to skip more frames
- Use a CPU with multiple cores for OpenCV

**Anti-spoofing always passes**
- The heuristic fallback is development-only
- For production, download pre-trained MiniFASNetV2 weights and set `LIVENESS_MODEL_PATH` in `.env`
