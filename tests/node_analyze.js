// Helper for test_skilllab.py: runs the browser analyzer on files and prints JSON.
const fs = require("fs"), path = require("path");
const { createAnalyzer } = require(path.join(__dirname, "..", "docs", "app.js"));
const a = createAnalyzer(JSON.parse(fs.readFileSync(path.join(__dirname, "..", "rules.json"), "utf8")));
const out = {};
for (const f of process.argv.slice(2)) {
  const r = a.analyze(fs.readFileSync(f, "utf8"), null);
  out[f] = { measurements: r.measurements, findings: r.findings, fields: JSON.parse(JSON.stringify(r.fields)), refs: r.refs };
}
process.stdout.write(JSON.stringify(out));
