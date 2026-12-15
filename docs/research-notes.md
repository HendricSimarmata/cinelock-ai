# CineLock Research Notes

These notes summarize the exploratory findings behind CineLock AI v1.6.0. They describe a human-reviewed workflow, not a controlled benchmark or biometric validation.

## Findings

- **Reference-first, prompt-second.** A relevant authentic reference helped more than repeatedly tightening prompt language.
- **Adaptive multi-view anchoring.** For a requested viewpoint, prefer the authentic reference with the nearest face angle. A generated profile without an authentic side reference remains an unverified reconstruction.
- **Reference provenance matters.** Original photographs, non-generative crops, AI-enhanced photographs, approved AI generations, and unapproved AI generations must not be treated as equivalent.
- **Scene references are not identity references.** A generated scene can support environment, wardrobe, props, and lighting continuity without replacing the canonical identity reference.
- **Cumulative drift is a risk.** Repeatedly promoting generated outputs into identity references can compound small changes.
- **Expression affects perceived familiarity.** In the exploratory sequence, a small smile adjustment changed reviewer acceptance more than expected. This supports the Signature Expression hypothesis but does not prove causation.
- **Diagnose before regenerating.** When a reviewer reports perceptual mismatch, check expression first, then pose and viewing angle, then lighting and perspective, and refine facial geometry only when necessary.

## Round-Trip Character Consistency Test

The initial RCCT sequence used CHR-001 in one scene:

1. Frontal view, accepted.
2. Three-quarter left, accepted.
3. Three-quarter right, accepted.
4. Side profile, accepted after expression refinement.
5. Frontal return, accepted.

The frontal subjective similarity rating and all acceptance decisions came from the human reviewer. They are not biometric accuracy, model metrics, or guarantees of reproducibility.

## Limitations

CineLock commands are semantic instructions unless a backend exposes genuine identity conditioning, masks, seeds, or pixel-preserving edits. Camera settings and resolution requests describe desired appearance or output and depend on backend capabilities.
