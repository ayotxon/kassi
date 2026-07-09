from __future__ import annotations
import re
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class ParsedCommand:
    """Résultat de l'analyse d'un message entrant."""
    type: str           # "vente", "depense", "solde", "historique", "aide", "epargne", "nom", "inconnu"
    amount: Optional[float] = None
    note: Optional[str] = None
    name: Optional[str] = None


def parse_message(text: str) -> ParsedCommand:
    """
    Interprète un message WhatsApp entrant et retourne une commande structurée.

    Règles :
    - Un nombre seul → vente
    - "depense <montant> [note]" → dépense
    - "solde" → bilan du jour
    - "historique" → 10 dernières transactions
    - "aide" / "help" → liste des commandes
    - "epargne" → total d'épargne cumulée
    - "je m'appelle <nom>" → enregistrement du nom
    - Tout le reste → inconnu (renvoie l'aide)
    """
    text_lower = text.lower().strip()

    # Commandes simples
    if text_lower in ("solde", "bilan", "résumé", "resume"):
        return ParsedCommand(type="solde")

    if text_lower in ("historique", "history"):
        return ParsedCommand(type="historique")

    if text_lower in ("aide", "help", "?", "commandes"):
        return ParsedCommand(type="aide")

    if text_lower in ("epargne", "épargne", "savings"):
        return ParsedCommand(type="epargne")

    # "je m'appelle <nom>" ou "mon nom est <nom>"
    match_nom = re.match(
        r"(?:je m['’]appelle|mon nom est|je suis)\s+(.+)",
        text_lower,
    )
    if match_nom:
        name = match_nom.group(1).strip().title()
        return ParsedCommand(type="nom", name=name)

    # Dépense : "depense 1000 [note optionnelle]"
    match_depense = re.match(
        r"d[eé]pense\s+([\d\s]+(?:[.,]\d+)?)\s*(.*)?",
        text_lower,
    )
    if match_depense:
        amount_str = match_depense.group(1).replace(" ", "").replace(",", ".")
        note = match_depense.group(2).strip() or None
        try:
            amount = float(amount_str)
            if amount <= 0:
                return ParsedCommand(type="inconnu")
            return ParsedCommand(type="depense", amount=amount, note=note)
        except ValueError:
            return ParsedCommand(type="inconnu")

    # Vente : un nombre seul (avec ou sans espaces comme séparateurs de milliers)
    # Ex: "2500", "2 500", "10000"
    amount_str = text.replace(" ", "").replace(",", ".")
    if re.fullmatch(r"\d+(?:\.\d+)?", amount_str):
        try:
            amount = float(amount_str)
            if amount <= 0:
                return ParsedCommand(type="inconnu")
            return ParsedCommand(type="vente", amount=amount)
        except ValueError:
            pass

    logger.info(f"Message non reconnu : '{text}'")
    return ParsedCommand(type="inconnu")
