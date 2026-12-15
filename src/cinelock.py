#!/usr/bin/env python3
"""CineLock DSL parser, prompt compiler, registry validator, and manifest builder.

Local and deterministic. This script never calls a provider, spends credits,
uploads references, or promotes a generated image to a canonical reference.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import sys
from pathlib import Path
from typing import Any

HOME = Path.home()

LOCK_KEYS = ("face", "skin_tone", "hair", "body", "outfit", "accessories", "expression")
LOCK_COMMANDS = {
    "keepface": ("face",),
    "keephair": ("hair",),
    "keepbody": ("body",),
    "keepoutfit": ("outfit",),
    "keepaccessories": ("accessories",),
    "keepexpression": ("expression",),
    "keepidentity": ("face", "skin_tone", "hair", "body"),
    "characterlock": LOCK_KEYS,
}
FRAMING = {"fullbody", "mediumshot", "closeup"}
ANGLES = {"eyelevel", "lowangle", "topdown"}
LIGHTING = {"softlight", "goldenhour", "neonlight"}
ENVIRONMENT = {"night", "rain"}
TREATMENT = {"cinematic", "filmgrain"}
VALUE_COMMANDS = {
    "character",
    "scene",
    "shot",
    "expression",
    "canonicalref",
    "sceneref",
    "angleanchor",
    "camerarotate",
    "subjectrotate",
}
ORIENTATIONS = {"front", "threequarter", "sideprofile"}
IDENTITY_COMMANDS = {
    "strictidentity",
    "facegeometrylock",
    "keepasymmetry",
    "keepskintexture",
    "keepage",
    "nobeautify",
    "nofacedrift",
    "identitycheck",
    "microfacelock",
    "smilelock",
    "eyelock",
    "dentallock",
    "noreinterpret",
    "refineonly",
    "preservepixels",
    "multiviewlock",
    "geometrylock",
    "viewconsistency",
    "noinvent",
    "signatureexpression",
    "expressionfirst",
    "perceptualcheck",
}
GENERATION_MODES = {"generate", "preserve", "refine"}
REFERENCE_PROVENANCE = {
    "original_photograph": "canonical_reference",
    "non_generative_crop": "canonical_supporting_reference",
    "ai_enhanced_photograph": "derived_reference",
    "approved_ai_generation": "approved_production_reference",
    "unapproved_ai_generation": "unverified_reference",
}


class CineLockError(ValueError):
    """Raised for unknown commands, conflicts, and invalid registries."""


def _tokens(text: str) -> list[str]:
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def parse(text: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "brief": "",
        "characters": [],
        "scene": None,
        "shot": None,
        "expression": None,
        "characterlock": False,
        "locks": {key: False for key in LOCK_KEYS},
        "framing": None,
        "angle": None,
        "lighting": None,
        "environment": [],
        "treatment": [],
        "continuity": False,
        "scene_lock": False,
        "scene_ref": None,
        "orientation": None,
        "angle_anchor_degrees": None,
        "angle_anchor_mode": None,
        "camera_rotate_degrees": None,
        "subject_rotate_degrees": None,
        "canonical_ref": None,
        "generation_modes": [],
        "identity_controls": {key: False for key in sorted(IDENTITY_COMMANDS)},
        "focal_length_mm": None,
        "fisheye_mm": None,
        "macro_mm": None,
        "aperture": None,
        "iso": None,
        "aspect_ratio": None,
        "quality": None,
        "commands": [],
    }
    brief_words: list[str] = []
    explicit_keep_expression = False

    def put(key: str, value: Any, token: str) -> None:
        if result[key] is not None and result[key] != value:
            raise CineLockError(
                f"Conflicting {key}: {result[key]!r} and {value!r} in {token!r}. "
                "Ask the user which one applies."
            )
        result[key] = value

    for token in _tokens(text):
        if not token.startswith("/"):
            brief_words.append(token)
            continue
        result["commands"].append(token)
        raw = token[1:]
        if not raw:
            raise CineLockError("Empty CineLock command: '/'")
        cmd = raw.lower()

        lens = re.fullmatch(r"lensa(\d+(?:\.\d+)?)mm", cmd)
        fisheye = re.fullmatch(r"fisheye(\d+(?:\.\d+)?)mm", cmd)
        macro = re.fullmatch(r"macro(\d+(?:\.\d+)?)mm", cmd)
        aperture = re.fullmatch(r"f(\d+(?:\.\d+)?)", cmd)
        iso = re.fullmatch(r"iso(\d+)", cmd)
        ratio = re.fullmatch(r"(\d+):(\d+)", cmd)

        if lens or fisheye or macro or aperture or iso:
            match = lens or fisheye or macro or aperture or iso
            assert match is not None
            value = float(match.group(1))
            if value <= 0:
                raise CineLockError(f"Optical value must be positive: {token}")
            if lens:
                put("focal_length_mm", value, token)
            elif fisheye:
                put("fisheye_mm", value, token)
            elif macro:
                put("macro_mm", value, token)
            elif aperture:
                put("aperture", value, token)
            else:
                put("iso", int(value), token)
        elif ratio:
            width, height = int(ratio.group(1)), int(ratio.group(2))
            if width <= 0 or height <= 0:
                raise CineLockError(f"Aspect ratio must be positive: {token}")
            put("aspect_ratio", f"{width}:{height}", token)
        elif cmd in LOCK_COMMANDS:
            if cmd == "characterlock":
                result["characterlock"] = True
            if cmd == "keepexpression":
                explicit_keep_expression = True
            for key in LOCK_COMMANDS[cmd]:
                result["locks"][key] = True
        elif cmd in FRAMING:
            put("framing", cmd, token)
        elif cmd in ANGLES:
            put("angle", cmd, token)
        elif cmd in LIGHTING:
            put("lighting", cmd, token)
        elif cmd in ENVIRONMENT:
            if cmd not in result["environment"]:
                result["environment"].append(cmd)
        elif cmd in TREATMENT:
            if cmd not in result["treatment"]:
                result["treatment"].append(cmd)
        elif cmd == "continuity":
            result["continuity"] = True
        elif cmd == "keepscene":
            result["scene_lock"] = True
        elif cmd == "sceneref":
            put("scene_ref", "primary", token)
        elif cmd in ORIENTATIONS or cmd == "frontview":
            put("orientation", "front" if cmd == "frontview" else cmd, token)
        elif cmd in GENERATION_MODES:
            if cmd not in result["generation_modes"]:
                result["generation_modes"].append(cmd)
        elif cmd in IDENTITY_COMMANDS:
            result["identity_controls"][cmd] = True
            if cmd == "strictidentity":
                for key in ("face", "skin_tone", "hair", "body"):
                    result["locks"][key] = True
            if cmd in {
                "facegeometrylock",
                "microfacelock",
                "eyelock",
                "smilelock",
                "multiviewlock",
                "geometrylock",
            }:
                result["locks"]["face"] = True
            if cmd == "refineonly" and "refine" not in result["generation_modes"]:
                result["generation_modes"].append("refine")
        elif cmd == "canonicalref":
            put("canonical_ref", "primary", token)
        elif cmd == "4k":
            put("quality", "4k", token)
        elif ":" in raw and raw.split(":", 1)[0].lower() in VALUE_COMMANDS:
            key, value = raw.split(":", 1)
            key = key.lower()
            if not value:
                raise CineLockError(f"Missing command value: {token}")
            if key == "character":
                if value not in result["characters"]:
                    result["characters"].append(value)
            elif key == "canonicalref":
                put("canonical_ref", value, token)
            elif key == "sceneref":
                put("scene_ref", value, token)
            elif key == "angleanchor" and value.lower() == "nearest":
                put("angle_anchor_mode", "nearest", token)
            elif key in {"angleanchor", "camerarotate", "subjectrotate"}:
                try:
                    degrees = float(value)
                except ValueError as exc:
                    raise CineLockError(
                        f"Angle value must be numeric degrees: {token}"
                    ) from exc
                if degrees < -180 or degrees > 180:
                    raise CineLockError(
                        f"Angle value must be between -180 and 180 degrees: {token}"
                    )
                field = {
                    "angleanchor": "angle_anchor_degrees",
                    "camerarotate": "camera_rotate_degrees",
                    "subjectrotate": "subject_rotate_degrees",
                }[key]
                put(field, degrees, token)
            else:
                put(key, value, token)
        else:
            raise CineLockError(
                f"Unsupported CineLock command: {token}. "
                "Report it to the user instead of discarding it."
            )

    if explicit_keep_expression and result["expression"]:
        raise CineLockError(
            "Conflicting expression: /keepexpression locks the reference expression, "
            f"but /expression:{result['expression']} overrides it. Ask the user which one applies."
        )
    if result["lighting"] == "goldenhour" and "night" in result["environment"]:
        raise CineLockError(
            "Conflicting time of day: /goldenhour and /night. Ask the user which one applies."
        )
    if "generate" in result["generation_modes"] and (
        set(result["generation_modes"]) & {"preserve", "refine"}
        or result["identity_controls"].get("preservepixels")
    ):
        raise CineLockError(
            "Conflicting generation mode: /generate creates a new scene, while "
            "/preserve, /refine, /refineonly, and /preservepixels edit an existing "
            "canvas. Ask the user which mode applies."
        )
    if result["angle_anchor_mode"] and result["angle_anchor_degrees"] is not None:
        raise CineLockError(
            "Conflicting angle anchor: choose /angleanchor:nearest or a numeric angle."
        )
    if (
        result["camera_rotate_degrees"] is not None
        and result["subject_rotate_degrees"] is not None
    ):
        raise CineLockError(
            "Conflicting rotation: /camerarotate moves the camera while "
            "/subjectrotate turns the character. Ask the user which transformation applies."
        )
    if result["fisheye_mm"] and result["focal_length_mm"]:
        raise CineLockError(
            "Conflicting optics: /fisheye and /lensa describe different projections. "
            "Ask the user which one applies."
        )

    result["brief"] = " ".join(brief_words).strip()
    return result


def _reference_items(character: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    references = character.get("references") or {}
    if isinstance(references, dict):
        for role, value in references.items():
            if isinstance(value, dict):
                items.append({"role": role, **value})
            elif isinstance(value, str):
                items.append({"role": role, "path": value, "status": "unknown"})
    return items


def load_character(path: str | Path) -> dict[str, Any]:
    file_path = Path(path).expanduser()
    if not file_path.is_absolute():
        file_path = HOME / file_path
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise CineLockError(f"Character registry not found: {file_path}") from exc
    except json.JSONDecodeError as exc:
        raise CineLockError(f"Character registry is not valid JSON: {file_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise CineLockError(f"Character registry must be a JSON object: {file_path}")
    data["_registry_path"] = str(file_path)
    return data


def validate_character(character: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    for field in ("character_id", "identity_version", "approval_status", "references"):
        if not character.get(field):
            errors.append(f"Missing required field: {field}")
    if character.get("approval_status") not in {
        "approved",
        "locked",
        "draft",
        "draft_mapping_pending_user_approval",
    }:
        warnings.append(f"Unrecognized approval_status: {character.get('approval_status')!r}")

    checked: list[dict[str, Any]] = []
    for item in _reference_items(character):
        path_value = item.get("path")
        if not path_value:
            errors.append(f"Reference {item.get('role')!r} has no path")
            continue
        path = Path(str(path_value)).expanduser()
        if not path.is_absolute():
            path = HOME / path
        exists = path.is_file()
        provenance_type = item.get("provenance_type")
        reference_status = item.get("reference_status")
        if provenance_type is not None:
            expected_status = REFERENCE_PROVENANCE.get(str(provenance_type))
            if expected_status is None:
                errors.append(
                    f"Reference {item.get('role')!r} has unknown provenance_type "
                    f"{provenance_type!r}."
                )
            elif reference_status != expected_status:
                errors.append(
                    f"Reference {item.get('role')!r} provenance_type {provenance_type!r} "
                    f"requires reference_status {expected_status!r}, got {reference_status!r}."
                )
        checked.append(
            {
                "role": item.get("role"),
                "path": str(path_value),
                "status": item.get("status", "unknown"),
                "provenance_type": provenance_type,
                "reference_status": reference_status,
                "exists": exists,
                "bytes": path.stat().st_size if exists else None,
            }
        )
        if not exists:
            errors.append(f"Reference file missing: {path_value}")
        if item.get("status") not in {"approved", "locked", "pose_outfit_only"}:
            warnings.append(
                f"Reference {item.get('role')!r} status is {item.get('status')!r}, "
                "so it is not canonical until the user approves it."
            )
    return {
        "character_id": character.get("character_id"),
        "registry_path": character.get("_registry_path"),
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "references": checked,
    }


def _fmt_number(value: float | int) -> str:
    number = float(value)
    return str(int(number)) if number.is_integer() else str(number)


def compile_prompt(
    parsed: dict[str, Any],
    characters: list[dict[str, Any]] | None = None,
    brief_override: str | None = None,
    reference_roles: list[str] | None = None,
) -> dict[str, Any]:
    characters = characters or []
    selected_roles = set(reference_roles or [])
    if selected_roles:
        available_roles = {
            str(item.get("role"))
            for character in characters
            for item in _reference_items(character)
        }
        unknown_roles = sorted(selected_roles - available_roles)
        if unknown_roles:
            raise CineLockError(
                "Unknown reference role(s): " + ", ".join(unknown_roles)
            )
    canonical_ref = parsed.get("canonical_ref")
    if canonical_ref and canonical_ref != "primary" and characters:
        available_roles = {
            str(item.get("role"))
            for character in characters
            for item in _reference_items(character)
        }
        if canonical_ref not in available_roles:
            raise CineLockError(f"Unknown canonical reference role: {canonical_ref}")
        if selected_roles and canonical_ref not in selected_roles:
            raise CineLockError(
                f"Canonical reference role {canonical_ref!r} must be attached "
                "with --reference-role before compiling."
            )
    brief = " ".join(part for part in [brief_override, parsed.get("brief")] if part).strip()
    sentences: list[str] = []

    if brief:
        sentences.append(f"Create a photorealistic cinematic image of this scene: {brief}.")
    else:
        sentences.append("Create a photorealistic cinematic portrait.")

    reference_files: list[dict[str, Any]] = []
    for character in characters:
        name = (character.get("profile") or {}).get("name") or character.get("character_id")
        roles = []
        for item in _reference_items(character):
            if selected_roles and str(item.get("role")) not in selected_roles:
                continue
            if item.get("status") in {"approved", "locked", "pose_outfit_only"}:
                roles.append(str(item.get("role")))
                reference_files.append(
                    {
                        "character_id": character.get("character_id"),
                        "role": item.get("role"),
                        "path": item.get("path"),
                        "status": item.get("status"),
                    }
                )
        role_text = f" ({', '.join(roles)})" if roles else ""
        sentences.append(
            f"Use the attached approved references for {name}{role_text} as the primary "
            "identity anchor for that character. Do not redesign that character."
        )
        for note in character.get("likeness_notes") or []:
            sentences.append(str(note).rstrip(".") + ".")

    lock_labels = {
        "face": "facial geometry, eye shape and spacing, brows, nose, lips, jawline, ears, and hairline",
        "skin_tone": "skin tone",
        "hair": "hairstyle and hair color",
        "body": "approved body proportions",
        "outfit": "approved wardrobe, materials, colors, and placement",
        "accessories": "accessories and their placement",
        "expression": "reference expression",
    }
    locked = [
        lock_labels[key]
        for key, enabled in (parsed.get("locks") or {}).items()
        if enabled and not (key == "expression" and parsed.get("expression"))
    ]
    if locked:
        sentences.append("Preserve " + "; ".join(locked) + ".")
    if parsed.get("expression"):
        sentences.append(
            f"For this shot only, use a {parsed['expression']} expression. "
            "Do not change the canonical identity or wardrobe version."
        )

    controls = parsed.get("identity_controls") or {}
    if canonical_ref:
        role_text = (
            "the attached primary canonical reference"
            if canonical_ref == "primary"
            else f"the attached canonical reference with role {canonical_ref}"
        )
        sentences.append(
            f"Treat {role_text} as the invariant visual identity source. "
            "Generate that referenced character in the requested scene, not a "
            "similar-looking or generically reconstructed person."
        )
        if (parsed.get("locks") or {}).get("outfit"):
            sentences.append(
                "Because outfit is locked to the canonical reference, preserve its "
                "visible clothing color, material, texture, fit, and placement unless "
                "the brief explicitly requests a wardrobe change."
            )
    if controls.get("strictidentity") or canonical_ref or controls.get("nofacedrift"):
        sentences.append(
            "Instruction priority: P0 character identity and facial geometry; "
            "P1 character continuity such as hair, body, wardrobe, and accessories; "
            "P2 user-directed pose, expression, and environment changes; "
            "P3 cinematography; P4 visual aesthetics. Cinematic quality must never "
            "override character identity. Modify only attributes explicitly requested "
            "by the user."
        )
    if controls.get("facegeometrylock"):
        sentences.append(
            "Lock facial geometry and proportions, including face width and length, "
            "cheek volume, jawline, chin, eye shape and openness, eye spacing, brows, "
            "nose structure, lips, and smile shape."
        )
    if controls.get("keepasymmetry"):
        sentences.append("Preserve the reference's natural facial and hair asymmetry.")
    if controls.get("keepskintexture"):
        sentences.append(
            "Preserve natural skin texture and fine facial detail; do not smooth the "
            "skin into a generic beauty-filter finish."
        )
    if controls.get("keepage"):
        sentences.append("Preserve the reference's apparent age.")
    if controls.get("nobeautify"):
        sentences.append(
            "Do not beautify, idealize, slim, reshape, symmetrize, or generically "
            "reconstruct the face."
        )
    if controls.get("nofacedrift"):
        sentences.append(
            "Prevent facial identity drift: if scene aesthetics conflict with the "
            "reference identity, identity wins."
        )
    modes = parsed.get("generation_modes") or []
    if "generate" in modes:
        sentences.append(
            "Generation Mode: create a new scene from the canonical character "
            "reference, recognizing that full generation carries higher micro-detail "
            "drift risk than preservation editing."
        )
    if "preserve" in modes:
        sentences.append(
            "Preservation Mode: use reference-guided editing of the existing canvas. "
            "Preserve the current environment, wardrobe, lighting, composition, and "
            "every attribute not explicitly requested to change."
        )
    if "refine" in modes:
        sentences.append(
            "Refinement Mode: perform micro-level facial refinement rather than "
            "general character reconstruction. Refine only facial details that deviate "
            "from the canonical reference and preserve the current cinematic "
            "environment, wardrobe, lighting, and composition."
        )
    if controls.get("microfacelock"):
        sentences.append(
            "Micro face lock: preserve eyelid contours, natural eye openness and gaze, "
            "facial proportions and spatial relationships between features, nose bridge, "
            "nostril contours, nose tip, lip contours, smile corners, visible dental "
            "characteristics, cheek volume and smiling contour, jaw-to-chin transition, "
            "natural asymmetry, and authentic skin texture."
        )
    if controls.get("eyelock"):
        sentences.append(
            "Eye lock: preserve eyelid shape, eye openness, iris placement, gaze "
            "direction, and the spatial relationship between the eyes and brows."
        )
    if controls.get("smilelock"):
        sentences.append(
            "Smile lock: preserve lip curvature, mouth corners, smile width, upper-lip "
            "shape, and the reference smile characteristics."
        )
    if controls.get("dentallock"):
        sentences.append(
            "Dental lock: preserve the visible teeth shape, alignment, spacing, edges, "
            "and natural dental characteristics without whitening or idealizing them."
        )
    if controls.get("signatureexpression"):
        sentences.append(
            "Signature expression: preserve the character's familiar expression pattern, "
            "including smile openness, visible teeth, cheek lift, eye warmth, and lip "
            "contours, adapted naturally to the requested viewing angle."
        )
    if controls.get("expressionfirst") or controls.get("perceptualcheck"):
        sentences.append(
            "Expression-driven perceptual familiarity: distinguish physical consistency "
            "from expression familiarity. If perceptual mismatch is reported, check "
            "expression consistency first, then pose and viewing angle, then lighting "
            "and perspective; refine facial geometry only when necessary. Do not "
            "reconstruct the face when the problem may be expression alone."
        )
    if controls.get("noreinterpret"):
        sentences.append(
            "Do not reinterpret, normalize, beautify, or idealize facial features; "
            "reference fidelity takes priority over aesthetic enhancement."
        )
    if controls.get("refineonly"):
        sentences.append(
            "Correct only the named or visibly deviating details. Do not regenerate "
            "or redesign the whole image when reference-guided editing is supported."
        )
    if controls.get("preservepixels"):
        sentences.append(
            "Preserve every pixel outside the explicitly edited region when the "
            "backend supports masked or pixel-preserving editing."
        )

    if parsed.get("scene_lock"):
        sentences.append(
            "Scene consistency: preserve the established environment, props, wardrobe "
            "context, lighting direction, and spatial relationships unless the brief "
            "explicitly changes the camera angle or another named attribute."
        )
    if parsed.get("scene_ref"):
        scene_role = parsed["scene_ref"]
        sentences.append(
            "Use the attached scene image only as a scene reference"
            + ("" if scene_role == "primary" else f" with role {scene_role}")
            + " for environment, props, wardrobe context, and lighting. It must not "
            "replace the canonical identity reference, because repeatedly promoting "
            "generated outputs can cause cumulative drift."
        )
    if parsed.get("continuity"):
        sentences.append(
            "Shot continuity: keep character, expression, scene, wardrobe, accessories, "
            "props, lighting, and screen direction continuous with the approved prior shot, "
            "changing only the explicitly requested camera angle or attribute."
        )
    orientation_text = {
        "front": "Orient the face toward the camera in a front view",
        "threequarter": "Turn the head and shoulders into a natural three-quarter view",
        "sideprofile": "Show a true side profile with the nose, lips, chin, jaw, ear, and hair silhouette clearly readable",
    }
    if parsed.get("orientation"):
        sentences.append(orientation_text[parsed["orientation"]] + ".")
    if controls.get("multiviewlock") or parsed.get("angle_anchor_mode") == "nearest":
        sentences.append(
            "Reference-first, prompt-second: prioritize the visual reference matching the "
            "requested camera angle before relying on textual identity instructions."
        )
    if controls.get("multiviewlock"):
        sentences.append(
            "Multi-view identity anchoring: use the attached front, three-quarter, and "
            "side-angle canonical references together. The front reference anchors identity; "
            "angle-specific references anchor unseen geometry. Do not treat a generated "
            "profile as canonical."
        )
    if parsed.get("angle_anchor_mode") == "nearest":
        sentences.append(
            "Select the attached canonical reference whose face angle is nearest to the "
            "requested camera angle as the primary geometry anchor, while retaining the "
            "front reference for identity."
        )
    if parsed.get("angle_anchor_degrees") is not None:
        sentences.append(
            f"Prioritize the canonical reference closest to "
            f"{_fmt_number(parsed['angle_anchor_degrees'])} degrees for profile geometry, "
            "while retaining the front reference for identity."
        )
    if controls.get("geometrylock"):
        sentences.append(
            "Geometry lock: preserve character facial geometry across viewpoint "
            "transformation, including forehead, nose projection, lips, chin, jaw, ear "
            "placement, cheek contour, and hair silhouette."
        )
    if controls.get("viewconsistency"):
        sentences.append(
            "Evaluate cross-view consistency explicitly and classify any profile without "
            "an authentic angle-specific reference as an unverified reconstruction."
        )
    if parsed.get("camera_rotate_degrees") is not None:
        sentences.append(
            f"Rotate the camera {_fmt_number(parsed['camera_rotate_degrees'])} degrees "
            "around the subject while preserving spatial scene continuity; do not rotate "
            "the character instead."
        )
    if parsed.get("subject_rotate_degrees") is not None:
        sentences.append(
            f"Rotate the character {_fmt_number(parsed['subject_rotate_degrees'])} degrees "
            "while keeping the camera position and spatial scene continuity; do not move "
            "the camera instead."
        )
    if controls.get("noinvent"):
        sentences.append(
            "Do not invent, idealize, or add unseen facial structures, accessories, or "
            "details without reference support."
        )

    framing_text = {
        "fullbody": "Frame the entire body including feet, with framing margin",
        "mediumshot": "Use medium-shot framing",
        "closeup": "Use close-up framing with the face large and sharp",
    }
    if parsed.get("framing"):
        sentences.append(framing_text[parsed["framing"]] + ".")
    angle_text = {
        "eyelevel": "Place the camera at eye level",
        "lowangle": "Place the camera below the subject, looking upward",
        "topdown": "Place the camera above the subject, looking downward",
    }
    if parsed.get("angle"):
        sentences.append(angle_text[parsed["angle"]] + ".")
    if parsed.get("focal_length_mm"):
        focal = _fmt_number(parsed["focal_length_mm"])
        article = "an" if focal.startswith(("8", "11", "18")) else "a"
        sentences.append(
            f"Simulate {article} {focal} mm full-frame-equivalent "
            "lens appearance with the matching camera distance."
        )
    if parsed.get("fisheye_mm"):
        sentences.append(
            f"Simulate {_fmt_number(parsed['fisheye_mm'])} mm fisheye projection."
        )
    if parsed.get("macro_mm"):
        sentences.append(
            f"Simulate {_fmt_number(parsed['macro_mm'])} mm macro close-up optics."
        )
    if parsed.get("aperture"):
        sentences.append(
            f"Simulate f/{_fmt_number(parsed['aperture'])} depth of field, keeping the face sharp."
        )
    if parsed.get("iso"):
        sentences.append(
            f"Use a clean, low-noise photographic appearance consistent with ISO {parsed['iso']}."
        )
    lighting_text = {
        "softlight": "Use soft diffused light",
        "goldenhour": "Use warm low-angle golden-hour sunlight",
        "neonlight": "Use neon-inspired lighting",
    }
    if parsed.get("lighting"):
        sentences.append(lighting_text[parsed["lighting"]] + ".")
    if "night" in (parsed.get("environment") or []):
        sentences.append("Set the scene at night.")
    if "rain" in (parsed.get("environment") or []):
        sentences.append("Add rain to the environment.")
    if "cinematic" in (parsed.get("treatment") or []):
        sentences.append("Use cinematic composition and tonal treatment.")
    if "filmgrain" in (parsed.get("treatment") or []):
        sentences.append("Add intentional film-like grain.")
    if parsed.get("aspect_ratio"):
        sentences.append(f"Compose for a {parsed['aspect_ratio']} aspect ratio.")
    if parsed.get("quality") == "4k":
        sentences.append(
            "Use the highest supported resolution, targeting 4K-class output if available."
        )
    sentences.append("Keep anatomy and hands natural.")
    sentences.append(
        "For unseen details, use conservative defaults and do not present inferred details "
        "as observed reference facts."
    )

    capability_notes = []
    if parsed.get("focal_length_mm") or parsed.get("aperture") or parsed.get("iso"):
        capability_notes.append(
            "Lens, aperture, and ISO are visual simulations in prose unless the provider "
            "exposes genuine controls."
        )
    if parsed.get("quality") == "4k":
        capability_notes.append(
            "4K is a request, not a guarantee. Verify and disclose the actual saved dimensions."
        )
    if parsed.get("aspect_ratio"):
        capability_notes.append(
            "Aspect ratio support is provider-dependent. Verify the actual saved dimensions."
        )
    if parsed.get("continuity"):
        capability_notes.append(
            "Continuity was requested. Load the matching approved continuity record before "
            "generating, or report that none exists."
        )
    if controls.get("identitycheck"):
        capability_notes.append(
            "Identity check requested: compare the output against the canonical reference "
            "before finalizing and report pass, fail, or not-verifiable per criterion. "
            "These commands are semantic instructions, not a native face lock or a "
            "guarantee of exact identity preservation."
        )
    if controls.get("multiviewlock"):
        capability_notes.append(
            "Multi-view anchoring requires actual angle-specific references to be attached. "
            "Without an authentic profile reference, classify a generated profile as an "
            "unverified reconstruction rather than strict identity preservation."
        )
    if parsed.get("scene_ref"):
        capability_notes.append(
            "The scene reference supports environment and continuity only. Keep the "
            "original canonical reference as the identity source to avoid cumulative drift."
        )
    if controls.get("preservepixels"):
        capability_notes.append(
            "Pixel preservation is backend-dependent. Claim unchanged pixels only when "
            "the provider actually supports masked or pixel-preserving editing and the "
            "result can be verified; otherwise treat /preservepixels as a semantic "
            "instruction to minimize unrequested changes."
        )

    post_generation_check = []
    if controls.get("identitycheck"):
        post_generation_check = [
            "face geometry, proportions, and spatial relationships between features",
            "eyelid contours, eye shape, openness, spacing, and gaze direction",
            "brows, nose bridge, nostril contours, and nose tip",
            "lip contours, smile curvature, mouth corners, and visible dental characteristics",
            "cheek volume and smiling contour, jaw-to-chin transition, and chin",
            "natural facial asymmetry",
            "skin texture and apparent age",
            "hairline, hair volume, distribution, and parting",
            "wardrobe and accessories when locked",
            "framing, lighting perception, environment, and aspect ratio",
            "character consistency: visual character characteristics",
            "expression consistency: expression and smile characteristics",
            "scene consistency: environment, props, and lighting",
            "shot continuity: continuity between shots",
            "cross-view identity drift and angle-specific geometry validation",
            "unapproved accessories or invented unseen details",
            "perceptual diagnostic order: expression, pose/viewing angle, lighting/perspective, then facial geometry only if necessary",
            "signature expression familiarity: smile openness, visible teeth, cheek lift, eye warmth, and lip contours",
        ]

    return {
        "prompt": " ".join(sentences),
        "normalized": parsed,
        "reference_files": reference_files,
        "capability_notes": capability_notes,
        "post_generation_check": post_generation_check,
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _dimensions(path: Path) -> dict[str, int] | None:
    try:
        from PIL import Image  # type: ignore
    except Exception:
        return None
    try:
        with Image.open(path) as image:
            return {"width": int(image.width), "height": int(image.height)}
    except Exception:
        return None


def build_manifest(
    parsed: dict[str, Any],
    compiled: dict[str, Any],
    characters: list[dict[str, Any]],
    output_file: str,
    provider: str,
    model: str | None,
    approval_status: str,
) -> dict[str, Any]:
    output_path = Path(output_file).expanduser()
    if not output_path.is_absolute():
        output_path = HOME / output_path
    if not output_path.is_file():
        raise CineLockError(f"Output file not found: {output_path}")

    references = []
    for item in compiled.get("reference_files") or []:
        path = Path(str(item["path"])).expanduser()
        if not path.is_absolute():
            path = HOME / path
        references.append(
            {
                **item,
                "exists": path.is_file(),
                "sha256": _sha256(path) if path.is_file() else None,
            }
        )

    return {
        "manifest_version": "1.6.0",
        "provider": provider,
        "model": model,
        "scene": parsed.get("scene"),
        "shot": parsed.get("shot"),
        "characters": [
            {
                "character_id": character.get("character_id"),
                "identity_version": character.get("identity_version"),
                "wardrobe_version": character.get("wardrobe_version"),
            }
            for character in characters
        ],
        "normalized_commands": parsed,
        "compiled_prompt": compiled.get("prompt"),
        "post_generation_check": compiled.get("post_generation_check") or [],
        "reference_files": references,
        "output": {
            "path": str(output_path),
            "sha256": _sha256(output_path),
            "bytes": output_path.stat().st_size,
            "dimensions": _dimensions(output_path),
        },
        "seed": None,
        "generation_id": None,
        "review": {},
        "approval_status": approval_status,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CineLock local DSL tools")
    subparsers = parser.add_subparsers(dest="command", required=True)

    parse_parser = subparsers.add_parser("parse", help="Parse a brief plus CineLock commands")
    parse_parser.add_argument("text")

    compile_parser = subparsers.add_parser("compile", help="Compile a provider-ready prompt")
    compile_parser.add_argument("text")
    compile_parser.add_argument("--brief")
    compile_parser.add_argument("--character-file", action="append", default=[])
    compile_parser.add_argument("--reference-role", action="append", default=[])

    validate_parser = subparsers.add_parser("validate", help="Validate character registry files")
    validate_parser.add_argument("character_files", nargs="+")

    manifest_parser = subparsers.add_parser("manifest", help="Build a production manifest")
    manifest_parser.add_argument("text")
    manifest_parser.add_argument("--brief")
    manifest_parser.add_argument("--character-file", action="append", default=[])
    manifest_parser.add_argument("--reference-role", action="append", default=[])
    manifest_parser.add_argument("--output-file", required=True)
    manifest_parser.add_argument("--provider", required=True)
    manifest_parser.add_argument("--model")
    manifest_parser.add_argument(
        "--approval-status",
        default="pending_user_approval",
        choices=["pending_user_approval", "approved", "rejected"],
    )
    manifest_parser.add_argument("--out", help="Write the manifest JSON to this path")

    args = parser.parse_args(argv)
    try:
        if args.command == "parse":
            print(json.dumps(parse(args.text), indent=2, ensure_ascii=False))
        elif args.command == "compile":
            parsed = parse(args.text)
            characters = [load_character(path) for path in args.character_file]
            compiled = compile_prompt(
                parsed, characters, args.brief, args.reference_role
            )
            print(json.dumps(compiled, indent=2, ensure_ascii=False))
        elif args.command == "validate":
            results = [
                validate_character(load_character(path)) for path in args.character_files
            ]
            print(json.dumps(results, indent=2, ensure_ascii=False))
            if not all(result["valid"] for result in results):
                return 1
        elif args.command == "manifest":
            parsed = parse(args.text)
            characters = [load_character(path) for path in args.character_file]
            compiled = compile_prompt(
                parsed, characters, args.brief, args.reference_role
            )
            manifest = build_manifest(
                parsed,
                compiled,
                characters,
                args.output_file,
                args.provider,
                args.model,
                args.approval_status,
            )
            text = json.dumps(manifest, indent=2, ensure_ascii=False)
            if args.out:
                out_path = Path(args.out).expanduser()
                if not out_path.is_absolute():
                    out_path = HOME / out_path
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(text + "\n", encoding="utf-8")
                print(str(out_path))
            else:
                print(text)
    except CineLockError as exc:
        print(f"cinelock: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
