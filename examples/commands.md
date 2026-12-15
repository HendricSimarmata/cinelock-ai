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
