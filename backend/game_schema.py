from typing import Literal, Optional

from pydantic import BaseModel, Field, ConfigDict, model_validator


class PlayerConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    speed: float = Field(gt=0, le=20)
    health: Optional[int] = Field(default=None, ge=1, le=10)

class EnemyConfig(BaseModel):
    type: Literal["asteroid", "enemy", "none"]
    spawn_rate: Optional[float] = Field(default=None, ge=0, le=10)

    @model_validator(mode="after")
    def validate_spawn_rate(self):
        if self.type == "none":
            if self.spawn_rate is not None:
                raise ValueError(
                    "spawn_rate must be null when enemy type is none"
                )
        else:
            if self.spawn_rate is None:
                raise ValueError(
                    "spawn_rate is required when enemies are present"
                )
        return self
class CollectibleConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool
    spawn_rate: Optional[float] = Field(default=None, ge=0, le=10)

    @model_validator(mode="after")
    def validate_spawn_rate(self):
        if self.enabled and self.spawn_rate is None:
            raise ValueError(
                "spawn_rate is required when collectibles are enabled"
            )

        if not self.enabled and self.spawn_rate is not None:
            raise ValueError(
                "spawn_rate must be null when collectibles are disabled"
            )

        return self

class ArenaConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    width: float = Field(
        gt=5,
        le=30,
    )

    height: float = Field(
        gt=5,
        le=30,
    )


class GameSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    game_type: Literal[
        "asteroid_dodge",
        "space_shooter",
        "collect_coins",
    ]

    difficulty: Literal[
        "easy",
        "medium",
        "hard",
    ]

    player: PlayerConfig
    enemies: EnemyConfig
    collectibles: CollectibleConfig
    arena: ArenaConfig
    objective: str
    features: list[str] = Field(default_factory=list)
    timer: Optional[int] = Field(
        default=None,
        ge=1,
        le=300,
    )