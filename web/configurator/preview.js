// Collage preview at print size: the same geometry as compose() and the same motif text as
// draw_text() on the box (src/photobox/core/collage.py, artwork.py). The browser draws the
// SVG files itself and sets the text with the same font files; font metrics may differ from
// Pillow by a pixel or so.

/** Fonts of the user interface (fonts/), loaded when first used. */
export class Fonts {
  constructor(files, fallback) {
    this.files = new Set(files);
    this.fallback = fallback;
    this.loaded = new Map();
  }

  /** CSS family name of a font file; unknown files fall back like on the box. */
  async family(file) {
    const name = this.files.has(file) ? file : this.fallback;
    if (!this.loaded.has(name)) {
      const family = "pb-" + name.replace(/\.[^.]+$/, "");
      const face = new FontFace(family, `url("fonts/${encodeURI(name)}")`);
      this.loaded.set(name, face.load().then((f) => (document.fonts.add(f), family)));
    }
    return this.loaded.get(name);
  }
}

/** An SVG drawing: its natural size, the image to draw and its text field (or null). */
export async function loadSvg(text, textId) {
  const doc = new DOMParser().parseFromString(text, "image/svg+xml");
  const root = doc.documentElement;
  if (doc.querySelector("parsererror") || root.localName !== "svg") throw new Error("keine gültige SVG-Datei");
  // measure in the page: natural size like librsvg (width/height, else the viewBox) and the
  // text field's box in natural pixels
  const host = document.createElement("div");
  host.style.cssText = "position:absolute;left:-100000px;top:0;visibility:hidden";
  const svg = document.importNode(root, true);
  host.append(svg);
  document.body.append(host);
  try {
    let width, height;
    const w = root.getAttribute("width"), h = root.getAttribute("height");
    if (w && h && !w.trim().endsWith("%") && !h.trim().endsWith("%")) {
      width = svg.width.baseVal.value;
      height = svg.height.baseVal.value;
    } else {
      const vb = svg.viewBox.baseVal;
      if (!vb || vb.width <= 0 || vb.height <= 0) throw new Error("SVG ohne Größe und viewBox");
      width = vb.width;
      height = vb.height;
    }
    if (!(width > 0 && height > 0)) throw new Error("SVG ohne Größe");
    svg.setAttribute("width", width);
    svg.setAttribute("height", height);
    let field = null;
    const el = svg.querySelector(`[id="${CSS.escape(textId)}"]`);
    if (el && typeof el.getBBox === "function") {
      const box = el.getBBox();
      const m = el.getCTM();
      const points = [[box.x, box.y], [box.x + box.width, box.y], [box.x, box.y + box.height],
        [box.x + box.width, box.y + box.height]].map(([x, y]) => new DOMPoint(x, y).matrixTransform(m));
      const xs = points.map((p) => p.x), ys = points.map((p) => p.y);
      const x = Math.min(...xs), y = Math.min(...ys);
      const fw = Math.max(...xs) - x, fh = Math.max(...ys) - y;
      if (fw > 0 && fh > 0) {
        field = { x, y, width: fw, height: fh, font: el.getAttribute("data-font") || "",
          color: el.getAttribute("data-color") || "", default: el.getAttribute("data-text") || "" };
      }
    }
    // the image: the drawing with its natural size set (some browsers need one to draw it)
    const source = new XMLSerializer().serializeToString(svg);
    const image = await loadImage(new Blob([source], { type: "image/svg+xml" }));
    return { kind: "svg", image, width, height, field };
  } finally {
    host.remove();
  }
}

/** A JPG or PNG file. */
export async function loadRaster(blob) {
  const image = await loadImage(blob);
  return { kind: "raster", image, width: image.naturalWidth, height: image.naturalHeight, field: null };
}

// The object URL stays valid: the image is cached and drawn again with every change.
async function loadImage(blob) {
  const image = new Image();
  image.src = URL.createObjectURL(blob);
  try {
    await image.decode();
  } catch {
    throw new Error("Bild nicht lesbar");
  }
  return image;
}

/** The motif as canvas: SVG at the largest size within the print, with its text. */
export async function renderMotif(art, text, opts) {
  const [W, H] = opts.printSize;
  if (art.kind !== "svg") {
    const scale = Math.min(1, W / art.width, H / art.height);  // never needed larger
    const canvas = canvasOf(Math.round(art.width * scale), Math.round(art.height * scale));
    canvas.getContext("2d").drawImage(art.image, 0, 0, canvas.width, canvas.height);
    return canvas;
  }
  const aspect = art.width / art.height;
  const width = Math.min(W, Math.round(H * aspect));
  const canvas = canvasOf(width, Math.max(1, Math.round(width / aspect)));
  const ctx = canvas.getContext("2d");
  ctx.drawImage(art.image, 0, 0, canvas.width, canvas.height);
  if (art.field) {
    const sx = canvas.width / art.width, sy = canvas.height / art.height;
    const f = art.field;
    const family = await opts.fonts.family(f.font || opts.defaultFont);
    drawText(ctx, { x: f.x * sx, y: f.y * sy, width: f.width * sx, height: f.height * sy },
      text || f.default, family, f.color || opts.defaultColor, opts);
  }
  return canvas;
}

/** Set `text` (lines separated by the line break) centred into the box, as large as fits. */
export function drawText(ctx, box, text, family, color, opts) {
  const lines = text.split(opts.lineBreak).map((l) => l.trim()).filter(Boolean);
  if (!lines.length) return;
  const measure = (size) => {
    ctx.font = `${size}px "${family}"`;
    const widths = lines.map((l) => ctx.measureText(l).width);
    // ascent + descent of the font: the same height for every line, whatever its letters
    const m = ctx.measureText(lines[0]);
    const ascent = Math.ceil(m.fontBoundingBoxAscent), descent = Math.ceil(m.fontBoundingBoxDescent);
    return { widths, lineH: ascent + descent, ascent };
  };
  const total = (size, lineH) => lineH + (lines.length - 1) * size * opts.lineSpacing;
  const fits = (size) => {
    const { widths, lineH } = measure(size);
    return Math.max(...widths) <= box.width && total(size, lineH) <= box.height;
  };
  let low = 4, high = Math.max(4, Math.floor(box.height));
  while (low < high) {  // largest size that fits
    const mid = Math.floor((low + high + 1) / 2);
    if (fits(mid)) low = mid; else high = mid - 1;
  }
  const { widths, lineH, ascent } = measure(low);
  const top = box.y + (box.height - total(low, lineH)) / 2;
  ctx.fillStyle = color;
  ctx.textAlign = "left";
  ctx.textBaseline = "alphabetic";
  lines.forEach((line, i) => {
    ctx.fillText(line, box.x + (box.width - widths[i]) / 2, top + ascent + i * low * opts.lineSpacing);
  });
}

/** The collage: background, photo placeholders and the motif in its tile. `motif` is a canvas,
 * or a string to mark its tile when the picture itself is not at hand. */
export function compose(canvas, { background, motif, position, photos }, geometry) {
  const [width, height] = geometry.print_size;
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, width, height);
  if (background) {
    // cover the print, centred (ImageOps.fit); transparent parts stay white
    const scale = Math.max(width / background.width, height / background.height);
    const w = background.width * scale, h = background.height * scale;
    ctx.drawImage(background.image, (width - w) / 2, (height - h) / 2, w, h);
  }
  const tiles = photos + (motif ? 1 : 0);
  const [cols, rows] = tiles === 1 ? [1, 1] : tiles > 2 ? [2, 2] : [2, 1];
  const mx = geometry.margin_x, my = geometry.margin_y, gap = geometry.gap;
  const cellW = Math.floor((width - 2 * mx - (cols - 1) * gap) / cols);
  const cellH = Math.floor((height - 2 * my - (rows - 1) * gap) / rows);
  const cell = (i) => [mx + (i % cols) * (cellW + gap), my + Math.floor(i / cols) * (cellH + gap)];
  const cells = [...Array(tiles).keys()];
  if (motif) {
    const [index] = cells.splice(Math.min(position, tiles) - 1, 1);
    const [x, y] = cell(index);
    if (typeof motif === "string") {
      motifPlaceholder(ctx, x, y, cellW, cellH, motif);
    } else {
      const [w, h] = contain(motif.width, motif.height, cellW, cellH);
      ctx.drawImage(motif, x + Math.floor((cellW - w) / 2), y + Math.floor((cellH - h) / 2), w, h);
    }
  }
  cells.forEach((index, n) => placeholder(ctx, ...cell(index), cellW, cellH, n + 1));
}

// ImageOps.contain: the largest size with the same proportions that fits
function contain(w, h, maxW, maxH) {
  if (w / h > maxW / maxH) return [maxW, Math.max(1, Math.round((h / w) * maxW))];
  return [Math.max(1, Math.round((w / h) * maxH)), maxH];
}

function placeholder(ctx, x, y, w, h, n) {
  const g = ctx.createLinearGradient(x, y, x, y + h);
  g.addColorStop(0, "#c9d3df");
  g.addColorStop(1, "#9aa8b9");
  ctx.fillStyle = g;
  ctx.fillRect(x, y, w, h);
  // a simple person, so the tile reads as a photo
  ctx.fillStyle = "rgba(255,255,255,0.55)";
  const cx = x + w / 2, s = h / 5;
  ctx.beginPath();
  ctx.arc(cx, y + h * 0.42, s * 0.75, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(cx, y + h, s * 1.6, s * 1.9, 0, Math.PI, 0);
  ctx.fill();
  ctx.fillStyle = "rgba(29,36,51,0.6)";
  ctx.font = `600 ${Math.round(h / 12)}px "pb-ui", sans-serif`;
  ctx.textAlign = "left";
  ctx.textBaseline = "top";
  ctx.fillText(`Foto ${n}`, x + h / 20, y + h / 20);
}

function motifPlaceholder(ctx, x, y, w, h, label) {
  ctx.fillStyle = "rgba(255,255,255,0.7)";
  ctx.fillRect(x, y, w, h);
  ctx.setLineDash([24, 16]);
  ctx.lineWidth = 6;
  ctx.strokeStyle = "#5b6472";
  ctx.strokeRect(x + 3, y + 3, w - 6, h - 6);
  ctx.setLineDash([]);
  ctx.fillStyle = "#5b6472";
  ctx.font = `600 ${Math.round(h / 10)}px "pb-ui", sans-serif`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(label, x + w / 2, y + h / 2, w * 0.9);
}

function canvasOf(w, h) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  return c;
}
