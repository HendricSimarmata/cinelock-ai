# CineLock Command Examples

## Frontal portrait

```text
/character:CHR-001 /canonicalref:clear_front_portrait /characterlock /strictidentity /facegeometrylock /keepasymmetry /keepskintexture /keepage /nobeautify /nofacedrift /frontview /lensa85mm /f1.4 /iso100 /eyelevel /softlight /cinematic /4:5 /identitycheck
```

## Multi-view continuity

```text
/character:CHR-001 /canonicalref:clear_front_portrait /multiviewlock /angleanchor:nearest /sceneref:scene-001 /keepscene /keepoutfit /continuity /sideprofile /signatureexpression /expressionfirst /perceptualcheck /identitycheck
```

## Selective refinement

```text
/character:CHR-001 /canonicalref:clear_front_portrait /preserve /refine /refineonly /microfacelock /smilelock /eyelock /dentallock /noreinterpret /identitycheck
```

These commands are semantic workflow instructions. Backend support for identity conditioning, masks, seeds, resolution, and pixel preservation must be verified separately.

## Regional refinement (v1.7.0)

Use [the fictional registry](fictional.example.json) after replacing its placeholder paths with authorized references. See [the complete workflow](../docs/regional-approval.md).

```text
/character:DEMO-001 /charactertype:fictional /refineonly /target:waist,hips /preservelocked /referencecheck /anatomycheck
```

## Full-body design review

```text
/character:DEMO-001 /generate /strictidentity /anatomylock /proportionlock /exclusive:chest=REF-01 /fullbody /front /anatomycheck
```
