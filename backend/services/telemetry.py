import time


def start_timer():
    return time.perf_counter()


def elapsed_ms(start_time: float) -> float:
    return round(
        (time.perf_counter() - start_time) * 1000,
        2,
    )


def build_generation_metrics(
    *,
    generation_id: str,
    model: str,
    generation_time_ms: float,
    game_type: str,
    repair_attempts: int,
    validated: bool,
) -> dict:
    return {
        "generation_id": generation_id,
        "model": model,
        "generation_time_ms": generation_time_ms,
        "game_type": game_type,
        "repair_attempts": repair_attempts,
        "validated": validated,
        "cache_hit": False,
    }