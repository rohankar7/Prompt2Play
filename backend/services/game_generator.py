import json

from pydantic import ValidationError

from game_schema import GameSpec
from services.llm_service import (
    generate_game_spec,
    repair_game_spec_with_llm,
)
from services.evaluator import evaluate_game

import ollama


MAX_REPAIR_ATTEMPTS = 2


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_game_data(data: dict) -> dict:
    """
    Normalize common LLM omissions before Pydantic validation.

    The LLM can occasionally return:
        - enemies: null
        - enemies without spawn_rate
        - collectibles: null
        - collectibles without spawn_rate
        - features: null

    This function converts those outputs into a structurally
    consistent representation before strict Pydantic validation.
    """

    if not isinstance(data, dict):
        return data

    # --------------------------------------------------------
    # Enemies
    # --------------------------------------------------------

    if data.get("enemies") is None:
        data["enemies"] = {
            "type": "none",
            "spawn_rate": None,
        }

    elif isinstance(data["enemies"], dict):

        enemies = data["enemies"]

        # No enemies -> no spawn rate
        if enemies.get("type") == "none":
            enemies["spawn_rate"] = None

        # Enemies exist but model omitted spawn rate
        elif enemies.get("spawn_rate") is None:
            enemies["spawn_rate"] = 0.0

    # --------------------------------------------------------
    # Collectibles
    # --------------------------------------------------------

    if data.get("collectibles") is None:
        data["collectibles"] = {
            "enabled": False,
            "spawn_rate": None,
        }

    elif isinstance(data["collectibles"], dict):

        collectibles = data["collectibles"]

        # Disabled -> no spawn rate
        if collectibles.get("enabled") is False:
            collectibles["spawn_rate"] = None

        # Enabled but model omitted spawn rate
        elif collectibles.get("spawn_rate") is None:
            collectibles["spawn_rate"] = 0.0

    # --------------------------------------------------------
    # Features
    # --------------------------------------------------------

    if data.get("features") is None:
        data["features"] = []

    return data


# ============================================================
# MAIN GENERATION PIPELINE
# ============================================================

def generate_valid_game(
    prompt: str,
    model: str,
) -> tuple[GameSpec, int]:

    raw_response = generate_game_spec(
        prompt,
        model=model,
    )

    repair_attempts = 0

    for attempt in range(MAX_REPAIR_ATTEMPTS + 1):

        # =====================================================
        # STRUCTURAL VALIDATION
        # =====================================================

        try:

            if isinstance(raw_response, str):
                raw_spec = json.loads(raw_response)
            else:
                raw_spec = raw_response

            # Defensive normalization BEFORE Pydantic validation
            raw_spec = normalize_game_data(raw_spec)

            game_spec = GameSpec.model_validate(
                raw_spec
            )

        except (json.JSONDecodeError, ValidationError) as error:

            if attempt >= MAX_REPAIR_ATTEMPTS:
                raise error

            repair_attempts += 1

            if isinstance(
                error,
                json.JSONDecodeError,
            ):
                invalid_spec = {
                    "raw_response": raw_response
                }
            else:
                invalid_spec = raw_spec

            raw_response = repair_game_spec_with_llm(
                invalid_spec,
                [
                    {
                        "type": (
                            "json_parse_error"
                            if isinstance(
                                error,
                                json.JSONDecodeError,
                            )
                            else "validation_error"
                        ),
                        "message": str(error),
                    }
                ],
                model=model,
            )

            continue

        # =====================================================
        # SEMANTIC VALIDATION
        # =====================================================

        evaluation = evaluate_game(
            prompt,
            game_spec.model_dump(),
        )

        if evaluation["passed"]:
            return game_spec, repair_attempts

        # =====================================================
        # SEMANTIC REPAIR
        # =====================================================

        if attempt >= MAX_REPAIR_ATTEMPTS:
            return game_spec, repair_attempts

        repair_attempts += 1

        try:

            game_spec = repair_game_spec_for_intent(
                prompt=prompt,
                game_spec=game_spec,
                evaluation=evaluation,
                model=model,
            )

        except (json.JSONDecodeError, ValidationError) as error:

            if attempt >= MAX_REPAIR_ATTEMPTS:
                raise error

            repair_attempts += 1

            raw_response = repair_game_spec_with_llm(
                invalid_spec=game_spec.model_dump(),
                validation_errors=[
                    {
                        "type": "semantic_repair_validation_error",
                        "message": str(error),
                    }
                ],
                model=model,
            )

            continue

        raw_response = game_spec.model_dump()

    raise RuntimeError(
        "Failed to generate a valid game."
    )


# ============================================================
# GENERIC REPAIR
# ============================================================

def repair_game_spec(
    invalid_spec: dict,
    validation_errors: list,
    model: str,
) -> dict:

    repaired_spec = repair_game_spec_with_llm(
        invalid_spec,
        validation_errors,
        model=model,
    )

    if isinstance(repaired_spec, str):
        repaired_spec = json.loads(repaired_spec)

    repaired_spec = normalize_game_data(
        repaired_spec
    )

    return repaired_spec


# ============================================================
# GENERATE FROM EXISTING SPEC
# ============================================================

def generate_valid_game_from_spec(
    raw_spec: dict,
) -> GameSpec:

    raw_spec = normalize_game_data(
        raw_spec
    )

    for attempt in range(MAX_REPAIR_ATTEMPTS + 1):

        try:

            raw_spec = normalize_game_data(
                raw_spec
            )

            return GameSpec.model_validate(
                raw_spec
            )

        except ValidationError as error:

            if attempt >= MAX_REPAIR_ATTEMPTS:
                raise error

            raw_spec = repair_game_spec(
                raw_spec,
                error.errors(),
                model="qwen2.5:3b",
            )

    raise RuntimeError(
        "Failed to repair game specification."
    )


# ============================================================
# SEMANTIC REPAIR
# ============================================================

def repair_game_spec_for_intent(
    prompt: str,
    game_spec: GameSpec,
    evaluation: dict,
    model: str,
) -> GameSpec:

    repair_prompt = f"""
The generated game specification is structurally valid,
but it does not fully match the user's request.

USER REQUEST:
{prompt}

CURRENT GAME SPECIFICATION:
{json.dumps(game_spec.model_dump(), indent=2)}

SEMANTIC EVALUATION:
{json.dumps(evaluation, indent=2)}

Fix ONLY the problems identified by the failed checks.

IMPORTANT:

- Preserve the requested game type.
- Preserve the requested difficulty.
- Preserve features explicitly requested by the user.
- Remove features that the user did NOT request.
- Do not invent new features.
- Do not add mechanics that were not requested.
- features must contain only supported features.

The JSON MUST contain exactly these fields:

- game_type
- difficulty
- player
- enemies
- collectibles
- arena
- objective
- features

Rules:

- game_type:
    asteroid_dodge
    space_shooter
    collect_coins

- difficulty:
    easy
    medium
    hard

- player.speed must be greater than 0 and at most 20.
- player.health must be between 1 and 10.

- enemies MUST ALWAYS be an object.

- enemies.type:
    asteroid
    enemy
    none

- If enemies.type is "none":
    enemies.spawn_rate MUST be null.

- If enemies.type is "asteroid" or "enemy":
    enemies.spawn_rate MUST be a number between 0 and 10.

- collectibles MUST ALWAYS be an object:
    {{
        "enabled": true or false,
        "spawn_rate": number or null
    }}

- collectibles.spawn_rate must be between 0 and 10 when enabled.
- collectibles.spawn_rate must be null when disabled.

- arena.width must be greater than 5 and at most 30.
- arena.height must be greater than 5 and at most 30.

- objective must be a string.

- features must be a JSON array.

Supported features:
- multiplayer
- enemy_ai
- weapons
- upgrades
- procedural_arena
- powerups

Return ONLY one complete JSON object.

Do not use Markdown.
Do not use ``` fences.
Do not include explanations.
Do not return null for enemies.
Do not return null for collectibles.
"""

    response = ollama.chat(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You repair game specifications based on "
                    "semantic validation errors. "
                    "Return exactly one complete valid JSON object."
                ),
            },
            {
                "role": "user",
                "content": repair_prompt,
            },
        ],
    )

    content = response["message"]["content"].strip()

    repaired_spec = json.loads(
        content
    )

    # Defensive normalization after LLM repair
    repaired_spec = normalize_game_data(
        repaired_spec
    )

    return GameSpec.model_validate(
        repaired_spec
    )