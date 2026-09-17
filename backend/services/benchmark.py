import time

from services.evaluator import (
    evaluate_game,
    llm_judge_game,
    calculate_combined_score,
)
from services.game_generator import generate_valid_game
from services.router import choose_model
from services.runtime_capabilities import check_runtime_capabilities


BENCHMARK_PROMPTS = [
    "Make an easy game where I collect coins.",
    "Make a medium game where I collect as many coins as possible.",
    "Make a hard game where I dodge lots of asteroids.",
    "Make an easy asteroid game where I survive as long as possible.",
    "Make a hard asteroid game with a very fast player.",
    "Make a medium space shooter where I fight enemies.",
    "Make a hard space shooter with lots of enemies.",
    "Make an easy game with no enemies where I collect coins.",
    "Make a hard game where I control a spaceship and dodge asteroids.",
    "Make a medium coin collecting game with a large arena.",
]


def run_benchmark(
    use_llm_judge: bool = False,
) -> dict:

    results = []

    total_start = time.perf_counter()

    for prompt in BENCHMARK_PROMPTS:

        start_time = time.perf_counter()

        model = choose_model(prompt)

        try:
            game_spec, repair_attempts = (
                generate_valid_game(
                    prompt,
                    model,
                )
            )

            generation_time_ms = round(
                (time.perf_counter() - start_time)
                * 1000,
                2,
            )

            game = game_spec.model_dump()
            runtime = check_runtime_capabilities(game)

            # --------------------------------------------------
            # Deterministic evaluation
            # --------------------------------------------------

            deterministic = evaluate_game(
                prompt,
                game,
            )

            # --------------------------------------------------
            # Optional LLM judge
            #
            # Disabled by default because it is expensive/slow.
            # --------------------------------------------------

            llm_judge = None
            llm_score = None
            combined_score = None

            if use_llm_judge:

                llm_judge = llm_judge_game(
                    prompt,
                    game,
                )

                llm_score = llm_judge["overall"]

                combined_score = (
                    calculate_combined_score(
                        deterministic_score=(
                            deterministic["score"]
                        ),
                        llm_score=llm_score,
                    )
                )

            # --------------------------------------------------
            # Store result
            # --------------------------------------------------

            result = {
                "prompt": prompt,
                "success": True,
                "model": model,
                "game_type": game["game_type"],
                "generation_time_ms": generation_time_ms,
                "repair_attempts": repair_attempts,
                "deterministic_score": (
                    deterministic["score"]
                ),
                "llm_score": llm_score,
                "combined_score": combined_score,
                "runtime_supported": runtime["supported"],
                "runtime_game_type_supported": runtime["game_type_supported"],
                "unsupported_features": runtime["unsupported_features"],
            }

            results.append(result)

        except Exception as error:

            results.append(
                {
                    "prompt": prompt,
                    "success": False,
                    "model": model,
                    "error": str(error),
                }
            )

    # --------------------------------------------------
    # Benchmark statistics
    # --------------------------------------------------

    successful = [
        result
        for result in results
        if result["success"]
    ]

    total = len(results)

    validation_success_rate = (
        len(successful) / total * 100
        if total
        else 0
    )

    average_latency = (
        sum(
            result["generation_time_ms"]
            for result in successful
        )
        / len(successful)
        if successful
        else 0
    )

    average_repairs = (
        sum(
            result["repair_attempts"]
            for result in successful
        )
        / len(successful)
        if successful
        else 0
    )

    average_deterministic_score = (
        sum(
            result["deterministic_score"]
            for result in successful
        )
        / len(successful)
        if successful
        else 0
    )

    runtime_supported_results = [
        r["runtime_supported"]
        for r in results
        if r.get("runtime_supported") is not None
    ]

    runtime_supported_rate = (
        sum(runtime_supported_results) / len(runtime_supported_results) * 100
        if runtime_supported_results
        else 0
    )

    # Only calculate LLM statistics when the judge
    # was actually enabled.

    judge_scores = [
        result["llm_score"]
        for result in successful
        if result["llm_score"] is not None
    ]

    average_llm_score = (
        sum(judge_scores) / len(judge_scores)
        if judge_scores
        else None
    )

    combined_scores = [
        result["combined_score"]
        for result in successful
        if result["combined_score"] is not None
    ]

    average_combined_score = (
        sum(combined_scores)
        / len(combined_scores)
        if combined_scores
        else None
    )

    repair_rate = (
        sum(
            1
            for result in successful
            if result["repair_attempts"] > 0
        )
        / len(successful)
        * 100
        if successful
        else 0
    )

    total_time_ms = round(
        (time.perf_counter() - total_start)
        * 1000,
        2,
    )

    # --------------------------------------------------
    # Final benchmark
    # --------------------------------------------------

    return {
        "summary": {
            "total_prompts": total,

            "successful_generations": len(
                successful
            ),

            "validation_success_rate": round(
                validation_success_rate,
                2,
            ),

            "runtime_supported_rate": round(
                runtime_supported_rate,
                2,
            ),

            "average_generation_time_ms": round(
                average_latency,
                2,
            ),

            "repair_rate": round(
                repair_rate,
                2,
            ),

            "average_repair_attempts": round(
                average_repairs,
                2,
            ),

            "average_deterministic_score": round(
                average_deterministic_score,
                2,
            ),

            "average_llm_score": (
                round(average_llm_score, 2)
                if average_llm_score is not None
                else None
            ),

            "average_combined_score": (
                round(average_combined_score, 2)
                if average_combined_score is not None
                else None
            ),

            "llm_judge_enabled": use_llm_judge,

            "total_benchmark_time_ms": total_time_ms,
        },

        "results": results,
    }