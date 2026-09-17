import json
import os

import ollama


SUPPORTED_FEATURES = [
    "multiplayer",
    "enemy_ai",
    "weapons",
    "upgrades",
    "procedural_arena",
    "powerups",
]


FEATURE_KEYWORDS = {
    "multiplayer": [
        "multiplayer",
        "multi-player",
        "co-op",
        "coop",
        "cooperative",
        "two players",
        "multiple players",
    ],
    "enemy_ai": [
        "enemy ai",
        "enemy artificial intelligence",
        "smart enemies",
        "intelligent enemies",
    ],
    "weapons": [
        "weapon",
        "weapons",
        "shoot",
        "shooting",
        "gun",
        "guns",
    ],
    "upgrades": [
        "upgrade",
        "upgrades",
        "level up",
        "power upgrade",
    ],
    "procedural_arena": [
        "procedural",
        "procedurally generated",
        "procedural arena",
        "randomly generated arena",
    ],
    "powerups": [
        "powerup",
        "power-up",
        "power ups",
        "power-ups",
    ],
}


def make_check(
    name: str,
    passed: bool,
    expected=None,
    actual=None,
) -> dict:
    """Create a consistent evaluator check."""

    return {
        "check": name,
        "passed": passed,
        "expected": expected,
        "actual": actual,
    }


def prompt_requests_feature(
    prompt: str,
    feature: str,
) -> bool:
    """Return whether the user explicitly requested a feature."""

    prompt_lower = prompt.lower()

    return any(
        keyword in prompt_lower
        for keyword in FEATURE_KEYWORDS.get(feature, [])
    )


def check_requested_features(
    prompt: str,
    game: dict,
) -> list[dict]:
    """Check that requested features appear in the GameSpec."""

    generated_features = set(
        game.get("features", [])
    )

    checks = []

    for feature in SUPPORTED_FEATURES:

        if not prompt_requests_feature(
            prompt,
            feature,
        ):
            continue

        passed = feature in generated_features

        checks.append(
            make_check(
                name=f"requested feature: {feature}",
                passed=passed,
                expected=feature,
                actual=feature if passed else None,
            )
        )

    return checks


def evaluate_game(
    prompt: str,
    game: dict,
) -> dict:
    """
    Evaluate whether the generated GameSpec
    satisfies the user's request.

    Returns a score from 0-10 plus
    individual checks.
    """

    prompt_lower = prompt.lower()

    checks = []

    # =========================================================
    # Game type
    # =========================================================

    game_type = game.get("game_type")

    expected_type = None

    if "coin" in prompt_lower:
        expected_type = "collect_coins"

    elif (
        "asteroid" in prompt_lower
        or "dodge" in prompt_lower
    ):
        expected_type = "asteroid_dodge"

    elif (
        "shooter" in prompt_lower
        or "shoot" in prompt_lower
    ):
        expected_type = "space_shooter"

    if expected_type is not None:

        checks.append(
            make_check(
                name="game type",
                passed=game_type == expected_type,
                expected=expected_type,
                actual=game_type,
            )
        )

    # =========================================================
    # Difficulty
    # =========================================================

    difficulty = game.get("difficulty")

    requested_difficulty = None

    for value in [
        "easy",
        "medium",
        "hard",
    ]:
        if value in prompt_lower:
            requested_difficulty = value
            break

    if requested_difficulty is not None:

        checks.append(
            make_check(
                name="difficulty",
                passed=difficulty == requested_difficulty,
                expected=requested_difficulty,
                actual=difficulty,
            )
        )

    # =========================================================
    # Collectibles
    # =========================================================

    if "coin" in prompt_lower:

        collectibles = game.get(
            "collectibles",
            {},
        )

        if isinstance(collectibles, dict):

            enabled = collectibles.get(
                "enabled",
                False,
            )

            checks.append(
                make_check(
                    name="collectibles enabled",
                    passed=enabled is True,
                    expected=True,
                    actual=enabled,
                )
            )

    # =========================================================
    # Enemy expectations
    # =========================================================

    if (
        "avoid nothing" in prompt_lower
        or "no enemies" in prompt_lower
        or "without enemies" in prompt_lower
    ):

        enemies = game.get(
            "enemies",
            {},
        )

        enemy_type = (
            enemies.get("type")
            if isinstance(enemies, dict)
            else None
        )

        checks.append(
            make_check(
                name="no enemies",
                passed=enemy_type == "none",
                expected="none",
                actual=enemy_type,
            )
        )

    # =========================================================
    # Survival
    # =========================================================

    if (
        "survive" in prompt_lower
        or "surviving" in prompt_lower
    ):

        checks.append(
            make_check(
                name="survival game type",
                passed=game_type == "asteroid_dodge",
                expected="asteroid_dodge",
                actual=game_type,
            )
        )

    # =========================================================
    # Requested features
    # =========================================================

    feature_checks = check_requested_features(
        prompt,
        game,
    )

    checks.extend(feature_checks)

    unrequested_feature_checks = check_unrequested_features(
        prompt,
        game,
    )

    checks.extend(unrequested_feature_checks)

    # =========================================================
    # Score
    # =========================================================

    successful_checks = sum(
        1
        for check in checks
        if check["passed"]
    )

    total_checks = len(checks)

    score = (
        successful_checks / total_checks * 10
        if total_checks > 0
        else 0
    )

    score = round(score, 2)

    has_failures = any(
        not check["passed"]
        for check in checks
    )

    return {
        "score": score,
        "passed": not has_failures,
        "checks": total_checks,
        "successful_checks": successful_checks,
        "failed_checks": total_checks - successful_checks,
        "details": checks,
    }


# =============================================================
# LLM Judge
# =============================================================

JUDGE_MODEL = os.getenv(
    "JUDGE_MODEL",
    "qwen3.5:4b",
)


def llm_judge_game(
    prompt: str,
    game: dict,
    model: str = JUDGE_MODEL,
) -> dict:
    """
    Use an LLM to evaluate how well the generated
    GameSpec matches the user's request.

    This is a subjective evaluation layer and should
    not replace deterministic validation.
    """

    judge_prompt = f"""
You are evaluating an AI-generated game specification.

USER REQUEST:
{prompt}

GENERATED GAME:
{json.dumps(game, indent=2)}

Evaluate the generated game on:

1. Intent match:
   Does the game match what the user requested?

2. Gameplay coherence:
   Do the mechanics and configuration make sense together?

3. Difficulty:
   Is the difficulty appropriate for the request?

4. Playability:
   Could this configuration reasonably produce a playable game?

Return ONLY JSON in this exact format:

{{
    "intent_match": 0,
    "gameplay_coherence": 0,
    "difficulty": 0,
    "playability": 0,
    "overall": 0,
    "reason": "short explanation"
}}

Scores must be integers from 0 to 10.
"""

    response = ollama.chat(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a game-generation evaluator. "
                    "Return JSON only."
                ),
            },
            {
                "role": "user",
                "content": judge_prompt,
            },
        ],
    )

    content = response["message"]["content"].strip()

    return json.loads(content)


# =============================================================
# Combined score
# =============================================================

def calculate_combined_score(
    deterministic_score: float,
    llm_score: float,
) -> float:

    return round(
        deterministic_score * 0.4
        + llm_score * 0.6,
        2,
    )

def check_unrequested_features(
    prompt: str,
    game: dict,
) -> list[dict]:
    """Check that the model did not invent unsupported intent."""

    generated_features = set(
        game.get("features", [])
    )

    checks = []

    for feature in generated_features:

        if feature not in SUPPORTED_FEATURES:
            checks.append(
                make_check(
                    name=f"unsupported feature: {feature}",
                    passed=False,
                    expected="supported feature",
                    actual=feature,
                )
            )
            continue

        # If the user explicitly requested this feature,
        # it is NOT an unrequested feature.
        if prompt_requests_feature(prompt, feature):
            continue

        checks.append(
            make_check(
                name=f"unrequested feature: {feature}",
                passed=False,
                expected="not included",
                actual=feature,
            )
        )

    return checks