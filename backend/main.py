"""
FastAPI application entry point.

Wires routes, CORS middleware, data initialisation,
and the APScheduler end-of-day absent-marking job.
"""

from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import get_store, ensure_file
import crud
from routes.students import router as student_router
from routes.attendance import router as attendance_router
from routes.stream import router as stream_router
from routes.reports import router as report_router


# ── Data initialisation ──────────────────────────────────────
def init_db():
    """Ensure the data file exists and preload face encodings."""
    ensure_file()
    store = get_store()
    crud.load_all_encodings(store)


# ── Scheduler: mark absent at end of each day ────────────────
scheduler = BackgroundScheduler()


def mark_absent_job():
    """Run at 23:59 daily — mark students without today's check-in as Absent."""
    store = get_store()
    try:
        count = crud.mark_all_absent(store)
        print(f"[Scheduler] Marked {count} student(s) as Absent for today")
    except Exception as e:
        print(f"[Scheduler] Error in absent-marking job: {e}")


# ── Application factory ──────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    scheduler.add_job(mark_absent_job, "cron", hour=23, minute=59)
    scheduler.start()
    yield
    # Shutdown
    scheduler.shutdown()


app = FastAPI(
    title="Face Attendance AI System",
    description="Real-time face recognition attendance for schools/colleges",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ─────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite dev server
        "http://localhost:3000",  # Alternate React port
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register routers ─────────────────────────────────────────
app.include_router(student_router)
app.include_router(attendance_router)
app.include_router(stream_router)
app.include_router(report_router)


# ── Health check ─────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
