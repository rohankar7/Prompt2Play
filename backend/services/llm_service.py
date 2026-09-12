import ollama
import json

# MODEL = "qwen3.5:4b"
MODEL = "qwen2.5:3b"
# MODEL = "schien/qwen3.5-lite"

SYSTEM_PROMPT = """
You are a game design AI.

Your job is to convert a user's natural-language game request
into a JSON game specification.

You MUST return valid JSON only.

Do not use markdown.
Do not include explanations.
Do not include ```.

The JSON must follow this exact structure:

{
    "game_type": "asteroid_dodge | space_shooter | collect_coins",
    "difficulty": "easy | medium | hard",
    "player": {
        "speed": number
    },
    "enemies": {
        "type": "asteroid | enemy | none",
        "spawn_rate": number
    }
}

Rules:

- game_type must be one of the allowed values.
- difficulty must be one of the allowed values.
- player.speed must be between 1 and 20.
- enemies.spawn_rate must be between 0 and 10.
- Use "asteroid" for asteroid_dodge.
- Use "enemy" for space_shooter.
- Use "none" for collect_coins.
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

def generate_game_spec(prompt: str) -> str:
    response = ollama.chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },{
                "role": "user",
                "content": prompt,
            },
        ],
    )
    content = response["message"]["content"]
    return json.loads(content)  # JSON -> Python dict