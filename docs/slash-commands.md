# CineLock Slash Commands

Commands are case-insensitive for command names. Preserve case in identifiers and quoted values. A brief may be mixed with commands in one message. Unknown commands are reported, never silently discarded.

## Character and locks

- `/character:CHR-001` selects a canonical character. Repeat the command for a multi-character shot, for example `/character:CHR-001 /character:CHR-002`.
- `/characterlock` enables identity, wardrobe, accessory, and expression locks.
- `/keepidentity` preserves face, skin tone, hair, and approved body proportions.
- `/keepface` preserves facial structure and distinctive features.
- `/keephair` preserves hairstyle and hair color.
- `/keepbody` preserves approved body proportions.
- `/keepoutfit` preserves approved clothing, materials, colors, and placement.
- `/keepaccessories` preserves accessories and their placement.
- `/keepexpression` preserves the reference expression.
- `/expression:happy` overrides expression for this shot only. It may override the expression part of `/characterlock`, but it conflicts with an explicit `/keepexpression` unless the requested expression is the locked one.

## Strict identity controls (v1.1.0)

These are semantic instructions interpreted by this skill, not a native provider face lock and not a guarantee of exact identity preservation. Their effectiveness must be tested per provider, and evaluation is visual unless a lawful, consented measurement method is explicitly chosen.

- `/canonicalref` treats the attached primary reference as the invariant visual identity source. `/canonicalref:<role>` names the registry role, for example `/canonicalref:clear_front_portrait`; that role must actually be attached.
- `/strictidentity` prioritizes identity over aesthetics and enables face, skin-tone, hair, and body locks.
- `/facegeometrylock` preserves face width and length, cheek volume, jawline, chin, eye shape and openness, eye spacing, brows, nose structure, lips, and smile shape.
- `/keepasymmetry` preserves natural facial and hair asymmetry.
- `/keepskintexture` preserves natural skin texture and fine facial detail instead of beauty-filter smoothing.
- `/keepage` preserves apparent age.
- `/nobeautify` forbids beautifying, idealizing, slimming, reshaping, symmetrizing, or generically reconstructing the face.
- `/nofacedrift` instructs the provider to prevent identity drift and to let identity win over scene aesthetics.
- `/identitycheck` requires a post-generation comparison against the canonical reference, reported as pass, fail, or not-verifiable per criterion before the result is finalized.
- When `/canonicalref` and `/keepoutfit` are combined, the visible clothing in the canonical reference is preserved, including color, material, texture, fit, and placement, unless the brief explicitly requests a wardrobe change.

## Generation and preservation modes (v1.2.0)

Micro-Level Facial Drift is the remaining subtle mismatch in eyelid contours, eye openness and gaze, smile curvature and mouth corners, visible teeth, cheek volume and smiling contour, jaw-to-chin transition, natural asymmetry, nose bridge, nostril contours, nose tip, and spatial relationships between facial features. Golden-hour lighting can also change how facial structure is perceived. This is visual observation, not biometric identity verification.

- `/generate` is Generation Mode: create a new scene from the character reference. It carries higher micro-detail drift risk.
- `/preserve` is Preservation Mode: edit a specific part of an existing canvas while preserving the current environment, wardrobe, lighting, composition, and every attribute not explicitly requested to change.
- `/refine` is Refinement Mode: perform micro-level facial refinement rather than general character reconstruction, changing only details that deviate from the canonical reference.
- `/preserve` and `/refine` may combine. `/generate` conflicts with `/preserve`, `/refine`, `/refineonly`, and `/preservepixels`.
- `/microfacelock` preserves micro facial details, including eyelids, gaze, feature spacing, nose bridge, nostrils, nose tip, lips, smile corners, teeth, cheek contour, jaw transition, asymmetry, and skin texture.
- `/smilelock` preserves lip curvature, mouth corners, smile width, and smile characteristics.
- `/eyelock` preserves eyelid shape, eye openness, iris placement, gaze, and eye-brow relationships.
- `/dentallock` preserves visible teeth shape, alignment, spacing, edges, and natural dental characteristics without whitening or idealizing.
- `/noreinterpret` forbids reinterpreting, normalizing, beautifying, or idealizing facial features.
- `/refineonly` corrects only named or visibly deviating details and implies `/refine`.
- `/preservepixels` requests preservation of pixels outside the edited region only when the backend supports masked or pixel-preserving editing. Otherwise it is a semantic instruction to minimize unrequested changes, and unchanged pixels must not be claimed.

## Multi-angle and scene continuity (v1.3.0)

Evaluate four consistency types separately:

- Character Consistency: visual character characteristics.
- Expression Consistency: expression and smile characteristics.
- Scene Consistency: environment, props, and lighting.
- Shot Continuity: continuity between shots.

The original approved reference remains the canonical identity reference. A generated scene image may be a scene reference, but it must not replace the canonical reference without explicit user approval; repeatedly promoting generated outputs causes cumulative drift. Do not over-refine one image when the next useful test is camera-angle robustness.

- `/sceneref` requests a manually supplied scene. With a loaded registry, `/sceneref:<role>` selects a separate scene attachment. Use `/sceneref:ID:role` to disambiguate shared names. See [scene references](regional-approval.md#scene-references).
- `/keepscene` preserves environment, props, wardrobe context, lighting direction, and spatial relationships.
- `/continuity` preserves character, expression, scene, wardrobe, accessories, props, lighting, and screen direction across shots.
- `/front`, `/threequarter`, and `/sideprofile` set subject orientation independently of camera height. Conflicting orientations need clarification.
- Multi-angle test example: `/character:CHR-001 /canonicalref:clear_front_portrait /sceneref:scene-001 /characterlock /strictidentity /continuity /keepoutfit /keepaccessories /keepscene /lensa85mm /f1.4 /sideprofile /softlight /cinematic /nobeautify /identitycheck`.

## Cross-view identity anchoring (v1.4.0)

Cross-View Identity Drift occurs when visual characteristics shift as viewpoint changes, especially from a frontal reference to an extreme side profile. A frontal reference does not fully show three-dimensional profile geometry, so the model must infer unseen structure. Wardrobe, hair color, environment, props, lighting, and viewpoint can pass while side-face geometry remains unvalidated and accessories appear without approval.

Prompt Engineering controls instructions; Reference Anchoring controls visual sources; Multi-View Anchoring helps preserve geometry across angles; Identity Conditioning helps only on backends that support it. Improving visual source data matters more than endlessly adding slash commands. Ideally Character DNA includes authentic front, 45-degree left/right, and 90-degree left/right references.

- `/multiviewlock` uses front, three-quarter, and side-angle canonical references together.
- `/angleanchor:<degrees>` prioritizes the canonical reference closest to that angle for geometry while retaining the front reference for identity.
- `/geometrylock` preserves facial geometry across viewpoint transformation.
- `/viewconsistency` evaluates cross-view continuity and labels profiles without authentic angle references as unverified reconstructions.
- `/camerarotate:<degrees>` moves the camera around the subject.
- `/subjectrotate:<degrees>` turns the character while keeping camera position. It conflicts with `/camerarotate` in one command set.
- `/noinvent` forbids invented or idealized unseen structures, accessories, and details.
- Never promote an unverified generated profile into a canonical identity reference. These commands remain DSL instructions, not native Muse features.
- Adaptive anchoring (v1.4.1): **Reference-first, prompt-second.** Prioritize the visual reference matching the requested camera angle before textual instructions. `/angleanchor:nearest` selects the attached canonical reference whose face angle is nearest the requested camera angle as the primary geometry anchor; it conflicts with a numeric `/angleanchor`.
- Reference provenance: original photograph = canonical reference; non-generative crop = canonical supporting reference; AI-enhanced photograph = derived reference; approved AI generation = approved production reference; unapproved AI generation = unverified reference. A generative zoom-in is reconstruction, not pure pixel enlargement. Never treat AI-reconstructed detail as original character fact.
- Signature Expression & Perceptual Consistency (v1.6.0): `/signatureexpression` preserves familiar smile openness, visible teeth, cheek lift, eye warmth, and lip contours across angles. `/expressionfirst` and `/perceptualcheck` apply the diagnostic order expression → pose/viewing angle → lighting/perspective → facial geometry only if necessary.

## Camera and framing

- `/lensa14mm`, `/lensa24mm`, `/lensa35mm`, `/lensa50mm`, `/lensa85mm`, `/lensa135mm`, and `/lensa200mm` request a simulated full-frame-equivalent focal-length appearance. Other positive values are accepted.
- `/f1.4`, `/f2.8`, and similar positive values request a simulated aperture and depth-of-field appearance.
- `/iso100` and similar positive values request a clean photographic appearance at that sensitivity level. ISO is a visual request unless a provider exposes a real control.
- `/fisheye8mm` requests fisheye projection.
- `/macro100mm` requests macro close-up optics.
- `/fullbody` frames the entire body including feet, with margin.
- `/mediumshot` frames a medium shot.
- `/closeup` frames a close-up.
- `/eyelevel` places the camera at eye level.
- `/lowangle` places the camera below the subject, looking upward.
- `/topdown` places the camera above the subject, looking downward.

## Light, environment, and treatment

- `/softlight` requests diffused lighting.
- `/goldenhour` requests warm low-angle sunlight.
- `/neonlight` requests neon-inspired lighting.
- `/night` sets a night environment.
- `/rain` adds rain. It may combine with `/night`.
- `/cinematic` requests cinematic composition and tonal treatment.
- `/filmgrain` requests intentional film-like grain.

## Output and continuity

- `/4k` requests 4K-class output when the provider supports it. The actual saved dimensions must be checked and disclosed.
- `/16:9`, `/9:16`, `/4:5`, `/1:1`, `/3:4`, `/4:3`, and `/21:9` set the aspect ratio. Other positive ratios are accepted by the local parser, subject to provider support.
- `/scene:SC003` sets the scene identifier.
- `/shot:SH007` sets the shot identifier.
- `/continuity` loads approved scene and shot continuity state when a matching record exists.

## Precedence

Platform safety and actual provider capability come first. Within a shot, instruction priority is P0 character identity and facial geometry; P1 character continuity such as hair, body, wardrobe, and accessories; P2 user-directed pose, expression, and environment changes; P3 cinematography; P4 visual aesthetics. Cinematic quality must never override character identity. Modify only attributes explicitly requested by the user. A shot-specific override changes only its named attribute. Locks override aesthetic defaults. A specific command overrides a preset. Contradictory commands in one category need clarification when the difference matters, including two framing commands, two camera angles, two aspect ratios, two focal lengths, or golden hour combined with night.

## Example

```text
CHR-001 smiles in a garden in the late afternoon /character:CHR-001 /characterlock /expression:happy /lensa85mm /f1.4 /iso100 /mediumshot /eyelevel /goldenhour /cinematic /4:5
```

Strict identity test:

```text
Garden portrait /character:CHR-001 /canonicalref:clear_front_portrait /characterlock /strictidentity /facegeometrylock /keepasymmetry /keepskintexture /keepage /nobeautify /nofacedrift /keepoutfit /lensa85mm /f1.4 /iso100 /eyelevel /goldenhour /cinematic /4:5 /identitycheck
```

Micro-level refinement:

```text
/character:CHR-001 /canonicalref:clear_front_portrait /characterlock /strictidentity /microfacelock /smilelock /eyelock /dentallock /keepasymmetry /nobeautify /noreinterpret /preserve /refine /refineonly /preservepixels /identitycheck
```

For a couple shot:

```text
Two characters walk together /character:CHR-001 /character:CHR-002 /keepidentity /lensa35mm /f2.8 /fullbody /eyelevel /softlight /cinematic /16:9
```

## Regional reference priority and approval (v1.7.0)

See [regional lock inheritance](regional-approval.md#regional-lock-inheritance) for parent and child protection. The [registry and lifecycle contract](regional-approval.md) covers source selection, migration and worked examples.

| Command | Effect |
| --- | --- |
| `/charactertype:real`, `/charactertype:fictional` | Declare intent in prompt-only mode or assert the type of one loaded registry. |
| `/anatomylock`, `/proportionlock`, `/skeletonlock`, `/volumelock` | Enable the body lock with a specific preservation instruction. |
| `/nobodyreshape` | Avoid automatic slimming, reshaping, enlargement or idealization. |
| `/regionref:waist=REF-05` | Use a shot-specific role on one mapped region. |
| `/exclusive:chest=REF-01` | Use one role exclusively for a mapped region. A conflicting existing exclusive mapping fails. |
| `/refineonly /target:waist,hips` | Edit only the named unlocked regions. A target needs refinement mode and a loaded registry. |
| `/preservelocked` | Require a regional registry. Region locks apply automatically even if this flag is omitted. |
| `/referencecheck` | Check locally selected references at compile time. Confirm provider attachments separately. |
| `/anatomycheck` | Include anatomical review criteria and verification limits. |

When any region is locked, refinement needs explicit targets. Use the local `review` command to record a human decision. Slash commands never approve or reopen regions.
