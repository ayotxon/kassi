from __future__ import annotations
import os
import uuid
import logging
from datetime import datetime, date, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from database.models import Vendor, Transaction

logger = logging.getLogger(__name__)

REPORTS_DIR = "/tmp/kassi_reports"
os.makedirs(REPORTS_DIR, exist_ok=True)

# Caractères hors latin-1 courants → remplacements sûrs
_UNICODE_REPLACEMENTS = {
    "—": "-",   # — tiret cadratin
    "–": "-",   # – tiret demi-cadratin
    "→": ">",   # →
    "←": "<",   # ←
    "’": "'",   # '
    "‘": "'",   # '
    "“": '"',   # "
    "”": '"',   # "
    "…": "...", # …
}

def safe(text: str) -> str:
    """Remplace les caractères hors latin-1 pour la compatibilité fpdf2/Helvetica."""
    for char, replacement in _UNICODE_REPLACEMENTS.items():
        text = text.replace(char, replacement)
    return text


def fmt_amount(amount: float) -> str:
    return f"{int(amount):,}".replace(",", " ") + " FCFA"


def get_period_range(period: str) -> tuple[date, date, str]:
    """Retourne (start_date, end_date, label) selon la période demandée."""
    today = date.today()
    if period == "mois":
        start = today.replace(day=1)
        label = today.strftime("%B %Y").capitalize()
    elif period == "hier":
        start = today - timedelta(days=1)
        today = start
        label = f"Hier ({start.strftime('%d/%m/%Y')})"
    elif period == "jour":
        start = today
        label = f"Aujourd'hui ({today.strftime('%d/%m/%Y')})"
    else:  # semaine (défaut)
        start = today - timedelta(days=6)
        label = f"{start.strftime('%d/%m')} > {today.strftime('%d/%m/%Y')}"
    return start, today, label


def generate_rapport(db: Session, vendor: Vendor, period: str = "semaine") -> str:
    """
    Génère un PDF de rapport de ventes pour un vendeur.
    Retourne le nom du fichier généré dans REPORTS_DIR.
    """
    try:
        from fpdf import FPDF
    except ImportError:
        raise RuntimeError("fpdf2 n'est pas installé. Lance : pip install fpdf2")

    start_date, end_date, period_label = get_period_range(period)

    # Récupérer les transactions
    start_dt = datetime.combine(start_date, datetime.min.time())
    end_dt = datetime.combine(end_date, datetime.max.time())

    transactions = (
        db.query(Transaction)
        .filter(
            Transaction.vendor_id == vendor.id,
            Transaction.created_at >= start_dt,
            Transaction.created_at <= end_dt,
        )
        .order_by(Transaction.created_at.desc())
        .all()
    )

    # Calculs
    ventes = [t for t in transactions if t.type == "vente"]
    depenses = [t for t in transactions if t.type == "depense"]
    total_ventes = sum(t.amount for t in ventes)
    total_depenses = sum(t.amount for t in depenses)
    total_epargne = sum(t.savings_amount for t in ventes)
    profit = total_ventes - total_depenses

    # ── Construction du PDF ────────────────────────────────────────────────
    pdf = FPDF()
    pdf.set_margins(15, 15, 15)
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=20)

    # En-tête vert Kassi
    pdf.set_fill_color(22, 163, 74)   # vert
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 22)
    pdf.cell(0, 16, "KASSI", fill=True, align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 10)
    pdf.set_fill_color(34, 197, 94)
    pdf.cell(0, 8, "Caisse simple pour vendeurs informels", fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    # Infos vendeur
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "B", 12)
    vendor_name = vendor.name or vendor.phone
    pdf.cell(0, 7, safe(f"Vendeur : {vendor_name}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, safe(f"Periode : {period_label}"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, safe(f"Genere le : {datetime.now().strftime('%d/%m/%Y a %H:%M')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    # ── Résumé ─────────────────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(0, 8, "RÉSUMÉ", new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(22, 163, 74)
    pdf.set_line_width(0.5)
    pdf.line(15, pdf.get_y(), 195, pdf.get_y())
    pdf.ln(4)

    summary_rows = [
        ("Total ventes",        fmt_amount(total_ventes),    (22, 163, 74)),
        ("Total dépenses",      fmt_amount(total_depenses),  (220, 38, 38)),
        ("Profit net",          fmt_amount(profit),          (37, 99, 235)),
        ("Épargne constituée",  fmt_amount(total_epargne),   (124, 58, 237)),
    ]

    for label, value, color in summary_rows:
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(100, 9, label)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(*color)
        pdf.cell(80, 9, value, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(8)

    # ── Détail des transactions ────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(0, 8, f"DÉTAIL DES TRANSACTIONS ({len(transactions)})", new_x="LMARGIN", new_y="NEXT")
    pdf.line(15, pdf.get_y(), 195, pdf.get_y())
    pdf.ln(4)

    if transactions:
        # En-tête tableau
        pdf.set_fill_color(243, 244, 246)
        pdf.set_text_color(80, 80, 80)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(38, 8, "Date / Heure", fill=True, border=0)
        pdf.cell(28, 8, "Type",         fill=True, border=0)
        pdf.cell(52, 8, "Montant",      fill=True, border=0, align="R")
        pdf.cell(62, 8, "Note",         fill=True, border=0, new_x="LMARGIN", new_y="NEXT")

        for i, t in enumerate(transactions):
            bg = (252, 252, 252) if i % 2 == 0 else (255, 255, 255)
            pdf.set_fill_color(*bg)
            pdf.set_font("Helvetica", "", 9)

            date_str   = t.created_at.strftime("%d/%m %H:%M")
            type_str   = "Vente" if t.type == "vente" else "Dépense"
            amount_str = fmt_amount(t.amount)
            note_str   = safe((t.note or "")[:28])

            color = (22, 163, 74) if t.type == "vente" else (220, 38, 38)
            pdf.set_text_color(*color)
            pdf.cell(38, 7, date_str,   fill=True, border=0)
            pdf.cell(28, 7, type_str,   fill=True, border=0)
            pdf.cell(52, 7, amount_str, fill=True, border=0, align="R")
            pdf.set_text_color(80, 80, 80)
            pdf.cell(62, 7, note_str,   fill=True, border=0, new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(150, 150, 150)
        pdf.cell(0, 8, "Aucune transaction sur cette période.", new_x="LMARGIN", new_y="NEXT")

    # Footer
    pdf.ln(12)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(180, 180, 180)
    pdf.cell(0, 6, safe("Kassi - votre caisse numerique"), align="C", new_x="LMARGIN", new_y="NEXT")

    # Sauvegarde
    filename = f"{uuid.uuid4().hex}.pdf"
    filepath = os.path.join(REPORTS_DIR, filename)
    pdf.output(filepath)
    logger.info(f"Rapport PDF généré : {filepath}")
    return filename
