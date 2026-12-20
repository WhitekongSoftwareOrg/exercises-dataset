// Guía de la ficha 106. Los tiempos se expresan en segundos de la explicación.
// Cada plano fija inicio, azimut, elevación, centro Y, altura y semialtura.
const pesoMuerto = (() => {
  // Inicios de frase de la toma continua de Eleven v4, en segundos.
  const cue = {
    intro: 0.0,
    feet: 4.0,
    center: 8.72,
    bend: 13.12,
    grip: 16.56,
    chest: 19.92,
    arms: 23.36,
    knees: 27.12,
    tension: 31.36,
    lift: 35.36,
    lower: 39.6,
    repeat: 43.76,
    finish: 47.2,
  };
  const chapters = [
    [cue.intro, "Peso muerto con barra"],
    [cue.feet, "Apoyo de los pies"],
    [cue.bend, "Agarre"],
    [cue.chest, "Espalda y pecho"],
    [cue.knees, "Rodillas"],
    [cue.lift, "Despegue"],
    [cue.repeat, "Repetición completa"],
  ];
  const shots = [
    [cue.intro, 48, 13, -0.13, 0.98, 1.3],
    [cue.feet, 52, 18, -0.055, 0.232, 0.255],
    [cue.center, 0, 80, -0.095, 0.18, 0.36],
    [cue.bend, 0, 9, -0.15, 0.51, 0.69],
    [cue.grip, 0, 8, -0.15, 0.38, 0.5],
    [cue.chest, 77, 12, -0.15, 0.66, 0.84],
    [cue.arms, 49, 15, -0.2, 0.57, 0.79],
    [cue.knees, 0, 10, -0.18, 0.52, 0.65],
    [cue.tension, -28, 16, -0.16, 0.5, 0.66],
    [cue.lift, 81, 5, -0.1, 0.91, 1.22],
    [cue.lower, 56, 11, -0.11, 0.9, 1.22],
    [cue.repeat, 36, 13, -0.12, 0.9, 1.26],
  ];
  const subtitles = [
    [cue.intro, "Vamos a preparar el peso muerto con barra en cinco pasos."],
    [
      cue.feet,
      "Acércate hasta dejar unos dos centímetros entre las tibias y la barra.",
    ],
    [cue.center, "Vista desde arriba, la barra cruza la mitad de ambos pies."],
    [cue.bend, "Lleva la cadera atrás y flexiona las rodillas."],
    [cue.grip, "Agarra la barra justo por fuera de las piernas."],
    [cue.chest, "Eleva el pecho y mantén la espalda neutra."],
    [cue.arms, "Acerca las tibias a la barra con los brazos extendidos."],
    [cue.knees, "Orienta las rodillas hacia fuera, en línea con los pies."],
    [cue.tension, "Aprieta la barra y crea tensión antes de despegar."],
    [
      cue.lift,
      "Empuja el suelo con los pies y extiende las rodillas y la cadera.",
    ],
    [
      cue.lower,
      "Mantén la barra cerca de las piernas durante todo el recorrido.",
    ],
    [cue.repeat, "Repite el movimiento con la barra cerca del cuerpo."],
    [cue.finish, "Cadera atrás, flexiona las rodillas y apoya los discos."],
  ];
  const duration = 51.52;
  const clock = (t) =>
    Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
  let time = 0;
  const current = (items) => items.findLastIndex(([t]) => t <= time);
  const sample = new Float32Array(512);
  // Interpolación de cuaterniones duales, manteniendo el signo de cada articulación.
  function pose(track, frame, grounded) {
    const first = Math.floor(frame) * 512,
      next = (first + 512) % track.length,
      t = frame % 1;
    for (let k = 0; k < 256; k += 4) {
      const a = grounded && k === 58 * 4 ? 0 : first;
      const b = grounded && k === 58 * 4 ? 0 : next;
      let dot = 0;
      for (let j = k; j < k + 4; j++) dot += track[a + j] * track[b + j];
      const blend = dot < 0 ? -t : t;
      for (let j = k; j < k + 4; j++)
        for (const p of [j, j + 256])
          sample[p] = track[a + p] * (1 - t) + track[b + p] * blend;
    }
    // Aproximación inicial del atleta a la barra, que permanece fija.
    if (time >= cue.feet && time < cue.bend) {
      const dy = -0.5 * 0.072;
      for (let k = 0; k < 58 * 4; k += 4) {
        const d = 256 + k;
        sample[d] += dy * sample[k + 2];
        sample[d + 1] += dy * sample[k + 3];
        sample[d + 2] -= dy * sample[k];
        sample[d + 3] -= dy * sample[k + 1];
      }
    }
    // Las guías son parte de la malla, también en cámara libre y en el MP4.
    function show(k, visible, x = 0) {
      sample[256 + k * 4] = x / 2;
      sample[256 + k * 4 + 2] = visible ? -0.952 / 2 : -10;
    }
    show(59, time >= 5.52 && time < cue.center);
    show(60, time >= cue.center && time < cue.bend);
    show(
      61,
      (time >= cue.grip && time < cue.chest) ||
        (time >= cue.tension && time < cue.lift),
    );
    for (const s of [-1, 1])
      show(
        s === 1 ? 62 : 63,
        time >= 27.76 && time < cue.tension,
        s * 0.054 * (opening() - 1),
      );
    return sample;
  }
  function smooth(x) {
    x = Math.min(1, Math.max(0, x));
    return x * x * (3 - 2 * x);
  }
  function opening() {
    return smooth((time - 27.76) / (29.36 - 27.76));
  }
  function plan(track) {
    const [, az, elev, y, h, r] = shots[current(shots)];
    const grounded = time >= cue.feet && time < cue.grip;
    let frame = grounded
      ? 85 + 36 * (1 - smooth((time - cue.bend) / (cue.grip - cue.bend)))
      : 72 + 12 * opening();
    // Una repetición por instrucción. La extensión termina con «cadera»
    // y la última bajada se inicia al decir «Cadera atrás».
    function rep(start, top, down, end) {
      return (
        36 *
        smooth(
          Math.min((time - start) / (top - start), (end - time) / (end - down)),
        )
      );
    }
    if (time < cue.feet) frame = rep(0, 1.76, 2.1, 3.88);
    else if (time >= cue.repeat)
      frame = rep(cue.repeat, 46.24, cue.finish, 51.28);
    else if (time >= cue.lift) frame = rep(cue.lift, 38.95, cue.lower, 43.48);
    const yaw = (az * Math.PI) / 180;
    return {
      sample: pose(track, frame, grounded),
      frame: grounded ? frame - 85 : frame >= 72 ? 0 : frame,
      yaw,
      pitch: (elev * Math.PI) / 180,
      center: [0, y, h - 0.952],
      extent: r,
    };
  }
  // El exportador usa los mismos planos, articulaciones y subtítulos que WebGL.
  if (typeof document === "undefined") {
    module.exports = {
      duration,
      cue,
      at(t, track) {
        time = t;
        return {
          ...plan(track),
          chapter: chapters[current(chapters)][1],
          caption: subtitles[current(subtitles)][1],
        };
      },
    };
    return;
  }
  const panel = document.createElement("div");
  panel.className = "tutorial";
  panel.hidden = true;
  panel.innerHTML = `<div class="lesson"><span></span><strong></strong></div>
    <button class="sound">Silenciar</button>
    <button class="startAudio">▶ Reproducir guía</button>
    <button class="follow" hidden>Volver a cámara guiada</button>
    <div class="transport"><div class="caption"></div>
      <div class="steps" aria-label="Capítulos"></div>
      <div class="scrub"><output>0:00</output><input type="range" min="0" max="${duration}" step=".01" value="0" aria-label="Tiempo de la guía"><span>${clock(duration)}</span></div>
    </div>`;
  document.querySelector(".stage").append(panel);
  const el = (sel) => panel.querySelector(sel);
  const slider = el("input"),
    follow = el(".follow");
  let index = -1,
    caption = -1,
    free = false,
    enabled = false;
  const go = (t) => {
    time = t;
    if (audio.readyState) audio.currentTime = t;
    startButton.hidden = !paused || t !== 0;
    auto();
  };
  const audio = new Audio();
  // El servidor local no implementa peticiones Range. La copia en memoria permite saltar de capítulo.
  let loading;
  function preload() {
    if (!loading)
      loading = fetch("peso-muerto.mp3")
        .then((response) => {
          if (!response.ok) throw Error(response.status);
          return response.blob();
        })
        .then((blob) => {
          audio.src = URL.createObjectURL(blob);
          audio.onloadedmetadata = () => {
            audio.currentTime = time;
            if (!paused && enabled) sync();
          };
        })
        .catch(() => audio.onerror());
  }
  const sound = el(".sound"),
    startButton = el(".startAudio");
  startButton.onclick = () => document.getElementById("pause").click();
  sound.onclick = () => {
    audio.muted = !audio.muted;
    sound.textContent = audio.muted ? "Activar voz" : "Silenciar";
  };
  audio.onerror = () => {
    sound.textContent = "Sin audio";
    sound.disabled = true;
  };
  const sync = () => {
    startButton.hidden = !paused || time !== 0;
    if (!enabled || paused || mode !== "3D") audio.pause();
    else if (audio.readyState) {
      audio.currentTime = time;
      audio.play().catch((err) => {
        if (err.name !== "AbortError" && !paused)
          document.getElementById("pause").click();
      });
    }
  };
  function auto() {
    free = false;
    follow.hidden = true;
  }
  follow.onclick = auto;
  slider.oninput = () => go(+slider.value);
  const buttons = chapters.map(([start, title], i) => {
    const b = document.createElement("button");
    b.textContent = i === 0 ? "Inicio" : i === 6 ? "Rep." : i;
    b.title = title;
    b.setAttribute("aria-label", title);
    b.onclick = () => go(start);
    el(".steps").append(b);
    return b;
  });
  function tick(dt, track, aspect) {
    if (!paused) {
      if (audio && !audio.paused) time = audio.currentTime;
      else if (sound.disabled) time += dt;
      else if (audio.ended) time = duration;
      if (time >= duration) {
        time = duration;
        document.getElementById("pause").click();
      }
    }
    const i = current(chapters),
      c = current(subtitles);
    if (i !== index) {
      index = i;
      el(".lesson span").textContent =
        i === 0 ? "GUÍA 3D" : i === 6 ? "REPASO" : "0" + i + " / 05";
      el("strong").textContent = chapters[i][1];
      buttons.forEach((b, j) => b.setAttribute("aria-pressed", j === i));
    }
    if (c !== caption) {
      caption = c;
      el(".caption").textContent = subtitles[c][1];
    }
    slider.value = time;
    el("output").value = clock(time);
    const view = plan(track);
    if (free) {
      view.center = [0, -0.12, 0];
      view.extent = 1.25;
    } else {
      yaw = view.yaw;
      pitch = view.pitch;
      zoom = 1;
    }
    view.extent *= Math.max(1, 0.92 / aspect);
    return view;
  }
  return {
    tick,
    sync,

    set(on) {
      enabled = on;
      panel.hidden = !on;
      panel.parentElement.classList.toggle("guided", on);
      if (on) {
        preload();
        paused = true;
        document.getElementById("pause").textContent = "Reproducir";
        go(0);
        index = caption = -1;
      }
      sync();
    },
    manual() {
      if (enabled) {
        free = true;
        follow.hidden = false;
      }
    },
    resume() {
      if (time >= duration) go(0);
      sync();
    },
    auto,
  };
})();
