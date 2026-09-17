import hashlib
import json
from typing import Optional


_cache: dict[str, dict] = {}

_cache_hits = 0
_cache_misses = 0


def make_cache_key(prompt: str, model: str) -> str:
    normalized_prompt = " ".join(
        prompt.lower().strip().split()
    )

    raw_key = json.dumps(
        {
            "prompt": normalized_prompt,
            "model": model,
        },
        sort_keys=True,
    )

    return hashlib.sha256(
        raw_key.encode("utf-8")
    ).hexdigest()


def get_cached_game(
    prompt: str,
    model: str,
) -> Optional[dict]:

    global _cache_hits
    global _cache_misses

    key = make_cache_key(prompt, model)

    result = _cache.get(key)

    if result is not None:
        _cache_hits += 1
    else:
        _cache_misses += 1

    return result

def get_cache_stats() -> dict:

    total = _cache_hits + _cache_misses

    hit_rate = (
        _cache_hits / total
        if total > 0
        else 0
    )

    return {
        "entries": len(_cache),
        "hits": _cache_hits,
        "misses": _cache_misses,
        "hit_rate": round(hit_rate, 3),
    }

def cache_game(
    prompt: str,
    model: str,
    game_spec: dict,
) -> None:

    key = make_cache_key(prompt, model)

    _cache[key] = game_spec