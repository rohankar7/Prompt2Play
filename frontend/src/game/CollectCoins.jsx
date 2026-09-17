import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

export default function CollectCoins({ game, onRestart }) {
  const mountRef = useRef(null);

  const [score, setScore] = useState(0);
  const [health, setHealth] = useState(game.player.health);
  // const [timer, setTimer] = useState(game.timer);
  const [gameOver, setGameOver] = useState(false);

  useEffect(() => {
    const mount = mountRef.current;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x050816);

    const width = game.arena.width;
    const height = game.arena.height;

    const camera = new THREE.OrthographicCamera(
      -width / 2,
      width / 2,
      height / 2,
      -height / 2,
      0.1,
      100
    );

    camera.position.z = 20;

    const renderer = new THREE.WebGLRenderer({
      antialias: true,
    });

    renderer.setSize(
      mount.clientWidth,
      mount.clientHeight
    );

    renderer.setPixelRatio(
      Math.min(window.devicePixelRatio, 2)
    );

    mount.appendChild(renderer.domElement);

    // -------------------------
    // Player
    // -------------------------

    const player = new THREE.Mesh(
      new THREE.CircleGeometry(0.7, 32),
      new THREE.MeshBasicMaterial({
        color: 0x00ffff,
      })
    );

    player.position.y = -height / 2 + 2;

    scene.add(player);

    // -------------------------
    // Coins
    // -------------------------

    const coins = [];

    const coinGeometry =
      new THREE.CylinderGeometry(
        0.45,
        0.45,
        0.15,
        24
      );

    const coinMaterial =
      new THREE.MeshBasicMaterial({
        color: 0xffd700,
      });

    function spawnCoin() {
      const coin = new THREE.Mesh(
        coinGeometry,
        coinMaterial
      );

      coin.position.x =
        THREE.MathUtils.randFloat(
          -width / 2 + 1,
          width / 2 - 1
        );

      coin.position.y =
        THREE.MathUtils.randFloat(
          -height / 2 + 1,
          height / 2 - 1
        );

      coin.rotation.x = Math.PI / 2;

      scene.add(coin);
      coins.push(coin);
    }

    // -------------------------
    // Controls
    // -------------------------

    const keys = {};

    const handleKeyDown = (event) => {
      keys[event.key.toLowerCase()] = true;
    };

    const handleKeyUp = (event) => {
      keys[event.key.toLowerCase()] = false;
    };

    window.addEventListener(
      "keydown",
      handleKeyDown
    );

    window.addEventListener(
      "keyup",
      handleKeyUp
    );

    // -------------------------
    // Game loop
    // -------------------------

    let lastTime = performance.now();
    let spawnTimer = 0;
    let running = true;

    let currentHealth =
      game.player.health;

    function animate(now) {
      if (!running) return;

      requestAnimationFrame(animate);

      const delta = Math.min(
        (now - lastTime) / 1000,
        0.05
      );

      lastTime = now;

      // -------------------------
      // Player movement
      // -------------------------

      let x = 0;
      let y = 0;

      if (
        keys["arrowleft"] ||
        keys["a"]
      ) {
        x -= 1;
      }

      if (
        keys["arrowright"] ||
        keys["d"]
      ) {
        x += 1;
      }

      if (
        keys["arrowup"] ||
        keys["w"]
      ) {
        y += 1;
      }

      if (
        keys["arrowdown"] ||
        keys["s"]
      ) {
        y -= 1;
      }

      const length = Math.sqrt(
        x * x + y * y
      );

      if (length > 0) {
        x /= length;
        y /= length;
      }

      player.position.x +=
        x *
        game.player.speed *
        delta;

      player.position.y +=
        y *
        game.player.speed *
        delta;

      player.position.x =
        THREE.MathUtils.clamp(
          player.position.x,
          -width / 2 + 1,
          width / 2 - 1
        );

      player.position.y =
        THREE.MathUtils.clamp(
          player.position.y,
          -height / 2 + 1,
          height / 2 - 1
        );

      // -------------------------
      // Spawn coins
      // -------------------------

      const spawnInterval =
        1 /
        Math.max(
          game.collectibles.spawn_rate,
          0.2
        );

      spawnTimer += delta;

      if (
        game.collectibles.enabled &&
        spawnTimer >= spawnInterval
      ) {
        spawnTimer = 0;
        spawnCoin();
      }

      // -------------------------
      // Coin collision
      // -------------------------

      for (
        let i = coins.length - 1;
        i >= 0;
        i--
      ) {
        const coin = coins[i];

        coin.rotation.z +=
          delta * 4;

        const distance =
          player.position.distanceTo(
            coin.position
          );

        if (distance < 1.1) {
          scene.remove(coin);
          coins.splice(i, 1);

          setScore(
            (current) => current + 1
          );

          continue;
        }
      }

      renderer.render(
        scene,
        camera
      );
    }

    requestAnimationFrame(animate);

    const handleResize = () => {
      renderer.setSize(
        mount.clientWidth,
        mount.clientHeight
      );
    };

    window.addEventListener(
      "resize",
      handleResize
    );

    return () => {
      running = false;

      window.removeEventListener(
        "keydown",
        handleKeyDown
      );

      window.removeEventListener(
        "keyup",
        handleKeyUp
      );

      window.removeEventListener(
        "resize",
        handleResize
      );

      renderer.dispose();

      if (
        mount.contains(
          renderer.domElement
        )
      ) {
        mount.removeChild(
          renderer.domElement
        );
      }
    };
  }, [game]);

  return (
    <div
      style={{
        width: "100%",
        maxWidth: "900px",
        margin: "20px auto",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          marginBottom: "10px",
          fontFamily: "monospace",
        }}
      >
        <span>
          COINS: {score}
        </span>

        <span>
          HEALTH: {"❤️".repeat(Math.max(health, 0))}
        </span>
      </div>

      <div
        style={{
          marginBottom: "10px",
          fontFamily: "monospace",
          color: "#aaa",
        }}
      >
        {game.objective}
      </div>

      <div
        ref={mountRef}
        style={{
          width: "100%",
          height: "500px",
          border: "1px solid #222",
          borderRadius: "12px",
          overflow: "hidden",
        }}
      />

      <div
        style={{
          marginTop: "10px",
          color: "#888",
          fontFamily: "monospace",
        }}
      >
        WASD / Arrow Keys to move
      </div>

      {gameOver && (
        <div
          style={{
            textAlign: "center",
            marginTop: "20px",
          }}
        >
          <h2>GAME OVER</h2>

          <p>
            Coins collected: {score}
          </p>

          <button
            onClick={onRestart}
            style={{
              padding: "10px 20px",
              cursor: "pointer",
            }}
          >
            Play Again
          </button>
        </div>
      )}
    </div>
  );
}