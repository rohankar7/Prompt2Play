import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

function AsteroidDodge({ game, onRestart }) {
  const containerRef = useRef(null);

  const [score, setScore] = useState(0);
  const [gameOver, setGameOver] = useState(false);

  useEffect(() => {
    if (!containerRef.current) {
      return;
    }

    // -----------------------------
    // Scene
    // -----------------------------

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x050510);

    // -----------------------------
    // Camera
    // -----------------------------

    const camera = new THREE.OrthographicCamera(
      -10,
      10,
      7.5,
      -7.5,
      0.1,
      100
    );

    camera.position.z = 10;

    // -----------------------------
    // Renderer
    // -----------------------------

    const renderer = new THREE.WebGLRenderer({
      antialias: true,
    });

    renderer.setPixelRatio(
      Math.min(window.devicePixelRatio, 2)
    );

    renderer.setSize(
      containerRef.current.clientWidth,
      containerRef.current.clientHeight
    );

    containerRef.current.appendChild(renderer.domElement);

    // -----------------------------
    // Player
    // -----------------------------

    const playerGeometry = new THREE.ConeGeometry(
      0.6,
      1.5,
      3
    );

    const playerMaterial = new THREE.MeshBasicMaterial({
      color: 0x00ffff,
    });

    const player = new THREE.Mesh(
      playerGeometry,
      playerMaterial
    );

    player.rotation.z = -Math.PI / 2;
    player.position.set(0, -5, 0);

    scene.add(player);

    // -----------------------------
    // Asteroids
    // -----------------------------

    const asteroids = [];

    // -----------------------------
    // Input
    // -----------------------------

    const keys = {
      left: false,
      right: false,
    };

    function handleKeyDown(event) {
      if (
        event.key === "ArrowLeft" ||
        event.key.toLowerCase() === "a"
      ) {
        keys.left = true;
      }

      if (
        event.key === "ArrowRight" ||
        event.key.toLowerCase() === "d"
      ) {
        keys.right = true;
      }
    }

    function handleKeyUp(event) {
      if (
        event.key === "ArrowLeft" ||
        event.key.toLowerCase() === "a"
      ) {
        keys.left = false;
      }

      if (
        event.key === "ArrowRight" ||
        event.key.toLowerCase() === "d"
      ) {
        keys.right = false;
      }
    }

    window.addEventListener(
      "keydown",
      handleKeyDown
    );

    window.addEventListener(
      "keyup",
      handleKeyUp
    );

    // -----------------------------
    // Game state
    // -----------------------------

    let lastSpawnTime = 0;
    let animationFrame;
    let stopped = false;

    const clock = new THREE.Clock();

    // -----------------------------
    // Spawn asteroid
    // -----------------------------

    function spawnAsteroid() {
      const geometry =
        new THREE.IcosahedronGeometry(
          THREE.MathUtils.randFloat(0.45, 0.8),
          1
        );

      const material =
        new THREE.MeshBasicMaterial({
          color: 0xff4444,
        });

      const asteroid = new THREE.Mesh(
        geometry,
        material
      );

      asteroid.position.x =
        THREE.MathUtils.randFloat(-9, 9);

      asteroid.position.y = 8;

      asteroid.userData.speed =
        THREE.MathUtils.randFloat(2, 4);

      asteroid.userData.rotationSpeed =
        THREE.MathUtils.randFloat(-2, 2);

      scene.add(asteroid);

      asteroids.push(asteroid);
    }

    // -----------------------------
    // Collision
    // -----------------------------

    function checkCollision(a, b) {
      const distance =
        a.position.distanceTo(b.position);

      return distance < 1.1;
    }

    // -----------------------------
    // Game loop
    // -----------------------------

    function animate() {
      animationFrame =
        requestAnimationFrame(animate);

      const delta = clock.getDelta();

      if (!stopped) {
        // -----------------------------
        // Player movement
        // -----------------------------

        if (keys.left) {
          player.position.x -=
            game.player.speed * delta;
        }

        if (keys.right) {
          player.position.x +=
            game.player.speed * delta;
        }

        player.position.x =
          THREE.MathUtils.clamp(
            player.position.x,
            -9,
            9
          );

        // -----------------------------
        // Spawn
        // -----------------------------

        const now = performance.now();

        const spawnInterval =
          1000 /
          Math.max(
            game.enemies.spawn_rate,
            1
          );

        if (
          now - lastSpawnTime >
          spawnInterval
        ) {
          spawnAsteroid();
          lastSpawnTime = now;
        }

        // -----------------------------
        // Asteroids
        // -----------------------------

        for (
          let i = asteroids.length - 1;
          i >= 0;
          i--
        ) {
          const asteroid =
            asteroids[i];

          asteroid.position.y -=
            asteroid.userData.speed *
            delta;

          asteroid.rotation.x +=
            asteroid.userData.rotationSpeed *
            delta;

          asteroid.rotation.y +=
            asteroid.userData.rotationSpeed *
            delta;

          // Collision

          if (
            checkCollision(
              player,
              asteroid
            )
          ) {
            stopped = true;
            setGameOver(true);
            break;
          }

          // Destroy asteroid

          if (
            asteroid.position.y < -9
          ) {
            scene.remove(asteroid);

            asteroid.geometry.dispose();
            asteroid.material.dispose();

            asteroids.splice(i, 1);
          }
        }

        // -----------------------------
        // Score
        // -----------------------------

        setScore((currentScore) => {
          return currentScore + delta * 10;
        });
      }

      renderer.render(
        scene,
        camera
      );
    }

    animate();

    // -----------------------------
    // Resize
    // -----------------------------

    function handleResize() {
      if (!containerRef.current) {
        return;
      }

      const width =
        containerRef.current.clientWidth;

      const height =
        containerRef.current.clientHeight;

      const aspect = width / height;

      camera.left = -10 * aspect;
      camera.right = 10 * aspect;
      camera.top = 10;
      camera.bottom = -10;

      camera.updateProjectionMatrix();

      renderer.setSize(
        width,
        height
      );
    }

    window.addEventListener(
      "resize",
      handleResize
    );

    // -----------------------------
    // Cleanup
    // -----------------------------

    return () => {
      cancelAnimationFrame(
        animationFrame
      );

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
        containerRef.current &&
        containerRef.current.contains(
          renderer.domElement
        )
      ) {
        containerRef.current.removeChild(
          renderer.domElement
        );
      }
    };
  }, [game]);

  return (
    <div
      style={{
        position: "relative",
        width: "100%",
        marginTop: "20px",
      }}
    >
      <div
        ref={containerRef}
        style={{
          width: "100%",
          height: "600px",
        }}
      />

      {/* Score */}

      <div
        style={{
          position: "absolute",
          top: "20px",
          left: "20px",
          color: "white",
          fontSize: "24px",
          fontFamily: "monospace",
          pointerEvents: "none",
        }}
      >
        Score: {Math.floor(score)}
      </div>

      {/* Game Over */}

      {gameOver && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            background: "rgba(0, 0, 0, 0.65)",
            color: "white",
          }}
        >
          <h1>GAME OVER</h1>

          <p>
            Score: {Math.floor(score)}
          </p>

          <button
            onClick={onRestart}
            style={{
                padding: "10px 20px",
                fontSize: "18px",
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

export default AsteroidDodge;