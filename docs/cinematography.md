# Cinematography

## Focal length intent

- 14 mm gives an ultra-wide view with dramatic spatial relationships.
- 24 mm gives wide environmental framing.
- 35 mm gives an environmental portrait and a classic cinematic street scene.
- 50 mm gives natural-looking standard framing.
- 85 to 88 mm gives portrait-oriented framing with gentle background separation.
- 135 mm gives distant portrait framing with apparent compression.
- 200 mm gives telephoto isolation.

Perspective depends on camera position, not focal length alone. Simulate the camera distance that matches the requested framing instead of only naming a lens. A close wide-angle portrait and a distant telephoto portrait of the same face size do not look alike, and the prompt should say which one is intended.

## Aperture, ISO, and grain

Aperture alone does not determine depth of field. Subject distance, sensor format, and magnification also matter, so describe the intended result, such as a sharp face with a softly blurred background, alongside the simulated f-number. ISO and film grain are visual requests unless a backend exposes genuine controls. A clean low-noise request and an intentional film-grain request can coexist only when the user wants grain as a treatment over an otherwise clean image, so clarify when both appear without that intent.

## Framing and angle

- Full body means the entire body including feet, with framing margin. Check that feet are not cropped before calling a result full body.
- Medium shot usually frames from about the waist or hips up. State the crop in the brief when the exact crop matters for continuity.
- Close-up frames the face large enough to judge likeness. Prefer close framing when identity approval is the point of the shot.
- Eye level, low angle, and top-down describe camera height and direction. Keep the chosen angle consistent across a scene unless a change is intentional and logged.

## Light and environment

Soft light, golden hour, and neon light describe different lighting designs, so treat them as one choice per shot unless the brief explains a mixed setup. Night and rain describe environment and may combine. Record lighting direction and time of day in the continuity record, because a face lit from the left in one shot and from the right in the next reads as a different moment even when identity holds.

## Continuity

Track scene and shot identifiers, identity and wardrobe versions, hairstyle, props and handedness, expression, blocking, screen direction, camera angle, focal length, lighting direction, time of day, environment, and color treatment. Maintain the 180-degree rule and eyeline match when the shot plan depends on them. Preserve intentional changes in a continuity log instead of letting each generation reinvent the scene.

## Provider honesty

Resolution, aspect ratio, seeds, masks, and identity conditioning are provider-dependent. Use structured provider fields for real supported controls and prose for simulated controls. Avoid contradictory negative prompts, and use a negative prompt field only when the provider supports one. Never claim a control was applied when it was only described in prose.
