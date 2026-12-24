import {
  ACESFilmicToneMapping,
  CanvasTexture,
  PMREMGenerator,
  SRGBColorSpace,
  WebGLRenderer,
} from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const cache = new Map();

/** Loads a GLB once and hands out independent copies of its scene graph. */
export function loadModel(url) {
  if (!cache.has(url)) {
    const pending = loader.loadAsync(url);
    pending.catch(() => cache.delete(url));
    cache.set(url, pending);
  }
  return cache.get(url).then((gltf) => gltf.scene.clone(true));
}

export function createRenderer(container, { alpha = false } = {}) {
  const canvas = document.createElement("canvas");
  canvas.setAttribute("aria-hidden", "true");
  const renderer = new WebGLRenderer({ canvas, alpha, antialias: true, powerPreference: "high-performance" });
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  container.append(canvas);
  return renderer;
}

export function studioEnvironment(renderer) {
  const generator = new PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  const target = generator.fromScene(room, 0.04);
  room.dispose();
  generator.dispose();
  return target;
}

export function canvasTexture(width, height, draw) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext("2d"), width, height);
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  return texture;
}

/** Tracks the container size and keeps the drawing buffer in step with it. */
export function observeSize(container, renderer, onResize) {
  const apply = () => {
    const width = Math.max(1, container.clientWidth);
    const height = Math.max(1, container.clientHeight);
    renderer.setSize(width, height, false);
    onResize(width, height);
  };
  const observer = new ResizeObserver(apply);
  observer.observe(container);
  apply();
  return () => observer.disconnect();
}

/** Call it once per frame: while the device cannot keep 30 fps, the picture gets less dense. */
export function smoothMotion(renderer) {
  const SAMPLE = 45;
  let frames = -20; // the first ones compile shaders and upload geometry
  let seconds = 0;
  return (delta) => {
    if (!delta) return;
    frames += 1;
    if (frames <= 0) return;
    seconds += delta;
    if (frames < SAMPLE) return;
    const ratio = renderer.getPixelRatio();
    if (seconds / frames > 1 / 30 && ratio > 1) renderer.setPixelRatio(Math.max(1, ratio * 0.75));
    frames = 0;
    seconds = 0;
  };
}

/** Runs `frame(seconds, delta)` only while the container is on screen and the tab is visible. */
export function animationLoop(container, frame) {
  let request = 0;
  let onScreen = true;
  let previous = 0;
  let elapsed = 0;
  const tick = (now) => {
    request = 0;
    const delta = previous ? Math.min(0.1, (now - previous) / 1000) : 0;
    previous = now;
    elapsed += delta;
    frame(elapsed, delta);
    schedule();
  };
  const schedule = () => {
    if (!request && onScreen && document.visibilityState === "visible") {
      request = requestAnimationFrame(tick);
    }
  };
  const pause = () => {
    previous = 0;
    schedule();
  };
  const observer = new IntersectionObserver(([entry]) => {
    onScreen = entry.isIntersecting;
    pause();
  });
  observer.observe(container);
  document.addEventListener("visibilitychange", pause);
  schedule();
  return () => {
    cancelAnimationFrame(request);
    observer.disconnect();
    document.removeEventListener("visibilitychange", pause);
  };
}

export function disposeScene(scene) {
  scene.traverse((node) => {
    if (!node.isMesh && !node.isSprite && !node.isLine) return;
    node.geometry?.dispose();
    for (const material of [].concat(node.material || [])) {
      for (const value of Object.values(material)) {
        if (value?.isTexture) value.dispose();
      }
      material.dispose();
    }
  });
}

export function destroyRenderer(renderer) {
  renderer.dispose();
  renderer.forceContextLoss();
  renderer.domElement.remove();
}
