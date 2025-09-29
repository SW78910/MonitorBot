import json
from typing import Any, Dict, Optional
import redis
from scripts.python_scripts.kameleo.config import LOG_LEVEL, REDIS_URL, VGG_REDIS_TTL_SECS
from scripts.python_scripts.kameleo.logging_config import setup_logger
from scripts.python_scripts.kameleo.kameleo_setup_script_error import KameleoSetupScriptError

log = setup_logger("setup_scripts.redis_cache", LOG_LEVEL)

ENTITY_TYPE_VGG_ACCOUNT = "VGG_ACCOUNT"

"""
Minimal Redis cache utilities (JSON envelope + TTL).
Marks which VGG account is "in use" to avoid concurrent runs.
"""

def key_for(entity_type: str, id_: str) -> str:
    return f"{entity_type}:{id_}"


def get_redis_connection() -> redis.Redis:
    try:
        return redis.from_url(REDIS_URL, decode_responses=False)  # store bytes; we handle JSON
    except Exception as e:
        raise KameleoSetupScriptError(f"Error getting Redis connection: {e}")


def cache_vgg_account(r: redis.Redis, account_id: str, value: Dict[str, Any]) -> None:
    try:
        env = {"entity_type": ENTITY_TYPE_VGG_ACCOUNT, "value": value}
        data = json.dumps(env, ensure_ascii=False).encode("utf-8")
        r.set(key_for(ENTITY_TYPE_VGG_ACCOUNT, account_id), data, ex=int(VGG_REDIS_TTL_SECS))
    except Exception as e:
        raise KameleoSetupScriptError(f"Error caching VGG account: {e}")


def get_vgg_account(r: redis.Redis, account_id: str) -> Optional[Dict[str, Any]]:
    try:
        raw = r.get(key_for(ENTITY_TYPE_VGG_ACCOUNT, account_id))
        if raw is None:
            return None
        env = json.loads(raw.decode("utf-8"))
        if env.get("entity_type") != ENTITY_TYPE_VGG_ACCOUNT:
            raise KameleoSetupScriptError("Type mismatch in Redis envelope.")
        return env.get("value")
    except KameleoSetupScriptError:
        raise
    except Exception as e:
        raise KameleoSetupScriptError(f"Error getting VGG account from Redis: {e}")


def delete_vgg_account(r: redis.Redis, account_id: str) -> None:
    try:
        r.delete(key_for(ENTITY_TYPE_VGG_ACCOUNT, account_id))
    except Exception as e:
        raise KameleoSetupScriptError(f"Error deleting VGG account from Redis: {e}")
