import os
import logging
import pytz
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from config import config
from database.connection import init_db
from whatsapp.webhook import router as webhook_router
from scheduler.daily_summary import run_daily_summaries

# ---------------------------------------------------------------------------
# Configuration des logs
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Planificateur de tâches
# ---------------------------------------------------------------------------
scheduler = BackgroundScheduler(timezone=pytz.timezone(config.TIMEZONE))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestion du cycle de vie de l'application FastAPI."""
    # Démarrage
    logger.info("Démarrage de Kassi — Caisse simple pour vendeurs informels 🌍")
    init_db()

    # Planification du bilan quotidien
    scheduler.add_job(
        run_daily_summaries,
        trigger=CronTrigger(hour=config.DAILY_SUMMARY_HOUR, minute=0),
        id="bilan_quotidien",
        name="Bilan quotidien à 20h",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        f"Planificateur démarré — bilan automatique à {config.DAILY_SUMMARY_HOUR}h00 "
        f"(fuseau : {config.TIMEZONE})"
    )

    yield

    # Arrêt
    scheduler.shutdown(wait=False)
    logger.info("Kassi arrêté proprement.")


# ---------------------------------------------------------------------------
# Application FastAPI
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Kassi",
    description="Bot WhatsApp de caisse simple pour vendeurs informels en Afrique de l'Ouest.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(webhook_router)


@app.get("/")
async def root():
    return {"status": "Kassi est en ligne 🟢", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/rapport/{filename}")
async def serve_rapport(filename: str):
    """Sert un rapport PDF généré à la demande."""
    if not filename.endswith(".pdf") or "/" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Nom de fichier invalide.")
    filepath = os.path.join("/tmp/kassi_reports", filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Rapport introuvable ou expiré.")
    return FileResponse(
        filepath,
        media_type="application/pdf",
        filename="kassi_rapport.pdf",
    )


# ---------------------------------------------------------------------------
# Lancement direct
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info",
    )
