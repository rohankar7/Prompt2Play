import { useState } from "react";
import AsteroidDodge from "./game/AsteroidDodge";
import CollectCoins from "./game/CollectCoins";

type Game = {
  game_type?: string;
  difficulty?: string;
  objective?: string;
  features?: string[];
  [key: string]: unknown;
};

type GenerationMeta = {
  model?: string;
  generation_time_ms?: number;
  repair_attempts?: number;
  deterministic_score?: number;
  cache_hit?: boolean;
};

function App() {
  const [prompt, setPrompt] = useState("");
  const [game, setGame] = useState<Game | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [gameKey, setGameKey] = useState(0);
  const [meta, setMeta] = useState<GenerationMeta | null>(null);

  async function generateGame() {
    if (!prompt.trim() || loading) {
      return;
    }

    setLoading(true);
    setError("");
    setGame(null);
    setMeta(null);

    try {
      const response = await fetch("http://127.0.0.1:8000/generate-game", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          prompt: prompt.trim(),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail?.message ||
            data.detail ||
            "Failed to generate game"
        );
      }

      setGame(data.game);

      setMeta({
        model: data.generation?.model,
        generation_time_ms: data.generation?.generation_time_ms,
        repair_attempts: data.generation?.repair_attempts,
        deterministic_score: data.evaluation?.deterministic?.score,
        cache_hit: data.generation?.cache_hit,
      });
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "Failed to generate game"
      );
    } finally {
      setLoading(false);
    }
  }

  function handleKeyDown(
    event: React.KeyboardEvent<HTMLTextAreaElement>
  ) {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      generateGame();
    }
  }

  function handleExample(example: string) {
    setPrompt(example);
    setError("");
  }

  const runtimeSupported =
    game?.game_type === "asteroid_dodge" ||
    game?.game_type === "collect_coins";

  const unsupportedFeatures =
    game?.features?.filter((feature) => {
      if (game.game_type === "asteroid_dodge") {
        return feature !== "weapons";
      }

      if (game.game_type === "collect_coins") {
        return true;
      }

      return true;
    }) ?? [];

  const gameTypeLabel =
    game?.game_type === "asteroid_dodge"
      ? "Asteroid Dodge"
      : game?.game_type === "collect_coins"
      ? "Collect Coins"
      : game?.game_type ?? "Unknown";

  return (
    <div style={styles.page}>
      <div style={styles.backgroundGlow} />

      <main style={styles.container}>
        {/* Header */}
        <header style={styles.header}>
          <div>
            <div style={styles.logo}>
              Prompt<span style={styles.logoAccent}>2</span>Play
            </div>

            <p style={styles.tagline}>
              Turn natural-language ideas into playable games.
            </p>
          </div>

          <div style={styles.badge}>
            AI GAME GENERATION
          </div>
        </header>

        {/* Generator */}
        <section style={styles.generatorCard}>
          <div style={styles.sectionLabel}>
            DESCRIBE YOUR GAME
          </div>

          <h1 style={styles.title}>
            What do you want to play?
          </h1>

          <p style={styles.description}>
            Describe the game in plain English. Prompt2Play generates a
            structured game specification, validates it, repairs invalid
            output, and runs it in the browser.
          </p>

          <textarea
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Make a hard asteroid game with a very fast player and weapons."
            rows={5}
            style={{
              ...styles.textarea,
              ...(loading ? styles.textareaDisabled : {}),
            }}
            disabled={loading}
          />

          <div style={styles.inputFooter}>
            <span style={styles.hint}>
              Ctrl + Enter to generate
            </span>

            <button
              onClick={generateGame}
              disabled={loading || !prompt.trim()}
              style={{
                ...styles.generateButton,
                ...(loading || !prompt.trim()
                  ? styles.generateButtonDisabled
                  : {}),
              }}
            >
              {loading ? (
                <>
                  <span style={styles.spinner} />
                  Generating...
                </>
              ) : (
                <>
                  Generate Game
                  <span style={styles.arrow}>→</span>
                </>
              )}
            </button>
          </div>

          {/* Example prompts */}
          <div style={styles.examples}>
            <span style={styles.examplesLabel}>
              Try:
            </span>

            <button
              style={styles.exampleButton}
              onClick={() =>
                handleExample(
                  "Make an easy game where I collect coins."
                )
              }
            >
              Collect coins
            </button>

            <button
              style={styles.exampleButton}
              onClick={() =>
                handleExample(
                  "Make a hard asteroid game with a very fast player and weapons."
                )
              }
            >
              Asteroid dodge
            </button>

            <button
              style={styles.exampleButton}
              onClick={() =>
                handleExample(
                  "Make a medium coin collecting game with a large arena."
                )
              }
            >
              Large arena
            </button>
          </div>
        </section>

        {/* Error */}
        {error && (
          <div style={styles.errorCard}>
            <strong>Generation failed</strong>
            <span>{error}</span>
          </div>
        )}

        {/* Generation pipeline */}
        {(loading || game) && (
          <section style={styles.pipelineCard}>
            <div style={styles.sectionLabel}>
              GENERATION PIPELINE
            </div>

            <div style={styles.pipeline}>
              <PipelineStep
                label="Prompt"
                status="complete"
              />
              <PipelineLine />
              <PipelineStep
                label="Generate"
                status={loading ? "active" : "complete"}
              />
              <PipelineLine />
              <PipelineStep
                label="Validate"
                status={loading ? "waiting" : "complete"}
              />
              <PipelineLine />
              <PipelineStep
                label="Repair"
                status={
                  loading
                    ? "waiting"
                    : meta?.repair_attempts && meta.repair_attempts > 0
                    ? "complete"
                    : "complete"
                }
              />
              <PipelineLine />
              <PipelineStep
                label="Play"
                status={
                  loading
                    ? "waiting"
                    : runtimeSupported
                    ? "complete"
                    : "error"
                }
              />
            </div>
          </section>
        )}

        {/* Generated game */}
        {game && (
          <section style={styles.gameSection}>
            <div style={styles.gameHeader}>
              <div>
                <div style={styles.sectionLabel}>
                  GENERATED GAME
                </div>

                <h2 style={styles.gameTitle}>
                  {gameTypeLabel}
                </h2>

                {game.objective && (
                  <p style={styles.objective}>
                    {game.objective}
                  </p>
                )}
              </div>

              <div style={styles.statusBadge}>
                <span
                  style={{
                    ...styles.statusDot,
                    background: runtimeSupported
                      ? "#4ade80"
                      : "#f87171",
                  }}
                />
                {runtimeSupported
                  ? "Runtime supported"
                  : "Runtime unsupported"}
              </div>
            </div>

            {/* Telemetry */}
            <div style={styles.telemetryGrid}>
              <Metric
                label="Generation"
                value={
                  meta?.generation_time_ms !== undefined
                    ? `${(meta.generation_time_ms / 1000).toFixed(2)}s`
                    : "—"
                }
              />

              <Metric
                label="Repairs"
                value={
                  meta?.repair_attempts !== undefined
                    ? String(meta.repair_attempts)
                    : "—"
                }
              />

              <Metric
                label="Intent score"
                value={
                  meta?.deterministic_score !== undefined
                    ? `${meta.deterministic_score}/10`
                    : "—"
                }
              />

              <Metric 
                label="Cache"
                value={meta?.cache_hit ? "HIT" : "MISS"}
              />

              <Metric
                label="Model"
                value={meta?.model ?? "Qwen2.5 3B"}
              />
            </div>

            {!runtimeSupported && (
              <div style={styles.warningCard}>
                <strong>This game cannot currently run.</strong>

                <span>
                  Runtime support is limited to Asteroid Dodge and
                  Collect Coins.
                </span>

                {unsupportedFeatures.length > 0 && (
                  <span>
                    Unsupported features:{" "}
                    {unsupportedFeatures.join(", ")}
                  </span>
                )}
              </div>
            )}

            {/* Game */}
            {runtimeSupported && (
              <div style={styles.gameContainer}>
                {game.game_type === "asteroid_dodge" && (
                  <AsteroidDodge
                    key={gameKey}
                    game={game}
                    onRestart={() =>
                      setGameKey((key) => key + 1)
                    }
                  />
                )}

                {game.game_type === "collect_coins" && (
                  <CollectCoins
                    key={gameKey}
                    game={game}
                    onRestart={() =>
                      setGameKey((key) => key + 1)
                    }
                  />
                )}
              </div>
            )}
          </section>
        )}

        {/* Empty state */}
        {!loading && !game && !error && (
          <section style={styles.emptyState}>
            <div style={styles.emptyIcon}>✦</div>

            <h2 style={styles.emptyTitle}>
              Your game will appear here
            </h2>

            <p style={styles.emptyText}>
              Describe an idea above and let the generation pipeline
              turn it into something playable.
            </p>
          </section>
        )}

        {/* Footer */}
        <footer style={styles.footer}>
          <span>Prompt2Play</span>
          <span>AI-generated game specifications → playable runtime</span>
        </footer>
      </main>
    </div>
  );
}

function PipelineStep({
  label,
  status,
}: {
  label: string;
  status: "waiting" | "active" | "complete" | "error";
}) {
  const symbol =
    status === "complete"
      ? "✓"
      : status === "active"
      ? "•"
      : status === "error"
      ? "!"
      : "○";

  return (
    <div style={styles.pipelineStep}>
      <div
        style={{
          ...styles.pipelineIcon,
          ...(status === "complete"
            ? styles.pipelineComplete
            : {}),
          ...(status === "active" ? styles.pipelineActive : {}),
          ...(status === "error" ? styles.pipelineError : {}),
        }}
      >
        {symbol}
      </div>

      <span
        style={{
          ...styles.pipelineLabel,
          opacity: status === "waiting" ? 0.4 : 1,
        }}
      >
        {label}
      </span>
    </div>
  );
}

function PipelineLine() {
  return <div style={styles.pipelineLine} />;
}

function Metric({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div style={styles.metric}>
      <span style={styles.metricLabel}>{label}</span>
      <strong style={styles.metricValue}>{value}</strong>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: {
    minHeight: "100vh",
    background: "#08090d",
    color: "#f5f5f5",
    fontFamily:
      "Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, sans-serif",
    padding: "40px 20px 60px",
    position: "relative",
    overflow: "hidden",
  },

  backgroundGlow: {
    position: "fixed",
    width: "600px",
    height: "600px",
    borderRadius: "50%",
    background:
      "radial-gradient(circle, rgba(99,102,241,0.12), transparent 65%)",
    top: "-300px",
    left: "50%",
    transform: "translateX(-50%)",
    pointerEvents: "none",
  },

  container: {
    width: "100%",
    maxWidth: "1050px",
    margin: "0 auto",
    position: "relative",
  },

  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    marginBottom: "36px",
    gap: "20px",
  },

  logo: {
    fontSize: "30px",
    fontWeight: 800,
    letterSpacing: "-1.5px",
  },

  logoAccent: {
    color: "#818cf8",
  },

  tagline: {
    color: "#8f93a3",
    margin: "8px 0 0",
    fontSize: "15px",
  },

  badge: {
    border: "1px solid #252936",
    borderRadius: "999px",
    padding: "8px 12px",
    color: "#9ca3af",
    fontSize: "10px",
    fontWeight: 700,
    letterSpacing: "1px",
  },

  generatorCard: {
    background: "rgba(17,19,27,0.92)",
    border: "1px solid #252936",
    borderRadius: "20px",
    padding: "30px",
    boxShadow: "0 20px 70px rgba(0,0,0,0.25)",
  },

  sectionLabel: {
    color: "#818cf8",
    fontSize: "10px",
    fontWeight: 800,
    letterSpacing: "1.5px",
    marginBottom: "10px",
  },

  title: {
    fontSize: "32px",
    lineHeight: 1.1,
    letterSpacing: "-1.2px",
    margin: "0 0 10px",
  },

  description: {
    color: "#969aa8",
    fontSize: "14px",
    lineHeight: 1.6,
    maxWidth: "720px",
    margin: "0 0 22px",
  },

  textarea: {
    width: "100%",
    boxSizing: "border-box",
    resize: "vertical",
    minHeight: "130px",
    background: "#0c0e13",
    border: "1px solid #2a2e3a",
    borderRadius: "12px",
    color: "#f5f5f5",
    padding: "16px",
    fontSize: "15px",
    lineHeight: 1.6,
    outline: "none",
    fontFamily: "inherit",
  },

  textareaDisabled: {
    opacity: 0.65,
  },

  inputFooter: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: "12px",
    gap: "15px",
  },

  hint: {
    color: "#626776",
    fontSize: "12px",
  },

  generateButton: {
    border: "none",
    borderRadius: "10px",
    background: "#6366f1",
    color: "white",
    padding: "12px 18px",
    fontSize: "14px",
    fontWeight: 700,
    cursor: "pointer",
    display: "flex",
    alignItems: "center",
    gap: "10px",
  },

  generateButtonDisabled: {
    opacity: 0.45,
    cursor: "not-allowed",
  },

  arrow: {
    fontSize: "18px",
  },

  spinner: {
    width: "13px",
    height: "13px",
    border: "2px solid rgba(255,255,255,0.35)",
    borderTopColor: "white",
    borderRadius: "50%",
    display: "inline-block",
  },

  examples: {
    display: "flex",
    alignItems: "center",
    flexWrap: "wrap",
    gap: "8px",
    marginTop: "20px",
  },

  examplesLabel: {
    color: "#626776",
    fontSize: "12px",
    marginRight: "3px",
  },

  exampleButton: {
    background: "#151821",
    border: "1px solid #292d39",
    borderRadius: "999px",
    color: "#aeb2bf",
    padding: "7px 11px",
    fontSize: "11px",
    cursor: "pointer",
  },

  errorCard: {
    marginTop: "18px",
    padding: "15px 18px",
    background: "rgba(127,29,29,0.2)",
    border: "1px solid #5b2525",
    borderRadius: "12px",
    display: "flex",
    flexDirection: "column",
    gap: "5px",
    color: "#fca5a5",
    fontSize: "13px",
  },

  pipelineCard: {
    marginTop: "18px",
    padding: "22px",
    background: "#101219",
    border: "1px solid #252936",
    borderRadius: "16px",
  },

  pipeline: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    overflowX: "auto",
    padding: "5px 0",
  },

  pipelineStep: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    minWidth: "70px",
    gap: "7px",
  },

  pipelineIcon: {
    width: "27px",
    height: "27px",
    borderRadius: "50%",
    border: "1px solid #353946",
    color: "#666b7a",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    fontSize: "12px",
    fontWeight: 800,
  },

  pipelineComplete: {
    background: "rgba(74,222,128,0.12)",
    borderColor: "#27663d",
    color: "#4ade80",
  },

  pipelineActive: {
    background: "rgba(129,140,248,0.12)",
    borderColor: "#4f46a5",
    color: "#818cf8",
  },

  pipelineError: {
    background: "rgba(248,113,113,0.12)",
    borderColor: "#6b3030",
    color: "#f87171",
  },

  pipelineLabel: {
    fontSize: "10px",
    color: "#9ca0ad",
    whiteSpace: "nowrap",
  },

  pipelineLine: {
    width: "55px",
    height: "1px",
    background: "#2d303b",
    margin: "0 5px 20px",
  },

  gameSection: {
    marginTop: "18px",
    background: "#101219",
    border: "1px solid #252936",
    borderRadius: "18px",
    overflow: "hidden",
  },

  gameHeader: {
    padding: "24px 26px 20px",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: "20px",
  },

  gameTitle: {
    margin: 0,
    fontSize: "25px",
    letterSpacing: "-0.6px",
  },

  objective: {
    margin: "7px 0 0",
    color: "#858997",
    fontSize: "13px",
  },

  statusBadge: {
    display: "flex",
    alignItems: "center",
    gap: "7px",
    padding: "7px 10px",
    border: "1px solid #292d39",
    borderRadius: "999px",
    color: "#aeb2bf",
    fontSize: "11px",
    whiteSpace: "nowrap",
  },

  statusDot: {
    width: "7px",
    height: "7px",
    borderRadius: "50%",
  },

  telemetryGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(5, 1fr)",
    borderTop: "1px solid #252936",
    borderBottom: "1px solid #252936",
  },

  metric: {
    padding: "15px 18px",
    borderRight: "1px solid #252936",
    display: "flex",
    flexDirection: "column",
    gap: "5px",
  },

  metricLabel: {
    color: "#626776",
    fontSize: "10px",
    textTransform: "uppercase",
    letterSpacing: "1px",
  },

  metricValue: {
    color: "#e5e7eb",
    fontSize: "14px",
  },

  warningCard: {
    margin: "18px",
    padding: "15px",
    background: "rgba(245,158,11,0.08)",
    border: "1px solid rgba(245,158,11,0.25)",
    borderRadius: "10px",
    display: "flex",
    flexDirection: "column",
    gap: "5px",
    color: "#fbbf24",
    fontSize: "12px",
  },

  gameContainer: {
    padding: "26px",
    display: "flex",
    justifyContent: "center",
  },

  emptyState: {
    marginTop: "18px",
    padding: "65px 25px",
    textAlign: "center",
    border: "1px dashed #292d39",
    borderRadius: "16px",
    background: "rgba(15,17,23,0.5)",
  },

  emptyIcon: {
    fontSize: "30px",
    color: "#6366f1",
    marginBottom: "10px",
  },

  emptyTitle: {
    margin: 0,
    fontSize: "18px",
  },

  emptyText: {
    color: "#676b79",
    fontSize: "13px",
    maxWidth: "450px",
    margin: "8px auto 0",
    lineHeight: 1.6,
  },

  footer: {
    display: "flex",
    justifyContent: "space-between",
    gap: "15px",
    color: "#4f5360",
    fontSize: "10px",
    marginTop: "28px",
    padding: "0 5px",
  },
};

export default App;