// dev2/objects/map-studio/scene.mjs
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

// dev2/objects/map-studio/walk.mjs
function groundAt(map, tiles, x, z) {
  const s = map.cellSizeM, i = Math.floor(x / s), j = Math.floor(z / s);
  if (i < 0 || j < 0 || i >= map.width || j >= map.height) return null;
  const c = map.cells[j * map.width + i], t = tiles.get(c.tile);
  if (!t?.walkable) return null;
  const f = z / s - j;
  if (t.shape === "steps" || t.shape === "cliff" || t.shape === "water") return c.height + (t.shape === "steps" ? Math.floor(f * 4) * 0.25 : t.shape === "cliff" ? 2 : 0);
  const corner = (cx, cz) => {
    let sum = 0, n = 0;
    for (let dz = -1; dz <= 0; dz++) for (let dx = -1; dx <= 0; dx++) {
      let ax = cx + dx, az = cz + dz;
      if (ax < 0 || az < 0 || ax >= map.width || az >= map.height) continue;
      const q = map.cells[az * map.width + ax], shape = tiles.get(q.tile)?.shape;
      if (["cliff", "steps", "water"].includes(shape)) continue;
      sum += q.height + (shape === "slope" ? 0.5 : 0);
      n++;
    }
    return n ? sum / n : 0;
  };
  const u = x / s - i, a = corner(i, j), b = corner(i + 1, j), d = corner(i, j + 1), e = corner(i + 1, j + 1);
  return u <= f ? a * (1 - f) + d * (f - u) + e * u : a * (1 - u) + e * f + b * (u - f);
}
function moveWalker(map, tiles, obstacles, p, dx, dz) {
  if (!Number.isFinite(dx) || !Number.isFinite(dz)) return { ...p };
  const steps = Math.max(1, Math.ceil(Math.max(Math.abs(dx), Math.abs(dz)) / (map.cellSizeM / 8)));
  const sx = dx / steps, sz = dz / steps;
  let q = { ...p };
  for (let n = 0; n < steps; n++) {
    for (const [a, b] of [[sx, 0], [0, sz]]) {
      if (a === 0 && b === 0) continue;
      const x = q.x + a, z = q.z + b, base = groundAt(map, tiles, x, z);
      if (base === null) continue;
      const tile = tiles.get(map.cells[Math.floor(z / map.cellSizeM) * map.width + Math.floor(x / map.cellSizeM)].tile);
      if (!["steps", "cliff"].includes(tile?.shape)) {
        const probe = Math.min(0.25, map.cellSizeM / 8), samples = [[probe, 0], [-probe, 0], [0, probe], [0, -probe]];
        const heights = samples.map(([px, pz]) => groundAt(map, tiles, x + px, z + pz));
        const gx = heights[0] !== null && heights[1] !== null ? (heights[0] - heights[1]) / (2 * probe) : 0;
        const gz = heights[2] !== null && heights[3] !== null ? (heights[2] - heights[3]) / (2 * probe) : 0;
        if (Math.hypot(gx, gz) > Math.tan(40 * Math.PI / 180)) continue;
      }
      const surfaces = obstacles.filter((o) => o.walkSurface && x >= o.minX && x <= o.maxX && z >= o.minZ && z <= o.maxZ).map((o) => o.maxY);
      surfaces.push(base);
      const y = surfaces.filter((h) => Math.abs(h - q.y) <= 0.35).sort((a2, b2) => b2 - a2)[0];
      if (y === void 0) continue;
      if (obstacles.some((o) => x > o.minX - 0.25 && x < o.maxX + 0.25 && z > o.minZ - 0.25 && z < o.maxZ + 0.25 && y < o.maxY - 1e-5 && y + 1.7 > o.minY)) continue;
      q = { x, y, z };
    }
  }
  return q;
}

// dev2/objects/map-studio/terrain.mjs
function terrainMesh(tile, height = 0, size = 2) {
  if (!Number.isFinite(height) || !Number.isFinite(size) || size <= 0) throw Error("invalid terrain dimensions");
  const h = size / 2, vertices = [], indices = [];
  const quad = (a, b, c, d) => {
    const i = vertices.length / 3;
    vertices.push(...a, ...b, ...c, ...d);
    indices.push(i, i + 1, i + 2, i, i + 2, i + 3);
  };
  const surface = (z0, z1, y0, y1) => quad([-h, y0, z0], [-h, y1, z1], [h, y1, z1], [h, y0, z0]);
  if (tile.shape === "slope") surface(-h, h, height, height + 1);
  else if (tile.shape === "steps") {
    for (let i = 0; i < 4; i++) {
      const z = -h + i * size / 4, y = height + i * 0.25;
      surface(z, z + size / 4, y, y);
      if (i) quad([-h, y - 0.25, z], [-h, y, z], [h, y, z], [h, y - 0.25, z]);
    }
  } else if (tile.shape === "cliff") {
    surface(-h, h, height + 2, height + 2);
    quad([-h, height, -h], [-h, height + 2, -h], [h, height + 2, -h], [h, height, -h]);
  } else surface(-h, h, height, height);
  return { vertices, indices, walkable: tile.walkable };
}
function placementTransform(p, map, tiles) {
  const c = map.cells[p.z * map.width + p.x], shape = tiles.get(c.tile)?.shape;
  const elevation = shape === "slope" ? 0.5 : shape === "steps" ? 0.375 : shape === "cliff" ? 2 : 0;
  return { position: [(p.x + 0.5) * map.cellSizeM, c.height + elevation, (p.z + 0.5) * map.cellSizeM], rotationY: -p.rotation * Math.PI / 180 };
}
function boundaryMesh(map, tiles) {
  const vertices = [], indices = [], s = map.cellSizeM;
  const hard = (x, z) => ["cliff", "steps", "water"].includes(tiles.get(map.cells[z * map.width + x].tile)?.shape);
  const edge = (x, z, u) => {
    const c = map.cells[z * map.width + x], shape = tiles.get(c.tile).shape;
    return c.height + (shape === "slope" ? u : shape === "steps" ? Math.min(3, Math.floor(u * 4)) * 0.25 : shape === "cliff" ? 2 : 0);
  };
  const wall = (a, b, c, d) => {
    if (Math.abs(a[1] - d[1]) < 1e-8 && Math.abs(b[1] - c[1]) < 1e-8) return;
    const i = vertices.length / 3;
    vertices.push(...a, ...b, ...c, ...d);
    indices.push(i, i + 1, i + 2, i, i + 2, i + 3);
  };
  for (let z = 0; z < map.height; z++) for (let x = 0; x < map.width; x++) {
    if (x + 1 < map.width && (hard(x, z) || hard(x + 1, z))) for (let k = 0; k < 4; k++) {
      const u = k / 4, v = (k + 1) / 4, X = (x + 1) * s;
      wall([X, edge(x, z, u + 1e-7), (z + u) * s], [X, edge(x, z, v - 1e-7), (z + v) * s], [X, edge(x + 1, z, v - 1e-7), (z + v) * s], [X, edge(x + 1, z, u + 1e-7), (z + u) * s]);
    }
    if (z + 1 < map.height && (hard(x, z) || hard(x, z + 1))) {
      const Z = (z + 1) * s, a = edge(x, z, 1), b = edge(x, z + 1, 0);
      wall([x * s, a, Z], [(x + 1) * s, a, Z], [(x + 1) * s, b, Z], [x * s, b, Z]);
    }
  }
  return { vertices, indices };
}
function rockFormationMesh(x, z, height = 0, size = 2) {
  if (![x, z, height, size].every(Number.isFinite) || size <= 0) throw Error("invalid rock dimensions");
  const seed = (Math.imul(x + 1031, 73856093) ^ Math.imul(z + 2053, 19349663)) >>> 0;
  const jitter = (i) => ((seed ^ Math.imul(i + 1, 2654435761)) >>> 0) % 1e3 / 1e3;
  const radius = size * (0.27 + jitter(0) * 0.09), top = height + size * (0.32 + jitter(1) * 0.24), sides = 7;
  const vertices = [0, top, 0], indices = [];
  for (let ring = 0; ring < 2; ring++) for (let i = 0; i < sides; i++) {
    const a = i * 2 * Math.PI / sides, r = radius * (0.75 + jitter(i + ring * 13 + 2) * 0.35) * (ring === 0 ? 0.55 : 1);
    vertices.push(Math.cos(a) * r, height + (ring === 0 ? size * 0.16 : 0), Math.sin(a) * r);
  }
  for (let i = 0; i < sides; i++) {
    const a = 1 + i, b = 1 + (i + 1) % sides;
    indices.push(0, a, b);
    const lo = 1 + sides + i, ln = 1 + sides + (i + 1) % sides;
    indices.push(a, lo, ln, a, ln, b);
  }
  return { vertices, indices };
}
function waterfallMesh(map, tiles) {
  const vertices = [], indices = [], s = map.cellSizeM;
  const add = (a, b, c, d) => {
    const n = vertices.length / 3;
    vertices.push(...a, ...b, ...c, ...d);
    indices.push(n, n + 1, n + 2, n, n + 2, n + 3);
  };
  for (let z = 0; z < map.height; z++) for (let x = 0; x < map.width; x++) {
    const cell = map.cells[z * map.width + x];
    if (tiles.get(cell.tile)?.id !== "water") continue;
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nx = x + dx, nz = z + dz;
      if (nx < 0 || nz < 0 || nx >= map.width || nz >= map.height) continue;
      const next = map.cells[nz * map.width + nx];
      if (tiles.get(next.tile)?.id === "water" || cell.height - next.height < 0.75) continue;
      const top = cell.height - 0.02, bottom = next.height + 0.03;
      if (dx) {
        const X = (dx > 0 ? x + 1 : x) * s, za = z * s + 0.12 * s, zb = (z + 1) * s - 0.12 * s;
        add([X, top, za], [X, bottom, za], [X, bottom, zb], [X, top, zb]);
      } else {
        const Z = (dz > 0 ? z + 1 : z) * s, xa = x * s + 0.12 * s, xb = (x + 1) * s - 0.12 * s;
        add([xa, top, Z], [xa, bottom, Z], [xb, bottom, Z], [xb, top, Z]);
      }
    }
  }
  return { vertices, indices };
}
function smoothTerrainCorners(map, tiles) {
  const { width, height, cells } = map, at = (x, z) => cells[z * width + x];
  const corners = new Float32Array((width + 1) * (height + 1));
  for (let z = 0; z <= height; z++) for (let x = 0; x <= width; x++) {
    const neighbors = [];
    for (let dz = -1; dz <= 0; dz++) for (let dx = -1; dx <= 0; dx++) {
      const cx = x + dx, cz = z + dz;
      if (cx < 0 || cz < 0 || cx >= width || cz >= height) continue;
      const c = at(cx, cz), shape = tiles.get(c.tile)?.shape;
      if (shape === "cliff" || shape === "steps" || shape === "water") continue;
      neighbors.push(c.height + (shape === "slope" ? 0.5 : 0));
    }
    const nearby = [];
    if (!neighbors.length) for (let dz = -1; dz <= 0; dz++) for (let dx = -1; dx <= 0; dx++) {
      const cx = x + dx, cz = z + dz;
      if (cx < 0 || cz < 0 || cx >= width || cz >= height) continue;
      const cell = at(cx, cz);
      if (Number.isFinite(cell.height)) nearby.push(cell.height);
    }
    const heights = neighbors.length ? neighbors : nearby;
    corners[z * (width + 1) + x] = heights.length ? heights.reduce((a, b) => a + b, 0) / heights.length : 0;
  }
  return corners;
}
function smoothTerrainCellMesh(map, tiles, x, z, corners) {
  const c = map.cells[z * map.width + x], tile = tiles.get(c.tile);
  if (["cliff", "steps", "water"].includes(tile.shape)) return terrainMesh(tile, c.height, map.cellSizeM);
  const h = map.cellSizeM / 2, w = map.width + 1;
  const a = corners[z * w + x], b = corners[z * w + x + 1], d = corners[(z + 1) * w + x], e = corners[(z + 1) * w + x + 1];
  return { vertices: [-h, a, -h, h, b, -h, h, e, h, -h, d, h], indices: [0, 3, 2, 0, 2, 1], walkable: tile.walkable };
}

// dev2/objects/map-studio/environment.mjs
var MINUTES_PER_DAY = 1440;
function normalizeWorld(world = {}) {
  const minutes = Number.isFinite(world.minutes) ? Math.floor(world.minutes) : 720;
  return {
    minutes: (minutes % MINUTES_PER_DAY + MINUTES_PER_DAY) % MINUTES_PER_DAY,
    day: Math.max(1, Math.floor(world.day || 1)),
    season: ["spring", "summer", "autumn", "winter"].includes(world.season) ? world.season : "summer",
    weather: ["clear", "rain", "storm", "snow"].includes(world.weather) ? world.weather : "clear",
    baseTemperatureC: Number.isFinite(world.baseTemperatureC) ? world.baseTemperatureC : 20,
    minutesPerRealSecond: Number.isFinite(world.minutesPerRealSecond) ? Math.max(0, Math.min(60, world.minutesPerRealSecond)) : 1
  };
}
function advanceWorld(input, seconds = 0) {
  if (!Number.isFinite(seconds) || seconds < 0 || seconds > 3600) throw Error("invalid elapsed time");
  const world = normalizeWorld(input), total = world.minutes + seconds * world.minutesPerRealSecond;
  const passed = Math.floor(total / MINUTES_PER_DAY);
  return { ...world, minutes: total % MINUTES_PER_DAY, day: world.day + passed };
}
function worldConditions(input) {
  const world = normalizeWorld(input), hour = world.minutes / 60;
  const daylight = Math.max(0, Math.sin(Math.PI * (hour - 6) / 12));
  const seasonal = { spring: 0, summer: 7, autumn: -3, winter: -12 }[world.season];
  const weatherDelta = { clear: 0, rain: -3, storm: -6, snow: -8 }[world.weather];
  const temperatureC = Math.round((world.baseTemperatureC + seasonal + weatherDelta + (daylight - 0.5) * 8) * 10) / 10;
  return { ...world, hour, daylight, temperatureC, isNight: hour < 6 || hour >= 18, isFreezing: temperatureC <= 0, isRaining: world.weather === "rain" || world.weather === "storm" };
}
function formatWorldTime(world) {
  const m = Math.floor(normalizeWorld(world).minutes);
  return String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
}

// dev2/objects/map-studio/compile.mjs
function compileMap(map, tiles, assets) {
  const groups = /* @__PURE__ */ new Map(), s = map.cellSizeM, corners = smoothTerrainCorners(map, tiles);
  map.cells.forEach((c, i) => {
    const tile = tiles.get(c.tile), m = smoothTerrainCellMesh(map, tiles, i % map.width, Math.floor(i / map.width), corners), x = (i % map.width + 0.5) * s, z = (Math.floor(i / map.width) + 0.5) * s;
    let g = groups.get(tile.id);
    if (!g) {
      g = { id: tile.id, color: tile.color, materialId: tile.materialId, vertices: [], indices: [], uvs: [] };
      groups.set(tile.id, g);
    }
    const offset = g.vertices.length / 3;
    for (let k = 0; k < m.vertices.length; k += 3) {
      const worldX = m.vertices[k] + x, worldZ = m.vertices[k + 2] + z;
      g.vertices.push(worldX, m.vertices[k + 1], worldZ);
      g.uvs.push(worldX / 2, worldZ / 2);
    }
    g.indices.push(...m.indices.map((n) => n + offset));
  });
  const rocks = { id: "rock-detail", color: "#747b79", materialId: "STONE", vertices: [], indices: [], uvs: [] };
  map.cells.forEach((cell, i) => {
    if (cell.tile !== "rock") return;
    const x = i % map.width, z = Math.floor(i / map.width), mesh = rockFormationMesh(x, z, cell.height, s), offset = rocks.vertices.length / 3;
    for (let j = 0; j < mesh.vertices.length; j += 3) {
      const worldX = mesh.vertices[j] + (x + 0.5) * s, worldZ = mesh.vertices[j + 2] + (z + 0.5) * s;
      rocks.vertices.push(worldX, mesh.vertices[j + 1], worldZ);
      rocks.uvs.push(worldX / 2, worldZ / 2);
    }
    for (const index of mesh.indices) rocks.indices.push(index + offset);
  });
  if (rocks.indices.length) groups.set("rock-detail", rocks);
  const falls = waterfallMesh(map, tiles);
  if (falls.indices.length) groups.set("waterfall", { id: "waterfall", color: "#a5d8e8", materialId: "TERRAIN_WATER", ...falls });
  const edges = boundaryMesh(map, tiles);
  if (edges.indices.length) groups.set("boundary", { id: "boundary", color: "#796a55", materialId: "STONE", ...edges });
  const models = {}, instances = map.instances.map((p) => {
    const row = assets.get(p.assetId);
    if (!row?.candidateModel) throw Error("missing asset " + p.assetId);
    models[p.assetId] = row.candidateModel;
    return { assetId: p.assetId, ...placementTransform(p, map, tiles) };
  });
  return { format: "silver-reign-map", version: 1, world: normalizeWorld(map.world), width: map.width, height: map.height, cellSizeM: s, terrain: [...groups.values()], models, instances, walkCells: map.cells.map((c) => ({ height: c.height, effect: c.effect || "normal", shape: tiles.get(c.tile).shape, walkable: tiles.get(c.tile).walkable })) };
}

// dev2/objects/map-studio/terrain-textures.mjs
var TERRAIN_TEXTURE_IDS = ["grass", "soil", "sand", "rock", "snow", "water", "road", "slope", "steps", "cliff", "rock-detail", "waterfall", "boundary"];
var palettes = {
  grass: ["#526d37", "#789b50", "#9bb66c"],
  soil: ["#57402c", "#866044", "#ae8661"],
  sand: ["#aa9568", "#d8c49a", "#f0dcb0"],
  rock: ["#4e5555", "#777d79", "#a0a6a1"],
  snow: ["#c6d8df", "#e8eff2", "#ffffff"],
  water: ["#1d5975", "#397e9c", "#85c4d5"],
  road: ["#676b69", "#969a93", "#b8b9ad"],
  slope: ["#4c6b3a", "#749754", "#a0ad6a"],
  steps: ["#656560", "#97958b", "#c1b9a8"],
  cliff: ["#444b4b", "#777b76", "#a6a398"],
  "rock-detail": ["#454c4b", "#737975", "#a2a5a0"],
  waterfall: ["#4a98b3", "#a4d9e5", "#e7f8f9"],
  boundary: ["#5d5146", "#817362", "#ac9980"]
};
function rand(seed) {
  let s = seed >>> 0;
  return () => {
    s = Math.imul(s, 1664525) + 1013904223 >>> 0;
    return s / 4294967296;
  };
}
function drawTerrainTexture(id, ctx, size = 256) {
  if (!palettes[id]) throw Error("unknown terrain texture " + id);
  const r = rand([...id].reduce((n, c) => Math.imul(n, 31) + c.charCodeAt(0), 2166136261)), colors = palettes[id];
  ctx.fillStyle = colors[1];
  ctx.fillRect(0, 0, size, size);
  const dots = id === "sand" || id === "snow" ? 700 : 450;
  for (let i = 0; i < dots; i++) {
    const x = r() * size, y = r() * size, rad = (id === "rock" || id === "cliff" ? 2 : 1.4) + r() * 3;
    ctx.fillStyle = colors[r() < 0.55 ? 0 : 2];
    ctx.globalAlpha = 0.12 + r() * 0.4;
    ctx.beginPath();
    ctx.ellipse(x, y, rad, rad * (0.3 + r() * 0.7), r() * 6.28, 0, 6.283);
    ctx.fill();
  }
  ctx.globalAlpha = 1;
  if (["road", "steps"].includes(id)) {
    ctx.strokeStyle = "#414645";
    ctx.globalAlpha = 0.65;
    ctx.lineWidth = 2;
    const rows = 4;
    for (let j = 0; j <= rows; j++) {
      const y = j * size / rows;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(size, y);
      ctx.stroke();
    }
    for (let j = 0; j < rows; j++) for (let i = 0; i < 4; i++) {
      const x = (i + j % 2 * 0.5) * size / 4;
      ctx.beginPath();
      ctx.moveTo(x, j * size / rows);
      ctx.lineTo(x, (j + 1) * size / rows);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }
  if (["rock", "cliff", "rock-detail", "boundary"].includes(id)) {
    ctx.strokeStyle = colors[0];
    ctx.lineWidth = 1.5;
    ctx.globalAlpha = 0.6;
    for (let i = 0; i < 16; i++) {
      const x = r() * size, y = r() * size;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + 6 + r() * 18, y + 4 + r() * 16);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }
  if (id === "water" || id === "waterfall") {
    ctx.strokeStyle = colors[2];
    ctx.lineWidth = 1.6;
    ctx.globalAlpha = 0.4;
    for (let i = 0; i < 20; i++) {
      const y = r() * size, x = r() * size;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.quadraticCurveTo(x + 10, y - 3, x + 23, y);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }
  if (["grass", "slope"].includes(id)) {
    for (let i = 0; i < 310; i++) {
      const x = r() * size, y = r() * size, len = 2 + r() * 7;
      ctx.strokeStyle = colors[r() < 0.72 ? 0 : 2];
      ctx.globalAlpha = 0.2 + r() * 0.45;
      ctx.lineWidth = 0.5 + r() * 0.6;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + (r() - 0.5) * 3, y - len);
      ctx.stroke();
    }
  } else if (["soil", "sand", "snow"].includes(id)) {
    for (let i = 0; i < 180; i++) {
      const x = r() * size, y = r() * size;
      ctx.strokeStyle = colors[r() < 0.6 ? 0 : 2];
      ctx.globalAlpha = 0.13 + r() * 0.22;
      ctx.lineWidth = 0.4 + r() * 0.8;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + 1 + r() * 4, y + (r() - 0.5) * 2);
      ctx.stroke();
    }
  } else if (["rock", "cliff", "rock-detail", "boundary"].includes(id)) {
    for (let i = 0; i < 42; i++) {
      const x = r() * size, y = r() * size, dx = 4 + r() * 16;
      ctx.strokeStyle = r() < 0.55 ? colors[0] : colors[2];
      ctx.globalAlpha = 0.2 + r() * 0.35;
      ctx.lineWidth = 0.5 + r() * 1.2;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + dx, y + (r() - 0.5) * 9);
      ctx.lineTo(x + dx + 4, y + (r() - 0.5) * 15);
      ctx.stroke();
    }
  }
  ctx.globalAlpha = 1;
}
function createTerrainTextures(THREE2) {
  const result = /* @__PURE__ */ new Map();
  for (const id of TERRAIN_TEXTURE_IDS) {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 256;
    drawTerrainTexture(id, canvas.getContext("2d"));
    const texture = new THREE2.CanvasTexture(canvas);
    texture.wrapS = texture.wrapT = THREE2.RepeatWrapping;
    texture.colorSpace = THREE2.SRGBColorSpace;
    texture.anisotropy = 2;
    texture.generateMipmaps = true;
    texture.minFilter = THREE2.LinearMipmapLinearFilter;
    texture.magFilter = THREE2.LinearFilter;
    result.set(id, texture);
  }
  return result;
}

// dev2/objects/map-studio/terrain-physics.mjs
function stepTerrainEffects(map, { temperatureC = 20, rain = false, seconds = 1 } = {}) {
  if (![temperatureC, seconds].every(Number.isFinite) || seconds < 0 || seconds > 3600) throw Error("invalid environment");
  let changed = 0;
  for (const cell of map.cells) {
    const old = cell.effect || "normal";
    if (old === "frozen" && temperatureC > 1) cell.effect = "normal";
    if (old === "burning" && (rain || cell.tile === "water")) cell.effect = "charred";
    if (old !== cell.effect) changed++;
  }
  return changed;
}

// dev2/objects/map-studio/avatar-motion.mjs
function movementHeading(dx, dz, previous = 0) {
  if (![dx, dz, previous].every(Number.isFinite)) throw Error("invalid movement");
  if (Math.hypot(dx, dz) < 1e-3) return previous;
  return Math.atan2(dx, dz);
}
function gaitPose(elapsed, speed) {
  if (!Number.isFinite(elapsed) || !Number.isFinite(speed)) throw Error("invalid gait");
  const amplitude = Math.min(0.55, Math.max(0, speed) * 0.15), phase = elapsed * 8;
  return {
    leftLeg: Math.sin(phase) * amplitude,
    rightLeg: -Math.sin(phase) * amplitude,
    leftArm: -Math.sin(phase) * amplitude * 0.7,
    rightArm: Math.sin(phase) * amplitude * 0.7,
    bob: Math.abs(Math.sin(phase)) * amplitude * 0.045
  };
}
function locomotionAction(speed, master) {
  if (!Number.isFinite(speed) || speed < 0) throw Error("invalid locomotion speed");
  const p = master?.policy?.locomotion;
  if (!p) throw Error("locomotion action policy missing");
  const id = speed < p.walkThresholdMps ? p.idleAction : p.runEnabled && speed >= p.runThresholdMps ? p.runAction : p.walkAction;
  const action = master.actions?.find((a) => a.id === id);
  if (!action || !action.clipBinding) throw Error("locomotion action missing: " + id);
  return action;
}
function bindLocomotionClips(clips, master, overrides = {}) {
  const result = {};
  for (const id of ["idle", "walk", "run"]) {
    const action = master?.actions?.find((a) => a.id === id);
    if (!action?.clipBinding) throw Error("missing action clip binding: " + id);
    const candidates = [overrides[id], action.clipBinding, id].filter(Boolean);
    const aliases = id === "idle" ? /idle|stand|待機|静止/i : id === "walk" ? /walk|locomotion|歩行|移動/i : /run|sprint|走行|走る/i;
    result[id] = clips.find((c) => candidates.some((name) => c.name.toLowerCase() === name.toLowerCase())) || clips.find((c) => aliases.test(c.name)) || null;
  }
  return result;
}
function transitionLocomotion(previous, next, seconds = 0.18) {
  if (previous === next) return next;
  if (previous) previous.fadeOut(seconds);
  if (next) {
    next.reset();
    next.enabled = true;
    next.setEffectiveWeight(1);
    next.fadeIn(seconds).play();
  }
  return next;
}

// dev2/objects/action-master.json
var action_master_default = {
  schemaVersion: 1,
  status: "candidate",
  actions: [
    {
      id: "sit",
      label: "\u5EA7\u308B",
      category: "interaction",
      requestedState: "occupied"
    },
    {
      id: "stand",
      label: "\u7ACB\u3064",
      category: "interaction",
      requestedState: "unoccupied"
    },
    {
      id: "lift",
      label: "\u6301\u3061\u4E0A\u3052\u308B",
      category: "manipulation",
      requestedState: "held"
    },
    {
      id: "place",
      label: "\u7F6E\u304F",
      category: "manipulation",
      requestedState: "released"
    },
    {
      id: "drag",
      label: "\u5F15\u304D\u305A\u308B",
      category: "manipulation",
      requestedState: "dragging"
    },
    {
      id: "push",
      label: "\u62BC\u3059",
      category: "manipulation",
      requestedState: "moving"
    },
    {
      id: "throw",
      label: "\u6295\u3052\u308B",
      category: "manipulation",
      requestedState: "released"
    },
    {
      id: "strike",
      label: "\u653B\u6483\u3059\u308B",
      category: "combat",
      requestedState: null
    },
    {
      id: "open",
      label: "\u958B\u3051\u308B",
      category: "interaction",
      requestedState: "open"
    },
    {
      id: "close",
      label: "\u9589\u3081\u308B",
      category: "interaction",
      requestedState: "closed"
    },
    {
      id: "inspect",
      label: "\u8ABF\u3079\u308B",
      category: "inspection",
      requestedState: null
    },
    {
      id: "select_floor",
      label: "\u968E\u6570\u9078\u629E",
      category: "interaction",
      requestedState: null
    },
    {
      id: "combat_idle",
      label: "\u6226\u95D8\u5F85\u6A5F",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "combat_idle",
      loop: true,
      contactVerified: false
    },
    {
      id: "combat_walk",
      label: "\u6226\u95D8\u79FB\u52D5",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "combat_walk",
      loop: true,
      contactVerified: false
    },
    {
      id: "idle",
      label: "\u5F85\u6A5F",
      category: "locomotion",
      requestedState: null,
      clipBinding: "idle",
      loop: true,
      contactVerified: false
    },
    {
      id: "walk",
      label: "\u6B69\u884C",
      category: "locomotion",
      requestedState: null,
      clipBinding: "walk",
      loop: true,
      contactVerified: false
    },
    {
      id: "run",
      label: "\u8D70\u308B",
      category: "locomotion",
      requestedState: null,
      clipBinding: "run",
      loop: true,
      contactVerified: false
    },
    {
      id: "slash_down",
      label: "\u7E26\u65AC\u308A",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "slash_down",
      loop: false,
      contactVerified: false
    },
    {
      id: "slash_diag",
      label: "\u659C\u3081\u65AC\u308A",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "slash_diag",
      loop: false,
      contactVerified: false
    },
    {
      id: "thrust",
      label: "\u7A81\u304D",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "thrust",
      loop: false,
      contactVerified: false
    },
    {
      id: "sword_guard",
      label: "\u9632\u5FA1",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "sword_guard",
      loop: true,
      contactVerified: false
    },
    {
      id: "parry",
      label: "\u30D1\u30EA\u30A3",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "parry",
      loop: false,
      contactVerified: false
    },
    {
      id: "arena_evade",
      label: "\u56DE\u907F",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "arena_evade",
      loop: false,
      contactVerified: false
    },
    {
      id: "hit_react",
      label: "\u88AB\u5F3E",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "hit_react",
      loop: false,
      contactVerified: false
    },
    {
      id: "down",
      label: "\u30C0\u30A6\u30F3",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "down",
      loop: false,
      contactVerified: false
    },
    {
      id: "recover",
      label: "\u8D77\u304D\u4E0A\u304C\u308A",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "recover",
      loop: false,
      contactVerified: false
    },
    {
      id: "draw_sword",
      label: "\u629C\u5200",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "draw_sword",
      loop: false,
      contactVerified: false
    },
    {
      id: "sheathe_sword",
      label: "\u7D0D\u5200",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "sheathe_sword",
      loop: false,
      contactVerified: false
    },
    {
      id: "jump_slash",
      label: "\u30B8\u30E3\u30F3\u30D7\u65AC\u308A",
      category: "combat_motion",
      requestedState: null,
      clipBinding: "jump_slash",
      loop: false,
      contactVerified: false
    }
  ],
  policy: {
    objectBindingsSeparate: true,
    conditionsSeparate: true,
    physicalEventsDerivedFromSimulation: true,
    recursiveExecution: false,
    locomotion: {
      idleAction: "idle",
      walkAction: "walk",
      runAction: "run",
      walkThresholdMps: 0.08,
      runThresholdMps: 5.5,
      runEnabled: false,
      animationBindingsSeparate: true,
      physicsAuthoritative: true
    }
  }
};

// dev2/objects/map-studio/gravity.mjs
var GRAVITY_MPS2 = 9.81;
function advanceVertical(body, ground, dt, { gravity = GRAVITY_MPS2, terminalSpeed = 35 } = {}) {
  if (!body || ![body.y, body.vy ?? 0, dt, gravity, terminalSpeed].every(Number.isFinite) || dt < 0 || dt > 0.1 || gravity < 0 || terminalSpeed <= 0) throw Error("invalid gravity step");
  const velocity = Math.max(-terminalSpeed, (body.vy ?? 0) - gravity * dt);
  const nextY = body.y + velocity * dt;
  if (ground !== null && Number.isFinite(ground) && nextY <= ground) {
    return { ...body, y: ground, vy: 0, grounded: true, landed: !body.grounded && velocity < 0 };
  }
  return { ...body, y: nextY, vy: velocity, grounded: false, landed: false };
}

// dev2/objects/map-studio/scene.mjs
var MAP_VIEWER_BUILD_ID = "camera-follow-20261223-r18";
async function showMap(container, map, tiles, assets) {
  return showCompiled(container, { ...compileMap(map, tiles, assets), testAvatarModel: map.testAvatarModel });
}
async function showCompiled(container, compiled) {
  const map = { width: compiled.width, height: compiled.height, cellSizeM: compiled.cellSizeM, cells: compiled.walkCells.map((c) => ({ height: c.height, effect: c.effect || "normal", tile: c.shape + ":" + c.walkable })) };
  const tiles = new Map(compiled.walkCells.map((c) => [c.shape + ":" + c.walkable, c]));
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(9549009);
  let world = worldConditions(compiled.world || { minutes: 720, season: "summer", weather: "clear", baseTemperatureC: 20 });
  const environment = { season: world.season, weather: world.weather, time: world.isNight ? "night" : "day" };
  const environmentPresets = {
    spring: { ground: 10926476 },
    summer: { ground: 16777215 },
    autumn: { ground: 13085319 },
    winter: { ground: 12965863 }
  };
  const applyEnvironment = () => {
    const season = environmentPresets[environment.season] || environmentPresets.summer;
    scene.background = new THREE.Color(environment.weather === "rain" ? 6651024 : environment.weather === "storm" ? 3885920 : environment.time === "night" ? 1583166 : 9549009);
    const intensity = environment.time === "night" ? 0.35 : environment.weather === "storm" ? 0.55 : environment.weather === "rain" ? 0.75 : 1;
    sun.intensity = 2 * intensity;
    ambient.intensity = 2 * (environment.time === "night" ? 0.35 : 1);
    for (const mesh of terrainMeshes) {
      mesh.material.color.copy(mesh.userData.baseColor).multiply(new THREE.Color(season.ground));
      mesh.material.needsUpdate = true;
    }
  };
  const terrainMeshes = [];
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  container.replaceChildren(renderer.domElement);
  const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 500), controls = new OrbitControls(camera, renderer.domElement);
  const w = map.width * map.cellSizeM, d = map.height * map.cellSizeM;
  camera.position.set(w * 0.9, Math.max(w, d) * 0.8, d * 1.1);
  controls.target.set(w / 2, 0, d / 2);
  controls.update();
  const ambient = new THREE.HemisphereLight(16777215, 6447946, 2);
  scene.add(ambient);
  const sun = new THREE.DirectionalLight(16777215, 2);
  sun.position.set(30, 60, 20);
  scene.add(sun);
  const terrainTextures = createTerrainTextures(THREE);
  for (const g of compiled.terrain) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(g.vertices, 3));
    geo.setIndex(g.indices);
    geo.computeVertexNormals();
    const uv = [];
    const vertical = ["cliff", "boundary", "waterfall", "rock-detail"].includes(g.id);
    for (let i = 0; i < g.vertices.length; i += 3) {
      const x = g.vertices[i], y = g.vertices[i + 1], z = g.vertices[i + 2];
      uv.push((vertical ? z : x) / 2, (vertical ? y : z) / 2);
    }
    const authoredUvs = Array.isArray(g.uvs) && g.uvs.length === g.vertices.length / 3 * 2 && !vertical ? g.uvs : uv;
    geo.setAttribute("uv", new THREE.Float32BufferAttribute(authoredUvs, 2));
    const mapTexture = terrainTextures.get(g.id);
    const terrainMaterialId = g.materialId || null;
    const roughnessByMaterial = { TERRAIN_GRASS: 0.98, TERRAIN_SOIL: 1, TERRAIN_SAND: 1, TERRAIN_SNOW: 0.94, TERRAIN_WATER: 0.08, STONE: 0.9 };
    const material = new THREE.MeshStandardMaterial({ color: mapTexture ? 16777215 : g.color, map: mapTexture || null, roughness: roughnessByMaterial[terrainMaterialId] ?? 0.92, metalness: 0, side: THREE.DoubleSide });
    material.userData.materialId = terrainMaterialId;
    const mesh = new THREE.Mesh(geo, material);
    mesh.userData.baseColor = new THREE.Color(mapTexture ? 16777215 : g.color);
    terrainMeshes.push(mesh);
    scene.add(mesh);
  }
  const swordsman = new THREE.Group();
  swordsman.visible = false;
  const armor = new THREE.MeshStandardMaterial({ color: 6848406, metalness: 0.5, roughness: 0.48 });
  const cloth = new THREE.MeshStandardMaterial({ color: 2440023, roughness: 0.85 });
  const skin = new THREE.MeshStandardMaterial({ color: 14135957, roughness: 0.9 });
  const steel = new THREE.MeshStandardMaterial({ color: 12504020, metalness: 0.8, roughness: 0.28 });
  const part = (geometry, material, x, y, z) => {
    const o = new THREE.Mesh(geometry, material);
    o.position.set(x, y, z);
    swordsman.add(o);
    return o;
  };
  part(new THREE.CylinderGeometry(0.22, 0.27, 0.7, 8), armor, 0, 1.15, 0);
  part(new THREE.SphereGeometry(0.16, 8, 6), skin, 0, 1.65, 0);
  part(new THREE.ConeGeometry(0.21, 0.28, 8), armor, 0, 1.87, 0);
  const leftLeg = part(new THREE.BoxGeometry(0.13, 0.66, 0.15), cloth, -0.13, 0.43, 0);
  const rightLeg = part(new THREE.BoxGeometry(0.13, 0.66, 0.15), cloth, 0.13, 0.43, 0);
  const leftArm = part(new THREE.BoxGeometry(0.12, 0.62, 0.13), armor, -0.32, 1.17, 0);
  const rightArm = part(new THREE.BoxGeometry(0.12, 0.62, 0.13), armor, 0.32, 1.17, 0);
  const blade = part(new THREE.BoxGeometry(0.065, 0.8, 0.045), steel, 0.42, 0.83, 0.1);
  part(new THREE.BoxGeometry(0.25, 0.05, 0.1), steel, 0.42, 0.45, 0.1);
  scene.add(swordsman);
  const loader = new GLTFLoader(), cache = /* @__PURE__ */ new Map(), errors = [], obstacles = [];
  let selectedAvatar = null, avatarMixer = null, avatarIdleAction = null, avatarWalkAction = null, avatarCurrentAction = null;
  if (typeof compiled.testAvatarModel === "string" && /^[A-Za-z0-9_./-]+\.glb$/.test(compiled.testAvatarModel) && !compiled.testAvatarModel.includes("..")) {
    try {
      const gltf = await loader.loadAsync(new URL("../" + compiled.testAvatarModel, location.href).href);
      const avatar = gltf.scene;
      const bounds = new THREE.Box3().setFromObject(avatar);
      const height = bounds.max.y - bounds.min.y;
      if (!Number.isFinite(height) || height < 0.01) throw Error("\u4EBA\u7269\u306E\u5BF8\u6CD5\u3092\u53D6\u5F97\u3067\u304D\u307E\u305B\u3093");
      avatar.scale.multiplyScalar(1.8 / height);
      avatar.updateMatrixWorld(true);
      const scaled = new THREE.Box3().setFromObject(avatar);
      avatar.position.y -= scaled.min.y;
      swordsman.add(avatar);
      selectedAvatar = avatar;
      for (const child of [...swordsman.children]) if (child !== avatar) child.visible = false;
      if (gltf.animations?.length) {
        avatarMixer = new THREE.AnimationMixer(avatar);
        const clips = gltf.animations;
        const bindings = bindLocomotionClips(clips, action_master_default, compiled.avatarMotionBindings || {});
        avatarIdleAction = bindings.idle ? avatarMixer.clipAction(bindings.idle) : null;
        avatarWalkAction = bindings.walk ? avatarMixer.clipAction(bindings.walk) : null;
        avatarCurrentAction = avatarIdleAction || avatarWalkAction || avatarMixer.clipAction(clips[0]);
        avatarCurrentAction.play();
        if (avatarCurrentAction === avatarWalkAction && !avatarIdleAction) avatarCurrentAction.paused = true;
      }
    } catch (e) {
      errors.push("\u64CD\u4F5C\u4EBA\u7269GLB: " + e.message);
    }
  }
  await Promise.all(compiled.instances.map(async (p) => {
    try {
      const model = compiled.models[p.assetId];
      if (!cache.has(p.assetId)) cache.set(p.assetId, loader.loadAsync(new URL("../" + model, location.href).href));
      const gltf = await cache.get(p.assetId), obj = gltf.scene.clone(true), t = p;
      obj.position.set(...t.position);
      obj.rotation.y = t.rotationY;
      scene.add(obj);
      obj.updateMatrixWorld(true);
      obj.traverse((mesh) => {
        if (!mesh.isMesh) return;
        const b = new THREE.Box3().setFromObject(mesh);
        if (!b.isEmpty()) obstacles.push({ minX: b.min.x, maxX: b.max.x, minY: b.min.y, maxY: b.max.y, minZ: b.min.z, maxZ: b.max.z, walkSurface: /floor|tread|step|landing|床|踏板|踊り場/i.test(mesh.name) && b.max.y - b.min.y <= 0.4 });
      });
    } catch (e) {
      errors.push(p.assetId + ": " + e.message);
    }
  }));
  applyEnvironment();
  const panel = document.createElement("div");
  panel.style.cssText = "display:flex;gap:6px;flex-wrap:wrap;align-items:center;padding:6px 10px;background:#1d3040";
  container.before(panel);
  let walker = null, heading = 0, held = null, last = performance.now(), gaitElapsed = 0;
  const toggle = document.createElement("button");
  toggle.textContent = "\u6B69\u884C\u8A66\u9A13";
  panel.append(toggle);
  const versionTag = document.createElement("small");
  versionTag.textContent = "3D\u64CD\u4F5C " + MAP_VIEWER_BUILD_ID + (selectedAvatar ? " / \u4EBA\u7269GLB\u8AAD\u8FBC\u6210\u529F" : compiled.testAvatarModel ? " / \u4EBA\u7269GLB\u5931\u6557\u30FB\u4EE3\u66FF\u5263\u58EB" : " / \u30C6\u30B9\u30C8\u5263\u58EB");
  versionTag.setAttribute("role", "status");
  panel.append(versionTag);
  const seasonSelect = document.createElement("select"), weatherSelect = document.createElement("select"), timeSelect = document.createElement("select");
  for (const [select, values] of [[seasonSelect, [["spring", "\u6625"], ["summer", "\u590F"], ["autumn", "\u79CB"], ["winter", "\u51AC"]]], [weatherSelect, [["clear", "\u6674\u308C"], ["rain", "\u96E8"], ["storm", "\u5D50"]]], [timeSelect, [["day", "\u663C"], ["night", "\u591C"]]]]) {
    for (const [value, label] of values) select.add(new Option(label, value));
    panel.append(select);
  }
  seasonSelect.value = environment.season;
  weatherSelect.value = environment.weather;
  timeSelect.value = environment.time;
  const updateEnvironment = () => {
    environment.season = seasonSelect.value;
    environment.weather = weatherSelect.value;
    world = worldConditions({ ...world, season: environment.season, weather: environment.weather, minutes: timeSelect.value === "night" ? 1320 : 720 });
    environment.time = world.isNight ? "night" : "day";
    applyEnvironment();
    dirty = true;
  };
  seasonSelect.onchange = weatherSelect.onchange = timeSelect.onchange = updateEnvironment;
  const clockLabel = document.createElement("output");
  clockLabel.setAttribute("aria-label", "\u30B2\u30FC\u30E0\u5185\u65E5\u6642\u3068\u6C17\u6E29");
  panel.append(clockLabel);
  const syncClock = () => {
    clockLabel.textContent = "\u7B2C" + world.day + "\u65E5 " + formatWorldTime(world) + " / " + world.temperatureC.toFixed(1) + "\u2103";
  };
  syncClock();
  const clockButton = document.createElement("button");
  clockButton.textContent = "\u6642\u9593\u9032\u884C: \u505C\u6B62";
  panel.append(clockButton);
  let clockRunning = false, clockAccumulator = 0;
  clockButton.onclick = () => {
    clockRunning = !clockRunning;
    clockButton.textContent = clockRunning ? "\u6642\u9593\u9032\u884C: \u518D\u751F" : "\u6642\u9593\u9032\u884C: \u505C\u6B62";
  };
  const stick = document.createElement("div");
  stick.setAttribute("aria-label", "360\u5EA6\u79FB\u52D5\u30B9\u30C6\u30A3\u30C3\u30AF");
  stick.style.cssText = "position:absolute;left:16px;bottom:calc(18px + env(safe-area-inset-bottom, 0px));z-index:20;width:112px;height:112px;border-radius:50%;border:2px solid #8198aa;background:radial-gradient(circle,#384c5f,#18232b);touch-action:none;user-select:none;flex:none";
  const knob = document.createElement("div");
  knob.style.cssText = "position:absolute;width:44px;height:44px;left:34px;top:34px;border-radius:50%;background:linear-gradient(135deg,#d5e5f2,#6688a6);box-shadow:0 2px 8px #0009;pointer-events:none";
  stick.append(knob);
  container.style.position = "relative";
  container.append(stick);
  let stickPointer = null;
  const resetStick = () => {
    held = null;
    stickPointer = null;
    knob.style.transform = "translate(0px,0px)";
  };
  stick.onpointerdown = (e) => {
    if (stickPointer !== null) return;
    stickPointer = e.pointerId;
    stick.setPointerCapture(e.pointerId);
    updateStick(e);
  };
  function updateStick(e) {
    if (e.pointerId !== stickPointer) return;
    const r = stick.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2), length = Math.hypot(dx, dy), scale = Math.min(1, 42 / (length || 1));
    const deadzone = 7;
    const magnitude = Math.min(1, Math.max(0, (length - deadzone) / (42 - deadzone)));
    const x = length > deadzone ? dx / length * magnitude : 0, z = length > deadzone ? dy / length * magnitude : 0;
    held = magnitude > 0 ? [x, z] : null;
    knob.style.transform = "translate(" + dx * scale + "px," + dy * scale + "px)";
  }
  stick.onpointermove = updateStick;
  stick.onpointerup = stick.onpointercancel = stick.onlostpointercapture = (e) => {
    if (e.pointerId === stickPointer) resetStick();
  };
  const onWindowBlur = () => resetStick();
  const onVisibilityChange = () => {
    if (document.hidden) resetStick();
  };
  window.addEventListener("blur", onWindowBlur);
  document.addEventListener("visibilitychange", onVisibilityChange);
  toggle.onclick = () => {
    if (walker) {
      walker = null;
      swordsman.visible = false;
      controls.enabled = true;
      toggle.textContent = "\u6B69\u884C\u8A66\u9A13";
      camera.position.set(w * 0.9, Math.max(w, d) * 0.8, d * 1.1);
      controls.target.set(w / 2, 0, d / 2);
      controls.update();
      dirty = true;
      return;
    }
    const spawnOrder = Array.from({ length: map.width * map.height }, (_, index) => ({ i: index % map.width, j: Math.floor(index / map.width) })).sort((a, b) => Math.hypot(a.i - map.width / 2, a.j - map.height / 2) - Math.hypot(b.i - map.width / 2, b.j - map.height / 2));
    for (const { i, j } of spawnOrder) {
      if (walker) break;
      const x = (i + 0.5) * map.cellSizeM, z = (j + 0.5) * map.cellSizeM, y = groundAt(map, tiles, x, z);
      if (y !== null && !obstacles.some((o) => x > o.minX - 0.25 && x < o.maxX + 0.25 && z > o.minZ - 0.25 && z < o.maxZ + 0.25)) walker = { x, y, z };
    }
    if (walker) {
      walker.vy = 0;
      walker.grounded = true;
      swordsman.visible = true;
      swordsman.position.set(walker.x, walker.y, walker.z);
      camera.position.set(walker.x, walker.y + 2.8, walker.z + 4.2);
      camera.lookAt(walker.x, walker.y + 1.2, walker.z);
      controls.enabled = false;
      toggle.textContent = "\u4FEF\u77B0\u306B\u623B\u308B";
      dirty = true;
    } else {
      toggle.textContent = "\u6B69\u884C\u53EF\u80FD\u306A\u5730\u5F62\u306A\u3057";
    }
  };
  const resize = () => {
    const w2 = Math.max(1, container.clientWidth), h = Math.max(1, container.clientHeight);
    renderer.setSize(w2, h);
    camera.aspect = w2 / h;
    camera.updateProjectionMatrix();
  };
  const observer = new ResizeObserver(resize);
  observer.observe(container);
  resize();
  let dirty = true;
  controls.addEventListener("change", () => {
    dirty = true;
  });
  observer.disconnect();
  const resizeObserver = new ResizeObserver(() => {
    resize();
    dirty = true;
  });
  resizeObserver.observe(container);
  renderer.setAnimationLoop(() => {
    const now = performance.now(), dt = Math.min(0.05, (now - last) / 1e3);
    last = now;
    if (clockRunning) {
      clockAccumulator += dt;
      if (clockAccumulator >= 1) {
        world = worldConditions(advanceWorld(world, clockAccumulator));
        stepTerrainEffects(map, { temperatureC: world.temperatureC, rain: world.isRaining, seconds: clockAccumulator });
        clockAccumulator = 0;
        environment.time = world.isNight ? "night" : "day";
        environment.season = world.season;
        environment.weather = world.weather;
        timeSelect.value = environment.time;
        applyEnvironment();
        syncClock();
        dirty = true;
      }
    }
    if (walker) {
      const beforeX = walker.x, beforeZ = walker.z;
      if (held) {
        const [x, z] = held;
        const configured = Number(window.DEV2_MAP_WALK_SPEED);
        const speedLimit = Number.isFinite(configured) ? Math.max(3, Math.min(12, configured)) : 7;
        walker = moveWalker(map, tiles, obstacles, walker, x * dt * speedLimit, z * dt * speedLimit);
      }
      const floor = groundAt(map, tiles, walker.x, walker.z);
      if (floor !== null && floor < walker.y - 0.01) {
        walker = advanceVertical(walker, floor, dt);
      } else if (floor !== null) {
        walker.y = floor;
        walker.vy = 0;
        walker.grounded = true;
      }
      const dx = walker.x - beforeX, dz = walker.z - beforeZ, speed = Math.hypot(dx, dz) / Math.max(1e-3, dt);
      heading = movementHeading(dx, dz, heading);
      if (speed > 0.01) gaitElapsed += dt;
      const pose = gaitPose(gaitElapsed, speed);
      if (avatarMixer) {
        const action = locomotionAction(speed, action_master_default);
        const moving = action.id !== "idle";
        const next = moving ? avatarWalkAction || avatarIdleAction : avatarIdleAction || avatarWalkAction;
        if (next && next !== avatarCurrentAction) {
          if (avatarCurrentAction) avatarCurrentAction.paused = false;
          next.paused = false;
          avatarCurrentAction = transitionLocomotion(avatarCurrentAction, next);
        }
        if (avatarCurrentAction) {
          avatarCurrentAction.paused = !moving && !avatarIdleAction;
          avatarCurrentAction.setEffectiveTimeScale(moving ? Math.max(0.6, Math.min(1.8, speed / 4)) : 1);
        }
        avatarMixer.update(dt);
      }
      leftLeg.rotation.x = pose.leftLeg;
      rightLeg.rotation.x = pose.rightLeg;
      leftArm.rotation.x = pose.leftArm;
      rightArm.rotation.x = pose.rightArm;
      swordsman.position.y = walker.y + pose.bob;
      swordsman.position.x = walker.x;
      swordsman.position.z = walker.z;
      swordsman.rotation.y = heading;
      const followDistance = 4.2;
      const cameraBlend = 1 - Math.exp(-10 * dt);
      camera.position.lerp(new THREE.Vector3(walker.x, walker.y + 2.8, walker.z + followDistance), cameraBlend);
      camera.lookAt(walker.x, walker.y + 1.2, walker.z);
    } else controls.update();
    if (walker || dirty) {
      renderer.render(scene, camera);
      dirty = false;
    }
  });
  return { errors, dispose() {
    renderer.setAnimationLoop(null);
    resizeObserver.disconnect();
    window.removeEventListener("blur", onWindowBlur);
    document.removeEventListener("visibilitychange", onVisibilityChange);
    panel.remove();
    stick.remove();
    controls.dispose();
    const geometries = /* @__PURE__ */ new Set(), materials = /* @__PURE__ */ new Set(), textures = /* @__PURE__ */ new Set();
    scene.traverse((o) => {
      if (o.geometry) geometries.add(o.geometry);
      for (const m of [].concat(o.material || [])) {
        materials.add(m);
        for (const v of Object.values(m)) if (v?.isTexture) textures.add(v);
      }
    });
    textures.forEach((t) => t.dispose());
    materials.forEach((m) => m.dispose());
    geometries.forEach((g) => g.dispose());
    for (const texture of terrainTextures.values()) texture.dispose();
    renderer.dispose();
    container.replaceChildren();
  } };
}
export {
  MAP_VIEWER_BUILD_ID,
  showCompiled,
  showMap
};
