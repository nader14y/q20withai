// پس‌زمینه‌ی سه‌بعدی (three.js): کره‌های شیشه‌ای که آرام شناورند و با هر جواب می‌تپند. فقط تزئینی است:
// اگر WebGL نباشد یا کاربر «کاهش حرکت» خواسته باشد، بازی بدون آن کامل کار می‌کند.
import { Scene, PerspectiveCamera, WebGLRenderer, SphereGeometry, MeshStandardMaterial, Mesh, Group, AmbientLight, DirectionalLight,
  PointLight, Color, BufferGeometry, Float32BufferAttribute, Points, PointsMaterial, AdditiveBlending, Clock } from "./vendor/three-lite.js";

const TONES = { yes: 0x6fa77f, no: 0xe8895f, unknown: 0xe3b94f, correct: 0x4a8a5e, base: 0x8fb39a };
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
const gsap = window.gsap;

function start() {
  const canvas = document.getElementById("fx");
  if (!canvas) return;
  let renderer;
  try { renderer = new WebGLRenderer({ canvas, alpha: true, antialias: true }); } catch { canvas.hidden = true; return; }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  const scene = new Scene();
  const camera = new PerspectiveCamera(50, 1, 0.1, 100);
  camera.position.z = 14;
  scene.add(new AmbientLight(0xffffff, 1.4));
  const sun = new DirectionalLight(0xffffff, 2.2); sun.position.set(4, 6, 8); scene.add(sun);
  const warm = new PointLight(0xe8895f, 40, 40); warm.position.set(-8, -4, 6); scene.add(warm);

  const orbs = new Group(); scene.add(orbs);
  const geometry = new SphereGeometry(1, 40, 40);
  for (let i = 0; i < 16; i++) {
    const material = new MeshStandardMaterial({ color: new Color(TONES.base), roughness: 0.25, metalness: 0.1, transparent: true, opacity: 0.5 });
    const mesh = new Mesh(geometry, material);
    const size = 0.5 + (i % 5) * 0.42;
    mesh.userData = { size, phase: i * 1.7, speed: 0.15 + (i % 4) * 0.06, home: [((i * 37) % 28) - 14, ((i * 53) % 16) - 8, -((i * 29) % 9)] };
    mesh.scale.setScalar(size); mesh.position.set(...mesh.userData.home);
    orbs.add(mesh);
  }

  const N = 120, positions = new Float32Array(N * 3);
  for (let i = 0; i < N * 3; i++) positions[i] = (Math.sin(i * 12.9898) * 43758.5453 % 1) * (i % 3 === 2 ? 6 : 30);
  const dust = new BufferGeometry(); dust.setAttribute("position", new Float32BufferAttribute(positions, 3));
  const dustMaterial = new PointsMaterial({ size: 0.07, color: 0xffffff, transparent: true, opacity: 0.8, blending: AdditiveBlending });
  const points = new Points(dust, dustMaterial); scene.add(points);

  function resize() {
    const w = innerWidth, h = innerHeight;
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  addEventListener("resize", resize); resize();

  let mx = 0, my = 0;
  addEventListener("pointermove", e => { mx = e.clientX / innerWidth - 0.5; my = e.clientY / innerHeight - 0.5; }, { passive: true });

  const clock = new Clock();
  function frame() {
    const t = clock.getElapsedTime();
    orbs.children.forEach(o => {
      const d = o.userData;
      o.position.x = d.home[0] + Math.sin(t * d.speed + d.phase) * 1.2;
      o.position.y = d.home[1] + Math.cos(t * d.speed * 1.3 + d.phase) * 1.0;
    });
    points.rotation.y = t * 0.02;
    camera.position.x += (mx * 2 - camera.position.x) * 0.03;
    camera.position.y += (-my * 1.4 - camera.position.y) * 0.03;
    camera.lookAt(0, 0, 0);
    renderer.render(scene, camera);
  }
  if (reduced) { frame(); } else {
    renderer.setAnimationLoop(() => { if (!document.hidden) frame(); });
  }

  // با هر جواب: کره‌ها رنگ جواب را می‌گیرند و می‌تپند؛ بعد آرام به رنگ اصلی برمی‌گردند
  window.FX = {
    ready: true,
    pulse(kind) {
      if (reduced || !gsap) return;
      const color = new Color(TONES[kind] ?? TONES.base), base = new Color(TONES.base);
      orbs.children.forEach((o, i) => {
        o.material.color.copy(color);
        gsap.to(o.material.color, { r: base.r, g: base.g, b: base.b, duration: 1.8, delay: 0.15 });
        gsap.fromTo(o.scale, { x: o.userData.size * 1.35, y: o.userData.size * 1.35, z: o.userData.size * 1.35 },
          { x: o.userData.size, y: o.userData.size, z: o.userData.size, duration: 1.2, delay: i * 0.02, ease: "elastic.out(1,0.4)" });
      });
    },
    burst() {
      if (reduced || !gsap) return;
      this.pulse("correct");
      gsap.fromTo(points.scale, { x: 1, y: 1, z: 1 }, { x: 1.6, y: 1.6, z: 1.6, duration: 0.5, yoyo: true, repeat: 1, ease: "power2.out" });
      gsap.fromTo(dustMaterial, { size: 0.07 }, { size: 0.25, duration: 0.5, yoyo: true, repeat: 1 });
    },
  };
}

start();
