#!/usr/bin/env node
// LaTeX formulas -> src/math.rs (glyph outlines as plain SVG paths, so no fonts are needed in fframes).
//
//   node tex2rs.cjs <formulas.tex> <out math.rs>
//
// formulas.tex, one per line:   adam_m: m_t = \beta_1 m_{t-1} + (1-\beta_1)\, g_t
// Every name becomes `pub const ADAM_M: Formula` in math.rs; draw it with kit.rs `math(..)`.
//
// Tagging parts (for colours and for underlining / circling a part on its word):
//   \class{lr}{\alpha_t}      -> glyphs tagged "lr" (kit: tint list, math_part(..) box)
//   \color{#5aa9ff}{x}        -> fixed colour baked in (prefer \class + kit colours)
// Units: 1.0 = one em; baseline at y = 0, y grows downward (SVG). kit scales by the font size in px.
//
// Needs MathJax 3 (mathjax-full@3.2.2): run `npm install` once in this script's folder (package.json is
// there). It is looked up in $TEX2SVG_DIR, then this script's folder, then the current folder.
const path = require("path");
const fs = require("fs");
const { createRequire } = require("module");
const where = [process.env.TEX2SVG_DIR, __dirname, process.cwd()].filter(Boolean);
const req = (() => {
  for (const dir of where) {
    const r = createRequire(path.join(dir, "package.json"));
    try { r.resolve("mathjax-full/js/mathjax.js"); return r; } catch (_) {}
  }
  console.error(`tex2rs: MathJax not found in ${where.join(", ")}.\nRun once:  npm install --prefix "${__dirname}"`);
  process.exit(2);
})();
const { mathjax } = req("mathjax-full/js/mathjax.js");
const { TeX } = req("mathjax-full/js/input/tex.js");
req("mathjax-full/js/input/tex/AllPackages.js");
const { SVG } = req("mathjax-full/js/output/svg.js");
const { liteAdaptor } = req("mathjax-full/js/adaptors/liteAdaptor.js");
const { RegisterHTMLHandler } = req("mathjax-full/js/handlers/html.js");

const [, , inFile, outFile] = process.argv;
if (!inFile || !outFile) {
  console.error("usage: node tex2rs.cjs formulas.tex src/math.rs");
  process.exit(2);
}
// One formula per line: `name: TeX` (no escaping needed). Blank lines and # comments are skipped.
const formulas = {};
for (const [i, line] of fs.readFileSync(inFile, "utf8").split(/\r?\n/).entries()) {
  if (!line.trim() || line.trim().startsWith("#")) continue;
  const k = line.match(/^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.+)$/);
  if (!k) { console.error(`${inFile}:${i + 1}: expected "name: TeX"`); process.exit(2); }
  if (formulas[k[1]]) { console.error(`${inFile}:${i + 1}: duplicate name ${k[1]}`); process.exit(2); }
  formulas[k[1]] = k[2].trim();
}

const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const doc = mathjax.document("", {
  InputJax: new TeX({ packages: ["base", "ams", "newcommand", "color", "html", "boldsymbol"] }),
  OutputJax: new SVG({ fontCache: "none" }),
});

// 2D affine [a b c d e f] like SVG matrix().
const mul = (m, n) => [
  m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1],
  m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3],
  m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5],
];
function parseTransform(s) {
  let m = [1, 0, 0, 1, 0, 0];
  if (!s) return m;
  const re = /(\w+)\(([^)]*)\)/g;
  let k;
  while ((k = re.exec(s))) {
    const a = k[2].split(/[\s,]+/).filter(Boolean).map(Number);
    let n;
    if (k[1] === "translate") n = [1, 0, 0, 1, a[0], a[1] || 0];
    else if (k[1] === "scale") n = [a[0], 0, 0, a.length > 1 ? a[1] : a[0], 0, 0];
    else if (k[1] === "matrix") n = a;
    else throw new Error("transform " + k[1]);
    m = mul(m, n);
  }
  return m;
}
const apply = (m, x, y) => [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]];

// Rough box of a MathJax path (absolute M/L/Q/C/H/V/Z commands).
function pathBox(d) {
  const toks = d.match(/[A-Za-z]|-?\d*\.?\d+(?:e-?\d+)?/g) || [];
  let cmd = "M", xs = [], ys = [], nums = [], lastX = 0, lastY = 0;
  const flush = () => {
    if (cmd === "H") nums.forEach((v) => { xs.push(v); ys.push(lastY); lastX = v; });
    else if (cmd === "V") nums.forEach((v) => { ys.push(v); xs.push(lastX); lastY = v; });
    else for (let i = 0; i + 1 < nums.length; i += 2) { xs.push(nums[i]); ys.push(nums[i + 1]); lastX = nums[i]; lastY = nums[i + 1]; }
    nums = [];
  };
  for (const t of toks) {
    if (/[A-Za-z]/.test(t)) {
      flush();
      if (t !== t.toUpperCase() && t !== "z") throw new Error("relative path command " + t);
      cmd = t.toUpperCase();
    } else nums.push(Number(t));
  }
  flush();
  if (!xs.length) return null;
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}

const dTable = [];
const dIndex = new Map();
const dId = (d) => {
  if (!dIndex.has(d)) { dIndex.set(d, dTable.length); dTable.push(d); }
  return dIndex.get(d);
};
const f4 = (v) => {
  const s = (Math.round(v * 10000) / 10000).toString();
  return s.includes(".") || s.includes("e") ? s : s + ".0";
};

function convert(name, tex) {
  const node = doc.convert(tex, { display: true });
  const svg = adaptor.firstChild(node); // <svg>
  const glyphs = [];
  const walk = (el, m, color, tag) => {
    const kind = adaptor.kind(el);
    if (kind === "#text" || kind === "#comment") return;
    if (kind === "defs" || kind === "title") return;
    const mm = mul(m, parseTransform(adaptor.getAttribute(el, "transform")));
    const fill = adaptor.getAttribute(el, "fill");
    if (fill && fill !== "currentColor" && fill !== "none") color = fill;
    const cls = (adaptor.getAttribute(el, "class") || "").trim(); // MathJax writes class=" lr"
    if (cls && !/^mjx-/.test(cls)) tag = cls.split(/\s+/)[0];
    if (kind === "path") {
      const d = adaptor.getAttribute(el, "d");
      if (d && d.trim()) {
        const b = pathBox(d);
        if (b) glyphs.push({ d: dId(d), m: mm, color, tag, box: b });
      }
    } else if (kind === "rect") {
      const x = +adaptor.getAttribute(el, "x") || 0, y = +adaptor.getAttribute(el, "y") || 0;
      const w = +adaptor.getAttribute(el, "width"), h = +adaptor.getAttribute(el, "height");
      if (w > 0 && h > 0) {
        const d = `M${x} ${y}H${x + w}V${y + h}H${x}Z`;
        glyphs.push({ d: dId(d), m: mm, color, tag, box: [x, y, x + w, y + h] });
      }
    } else if (kind === "use" || kind === "text" || kind === "image" || kind === "foreignObject") {
      throw new Error(`unsupported <${kind}> in MathJax output (\\text with a character the TeX fonts lack?)`);
    }
    for (const c of adaptor.childNodes(el)) walk(c, mm, color, tag);
  };
  // The SVG is in 1/1000 em with the baseline at y = 0 (MathJax flips y itself with scale(1,-1)).
  for (const c of adaptor.childNodes(svg)) walk(c, [0.001, 0, 0, 0.001, 0, 0], null, "");
  if (!glyphs.length) throw new Error("empty formula");
  let X0 = Infinity, X1 = -Infinity, Y0 = Infinity, Y1 = -Infinity;
  for (const g of glyphs) {
    const [a, b, c, d] = g.box;
    const pts = [apply(g.m, a, b), apply(g.m, c, d), apply(g.m, a, d), apply(g.m, c, b)];
    g.cb = [Math.min(...pts.map((p) => p[0])), Math.min(...pts.map((p) => p[1])), Math.max(...pts.map((p) => p[0])), Math.max(...pts.map((p) => p[1]))];
    X0 = Math.min(X0, g.cb[0]); X1 = Math.max(X1, g.cb[2]); Y0 = Math.min(Y0, g.cb[1]); Y1 = Math.max(Y1, g.cb[3]);
  }
  // Shift so the ink starts at x = 0; sort left to right (the write-on order).
  for (const g of glyphs) { g.m[4] -= X0; g.cb[0] -= X0; g.cb[2] -= X0; }
  glyphs.sort((p, q) => p.cb[0] - q.cb[0]);
  const tags = [...new Set(glyphs.map((g) => g.tag).filter(Boolean))];
  const ident = name.toUpperCase();
  const rows = glyphs.map((g) =>
    `        G { d: ${g.d}, m: [${g.m.map(f4).join(", ")}], b: [${g.cb.map(f4).join(", ")}], color: ${JSON.stringify(g.color || "")}, tag: ${JSON.stringify(g.tag)} },`
  );
  console.log(`  ${ident}: ${(X1 - X0).toFixed(2)} em wide, ${glyphs.length} glyphs${tags.length ? ", tags " + tags.join(" ") : ""}`);
  return `/// \`${tex.replace(/`/g, "'")}\`\npub const ${ident}: Formula = Formula {\n    w: ${f4(X1 - X0)},\n    top: ${f4(Y0)},\n    bottom: ${f4(Y1)},\n    glyphs: &[\n${rows.join("\n")}\n    ],\n};\n`;
}

let body = "";
for (const [name, tex] of Object.entries(formulas)) {
  try { body += convert(name, tex) + "\n"; }
  catch (e) { console.error(`ERROR in "${name}" (${tex}): ${e.message}`); process.exit(1); }
}
const head = `// Generated by tex2rs.cjs from ${path.basename(inFile)}: do not edit; edit that file and re-run.
#![allow(dead_code)]

/// One glyph or rule: outline \`D[d]\` drawn with SVG matrix \`m\` (em units, baseline y = 0).
/// \`b\` = its box [x0, y0, x1, y1] in the formula's em space. \`color\` "" = use the caller's colour.
pub struct G {
    pub d: u16,
    pub m: [f32; 6],
    pub b: [f32; 4],
    pub color: &'static str,
    pub tag: &'static str,
}

/// A typeset formula. Width \`w\` em; ink spans y in [top, bottom] em around the baseline (top < 0).
pub struct Formula {
    pub w: f32,
    pub top: f32,
    pub bottom: f32,
    pub glyphs: &'static [G],
}

pub static D: [&str; ${dTable.length}] = [
${dTable.map((d) => "    " + JSON.stringify(d) + ",").join("\n")}
];

`;
fs.writeFileSync(outFile, head + body);
console.log(`wrote ${outFile}: ${Object.keys(formulas).length} formulas, ${dTable.length} outlines`);
