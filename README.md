# CineLock AI

**One Character. Infinite Scenes. Consistent Identity.**

> It all started with a single slash command. Nobody planned to build a framework. Curiosity did the rest.

![Status](https://img.shields.io/badge/status-experimental-orange) ![Specification](https://img.shields.io/badge/specification-v1.7.0-blue) ![Approach](https://img.shields.io/badge/approach-reference--first-informational)

CineLock AI is an experimental, model-agnostic framework specification for **AI Character Consistency & Cinematic Production**. It combines reference management, cinematic instructions, selective refinement, continuity testing, and human acceptance criteria to guide image and video generation workflows.

The goal is not merely to generate beautiful images. It is to preserve a recognizable character across scenes, viewpoints, expressions, and production conditions.

## v1.7.0 — Regional references and character approval

CineLock now keeps the reference for each feature separate from the reviewer's decision about that feature. A character can have an approved face and chest while the waist and hips are still being adjusted.

- Assign real or fictional characters their own sources, measurements and regional rules.
- Lock accepted regions during calibration. A conflicting source or an edit to a locked region stops compilation.
- Track draft, calibration, validation, lock and production stages. Export a local package for another agent.

**Export privacy** — The ZIP is unencrypted and contains original reference files and metadata. Check the contents and use a secure channel before sharing it.

Try the parser locally with Python 3.10 or newer. No image assets are needed for this step.

```bash
python3 src/cinelock.py parse "/character:DEMO-001 /refineonly /target:waist,hips /preservelocked"
```

Follow the [worked example](docs/regional-approval.md) for compilation, partial approval and export. The [real](examples/real.example.json) and [fictional](examples/fictional.example.json) registries use placeholder paths. Supply authorized local images before validating them.

## Project Origin: The Accidental Research Project

On December 15, 2026, a human reviewer, Muse AI and ChatGPT were exploring character photography through conversational image generation. What began as a casual experiment with a simple instruction became an unexpectedly elaborate research project.

The instruction that started it all:

```text
/lensa88mm
```

Then came more photographic instructions: `/lensa85mm`, `/f1.4`, `/iso100`, `/cinematic`, and `/fullbody`. The results prompted a question: could another AI agent follow the same approach consistently?

Muse AI became the experimental testing environment. The first results were visually appealing, but the human reviewer noticed subtle differences that made the character feel unfamiliar. More instructions helped, but changing the viewing angle exposed a new problem. Adding an original angled photograph as supporting reference material led to more satisfactory results.

Eventually, a frontal generation received a subjective similarity rating of 99% from the human reviewer. Both three-quarter views were accepted. Then a side-profile image seemed slightly wrong again.

The surprising clue was not another camera setting. It was a smile.

The human reviewer explained that the person's smile was what they remembered most vividly from their real-life encounters. A closed-mouth expression felt less familiar. A selective edit introducing a natural, slightly open smile improved his acceptance of the image. The subsequent return to the frontal view was also accepted.

That observation inspired the Signature Expression concept and a distinction between visual fidelity and perceptual familiarity.

### The unofficial research methodology

The following is a humorous reconstruction of the team's recurring workflow, not a verbatim transcript:

- Generate a beautiful photograph.
- Notice something that feels slightly wrong.
- Say: *"Bro, something is still missing."*
- Invent a new experimental rule.
- Test another angle.
- Discover another variable.
- Repeat until a five-minute photography experiment becomes an entire research project.

**Initial objective:** Edit a photo.  
**Unexpected outcome:** A character consistency framework specification.  
**Research team:** Human reviewer, Muse AI and ChatGPT.  
**Experimental environment:** Muse AI.  
**Unofficial bug report:** "Bro, kurang mirip dikit. Coba lagi." (Bro, it is still a little off. Try again.)

> **Warning:** Using CineLock AI may turn a five-minute image generation task into an entire research project.

## Core Principles

1. **Reference-first, prompt-second.** Use authentic, relevant visual references before relying on textual descriptions.
2. **Preserve before enhancing.** Do not beautify, normalize, or reinterpret character features without explicit instruction.
3. **Separate identity from expression.** A change in perceived familiarity may arise from expression rather than facial geometry.
4. **Change one variable at a time.** Isolate the requested change during controlled tests.
5. **Prefer selective refinement.** When supported, edit only the necessary region rather than regenerating the entire image.
6. **Respect reference provenance.** Generated reconstructions must never silently replace authentic source photographs.
7. **Require human acceptance.** Subjective production approval matters, but it is not biometric verification.
8. **Be honest about capabilities.** Never claim that a semantic command guarantees a technical identity lock.

## Conceptual Architecture

```mermaid
flowchart TD
    A[Canonical reference set] --> B[Reference selection]
    C[Character profile and expression references] --> B
    D[Shot request and continuity reference] --> E[Instruction composition]
    B --> E
    E --> F[Generation or selective editing backend]
    F --> G[Visual continuity review]
    G --> H{Human acceptance?}
    H -->|Yes| I[Approved production reference]
    H -->|No| J[Diagnose mismatch]
    J --> E
```

The local tools implement selection, instruction composition and review records. Generation and visual review require an external provider and a reviewer.

| Layer | Responsibility |
| --- | --- |
| Character DNA | Document observable physical characteristics and approved character attributes. |
| Expression DNA | Describe supported expressions and their visual references. |
| Signature Expression | Capture an optional, familiar expression for a character. |
| Behavioral DNA | Describe approved gestures, posture, and body language. |
| Reference Anchoring | Select authentic references relevant to the requested viewpoint. |
| Cinematic DSL | Express camera, lighting, composition, and continuity intent. |
| Selective Refinement | Limit edits to requested regions where supported. |
| Human Acceptance | Record reviewer approval and unresolved visual issues. |

## Quick Start

No installation is required to try the prompt-based workflow. Provide the agent with this specification, authorized character references, and a shot request. Actual integration depends on the selected backend.

1. Assign a character identifier, such as `CHR-001`.
2. Supply an original frontal photograph and authentic angled references when available.
3. Supply a separate approved scene reference if continuity is required.
4. Submit a shot request using the proposed DSL or equivalent natural language.
5. Review the result, record feedback, and preserve the successful configuration.

```text
/character:CHR-001
/characterlock
/multiviewlock
/angleanchor:nearest
/keepoutfit
/keepscene
/continuity
/frontview
/lensa85mm /f1.4 /iso100
/eyelevel /softlight /cinematic
/signatureexpression
/nobeautify /noreinterpret
/4k
```

**Expected intent:** Produce a frontal cinematic portrait using the closest authentic viewpoint reference, preserve the approved scene and wardrobe, and use the requested natural smile.

These commands are semantic conventions, not native Muse AI commands or guaranteed backend controls. Camera parameters and `/4k` describe desired appearance or output; actual optical simulation and resolution depend on backend capabilities.

## Proposed Command Reference

| Command | Intended behavior |
| --- | --- |
| `/character:ID` | Select the character reference set. |
| `/characterlock`, `/strictidentity` | Prioritize character reference fidelity. |
| `/canonicalref` | Prefer original authorized references. |
| `/multiviewlock` | Use relevant references from multiple viewpoints. |
| `/angleanchor:nearest` | Prefer the closest available authentic viewpoint. |
| `/microfacelock` | Request preservation of subtle facial details. |
| `/smilelock`, `/eyelock`, `/dentallock` | Request preservation of specified visible features. |
| `/signatureexpression` | Request the approved familiar smile when appropriate. |
| `/target:waist,hips` | Limit refinement to the specified unlocked regions. |
| `/frontview`, `/sideprofile` | Request a viewing angle. |
| `/camerarotate:90`, `/subjectrotate:90` | Distinguish camera movement from subject rotation. |
| `/keepoutfit`, `/keepaccessories`, `/keepscene` | Preserve selected continuity attributes. |
| `/nobeautify`, `/noreinterpret` | Avoid unsolicited aesthetic or structural changes. |
| `/refineonly`, `/preservepixels` | Request local editing and unchanged pixels where supported. |
| `/lensa85mm`, `/f1.4`, `/iso100` | Request photographic characteristics. |
| `/identitycheck` | Request a visual review; not biometric verification. |

## Reference Governance

| Reference type | Status |
| --- | --- |
| Original photograph | Canonical reference |
| Non-generative crop of original | Canonical supporting reference |
| Generatively enhanced photograph | Derived reference |
| Human-approved AI output | Approved production reference |
| Unapproved AI output | Unverified reference |

Use angle-specific authentic references whenever possible. If the requested geometry is not visible in any original photograph, label the result an unverified reconstruction. Never treat generated details as evidence of original appearance.

Keep identity references separate from scene references. Do not recursively replace canonical photographs with the latest generated image; this can compound drift.

## Diagnosing Visual Drift

When a reviewer reports that something feels wrong, investigate before regenerating:

```text
IF reviewer reports perceptual mismatch:
    Check expression and reference suitability.
    Check pose, viewing angle, lighting, and perspective.
    Inspect continuity and unintended changes.
    Request selective refinement if necessary and supported.
    Review again against original references.
```

Signature Expression is optional, not a permanent expression lock. A character must remain capable of portraying neutral, sad, angry, surprised, and other requested expressions.

## Research Milestones

These version labels describe the evolution of the proposed specification, not verified software releases.

| Version | Research focus |
| --- | --- |
| v1.0.0 | Character Consistency & Cinematic DSL |
| v1.1.0 | Identity Drift Prevention |
| v1.2.0 | Micro-Facial Fidelity & Selective Refinement |
| v1.3.0 | Multi-View Identity Anchoring |
| v1.4.0 | Adaptive Multi-View Reference Anchoring |
| v1.5.0 | Frontal Fidelity & Round-Trip Consistency |
| v1.6.0 | Signature Expression & Perceptual Consistency |
| v1.7.0 | Anatomical Consistency, Regional Reference Priority, Character Lifecycle & Partial Approval |

## Experimental Results: RCCT-001

**Round-Trip Character Consistency Test** — CHR-001, Muse AI, café scene.

| Test | Observed outcome |
| --- | --- |
| Frontal view (0°) | Accepted; 99% subjective similarity rating by the human reviewer. |
| Three-quarter left | Accepted by the human reviewer. |
| Three-quarter right | Accepted by the human reviewer. |
| Side profile | Accepted after expression refinement. |
| Signature Expression test | Improved subjective acceptance after smile adjustment. |
| Frontal return | Accepted by the human reviewer. |

**Result:** Six of six review checkpoints accepted in this exploratory sequence.

This was not a blinded, controlled benchmark. Exact backend settings, seeds, and execution logs were not captured in this README. The 99% rating is a personal assessment, not biometric accuracy, a model metric, or a guarantee of reproducibility. The smile experiment supports a working hypothesis but does not establish causation.

## Roadmap

- [x] Explore cinematic slash-command conventions.
- [x] Explore multi-view reference anchoring.
- [x] Complete an initial human-reviewed round-trip sequence.
- [x] Explore Signature Expression and perceptual familiarity.
- [ ] Capture exact prompts, reference ordering, backend versions, and available settings.
- [ ] Repeat tests independently and record failures as well as successes.
- [ ] Test environment, wardrobe, lighting, expression, and optical changes independently.
- [ ] Evaluate temporal continuity in image-to-video workflows.
- [x] Implement local DSL parsing, regional resolution, review and package export.
- [ ] Verify provider adapters and conduct visual tests across agents.
- [ ] Establish reproducible evaluation protocols and publish consent-cleared examples.

## Responsible Use and Limitations

Use character photographs only with appropriate permission. Respect privacy and consent, especially when generating new scenes involving real people. Do not publish personal reference photographs or generated likenesses without authorization. Clearly disclose synthetic imagery where appropriate.

CineLock AI includes an experimental specification and local command-line tools. It does not itself implement facial embeddings, 3D reconstruction, identity conditioning, pixel masks, or a generation engine. It cannot guarantee identity preservation. Backend support must be verified individually.

## Contributing

Experiments are welcome. Record the requested change, reference provenance, backend and settings, exact prompt, output, observed issues, and human acceptance decision. Keep failed examples as research evidence when permission allows. Prefer reproducible findings over unsupported claims of perfect consistency.

## Credits

- **Human reviewer** — project initiator, experimental reviewer, and source of the observations that drove the research.
- **ChatGPT (OpenAI)** — conversational research collaborator, prompt and workflow design, and documentation assistance.
- **Muse AI** — image-generation environment used in the reported experiments.

These credits describe participation in the exploratory workflow and do not imply endorsement or an official partnership between providers.

## Repository Contents

- `docs/specification.md` — CineLock AI specification and implementation status.
- `docs/regional-approval.md` — the v1.7.0 registry, selection, lifecycle and review contract.
- `docs/slash-commands.md` — command reference and examples.
- `docs/character-consistency.md` — reference selection, provenance, and continuity guidance.
- `docs/cinematography.md` — photographic instruction guidance.
- `docs/quality-control.md` — visual review criteria.
- `docs/research-notes.md` — exploratory findings and RCCT summary.
- `src/cinelock.py` — local DSL parser, prompt compiler, registry validator, and manifest builder.
- `src/cinelock_registry.py` — validation, lifecycle transitions and regional source selection.
- `tests/` — local DSL, registry, review, manifest and export tests.
- `examples/` — generic character registry and command examples.
- `skill/` — reusable CineLock skill instructions.

Run the local tests with:

```bash
python3 -m unittest discover -s tests -v
```

The local tooling does not call a generation provider, upload references, train a model, or promote generated images to canonical status.

## License

Not specified. The repository owner should select a license before distributing the project for reuse.

---

*It all started with a single slash command.*

And somehow, the final bug report became: **"Bro, udah cocok. Coba kita uji lebih ekstrem."** (Bro, it looks right now. Let's test something more extreme.)
