// Reading, checking and writing photobox.toml in the browser, by the same rules as the box
// (src/photobox/core/config.py: load_config, render_config). The rules themselves (values,
// defaults, ranges, choices, descriptions) come from the schema that the build writes from
// config.py; nothing of them is repeated here.
//
// One difference is left: TOML distinguishes 2 and 2.0, JavaScript does not. The box refuses
// a float where an integer is expected ("shots = 2.0"); here it is taken as 2.

import { parse } from "./vendor/smol-toml/parse.js";

const TYPES = {
  str: (v) => typeof v === "string",
  bool: (v) => typeof v === "boolean",
  int: (v) => typeof v === "number" && Number.isInteger(v),
  float: (v) => typeof v === "number",
};

/** The defaults as { section: { key: value } }. */
export function defaults(schema) {
  const values = {};
  for (const section of schema.sections) {
    values[section.name] = {};
    for (const v of section.values) values[section.name][v.key] = v.default;
  }
  return values;
}

/** Decode the bytes of a file like the box: UTF-8 (with or without BOM), else Windows-1252. */
export function decode(bytes) {
  try {
    return { text: new TextDecoder("utf-8", { fatal: true }).decode(bytes), notes: [] };
  } catch {
    return {
      text: new TextDecoder("windows-1252").decode(bytes),
      notes: ["Datei war nicht in UTF-8 gespeichert, wird in UTF-8 geschrieben"],
    };
  }
}

/** Parse and check a file's text. Returns { values, notes }: the values the box would use and,
 * in German, what it would correct. A syntax error leaves every value at its default. */
export function load(text, schema) {
  let data;
  try {
    data = parse(text);
  } catch (err) {
    const where = err.line ? ` (Zeile ${err.line}, Spalte ${err.column})` : "";
    return {
      values: defaults(schema),
      notes: [`Datei nicht lesbar${where}, alle Werte auf Standard gesetzt`],
      error: true,
    };
  }
  return check(data, schema);
}

/** Apply parsed TOML data to the defaults, keeping only valid values. */
export function check(data, schema) {
  const values = defaults(schema);
  const notes = [];
  const sections = Object.fromEntries(schema.sections.map((s) => [s.name, s]));
  for (const [name, sectionData] of Object.entries(data)) {
    const section = sections[name];
    if (!section) {
      notes.push(`Unbekannter Abschnitt [${name}] entfernt`);
      continue;
    }
    if (!isTable(sectionData)) {
      notes.push(`${name} ist kein Abschnitt, entfernt`);
      continue;
    }
    const known = Object.fromEntries(section.values.map((v) => [v.key, v]));
    for (const [key, value] of Object.entries(sectionData)) {
      const rule = known[key];
      if (!rule) {
        notes.push(`Unbekannter Wert ${key} in [${name}] entfernt`);
        continue;
      }
      const problem = invalid(rule, value);
      if (problem) {
        notes.push(`${key} = ${shown(value)} ${problem}, Standard ${formatValue(rule.default, rule.type)}`);
        continue;
      }
      values[name][key] = value;
    }
  }
  return { values, notes };
}

/** Why `value` is not allowed for `rule` (German), or "" if it is. */
export function invalid(rule, value) {
  if (!TYPES[rule.type](value)) return "hat den falschen Typ";
  if ("min" in rule && !(rule.min <= value && value <= rule.max)) {
    return `liegt nicht zwischen ${formatValue(rule.min, rule.type)} und ${formatValue(rule.max, rule.type)}`;
  }
  if (rule.choices && !rule.choices.includes(value)) return "ist unbekannt";
  return "";
}

function isTable(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value) && !(value instanceof Date);
}

function shown(value) {
  if (typeof value === "string" || typeof value === "boolean") return formatValue(value);
  if (typeof value === "number") return String(value);
  if (value instanceof Date) return value.toISOString();
  return JSON.stringify(value);
}

/** A value as TOML, written like the box writes it (Python repr for numbers). */
export function formatValue(value, type) {
  if (typeof value === "boolean") return value ? "true" : "false";
  if (typeof value === "string") return '"' + value.replaceAll("\\", "\\\\").replaceAll('"', '\\"') + '"';
  if (type === "float") return pythonFloat(value);
  return String(value);
}

// Python's repr of a float: shortest round trip like JavaScript, but always with a decimal
// point or exponent, an exponent from 1e16 or below 1e-4, and at least two exponent digits.
function pythonFloat(x) {
  if (!Number.isFinite(x)) return Number.isNaN(x) ? "nan" : x > 0 ? "inf" : "-inf";
  const abs = Math.abs(x);
  if (abs !== 0 && (abs < 1e-4 || abs >= 1e16)) {
    const [mantissa, exponent] = x.toExponential().split("e");
    const sign = exponent[0] === "-" ? "-" : "+";
    return `${mantissa}e${sign}${exponent.replace(/^[-+]/, "").padStart(2, "0")}`;
  }
  const text = String(x);
  return text.includes(".") ? text : `${text}.0`;
}

/** The description of a value with its file note and allowed values, as written into the file. */
function fileComment(rule) {
  const text = rule.description + (rule.file_note || "");
  if (rule.choices) return `${text}: ` + rule.choices.map((c) => formatValue(c)).join(", ");
  if (rule.type === "bool") return `${text}: true oder false`;
  return text;
}

/** The complete file, the same as the box writes it as template. */
export function render(values, schema) {
  const lines = [schema.header];
  for (const section of schema.sections) {
    lines.push(`# ${section.description}${section.file_note || ""}`.trimEnd());
    lines.push(`[${section.name}]`);
    for (const rule of section.values) {
      const comment = fileComment(rule);
      if (comment) lines.push(`# ${comment}`);
      lines.push(`${rule.key} = ${formatValue(values[section.name][rule.key], rule.type)}`);
    }
    lines.push("");
  }
  return lines.join("\n");
}
