import traceback
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ValidationError
from services.router import choose_model
from services.telemetry import elapsed_ms, start_timer
from game_schema import GameSpec
from services.game_generator import generate_valid_game, normalize_game_data
from services.cache import get_cached_game, cache_game
from services.evaluator import evaluate_game
from services.benchmark import run_benchmark
from services.telemetry_db import (
    initialize_database,
    record_generation,
    get_metrics,
    get_model_metrics,
)
from services.runtime_capabilities import check_runtime_capabilities
import uuid

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GameRequest(BaseModel):
    prompt: str

class EvaluationRequest(BaseModel):
    prompt: str
    game: GameSpec

@app.on_event("startup")
def startup():
    initialize_database()

@app.get("/")
def root():
    return {
        "message": "Prompt2Play backend is running!"
    }


# --------------------------------------------------
# Deterministic game evaluation
# --------------------------------------------------

@app.post("/evaluate-game")
def evaluate_generated_game(
    request: EvaluationRequest,
):
    evaluation = evaluate_game(
        request.prompt,
        request.game.model_dump(),
    )

    return {
        "success": True,
        "evaluation": evaluation,
    }


# --------------------------------------------------
# Game generation
# --------------------------------------------------

@app.post("/generate-game")
def generate_game(request: GameRequest):
    try:
        generation_id = str(uuid.uuid4())

        model = choose_model(request.prompt)

        # --------------------------------------------------
        # 1. Check cache BEFORE calling the LLM
        # --------------------------------------------------

        cached_game = get_cached_game(
            request.prompt,
            model,
        )

        if cached_game is not None:

            normalized_game = normalize_game_data(cached_game)

            game_spec = GameSpec.model_validate(normalized_game)

            evaluation = evaluate_game(
                request.prompt,
                game_spec.model_dump(),
            )

            runtime_capabilities = (
                check_runtime_capabilities(
                    game_spec.model_dump()
                )
            )

            record_generation(
                generation_id=generation_id,
                model=model,
                game_type=game_spec.game_type,
                generation_time_ms=0,
                repair_attempts=0,
                validated=True,
                cache_hit=True,
                deterministic_score=evaluation["score"],
                llm_score=None,
            )

            return {
                "success": True,

                "game": game_spec.model_dump(),

                "generation": {
                    "generation_id": generation_id,
                    "model": model,
                    "generation_time_ms": 0,
                    "game_type": game_spec.game_type,
                    "repair_attempts": 0,
                    "validated": True,
                    "cache_hit": True,
                },

                "evaluation": {
                    "deterministic": evaluation,
                    "llm_judge": None,
                    "combined_score": None,
                },

                "runtime": runtime_capabilities,
            }

        # --------------------------------------------------
        # 2. Generate new game
        # --------------------------------------------------

        generation_start = start_timer()

        game_spec, repair_attempts = generate_valid_game(
            request.prompt,
            model,
        )

        generation_time_ms = elapsed_ms(
            generation_start
        )

        # --------------------------------------------------
        # 3. Runtime capability validation
        # --------------------------------------------------

        runtime_capabilities = (
            check_runtime_capabilities(
                game_spec.model_dump()
            )
        )

        # --------------------------------------------------
        # 4. Deterministic evaluation
        # --------------------------------------------------

        evaluation = evaluate_game(
            request.prompt,
            game_spec.model_dump(),
        )

        # --------------------------------------------------
        # 5. Cache validated game
        # --------------------------------------------------

        cache_game(
            request.prompt,
            model,
            game_spec.model_dump(),
        )

        # --------------------------------------------------
        # 6. Record telemetry
        # --------------------------------------------------

        record_generation(
            generation_id=generation_id,
            model=model,
            game_type=game_spec.game_type,
            generation_time_ms=generation_time_ms,
            repair_attempts=repair_attempts,
            validated=True,
            cache_hit=False,
            deterministic_score=evaluation["score"],
            llm_score=None,
        )

        # --------------------------------------------------
        # 7. Return generated game
        # --------------------------------------------------

        return {
            "success": True,

            "game": game_spec.model_dump(),

            "generation": {
                "generation_id": generation_id,
                "model": model,
                "generation_time_ms": generation_time_ms,
                "game_type": game_spec.game_type,
                "repair_attempts": repair_attempts,
                "validated": True,
                "cache_hit": False,
            },

            "evaluation": {
                "deterministic": evaluation,
                "llm_judge": None,
                "combined_score": None,
            },

            "runtime": runtime_capabilities,
        }

    except ValidationError as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=422,
            detail={
                "message": (
                    "Unable to generate a valid game."
                ),
                "errors": error.errors(),
            },
        )

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )

# --------------------------------------------------
# Telemetry
# --------------------------------------------------

@app.get("/metrics")
def metrics():
    return get_metrics()


@app.get("/metrics/models")
def model_metrics():
    return get_model_metrics()


# --------------------------------------------------
# Offline benchmark
#
# Fast:
# POST /benchmark
#
# With LLM judge:
# POST /benchmark?use_llm_judge=true
# --------------------------------------------------

@app.post("/benchmark")
def benchmark(
    use_llm_judge: bool = False,
):
    try:
        return {
            "success": True,
            "benchmark": run_benchmark(
                use_llm_judge=use_llm_judge
            ),
        }

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )