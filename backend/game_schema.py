from typing import Literal
from pydantic import BaseModel, Field

class PlayerConfig(BaseModel):
    speed: float = Field(gt=0, description="The speed of the player character.", le=20)

class EnemyConfig(BaseModel):
    type: Literal["asteroid", "enemy", "none"]
    spawn_rate: float = Field(gt=0, description="The rate at which enemies spawn.", le=10)

class GameSpec(BaseModel):
    game_type: Literal[
        "asteroid_dodge",
        "space_shooter",
        "collect_coins",
    ]

    difficulty: Literal["easy", "medium", "hard"]

    player: PlayerConfig
    enemies: EnemyConfig