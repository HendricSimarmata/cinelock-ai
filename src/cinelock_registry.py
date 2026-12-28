"""CineLock character registries, human review and per-shot reference selection."""

from __future__ import annotations

from copy import deepcopy
import json
import math
from pathlib import Path
import re
from typing import Any

VERSION = "1.7.0"
REFERENCE_PROVENANCE = {
    "original_photograph": "canonical_reference",
    "non_generative_crop": "canonical_supporting_reference",
    "ai_enhanced_photograph": "derived_reference",
    "approved_ai_generation": "approved_production_reference",
    "unapproved_ai_generation": "unverified_reference",
}
TRANSITIONS = {
    "draft": {"calibrating"},
    "calibrating": {"validating"},
    "validating": {"calibrating", "locked"},
    "locked": {"production"},
    "production": set(),
}
FACE = {"eyes", "brows", "nose", "lips", "jaw", "chin", "facial_profile", "ears"}
BODY = {
    "neck", "shoulders", "arms", "hands", "chest", "waist", "abdomen", "hips",
    "thighs", "legs", "calves", "feet",
}
GROUPS = {"face": FACE, "body": BODY, "legs": {"thighs", "calves"}}
REGIONS = FACE | BODY | {"face", "body", "hair", "skin", "smile", "eyewear"}
MEASUREMENTS = {
    "bust", "underbust", "waist", "hips", "shoulder_width", "upper_arm",
    "thigh", "calf", "neck", "inseam",
}
LOCK_KEYS = ("face", "skin_tone", "hair", "body", "outfit", "accessories", "expression")
Registry = dict[str, Any]


class CineLockError(ValueError):
    """Raised for malformed inputs, unresolved conflicts and invalid state changes."""


def require(condition, message: str) -> None:
    if not condition:
        raise CineLockError(message)


def identifier(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", value) is not None


def regions(value: str) -> list[str]:
    result = list(dict.fromkeys(value.lower().split(",")))
    for key in result:
        require(key in REGIONS, f"Unknown region: {key!r}")
    return result


def modern(character: Registry) -> bool:
    return any(k in character for k in (
        "character_type", "lifecycle", "approval", "regional_references", "anatomy",
    )) or character.get("schema_version") == VERSION


def _unique_object(pairs: list[tuple[str, Any]]) -> Registry:
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def load_character(path: str | Path) -> Registry:
    file_path = Path(path).expanduser()
    if not file_path.is_absolute() and not file_path.exists():
        file_path = Path.home() / file_path  # legacy CLI paths
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    except (OSError, ValueError) as exc:
        raise CineLockError(f"Cannot read character registry {file_path}: {exc}") from exc
    require(isinstance(data, dict), f"Character registry must be a JSON object: {file_path}")
    data["_registry_path"] = str(file_path.resolve())
    return data


def asset_path(character: Registry, item: Registry) -> Path:
    try:
        path = Path(item["path"]).expanduser()
    except RuntimeError as exc:
        raise CineLockError(f"Invalid reference path: {item['path']}") from exc
    if path.is_absolute():
        return path
    parent = Path(character.get("_registry_path", "identity.json")).parent
    local = parent / path
    if not modern(character) and not local.is_file() and (Path.home() / path).is_file():
        return Path.home() / path
    return local.absolute()


def reference_items(character: Registry) -> list[Registry]:
    """Normalize both historical reference encodings without changing the input."""
    raw = character.get("references")
    require(isinstance(raw, (list, dict)) and raw, "Expected nonempty references array or object")
    entries = raw.items() if isinstance(raw, dict) else ((None, entry) for entry in raw)
    items = {}
    for key, value in entries:
        if isinstance(value, str) and key is not None:
            value = {"path": value}
        require(isinstance(value, dict), "Invalid reference entry")
        role = value.get("role", key)
        require(identifier(role) and key in (None, role), f"Invalid reference role: {role!r}")
        require(role not in items, f"Duplicate reference role: {role}")
        path = value.get("path")
        require(isinstance(path, str) and path.strip() and "\x00" not in path,
                f"Reference {role} has no usable path")
        provenance = value.get("provenance_type")
        if provenance is not None or modern(character):
            require(isinstance(provenance, str) and provenance in REFERENCE_PROVENANCE,
                    f"Missing or unknown provenance_type for {role}")
            require(value.get("reference_status") == REFERENCE_PROVENANCE[provenance],
                    f"Inconsistent reference_status for {role}")
        angle = value.get("angle_degrees")
        if angle is not None:
            require(type(angle) in (int, float) and -180 <= angle <= 180,
                    f"Invalid angle_degrees for {role}")
        items[role] = {"role": role, "status": "unknown", **value}
    return list(items.values())


def eligible(character: Registry, item: Registry) -> bool:
    if item["status"] not in ("approved", "locked"):
        return False
    source = item.get("provenance_type")
    if source is None:
        return not modern(character)
    if source == "approved_ai_generation":
        return character.get("character_type") == "fictional"
    return source in ("original_photograph", "non_generative_crop")


def anatomy_for(character: Registry) -> Registry:
    anatomy = character.get("anatomy", {})
    require(isinstance(anatomy, dict), "anatomy must be an object")
    if not anatomy:
        return {}
    allowed = {"height_cm", "weight_kg", "measurements_cm", "body_type", "measurement_source"}
    require(not set(anatomy) - allowed, f"Unknown anatomy fields: {sorted(set(anatomy) - allowed)}")
    values = anatomy.get("measurements_cm", {})
    require(isinstance(values, dict) and set(values) <= MEASUREMENTS,
            "Expected named circumferences or widths in measurements_cm")
    if "body_type" in anatomy:
        require(isinstance(anatomy["body_type"], str), "body_type must be a string")
    numbers = {key: anatomy.get(key) for key in ("height_cm", "weight_kg")}
    numbers.update(values)
    for key, val in numbers.items():
        if val is not None:
            require(type(val) in (int, float) and 0 < val < math.inf, f"Invalid {key}: {val!r}")
    source = anatomy.get("measurement_source")
    if source is not None or any(n is not None for n in numbers.values()):
        sources = ("user_provided", "measured") if character["character_type"] == "real" else (
            "fictional_design", "user_provided"
        )
        require(source in sources, f"Invalid measurement_source for {character['character_type']}")
    ratios = {}
    for key in ("waist", "bust"):
        if values.get(key) and values.get("hips"):
            try:
                ratio = values[key] / values["hips"]
            except OverflowError as exc:
                raise CineLockError(f"Invalid {key} to hip ratio") from exc
            require(math.isfinite(ratio), f"Invalid {key} to hip ratio")
            ratios[f"{key}_to_hip"] = round(ratio, 4)
    return {**deepcopy(anatomy), "ratios": ratios}


def check_schema(character: Registry, items: list[Registry]) -> None:
    for key in ("character_id", "identity_version"):
        require(isinstance(character.get(key), str) and character[key].strip(), f"Missing {key}")
    require(isinstance(character.get("profile", {}), dict), "profile must be an object")
    notes = character.get("likeness_notes", [])
    require(isinstance(notes, list) and all(isinstance(n, str) for n in notes),
            "likeness_notes must be a list of strings")
    locks = character.get("locks", {})
    require(isinstance(locks, dict) and set(locks) <= set(LOCK_KEYS)
            and all(type(v) is bool for v in locks.values()), "Invalid registry locks")
    require(character.get("schema_version") in (None, "1.6.0", VERSION), "Unknown schema_version")
    if not modern(character):
        require(character.get("approval_status"), "Missing approval_status")
        return
    require(character.get("schema_version", VERSION) == VERSION, "Use schema_version 1.7.0")
    require(character.get("character_type") in ("real", "fictional"), "Invalid character_type")
    anatomy_for(character)
    stage = character.get("lifecycle")
    require(isinstance(stage, str) and stage in TRANSITIONS, "Invalid lifecycle")
    mapping = character.get("regional_references")
    approval = character.get("approval")
    require(isinstance(mapping, dict) and mapping, "Expected nonempty regional_references")
    require(isinstance(approval, dict) and set(approval) == set(mapping),
            "approval must cover exactly the mapped regions")
    index = {item["role"]: item for item in items}
    for region, rule in mapping.items():
        require(region in REGIONS and isinstance(rule, dict), f"Invalid region: {region}")
        require(set(rule) <= {"primary", "supporting", "exclusive", "conflict_policy"},
                f"Unknown mapping fields for {region}")
        support = rule.get("supporting", [])
        exclusive = rule.get("exclusive", False)
        require(isinstance(support, list) and type(exclusive) is bool, f"Invalid mapping for {region}")
        require(not (exclusive and support), f"Exclusive region {region} cannot have supporting roles")
        require(rule.get("conflict_policy", "visual_first") == "visual_first",
                f"Unsupported conflict_policy for {region}")
        roles = [rule.get("primary"), *support]
        for role in roles:
            require(identifier(role) and role in index, f"Unknown role {role!r} for {region}")
            require(eligible(character, index[role]), f"Ineligible identity source {role} for {region}")
        require(len(set(roles)) == len(roles), f"Duplicate role in {region}")
        require(approval[region] in ("pending", "calibrating", "locked"),
                f"Invalid approval state for {region}")
    if stage == "draft":
        require(all(v == "pending" for v in approval.values()), "Draft regions must be pending")
    final = stage in ("locked", "production")
    if final:
        require(all(v == "locked" for v in approval.values()), "Lock every region before final approval")
    if "approval_status" in character:
        require(character["approval_status"] == ("locked" if final else "draft"),
                "Legacy approval_status conflicts with lifecycle")


def validate_character(character: Registry) -> Registry:
    errors, warnings, checked = [], [], []
    try:
        items = reference_items(character)
        check_schema(character, items)
        for item in items:
            path = asset_path(character, item)
            exists = path.is_file()
            checked.append({**item, "exists": exists, "bytes": path.stat().st_size if exists else None})
            if not exists:
                errors.append(f"Reference file missing: {item['path']}")
            if not eligible(character, item):
                warnings.append(f"{item['role']} cannot supply identity")
    except (CineLockError, OSError) as exc:
        errors.append(str(exc))
    return {
        "character_id": character.get("character_id"), "registry_path": character.get("_registry_path"),
        "valid": not errors, "errors": errors, "warnings": warnings, "references": checked,
    }


def review_character(character: Registry, *, stage: str | None = None,
                     lock: tuple[str, ...] = (), reopen: tuple[str, ...] = ()) -> Registry:
    """Apply one explicit human decision to a copy. Compiling never calls this."""
    require(modern(character), "Review requires a 1.7.0 registry")
    items = reference_items(character)
    check_schema(character, items)
    updated = deepcopy(character)
    current = character["lifecycle"]
    require(stage or lock or reopen, "Provide --stage, --lock or --reopen")
    if stage:
        require(stage in TRANSITIONS[current], f"Invalid lifecycle transition: {current} -> {stage}")
        updated["lifecycle"] = stage
    if lock or reopen:
        require(updated["lifecycle"] in ("calibrating", "validating")
                and current not in ("locked", "production"), "Cannot edit approvals in this lifecycle")
        require(not set(lock) & set(reopen), "Cannot lock and reopen the same region")
        for region in (*lock, *reopen):
            require(region in updated["approval"], f"Unmapped region: {region}")
            if region in reopen:
                require(character["approval"][region] == "locked", f"{region} is not locked")
            updated["approval"][region] = "locked" if region in lock else "calibrating"
    if "approval_status" in updated:
        updated["approval_status"] = "locked" if stage in ("locked", "production") else "draft"
    check_schema(updated, items)
    if lock or stage in ("locked", "production"):
        by_role = {i["role"]: i for i in items}
        for region in (updated["approval"] if stage in ("locked", "production") else lock):
            role = updated["regional_references"][region]["primary"]
            require(asset_path(updated, by_role[role]).is_file(), f"Missing primary {role} for {region}")
    return updated


def overlaps(a: str, b: str) -> bool:
    return a == b or a in GROUPS.get(b, ()) or b in GROUPS.get(a, ())


def resolve_regions(parsed: Registry, character: Registry, index: Registry,
                    available: set[str]) -> Registry:
    """Select roles within each region only. Never write the chosen role back."""
    mapping = deepcopy(character["regional_references"])
    locked = sorted(k for k, v in character["approval"].items() if v == "locked")
    targets = parsed.get("targets", [])
    if "refine" in parsed["generation_modes"] and locked:
        require(targets, "Name /target regions when refining a partially approved character")
    if targets and parsed.get("expression"):
        require("smile" in targets, "An expression override would change a non-target region")
    for region in targets:
        require(region in mapping, f"Unmapped target: {region}")
        for fixed in locked:
            require(not overlaps(region, fixed), f"Locked target: {region} (protected by {fixed})")
    for region, override in parsed.get("regional_overrides", {}).items():
        require(region in mapping, f"Unmapped region: {region}")
        require(not targets or region in targets or override["primary"] == mapping[region]["primary"],
                f"Cannot redirect a non-target region: {region}")
        role = override["primary"]
        rule = mapping[region]
        if rule.get("exclusive") or any(overlaps(region, fixed) for fixed in locked):
            require(rule["primary"] == role, f"Cannot replace locked or exclusive source for {region}")
        require(role in index and eligible(character, index[role]), f"Ineligible source {role} for {region}")
        mapping[region] = {"primary": role, "exclusive": rule.get("exclusive", False) or override["exclusive"]}

    closeup = parsed["framing"] == "closeup"
    angle = parsed.get("angle_anchor_degrees")
    if parsed.get("angle_anchor_mode") == "nearest":
        angle = {"front": 0, "threequarter": 45, "sideprofile": 90}.get(parsed.get("orientation"))
    selected = {}
    for region, rule in sorted(mapping.items()):
        if closeup and region in BODY | {"body"}:
            require(region not in targets and region not in parsed.get("regional_overrides", {}),
                    f"Region {region} is outside close-up framing")
            continue
        primary = rule["primary"]
        exclusive = rule.get("exclusive", False)
        options = [r for r in [primary, *rule.get("supporting", [])] if r in available]
        label = "exclusive " if exclusive else ""
        require(options, f"Missing {label}reference for {region}: {primary}")
        role = options[0]
        reason = "exclusive" if exclusive else "primary" if role == primary else "supporting"
        if angle is not None and len(options) > 1 and region in FACE:
            candidates = [r for r in options if index[r].get("angle_degrees") is not None]
            if candidates:
                def distance(r):
                    degrees = index[r]["angle_degrees"]
                    if parsed.get("angle_anchor_mode") == "nearest":
                        return abs(abs(degrees) - angle)
                    return abs((degrees - angle + 180) % 360 - 180)
                role = min(candidates, key=distance)
                reason = "nearest_angle"
        selected[region] = {"role": role, "exclusive": exclusive, "reason": reason}
    require(selected, "No mapped regions visible in the requested framing")
    return selected


def _lookup_role(name: str, roles_by_id: Registry, label: str) -> tuple[str, str]:
    matches = [(cid, role) for cid, roles in roles_by_id.items() for role in roles
               if name in (role, f"{cid}:{role}")]
    require(len(matches) == 1, f"Unknown or ambiguous {label}: {name}. Use ID:role.")
    return matches[0]


def _scene_source(parsed: Registry, characters: list[Registry],
                  indexes: Registry, allowed: Registry) -> tuple[tuple[str, str] | None, Path | None]:
    """A named scene belongs to one character's registry, but applies to the whole shot."""
    name = parsed.get("scene_ref")
    if not name or not characters or parsed.get("scene_ref_external"):
        return None, None
    cid, role = _lookup_role(name, allowed, "scene reference")
    character = next(c for c in characters if c["character_id"] == cid)
    item = indexes[cid][role]
    require(item["status"] in ("approved", "locked")
            and item.get("provenance_type") != "unapproved_ai_generation",
            f"Unapproved scene reference: {name}")
    path = asset_path(character, item)
    require(path.is_file(), f"Missing scene reference: {name}")
    return (cid, role), path


def resolve_characters(parsed: Registry, characters: list[Registry],
                       reference_roles: list[str] | None) -> tuple[list[Registry], list[Registry]]:
    """Return role assignments and a deduplicated, character-scoped attachment plan."""
    overrides = parsed.get("regional_overrides") or parsed.get("targets")
    needs_registry = (overrides or parsed["identity_controls"].get("preservelocked")
                      or parsed["identity_controls"].get("referencecheck"))
    if needs_registry:
        require(characters and all(modern(c) for c in characters),
                "This command needs a 1.7.0 character registry")
    if len(characters) > 1:
        require(not (overrides or parsed.get("character_type") or parsed["canonical_ref"]),
                "Specify type, regional sources and approvals per character for multi-character shots")
    ids = [c.get("character_id") for c in characters]
    require(all(isinstance(k, str) for k in ids) and len(ids) == len(set(ids)),
            "Missing or duplicate character registry")
    if characters and parsed["characters"]:
        require(set(ids) == set(parsed["characters"]), "Character IDs do not match the loaded registries")
    indexes = {}
    for c in characters:
        items = reference_items(c)
        check_schema(c, items)
        if parsed.get("character_type"):
            require(c.get("character_type") == parsed["character_type"], "Character type mismatch")
        indexes[c["character_id"]] = {item["role"]: item for item in items}
    allowed = {cid: set() if reference_roles else set(idx) for cid, idx in indexes.items()}
    for name in reference_roles or ():
        cid, role = _lookup_role(name, indexes, "reference role")
        allowed[cid].add(role)

    scene, scene_path = _scene_source(parsed, characters, indexes, allowed)
    plans, files = [], []
    for c in characters:
        cid = c["character_id"]
        index = indexes[cid]
        available = {role for role in allowed[cid] if asset_path(c, index[role]).is_file()}
        if reference_roles:
            require(available == allowed[cid], f"Missing selected references: {sorted(allowed[cid]-available)}")
        plan = {
            "character_id": cid, "character_type": c.get("character_type"),
            "identity_version": c["identity_version"], "lifecycle": c.get("lifecycle"),
            "approval": deepcopy(c.get("approval", {})), "locks": deepcopy(c.get("locks", {})),
            "regions": {}, "targets": list(parsed.get("targets", [])),
        }
        if modern(c):
            plan["regions"] = resolve_regions(parsed, c, index, available)
            if parsed["framing"] != "closeup":
                plan["anatomy"] = anatomy_for(c)
            chosen = {r["role"] for r in plan["regions"].values()}
        else:
            chosen = {role for role in available if (cid, role) != scene and eligible(c, index[role])}
            require(chosen, f"No approved identity reference available for {cid}")
        canonical = parsed.get("canonical_ref")
        if canonical and canonical != "primary":
            require(canonical in chosen, f"Canonical role {canonical} must be selected and attached")
        wardrobe_roles = {role for role, item in index.items() if item["status"] == "pose_outfit_only"}
        if reference_roles or not modern(c):
            chosen.update(wardrobe_roles & available)
        if scene and scene_path:
            # Even unselected wardrobe and off-camera identity assets are reserved.
            reserved = chosen | wardrobe_roles
            for rule in c.get("regional_references", {}).values():
                reserved.add(rule["primary"])
                reserved.update(rule.get("supporting", []))
            for role in reserved:
                candidate = asset_path(c, index[role])
                require(not candidate.is_file() or not scene_path.samefile(candidate),
                        "Separate the scene reference from identity and wardrobe roles")
            if scene[0] == cid:
                chosen.add(scene[1])
        for role in sorted(chosen):
            item = index[role]
            purpose = "pose_outfit" if item["status"] == "pose_outfit_only" else "identity"
            files.append({
                "character_id": cid, "role": role, "path": str(asset_path(c, item)),
                "purpose": "scene" if scene == (cid, role) else purpose,
                "status": item["status"], "provenance_type": item.get("provenance_type"),
                "reference_status": item.get("reference_status"),
            })
        plans.append(plan)
    return plans, files
