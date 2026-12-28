# CineLock Cinematic Production

## Interpret the request

- Treat CineLock slash commands as visual instructions for this skill, not as native platform commands, and read [slash-commands.md](../docs/slash-commands.md) before interpreting a command set you have not already resolved in the current task.

- Parse mixed briefs and commands with `python3 src/cinelock.py parse "<brief and commands>"` when commands are present, and report unknown or conflicting commands instead of silently dropping or resolving them.

- Ask for clarification when a conflict changes the shot materially, such as two framing commands, two aspect ratios, or an explicit expression lock combined with a different expression override.

- Apply a shot-specific override only to the named attribute, and never mutate a canonical identity, wardrobe version, or reference set as a side effect of one shot.
- For strict identity work, use the v1.1.0 controls `/canonicalref[:<role>]`, `/strictidentity`, `/facegeometrylock`, `/keepasymmetry`, `/keepskintexture`, `/keepage`, `/nobeautify`, `/nofacedrift`, and `/identitycheck`. Treat them as semantic instructions, not native provider face locking or an exact-identity guarantee. Priority is P0 identity, P1 continuity, P2 user-directed changes, P3 cinematography, P4 aesthetics; cinematic quality must never override character identity.
- CineLock v1.2.0 distinguishes Generation Mode (`/generate`) from Preservation/Refinement Mode (`/preserve`, `/refine`) and adds `/microfacelock`, `/smilelock`, `/eyelock`, `/dentallock`, `/noreinterpret`, `/refineonly`, and `/preservepixels` for micro-level facial drift. Prefer reference-guided preservation editing over full regeneration for subtle facial corrections when supported. `/preservepixels` is backend-dependent; never claim unchanged pixels without actual masked or pixel-preserving support and verification.
- CineLock v1.3.0 adds Multi-Angle Character & Scene Continuity with `/sceneref[:<role>]`, `/keepscene`, `/front`, `/threequarter`, and `/sideprofile`. Evaluate Character, Expression, Scene, and Shot Continuity separately. A generated output may be a scene reference but must not replace the original canonical identity reference without explicit approval, to avoid cumulative drift.
- CineLock v1.4.0 addresses Cross-View Identity Drift with `/multiviewlock`, `/angleanchor:<degrees>`, `/geometrylock`, `/viewconsistency`, `/camerarotate:<degrees>`, `/subjectrotate:<degrees>`, and `/noinvent`. Use authentic angle-specific references where available; without one, classify a generated profile as an unverified reconstruction and never promote it to canonical status.
- CineLock v1.4.1 adds Adaptive Multi-View Reference Anchoring: reference-first, prompt-second; `/angleanchor:nearest`; and provenance statuses distinguishing original photographs, non-generative crops, AI-enhanced photographs, approved AI generations, and unapproved AI generations. Never treat AI-reconstructed detail, including generative zoom-ins, as original character fact.
- CineLock v1.6.0 adds Signature Expression & Perceptual Consistency with `/signatureexpression`, `/expressionfirst`, and `/perceptualcheck`. Distinguish physical consistency from expression familiarity. When the user reports perceptual mismatch, check expression first, then pose/viewing angle, then lighting/perspective, and refine facial geometry only when necessary; do not reconstruct the face when expression alone may explain the mismatch.

- Read [character-consistency.md](../docs/character-consistency.md) before selecting references, and read [cinematography.md](../docs/cinematography.md) before translating lens, aperture, framing, lighting, or aspect-ratio commands into a prompt.

- Read [specification.md](../docs/specification.md) when the user asks about the framework itself, proposes a change to it, or gives a command whose meaning the shorter references do not settle.

## Apply regional approval (v1.7.0)

- Read [regional approval](../docs/regional-approval.md) before working with typed registries. Preserve each character's recorded type and provenance. Use confirmed measurements for real people and explicitly authorized design values for fictional characters.
- Keep role selection, partial approvals, lifecycle stage and individual shot approval separate. Respect exclusive mappings and check every selected attachment. Report a missing exclusive source for a visible region before generating.
- Use `/refineonly /target:waist,hips /preservelocked` for targeted changes with a loaded registry. Reject edits that touch locked areas. Never assume an edit mask or exact measurements from prompt text.
- Store a review decision only after explicit reviewer approval. Use `review` with a fresh output file and keep final identity versions intact. Export packages locally only on request. Confirm which assets are included before any sharing.

## Load characters and continuity

- Load each selected character from `characters/<character_id>/identity.json` when that registry entry exists, and verify that every reference path you plan to use still exists before generating.

- Read the approved reference notes for a known person before generating that person, and use a consistent-character-media workflow together with this skill whenever likeness to a known person or established character is the point.

- Treat only user-approved or user-locked references as canonical, keep original photographs separate from derived sheets and scene outputs, and promote a generated image to canonical status only after explicit user approval.

- Prioritize the face reference and the references that show the body parts, wardrobe, and accessories visible in the requested shot when a provider limits the number of reference images.

- Distinguish observed reference details from inferred details for unseen body parts, clothing, and footwear, ask when a missing detail is continuity-critical, and otherwise use a conservative default and disclose it.

- Load the matching continuity record from `continuity/` when the user gives `/continuity` with a scene or shot identifier, and say plainly when no such record exists instead of inventing prior state.

- Record intentional continuity changes in the scene record, including identity and wardrobe versions, hairstyle, props and handedness, expression, blocking, screen direction, camera setup, lighting direction, time of day, environment, and color treatment.

## Compile and generate

- Compile a provider-ready prompt with `python3 src/cinelock.py compile --brief "<scene brief>" "<commands>"` when a compiled prompt is the deliverable or when the selected provider accepts a composed prompt.

- Add `--character-file characters/<character_id>/identity.json` once per selected character when compiling, so the compiler can name the canonical reference roles and locks without copying private reference files into the skill.

- Use `--reference-role <role>` to limit the available set, qualifying ambiguous roles with `ID:role`. Attach the selected `reference_files` and verify the actual provider inputs before building the shot manifest.

- Negotiate capabilities before generating, and state which requested controls are real provider controls, which are visual simulations in prose, and which are unsupported.

- Simulate focal length, aperture, ISO, and film grain visually unless the provider exposes a genuine control, and never claim actual camera metadata, a seed, a mask, identity conditioning, or 4K output was applied when the provider did not expose or confirm it.

- Use the selected image or video provider, pass the selected canonical references with the request, and follow that provider's own prompt rules.

- Make and get approval for a still keyframe before turning a character scene into video unless the user explicitly asks to go straight to video, and check video frames for flicker, facial drift, prop persistence, and motion continuity when frames are available to inspect.

- Return the compiled prompt and the exact limitation when visual generation is unavailable, instead of pretending that an image or video was generated.

- Limit correction attempts to what the user authorized, change one failing attribute or region at a time, and pause for the user's verdict after repeated identity drift on the same scene.

## Review and record

- Read [quality-control.md](../docs/quality-control.md) before reviewing a result, compare the candidate against the canonical references rather than only against the previous output, and mark each criterion pass, fail, or not-verifiable.

- Present every generated result as a candidate for the user's verdict, name material identity, wardrobe, accessory, anatomy, framing, or continuity drift you can already see, and never convert an uncalibrated similarity impression into an accuracy percentage.

- Verify the actual output dimensions from the saved file when resolution or aspect ratio matters, and disclose the actual size when a requested 4K-class result was not delivered.

- Save a manifest under `manifests/` for an approved production shot, recording the provider and model when known, reference paths and hashes, character and wardrobe versions, normalized commands, compiled prompt, actual dimensions, any provider-supplied seed or generation identifier, review results, and approval status.

- Keep secrets, credentials, biometric templates, and unnecessary personal data out of registries, manifests, prompts, and public repositories, and do not use biometric processing by default.

- Delete rejected or unused generated versions only under the user's instruction or standing cleanup rule, and never delete an approved canonical reference or an original user photograph while cleaning up attempts.

## Alternatives for better results

- Offer a closer framing with faces toward the camera when a wide or profile shot keeps hiding or breaking likeness, and let the user choose between fidelity and the original composition.

- Offer a reference-sheet repair before more scene attempts when the same face drifts across providers or shots, since a stronger canonical reference usually helps more than another prompt revision.

- Offer a prompt-only compile when the user wants to test the same shot in another provider, and keep the normalized commands and manifest fields identical so the comparison stays fair.
