"""
Módulo de IA — suporta OpenAI e Anthropic (Claude).
Troca de provider sem mudar nada no resto do código.
"""
import re
from pathlib import Path

from src.config import get_settings
from src.memory import get_history, add_message

settings = get_settings()

_SYSTEM_PROMPT_FILE = Path(__file__).parent.parent / "prompts" / "system_prompt.txt"


def _load_system_prompt() -> str:
    if _SYSTEM_PROMPT_FILE.exists():
        return _SYSTEM_PROMPT_FILE.read_text(encoding="utf-8").strip()
    return (
        f"Você é {settings.bot_name}, um assistente virtual prestativo e eficiente. "
        "Responda de forma clara, objetiva e amigável. "
        "Quando não souber algo, diga honestamente e ofereça alternativas. "
        "Mantenha respostas curtas — máximo 3 parágrafos."
    )


def _reply_openai(phone: str, user_message: str) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)
    history = get_history(phone)
    messages = [{"role": "system", "content": _load_system_prompt()}] + history
    messages.append({"role": "user", "content": user_message})

    response = client.chat.completions.create(
        model=settings.ai_model,
        messages=messages,
        max_tokens=500,
        temperature=0.7,
    )
    return response.choices[0].message.content.strip()


def _reply_anthropic(phone: str, user_message: str) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    history = get_history(phone)
    messages = history + [{"role": "user", "content": user_message}]

    response = client.messages.create(
        model=settings.ai_model,
        system=_load_system_prompt(),
        messages=messages,
        max_tokens=500,
    )
    return response.content[0].text.strip()


def get_reply(phone: str, user_message: str) -> str:
    """Gera resposta de IA e salva histórico."""
    add_message(phone, "user", user_message)

    if settings.ai_provider == "anthropic":
        reply = _reply_anthropic(phone, user_message)
    else:
        reply = _reply_openai(phone, user_message)

    add_message(phone, "assistant", reply)
    return reply


def is_reset_command(text: str) -> bool:
    """Usuário pode digitar 'resetar', 'reiniciar' etc para limpar histórico."""
    normalized = text.strip().lower()
    return bool(re.match(r"^(reset|resetar|reiniciar|limpar|novo atendimento)$", normalized))
