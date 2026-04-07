"""
Cliente para a Evolution API — envia mensagens de texto e mídia.
Documentação: https://doc.evolution-api.com
"""
import httpx

from src.config import get_settings

settings = get_settings()

_HEADERS = {
    "apikey": settings.evolution_api_key,
    "Content-Type": "application/json",
}
_BASE = f"{settings.evolution_api_url}/message"
_INSTANCE = settings.evolution_instance


def send_text(phone: str, text: str) -> dict:
    """Envia mensagem de texto simples."""
    url = f"{_BASE}/sendText/{_INSTANCE}"
    payload = {
        "number": phone,
        "text": text,
        "delay": 500,
    }
    with httpx.Client(timeout=10) as client:
        resp = client.post(url, json=payload, headers=_HEADERS)
        resp.raise_for_status()
        return resp.json()


def send_typing(phone: str, duration_ms: int = 2000):
    """Simula 'digitando...' antes de responder (mais natural)."""
    url = f"{settings.evolution_api_url}/chat/sendPresence/{_INSTANCE}"
    payload = {
        "number": phone,
        "options": {"presence": "composing", "delay": duration_ms},
    }
    try:
        with httpx.Client(timeout=5) as client:
            client.post(url, json=payload, headers=_HEADERS)
    except Exception:
        pass  # Não crítico
