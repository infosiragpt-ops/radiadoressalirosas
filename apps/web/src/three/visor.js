import {
  Box3,
  DirectionalLight,
  Group,
  MathUtils,
  Mesh,
  MeshBasicMaterial,
  PerspectiveCamera,
  PlaneGeometry,
  Scene,
  Vector3,
} from "three";
import {
  animationLoop,
  canvasTexture,
  createRenderer,
  destroyRenderer,
  disposeScene,
  loadModel,
  observeSize,
  smoothMotion,
  studioEnvironment,
} from "./base.js";

const FIELD_OF_VIEW = 24;
const IDLE_BEFORE_SPIN = 2.2;
const NOTCH = Math.PI / 10; // the turntable clicks every 18 degrees while it is dragged

function floorShadow() {
  return canvasTexture(128, 128, (g, size) => {
    const shade = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
    shade.addColorStop(0, "rgba(10,20,34,0.34)");
    shade.addColorStop(0.55, "rgba(10,20,34,0.12)");
    shade.addColorStop(1, "rgba(10,20,34,0)");
    g.fillStyle = shade;
    g.fillRect(0, 0, size, size);
  });
}

/** Turntable viewer: drag or use the arrow keys to turn the model; it spins slowly when idle. */
export async function createViewer(container, url, { signal, reducedMotion = false, onNotch } = {}) {
  const model = await loadModel(url);
  if (signal?.aborted) return null;

  const renderer = createRenderer(container, { alpha: true });
  renderer.setClearColor(0x000000, 0);
  renderer.toneMappingExposure = 1.05;
  const canvas = renderer.domElement;

  const scene = new Scene();
  const studio = studioEnvironment(renderer);
  scene.environment = studio.texture;
  const key = new DirectionalLight(0xffffff, 2.4);
  key.position.set(-3, 5, 6);
  const rim = new DirectionalLight(0xdfeaff, 1.1);
  rim.position.set(4, 3, -5);
  scene.add(key, rim);

  const bounds = new Box3().setFromObject(model);
  const size = bounds.getSize(new Vector3());
  model.position.sub(bounds.getCenter(new Vector3()));
  const turntable = new Group();
  turntable.add(model);
  const footprint = Math.hypot(size.x, size.z);
  const shadowTexture = floorShadow();
  const shadow = new Mesh(
    new PlaneGeometry(footprint * 1.5, footprint * 0.85),
    new MeshBasicMaterial({ map: shadowTexture, transparent: true, depthWrite: false, toneMapped: false }),
  );
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = -size.y / 2 - size.y * 0.015;
  turntable.add(shadow);
  scene.add(turntable);

  const camera = new PerspectiveCamera(FIELD_OF_VIEW, 1, 0.05, 100);
  const stopObserving = observeSize(container, renderer, (width, height) => {
    const slope = Math.tan(MathUtils.degToRad(FIELD_OF_VIEW / 2));
    const aspect = width / height;
    const distance = Math.max(size.y / 2 / slope, footprint / 2 / (slope * aspect)) * 1.12 + footprint / 2;
    camera.aspect = aspect;
    camera.position.set(0, size.y * 0.06, distance);
    camera.lookAt(0, 0, 0);
    camera.updateProjectionMatrix();
  });

  const view = { yaw: -0.55, pitch: 0.1, idle: IDLE_BEFORE_SPIN, drag: null };
  const render = () => {
    turntable.rotation.set(view.pitch, view.yaw, 0);
    renderer.render(scene, camera);
  };

  const onDown = (event) => {
    if (event.pointerType === "mouse" && event.button !== 0) return;
    view.drag = { id: event.pointerId, x: event.clientX, y: event.clientY };
    canvas.setPointerCapture?.(event.pointerId);
    canvas.classList.add("is-dragging");
  };
  const onMove = (event) => {
    if (!view.drag || view.drag.id !== event.pointerId) return;
    const notch = Math.floor(view.yaw / NOTCH);
    view.yaw += (event.clientX - view.drag.x) * 0.011;
    if (Math.floor(view.yaw / NOTCH) !== notch) onNotch?.();
    view.pitch = MathUtils.clamp(view.pitch + (event.clientY - view.drag.y) * 0.006, -0.55, 0.7);
    view.drag.x = event.clientX;
    view.drag.y = event.clientY;
    view.idle = 0;
  };
  const onUp = (event) => {
    if (view.drag?.id !== event.pointerId) return;
    view.drag = null;
    canvas.classList.remove("is-dragging");
  };
  const onKey = (event) => {
    const turn = { ArrowLeft: [-0.2, 0], ArrowRight: [0.2, 0], ArrowUp: [0, -0.1], ArrowDown: [0, 0.1] }[event.key];
    if (!turn) return;
    event.preventDefault();
    view.yaw += turn[0];
    view.pitch = MathUtils.clamp(view.pitch + turn[1], -0.55, 0.7);
    view.idle = 0;
    if (reducedMotion) render();
  };
  canvas.addEventListener("pointerdown", onDown);
  canvas.addEventListener("pointermove", onMove);
  canvas.addEventListener("pointerup", onUp);
  canvas.addEventListener("pointercancel", onUp);
  container.addEventListener("keydown", onKey);

  const adapt = smoothMotion(renderer);
  const stopLoop = animationLoop(container, (time, delta) => {
    adapt(delta);
    if (!view.drag) view.idle += delta;
    if (!reducedMotion && view.idle > IDLE_BEFORE_SPIN) view.yaw += delta * 0.4;
    render();
  });
  render();

  return {
    canvas,
    dispose() {
      stopLoop();
      stopObserving();
      container.removeEventListener("keydown", onKey);
      disposeScene(scene);
      shadowTexture.dispose();
      studio.dispose();
      destroyRenderer(renderer);
    },
  };
}
