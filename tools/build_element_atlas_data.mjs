import { execFileSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { buildAssetParts } from "../frontend/js/facade_assets.mjs";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const outputPath = resolve(process.argv[2] || "cache/facade_element_meshes.json");
const csvEscape = (value) => `"${String(value ?? "").replaceAll('"', '""')}"`;
const python = "import json; from backend.element_catalog import ELEMENT_CATEGORIES, ELEMENT_CATALOG; print(json.dumps({'categories': ELEMENT_CATEGORIES, 'models': ELEMENT_CATALOG}, separators=(',', ':')))";
const raw = execFileSync("python", ["-c", python], { cwd: root, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
const catalog = JSON.parse(raw);
mkdirSync(dirname(outputPath), { recursive: true });
mkdirSync(resolve(root, "assets"), { recursive: true });

const categoryCsv = ["category_id,label,group,family,variants", ...catalog.categories.map((c) => [c.id, c.label, c.group, c.family, c.variant_count].map(csvEscape).join(","))].join("\n");
writeFileSync(resolve(root, "assets/facade_element_categories.csv"), `\ufeff${categoryCsv}\n`, "utf8");
const categoryMarkdown = [
  "# Facade Element Categories",
  "",
  "200 distinct architectural exterior element categories, with 20 low-poly mesh variants per category (4,000 models total).",
  "",
  ...catalog.categories.reduce((lines, category, index) => {
    const previous = catalog.categories[index - 1];
    if (!previous || previous.group !== category.group) lines.push(`## ${category.group}`, "");
    lines.push(`${String(index + 1).padStart(3, "0")}. ${category.label} — 20 variants`);
    return lines;
  }, []),
  "",
].join("\n");
writeFileSync(resolve(root, "assets/facade_element_categories.md"), categoryMarkdown, "utf8");
const inventoryCsv = [
  "model_id,category_id,category,group,family,variant,width_m,height_m,depth_m,mount",
  ...catalog.models.map((m) => [m.id, m.category_id, m.category, m.group, m.family, m.variant, m.width, m.height, m.depth, m.mount].map(csvEscape).join(",")),
].join("\n");
writeFileSync(resolve(root, "assets/facade_element_inventory.csv"), `\ufeff${inventoryCsv}\n`, "utf8");

const models = [];
for (let index = 0; index < catalog.models.length; index += 1) {
  const model = catalog.models[index];
  models.push({ ...model, parts: buildAssetParts(model) });
  if ((index + 1) % 100 === 0 || index + 1 === catalog.models.length) {
    process.stdout.write(`MESH_BUILT ${index + 1}/${catalog.models.length}\n`);
  }
}
writeFileSync(outputPath, JSON.stringify({ categories: catalog.categories, models }), "utf8");
process.stdout.write(`ATLAS_DATA_READY ${outputPath}\n`);
