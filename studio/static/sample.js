// Original animated artwork and a small, synthesized score. No remote assets.
"use strict";
const sample = (() => {
  const seconds = 12;
  const tau = Math.PI * 2;
  const sin = Math.sin;
  const random = () => {
    let seed = 7192;
    return () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  };
  function paint(canvas, t) {
    const ctx = canvas.getContext("2d");
    const k = canvas.width / 540;
    const rng = random();
    ctx.setTransform(k, 0, 0, k, 0, 0);
    const box = (x, y, w, h, color) => {
      ctx.fillStyle = color;
      ctx.fillRect(x, y, w, h);
    };
    const gradient = (y, h, colors) => {
      const g = ctx.createLinearGradient(0, y, 0, y + h);
      colors.forEach((color, i) =>
        g.addColorStop(i / (colors.length - 1), color),
      );
      return g;
    };
    const circle = (x, y, r, fill) => {
      ctx.beginPath();
      ctx.arc(x, y, r, 0, tau);
      ctx.fillStyle = fill;
      ctx.fill();
    };
    const a = t / seconds;
    const horizon = 540;
    box(
      0,
      0,
      540,
      960,
      gradient(0, 565, ["#152341", "#4f5276", "#cd6973", "#ff945a", "#ffd78d"]),
    );
    for (let i = 0; i < 90; i++) {
      const x = rng() * 540,
        y = rng() * 300;
      circle(
        x,
        y,
        rng() * 0.85 + 0.16,
        "rgba(255,237,206," + (0.32 + 0.25 * sin(i + t * 1.3)) + ")",
      );
    }
    const sx = 278 - 18 * a,
      sy = 358 + 105 * a;
    const halo = ctx.createRadialGradient(sx, sy, 87, sx, sy, 299);
    halo.addColorStop(0, "#ffbb6480");
    halo.addColorStop(1, "#ff9e6000");
    box(0, 0, 540, 600, halo);
    circle(
      sx,
      sy,
      112,
      gradient(sy - 112, 224, ["#fffee2", "#ffe09c", "#ffaf5c"]),
    );
    ctx.strokeStyle = "#ffdfae85";
    ctx.lineWidth = 0.8;
    ctx.beginPath();
    ctx.arc(sx, sy, 134, 0, tau);
    ctx.stroke();
    for (let i = 0; i < 36; i++) {
      const y = 224 + rng() * 250,
        x = rng() * 800 - 195 + t * (0.7 + rng() * 1.8);
      box(x, y, 18 + rng() * 93, 0.4 + rng() * 1.2, "#ffd0a64a");
    }
    // Five ridges move at different speeds to give the camera a sense of depth.
    const ridge = (level, amp, phase, speed, ink) => {
      ctx.beginPath();
      ctx.moveTo(-2, horizon);
      for (let x = -2; x <= 544; x += 2) {
        const u = x + t * speed;
        const y =
          level +
          amp *
            (0.57 * sin(u * 0.014 + phase) +
              0.32 * sin(u * 0.033 - phase) +
              0.14 * sin(u * 0.082 + phase) +
              0.068 * sin(u * 0.24) +
              0.035 * sin(u * 1.93));
        ctx.lineTo(x, y);
      }
      ctx.lineTo(543, horizon);
      ctx.closePath();
      ctx.fillStyle = ink;
      ctx.fill();
    };
    ridge(425, 45, 3, 0.4, "#d97663");
    ridge(454, 47, 0.8, 0.9, "#a45d60");
    ridge(480, 41, 4, 1.8, "#734964");
    ridge(506, 27, 3.6, 3, "#4e415f");
    ridge(527, 15, -1.2, 4, "#31384f");
    box(
      0,
      horizon,
      540,
      420,
      gradient(horizon, 364, [
        "#f7a067",
        "#ac6469",
        "#544865",
        "#1c3249",
        "#11273b",
      ]),
    );
    for (let i = 0; i < 800; i++) {
      const d = Math.pow(rng(), 1.75),
        y = horizon + 2 + 380 * d,
        x = rng() * 630 - 56;
      box(
        x + sin(t * 1.28 + i) * (2 + d * 11),
        y,
        6 + rng() * (14 + 55 * d),
        0.44 + 1.6 * d,
        i % 2 ? "#1b36522a" : "#ffc69228",
      );
    }
    for (let i = 0; i < 250; i++) {
      const f = Math.pow(rng(), 1.7),
        ray = sin(i * 1.19 + t * 1.81),
        y = 542 + 222 * f + ray * 1.5;
      const x = sx + (rng() - 0.5) * (55 + 185 * f) + ray * 23;
      const w = (2 + rng() * 26) * (1.4 - 0.65 * f);
      box(
        x - w / 2,
        y,
        w,
        1 + f * 1.35,
        "rgba(255,224,148," + 0.78 * (1 - f) * (0.65 + 0.34 * ray) + ")",
      );
    }
    // Two shores and a single drifting sail.
    function shore(left, y, width, ink) {
      ctx.save();
      if (!left) {
        ctx.translate(540, 0);
        ctx.scale(-1, 1);
      }
      ctx.beginPath();
      ctx.moveTo(-1, y - 108);
      for (let x = 0; x <= width; x += 2)
        ctx.lineTo(x, y - (width - x) * 0.56 + sin(x * 0.09) * 4 + rng() * 3);
      ctx.lineTo(-1, y + 4);
      ctx.closePath();
      ctx.fillStyle = ink;
      ctx.fill();
      for (let i = 0; i < 80; i++) {
        const x = rng() * (width - 4),
          b = y - (width - x) * 0.56 + sin(x * 0.09) * 4;
        const h = (rng() * 35 + 7) * (1 - x / width + 0.15);
        ctx.beginPath();
        ctx.moveTo(x, b - h);
        ctx.lineTo(x - h * 0.15, b + 5);
        ctx.lineTo(x + h * 0.15, b + 5);
        ctx.fill();
      }
      ctx.restore();
    }
    shore(false, 586, 106, "#253047");
    shore(true, 627, 146, "#18283d");
    const boatX = 360 - 113 * a,
      boatY = 646 + sin(t * 2) * 1.2;
    ctx.save();
    ctx.translate(boatX, boatY);
    ctx.rotate(sin(t * 2.2) * 0.024);
    ctx.fillStyle = "#172634";
    ctx.beginPath();
    ctx.moveTo(-21, 0);
    ctx.lineTo(21, 0);
    ctx.lineTo(14, 6);
    ctx.lineTo(-13, 6);
    ctx.fill();
    box(-1, -51, 1.6, 52, "#182937");
    ctx.fillStyle = "#fff1c4";
    ctx.beginPath();
    ctx.moveTo(2, -48);
    ctx.lineTo(2, -4);
    ctx.lineTo(18, -4);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = "#ffe2a8";
    ctx.beginPath();
    ctx.moveTo(-3, -37);
    ctx.lineTo(-3, -4);
    ctx.lineTo(-21, -4);
    ctx.fill();
    for (let i = 0; i < 10; i++)
      box(-7 + sin(i + t * 3) * 4, 9 + i * 2.8, 19 - i, 1.7, "#16243860");
    ctx.restore();
    for (let i = 0; i < 6; i++) {
      const x = 27 + 37 * i + t * 23,
        y = 259 - 11 * i + sin(i * 3) * 23 + 7 * sin(t * 0.7 + i);
      const s = 3.4 + (i % 3) * 1.4,
        bend = sin(5 * t + i) * s * 0.6;
      ctx.beginPath();
      ctx.moveTo(x - s, y + bend);
      ctx.quadraticCurveTo(x - s * 0.34, y - 1, x, y + 2);
      ctx.quadraticCurveTo(x + s * 0.35, y - 1, x + s, y + bend);
      ctx.strokeStyle = "#382f46";
      ctx.lineWidth = 1.65;
      ctx.stroke();
    }
    // Lettering is clear of the player controls and the platform action rail.
    function type(label, y, size, spacing, color, font) {
      ctx.font = font + " " + size + "px Arial, sans-serif";
      const w = ctx.measureText(label).width + spacing * (label.length - 1);
      let x = (540 - w) / 2;
      for (const ch of label) {
        ctx.fillStyle = color;
        ctx.fillText(ch, x, y);
        x += ctx.measureText(ch).width + spacing;
      }
    }
    type(
      "M O T I O N    S T U D Y    /    0 1",
      97,
      11,
      1.2,
      "#ffecce",
      "bold",
    );
    type("AFTERGLOW", 158, 46, 4, "#fff5df", "bold");
    box(208, 785, 124, 1, "#ffdbb47c");
    circle(270, 785, 3.8, "#ffe1ac");
    type("THE LAST LIGHT", 825, 12, 4.1, "#ffe2bb", "bold");
  }
  function music() {
    const rate = 44100,
      count = rate * seconds;
    const buf = new ArrayBuffer(44 + count * 2),
      v = new DataView(buf);
    function word(offset, s) {
      for (let i = 0; i < s.length; i++)
        v.setUint8(offset + i, s.charCodeAt(i));
    }
    word(0, "RIFF");
    v.setUint32(4, buf.byteLength - 8, true);
    word(8, "WAVEfmt ");
    [16, 1, 1, rate, rate * 2, 2, 16].forEach((n, i) => {
      const pos = [16, 20, 22, 24, 28, 32, 34][i];
      if ([0, 3, 4].includes(i)) v.setUint32(pos, n, true);
      else v.setUint16(pos, n, true);
    });
    word(36, "data");
    v.setUint32(40, count * 2, true);
    const notes = [
      [38, 50, 57, 61, 66, 69],
      [35, 47, 54, 57, 62, 66],
      [31, 43, 50, 54, 59, 62],
      [33, 45, 52, 57, 61, 64],
    ];
    const wave = new Float32Array(count);
    const tone = (start, midi, gain, decay, attack) => {
      const freq = 440 * Math.pow(2, (midi - 69) / 12),
        from = Math.round(start * rate);
      for (let j = from; j < Math.min(count, from + rate * 4.4); j++) {
        const tt = (j - from) / rate,
          ph = tau * freq * tt;
        wave[j] +=
          gain *
          (1 - Math.exp(-tt / attack)) *
          Math.exp(-tt / decay) *
          (sin(ph) + 0.32 * sin(2 * ph + 0.25) + 0.1 * sin(3.002 * ph));
      }
    };
    notes.forEach((chord, n) => {
      chord.forEach((pitch, i) =>
        tone(n * 3 + i * 0.025, pitch, i === 0 ? 0.18 : 0.075, 1.45, 0.17),
      );
      [2, 4, 5, 3, 4, 5, 3, 2].forEach((index, i) =>
        tone(n * 3 + i * 0.375, chord[index] + 12, 0.17, 0.43, 0.012),
      );
    });
    for (let i = 0; i < count; i++) {
      const envelope = Math.min(1, i / 5000, (count - 1 - i) / 53000);
      v.setInt16(
        44 + 2 * i,
        Math.round(28500 * Math.tanh(1.38 * wave[i]) * envelope),
        true,
      );
    }
    return new File([buf], "Afterglow.wav", { type: "audio/wav" });
  }
  async function record(canvas, progress) {
    if (!window.MediaRecorder || !canvas.captureStream)
      throw new Error(
        "Sample recording needs Chrome or Edge. You can still use a local file.",
      );
    const stream = canvas.captureStream(30);
    const rec = new MediaRecorder(stream, {
      mimeType: "video/webm",
      videoBitsPerSecond: 5600000,
    });
    const chunks = [];
    const ready = new Promise((resolve, reject) => {
      rec.ondataavailable = (e) => chunks.push(e.data);
      rec.onstop = resolve;
      rec.onerror = () =>
        reject(new Error("Sample recording failed. Use a local file."));
    });
    try {
      rec.start();
      const start = performance.now();
      await new Promise((resolve) => {
        function tick() {
          const t = Math.min(seconds, (performance.now() - start) / 1000);
          paint(canvas, t);
          progress(t);
          if (t < seconds) requestAnimationFrame(tick);
          else resolve();
        }
        tick();
      });
      rec.stop();
      await ready;
      return new File(chunks, "Afterglow.webm", { type: "video/webm" });
    } finally {
      stream.getTracks().forEach((track) => track.stop());
    }
  }
  return { paint, music, record };
})();
