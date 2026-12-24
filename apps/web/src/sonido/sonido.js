import { airBrake, clink, engineLoop, horn, roadLoop, tick } from "./sintesis.js";

/**
 * The site's sound. Browsers only allow audio after a click or a key press, so it starts with
 * the visitor's first one, stays quiet in the background and can be muted from every page.
 *
 * States: "waiting" (wanted, no click yet), "on" and "off". The choice is remembered.
 */
const STORAGE_KEY = "radiadores-clau-sonido";
const VOLUME = 0.5;
const listeners = new Set();
const samples = new Map();
const roads = new Set();
const AudioContextClass = typeof window === "undefined" ? null : window.AudioContext || window.webkitAudioContext;

let context = null;
let master = null;
let state = "off";

function readPreference() {
  try {
    return window.localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

function writePreference(value) {
  try {
    window.localStorage.setItem(STORAGE_KEY, value);
  } catch {
    // Private browsing without storage: the choice lasts for this visit.
  }
}

function setState(next) {
  if (state === next) return;
  state = next;
  listeners.forEach((listener) => listener());
}

export const soundSupported = Boolean(AudioContextClass);
export const soundState = () => state;
export function subscribeSound(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function buffer(name, make) {
  if (!samples.has(name)) {
    const data = make(context.sampleRate);
    const created = context.createBuffer(1, data.length, context.sampleRate);
    created.copyToChannel(data, 0);
    samples.set(name, created);
  }
  return samples.get(name);
}

function start() {
  if (!context) {
    try {
      context = new AudioContextClass({ latencyHint: "interactive" });
    } catch {
      setState("off");
      return false;
    }
    master = context.createGain();
    master.gain.value = 0;
    const limiter = context.createDynamicsCompressor();
    limiter.threshold.value = -10;
    limiter.ratio.value = 6;
    master.connect(limiter).connect(context.destination);
  }
  context.resume?.();
  master.gain.cancelScheduledValues(context.currentTime);
  master.gain.setTargetAtTime(VOLUME, context.currentTime, 0.12);
  setState("on");
  roads.forEach((road) => road.open());
  return true;
}

export function turnSoundOn() {
  if (!soundSupported) return;
  writePreference("on");
  if (start()) play("freno", airBrake, 0.22);
}

export function turnSoundOff() {
  writePreference("off");
  setState("off");
  if (!context) return;
  master.gain.cancelScheduledValues(context.currentTime);
  master.gain.setTargetAtTime(0, context.currentTime, 0.05);
  window.setTimeout(() => {
    if (state === "off") context.suspend?.();
  }, 400);
}

function play(name, make, level, { rate = 1, pan = 0 } = {}) {
  if (state !== "on" || context.state === "closed") return;
  const source = context.createBufferSource();
  source.buffer = buffer(name, make);
  source.playbackRate.value = rate;
  const gain = context.createGain();
  gain.gain.value = level;
  source.connect(gain);
  if (pan && context.createStereoPanner) {
    const panner = context.createStereoPanner();
    panner.pan.value = pan;
    gain.connect(panner).connect(master);
  } else {
    gain.connect(master);
  }
  source.start();
}

export const playTick = () => play("tic", tick, 0.12, { rate: 0.96 + Math.random() * 0.08 });
export const playRatchet = () => play("trinquete", (rate) => tick(rate, { pitch: 2700 }), 0.085, { rate: 0.94 + Math.random() * 0.12 });
export const playAdded = () => play("metal", clink, 0.24);
/** `insist` is for the button that says "Bocina": whoever presses it wants to hear it, muted or not. */
export function playHorn({ insist = false } = {}) {
  if (!soundSupported) return;
  if (insist && state !== "on") {
    writePreference("on");
    start();
  }
  play("bocina", horn, 0.42, { pan: 0.25 });
}

/** The road behind the headline: engine, tyres and whatever overtakes. Heard only while on screen. */
export function openRoad(element) {
  let nodes = null;
  let visible = 1;
  const settle = (parameter, value, time = 0.25) => parameter.setTargetAtTime(value, context.currentTime, time);

  const road = {
    open() {
      if (nodes || state !== "on") return;
      const loop = (name, make, level, rate = 1) => {
        const source = context.createBufferSource();
        source.buffer = buffer(name, make);
        source.loop = true;
        source.playbackRate.value = rate;
        const gain = context.createGain();
        gain.gain.value = level;
        source.connect(gain);
        source.start(0, Math.random() * source.buffer.duration);
        return { source, gain };
      };
      const out = context.createGain();
      out.gain.value = 0;
      out.connect(master);
      const engine = loop("motor", engineLoop, 0.26);
      const tyres = loop("pista", roadLoop, 0.17);
      const passer = loop("pista", roadLoop, 0, 1.25);
      const passerEngine = loop("motor", engineLoop, 0, 0.84);
      // The engine is never perfectly steady: its speed drifts as the road does.
      const drift = context.createOscillator();
      const depth = context.createGain();
      drift.frequency.value = 0.11;
      depth.gain.value = 0.022;
      drift.connect(depth).connect(engine.source.playbackRate);
      drift.start();
      const side = context.createStereoPanner?.();
      for (const { gain } of [engine, tyres]) gain.connect(out);
      for (const { gain } of [passer, passerEngine]) gain.connect(side || out);
      side?.connect(out);
      nodes = { out, side, passer, passerEngine, sources: [engine, tyres, passer, passerEngine].map(({ source }) => source).concat(drift) };
      settle(out.gain, visible, 0.9);
    },
    /** `near` goes from 0 to 1 as another vehicle draws level; `pan` says on which side; `speed` tells if it comes or goes. */
    traffic({ near, pan, speed }) {
      if (!nodes || state !== "on") return;
      settle(nodes.passer.gain.gain, near * 0.34, 0.12);
      settle(nodes.passerEngine.gain.gain, near * 0.30, 0.12);
      settle(nodes.passerEngine.source.playbackRate, 0.84 * (1 + speed * 0.05), 0.15);
      if (nodes.side) settle(nodes.side.pan, pan, 0.12);
    },
    close() {
      observer.disconnect();
      roads.delete(road);
      if (!nodes) return;
      const closing = nodes;
      nodes = null;
      settle(closing.out.gain, 0, 0.12);
      closing.sources.forEach((source) => source.stop(context.currentTime + 0.7));
      window.setTimeout(() => closing.out.disconnect(), 900);
    },
  };

  const observer = new IntersectionObserver(([entry]) => {
    visible = Math.min(1, entry.intersectionRatio * 1.4);
    if (nodes) settle(nodes.out.gain, visible);
  }, { threshold: [0, 0.15, 0.3, 0.45, 0.6, 0.75] });
  observer.observe(element);
  roads.add(road);
  road.open();
  return road;
}

const CONTROL = "a[href], button, summary, [role='button'], input[type='checkbox'], input[type='radio'], select";

/** Call once, when the app starts. */
export function installSound() {
  if (!soundSupported) return;
  const quiet = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const preference = readPreference();
  if (preference === "on" || (!preference && !quiet)) setState("waiting");

  document.addEventListener("click", (event) => {
    if (window.location.pathname.startsWith("/admin")) return;
    if (event.target.closest?.("[data-sound-control]")) return;
    if (state === "waiting") start();
    if (event.target.closest?.(CONTROL)) playTick();
  }, true);
  document.addEventListener("visibilitychange", () => {
    if (!context || state !== "on") return;
    if (document.visibilityState === "hidden") context.suspend?.();
    else context.resume?.();
  });
}
