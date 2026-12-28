#!/usr/bin/env python3
"""CineLock DSL parser, prompt compiler, registry validator, and manifest builder.

Local and deterministic. This script never calls a provider, spends credits,
uploads references, or promotes a generated image to a canonical reference.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import sys
import zipfile
from pathlib import Path
from typing import Any

if __package__:
    from . import cinelock_registry as registry
else:
    import cinelock_registry as registry

CineLockError = registry.CineLockError
load_character = registry.load_character
validate_character = registry.validate_character
review_character = registry.review_character
REFERENCE_PROVENANCE = registry.REFERENCE_PROVENANCE
LOCK_KEYS = registry.LOCK_KEYS
VERSION = registry.VERSION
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
    "charactertype",
    "target",
    "regionref",
    "exclusive",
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
    "anatomylock",
    "proportionlock",
    "skeletonlock",
    "volumelock",
    "nobodyreshape",
    "anatomycheck",
    "referencecheck",
    "preservelocked",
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


def _tokens(text: str) -> list[str]:
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def parse(text: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "brief": "",
        "characters": [],
        "character_type": None,
        "targets": [],
        "regional_overrides": {},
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
        "scene_ref_external": None,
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
            put("scene_ref_external", True, token)
        elif cmd in ORIENTATIONS or cmd == "frontview":
            put("orientation", "front" if cmd == "frontview" else cmd, token)
        elif cmd in GENERATION_MODES:
            if cmd not in result["generation_modes"]:
                result["generation_modes"].append(cmd)
        elif cmd in IDENTITY_COMMANDS:
            result["identity_controls"][cmd] = True
            if cmd in {"anatomylock", "proportionlock", "skeletonlock", "volumelock", "nobodyreshape"}:
                result["locks"]["body"] = True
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
            elif key == "charactertype":
                if value.lower() not in {"real", "fictional"}:
                    raise CineLockError(f"Unsupported character type: {value}")
                put("character_type", value.lower(), token)
            elif key == "target":
                for name in registry.regions(value):
                    if name not in result["targets"]:
                        result["targets"].append(name)
            elif key in {"regionref", "exclusive"}:
                region, separator, role = value.partition("=")
                if not separator or not registry.identifier(role) or region.lower() not in registry.REGIONS:
                    raise CineLockError(f"Expected /{key}:region=ROLE, got {token}")
                rule = {"primary": role, "exclusive": key == "exclusive"}
                existing = result["regional_overrides"].setdefault(region.lower(), rule)
                if existing != rule:
                    raise CineLockError(f"Conflicting regional rules for {region}")
            elif key == "canonicalref":
                put("canonical_ref", value, token)
            elif key == "sceneref":
                put("scene_ref", value, token)
                put("scene_ref_external", False, token)
            elif key == "angleanchor" and value.lower() == "nearest":
                put("angle_anchor_mode", "nearest", token)
            elif key in {"angleanchor", "camerarotate", "subjectrotate"}:
                try:
                    degrees = float(value)
                except ValueError as exc:
                    raise CineLockError(
                        f"Angle value must be numeric degrees: {token}"
                    ) from exc
                if not -180 <= degrees <= 180:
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

    if result["targets"] and "refine" not in result["generation_modes"]:
        raise CineLockError("/target requires /refine or /refineonly")
    if len(result["characters"]) > 1 and (
        result["targets"] or result["regional_overrides"] or result["character_type"]
    ):
        raise CineLockError("Use per-character registries for multi-character settings")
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


def _fmt_number(value: float | int) -> str:
    number = float(value)
    return str(int(number)) if number.is_integer() else str(number)


def _regional_instructions(plan: dict[str, Any], parsed: dict[str, Any]) -> list[str]:
    cid = plan["character_id"]
    result = [
        f"Use the assigned references for {cid} ({plan['character_type']}, {plan['lifecycle']}). "
        "Apply each source only to its assigned features. Ignore incidental poses and backgrounds."
    ]
    if plan["character_type"] == "real":
        result.append("Preserve documented traits. Leave unobserved anatomy unverified.")
    else:
        result.append("Use the approved fictional design references. Label any inferred details.")
    for region, data in plan["regions"].items():
        instruction = f"{cid} {region}: use {data['role']}"
        if data["exclusive"]:
            instruction += " exclusively. Never average or substitute other sources for this region"
        result.append(instruction + ".")
    locked = sorted(r for r in plan["regions"] if plan["approval"][r] == "locked")
    if locked:
        result.append(f"Preserve locked regions of {cid}: " + ", ".join(locked) + ".")
    anatomy = plan.get("anatomy")
    if anatomy and parsed["framing"] != "closeup":
        facts = []
        if anatomy.get("body_type"):
            facts.append(anatomy["body_type"].replace("_", " "))
        for key, unit in (("height_cm", "cm"), ("weight_kg", "kg")):
            if anatomy.get(key):
                facts.append(f"{key.split('_')[0]} {anatomy[key]} {unit}")
        for key, value in sorted(anatomy.get("measurements_cm", {}).items()):
            if value is not None:
                facts.append(f"{key.replace('_', ' ')} {value} cm")
        for key, value in anatomy["ratios"].items():
            facts.append(f"{key.replace('_', '-')} ratio {value:g}")
        if facts:
            result.append(
                f"{cid} proportion guide: " + ", ".join(facts) +
                ". The assigned visual reference takes priority over numerical targets."
            )
    return result


def compile_prompt(
    parsed: dict[str, Any],
    characters: list[dict[str, Any]] | None = None,
    brief_override: str | None = None,
    reference_roles: list[str] | None = None,
) -> dict[str, Any]:
    characters = characters or []
    plans, reference_files = registry.resolve_characters(parsed, characters, reference_roles)
    canonical_ref = parsed.get("canonical_ref")
    brief = " ".join(part for part in [brief_override, parsed.get("brief")] if part).strip()
    sentences: list[str] = []

    if {"preserve", "refine"}.intersection(parsed["generation_modes"]):
        sentences.append("Edit the supplied canvas." + (f" Requested change: {brief}." if brief else ""))
    elif brief:
        sentences.append(f"Create a photorealistic cinematic image of this scene: {brief}.")
    else:
        sentences.append("Create a photorealistic cinematic portrait.")

    regional = any(plan["regions"] for plan in plans)
    if not characters and parsed.get("character_type"):
        sentences.append(f"Character type: {parsed['character_type']}.")
    for character, plan in zip(characters, plans):
        cid = plan["character_id"]
        profile = character.get("profile") or {}
        name = profile.get("name") or profile.get("display_name") or cid
        refs = [r for r in reference_files if r["character_id"] == cid]
        identity = [r["role"] for r in refs if r["purpose"] == "identity"]
        if plan["regions"]:
            sentences.extend(_regional_instructions(plan, parsed))
        else:
            sentences.append(
                f"Use the approved identity references for {name} ({', '.join(identity)}). "
                "Preserve the character's design."
            )
        for ref in refs:
            if ref["purpose"] == "pose_outfit":
                sentences.append(f"Use {cid}/{ref['role']} only for pose and wardrobe.")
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
    if any(registry.overlaps("body", target) for target in parsed.get("targets", [])):
        lock_labels["body"] = "body proportions outside the targeted regions"
    for plan in plans:
        preserve = [
            label for key, label in lock_labels.items()
            if plan["locks"].get(key) and not parsed["locks"].get(key)
            and not (key == "expression" and parsed.get("expression"))
        ]
        if preserve:
            sentences.append(f"For {plan['character_id']}, preserve " + ", ".join(preserve) + ".")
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
    if canonical_ref and regional:
        sentences.append("Use the regional assignments as the authority for each visible feature.")
    elif canonical_ref:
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
    for key, instruction in {
        "anatomylock": "Preserve the established anatomy through changes in pose, outfit and viewpoint.",
        "proportionlock": "Keep shoulder, torso, waist, hip and limb proportions consistent.",
        "skeletonlock": "Keep skeletal proportions and joint placement consistent as the pose changes.",
        "volumelock": "Preserve body volume while allowing natural movement and fabric compression.",
        "nobodyreshape": "Do not slim, enlarge, reshape or idealize the body.",
    }.items():
        if controls.get(key):
            sentences.append(instruction)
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
    if parsed.get("targets"):
        sentences.append(
            "Refine only these regions: " + ", ".join(parsed["targets"]) +
            ". Use their assigned references to correct the selected features. "
            "Keep every other region, wardrobe, camera, lighting and background unchanged."
        )
    elif "refine" in modes:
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
    if controls.get("refineonly") and not parsed.get("targets"):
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
            + ("" if parsed.get("scene_ref_external") else f" with role {scene_role}")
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
    if regional and (controls.get("multiviewlock") or parsed.get("angle_anchor_mode")
                     or parsed.get("angle_anchor_degrees") is not None):
        sentences.append("Use the resolved view-specific roles within their assigned regions.")
    elif controls.get("multiviewlock") or parsed.get("angle_anchor_mode") == "nearest":
        sentences.append(
            "Reference-first, prompt-second: prioritize the visual reference matching the "
            "requested camera angle before relying on textual identity instructions."
        )
    if not regional and controls.get("multiviewlock"):
        sentences.append(
            "Multi-view identity anchoring: use the attached front, three-quarter, and "
            "side-angle canonical references together. The front reference anchors identity; "
            "angle-specific references anchor unseen geometry. Do not treat a generated "
            "profile as canonical."
        )
    if not regional and parsed.get("angle_anchor_mode") == "nearest":
        sentences.append(
            "Select the attached canonical reference whose face angle is nearest to the "
            "requested camera angle as the primary geometry anchor, while retaining the "
            "front reference for identity."
        )
    if not regional and parsed.get("angle_anchor_degrees") is not None:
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
    if regional or controls.get("anatomycheck") or parsed["locks"]["body"]:
        capability_notes.append(
            "Region locks and measurements are guidance. Verify visible proportions manually. "
            "Exact dimensions and unchanged pixels require independent evidence."
        )
    if controls.get("referencecheck"):
        capability_notes.append(
            "Selected paths and roles checked locally. Confirm actual attachments before generation."
        )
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
    if controls.get("multiviewlock") and not regional:
        capability_notes.append(
            "Multi-view anchoring requires actual angle-specific references to be attached. "
            "Without an authentic profile reference, classify a generated profile as an "
            "unverified reconstruction rather than strict identity preservation."
        )
    if parsed.get("scene_ref"):
        if parsed.get("scene_ref_external") or not characters:
            capability_notes.append("Attach the scene image manually before generation.")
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

    if controls.get("anatomycheck") or controls.get("identitycheck"):
        post_generation_check.extend([
            "body proportions, posture, skeletal alignment, hands and limb anatomy where visible",
            "silhouette and volume allowing for pose, perspective and fabric compression",
            "mark hidden anatomy and exact dimensions not-verifiable without independent evidence",
        ])
    for plan in plans:
        for region, data in plan["regions"].items():
            action = "preserve lock" if plan["approval"][region] == "locked" else "compare"
            post_generation_check.append(
                f"{plan['character_id']} {region}: {action} against {data['role']}"
            )

    return {
        "character_plans": plans,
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
    output_path = Path(output_file).expanduser().absolute()
    if not output_path.is_file():
        raise CineLockError(f"Output file not found: {output_path}")

    references = []
    for item in compiled.get("reference_files") or []:
        path = Path(str(item["path"])).expanduser().absolute()
        references.append(
            {
                **item,
                "exists": path.is_file(),
                "sha256": _sha256(path) if path.is_file() else None,
            }
        )

    return {
        "manifest_version": VERSION,
        "character_plans": compiled.get("character_plans", []),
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


def _public_registry(character: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in character.items() if not key.startswith("_")}


def _open_export(path: str, flags: int) -> int:
    """Restrict access at creation on POSIX and preserve the exclusive open flags."""
    return os.open(path, flags, 0o600)


def export_package(character: dict[str, Any], destination: str | Path) -> dict[str, Any]:
    """Build an unencrypted local ZIP with the mapped source assets only."""
    if not registry.modern(character):
        raise CineLockError("Export requires a 1.7.0 registry")
    compiled = compile_prompt(parse("/strictidentity /referencecheck /anatomycheck"), [character])
    portable = _public_registry(character)
    mapping = character["regional_references"]
    roles = {r for rule in mapping.values() for r in [rule["primary"], *rule.get("supporting", [])]}
    index = {i["role"]: i for i in registry.reference_items(character)}
    entries, assets = [], {}
    for role in sorted(roles):
        item = index[role]
        path = registry.asset_path(character, item)
        if not path.is_file() or path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".avif"}:
            raise CineLockError(f"Missing or unsupported package image for {role}")
        name = f"references/{len(entries) + 1:02d}-{role}{path.suffix.lower()}"
        assets[name] = path
        entries.append({**item, "path": name})
    portable["references"] = entries
    manifest = {
        "package_version": VERSION, "character_id": character["character_id"],
        "identity_version": character["identity_version"], "lifecycle": character["lifecycle"],
        "files": {},
    }

    def encode(data):
        return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"

    guide = "\n".join(f"{item['role']} = {item['path']}" for item in entries)
    documents = {
        "identity.json": encode(portable),
        "reference-map.json": encode(mapping),
        "prompt.txt": guide + "\n\n" + compiled["prompt"] + "\n",
        "README.md": (
            "# CineLock character package\n\n"
            "This ZIP is unencrypted. Review images and metadata before sharing. "
            "Keep the folder layout intact.\n\n"
            "For a text agent, attach the named images, paste prompt.txt and describe your shot. "
            "If an exclusive source is unavailable for a visible region, report it and stop. "
            "Use identity.json with CineLock for shot-specific selection and review. "
            "Reference-map.json is a snapshot of the mapping. Review all results manually.\n"
        ),
    }
    output = Path(destination).expanduser()
    with open(output, "xb", opener=_open_export) as stream:
        try:
            with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for name, value in documents.items():
                    data = value.encode("utf-8")
                    archive.writestr(name, data)
                    manifest["files"][name] = hashlib.sha256(data).hexdigest()
                for name, path in assets.items():
                    digest = hashlib.sha256()
                    with path.open("rb") as source, archive.open(name, "w") as target:
                        for chunk in iter(lambda: source.read(1024 * 1024), b""):
                            target.write(chunk)
                            digest.update(chunk)
                    manifest["files"][name] = digest.hexdigest()
                archive.writestr("manifest.json", encode(manifest))
        except Exception:
            stream.close()
            output.unlink(missing_ok=True)
            raise
    return manifest


def _write_review(character: dict[str, Any], out: str | None) -> None:
    updated = _public_registry(character)
    if out:
        destination = Path(out).expanduser()
        if destination.parent.resolve() != Path(character["_registry_path"]).parent:
            updated["references"] = [
                {**item, "path": os.path.relpath(registry.asset_path(character, item), destination.parent)}
                for item in registry.reference_items(character)
            ]
    payload = json.dumps(updated, indent=2, ensure_ascii=False, allow_nan=False)
    if out:
        with destination.open("x", encoding="utf-8") as stream:
            stream.write(payload + "\n")
        print(destination)
    else:
        print(payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CineLock local DSL tools")
    parser.add_argument("--version", action="version", version=VERSION)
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

    review_parser = subparsers.add_parser("review", help="Record an explicit human decision on a copy")
    review_parser.add_argument("character_file")
    review_parser.add_argument("--stage", choices=tuple(registry.TRANSITIONS))
    review_parser.add_argument("--lock", type=registry.regions, action="extend", default=[])
    review_parser.add_argument("--reopen", type=registry.regions, action="extend", default=[])
    review_parser.add_argument("--out", help="New JSON file (default: stdout)")

    export_parser = subparsers.add_parser("export", help="Export mapped references in an unencrypted local ZIP")
    export_parser.add_argument("character_file")
    export_parser.add_argument("--out", required=True, help="New ZIP file")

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
        elif args.command == "review":
            updated = review_character(
                load_character(args.character_file), stage=args.stage,
                lock=tuple(args.lock), reopen=tuple(args.reopen),
            )
            _write_review(updated, args.out)
        elif args.command == "export":
            export_package(load_character(args.character_file), args.out)
            print(args.out)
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
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(text + "\n", encoding="utf-8")
                print(str(out_path))
            else:
                print(text)
    except (CineLockError, OSError) as exc:
        print(f"cinelock: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
