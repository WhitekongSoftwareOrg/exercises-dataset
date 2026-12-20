// Pista 0043. Las tres primeras vueltas conservan los 72 fotogramas a 24 fps.
const sentadilla = (() => {
  const duration = 84;
  const chapters = [
    [0, "Tres repeticiones"],
    [13.08, "Apoyo de la barra"],
    [25.88, "Salida del soporte"],
    [39.56, "Posición de los pies"],
    [52.6, "Profundidad"],
    [68.6, "Trayectoria"],
    [79.64, "Repetición completa"],
  ];
  const lines = [
    [0, "Primera repetición · Vista de tres cuartos"],
    [3, "Segunda repetición · Perfil"],
    [6, "Tercera repetición · Frente"],
    [9, "Vamos a revisar cinco detalles de tu sentadilla con barra."],
    [13.08, "Primero, dónde apoyas la barra."],
    [16.04, "En la sentadilla alta, colócala sobre los trapecios."],
    [19.72, "Para la variante baja, apóyala un poco más abajo,"],
    [23.08, "sobre la parte posterior de los hombros."],
    [25.88, "Segundo, la salida del soporte."],
    [28.84, "Extiende las piernas para sacar la barra"],
    [31.24, "y da un paso atrás."],
    [33, "Lleva el otro pie a su altura y, si hace falta,"],
    [36.04, "ajusta la posición con un tercer paso corto."],
    [39.56, "Tercero, la separación de los pies."],
    [42.68, "Prueba una posición un poco más ancha que tus hombros,"],
    [45.88, "con las puntas ligeramente hacia fuera."],
    [48.68, "Ajusta la distancia hasta que puedas bajar con estabilidad."],
    [52.6, "Cuarto, la profundidad."],
    [55.08, "Fíjate en la línea que marca la parte superior de la rodilla."],
    [58.92, "Al pasar la paralela, el pliegue de la cadera"],
    [61.56, "queda por debajo de esa línea."],
    [63.96, "Busca una profundidad que puedas controlar"],
    [66.36, "sin levantar los talones."],
    [68.6, "Quinto, la trayectoria de la barra."],
    [71.56, "Vista de perfil, intenta que se mantenga sobre la mitad del pie."],
    [76.2, "Sigue la línea vertical al bajar y al subir."],
    [79.64, "Ahora observa la repetición completa."],
  ];
  // Tiempo, azimut, elevación, centro de la cámara y semialtura.
  const shots = [
    [0, 42, 12, 0, 0.03, 0.96, 1.31],
    [3, 82, 9, 0, 0.02, 0.97, 1.25],
    [6, 0, 9, 0, 0, 0.97, 1.28],
    [9, 136, 14, 0, 0.08, 1.04, 1.26],
    [13.08, 161, 9, 0, 0.1, 1.38, 0.84],
    [16.04, 180, 4, 0, 0.16, 1.46, 0.63],
    [19.72, 180, 5, 0, 0.16, 1.46, 0.61],
    [25.88, 55, 12, 0, -0.17, 0.97, 1.32],
    [31.24, 37, 24, 0, -0.13, 0.45, 0.69],
    [36.04, 14, 26, 0, -0.04, 0.26, 0.56],
    [39.56, 0, 9, 0, 0.01, 1, 1.27],
    [45.88, 0, 62, 0, -0.045, 0.16, 0.53],
    [48.68, 25, 11, 0, 0, 0.93, 1.23],
    [52.6, 82, 6, 0, 0, 0.85, 1.15],
    [55.08, 90, 3, 0, 0.02, 0.52, 0.67],
    [63.96, 60, 8, 0, 0.035, 0.92, 1.23],
    [68.6, 88, 3, 0, 0, 0.95, 1.28],
    [71.56, 90, 0, 0, -0.017, 0.94, 1.27],
    [79.64, 38, 12, 0, 0.04, 0.96, 1.3],
  ];
  const smooth = (x) => {
    x = Math.max(0, Math.min(1, x));
    return x * x * (3 - 2 * x);
  };
  function at(t, track) {
    const part = (a, b) => smooth((t - a) / (b - a));
    const cycle = (a, b, c, d) => part(a, b) - part(c, d);
    let f = 0,
      phase = 0;
    if (t < 9) f = phase = (t * 24) % 72;
    else if (t < 13.08) f = phase = 36 * cycle(9, 10.6, 11.1, 12.95);
    else if (t < 25.88) f = 72 + 12 * part(20.52, 22.58);
    else if (t < 39.56) {
      const steps = [
        [28.84, 30.25],
        [31.35, 32.65],
        [33, 34.45],
        [36.75, 38.5],
      ];
      const i = steps.findLastIndex(([start]) => start <= t);
      f = i < 0 ? 85 : 85 + i * 13 + 12 * part(...steps[i]);
    } else if (t < 48.68)
      f =
        t < 45.88
          ? 137 + 12 * part(43.16, 44.92)
          : 150 + 12 * part(46.2, 47.87);
    else {
      let depth;
      if (t < 52.6) depth = cycle(48.85, 50.75, 51.05, 52.59);
      else if (t < 68.6)
        depth =
          0.67 * part(53.3, 55.8) +
          0.33 * part(58.95, 61.75) -
          part(64, 66) +
          cycle(66, 67.1, 67.25, 68.58);
      else if (t < 79.64)
        depth = cycle(71.65, 73.75, 74, 75.96) + cycle(76.75, 78, 78.15, 79.58);
      else depth = cycle(79.8, 81.56, 81.95, 83.8);
      phase = depth * 36;
      f = 163 + phase;
    }
    const sample = new Float32Array(512),
      i = Math.floor(f),
      next = t < 9 ? (i + 1) % 72 : Math.min(i + 1, 199),
      u = f - i;
    for (let k = 0; k < 256; k += 4) {
      let dot = 0;
      for (let j = k; j < k + 4; j++)
        dot += track[512 * i + j] * track[512 * next + j];
      for (let j = k; j < k + 4; j++)
        for (const p of [j, j + 256])
          sample[p] =
            (1 - u) * track[512 * i + p] +
            (dot < 0 ? -u : u) * track[512 * next + p];
    }
    function prop(slot, visible, y = 0, z = 0) {
      const k = slot * 4;
      sample.set([0, 0, 0, 1], k);
      sample.set([0, y / 2, visible ? (z - 0.952) / 2 : -10, 0], 256 + k);
    }
    const drop = part(20.52, 22.58);
    prop(59, t >= 25.88 && t < 39.56);
    prop(
      60,
      t >= 16.04 && t < 25.88,
      0.191 + 0.045 * drop,
      1.547 - 0.081 * drop,
    );
    prop(61, t >= 43.65 && t < 48.68);
    prop(62, t >= 55.1 && t < 64, 0, 0.59);
    prop(63, t >= 71.56 && t < 79.64);
    // Centro de apoyo de cada pie a partir de la transformación del tobillo.
    function foot(k, s) {
      const idx = k * 4;
      const [x, y, z, w] = sample.subarray(idx, idx + 4);
      const [a, b, c, d] = sample.subarray(idx + 256, idx + 260);
      const len = x * x + y * y + z * z + w * w;
      const px = s * 0.2,
        py = -0.021,
        pz = -0.922;
      const u = y * pz - z * py,
        v = z * px - x * pz,
        h = x * py - y * px;
      return [
        px + (2 * (w * (a + u) - x * d + y * (c + h) - z * (b + v))) / len,
        py + (2 * (w * (b + v) - y * d + z * (a + u) - x * (c + h))) / len,
        pz +
          0.952 +
          (2 * (w * (c + h) - z * d + x * (b + v) - y * (a + u))) / len,
      ];
    }
    const feet = [foot(11, 1), foot(37, -1)];
    const [, az, el, x, y, z, extent] = shots.findLast(([s]) => s <= t);
    return {
      sample,
      feet,
      frame: phase,
      yaw: (az * Math.PI) / 180,
      pitch: (el * Math.PI) / 180,
      center: [x, y, z - 0.952],
      extent,
      chapter: chapters.findLast(([s]) => s <= t)[1],
      caption: lines.findLast(([s]) => s <= t)[1],
    };
  }
  return { duration, at, chapters };
})();
if (typeof module !== "undefined") module.exports = sentadilla;
