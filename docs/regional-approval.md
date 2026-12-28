# Regional reference priority and approval in CineLock 1.7.0

Use this contract for both real people and fictional characters. A reference assignment answers which image should guide a feature. A regional lock records a human decision to preserve the feature. A production manifest records the result of one shot. Each decision has its own scope.

## Start with a character

Use Python 3.10 or newer. Copy [the fictional example](../examples/fictional.example.json) or [the real example](../examples/real.example.json) into a private character directory. The example decisions illustrate a workflow and carry no approval for your own character. Replace the ID, decisions, declared sources, paths and design values. The examples ship without images. Full validation reports missing files until you supply them.

For the fictional example, the five filenames are `torso.jpg`, `eyes.jpg`, `profile.jpg`, `smile.jpg` and `front.jpg` under a sibling `references/` directory. The following commands assume a local registry at `characters/DEMO-001/identity.json` with those files available.

```bash
python3 src/cinelock.py validate characters/DEMO-001/identity.json
python3 src/cinelock.py compile --character-file characters/DEMO-001/identity.json \
  "/character:DEMO-001 /refineonly /target:waist,hips /preservelocked /anatomycheck"
```

Inspect `character_plans`, `reference_files`, `prompt` and `post_generation_check`. Supply the selected assets and an edit canvas to an editing provider yourself. For this example, face and chest are already locked. A waist and hip revision succeeds. Targeting chest or replacing its exclusive REF-01 fails before prompt generation.

## Registry contract

| Field | Meaning |
| --- | --- |
| `schema_version` | Use `1.7.0` for the current format. |
| `character_id`, `identity_version` | Identify the character and its design revision. Wardrobe versions are independent. |
| `character_type` | Use `real` for documented likeness or `fictional` for an original design. |
| `references` | Array of role objects or object keyed by role. Supply a unique role, file path, status, provenance type and reference status per asset. |
| `regional_references` | Map each region to a primary role and optionally an ordered supporting list or an exclusive flag. |
| `approval` | Map exactly the same regions to `pending`, `calibrating` or `locked`. |
| `lifecycle` | Record the character stage independently from per-region decisions. |
| `anatomy` | Optional body type, sourced measurements and design attributes. |
| `locks` | Optional conventional shot defaults for face, skin tone, hair, body, outfit, accessories and expression. |

Use registry-relative image paths for portability. The CLI reads a relative registry path from the working directory first. Older registries retain home-relative lookup as a fallback. The original array and object encodings both undergo validation. Legacy records can continue using the older DSL without a type. To migrate, choose the type and add the new fields explicitly. Keep legacy `approval_status` only if it matches the stage, using `draft` before final approval and `locked` thereafter.

### Sources and measurements

Both types allow approved or locked original photographs and non-generative crops. A fictional design can also use an explicitly approved AI generation as a design reference. Its provenance remains `approved_ai_generation` with `approved_production_reference` status. An unapproved image, AI-enhanced reconstruction or pose-only reference cannot supply identity. Keep scene roles separate. Select a trusted registry and confirm usage permission before working with local assets.

For a real person, use `measured` or `user_provided` as the measurement source. Leave unknown values null. For a fictional design use `fictional_design` or `user_provided`. Positive numeric values are accepted in `height_cm`, `weight_kg` and `measurements_cm`. The last object accepts bust, underbust, waist, hips, shoulder_width, upper_arm, thigh, calf, neck and inseam. The compiler derives waist-to-hip and bust-to-hip ratios from supplied numbers. Never infer measurements of a real person from a photograph.

Supported regions include face, eyes, brows, nose, lips, jaw, chin, facial_profile, ears, hair, skin, smile, eyewear, body, neck, shoulders, arms, hands, chest, waist, abdomen, hips, thighs, legs, calves and feet. A lock on face protects its mapped geometry including eyes and facial profile. Smile, hair, skin and eyewear have separate decisions. Body covers its anatomical subregions and legs cover thighs and calves. A broad edit that would touch a locked child fails as well.

### Source selection

1. Scope roles by character. When a role name is ambiguous, use `--reference-role ID:role`. Multi-character shots take their type and mappings from each registry. A single-character override cannot silently affect another character.
2. Respect existing locks and exclusive sources. A shot can narrow a selection or redirect an unlocked non-exclusive region. A region outside the target list keeps its assigned source. A shot never changes the saved registry.
3. A face close-up omits body roles and measurements. Other framing requests conservatively consider every mapped region. An explicit body target conflicts with a close-up.
4. Intersect available files with the allowed roles. An exclusive mapping takes its primary alone. Missing that source for a visible region stops compilation. A non-exclusive mapping uses its primary followed by supporting roles in order. A region with no usable source fails.
5. On facial geometry subregions, an angle anchor may select among eligible sources with `angle_degrees`. Nearest orientation uses unsigned 0, 45 or 90 degrees. A numeric angle uses signed circular distance. Ties keep declared order. The face identity role and exclusive assignments retain priority.
6. The assigned visual reference takes precedence over conflicting numeric targets under `visual_first`. The output records each selected role and reason. The provider still controls how strongly it uses each image.

## Human review

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> calibrating
    calibrating --> validating
    validating --> calibrating
    validating --> locked
    locked --> production
```

Start a new character in `draft` with all mapped regions pending. During calibration and validation a reviewer may lock individual regions or explicitly reopen them for calibration. Review is a local declaration by the operator. Only record decisions the reviewer has actually made. The command checks the primary file before locking. Final locking requires all declared regions to be locked. A locked version can advance to production. For a design change after that point, create a new identity version and keep the approved version intact.

After the reviewer accepts both remaining regions in the fictional example, record each step as a separate file.

```bash
cd characters/DEMO-001
python3 ../../src/cinelock.py review identity.json --lock waist,hips --out reviewed.json
python3 ../../src/cinelock.py review reviewed.json --stage validating --out validating.json
python3 ../../src/cinelock.py review validating.json --stage locked --out locked.json
python3 ../../src/cinelock.py review locked.json --stage production --out production.json
```

If the waist needs more work during validation, branch from `validating.json` with the following command.

```bash
python3 ../../src/cinelock.py review validating.json --stage calibrating --reopen waist --out revision.json
```

Omitting `--out` prints a proposed registry to stdout. Review and export refuse to overwrite an existing destination. The JSON files remain user-editable. Archive the accepted renders and registries separately if you need evidence of approval.

## Portability and review limits

Run this from the repository root to create a private character package.

```bash
python3 src/cinelock.py export characters/DEMO-001/production.json --out DEMO-001.zip
```

The ZIP contains a rewritten `identity.json`, `reference-map.json`, a text prompt, a README, mapped primary and supporting images and a SHA-256 inventory in `manifest.json`. Supported image extensions are PNG, JPEG, WebP and AVIF. Unpack the ZIP and run `validate` against the included registry to check the paths again. Check all included images, metadata and notes before sharing. Keep references and private packages out of Git.

These tools only select files and compile instructions. They cannot verify the contents of an image, enforce a provider mask or measure a generated body. Check visible features against their assigned sources and report pass, fail or not-verifiable for each. A successful compilation, exported package or shot approval never advances the lifecycle.
