# Quality Control

## Review criteria

Mark each criterion pass, fail, or not-verifiable. Compare against canonical references, not only against the immediately preceding output.

- Face geometry and proportions.
- Eyes, brows, nose, lips, ears, and hairline.
- Hair style, parting, length, and color.
- Skin tone.
- Body proportions.
- Wardrobe items, materials, colors, and placement.
- Accessories and their placement.
- Expression, including mouth shape when talking matters.
- Hands and anatomy.
- Framing, including feet in a full-body shot.
- Lighting direction, environment, and time of day.
- Scene continuity, props, handedness, blocking, and screen direction.
- Requested aspect ratio and actual saved dimensions.
- With `/identitycheck`, also compare face width and length, cheek volume, eye openness, smile shape, natural asymmetry, skin texture, apparent age, and hair volume and distribution against the canonical reference. When outfit is locked to that reference, compare clothing color, material, texture, fit, and placement as well.
- For micro-level facial drift, inspect eyelid contours, gaze direction, spatial relationships between features, nose bridge, nostril contours, nose tip, lip curvature, mouth corners, visible teeth, smiling cheek contour, and jaw-to-chin transition. Account for lighting changing perceived facial structure, especially golden hour. This remains visual observation, not biometric verification.
- Report Character Consistency, Expression Consistency, Scene Consistency, and Shot Continuity separately. Strong scene continuity does not prove exact identity locking.
- For cross-view tests, state whether side-face geometry is validated by an authentic angle-specific reference or remains an unverified reconstruction, and flag unapproved accessories separately.

For video, also check flicker, facial drift across frames, prop persistence, and motion continuity when frames are available. When no frame can be inspected, mark likeness review as pending instead of claiming it passed.

## Decisions

- Reject or flag material identity drift, missing locked accessories, incorrect wardrobe, anatomy defects, and failed framing.
- Let the user accept minor noncritical deviations. Their verdict leads, especially for their own likeness.
- Never convert an uncalibrated similarity impression into an accuracy percentage.
- A face embedding, where lawful, consented, and supported, may supplement visual review. It is not proof of identity, and biometric processing is not used by default.
- Correct one failing attribute or region at a time, holding everything the user said already matches steady for the next attempt.
- Ask whose face drifted and which feature is most wrong after a failed attempt, rather than guessing and regenerating the whole image.
- Pause and offer to stop after repeated drift on the same scene, and resume only when the user wants to continue.

## Manifest

Record these fields for an approved production shot.

- Provider and model version when known.
- Reference asset paths, roles, and hashes.
- Character identifier, identity version, and wardrobe version.
- Scene and shot identifiers.
- Normalized CineLock commands.
- Compiled prompt actually used, or the context supplied to a provider that takes the user's wording directly.
- Actual output dimensions and file path.
- Seed or generation identifier only when the provider supplied one.
- Review results per criterion.
- Approval status and who approved it.

Do not log secrets or unnecessary personal data. A manifest describes one production shot. It does not promote its output to a canonical reference.

## Regional acceptance (v1.7.0)

- Compare the visible regions listed in each compiled character plan with their assigned reference roles. Confirm exclusive sources and flag any unauthorized substitutions.
- Review the target regions separately from the locked regions. A successful waist correction still needs revision if the face or chest drifts.
- Account for fabric tension, pose, soft tissue compression and perspective when reviewing silhouette. Mark hidden features and exact dimensions without independent evidence as not-verifiable.
- Record explicit reviewer decisions through the [review workflow](regional-approval.md). Keep candidate, character and individual region approvals separate. A shot manifest records the compiled plan and an initially empty review for the operator to complete.
