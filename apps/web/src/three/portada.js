import {
  AdditiveBlending,
  BoxGeometry,
  Box3,
  Color,
  CylinderGeometry,
  DirectionalLight,
  EquirectangularReflectionMapping,
  Fog,
  Group,
  HemisphereLight,
  MathUtils,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  OrthographicCamera,
  PCFShadowMap,
  PerspectiveCamera,
  PlaneGeometry,
  PMREMGenerator,
  Quaternion,
  Raycaster,
  RepeatWrapping,
  Scene,
  ShaderMaterial,
  SphereGeometry,
  Sprite,
  SpriteMaterial,
  Vector2,
  Vector3,
} from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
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
import busUrl from "../modelos/bus-interprovincial.glb?url";
import cabinaAvanzadaUrl from "../modelos/camion-cabina-avanzada.glb?url";
import convencionalUrl from "../modelos/camion-convencional.glb?url";
import convencionalMovilUrl from "../modelos/camion-convencional-movil.glb?url";
import intercoolerUrl from "../modelos/intercooler.glb?url";
import flujoCruzadoUrl from "../modelos/radiador-flujo-cruzado.glb?url";
import radiadorUrl from "../modelos/radiador-bhtb4763002.glb?url";

const SPEED = 17; // metres per second the road slides under the convoy
const SEGMENT = 120; // length of one repeating stretch of roadside
const DASH_PERIOD = 12;
const HAZE = "#ecd6b8";

function random(seed) {
  let state = seed;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function skyTexture() {
  const texture = canvasTexture(1024, 512, (g, width, height) => {
    const sky = g.createLinearGradient(0, 0, 0, height);
    sky.addColorStop(0, "#164a8e");
    sky.addColorStop(0.36, "#3f86cb");
    sky.addColorStop(0.455, "#8fc0e6");
    sky.addColorStop(0.487, "#dfe3dc");
    sky.addColorStop(0.497, HAZE);
    sky.addColorStop(0.505, "#b99a70");
    sky.addColorStop(0.62, "#77664f");
    sky.addColorStop(1, "#4b4136");
    g.fillStyle = sky;
    g.fillRect(0, 0, width, height);
    // Low sun behind the camera: it warms the reflections without sitting in frame.
    const sun = g.createRadialGradient(width * 0.7, height * 0.4, 0, width * 0.7, height * 0.4, height * 0.36);
    sun.addColorStop(0, "rgba(255,244,214,1)");
    sun.addColorStop(0.12, "rgba(255,226,170,0.85)");
    sun.addColorStop(1, "rgba(255,214,150,0)");
    g.fillStyle = sun;
    g.fillRect(0, 0, width, height * 0.5);
    // Thin, stretched clouds low over the horizon.
    const next = random(23);
    for (let i = 0; i < 26; i += 1) {
      const x = next() * width;
      const y = height * (0.385 + next() * 0.085);
      const reach = 34 + next() * 70;
      g.save();
      g.translate(x, y);
      g.scale(1, 0.085 + next() * 0.05);
      const cloud = g.createRadialGradient(0, 0, 0, 0, 0, reach);
      cloud.addColorStop(0, `rgba(255,255,255,${0.5 + next() * 0.3})`);
      cloud.addColorStop(1, "rgba(255,255,255,0)");
      g.fillStyle = cloud;
      g.fillRect(-reach, -reach, reach * 2, reach * 2);
      g.restore();
    }
  });
  texture.mapping = EquirectangularReflectionMapping;
  return texture;
}

function roadTexture() {
  const texture = canvasTexture(512, 384, (g, width, height) => {
    g.fillStyle = "#3b3e44";
    g.fillRect(0, 0, width, height);
    const next = random(7);
    for (let i = 0; i < 5200; i += 1) {
      const tone = 46 + Math.floor(next() * 44);
      g.fillStyle = `rgba(${tone},${tone},${tone + 4},0.55)`;
      g.fillRect(next() * width, next() * height, 1.6, 1.6);
    }
    const metre = width / 17;
    const lane = (x) => width / 2 + x * metre;
    g.fillStyle = "rgba(20,21,24,0.22)";
    for (const centre of [-3.7, 0, 3.7]) {
      for (const track of [-0.95, 0.95]) g.fillRect(lane(centre + track) - 9, 0, 18, height);
    }
    g.fillStyle = "#b99a70";
    g.fillRect(0, 0, lane(-7.3), height);
    g.fillRect(lane(7.3), 0, width, height);
    g.fillStyle = "#f2f2ee";
    g.fillRect(lane(-5.6) - 2.5, 0, 5, height);
    g.fillStyle = "#f1c232";
    g.fillRect(lane(5.6) - 2.5, 0, 5, height);
    g.fillStyle = "#f2f2ee";
    for (const x of [-1.85, 1.85]) g.fillRect(lane(x) - 2.5, 0, 5, height * (4 / DASH_PERIOD));
  });
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.repeat.set(1, 600 / DASH_PERIOD);
  return texture;
}

function sandTexture() {
  const texture = canvasTexture(256, 256, (g, width, height) => {
    g.fillStyle = "#c7a672";
    g.fillRect(0, 0, width, height);
    const next = random(21);
    for (let i = 0; i < 2600; i += 1) {
      const light = next() > 0.5;
      g.fillStyle = light ? "rgba(236,208,160,0.5)" : "rgba(150,118,76,0.45)";
      const size = 1 + next() * 3;
      g.fillRect(next() * width, next() * height, size * 2.4, size);
    }
  });
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.repeat.set(30, 30);
  return texture;
}

function softShadowTexture() {
  return canvasTexture(128, 256, (g, width, height) => {
    g.clearRect(0, 0, width, height);
    for (let step = 0; step < 22; step += 1) {
      g.fillStyle = "rgba(8,10,14,0.075)";
      const inset = 6 + step * 1.9;
      g.beginPath();
      g.roundRect(inset, inset, width - inset * 2, height - inset * 2, 26);
      g.fill();
    }
  });
}

function glowTexture() {
  return canvasTexture(64, 64, (g, width) => {
    const glow = g.createRadialGradient(width / 2, width / 2, 0, width / 2, width / 2, width / 2);
    glow.addColorStop(0, "rgba(255,255,255,1)");
    glow.addColorStop(0.25, "rgba(255,255,255,0.55)");
    glow.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = glow;
    g.fillRect(0, 0, width, width);
  });
}

/** One repeating stretch of roadside: marker posts, power poles, dunes and rocks. */
function roadsideSegment(materials) {
  const next = random(11);
  const parts = { post: [], reflector: [], pole: [], dune: [], rock: [] };
  const place = (list, geometry, x, y, z, scale = [1, 1, 1], turn = 0) => {
    const matrix = new Matrix4().compose(
      new Vector3(x, y, z),
      new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), turn),
      new Vector3(...scale),
    );
    list.push(geometry.clone().applyMatrix4(matrix));
  };
  const post = new BoxGeometry(0.12, 1.0, 0.06);
  const reflector = new BoxGeometry(0.13, 0.16, 0.07);
  const pole = new CylinderGeometry(0.09, 0.14, 9, 8);
  const arm = new BoxGeometry(2.6, 0.1, 0.12);
  const lamp = new BoxGeometry(0.8, 0.13, 0.32);
  const dune = new SphereGeometry(1, 14, 8);
  const rock = new SphereGeometry(1, 6, 5);

  for (let z = 0; z < SEGMENT; z += 20) {
    for (const x of [-8.3, 8.3]) {
      place(parts.post, post, x, 0.5, z);
      place(parts.reflector, reflector, x, 0.82, z);
    }
  }
  for (let z = 10; z < SEGMENT; z += 40) {
    place(parts.pole, pole, -11.5, 4.5, z);
    place(parts.pole, arm, -10.3, 8.95, z);
    place(parts.pole, lamp, -9.2, 8.9, z);
  }
  for (let i = 0; i < 16; i += 1) {
    const x = -(20 + next() * 95);
    const size = 7 + next() * 16;
    place(parts.dune, dune, x, -size * 0.1, next() * SEGMENT, [size * 1.7, size * (0.16 + next() * 0.2), size], next() * 3);
  }
  for (let i = 0; i < 26; i += 1) {
    const side = next() > 0.25 ? -1 : 1;
    const x = side * (10 + next() * 34);
    const size = 0.18 + next() * 0.55;
    place(parts.rock, rock, x, size * 0.2, next() * SEGMENT, [size * 1.4, size * 0.7, size], next() * 3);
  }

  const segment = new Group();
  for (const [name, list] of Object.entries(parts)) {
    const merged = mergeGeometries(list);
    list.forEach((geometry) => geometry.dispose());
    segment.add(new Mesh(merged, materials[name]));
  }
  [post, reflector, pole, arm, lamp, dune, rock].forEach((geometry) => geometry.dispose());
  return segment;
}

function distantRange(colour, distance, height, seed) {
  const next = random(seed);
  const geometry = new SphereGeometry(1, 10, 6);
  const peaks = [];
  for (let i = 0; i < 16; i += 1) {
    const size = 40 + next() * 70;
    const matrix = new Matrix4().compose(
      new Vector3(-distance - next() * 60, -size * 0.12, 160 - i * 44 + next() * 20),
      new Quaternion(),
      new Vector3(size * 0.9, height * (0.5 + next() * 0.7), size * 1.5),
    );
    peaks.push(geometry.clone().applyMatrix4(matrix));
  }
  const merged = mergeGeometries(peaks);
  peaks.forEach((peak) => peak.dispose());
  geometry.dispose();
  return new Mesh(merged, new MeshBasicMaterial({ color: colour, fog: false }));
}

function prepareVehicle(model, glow, shadowTexture, length) {
  const vehicle = new Group();
  const wheels = [];
  const lamps = [];
  model.traverse((node) => {
    if (node.name.startsWith("rueda_")) wheels.push(node);
    if (node.name.startsWith("luz_")) lamps.push(node);
    // Mirror-like glass would turn the windscreens into flat sky-blue panels.
    if (node.material?.name === "vidrio") node.material.envMapIntensity = 0.55;
    if (node.material?.name === "luna") node.material.envMapIntensity = 0.7;
  });
  for (const lamp of lamps) {
    const head = lamp.name.startsWith("luz_faro");
    const sprite = new Sprite(new SpriteMaterial({
      map: glow,
      color: head ? 0xfff0cf : 0xff2a14,
      blending: AdditiveBlending,
      depthWrite: false,
      transparent: true,
      opacity: head ? 0.6 : 0.5,
      toneMapped: false,
    }));
    sprite.scale.setScalar(head ? 1.05 : 0.8);
    lamp.add(sprite);
  }
  const shadow = new Mesh(
    new PlaneGeometry(4.6, length + 3.4),
    new MeshBasicMaterial({ map: shadowTexture, transparent: true, depthWrite: false, toneMapped: false }),
  );
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.set(-0.55, 0.03, -length / 2 - 0.5);
  shadow.renderOrder = 1;
  const body = new Group();
  body.add(model);
  vehicle.add(shadow, body);
  const headlights = lamps.filter((lamp) => lamp.name.startsWith("luz_faro")).map((lamp) => lamp.children[0]);
  return { vehicle, body, wheels, headlights };
}

/** The lead truck never leaves its spot, so its sun shadow is drawn once and kept. */
function castSunShadow(renderer, sun, vehicle, length, tarmac) {
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  vehicle.traverse((node) => {
    if (!node.isMesh || node.material.transparent) return;
    node.castShadow = true;
    node.receiveShadow = true;
  });
  tarmac.receiveShadow = true;
  sun.castShadow = true;
  const direction = sun.position.clone();
  sun.target.position.set(0, 1.6, -length / 2);
  sun.position.copy(sun.target.position).addScaledVector(direction.normalize(), 24);
  const size = renderer.capabilities.maxTextureSize >= 4096 && !window.matchMedia(STACKED).matches ? 4096 : 2048;
  sun.shadow.mapSize.set(size, size);
  sun.shadow.radius = 2.2;
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = 0.018;
  Object.assign(sun.shadow.camera, { left: -9.5, right: 9.5, top: 8, bottom: -8, near: 6, far: 44 });
  sun.shadow.camera.updateProjectionMatrix();
}

const overlayShader = {
  uniforms: { tint: { value: new Color("#0b2238") }, tall: { value: 0 }, edge: { value: 0.42 } },
  vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }",
  fragmentShader: `
    uniform vec3 tint;
    uniform float tall;
    uniform float edge;
    varying vec2 vUv;
    void main() {
      float wide = 0.94 * (1.0 - smoothstep(edge * 0.57, min(edge * 1.57, 0.96), vUv.x)) + 0.2 * (1.0 - smoothstep(0.0, 0.5, vUv.y));
      float narrow = 0.96 * (1.0 - smoothstep(0.0, 0.46, vUv.y));
      gl_FragColor = vec4(tint, clamp(mix(wide, narrow, tall), 0.0, 1.0));
      #include <colorspace_fragment>
    }`,
};

/** Framing for the road shot and the floating radiators, by canvas shape. */
// Mirrors .home-hero-copy in home.css: the headline column the wide shot must leave clear.
const COPY = { width: 520, margin: 28, max: 1272 };
const STACKED = "(max-width: 980px)"; // below this the canvas sits above the headline

function layoutFor(width, height) {
  const aspect = width / height;
  if (window.matchMedia(STACKED).matches) {
    const reach = Math.min(0.66, 0.76 / aspect);
    const side = MathUtils.clamp(aspect / 1.15, 0.78, 1); // narrow phones: keep the outer pair inside the frame
    return {
      tall: 1,
      edge: 0.5,
      fov: MathUtils.clamp(MathUtils.radToDeg(2 * Math.atan(0.345 / aspect)), 26, 46),
      camera: [8, 2.4, 11.5],
      target: [0.3, 0.2, -6],
      shift: 0,
      radiators: [
        { x: 0, y: -0.48, size: 0.42 },
        { x: -reach, y: -0.56, size: 0.24 * side },
        { x: reach, y: -0.56, size: 0.26 * side },
      ],
    };
  }
  const copyRight = Math.max(COPY.margin, (width - COPY.max) / 2) + COPY.width;
  const free = width - copyRight;
  const main = Math.min(0.4, (0.36 * free) / (0.86 * height));
  const scale = main / 0.4;
  const spot = (along) => ((copyRight + along * free) / width) * 2 - 1;
  return {
    tall: 0,
    edge: copyRight / width,
    fov: MathUtils.clamp(MathUtils.radToDeg(2 * Math.atan((0.345 * height) / free)), 22, 44),
    camera: [8.4, 2.6, 10.5],
    target: [-0.6, 1.75, -6.5],
    shift: -copyRight / width / 2 + 0.035,
    radiators: [
      // Under the trailer and beside the bumper: the truck's face stays clear.
      { x: spot(0.84), y: -0.5, size: main },
      { x: spot(0.14), y: -0.745, size: 0.18 * scale },
      { x: spot(0.5), y: -0.7, size: 0.21 * scale },
    ],
  };
}

export async function createHero(container, { signal, reducedMotion = false, onTraffic, onTruck } = {}) {
  const models = await Promise.all(
    [window.matchMedia(STACKED).matches ? convencionalMovilUrl : convencionalUrl, cabinaAvanzadaUrl, busUrl, radiadorUrl, intercoolerUrl, flujoCruzadoUrl].map(loadModel),
  );
  if (signal?.aborted) return null;

  const renderer = createRenderer(container);
  renderer.autoClear = false;
  renderer.toneMappingExposure = 1.02;

  // --- Road shot -------------------------------------------------------------
  const scene = new Scene();
  const sky = skyTexture();
  const generator = new PMREMGenerator(renderer);
  const skyEnvironment = generator.fromEquirectangular(sky);
  generator.dispose();
  scene.background = sky;
  scene.environment = skyEnvironment.texture;
  scene.environmentIntensity = 1.15;
  scene.fog = new Fog(HAZE, 48, 128);

  const sun = new DirectionalLight(0xfff0d8, 3.1);
  sun.position.set(12, 13, 17);
  scene.add(sun, new HemisphereLight(0xc4dcff, 0xc7a672, 0.55));

  const anisotropy = renderer.capabilities.getMaxAnisotropy();
  const sand = sandTexture();
  const road = roadTexture();
  road.anisotropy = sand.anisotropy = anisotropy;
  const ground = new Mesh(new PlaneGeometry(600, 600), new MeshStandardMaterial({ map: sand, roughness: 1 }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(0, -0.03, -150);
  const tarmac = new Mesh(new PlaneGeometry(17, 600), new MeshStandardMaterial({ map: road, roughness: 0.86 }));
  tarmac.rotation.x = -Math.PI / 2;
  tarmac.position.set(0, 0, -150);
  scene.add(ground, tarmac, distantRange("#c9b49a", 230, 34, 3), distantRange("#b7a48f", 150, 18, 5));

  const roadsideMaterials = {
    post: new MeshStandardMaterial({ color: 0xf1f1ee, roughness: 0.7 }),
    reflector: new MeshStandardMaterial({ color: 0xe8641b, emissive: 0xe8641b, emissiveIntensity: 0.5 }),
    pole: new MeshStandardMaterial({ color: 0x8d949b, metalness: 0.6, roughness: 0.5 }),
    dune: new MeshStandardMaterial({ color: 0xcdae7c, roughness: 1 }),
    rock: new MeshStandardMaterial({ color: 0x8a7458, roughness: 1, flatShading: true }),
  };
  const template = roadsideSegment(roadsideMaterials);
  const segments = [0, 1, 2].map((index) => {
    const copy = index ? template.clone() : template;
    scene.add(copy);
    return copy;
  });

  const glow = glowTexture();
  const shadowTexture = softShadowTexture();
  const convoy = [
    { ...prepareVehicle(models[0], glow, shadowTexture, 16.4), lane: 0, start: 0, drift: 0, phase: 0 },
    // The second truck follows in the same lane and the bus overtakes on the far one,
    // so nothing ever drives between the camera and the lettered trailer.
    { ...prepareVehicle(models[1], glow, shadowTexture, 13.8), lane: 0, start: -37, drift: 0, phase: 1.7 },
    { ...prepareVehicle(models[2], glow, shadowTexture, 14), lane: -3.7, start: -64, drift: 3.6, phase: 3.1 },
  ];
  for (const { vehicle } of convoy) scene.add(vehicle);
  scene.add(sun.target);
  castSunShadow(renderer, sun, convoy[0].body, 16.4, tarmac);

  const camera = new PerspectiveCamera(30, 1, 0.5, 700);

  // --- Tint behind the headline ------------------------------------------------
  const overlayScene = new Scene();
  const overlay = new ShaderMaterial({ ...overlayShader, transparent: true, depthTest: false, depthWrite: false });
  overlayScene.add(new Mesh(new PlaneGeometry(2, 2), overlay));
  const overlayCamera = new OrthographicCamera(-1, 1, 1, -1, 0, 1);

  // --- Floating radiators ------------------------------------------------------
  const showcase = new Scene();
  const studio = studioEnvironment(renderer);
  showcase.environment = studio.texture;
  showcase.environmentIntensity = 0.62;
  const key = new DirectionalLight(0xffffff, 1.5);
  key.position.set(-4, 6, 8);
  const rim = new DirectionalLight(0xffc48a, 1.6);
  rim.position.set(6, 2, -6);
  showcase.add(key, rim);
  const showcaseCamera = new PerspectiveCamera(26, 1, 0.1, 50);
  showcaseCamera.position.set(0, 0, 12);
  const radiators = [
    // They swing instead of turning all the way round, so the core always faces the visitor.
    { model: models[3], height: 1.1, yaw: -0.3, swing: 0.5, rate: 0.5, phase: 0.4 },
    { model: models[4], height: 0.66, yaw: 0.34, swing: 0.55, rate: 0.42, phase: 2.2 },
    { model: models[5], height: 0.76, yaw: -0.36, swing: 0.5, rate: 0.46, phase: 4.1 },
  ].map((item) => {
    const pivot = new Group();
    pivot.add(item.model);
    showcase.add(pivot);
    return { ...item, pivot };
  });

  const lead = convoy[0];
  const leadBounds = new Box3().setFromObject(lead.body);
  const bus = convoy[2];
  let flashing = 0; // seconds left of headlight flash after the horn
  let layout = layoutFor(1, 1);
  let lastTime = reducedMotion ? 7.5 : 0;
  const pointer = { x: 0, y: 0, easedX: 0, easedY: 0 };
  const lookAt = new Vector3();

  const stopObserving = observeSize(container, renderer, (width, height) => {
    layout = layoutFor(width, height);
    overlay.uniforms.tall.value = layout.tall;
    overlay.uniforms.edge.value = layout.edge;
    camera.aspect = showcaseCamera.aspect = width / height;
    camera.fov = layout.fov;
    if (layout.shift) camera.setViewOffset(width, height, width * layout.shift, 0, width, height);
    else camera.clearViewOffset();
    camera.updateProjectionMatrix();
    showcaseCamera.updateProjectionMatrix();
    const halfHeight = Math.tan(MathUtils.degToRad(showcaseCamera.fov / 2)) * showcaseCamera.position.z;
    radiators.forEach((item, index) => {
      const spot = layout.radiators[index];
      const depth = index ? -1.5 : 0;
      const far = (showcaseCamera.position.z - depth) / showcaseCamera.position.z;
      const reach = halfHeight * far;
      item.home = new Vector3(spot.x * reach * showcaseCamera.aspect, spot.y * reach, depth);
      item.pivot.scale.setScalar((spot.size * reach * 2) / item.height);
    });
    draw(lastTime, 0);
  });

  function draw(time, delta) {
    lastTime = time;
    const travelled = time * SPEED;
    road.offset.y = -(travelled / DASH_PERIOD) % 1;
    sand.offset.y = -(travelled / 20) % 1;
    segments.forEach((segment, index) => {
      segment.position.z = 60 - index * SEGMENT - (travelled % SEGMENT);
    });
    for (const item of convoy) {
      const span = 150;
      const z = MathUtils.euclideanModulo(item.start + item.drift * time + 118, span) - 118;
      item.vehicle.position.set(item.lane, 0, z);
      item.body.position.y = Math.sin(time * 6.2 + item.phase) * 0.012;
      item.body.rotation.x = Math.sin(time * 3.1 + item.phase) * 0.0025;
      const turn = (SPEED + item.drift) * delta / 0.52;
      for (const wheel of item.wheels) wheel.rotation.x += turn;
    }
    if (delta) {
      // The bus is loudest when its middle is level with the camera, and fades on both sides.
      const gap = bus.vehicle.position.z - 7 - layout.camera[2];
      onTraffic?.({
        near: Math.max(0, 1 - Math.abs(gap) / 46) ** 2,
        pan: MathUtils.clamp(0.15 - gap / 60, -0.7, 0.7),
        speed: MathUtils.clamp(-gap / 12, -1, 1),
      });
    }
    flashing = Math.max(0, flashing - delta);
    const beam = flashing > 0 && Math.sin(flashing * 21) > -0.2;
    for (const light of lead.headlights) {
      light.scale.setScalar(beam ? 2.7 : 1.05);
      light.material.opacity = beam ? 1 : 0.6;
    }

    pointer.easedX += (pointer.x - pointer.easedX) * 0.05;
    pointer.easedY += (pointer.y - pointer.easedY) * 0.05;
    const sway = Math.sin(time * 0.22);
    camera.position.set(
      layout.camera[0] + sway * 0.5 + pointer.easedX * 0.9,
      layout.camera[1] + Math.sin(time * 0.31) * 0.12 - pointer.easedY * 0.35,
      layout.camera[2] + Math.cos(time * 0.22) * 0.6,
    );
    lookAt.set(...layout.target);
    camera.lookAt(lookAt);

    for (const item of radiators) {
      if (!item.home) continue;
      item.pivot.position.set(item.home.x, item.home.y + Math.sin(time * 0.9 + item.phase) * 0.07, item.home.z);
      item.pivot.rotation.set(
        -0.06 + pointer.easedY * 0.12,
        item.yaw + Math.sin(time * item.rate + item.phase) * item.swing + pointer.easedX * 0.25,
        Math.sin(time * 0.6 + item.phase) * 0.025,
      );
    }

    renderer.clear();
    renderer.render(scene, camera);
    renderer.render(overlayScene, overlayCamera);
    renderer.clearDepth();
    renderer.render(showcase, showcaseCamera);
  }

  const ray = new Raycaster();
  const aim = new Vector2();
  // The headline sits over the canvas, so the whole section listens for clicks on the truck.
  const stage = container.closest("section") || container;
  const overTruck = (event) => {
    if (event.target.closest?.("a, button, input, form, h1, p")) return false;
    const box = renderer.domElement.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) return false;
    aim.set(((event.clientX - box.left) / box.width) * 2 - 1, 1 - ((event.clientY - box.top) / box.height) * 2);
    ray.setFromCamera(aim, camera);
    return ray.ray.intersectsBox(leadBounds);
  };
  const onClick = (event) => {
    if (overTruck(event)) onTruck?.();
  };
  const onHover = (event) => {
    stage.style.cursor = overTruck(event) ? "pointer" : "";
  };
  stage.addEventListener("click", onClick);
  stage.addEventListener("pointermove", onHover, { passive: true });

  const onPointer = (event) => {
    const box = container.getBoundingClientRect();
    pointer.x = MathUtils.clamp(((event.clientX - box.left) / box.width) * 2 - 1, -1, 1);
    pointer.y = MathUtils.clamp(((event.clientY - box.top) / box.height) * 2 - 1, -1, 1);
  };
  const adapt = smoothMotion(renderer);
  const stopLoop = reducedMotion ? () => {} : animationLoop(container, (time, delta) => {
    adapt(delta);
    draw(time, delta);
  });
  if (!reducedMotion) window.addEventListener("pointermove", onPointer, { passive: true });
  draw(lastTime, 0);

  return {
    canvas: renderer.domElement,
    flash() {
      if (!reducedMotion) flashing = 0.9;
    },
    dispose() {
      stage.removeEventListener("click", onClick);
      stage.removeEventListener("pointermove", onHover);
      stage.style.cursor = "";
      stopLoop();
      stopObserving();
      window.removeEventListener("pointermove", onPointer);
      [scene, overlayScene, showcase].forEach(disposeScene);
      [sky, skyEnvironment, studio, glow, shadowTexture].forEach((resource) => resource.dispose());
      destroyRenderer(renderer);
    },
  };
}
