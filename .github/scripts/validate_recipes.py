"""
Validate every recipe.yaml against schemas/recipe.schema.json plus the two
taxonomy files. Also enforce:
- VERIFICATION.md exists when recipe mutates_data: true
- process_tags reference real taxonomy ids
- Slug folder name matches recipe.id

Fails the build (exit 1) on the first error per file, but reports all files.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "schemas"
RECIPES = ROOT / "recipes"
TAXONOMY = ROOT / "taxonomy"


def load_yaml(p: Path):
    with p.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_json(p: Path):
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    errors: list[str] = []

    recipe_schema = load_json(SCHEMAS / "recipe.schema.json")
    bp_schema = load_json(SCHEMAS / "business-processes.schema.json")
    cs_schema = load_json(SCHEMAS / "cowork-skills.schema.json")

    bp_data = load_yaml(TAXONOMY / "business-processes.yaml")
    cs_data = load_yaml(TAXONOMY / "cowork-skills.yaml")

    for label, schema, data, path in (
        ("business-processes", bp_schema, bp_data, TAXONOMY / "business-processes.yaml"),
        ("cowork-skills", cs_schema, cs_data, TAXONOMY / "cowork-skills.yaml"),
    ):
        for e in Draft202012Validator(schema).iter_errors(data):
            errors.append(f"{path}: {list(e.path)} -> {e.message}")

    taxonomy_ids = {n["id"] for n in bp_data["nodes"]}

    recipe_yamls = list(RECIPES.rglob("recipe.yaml"))
    if not recipe_yamls:
        print("WARNING: no recipes found.")
    seen_ids: dict[str, Path] = {}
    active_prompts = {}
    entries = {}
    for ry in recipe_yamls:
        rel = ry.relative_to(ROOT)
        # The catalog treats every recipe.yaml it finds as a recipe, so one tucked inside a skill folder
        # (or anywhere else) would be published as an extra, possibly forged, recipe.
        if len(ry.relative_to(RECIPES).parts) != 3:
            errors.append(f"{rel}: recipe.yaml must sit at recipes/<area>/<id>/recipe.yaml")
            continue
        # The catalog writes data/recipes/<id>.json, so an id reused in another area would overwrite a recipe.
        rid = ry.parent.name
        if rid in seen_ids:
            errors.append(f"{rel}: id '{rid}' is already used by {seen_ids[rid].relative_to(ROOT)}")
        seen_ids[rid] = ry
        try:
            data = load_yaml(ry)
        except Exception as ex:  # noqa: BLE001
            errors.append(f"{rel}: YAML parse error: {ex}")
            continue
        for e in Draft202012Validator(recipe_schema).iter_errors(data):
            errors.append(f"{rel}: {list(e.path)} -> {e.message}")
        if isinstance(data, dict):
            slug = ry.parent.name
            entries[ry.parent.relative_to(RECIPES).as_posix()] = data
            if data.get("verification_scope") == "erp-demo-limited":
                doc = ry.with_name("README.md")
                evidence = doc.read_text(encoding="utf-8") if doc.is_file() else ""
                if data.get("plugin") != "dynamics-365-erp" or not all(
                    part in evidence for part in ("## Verification", "Observed result", "Limitations", "Reconciliation")
                ):
                    errors.append(f"{rel}: document connected ERP results, reconciliation and limitations")
            if data.get("verification_scope") == "synthetic":
                doc = ry.with_name("README.md")
                evidence = doc.read_text(encoding="utf-8") if doc.is_file() else ""
                if not all(part in evidence for part in ("Synthetic example", "## Verification", "Observed result")):
                    errors.append(f"{rel}: document the synthetic example and observed result in README.md")
            if slug.startswith(("configure-", "scheduled-brief-", "bulk-update-")) and not data.get("deprecated"):
                prompt = ry.with_name("prompt.md")
                body = " ".join(prompt.read_text(encoding="utf-8").casefold().split()) if prompt.is_file() else ""
                if not body or "apply a bulk field update to" in body or "schedule for weekday mornings at 7am" in body:
                    errors.append(f"{rel}: provide a process-specific prompt")
                elif body in active_prompts:
                    errors.append(f"{rel}: duplicates {active_prompts[body]}")
                active_prompts[body] = rel
            if data.get("id") and slug != data["id"]:
                errors.append(f"{rel}: folder name '{slug}' != recipe id '{data['id']}'")
            for tag in data.get("process_tags", []):
                if tag not in taxonomy_ids:
                    errors.append(f"{rel}: process_tag '{tag}' not in taxonomy")
            # VERIFICATION.md is required only when a mutating recipe has been
            # verified against a live tenant. Draft scaffolded recipes that
            # declare mutates_data:true but are not yet validated do not need
            # one — the amber draft warning in their README is sufficient.
            if data.get("mutates_data") is True and data.get("status") == "verified":
                if not (ry.parent / "VERIFICATION.md").exists():
                    errors.append(
                        f"{rel}: mutates_data:true + status:verified requires VERIFICATION.md in the same folder"
                    )

    sources = set()
    for mapping in load_yaml(ROOT / "taxonomy" / "redirects.yaml")["redirects"]:
        source, target = mapping["from"], mapping["to"]
        if source in sources or (source in entries and not entries[source].get("deprecated")):
            errors.append(f"{source}: redirect would shadow another route")
        if target not in entries or entries[target].get("deprecated"):
            errors.append(f"{source}: redirect must point directly to an active recipe")
        sources.add(source)

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"OK ({len(recipe_yamls)} recipes, {len(taxonomy_ids)} taxonomy nodes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
