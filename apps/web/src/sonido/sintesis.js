/**
 * Sound made from arithmetic: no recordings, so nothing to license or download.
 * Every function returns mono samples in [-1, 1]. Loops are built on a circular
 * buffer, so their end always meets their beginning without a click.
 */

const TAU = Math.PI * 2;

export function noise(seed) {
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 2147483648 - 1;
  };
}

/** Two-pole filter over a loop. The first lap only settles the filter; the second is kept. */
function loopFilter(input, sampleRate, type, frequency, q) {
  const w = (TAU * frequency) / sampleRate;
  const alpha = Math.sin(w) / (2 * q);
  const cos = Math.cos(w);
  const gain = type === "bandpass" ? [alpha, 0, -alpha] : type === "highpass"
    ? [(1 + cos) / 2, -(1 + cos), (1 + cos) / 2]
    : [(1 - cos) / 2, 1 - cos, (1 - cos) / 2];
  const a0 = 1 + alpha;
  const [b0, b1, b2, a1, a2] = [gain[0] / a0, gain[1] / a0, gain[2] / a0, (-2 * cos) / a0, (1 - alpha) / a0];
  const output = new Float32Array(input.length);
  let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let lap = 0; lap < 2; lap += 1) {
    for (let i = 0; i < input.length; i += 1) {
      const x = input[i];
      const y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
      x2 = x1; x1 = x; y2 = y1; y1 = y;
      output[i] = y;
    }
  }
  return output;
}

export function normalise(samples, peak = 0.9) {
  let top = 0;
  for (const value of samples) top = Math.max(top, Math.abs(value));
  if (top > 0) for (let i = 0; i < samples.length; i += 1) samples[i] *= peak / top;
  return samples;
}

/**
 * Six-cylinder diesel at cruising speed. Each cylinder fires with its own strength, which is
 * what gives a real engine its uneven growl instead of a pure hum.
 */
export function engineLoop(sampleRate, { rpm = 1320, cycles = 44 } = {}) {
  const firing = (rpm / 60) * 3;
  const step = Math.round(sampleRate / firing);
  const length = step * 6 * cycles;
  const thump = new Float32Array(length);
  const clatter = new Float32Array(length);
  const next = noise(41);
  const strength = [1, 0.84, 0.95, 0.78, 1.04, 0.88];
  const tail = Math.round(sampleRate * 0.05);
  for (let shot = 0; shot < cycles * 6; shot += 1) {
    const level = strength[shot % 6] * (1 + next() * 0.07);
    const start = shot * step + Math.round(next() * step * 0.012);
    for (let i = 0; i < tail; i += 1) {
      const t = i / sampleRate;
      const at = (start + i + length) % length;
      const rise = 1 - Math.exp(-t * 900);
      thump[at] += level * rise * (Math.sin(TAU * 62 * t) * Math.exp(-t * 34) + 0.5 * Math.sin(TAU * 124 * t + 0.6) * Math.exp(-t * 58)
        + 0.22 * Math.sin(TAU * 251 * t) * Math.exp(-t * 95));
      clatter[at] += level * next() * rise * Math.exp(-t * 190);
    }
  }
  // Small speakers cannot play the 66 Hz beat itself: the growl above it carries the engine there.
  const body = normalise(loopFilter(thump, sampleRate, "lowpass", 620, 0.7), 1);
  const driven = body.map((value) => Math.tanh(value * 4 + 0.5));
  const growl = normalise(loopFilter(loopFilter(driven, sampleRate, "highpass", 170, 0.8), sampleRate, "lowpass", 900, 0.7), 1);
  const knock = normalise(loopFilter(loopFilter(clatter, sampleRate, "bandpass", 1500, 0.8), sampleRate, "lowpass", 3200, 0.7), 1);
  const mix = new Float32Array(length);
  for (let i = 0; i < length; i += 1) mix[i] = body[i] * 0.5 + growl[i] * 0.42 + knock[i] * 0.34;
  return normalise(loopFilter(mix, sampleRate, "highpass", 34, 0.7), 0.85);
}

/** Tyres and air rushing past: noise shaped low, with a soft hiss on top. */
export function roadLoop(sampleRate, seconds = 5) {
  const length = Math.round(sampleRate * seconds);
  const white = new Float32Array(length);
  const next = noise(97);
  for (let i = 0; i < length; i += 1) white[i] = next();
  const rumble = normalise(loopFilter(loopFilter(white, sampleRate, "lowpass", 190, 0.6), sampleRate, "highpass", 38, 0.7), 1);
  const tyres = normalise(loopFilter(white, sampleRate, "bandpass", 760, 0.55), 1);
  const air = normalise(loopFilter(white, sampleRate, "bandpass", 2600, 0.5), 1);
  const mix = new Float32Array(length);
  for (let i = 0; i < length; i += 1) mix[i] = rumble[i] * 0.55 + tyres[i] * 0.4 + air[i] * 0.12;
  return normalise(mix, 0.8);
}

/** Twin air horn: two brass trumpets a third apart that build up and die away with the air. */
export function horn(sampleRate, seconds = 1.05) {
  const length = Math.round(sampleRate * (seconds + 0.4));
  const samples = new Float32Array(length);
  const next = noise(5);
  const voices = [[233, 1], [294, 0.86], [349, 0.5]];
  const phase = voices.map(() => 0);
  let breath = 0;
  for (let i = 0; i < length; i += 1) {
    const t = i / sampleRate;
    const attack = 1 - Math.exp(-t * 26);
    const release = t < seconds ? 1 : Math.exp(-(t - seconds) * 15);
    const bend = 1 - 0.045 * Math.exp(-t * 20) - (t > seconds ? (t - seconds) * 0.10 : 0);
    let value = 0;
    voices.forEach(([frequency, level], index) => {
      phase[index] = (phase[index] + (frequency * bend * (1 + 0.0016 * Math.sin(TAU * 5.3 * t + index))) / sampleRate) % 1;
      // A reed opens abruptly and closes slowly: a narrow pulse rich in harmonics.
      let reed = 0;
      for (let h = 1; h <= 12 && h * frequency < sampleRate * 0.4; h += 1) {
        reed += Math.sin(TAU * h * phase[index]) * (h < 3 ? 0.8 : 1 / Math.pow(h - 1, 0.95));
      }
      value += reed * level;
    });
    breath += (next() - breath) * 0.4;
    samples[i] = Math.tanh(value * 0.42) * attack * release + breath * 0.05 * attack * release;
  }
  return normalise(samples, 0.85);
}

/** Air brake release: a short burst of compressed air. */
export function airBrake(sampleRate) {
  const length = Math.round(sampleRate * 0.62);
  const samples = new Float32Array(length);
  const next = noise(77);
  let low = 0;
  let last = 0;
  for (let i = 0; i < length; i += 1) {
    const t = i / sampleRate;
    const white = next();
    low += (white - low) * (0.42 - 0.28 * Math.min(1, t / 0.5));
    last += (low - last) * 0.5;
    const hiss = last;
    samples[i] = hiss * (1 - Math.exp(-t * 240)) * (Math.exp(-t * 7.5) + 0.7 * Math.exp(-t * 55));
  }
  return normalise(samples, 0.8);
}

/** Struck metal: partials that do not line up, each fading at its own pace. */
export function clink(sampleRate, { pitch = 1320, seconds = 0.42 } = {}) {
  const length = Math.round(sampleRate * seconds);
  const samples = new Float32Array(length);
  const partials = [[1, 1, 11], [2.41, 0.55, 17], [3.93, 0.32, 26], [5.67, 0.2, 38]];
  for (let i = 0; i < length; i += 1) {
    const t = i / sampleRate;
    let value = 0;
    for (const [ratio, level, decay] of partials) value += level * Math.sin(TAU * pitch * ratio * t) * Math.exp(-t * decay);
    samples[i] = value * (1 - Math.exp(-t * 3500)) * Math.min(1, (seconds - t) / 0.03);
  }
  return normalise(samples, 0.8);
}

/** A switch or a ratchet tooth: a click too short to have a pitch of its own. */
export function tick(sampleRate, { pitch = 1900 } = {}) {
  const length = Math.round(sampleRate * 0.03);
  const samples = new Float32Array(length);
  const next = noise(13);
  for (let i = 0; i < length; i += 1) {
    const t = i / sampleRate;
    samples[i] = (Math.sin(TAU * pitch * t) * 0.7 + next() * 0.35) * (1 - Math.exp(-t * 6000)) * Math.exp(-t * 230);
  }
  return normalise(samples, 0.8);
}
