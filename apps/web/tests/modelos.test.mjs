import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import test from "node:test";

const web = new URL("../", import.meta.url);
const medidas = JSON.parse(readFileSync(new URL("src/modelos/medidas.json", web), "utf8"));
const catalogo = JSON.parse(readFileSync(new URL("src/modelos/catalogo.json", web), "utf8"));
const catalog = JSON.parse(readFileSync(new URL("../../data/catalog.json", web), "utf8"));
const TOLERANCE_MM = 0.05;

function readGltf(file) {
  const glb = readFileSync(file);
  assert.equal(glb.readUInt32LE(0), 0x46546c67, "GLB header");
  const length = glb.readUInt32LE(12);
  assert.equal(glb.readUInt32LE(16), 0x4e4f534a, "first chunk is JSON");
  return JSON.parse(glb.subarray(20, 20 + length).toString("utf8"));
}

const multiply = (a, b) =>
  Array.from({ length: 16 }, (_, i) => {
    const row = i % 4;
    const column = (i - row) / 4;
    return a[row] * b[column * 4] + a[row + 4] * b[column * 4 + 1] + a[row + 8] * b[column * 4 + 2] + a[row + 12] * b[column * 4 + 3];
  });

function localMatrix({ matrix, translation = [0, 0, 0], rotation = [0, 0, 0, 1], scale = [1, 1, 1] }) {
  if (matrix) return matrix;
  const [x, y, z, w] = rotation;
  const [sx, sy, sz] = scale;
  return [
    (1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
    2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
    2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0,
    ...translation, 1,
  ];
}

/** Size in millimetres of a named node, from the bounds every POSITION accessor declares. */
function nodeSize(gltf, name) {
  const index = gltf.nodes.findIndex((node) => node.name === name);
  assert.notEqual(index, -1, `node "${name}"`);
  let matrix = localMatrix(gltf.nodes[index]);
  for (let child = index; ;) {
    const parent = gltf.nodes.findIndex((node) => node.children?.includes(child));
    if (parent === -1) break;
    matrix = multiply(localMatrix(gltf.nodes[parent]), matrix);
    child = parent;
  }
  const low = [Infinity, Infinity, Infinity];
  const high = [-Infinity, -Infinity, -Infinity];
  for (const primitive of gltf.meshes[gltf.nodes[index].mesh].primitives) {
    const accessor = gltf.accessors[primitive.attributes.POSITION];
    const unit = accessor.normalized ? { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 }[accessor.componentType] : 1;
    for (const x of [accessor.min[0], accessor.max[0]]) {
      for (const y of [accessor.min[1], accessor.max[1]]) {
        for (const z of [accessor.min[2], accessor.max[2]]) {
          const point = [x / unit, y / unit, z / unit];
          for (let axis = 0; axis < 3; axis += 1) {
            const value = matrix[axis] * point[0] + matrix[axis + 4] * point[1] + matrix[axis + 8] * point[2] + matrix[axis + 12];
            low[axis] = Math.min(low[axis], value);
            high[axis] = Math.max(high[axis], value);
          }
        }
      }
    }
  }
  return high.map((value, axis) => (value - low[axis]) * 1000);
}

function checkCore(file, expected) {
  // glTF: X is the width, Y the height and Z the depth.
  const [width, height, depth] = nodeSize(readGltf(file), "nucleo");
  for (const [label, measured, wanted] of [["ancho", width, expected[0]], ["alto", height, expected[1]], ["espesor", depth, expected[2]]]) {
    assert.ok(Math.abs(measured - wanted) <= TOLERANCE_MM, `${label}: ${measured.toFixed(3)} mm, se esperaban ${wanted} mm`);
  }
}

const IMAGES = ["render.webp", "render-tarjeta.webp", "foto.webp", "foto-mini.webp"];
const DRAWINGS = ["medidas.webp", "medidas-mini.webp"];

function checkImages(folder, files) {
  for (const file of files) assert.ok(existsSync(new URL(`${folder}/${file}`, web)), `${folder}: falta ${file}`);
}

for (const [name, { sku, catalogo: text, nucleo_mm: expected }] of Object.entries(medidas)) {
  test(`${name}: el núcleo del modelo mide lo que dice el catálogo`, () => {
    checkCore(new URL(`src/modelos/${name}.glb`, web), expected);
  });

  test(`${name}: corresponde a un producto del catálogo y tiene sus imágenes`, () => {
    const product = catalog.products.find((item) => item.sku === sku);
    assert.ok(product, `producto ${sku}`);
    assert.ok(product.name.includes(text), `"${product.name}" no contiene las medidas "${text}"`);
    checkImages(`public/productos/${sku.toLowerCase()}`, [...IMAGES, ...DRAWINGS]);
  });
}

test("todos los productos del catálogo tienen modelo 3D", () => {
  const own = new Set(["BHTB4763002", ...Object.values(medidas).map(({ sku }) => sku)]);
  const missing = catalog.products.filter(({ id, sku }) => !own.has(sku) && catalogo[id]?.sku !== sku);
  assert.deepEqual(missing.map(({ id, sku }) => `${id} ${sku}`), []);
  assert.equal(own.size + Object.keys(catalogo).length, catalog.products.length);
});

test("cada modelo del catálogo tiene sus imágenes y su núcleo mide lo publicado", () => {
  const normalize = (text) => text.replace(/[”“"]/g, "″").replace(/\s+/g, " ");
  for (const [id, { catalogo: text, nucleo_mm: expected }] of Object.entries(catalogo)) {
    const folder = `public/productos/${id}`;
    checkImages(folder, ["modelo.glb", ...IMAGES, ...(expected ? DRAWINGS : [])]);
    if (!expected) continue;
    const { name } = catalog.products.find((item) => String(item.id) === id);
    assert.ok(normalize(name).includes(text), `"${name}" no contiene las medidas "${text}"`);
    checkCore(new URL(`${folder}/modelo.glb`, web), expected);
  }
});
