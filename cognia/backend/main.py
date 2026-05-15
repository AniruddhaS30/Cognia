from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from routes import alert, analysis, report, session, synthetic, voice

app = FastAPI(
    title="Cognia API",
    description="Voice-first early cognitive decline monitoring backend for the Zynex hackathon.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/")
def root() -> dict:
    return {
        "name": "Cognia",
        "status": "running",
        "day": 1,
        "message": "Backend foundation ready. Use /docs for API exploration.",
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


app.include_router(session.router)
app.include_router(analysis.router)
app.include_router(report.router)
app.include_router(alert.router)
app.include_router(synthetic.router)
app.include_router(voice.router)
