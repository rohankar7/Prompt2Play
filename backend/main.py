from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from services.llm_service import generate_game_spec
from game_schema import GameSpec
from pydantic import BaseModel, ValidationError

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

@app.get("/")
def root():
    return {
        "message": "Prompt2Play backend is running!"
    }


@app.get("/test-ai")
def test_ai():
    response = generate_game_spec(
        "Make an easy game where a spaceship avoids enemies."
    )
    return {
        "response": response
    }

@app.post("/generate-game")
def generate_game(request: GameRequest):
    try:
        raw_spec = generate_game_spec(request.prompt)
        game_spec = GameSpec.model_validate(raw_spec)
        return {
            "success": True,
            "game": game_spec.model_dump(),
        }
    except ValidationError as error:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "The AI generated an invalid game specification.",
                "errors": error.errors(),
            },
        )
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )