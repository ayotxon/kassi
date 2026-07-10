from __future__ import annotations
import logging
from datetime import datetime, date
from typing import Optional
from sqlalchemy.orm import Session
from database.connection import SessionLocal
from database.models import Vendor, Transaction, SavingsLog
from handlers.parser import parse_message
from whatsapp.client import send_message
from config import config

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Utilitaires de formatage
# ---------------------------------------------------------------------------

def format_amount(amount: float) -> str:
    """Formate un montant en FCFA avec séparateurs de milliers.
    Ex: 7500 → "7 500 FCFA"
    """
    return f"{int(amount):,}".replace(",", " ") + " FCFA"


def get_or_create_vendor(db: Session, phone: str) -> Vendor:
    """Récupère un vendeur existant ou en crée un nouveau."""
    vendor = db.query(Vendor).filter(Vendor.phone == phone).first()
    if not vendor:
        vendor = Vendor(phone=phone)
        db.add(vendor)
        db.commit()
        db.refresh(vendor)
        logger.info(f"Nouveau vendeur créé : {phone}")
    return vendor


def get_today_stats(db: Session, vendor_id: int) -> dict:
    """Calcule les statistiques du jour pour un vendeur."""
    today = date.today()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())

    transactions = (
        db.query(Transaction)
        .filter(
            Transaction.vendor_id == vendor_id,
            Transaction.created_at >= today_start,
            Transaction.created_at <= today_end,
        )
        .all()
    )

    total_ventes = sum(t.amount for t in transactions if t.type == "vente")
    total_depenses = sum(t.amount for t in transactions if t.type == "depense")
    total_epargne = sum(t.savings_amount for t in transactions if t.type == "vente")
    profit = total_ventes - total_depenses

    return {
        "ventes": total_ventes,
        "depenses": total_depenses,
        "profit": profit,
        "epargne_jour": total_epargne,
    }


def get_cumulative_savings(db: Session, vendor_id: int) -> float:
    """Retourne le total d'épargne cumulée de tous les temps."""
    total = (
        db.query(Transaction)
        .filter(
            Transaction.vendor_id == vendor_id,
            Transaction.type == "vente",
        )
        .all()
    )
    return sum(t.savings_amount for t in total)


def update_savings_log(db: Session, vendor_id: int, amount_saved: float):
    """Met à jour ou crée le journal d'épargne du jour."""
    today = date.today()
    savings_log = (
        db.query(SavingsLog)
        .filter(SavingsLog.vendor_id == vendor_id, SavingsLog.date == today)
        .first()
    )

    cumulative = get_cumulative_savings(db, vendor_id)

    if savings_log:
        savings_log.amount_saved += amount_saved
        savings_log.cumulative_total = cumulative
    else:
        savings_log = SavingsLog(
            vendor_id=vendor_id,
            date=today,
            amount_saved=amount_saved,
            cumulative_total=cumulative,
        )
        db.add(savings_log)

    db.commit()


# ---------------------------------------------------------------------------
# Réponses formatées
# ---------------------------------------------------------------------------

def build_daily_summary_line(stats: dict) -> str:
    """Ligne de résumé compact pour les confirmations de transaction."""
    return (
        f"Aujourd'hui : Ventes {format_amount(stats['ventes'])} | "
        f"Dépenses {format_amount(stats['depenses'])} | "
        f"Profit {format_amount(stats['profit'])}"
    )


def build_vente_response(amount: float, savings: float, stats: dict) -> str:
    return (
        f"✅ Vente de {format_amount(amount)} enregistrée !\n"
        f"💰 Épargne mise de côté : {format_amount(savings)}\n\n"
        f"{build_daily_summary_line(stats)}"
    )


def build_depense_response(amount: float, note: Optional[str], stats: dict) -> str:
    note_str = f" ({note})" if note else ""
    return (
        f"📝 Dépense de {format_amount(amount)} notée{note_str}\n\n"
        f"{build_daily_summary_line(stats)}"
    )


def build_solde_response(stats: dict, cumulative_savings: float) -> str:
    return (
        f"📊 Ton bilan du jour\n\n"
        f"Ventes : {format_amount(stats['ventes'])}\n"
        f"Dépenses : {format_amount(stats['depenses'])}\n"
        f"Profit net : {format_amount(stats['profit'])}\n"
        f"Épargne mise de côté : {format_amount(stats['epargne_jour'])} 🏦\n\n"
        f"Total épargne cumulée : {format_amount(cumulative_savings)}"
    )


def build_historique_response(transactions: list) -> str:
    if not transactions:
        return "📋 Aucune transaction enregistrée pour le moment."

    lines = ["📋 Tes 10 dernières transactions :\n"]
    for t in transactions:
        date_str = t.created_at.strftime("%d/%m %H:%M")
        if t.type == "vente":
            lines.append(f"• {date_str} — Vente {format_amount(t.amount)}")
        else:
            note_str = f" ({t.note})" if t.note else ""
            lines.append(f"• {date_str} — Dépense {format_amount(t.amount)}{note_str}")

    return "\n".join(lines)


def build_epargne_response(cumulative_savings: float, stats: dict) -> str:
    return (
        f"🏦 Ton épargne\n\n"
        f"Épargne aujourd'hui : {format_amount(stats['epargne_jour'])}\n"
        f"Total cumulé : {format_amount(cumulative_savings)}\n\n"
        f"Chaque vente met automatiquement 5% de côté pour toi 💪"
    )


def build_aide_response() -> str:
    return (
        "🤖 *Kassi — Commandes*\n\n"
        "💰 *Vente* : 2500  ou  +2500\n\n"
        "📝 *Dépense* : -1000  ou  -1000 tomates\n\n"
        "📊 *s* → bilan du jour\n"
        "📋 *h* → historique\n"
        "🏦 *e* → épargne cumulée\n"
        "📄 *rapport* → PDF semaine\n"
        "   rapport mois | rapport hier\n"
        "💸 *verser 5000* → confirme un virement d'épargne\n"
        "↩️ *annuler* → annule la dernière transaction\n"
        "❓ *a* → ce menu"
    )


def build_nom_response(name: str) -> str:
    return f"👋 Bonjour {name} ! Ton nom a été enregistré. Bienvenue sur Kassi !"


def build_inconnu_response() -> str:
    return (
        "❓ Je n'ai pas compris ce message.\n\n"
        + build_aide_response()
    )


# ---------------------------------------------------------------------------
# Point d'entrée principal
# ---------------------------------------------------------------------------

async def handle_message(phone: str, text: str):
    """
    Traite un message entrant et envoie la réponse appropriée au vendeur.
    """
    command = parse_message(text)
    db: Session = SessionLocal()

    try:
        vendor = get_or_create_vendor(db, phone)
        response = ""

        if command.type == "vente":
            savings = command.amount * config.SAVINGS_RATE
            transaction = Transaction(
                vendor_id=vendor.id,
                type="vente",
                amount=command.amount,
                savings_amount=savings,
            )
            db.add(transaction)
            db.commit()
            update_savings_log(db, vendor.id, savings)
            stats = get_today_stats(db, vendor.id)
            cumulative = get_cumulative_savings(db, vendor.id)
            response = build_vente_response(command.amount, savings, stats)

            # Alerte seuil d'épargne
            if cumulative >= config.SAVINGS_THRESHOLD:
                prev_cumul = cumulative - savings
                if prev_cumul < config.SAVINGS_THRESHOLD:
                    response += (
                        f"\n\n🎉 *Félicitations !* Tu as atteint {format_amount(cumulative)} d'épargne !\n"
                        f"C'est le moment de les mettre de côté sur ton Flooz/T-Money.\n"
                        f"Quand c'est fait, tape : *verser {int(cumulative)}*"
                    )

            logger.info(
                f"Vente enregistrée pour {phone} : {format_amount(command.amount)} "
                f"(épargne : {format_amount(savings)})"
            )

        elif command.type == "depense":
            transaction = Transaction(
                vendor_id=vendor.id,
                type="depense",
                amount=command.amount,
                note=command.note,
                savings_amount=0.0,
            )
            db.add(transaction)
            db.commit()
            stats = get_today_stats(db, vendor.id)
            response = build_depense_response(command.amount, command.note, stats)
            logger.info(f"Dépense enregistrée pour {phone} : {format_amount(command.amount)}")

        elif command.type == "solde":
            stats = get_today_stats(db, vendor.id)
            cumulative = get_cumulative_savings(db, vendor.id)
            response = build_solde_response(stats, cumulative)

        elif command.type == "historique":
            transactions = (
                db.query(Transaction)
                .filter(Transaction.vendor_id == vendor.id)
                .order_by(Transaction.created_at.desc())
                .limit(10)
                .all()
            )
            response = build_historique_response(transactions)

        elif command.type == "epargne":
            cumulative = get_cumulative_savings(db, vendor.id)
            stats = get_today_stats(db, vendor.id)
            response = build_epargne_response(cumulative, stats)

        elif command.type == "rapport":
            from reports.pdf_generator import generate_rapport
            period = command.note or "semaine"
            try:
                filename = generate_rapport(db, vendor, period)
                url = f"{config.BASE_URL}/rapport/{filename}"
                labels = {"semaine": "7 derniers jours", "mois": "ce mois", "hier": "hier", "jour": "aujourd'hui"}
                response = (
                    f"📄 Ton rapport ({labels.get(period, period)}) est prêt !\n\n"
                    f"👉 {url}\n\n"
                    f"_(Lien valable 24h)_"
                )
            except RuntimeError as e:
                response = f"⚠️ {e}"
            except Exception as e:
                logger.error(f"Erreur génération PDF pour {phone} : {e}", exc_info=True)
                response = "⚠️ Impossible de générer le rapport pour le moment."

        elif command.type == "verser":
            cumulative = get_cumulative_savings(db, vendor.id)
            response = (
                f"✅ Virement d'épargne de {format_amount(command.amount)} confirmé !\n\n"
                f"💪 Bravo ! Tu construis ton avenir.\n"
                f"Épargne totale constituée : {format_amount(cumulative)}"
            )
            logger.info(f"Virement épargne confirmé pour {phone} : {format_amount(command.amount)}")

        elif command.type == "annuler":
            last = (
                db.query(Transaction)
                .filter(Transaction.vendor_id == vendor.id)
                .order_by(Transaction.created_at.desc())
                .first()
            )
            if last:
                montant = format_amount(last.amount)
                type_str = "Vente" if last.type == "vente" else "Dépense"
                db.delete(last)
                db.commit()
                stats = get_today_stats(db, vendor.id)
                response = (
                    f"↩️ {type_str} de {montant} annulée.\n\n"
                    f"{build_daily_summary_line(stats)}"
                )
                logger.info(f"Transaction annulée pour {phone} : {type_str} {montant}")
            else:
                response = "Aucune transaction à annuler."

        elif command.type == "aide":
            response = build_aide_response()

        elif command.type == "nom":
            vendor.name = command.name
            db.commit()
            response = build_nom_response(command.name)
            logger.info(f"Nom enregistré pour {phone} : {command.name}")

        else:
            response = build_inconnu_response()

    except Exception as e:
        logger.error(f"Erreur lors du traitement du message de {phone} : {e}", exc_info=True)
        response = "⚠️ Une erreur s'est produite. Réessaie dans un instant."
    finally:
        db.close()

    await send_message(to=phone, body=response)
