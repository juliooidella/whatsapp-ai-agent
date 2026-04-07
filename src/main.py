"""
WhatsApp AI Agent — Webhook FastAPI
Recebe eventos da Evolution API e responde com IA.
"""
import hashlib
import hmac
import logging

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from src.config import get_settings
from src.ai_agent import get_reply, is_reset_command
from src.memory import clear_history
from src.whatsapp import send_text, send_typing

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

settings = get_settings()
app = FastAPI(title="WhatsApp AI Agent", version="1.0.0")


def _verify_signature(body: bytes, signature: str) -> bool:
    if not settings.webhook_secret:
        return True
    expected = hmac.new(settings.webhook_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


def _extract_message(payload: dict) -> tuple[str, str] | None:
    """Extrai (phone, text) do payload da Evolution API. Retorna None se não for mensagem de texto."""
    try:
        data = payload.get("data", {})
        key = data.get("key", {})

        # Ignorar mensagens enviadas pelo próprio bot
        if key.get("fromMe"):
            return None

        # Apenas mensagens de texto simples
        msg = data.get("message", {})
        text = msg.get("conversation") or msg.get("extendedTextMessage", {}).get("text")
        if not text:
            return None

        phone = key.get("remoteJid", "").split("@")[0]
        if not phone:
            return None

        return phone, text.strip()
    except Exception:
        return None


async def _process_message(phone: str, text: str):
    try:
        if is_reset_command(text):
            clear_history(phone)
            send_text(phone, "✅ Conversa reiniciada! Como posso ajudar?")
            return

        # Simula digitação para parecer mais humano
        send_typing(phone, duration_ms=1500)
        reply = get_reply(phone, text)
        send_text(phone, reply)
        log.info(f"[{phone}] ✓ Respondido")

    except Exception as e:
        log.error(f"[{phone}] Erro ao processar: {e}")
        send_text(phone, "Desculpe, ocorreu um erro. Tente novamente em instantes.")


@app.post("/webhook")
async def webhook(request: Request, background_tasks: BackgroundTasks):
    body = await request.body()
    signature = request.headers.get("x-hub-signature-256", "")

    if not _verify_signature(body, signature):
        raise HTTPException(status_code=401, detail="Assinatura inválida")

    payload = await request.json()
    event = payload.get("event", "")

    if event != "messages.upsert":
        return JSONResponse({"status": "ignored", "event": event})

    result = _extract_message(payload)
    if not result:
        return JSONResponse({"status": "skipped"})

    phone, text = result
    log.info(f"[{phone}] Mensagem recebida: {text[:60]}...")

    # Processa em background para não travar o webhook
    background_tasks.add_task(_process_message, phone, text)
    return JSONResponse({"status": "queued"})


@app.get("/health")
def health():
    return {"status": "ok", "bot": settings.bot_name, "provider": settings.ai_provider}
