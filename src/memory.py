"""
Gerenciamento de memória de conversas por usuário.
Usa Redis se configurado, senão mantém em memória (adequado para 1 instância).
"""
import json
import time
from collections import defaultdict
from typing import Optional

from src.config import get_settings

settings = get_settings()

# Memória em RAM: {phone: [{"role": ..., "content": ..., "ts": ...}]}
_memory: dict[str, list[dict]] = defaultdict(list)

# TTL: mensagens mais antigas que 30 minutos são descartadas
_TTL_SECONDS = 1800


def _try_redis():
    if not settings.redis_url:
        return None
    try:
        import redis
        r = redis.from_url(settings.redis_url, decode_responses=True)
        r.ping()
        return r
    except Exception:
        return None


_redis = _try_redis()


def get_history(phone: str) -> list[dict]:
    if _redis:
        raw = _redis.get(f"chat:{phone}")
        return json.loads(raw) if raw else []

    now = time.time()
    history = _memory[phone]
    # Remove mensagens antigas
    history = [m for m in history if now - m.get("ts", now) < _TTL_SECONDS]
    _memory[phone] = history
    return [{"role": m["role"], "content": m["content"]} for m in history]


def add_message(phone: str, role: str, content: str):
    msg = {"role": role, "content": content, "ts": time.time()}
    if _redis:
        history = get_history(phone)
        history.append({"role": role, "content": content})
        history = history[-settings.max_history_messages:]
        _redis.setex(f"chat:{phone}", _TTL_SECONDS, json.dumps(history))
    else:
        _memory[phone].append(msg)
        if len(_memory[phone]) > settings.max_history_messages:
            _memory[phone] = _memory[phone][-settings.max_history_messages:]


def clear_history(phone: str):
    if _redis:
        _redis.delete(f"chat:{phone}")
    else:
        _memory.pop(phone, None)
