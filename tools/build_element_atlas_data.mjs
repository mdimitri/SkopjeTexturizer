import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { buildAssetParts } from "../frontend/js/facade_assets.mjs";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const outputPath = resolve(process.argv[2] || "cache/facade_element_meshes.json");
const csvEscape = (value) => `"${String(value ?? "").replaceAll('"', '""')}"`;
const python = "import json; from backend.element_catalog import ELEMENT_CATEGORIES, ELEMENT_CATALOG; print(json.dumps({'categories': ELEMENT_CATEGORIES, 'models': ELEMENT_CATALOG}, separators=(',', ':')))";
const raw = execFileSync("python", ["-c", python], { cwd: root, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
const catalog = JSON.parse(raw);
const auditPath = resolve(root, "assets/facade_element_audit.json");
const audit = existsSync(auditPath) ? JSON.parse(readFileSync(auditPath, "utf8")) : {};
mkdirSync(dirname(outputPath), { recursive: true });
mkdirSync(resolve(root, "assets"), { recursive: true });

const categoryCsv = ["category_id,label,group,family,variants,audit_status", ...catalog.categories.map((c) => [c.id, c.label, c.group, c.family, c.variant_count, audit[c.id]?.status || "pending"].map(csvEscape).join(","))].join("\n");
writeFileSync(resolve(root, "assets/facade_element_categories.csv"), `\ufeff${categoryCsv}\n`, "utf8");
const categoryMarkdown = [
  "# Facade Element Categories",
  "",
  `${catalog.categories.length} proposed exterior element categories, with ${catalog.categories[0]?.variant_count || 0} procedural variants per category (${catalog.models.length.toLocaleString()} models total). Pending entries have not been verified against their labels.`,
  "",
  ...catalog.categories.reduce((lines, category, index) => {
    const previous = catalog.categories[index - 1];
    if (!previous || previous.group !== category.group) lines.push(`## ${category.group}`, "");
    lines.push(`${String(index + 1).padStart(3, "0")}. ${category.label} — ${category.variant_count} variants — ${audit[category.id]?.status || "pending"}`);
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
  const parts = buildAssetParts(model);
  for (const [partIndex, part] of parts.entries()) {
    const values = part.kind === "cylinder"
      ? [...part.position, part.radius, part.height]
      : [...part.position, ...(part.size || [])];
    if (!values.every(Number.isFinite)) {
      throw new Error(`Non-numeric mesh geometry in ${model.id}, part ${partIndex}: ${JSON.stringify(part)}`);
    }
  }
  models.push({ ...model, audit_status: audit[model.category_id]?.status || "pending", parts });
  if ((index + 1) % 100 === 0 || index + 1 === catalog.models.length) {
    process.stdout.write(`MESH_BUILT ${index + 1}/${catalog.models.length}\n`);
  }
}
writeFileSync(outputPath, JSON.stringify({ categories: catalog.categories, models }), "utf8");
process.stdout.write(`ATLAS_DATA_READY ${outputPath}\n`);
