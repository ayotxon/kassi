import logging
from fastapi import APIRouter, Request, HTTPException, Query
from config import config
from handlers.logic import handle_message

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    """
    Endpoint de vérification du webhook Meta.
    Meta envoie un GET avec hub.mode=subscribe pour valider le webhook.
    """
    if hub_mode == "subscribe" and hub_verify_token == config.VERIFY_TOKEN:
        logger.info("Webhook vérifié avec succès par Meta.")
        return int(hub_challenge)
    logger.warning(
        f"Tentative de vérification du webhook échouée. "
        f"Token reçu : {hub_verify_token}"
    )
    raise HTTPException(status_code=403, detail="Token de vérification invalide.")


@router.post("/webhook")
async def receive_webhook(request: Request):
    """
    Reçoit les événements entrants de Meta (messages WhatsApp).
    Traite chaque message texte reçu.
    """
    try:
        data = await request.json()
    except Exception:
        logger.error("Impossible de parser le corps de la requête webhook.")
        raise HTTPException(status_code=400, detail="Corps JSON invalide.")

    if data.get("object") != "whatsapp_business_account":
        # Ignorer silencieusement les événements non WhatsApp
        return {"status": "ignoré"}

    try:
        entries = data.get("entry", [])
        for entry in entries:
            for change in entry.get("changes", []):
                value = change.get("value", {})
                messages = value.get("messages", [])
                for message in messages:
                    if message.get("type") != "text":
                        logger.info(
                            f"Message non-texte ignoré (type: {message.get('type')}) "
                            f"de {message.get('from')}"
                        )
                        continue

                    phone = message.get("from", "")
                    body = message.get("text", {}).get("body", "").strip()

                    if not phone or not body:
                        continue

                    logger.info(f"Message reçu de {phone} : '{body}'")
                    await handle_message(phone=phone, text=body)

    except Exception as e:
        logger.error(f"Erreur lors du traitement du webhook : {e}", exc_info=True)
        # On retourne 200 quand même pour éviter que Meta ne réessaie indéfiniment
        return {"status": "erreur interne"}

    return {"status": "ok"}
