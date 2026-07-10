from __future__ import annotations
import re
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class ParsedCommand:
    """Résultat de l'analyse d'un message entrant."""
    type: str  # "vente", "depense", "solde", "historique", "aide", "epargne", "nom", "annuler", "inconnu"
    amount: Optional[float] = None
    note: Optional[str] = None
    name: Optional[str] = None


def parse_message(text: str) -> ParsedCommand:
    """
    Interprète un message WhatsApp entrant.

    Commandes acceptées :
    ─ Vente      : 2500 | +2500 | +2500 poulet
    ─ Dépense    : -1000 | -1000 tomates | d 1000 tomates | depense 1000 tomates
    ─ Solde      : s | solde | bilan
    ─ Historique : h | historique
    ─ Épargne    : e | epargne
    ─ Aide       : a | aide | ?
    ─ Annuler    : annuler (annule la dernière transaction)
    ─ Nom        : je m'appelle Adjoa
    """
    raw = text.strip()
    text_lower = raw.lower()

    # ── Raccourcis monolettres ──────────────────────────────────────────────
    if text_lower in ("s", "solde", "bilan", "résumé", "resume"):
        return ParsedCommand(type="solde")

    if text_lower in ("h", "historique", "history"):
        return ParsedCommand(type="historique")

    if text_lower in ("a", "aide", "help", "?", "commandes", "menu"):
        return ParsedCommand(type="aide")

    if text_lower in ("e", "epargne", "épargne", "savings"):
        return ParsedCommand(type="epargne")

    if text_lower in ("annuler", "cancel", "supprimer"):
        return ParsedCommand(type="annuler")

    # ── Rapport PDF : "rapport" | "rapport semaine" | "rapport mois" | "pdf" ─
    match_rapport = re.match(r"^(?:rapport|pdf|r)\s*(semaine|mois|hier|jour)?$", text_lower)
    if match_rapport:
        period = match_rapport.group(1) or "semaine"
        return ParsedCommand(type="rapport", note=period)

    # ── Verser épargne : "verser 5000" ─────────────────────────────────────
    match_verser = re.match(r"^verser\s+([\d\s]+(?:[.,]\d+)?)$", text_lower)
    if match_verser:
        amount_str = match_verser.group(1).replace(" ", "").replace(",", ".")
        try:
            amount = float(amount_str)
            if amount > 0:
                return ParsedCommand(type="verser", amount=amount)
        except ValueError:
            pass

    # ── Nom ────────────────────────────────────────────────────────────────
    match_nom = re.match(
        r"(?:je m['']appelle|mon nom est|je suis)\s+(.+)",
        text_lower,
    )
    if match_nom:
        name = match_nom.group(1).strip().title()
        return ParsedCommand(type="nom", name=name)

    # ── Dépense : -1000 [note] ─────────────────────────────────────────────
    match_minus = re.match(r"^-\s*([\d\s]+(?:[.,]\d+)?)\s*(.*)?$", raw)
    if match_minus:
        amount_str = match_minus.group(1).replace(" ", "").replace(",", ".")
        note = match_minus.group(2).strip() or None
        try:
            amount = float(amount_str)
            if amount > 0:
                return ParsedCommand(type="depense", amount=amount, note=note)
        except ValueError:
            pass

    # ── Dépense : "d 1000 [note]" ou "depense 1000 [note]" ────────────────
    match_depense = re.match(
        r"^(?:d[eé]pense|d)\s+([\d\s]+(?:[.,]\d+)?)\s*(.*)?$",
        text_lower,
    )
    if match_depense:
        amount_str = match_depense.group(1).replace(" ", "").replace(",", ".")
        note = match_depense.group(2).strip() or None
        try:
            amount = float(amount_str)
            if amount > 0:
                return ParsedCommand(type="depense", amount=amount, note=note)
        except ValueError:
            pass

    # ── Vente : +2500 [note] ───────────────────────────────────────────────
    match_plus = re.match(r"^\+\s*([\d\s]+(?:[.,]\d+)?)\s*(.*)?$", raw)
    if match_plus:
        amount_str = match_plus.group(1).replace(" ", "").replace(",", ".")
        try:
            amount = float(amount_str)
            if amount > 0:
                return ParsedCommand(type="vente", amount=amount)
        except ValueError:
            pass

    # ── Vente : nombre seul (2500 ou 2 500) ───────────────────────────────
    amount_str = raw.replace(" ", "").replace(",", ".")
    if re.fullmatch(r"\d+(?:\.\d+)?", amount_str):
        try:
            amount = float(amount_str)
            if amount > 0:
                return ParsedCommand(type="vente", amount=amount)
        except ValueError:
            pass

    logger.info(f"Message non reconnu : '{raw}'")
    return ParsedCommand(type="inconnu")
