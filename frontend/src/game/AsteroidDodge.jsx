import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

export default function AsteroidDodge({ game, onRestart }) {
  const mountRef = useRef(null);

  const [score, setScore] = useState(0);
  const [health, setHealth] = useState(game.player.health);
  const [gameOver, setGameOver] = useState(false);

  const weaponsEnabled = game.features?.includes("weapons");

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

    renderer.setSize(mount.clientWidth, mount.clientHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    mount.appendChild(renderer.domElement);

    // -------------------------
    // Player
    // -------------------------

    const playerGeometry = new THREE.ConeGeometry(
      0.6,
      1.4,
      4
    );

    const playerMaterial = new THREE.MeshBasicMaterial({
      color: 0x00ffff,
    });

    const player = new THREE.Mesh(
      playerGeometry,
      playerMaterial
    );

    // player.rotation.z = -Math.PI / 2;
    player.position.y = -height / 2 + 2;

    scene.add(player);

    // -------------------------
    // Asteroids
    // -------------------------

    const asteroids = [];

    const asteroidGeometry =
      new THREE.IcosahedronGeometry(0.6, 0);

    const asteroidMaterial =
      new THREE.MeshBasicMaterial({
        color: 0xff3344,
      });

    function spawnAsteroid() {
      const asteroid = new THREE.Mesh(
        asteroidGeometry,
        asteroidMaterial
      );

      asteroid.position.x =
        THREE.MathUtils.randFloat(
          -width / 2 + 1,
          width / 2 - 1
        );

      asteroid.position.y = height / 2 + 1;

      asteroid.userData.speed =
        THREE.MathUtils.randFloat(3, 6);

      scene.add(asteroid);
      asteroids.push(asteroid);
    }

    // -------------------------
    // Weapons
    // -------------------------

    const bullets = [];

    const bulletGeometry =
      new THREE.SphereGeometry(0.12, 8, 8);

    const bulletMaterial =
      new THREE.MeshBasicMaterial({
        color: 0xffff00,
      });

    function shoot() {
      if (!weaponsEnabled || !running) {
        return;
      }

      const bullet = new THREE.Mesh(
        bulletGeometry,
        bulletMaterial
      );

      bullet.position.copy(player.position);
      bullet.position.y += 0.8;

      bullet.userData.speed = 12;

      scene.add(bullet);
      bullets.push(bullet);
    }

    // -------------------------
    // Controls
    // -------------------------

    const keys = {};

    const handleKeyDown = (event) => {
      const target = event.target;

      // Don't intercept keyboard input from text fields.
      if (
        target instanceof HTMLInputElement ||
        target instanceof HTMLTextAreaElement
      ) {
        return;
      }

      const key = event.key.toLowerCase();

      keys[key] = true;

      if (key === " ") {
        event.preventDefault();
        shoot();
      }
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
    let elapsed = 0;

    const difficultyMultiplier =
      game.difficulty === "easy"
        ? 0.7
        : game.difficulty === "hard"
        ? 1.3
        : 1;

    let currentHealth = game.player.health;
    let running = true;

    function animate(now) {
      if (!running) return;

      requestAnimationFrame(animate);

      const delta =
        Math.min((now - lastTime) / 1000, 0.05);

      lastTime = now;
      elapsed += delta;

      // -------------------------
      // Player movement
      // -------------------------

      let direction = 0;

      if (
        keys["arrowleft"] ||
        keys["a"]
      ) {
        direction -= 1;
      }

      if (
        keys["arrowright"] ||
        keys["d"]
      ) {
        direction += 1;
      }

      player.position.x +=
        direction *
        game.player.speed *
        delta;

      player.position.x =
        THREE.MathUtils.clamp(
          player.position.x,
          -width / 2 + 1,
          width / 2 - 1
        );

      // -------------------------
      // Spawn asteroids
      // -------------------------

      const spawnInterval =
        1 /
        Math.max(
          game.enemies.spawn_rate *
            difficultyMultiplier,
          0.2
        );

      spawnTimer += delta;

      if (spawnTimer >= spawnInterval) {
        spawnTimer = 0;
        spawnAsteroid();
      }

      // -------------------------
      // Move bullets
      // -------------------------

      for (
        let i = bullets.length - 1;
        i >= 0;
        i--
      ) {
        const bullet = bullets[i];

        bullet.position.y +=
          bullet.userData.speed * delta;

        let bulletHit = false;

        // Bullet / asteroid collision
        for (
          let j = asteroids.length - 1;
          j >= 0;
          j--
        ) {
          const asteroid = asteroids[j];

          const distance =
            bullet.position.distanceTo(
              asteroid.position
            );

          if (distance < 0.75) {
            scene.remove(asteroid);
            asteroids.splice(j, 1);

            scene.remove(bullet);
            bullets.splice(i, 1);

            setScore(
              (currentScore) => currentScore + 10
            );

            bulletHit = true;
            break;
          }
        }

        if (bulletHit) {
          continue;
        }

        // Remove bullets outside arena
        if (
          bullet.position.y >
          height / 2 + 2
        ) {
          scene.remove(bullet);
          bullets.splice(i, 1);
        }
      }

      // -------------------------
      // Move asteroids
      // -------------------------

      for (
        let i = asteroids.length - 1;
        i >= 0;
        i--
      ) {
        const asteroid = asteroids[i];

        asteroid.position.y -=
          asteroid.userData.speed * delta;

        asteroid.rotation.x +=
          delta * 2;

        asteroid.rotation.y +=
          delta * 1.5;

        // Player collision
        const distance =
          player.position.distanceTo(
            asteroid.position
          );

        if (distance < 1.1) {
          scene.remove(asteroid);
          asteroids.splice(i, 1);

          currentHealth -= 1;
          setHealth(currentHealth);

          if (currentHealth <= 0) {
            running = false;
            setGameOver(true);
          }

          continue;
        }

        // Remove off-screen asteroid
        if (
          asteroid.position.y <
          -height / 2 - 2
        ) {
          scene.remove(asteroid);
          asteroids.splice(i, 1);
        }
      }

      // Survival score
      setScore((currentScore) =>
        Math.max(
          currentScore,
          Math.floor(elapsed)
        )
      );

      renderer.render(
        scene,
        camera
      );
    }

    requestAnimationFrame(animate);

    // -------------------------
    // Resize
    // -------------------------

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
          SCORE: {score}
        </span>

        <span>
          HEALTH: {"❤️".repeat(
            Math.max(health, 0)
          )}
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

      {weaponsEnabled && (
        <div
          style={{
            marginBottom: "10px",
            fontFamily: "monospace",
            color: "#ffff00",
          }}
        >
          WEAPONS ENABLED — Press SPACE to fire
        </div>
      )}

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

      {gameOver && (
        <div
          style={{
            textAlign: "center",
            marginTop: "20px",
          }}
        >
          <h2>GAME OVER</h2>

          <p>
            Final Score: {score}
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