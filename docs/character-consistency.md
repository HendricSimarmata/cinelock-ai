# Character Consistency

## Canonical identity

- Maintain one approved identity version per character at a time.
- Store original references separately from derived reference sheets, scene outputs, and rejected attempts.
- Treat a reference sheet as a supplement to original photographs, not as a replacement for them.
- Never silently replace a canonical reference with a generated image. A generated reference becomes canonical only after explicit user approval.
- Version wardrobe separately from identity when the outfit changes but the person does not.
- Mark unknown age, height, and measurements as null. Do not invent them from a photograph. Fictional design attributes may be recorded only when explicitly approved.

## Reference set

Collect these views when available and relevant to the planned shots.

- Frontal face in clear light.
- Three-quarter face from each side that will appear on camera.
- Profile when profile shots are planned.
- Full body with feet visible.
- Wardrobe, materials, colors, seams, and accessories.
- Back view and turnaround when movement or video is planned.
- Neutral expression, expression range, and talking mouth shapes when dialogue or video is planned.
- Pose references when a specific pose must repeat across shots.

Match scale and lighting across turnaround panels so proportions can be compared. Keep multi-panel identity sheets to a few large panels. Small or profile faces in a crowded sheet are pose or outfit reference only unless the user approved that exact panel as identity reference.

## Lock hierarchy

- Identity covers facial geometry, eye shape and spacing, brows, nose, lips, jawline, ears, hairline, skin tone, hair, distinctive features, and approved body proportions.
- Wardrobe covers clothing items, materials, colors, fit, and placement.
- Accessories cover each item and where it sits.
- Expression is locked by default under `/characterlock` and changes only through an explicit shot override or a new approved version.
- Transient details in a reference, such as tiredness, unkempt hair, or a temporary blemish, do not carry into new scenes unless the user asks for them.
- The goal is not a similar-looking person. Generate the referenced character in a different scene, with identity invariant while only user-requested camera, lighting, pose, expression, wardrobe, and environment attributes change.
- Strict identity controls preserve facial geometry, natural asymmetry, skin texture, and apparent age, and forbid beautification, idealization, reshaping, symmetrization, and generic face reconstruction.
- Instruction priority is P0 identity, P1 continuity, P2 user-directed changes, P3 cinematography, and P4 aesthetics. Cinematic quality must never override character identity.
- These controls are semantic prompt instructions, not native provider face locking. If a provider cannot guarantee exact identity preservation, say so plainly and report observed drift instead of claiming consistency.
- Distinguish Generation Mode (`/generate`, a new scene from references, higher drift risk) from Preservation Mode (`/preserve` and `/refine`, reference-guided editing of an existing canvas while preserving everything not explicitly requested to change). Prefer preservation/refinement for micro-level facial drift when the provider supports editing.
- Micro-level locks cover eyelid contours, eye openness and gaze, spatial relationships between features, nose bridge, nostril contours, nose tip, lip and smile characteristics, visible dental characteristics, cheek contour, jaw-to-chin transition, asymmetry, and authentic skin texture.
- `/preservepixels` is backend-dependent. Claim unchanged pixels only with actual masked or pixel-preserving editing support and verification.
- Separate Character Consistency, Expression Consistency, Scene Consistency, and Shot Continuity during review. A generated output may serve as a scene reference for environment, props, wardrobe context, and lighting, but never silently replaces the original canonical identity reference; repeated promotion causes cumulative drift.
- For multi-angle tests, keep the canonical reference as identity source and the prior approved shot as scene/continuity reference, changing only the requested orientation or camera angle.
- Cross-View Identity Drift is a single-view anchoring limitation. Use angle-specific canonical references where supported, distinguish camera rotation from subject rotation, avoid inventing unseen structures or accessories, and classify generated profiles without authentic profile references as unverified reconstructions.
- Reference-first, prompt-second: choose the nearest-angle visual reference before relying on text. Record provenance as original photograph/canonical, non-generative crop/canonical supporting, AI-enhanced photograph/derived, approved AI generation/approved production, or unapproved AI generation/unverified. Generative zoom-ins are reconstructions, not original facts.

## Registry entry

A registry entry lives at `characters/<character_id>/identity.json`. It records the character identifier, identity version, wardrobe version, profile fields that are actually known, reference roles with workspace-relative paths, approval status per reference, locks, allowed variations, and likeness notes. It points to approved files instead of copying private photographs into the skill folder.

## Generation order

1. Ingest original references and check quality, visibility, and usage permission.
2. Build or repair the reference sheet when no approved reference covers the planned angle or expression.
3. Select the canonical identity and wardrobe versions for the shot.
4. Parse the DSL and negotiate provider capability.
5. Attach canonical references, prioritizing face and visible features when reference count is limited.
6. Generate a candidate and compare it against canonical assets, not only against the previous output.
7. Correct the smallest failing attribute or region, within the attempts the user authorized.
8. Obtain approval or report unresolved deviations, then save the selected output and manifest.
9. For video, start from an approved keyframe and check temporal consistency across available frames.

## Regional decisions in v1.7.0

Follow [regional approval](regional-approval.md) for typed registries. Use one character type per registry and preserve source provenance. A fictional character can have an approved synthetic design reference while individual regions are still being calibrated. Review only the requested regions, compare all visible locked regions for drift, and keep all unaffected approvals. Store a changed final design under a new identity version.
