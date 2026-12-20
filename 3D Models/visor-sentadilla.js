"use strict";
const $ = (id) => document.getElementById(id);
const canvas = document.querySelector("canvas"),
  video = document.querySelector("video");
const gl = canvas.getContext("webgl2", { antialias: true, alpha: false });
const maxBufferSide = gl ? gl.getParameter(gl.MAX_RENDERBUFFER_SIZE) : 1;
const waiting = new Map(),
  blobs = new Map();
window.recibir = (id, base64) => {
  const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
  const data = new Response(
    new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")),
  ).arrayBuffer();
  blobs.set(id, data);
  waiting.get(id)?.(data);
  waiting.delete(id);
};
function load(id) {
  if (blobs.has(id)) return blobs.get(id);
  return new Promise((ok, fail) => {
    waiting.set(id, ok);
    const s = document.createElement("script");
    s.src = "visor/" + id + ".js";
    s.onerror = () => fail(Error("Archivo inaccesible: " + id));
    document.body.append(s);
  });
}
let pg, bg, roomReady;
function program(v, f) {
  const p = gl.createProgram();
  for (const [src, type] of [
    [v, gl.VERTEX_SHADER],
    [f, gl.FRAGMENT_SHADER],
  ]) {
    const sh = gl.createShader(type);
    gl.shaderSource(
      sh,
      "#version 300 es\nprecision highp float;precision highp int;\n" + src,
    );
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS))
      throw Error(gl.getShaderInfoLog(sh));
    gl.attachShader(p, sh);
  }
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS))
    throw Error(gl.getProgramInfoLog(p));
  return p;
}
function loadRoom() {
  if (!roomReady)
    roomReady = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "visor/gimnasio.js";
      script.onerror = () => reject(Error("No se pudo cargar el gimnasio"));
      script.onload = () => resolve(window.gimnasioDO);
      document.body.append(script);
    }).then((faces) =>
      Promise.all(
        faces.map(async (url, i) => {
          const img = new Image();
          img.src = url;
          await img.decode();
          gl.activeTexture(gl.TEXTURE0 + 2 + i);
          gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
          gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
          gl.texImage2D(
            gl.TEXTURE_2D,
            0,
            gl.RGB,
            gl.RGB,
            gl.UNSIGNED_BYTE,
            img,
          );
          for (const param of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T])
            gl.texParameteri(gl.TEXTURE_2D, param, gl.CLAMP_TO_EDGE);
          gl.generateMipmap(gl.TEXTURE_2D);
          gl.useProgram(bg);
          gl.uniform1i(
            gl.getUniformLocation(bg, ["px", "nx", "py", "ny", "pz", "nz"][i]),
            2 + i,
          );
        }),
      ),
    );
  return roomReady;
}
let agxTexture, shadowTexture, machineOffset;
function bindLighting(lut, shade) {
  gl.useProgram(pg);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  if (!agxTexture) {
    agxTexture = gl.createTexture();
    gl.activeTexture(gl.TEXTURE8);
    gl.bindTexture(gl.TEXTURE_3D, agxTexture);
    gl.texImage3D(
      gl.TEXTURE_3D,
      0,
      gl.RGBA8,
      48,
      48,
      48,
      0,
      gl.RGBA,
      gl.UNSIGNED_BYTE,
      new Uint8Array(lut),
    );
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  }
  const [offset, frames, rows, width] = new Uint32Array(shade, 0, 4);
  machineOffset = offset;
  gl.activeTexture(gl.TEXTURE9);
  if (!shadowTexture) shadowTexture = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, shadowTexture);
  gl.texImage2D(
    gl.TEXTURE_2D,
    0,
    gl.RGBA8,
    width,
    frames * rows,
    0,
    gl.RGBA,
    gl.UNSIGNED_BYTE,
    new Uint8Array(shade, 16, width * frames * rows * 4),
  );
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  gl.uniform1i(gl.getUniformLocation(pg, "shadeFrames"), frames);
  gl.uniform1i(gl.getUniformLocation(pg, "shadeRows"), rows);
}

function createGeometry(buf) {
  const [vertices, count] = new Uint32Array(buf, 0, 2);
  const target = gl.createVertexArray();
  gl.bindVertexArray(target);
  const vbo = gl.createBuffer(),
    ibo = gl.createBuffer(),
    data = new Float32Array(buf, 8, vertices * 17);
  gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
  gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibo);
  gl.bufferData(
    gl.ELEMENT_ARRAY_BUFFER,
    new Uint32Array(buf, 8 + vertices * 68, count),
    gl.STATIC_DRAW,
  );
  for (const [name, size, offset] of [
    ["pos", 3, 0],
    ["nor", 3, 3],
    ["texcoord", 2, 6],
    ["kind", 1, 8],
    ["joints", 4, 9],
    ["weights", 4, 13],
  ]) {
    const loc = gl.getAttribLocation(pg, name);
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 68, offset * 4);
  }
  return { vao: target, count, vbo, vertices: data };
}
const el = (selector) => document.querySelector(selector);
const audio = new Audio(),
  slider = el("input"),
  start = el(".startAudio"),
  panel = el(".tutorial"),
  follow = el(".follow");
const clock = (t) =>
  Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
let body,
  bar,
  track,
  grips,
  empty,
  manual = null,
  drag = null,
  view,
  playing = false,
  ready = false,
  broken = false;
let time = 0,
  last = 0,
  dirty = true;
$("review").hidden = window !== top || !location.pathname.startsWith("/lab/");
async function init() {
  if (!gl) throw Error("WebGL 2 no disponible");
  pg = program(shaderModelo.vert, shaderModelo.frag);
  bg = program(shaderModelo.bv, sueloSentadilla);
  empty = gl.createVertexArray();
  const [mesh, equipment, raw, lut, shadow, patch] = await Promise.all([
    load("titan"),
    load("barra-guia-0043"),
    load("guia-0043"),
    load("agx"),
    load("sombras-0043"),
    load("palmas-0043"),
    loadRoom(),
  ]);
  const changes = new Float32Array(patch), vertices = new Float32Array(mesh, 8);
  for (let i = 0; i < changes.length; i += 4) {
    vertices.set(changes.subarray(i + 1, i + 4), changes[i] * 17);
  }
  body = createGeometry(mesh);
  bar = createGeometry(equipment);
  track = new Float32Array(raw);
  grips = new Uint32Array(mesh, mesh.byteLength - 4, 1)[0];
  bindLighting(lut, shadow);
  gl.uniform1i(gl.getUniformLocation(pg, "agx"), 8);
  gl.uniform1i(gl.getUniformLocation(pg, "shadows"), 9);
  const resp = await fetch("sentadilla.mp3");
  if (!resp.ok) throw Error("No se pudo cargar la narración");
  audio.src = URL.createObjectURL(await resp.blob());
  await new Promise((ok, fail) => {
    audio.onloadedmetadata = ok;
    audio.onerror = fail;
  });
  ready = true;
  start.disabled = $("pause").disabled = false;
  start.textContent = "▶ Reproducir guía";
  requestAnimationFrame(tick);
}
function draw() {
  const w = canvas.clientWidth,
    h = canvas.clientHeight;
  if (!w || !h) return;
  const scale = Math.min(
    devicePixelRatio * 1.35,
    2.4,
    Math.sqrt(3000000 / (w * h)),
    maxBufferSide / w,
    maxBufferSide / h,
  );
  const width = Math.round(w * scale),
    height = Math.round(h * scale);
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }
  gl.viewport(0, 0, width, height);
  const { pitch, yaw, center, extent } = manual || view;
  const cy = Math.cos(yaw),
    sy = Math.sin(yaw),
    cp = Math.cos(pitch),
    sp = Math.sin(pitch);
  const vec = {
    eye: [sy * cp, -cy * cp, sp],
    rightV: [cy, sy, 0],
    upV: [-sy * sp, cy * sp, cp],
    center,
  };
  const ext = extent * Math.max(1, (0.95 * h) / w);
  function place(p) {
    gl.useProgram(p);
    gl.uniform1f(gl.getUniformLocation(p, "gym"), 5);
    for (const [name, value] of Object.entries(vec))
      gl.uniform3fv(gl.getUniformLocation(p, name), value);
    gl.uniform2f(gl.getUniformLocation(p, "extent"), (ext * w) / h, ext);
  }
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.disable(gl.DEPTH_TEST);
  place(bg);
  gl.uniform3fv(gl.getUniformLocation(bg, "pieL"), view.feet[0]);
  gl.uniform3fv(gl.getUniformLocation(bg, "pieR"), view.feet[1]);
  gl.bindVertexArray(empty);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  gl.enable(gl.DEPTH_TEST);
  place(pg);
  gl.uniform1f(gl.getUniformLocation(pg, "phase"), view.frame / 72);
  gl.uniform4fv(
    gl.getUniformLocation(pg, "rotations[0]"),
    view.sample.subarray(0, 256),
  );
  gl.uniform4fv(
    gl.getUniformLocation(pg, "duals[0]"),
    view.sample.subarray(256),
  );
  for (const [obj, count, offset] of [
    [body, grips, 0],
    [bar, bar.count, machineOffset],
  ]) {
    gl.uniform1i(gl.getUniformLocation(pg, "vertexBase"), offset);
    gl.bindVertexArray(obj.vao);
    gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, 0);
  }
}
function guided() {
  manual = null;
  follow.hidden = true;
  dirty = true;
}
function seek(t) {
  time = t;
  audio.currentTime = t;
  guided();
}
const buttons = sentadilla.chapters.map(([t, title], i) => {
  const b = document.createElement("button");
  b.textContent = i === 0 ? "Inicio" : i === 6 ? "Rep." : i;
  b.title = title;
  b.setAttribute("aria-label", title);
  b.onclick = () => seek(t);
  el(".steps").append(b);
  return b;
});
function tick(timestamp) {
  if (!broken) requestAnimationFrame(tick);
  if (!video.hidden || (!playing && !dirty) || timestamp - last < 1000 / 45)
    return;
  last = timestamp;
  dirty = false;
  if (playing) time = audio.currentTime;
  view = sentadilla.at(time, track);
  draw();
  const i = sentadilla.chapters.findLastIndex(([t]) => t <= time);
  el(".lesson span").textContent =
    i === 0
      ? time >= 9
        ? "GUÍA 3D"
        : Math.floor(time / 3) + 1 + " / 3"
      : i === 6
        ? "REPASO"
        : "0" + i + " / 05";
  el("strong").textContent = view.chapter;
  el(".caption").textContent = view.caption;
  slider.value = time;
  el("output").value = clock(time);
  buttons.forEach((b, j) => b.setAttribute("aria-pressed", j === i));
  start.hidden = playing || time > 0;
}
function pause() {
  playing = false;
  audio.pause();
  $("pause").textContent = "Reproducir";
  dirty = true;
}
function toggle() {
  if (playing) return pause();
  if (time >= sentadilla.duration - 0.01) seek(0);
  playing = true;
  $("pause").textContent = "Pausar";
  audio.play().catch(pause);
}
audio.onended = () => {
  time = sentadilla.duration;
  pause();
};
start.onclick = $("pause").onclick = toggle;
slider.oninput = () => seek(+slider.value);
follow.onclick = $("reset").onclick = guided;
el(".sound").onclick = () => {
  audio.muted = !audio.muted;
  el(".sound").textContent = audio.muted ? "Activar voz" : "Silenciar";
};
function move(dx, dy, zoom = 1) {
  if (!view) return;
  manual ??= {
    yaw: view.yaw,
    pitch: view.pitch,
    extent: view.extent,
    center: view.center,
  };
  manual.yaw += dx;
  manual.pitch = Math.min(1.48, Math.max(-0.08, manual.pitch + dy));
  manual.extent = Math.min(2, Math.max(0.24, manual.extent * zoom));
  follow.hidden = false;
  dirty = true;
}
canvas.onpointerdown = (e) => {
  canvas.setPointerCapture(e.pointerId);
  drag = [e.clientX, e.clientY];
};
canvas.onpointermove = (e) => {
  if (drag) {
    move((drag[0] - e.clientX) * 0.009, (e.clientY - drag[1]) * 0.008);
    drag = [e.clientX, e.clientY];
  }
};
canvas.onpointerup = canvas.onpointercancel = () => (drag = null);
canvas.onwheel = (e) => {
  e.preventDefault();
  move(0, 0, Math.exp(0.001 * e.deltaY));
};
canvas.onkeydown = (e) => {
  if (e.key.startsWith("Arrow")) {
    e.preventDefault();
    move(
      e.key === "ArrowRight" ? 0.12 : e.key === "ArrowLeft" ? -0.12 : 0,
      e.key === "ArrowUp" ? 0.09 : e.key === "ArrowDown" ? -0.09 : 0,
    );
  }
};
new ResizeObserver(() => (dirty = true)).observe(canvas);
function switchVideo(on) {
  pause();
  panel.hidden = canvas.hidden = $("pause").hidden = $("reset").hidden = on;
  video.hidden = !on;
  $("mode").textContent = on ? "Girar en 3D" : "Ver vídeo";
  if (on) {
    video.currentTime = time;
    video.muted = audio.muted;
    if (!broken) video.play().catch(() => {});
  } else {
    video.pause();
    seek(video.currentTime);
  }
}
$("mode").onclick = () => switchVideo(video.hidden);
function fallback(e) {
  console.warn(e);
  broken = true;
  switchVideo(true);
  $("mode").hidden = true;
}
canvas.addEventListener("webglcontextlost", fallback);
init().catch(fallback);
