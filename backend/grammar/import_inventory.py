"""Builds ``data/10_inventory.json`` from ``docs/grammar/skopje_grammar_inventory.md``.

    .venv\\Scripts\\python.exe -m backend.grammar.import_inventory

The document is the master list. Sizes, limits and relations that it does not state live in the
hand-written data files, so running this again never overwrites them.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "docs" / "grammar" / "skopje_grammar_inventory.md"
TARGET = Path(__file__).parent / "data" / "10_inventory.json"
TAG = re.compile(r"\[((?:v1|city|photo)[^\]]*)\]")


def slug(title: str) -> str:
    text = title.lower().replace("&", " and ").replace("×k", "")
    # Keep word breaks that are not letters (dashes) while dropping accents.
    text = "".join(c if c.isascii() else " " for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    text = re.sub(r"\([^)]*\)", " ", text)
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def split_items(text: str, mark: str = "·") -> List[str]:
    """Split on ``mark`` outside brackets."""
    out, depth, start = [], 0, 0
    for i, char in enumerate(text):
        depth += (char in "([") - (char in ")]")
        if depth == 0 and char == mark:
            out.append(text[start:i])
            start = i + 1
    return [item.strip(" .\n") for item in out + [text[start:]] if item.strip(" .\n")]


def entry(text: str) -> Dict[str, Any]:
    tags = [tag.strip() for group in TAG.findall(text) for tag in re.split(r"\+|,", group)]
    title = re.sub(r"\s+", " ", TAG.sub("", text)).strip(" .;")
    origin = sorted({tag.split(":")[0].strip() for tag in tags} & {"v1", "photo", "city"})
    return {"id": slug(title), "title": title, **({"origin": origin} if origin else {})}


def sections(text: str) -> Dict[str, Tuple[str, str]]:
    """Section number -> (heading, body)."""
    out: Dict[str, Tuple[str, str]] = {}
    number = None
    for line in text.splitlines():
        match = re.match(r"^#+ (\d+(?:\.\d+)?)\.? (.*)|^(10\.\d+|15\.\d+) (.*)", line)
        if match:
            number = match[1] or match[3]
            title, _, rest = (match[2] or match[4]).partition("): " if "): " in (match[2] or match[4]) else "\0")
            out[number] = (title, rest)
        elif number:
            out[number] = (out[number][0], out[number][1] + "\n" + line)
    return out


def numbered(body: str) -> List[str]:
    return [m[1] for m in re.finditer(r"(?:^|\n|· )\s*\d+\.? (.*?)(?= · \d+ |\n|$)", body)]


def stated(heading: str) -> int:
    match = re.search(r"\((\d+)", heading)
    return int(match[1]) if match else 0


def build(text: str) -> Tuple[Dict[str, Any], List[str]]:
    """Library data, plus notes on lists whose length differs from the number in their heading."""
    part = sections(text)
    types: Dict[str, Dict[str, Any]] = {}
    lists: Dict[str, List[Dict[str, Any]]] = {}
    notes: List[str] = []

    def count(number: str, found: int, name: str) -> None:
        wanted = stated(part[number][0])
        if wanted and wanted != found:
            notes.append(f"{number} {name}: heading says {wanted}, the list has {found}")

    def add_types(number: str, prefix: str, level: str, items: List[str], check: bool = True) -> None:
        for item in items:
            data = entry(item)
            name = f"{prefix}.{data['id']}"
            if name in types:
                notes.append(f"{number} {name}: listed twice")
                continue
            types[name] = {"level": level, "title": data["title"], "section": number}
            if "origin" in data:
                types[name]["origin"] = data["origin"]
        if check:
            count(number, len(items), prefix)

    def add_list(number: str, name: str, items: List[str], check: bool = True) -> None:
        lists[name] = [entry(item) for item in items]
        if check:
            count(number, len(items), name)

    add_list("0.1", "eras", [re.split(r": ", item)[0] for item in numbered(part["0.1"][1])])
    lists["uses"] = [entry(item) for item in part["0.2"][1].strip().split(" | ")]
    classes = []
    for item in numbered(part["0.3"][1]):
        main, _, subs = item.partition("sub-classes:")
        data = entry(re.split(r" – | — ", TAG.sub(lambda m: m[0], main))[0])
        data["title"] = entry(main)["title"].rstrip(";").strip()
        data.update(entry(main).get("origin") and {"origin": entry(main)["origin"]} or {})
        if subs:
            data["subclasses"] = [entry(re.sub(r"^\w+ ", "", sub)) for sub in split_items(subs)]
        classes.append(data)
    lists["classes"] = classes
    count("0.3", len(classes), "classes")

    add_list("1.1", "footprints", split_items(part["1.1"][1]))
    add_list("1.3", "corners", split_items(part["1.3"][1]))
    add_types("1.4", "volume", "volume", split_items(part["1.4"][1].split("Per-volume params")[0]))
    add_list("1.5", "massing_operations", split_items(part["1.5"][1]))
    add_types("2.1", "roof", "roof", split_items(part["2.1"][1]))
    add_types("2.3", "rooftop", "element", split_items(part["2.3"][1]))
    add_list("3.1", "face_roles", split_items(part["3.1"][1]))
    rows = part["3.3"][1]
    for name, label in (("ground", "Ground floor variants"), ("body", "Body variants"), ("crown", "Crown variants")):
        match = re.search(label + r"(?: \((\d+)\))?: (.*)", rows)
        items = split_items(match[2])
        add_types("3.3", f"row.{name}", "row", items, check=False)
        if match[1] and int(match[1]) != len(items):
            notes.append(f"3.3 {name} rows: heading says {match[1]}, the list has {len(items)}")
    patterns = re.findall(r"(?:^|· )\d+ (.*?)(?= · \d+ |\s*\(7-22|\n|$)", part["3.4"][1].strip())
    add_list("3.4", "patterns", patterns)

    strips: List[str] = []
    groups: Dict[str, str] = {}
    for line in part["3.5"][1].splitlines():
        match = re.match(r"(Structure/solid|Openings|Outdoor space|Depth|Material/finish|Services): (.*)", line)
        for item in split_items(match[2]) if match else []:
            strips.append(item)
            groups[f"strip.{entry(item)['id']}"] = slug(match[1])
    add_types("3.5", "strip", "strip", strips)
    for name, group in groups.items():
        types[name]["group"] = group

    for number, prefix in (("4.1", "window"), ("4.2", "balcony"), ("4.3", "door"), ("4.4", "shop"), ("4.5", "solid")):
        add_types(number, prefix, "cell", split_items(part[number][1]))
    add_list("4.6", "cell_states", split_items(part["4.6"][1]))

    found = 0
    for line in part["5"][1].splitlines():
        match = re.match(r"- (.*?) \((\d+)\): (.*)", line)
        if not match:
            continue
        items = [i for i in split_items(match[3], ",")]
        found += len(items)
        if len(items) != int(match[2]):
            notes.append(f"5 {match[1]}: heading says {match[2]}, the list has {len(items)}")
        add_types("5", f"element.{slug(match[1].split('/')[0])}", "element", items, check=False)
    count("5", found, "elements")

    materials = []
    for line in part["6.1"][1].splitlines():
        group, _, rest = line.partition(": ")
        materials += [{**entry(item), "group": slug(group)} for item in split_items(rest, ",")]
    lists["materials"] = materials
    count("6.1", len(materials), "materials")
    add_list("6.2", "palette_slots", split_items(part["6.2"][1].split(". Any slot")[0], ","))
    add_list("6.3", "pattern_rules", split_items(part["6.3"][1]))
    add_list("7", "operations", [re.split(r" \(", item)[0] for item in split_items(part["7"][1])])

    presets = []
    for group, _, body in re.findall(r"^(.*?) \((\d+)\): (.*)$", part["9"][1], re.M):
        for item in split_items(body):
            number, _, title = item.partition(" ")
            presets.append({"number": int(number), "group": slug(group), **entry(title)})
    lists["presets"] = presets
    count("9", len(presets), "presets")

    modifications = []
    for minor in range(2, 9):
        number = f"10.{minor}"
        title, body = part[number]
        group = slug(re.sub(r"\(.*", "", title))
        if minor == 2:
            found = []
            for name, items in re.findall(r"(Frame material|Infill|Form|Opening pattern): (.*?)(?=\. (?:Infill|Form|Opening pattern): |$)", body, re.S):
                found += [{**entry(item), "part": slug(name)} for item in split_items(items)]
        else:
            found = [entry(item) for item in split_items(body)]
        modifications += [{**item, "group": group, "section": number} for item in found]
        count(number, len(found), group)
    lists["modifications"] = modifications

    for minor in range(1, 6):
        title, body = part[f"15.{minor}"]
        add_types(f"15.{minor}", f"around.{slug(title).split('_')[0]}", "surroundings", split_items(body))
    lists["flexibility_rules"] = [entry(item) for item in re.findall(r"(?:: |· )\d+ (.*?)(?= · \d+ |\n|$)", part["14"][1])]
    count("14", len(lists["flexibility_rules"]), "flexibility rules")
    return {"types": types, "lists": lists}, notes


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    data, notes = build(SOURCE.read_text(encoding="utf-8"))
    TARGET.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(data['types'])} part types; " + ", ".join(f"{len(v)} {k}" for k, v in data["lists"].items()))
    for note in notes:
        print("  note:", note)


if __name__ == "__main__":
    main()
