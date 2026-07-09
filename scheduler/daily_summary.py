from __future__ import annotations
import logging
import asyncio
from datetime import date
from typing import Optional
from sqlalchemy.orm import Session
from database.connection import SessionLocal
from database.models import Vendor
from handlers.logic import (
    get_today_stats,
    get_cumulative_savings,
    format_amount,
)
from whatsapp.client import send_message

logger = logging.getLogger(__name__)


def build_evening_summary(vendor_name: Optional[str], stats: dict, cumulative_savings: float) -> str:
    """Construit le message de bilan automatique du soir."""
    name_part = f", {vendor_name}" if vendor_name else ""
    return (
        f"🌙 Bilan de ta journée{name_part} !\n\n"
        f"Ventes : {format_amount(stats['ventes'])}\n"
        f"Dépenses : {format_amount(stats['depenses'])}\n"
        f"Profit net : {format_amount(stats['profit'])}\n"
        f"Épargne du jour : {format_amount(stats['epargne_jour'])} 🏦\n\n"
        f"Total épargne cumulée : {format_amount(cumulative_savings)}\n\n"
        f"Continue comme ça ! 💪"
    )


async def send_daily_summaries():
    """
    Envoie le bilan de la journée à tous les vendeurs actifs.
    Appelée automatiquement chaque soir à 20h par APScheduler.
    """
    logger.info(f"Démarrage de l'envoi des bilans quotidiens — {date.today()}")
    db: Session = SessionLocal()

    try:
        vendors = db.query(Vendor).filter(Vendor.is_active == True).all()  # noqa: E712
        logger.info(f"{len(vendors)} vendeur(s) actif(s) trouvé(s).")

        success_count = 0
        error_count = 0

        for vendor in vendors:
            try:
                stats = get_today_stats(db, vendor.id)

                # N'envoyer le bilan que si le vendeur a eu de l'activité aujourd'hui
                if stats["ventes"] == 0 and stats["depenses"] == 0:
                    logger.info(
                        f"Aucune activité aujourd'hui pour {vendor.phone} — bilan ignoré."
                    )
                    continue

                cumulative = get_cumulative_savings(db, vendor.id)
                message = build_evening_summary(vendor.name, stats, cumulative)
                sent = await send_message(to=vendor.phone, body=message)

                if sent:
                    success_count += 1
                    logger.info(f"Bilan envoyé avec succès à {vendor.phone}")
                else:
                    error_count += 1
                    logger.warning(f"Échec de l'envoi du bilan à {vendor.phone}")

            except Exception as e:
                error_count += 1
                logger.error(
                    f"Erreur lors du traitement du bilan pour {vendor.phone} : {e}",
                    exc_info=True,
                )

    except Exception as e:
        logger.error(f"Erreur critique lors de l'envoi des bilans : {e}", exc_info=True)
    finally:
        db.close()

    logger.info(
        f"Bilans quotidiens terminés — Succès : {success_count}, Erreurs : {error_count}"
    )


def run_daily_summaries():
    """Point d'entrée synchrone pour APScheduler (qui n'est pas async-natif)."""
    asyncio.run(send_daily_summaries())
