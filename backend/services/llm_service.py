import ollama
import json

# MODEL = "qwen3.5:4b"
# MODEL = "qwen2.5:3b"
DEFAULT_MODEL = "qwen2.5:3b"

SYSTEM_PROMPT = """
You are a game design AI.

Your job is to convert a user's natural-language
game request into a structured JSON game specification.

Return JSON only.

Do not use markdown.
Do not include explanations.
Do not include ```.

The JSON MUST follow this structure:

{
    "game_type": "asteroid_dodge | space_shooter | collect_coins",

    "difficulty": "easy | medium | hard",

    "player": {
        "speed": number,
        "health": number,
    },

    "enemies": {
        "type": "asteroid | enemy | none",
        "spawn_rate": number
    },

    "collectibles": {
        "enabled": boolean,
        "spawn_rate": number
    },

    "arena": {
        "width": number,
        "height": number
    },

    "objective": "string"
    "features": []
}

Rules:

- game_type must be one of the allowed values.
- difficulty must be one of the allowed values.

- player.speed must be greater than 0 and at most 20.
- player.health must be between 1 and 10.

- enemies.spawn_rate must be between 0 and 10.
- collectibles:
- enabled: boolean
- spawn_rate: number from 0 to 10 when enabled
- spawn_rate may be null when enabled is false

- arena.width must be greater than 5 and at most 30.
- arena.height must be greater than 5 and at most 30.

Game type rules:

- asteroid_dodge uses enemies.type = asteroid.
- space_shooter uses enemies.type = enemy.
- collect_coins uses enemies.type = none.

- collect_coins should normally enable collectibles.
- asteroid_dodge should normally disable collectibles unless
  the user explicitly asks for collectibles.
- space_shooter should normally disable collectibles unless
  the user explicitly asks for collectibles.

Difficulty guidelines:

- easy: lower enemy spawn rate and reasonable player speed.
- medium: moderate enemy spawn rate.
- hard: higher enemy spawn rate.

The objective should describe the main goal of the game.

- features must be a JSON array of strings.
- Supported feature values are:
  - "multiplayer"
  - "enemy_ai"
  - "weapons"
  - "upgrades"
  - "procedural_arena"
  - "powerups"

- Only include a feature when the user's request explicitly or clearly asks for it.
- Do not invent features.
- If no supported features are requested, return an empty array.

- timer is optional.
- For collect_coins games, timer may be included as the
  time limit in seconds.
- timer must be between 1 and 300.
- For other game types, timer should be null.
"""

# def generate_response(prompt: str) -> str:
#     response = ollama.chat(
#         model=MODEL,
#         messages=[
#             {
#                 "role": "user",
#                 "content": prompt,
#             }
#         ],
#         # options={"thinking": "short", "max_tokens": 64}
#     )
#     return response["message"]["content"]

def parse_json_response(content: str) -> dict:
    content = content.strip()

    if content.startswith("```"):
        lines = content.splitlines()

        if lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        content = "\n".join(lines).strip()

    return json.loads(content)

def generate_game_spec(prompt: str, model: str = DEFAULT_MODEL) -> dict:
    response = ollama.chat(
        model=model,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
    )
    content = response["message"]["content"]

    print("\n--- RAW LLM RESPONSE ---")
    print(content)
    print("--- END RAW RESPONSE ---\n")
    return response["message"]["content"]
    # return parse_json_response(content)
    # return parse_json_response(
    #     response["message"]["content"]
    # )  # JSON -> Python dict

def repair_game_spec_with_llm(
    invalid_spec: dict,
    validation_errors: list,
    model: str = DEFAULT_MODEL,
) -> dict:

    repair_prompt = f"""
The following game specification failed validation.

INVALID GAME SPECIFICATION:

{json.dumps(invalid_spec, indent=2)}

VALIDATION ERRORS:

{json.dumps(validation_errors, indent=2)}

Return ONLY one complete valid JSON object.

Do not use Markdown.
Do not use ``` fences.
Do not include explanations.

The repaired object must match the GameSpec schema exactly.

The JSON MUST contain these fields:

- game_type
- difficulty
- player
- enemies
- collectibles
- arena
- objective
- features

Rules:

- game_type must be one of:
    asteroid_dodge
    space_shooter
    collect_coins

- difficulty must be one of:
    easy
    medium
    hard

- player.speed must be greater than 0 and at most 20.
- player.health must be between 1 and 10.

- enemies.type must be one of:
    asteroid
    enemy
    none

- enemies.spawn_rate must be between 0 and 10.

- collectibles must ALWAYS be an object.
- collectibles.enabled must be true or false.
- collectibles.spawn_rate must be between 0 and 10 when enabled.
- collectibles.spawn_rate may be null when disabled.

- arena.width must be greater than 5 and at most 30.
- arena.height must be greater than 5 and at most 30.

- objective must be a string.

- features must be a JSON array of strings.
- Supported features are:
    multiplayer
    enemy_ai
    weapons
    upgrades
    procedural_arena
    powerups

- Only preserve features that are requested by the original game specification.
- Do not invent additional features.

Game type rules:

- asteroid_dodge must use enemies.type = asteroid.
- space_shooter must use enemies.type = enemy.
- collect_coins must use enemies.type = none.

Return the complete repaired JSON object.
"""

    response = ollama.chat(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You repair invalid game specifications. "
                    "Return exactly one complete valid JSON object. "
                    "Never wrap the JSON inside another object."
                ),
            },
            {
                "role": "user",
                "content": repair_prompt,
            },
        ],
    )

    content = response["message"]["content"].strip()

    return json.loads(content)