import { useState } from "react";
import AsteroidDodge from "./game/AsteroidDodge";

function App() {
  const [prompt, setPrompt] = useState("");
  const [game, setGame] = useState<{ game_type?: string; [key: string]: unknown } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [gameKey, setGameKey] = useState(0);

  async function generateGame() {
    if (!prompt.trim()) {
      return;
    }

    setLoading(true);
    setError("");
    setGame(null);

    try {
      const response = await fetch("http://127.0.0.1:8000/generate-game", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          prompt: prompt,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail?.message || "Failed to generate game");
      }

      setGame(data.game);
    } catch (error) {
      setError(error instanceof Error ? error.message : "Failed to generate game");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h1>Prompt2Play</h1>

      <p>Describe the game you want to create.</p>

      <textarea
        value={prompt}
        onChange={(event) => setPrompt(event.target.value)}
        placeholder="Make an easy game where I control a spaceship and avoid falling asteroids."
        rows={5}
        cols={60}
      />

      <br />

      <button onClick={generateGame} disabled={loading}>
        {loading ? "Generating..." : "Generate Game"}
      </button>

      {error && (
        <p>
          <strong>Error:</strong> {error}
        </p>
      )}

      {game && (
        <div>
          <h2>Generated Game</h2>

          <pre>{JSON.stringify(game, null, 2)}</pre>

          {game.game_type === "asteroid_dodge" && (
            <AsteroidDodge
              key={gameKey}
              game={game}
              onRestart={() => setGameKey((key) => key + 1)}
            />
          )}
        </div>
      )}
    </div>
  );
}

export default App;