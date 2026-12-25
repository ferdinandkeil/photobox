// Test helper for tests/test_configurator.py: reads { schema, files: [base64, ...] } as JSON
// from stdin and prints, per file, what the page makes of it: { values, notes, rendered }.
// "rendered" is the file the page would download.
import { decode, load, render } from "../settings.js";

let input = "";
for await (const chunk of process.stdin) input += chunk;
const { schema, files } = JSON.parse(input);
const results = files.map((b64) => {
  const decoded = decode(Buffer.from(b64, "base64"));
  const { values, notes } = load(decoded.text, schema);
  return { values, notes: [...decoded.notes, ...notes], rendered: render(values, schema) };
});
process.stdout.write(JSON.stringify(results));
