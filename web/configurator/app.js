// Configurator for photobox.toml: a form built from schema.json (written from config.py by
// tools/build_configurator.py), previews of the collage and the start screen, loading and
// downloading the file. Everything stays in the browser; nothing is uploaded.

import { decode, defaults, formatValue, invalid, load, render } from "./settings.js";
import { compose, Fonts, loadRaster, loadSvg, renderMotif } from "./preview.js";

// How values are shown (the rules come from the schema)
const FILE_VALUES = ["collage.background", "collage.motif"];  // file on the stick or theme artwork
const ADVANCED_SECTIONS = ["camera"];  // folded away: values of gphoto2, for experts
const IMAGE_TYPES = ".jpg,.jpeg,.png,.svg";

const schema = await (await fetch("schema.json")).json();
const rules = schema.config;
const ART = schema.artwork;
const fonts = new Fonts(schema.fonts, ART.default_font);

let values = defaults(rules);
const stickFiles = {};  // "collage.background" -> File picked for the preview
const controls = {};  // "section.key" -> { set(value) } to show a value in the form
const $ = (id) => document.getElementById(id);

// ---- form -----------------------------------------------------------------------------------

function buildForm() {
  const form = $("form");
  for (const section of rules.sections) {
    const box = document.createElement(ADVANCED_SECTIONS.includes(section.name) ? "details" : "section");
    box.className = "card";
    const title = document.createElement(box.localName === "details" ? "summary" : "h2");
    title.textContent = section.description;
    box.append(title);
    for (const rule of section.values) box.append(row(section.name, rule));
    form.append(box);
  }
}

function row(sectionName, rule) {
  const id = `${sectionName}.${rule.key}`;
  const div = document.createElement("div");
  div.className = "row";
  const label = document.createElement("label");
  label.htmlFor = id;
  label.textContent = rule.description;
  const hint = document.createElement("div");
  hint.className = "hint";
  const error = document.createElement("div");
  error.className = "error";
  error.setAttribute("role", "alert");
  const commit = (value) => {
    const problem = invalid(rule, value);
    error.textContent = problem ? `Wert ${problem}.` : "";
    div.classList.toggle("invalid", !!problem);
    if (problem) return;
    values[sectionName][rule.key] = value;
    update();
  };
  let control;
  if (FILE_VALUES.includes(id)) control = fileControl(id, rule, commit);
  else if (rule.choices) control = choiceControl(id, rule, commit);
  else if (rule.type === "bool") control = boolControl(id, commit);
  else if (rule.type === "int" || rule.type === "float") control = numberControl(id, rule, commit);
  else control = textControl(id, rule, commit);
  controls[id] = { set: (v) => { error.textContent = ""; div.classList.remove("invalid"); control.set(v); } };
  if (rule.type === "bool") {
    div.classList.add("check");
    label.prepend(control.element);
    div.append(label);
  } else {
    div.append(label, control.element);
  }
  hint.textContent = hintFor(id, rule);
  div.append(hint, error);
  return div;
}

function hintFor(id, rule) {
  const standard = rule.type === "str" && rule.default === "" ? "leer" : formatValue(rule.default, rule.type);
  const parts = [];
  if (id === "collage.motif_text") parts.push(`${ART.line_break} beginnt eine neue Zeile`);
  if (!FILE_VALUES.includes(id) && rule.type !== "bool") parts.push(`Standard: ${standard}`);
  if (rule.type === "bool") parts.push(`Standard: ${rule.default ? "an" : "aus"}`);
  return parts.join(" · ");
}

function choiceControl(id, rule, commit) {
  const select = document.createElement("select");
  select.id = id;
  for (const choice of rule.choices) select.add(new Option(choice, choice));
  select.addEventListener("change", () => commit(select.value));
  return { element: select, set: (v) => (select.value = v) };
}

function boolControl(id, commit) {
  const box = document.createElement("input");
  box.type = "checkbox";
  box.id = id;
  box.addEventListener("change", () => commit(box.checked));
  return { element: box, set: (v) => (box.checked = v) };
}

function numberControl(id, rule, commit) {
  const wrap = document.createElement("div");
  wrap.className = "number";
  const input = document.createElement("input");
  input.type = "number";
  input.id = id;
  input.step = rule.type === "int" ? "1" : "0.01";
  if ("min" in rule) Object.assign(input, { min: rule.min, max: rule.max });
  wrap.append(input);
  let slider = null;
  if (rule.type === "float" && "min" in rule) {
    slider = document.createElement("input");
    slider.type = "range";
    Object.assign(slider, { min: rule.min, max: rule.max, step: "0.01" });
    slider.setAttribute("aria-label", rule.description);
    slider.addEventListener("input", () => {
      input.value = slider.value;
      commit(Number(slider.value));
    });
    wrap.prepend(slider);
  }
  input.addEventListener("input", () => {
    const text = input.value.trim();
    const value = text === "" ? NaN : Number(text);
    if (slider && !Number.isNaN(value)) slider.value = value;
    commit(Number.isNaN(value) ? text : value);  // a text gets "falscher Typ"
  });
  return {
    element: wrap,
    set: (v) => {
      input.value = v;
      if (slider) slider.value = v;
    },
  };
}

function textControl(id, rule, commit) {
  const input = document.createElement("input");
  input.type = "text";
  input.id = id;
  input.addEventListener("input", () => commit(input.value));
  return { element: input, set: (v) => (input.value = v) };
}

// Background and motif: none, the style's artwork, or a file on the stick (its name in the
// file; the file itself is only read for the preview)
function fileControl(id, rule, commit) {
  const wrap = document.createElement("div");
  wrap.className = "file";
  const select = document.createElement("select");
  select.id = id;
  select.add(new Option("Keins", ""));
  select.add(new Option("Bild des Stils", schema.config.theme_artwork));
  select.add(new Option("Eigenes Bild vom Stick", "file"));
  const own = document.createElement("div");
  own.className = "own";
  const name = document.createElement("input");
  name.type = "text";
  name.placeholder = "Dateiname auf dem Stick, z. B. bild.jpg";
  name.setAttribute("aria-label", "Dateiname auf dem Stick");
  const pickLabel = document.createElement("label");
  pickLabel.className = "button small";
  pickLabel.textContent = "Bild wählen …";
  const pick = document.createElement("input");
  pick.type = "file";
  pick.accept = IMAGE_TYPES;
  pick.hidden = true;
  pickLabel.append(pick);
  own.append(name, pickLabel);
  wrap.append(select, own);

  const show = (v) => {
    const kind = v === "" ? "" : v === schema.config.theme_artwork ? v : "file";
    select.value = kind;
    own.hidden = kind !== "file";
    if (kind === "file") name.value = v;
  };
  select.addEventListener("change", () => {
    own.hidden = select.value !== "file";
    if (select.value === "file") {
      if (name.value.trim()) commit(name.value.trim());
      else name.focus();
    } else {
      commit(select.value);
    }
  });
  name.addEventListener("input", () => {
    if (stickFiles[id] && stickFiles[id].name !== name.value.trim()) delete stickFiles[id];
    commit(name.value.trim());
  });
  pick.addEventListener("change", () => {
    const file = pick.files[0];
    if (!file) return;
    stickFiles[id] = file;
    name.value = file.name;
    commit(file.name);
  });
  return { element: wrap, set: show };
}

function showAll() {
  for (const section of rules.sections) {
    for (const rule of section.values) controls[`${section.name}.${rule.key}`].set(values[section.name][rule.key]);
  }
}

// ---- loading and saving ---------------------------------------------------------------------

async function loadFile(event) {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  const decoded = decode(new Uint8Array(await file.arrayBuffer()));
  const result = load(decoded.text, rules);
  values = result.values;
  for (const key of Object.keys(stickFiles)) delete stickFiles[key];
  showAll();
  showNotes([...decoded.notes, ...result.notes], file.name);
  update();
}

function showNotes(notes, name) {
  const box = $("notes");
  box.replaceChildren();
  box.hidden = name === undefined;
  if (box.hidden) return;
  const head = document.createElement("p");
  head.textContent = notes.length
    ? `${name} geladen. Das würde die Box korrigieren (beim Herunterladen schon erledigt):`
    : `${name} geladen, alle Werte in Ordnung.`;
  box.append(head);
  if (notes.length) {
    const list = document.createElement("ul");
    for (const note of notes) {
      const li = document.createElement("li");
      li.textContent = note;
      list.append(li);
    }
    box.append(list);
  }
  box.classList.toggle("warn", notes.length > 0);
}

function download() {
  const blob = new Blob([render(values, rules)], { type: "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = rules.filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}

// ---- preview --------------------------------------------------------------------------------

const artCache = new Map();  // URL or File -> Promise of the loaded drawing
let generation = 0;

function art(source) {
  if (!artCache.has(source)) {
    let promise;
    if (typeof source === "string") {
      promise = fetch(source).then((r) => r.text()).then((t) => loadSvg(t, ART.text_id));
    } else if (/\.svg$/i.test(source.name)) {
      promise = source.text().then((t) => loadSvg(t, ART.text_id));
    } else {
      promise = loadRaster(source);
    }
    artCache.set(source, promise);
  }
  return artCache.get(source);
}

// The drawing for background or motif, or null with a hint why it is missing
async function artFor(id, kind, hints) {
  const [section, key] = id.split(".");
  const value = values[section][key];
  if (!value) return null;
  if (value === schema.config.theme_artwork) {
    const url = schema.styles[values.ui.style]?.[kind];
    return url ? art(url) : null;
  }
  const file = stickFiles[id];
  if (!file) {
    hints.push(`${kind === "motif" ? "Motiv" : "Hintergrund"} „${value}“: für die Vorschau mit „Bild wählen …“ öffnen.`);
    return null;
  }
  try {
    return await art(file);
  } catch (err) {
    hints.push(`${file.name}: ${err.message}. Die Box würde das Bild weglassen.`);
    return null;
  }
}

async function update() {
  const mine = ++generation;
  const hints = [];
  const c = values.collage;
  const [background, motifArt] = await Promise.all([
    artFor("collage.background", "background", hints),
    artFor("collage.motif", "motif", hints),
  ]);
  const opts = { printSize: schema.collage.print_size, fonts, defaultFont: ART.default_font,
    defaultColor: ART.default_color, lineBreak: ART.line_break, lineSpacing: ART.line_spacing };
  const motif = motifArt ? await renderMotif(motifArt, c.motif_text, opts) : null;
  if (mine !== generation) return;  // a newer change is on its way

  // with a motif entered the box takes one photo less (if the file is on the stick)
  const maxPhotos = schema.collage.max_tiles - (c.motif ? 1 : 0);
  const photos = Math.min(values.flow.shots, maxPhotos);
  if (c.motif && values.flow.shots > maxPhotos) {
    hints.push(`Mit Motiv macht die Box ${maxPhotos} Fotos statt ${values.flow.shots}.`);
  }
  if (c.motif && c.motif_text && motifArt && !motifArt.field) {
    hints.push("Dieses Motiv hat kein Textfeld: der Motivtext wird nicht gezeigt.");
  }
  // a motif whose picture is not at hand still takes its tile, as on the box
  const motifTile = motif || (c.motif ? `Motiv: ${c.motif}` : null);
  compose($("collage"), { background, motif: motifTile, position: c.motif_position, photos }, schema.collage);

  const textInput = $("collage.motif_text");
  textInput.placeholder = motifArt?.field?.default ? `Text des Motivs: ${motifArt.field.default}` : "";

  const style = schema.styles[values.ui.style] || {};
  const screen = values.ui.dark_ready ? style.screen_dark : style.screen;
  $("screen-box").hidden = !screen;
  if (screen) $("screen").src = screen;

  const list = $("hints");
  list.replaceChildren(...hints.map((h) => Object.assign(document.createElement("li"), { textContent: h })));
}

// ---- start ----------------------------------------------------------------------------------

document.title = `Photobox: Einstellungen (${rules.filename})`;
$("version").textContent = `für Photobox ${schema.version}`;
document.querySelectorAll(".filename").forEach((el) => (el.textContent = rules.filename));
buildForm();
showAll();
$("load").addEventListener("change", loadFile);
$("download").addEventListener("click", download);
$("reset").addEventListener("click", () => {
  if (!confirm("Alle Einstellungen auf die Standardwerte zurücksetzen?")) return;
  values = defaults(rules);
  showAll();
  showNotes([]);
  update();
});
update();
