import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).parent.parent / "telemetry.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_database():

    connection = get_connection()

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS generations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            generation_id TEXT NOT NULL,
            model TEXT NOT NULL,
            game_type TEXT NOT NULL,
            generation_time_ms REAL NOT NULL,
            repair_attempts INTEGER NOT NULL,
            validated BOOLEAN NOT NULL,
            cache_hit BOOLEAN NOT NULL,
            deterministic_score REAL,
            llm_score REAL
        )
        """
    )

    connection.commit()
    connection.close()


def record_generation(
    *,
    generation_id: str,
    model: str,
    game_type: str,
    generation_time_ms: float,
    repair_attempts: int,
    validated: bool,
    cache_hit: bool,
    deterministic_score: float,
    llm_score: float | None,
):

    connection = get_connection()

    connection.execute(
        """
        INSERT INTO generations (
            generation_id,
            model,
            game_type,
            generation_time_ms,
            repair_attempts,
            validated,
            cache_hit,
            deterministic_score,
            llm_score
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            generation_id,
            model,
            game_type,
            generation_time_ms,
            repair_attempts,
            validated,
            cache_hit,
            deterministic_score,
            llm_score,
        ),
    )

    connection.commit()
    connection.close()

def get_metrics():

    connection = get_connection()

    total = connection.execute(
        """
        SELECT COUNT(*)
        FROM generations
        """
    ).fetchone()[0]

    successful = connection.execute(
        """
        SELECT COUNT(*)
        FROM generations
        WHERE validated = 1
        """
    ).fetchone()[0]

    average_latency = connection.execute(
        """
        SELECT AVG(generation_time_ms)
        FROM generations
        WHERE cache_hit = 0
        """
    ).fetchone()[0]

    average_repairs = connection.execute(
        """
        SELECT AVG(repair_attempts)
        FROM generations
        """
    ).fetchone()[0]

    average_quality = connection.execute(
        """
        SELECT AVG(llm_score)
        FROM generations
        """
    ).fetchone()[0]

    cache_hits = connection.execute(
        """
        SELECT COUNT(*)
        FROM generations
        WHERE cache_hit = 1
        """
    ).fetchone()[0]

    connection.close()

    return {
        "total_generations": total,
        "validation_success_rate": (
            round(successful / total * 100, 2)
            if total
            else 0
        ),
        "average_generation_time_ms": round(
            average_latency or 0,
            2,
        ),
        "average_repair_attempts": round(
            average_repairs or 0,
            2,
        ),
        "average_llm_score": round(
            average_quality or 0,
            2,
        ),
        "cache_hits": cache_hits,
    }

def get_model_metrics():
    connection = get_connection()

    rows = connection.execute(
        """
        SELECT
            model,
            COUNT(*) AS total_runs,
            SUM(CASE WHEN validated = 1 THEN 1 ELSE 0 END) AS successful_runs,
            AVG(
                CASE
                    WHEN cache_hit = 0 THEN generation_time_ms
                END
            ) AS average_generation_time_ms,
            AVG(repair_attempts) AS average_repair_attempts,
            AVG(deterministic_score) AS average_deterministic_score,
            AVG(llm_score) AS average_llm_score,
            SUM(CASE WHEN cache_hit = 1 THEN 1 ELSE 0 END) AS cache_hits
        FROM generations
        GROUP BY model
        ORDER BY model
        """
    ).fetchall()

    connection.close()

    metrics = {}

    for row in rows:
        (
            model,
            total_runs,
            successful_runs,
            average_generation_time_ms,
            average_repair_attempts,
            average_deterministic_score,
            average_llm_score,
            cache_hits,
        ) = row

        metrics[model] = {
            "total_runs": total_runs,
            "successful_runs": successful_runs,
            "validation_success_rate": round(
                successful_runs / total_runs * 100,
                2,
            ) if total_runs else 0,
            "average_generation_time_ms": round(
                average_generation_time_ms or 0,
                2,
            ),
            "average_repair_attempts": round(
                average_repair_attempts or 0,
                2,
            ),
            "average_deterministic_score": round(
                average_deterministic_score or 0,
                2,
            ),
            "average_llm_score": round(
                average_llm_score or 0,
                2,
            ),
            "cache_hits": cache_hits,
        }

    return metrics