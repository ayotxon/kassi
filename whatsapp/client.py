import httpx
import logging
from config import config

logger = logging.getLogger(__name__)

WHATSAPP_API_URL = "https://graph.facebook.com/v19.0/{phone_number_id}/messages"


async def send_message(to: str, body: str) -> bool:
    """
    Envoie un message texte WhatsApp via la Meta Cloud API.

    Args:
        to: Numéro du destinataire (ex: "22890123456")
        body: Contenu du message

    Returns:
        True si l'envoi a réussi, False sinon.
    """
    url = WHATSAPP_API_URL.format(phone_number_id=config.PHONE_NUMBER_ID)
    headers = {
        "Authorization": f"Bearer {config.WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": body},
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            logger.info(f"Message envoyé avec succès à {to}")
            return True
    except httpx.HTTPStatusError as e:
        logger.error(
            f"Erreur HTTP lors de l'envoi du message à {to} : "
            f"{e.response.status_code} — {e.response.text}"
        )
        return False
    except httpx.RequestError as e:
        logger.error(f"Erreur réseau lors de l'envoi du message à {to} : {e}")
        return False
