from services.llm_service import DEFAULT_MODEL

FAST_MODEL = "qwen2.5:3b"
# COMPLEX_MODEL = "qwen3.5:4b"
COMPLEX_MODEL = "qwen2.5:3b"


def choose_model(prompt: str) -> str:
    prompt_lower = prompt.lower()

    complex_keywords = [
        "boss",
        "multiplayer",
        "procedural",
        "inventory",
        "upgrade",
        "weapon",
        "enemy ai",
        "multiple levels",
        "complex",
    ]

    if any(
        keyword in prompt_lower
        for keyword in complex_keywords
    ):
        print("COMPLEX MODEL SELECTED")
        return COMPLEX_MODEL

    print("FAST MODEL SELECTED")
    return FAST_MODEL