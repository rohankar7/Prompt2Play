SUPPORTED_GAME_TYPES = {
    "asteroid_dodge",
    "collect_coins",
}

SUPPORTED_FEATURES = {
    "asteroid_dodge": {
        "weapons",
    },
    "collect_coins": set(),
}


def check_runtime_capabilities(game_spec: dict) -> dict:
    game_type = game_spec.get("game_type")

    requested_features = set(
        game_spec.get("features", [])
    )

    supported_features = SUPPORTED_FEATURES.get(
        game_type,
        set(),
    )

    unsupported_features = requested_features - supported_features

    return {
        "supported": (
            game_type in SUPPORTED_GAME_TYPES
            and not unsupported_features
        ),
        "game_type_supported": (
            game_type in SUPPORTED_GAME_TYPES
        ),
        "unsupported_features": sorted(
            unsupported_features
        ),
    }