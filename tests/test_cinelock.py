#!/usr/bin/env python3
import json
import tempfile
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cinelock


class ParseTests(unittest.TestCase):
    def test_spec_example(self):
        parsed = cinelock.parse(
            "/character:CHR-001 /characterlock /lensa85mm /f1.4 /iso100 "
            "/fullbody /softlight /eyelevel /cinematic /4k /9:16"
        )
        self.assertEqual(parsed["characters"], ["CHR-001"])
        self.assertTrue(parsed["locks"]["face"])
        self.assertTrue(parsed["locks"]["expression"])
        self.assertEqual(parsed["focal_length_mm"], 85)
        self.assertEqual(parsed["aperture"], 1.4)
        self.assertEqual(parsed["iso"], 100)
        self.assertEqual(parsed["framing"], "fullbody")
        self.assertEqual(parsed["aspect_ratio"], "9:16")
        self.assertEqual(parsed["quality"], "4k")

    def test_mixed_brief_and_couple(self):
        parsed = cinelock.parse(
            "walking in a garden /character:CHR-001 /character:CHR-002 "
            "/keepidentity /expression:happy /16:9"
        )
        self.assertEqual(parsed["brief"], "walking in a garden")
        self.assertEqual(parsed["characters"], ["CHR-001", "CHR-002"])
        self.assertEqual(parsed["expression"], "happy")

    def test_expression_overrides_characterlock_only(self):
        parsed = cinelock.parse("/characterlock /expression:happy")
        compiled = cinelock.compile_prompt(parsed)
        self.assertIn("happy expression", compiled["prompt"])
        self.assertNotIn("reference expression", compiled["prompt"])
        self.assertIn("facial geometry", compiled["prompt"])

    def test_unknown_command_rejected(self):
        with self.assertRaises(cinelock.CineLockError):
            cinelock.parse("/teleport")

    def test_conflicting_framing_rejected(self):
        with self.assertRaises(cinelock.CineLockError):
            cinelock.parse("/fullbody /closeup")

    def test_explicit_expression_lock_conflict_rejected(self):
        with self.assertRaises(cinelock.CineLockError):
            cinelock.parse("/keepexpression /expression:happy")

    def test_golden_hour_night_conflict_rejected(self):
        with self.assertRaises(cinelock.CineLockError):
            cinelock.parse("/goldenhour /night")

    def test_night_rain_can_combine(self):
        parsed = cinelock.parse("/night /rain /neonlight")
        self.assertEqual(parsed["environment"], ["night", "rain"])

    def test_identity_controls_v110(self):
        parsed = cinelock.parse(
            "/character:CHR-001 /canonicalref:clear_front_portrait /characterlock "
            "/strictidentity /facegeometrylock /keepasymmetry /keepskintexture "
            "/keepage /nobeautify /nofacedrift /keepoutfit /lensa85mm /f1.4 "
            "/iso100 /eyelevel /goldenhour /cinematic /4k /identitycheck"
        )
        self.assertEqual(parsed["canonical_ref"], "clear_front_portrait")
        for command in (
            "strictidentity",
            "facegeometrylock",
            "keepasymmetry",
            "keepskintexture",
            "keepage",
            "nobeautify",
            "nofacedrift",
            "identitycheck",
        ):
            self.assertTrue(parsed["identity_controls"][command])
        self.assertTrue(parsed["locks"]["face"])
        compiled = cinelock.compile_prompt(parsed)
        self.assertIn("P0 character identity", compiled["prompt"])
        self.assertIn("Cinematic quality must never override", compiled["prompt"])
        self.assertIn("natural facial and hair asymmetry", compiled["prompt"])
        self.assertIn("Do not beautify", compiled["prompt"])
        self.assertIn("visible clothing color", compiled["prompt"])
        self.assertIn(
            "face geometry, proportions, and spatial relationships between features",
            compiled["post_generation_check"],
        )

    def test_canonical_ref_conflict_rejected(self):
        with self.assertRaises(cinelock.CineLockError):
            cinelock.parse("/canonicalref:face_lock /canonicalref:clear_front_portrait")

    def test_micro_refinement_v120(self):
        parsed = cinelock.parse(
            "/character:CHR-001 /canonicalref:clear_front_portrait /characterlock "
            "/strictidentity /microfacelock /smilelock /eyelock /dentallock "
            "/keepasymmetry /nobeautify /noreinterpret /preserve /refine "
            "/refineonly /preservepixels /identitycheck"
        )
        self.assertEqual(parsed["generation_modes"], ["preserve", "refine"])
        for command in (
            "microfacelock",
            "smilelock",
            "eyelock",
            "dentallock",
            "noreinterpret",
            "refineonly",
            "preservepixels",
        ):
            self.assertTrue(parsed["identity_controls"][command])
        compiled = cinelock.compile_prompt(parsed)
        self.assertIn("Preservation Mode", compiled["prompt"])
        self.assertIn("micro-level facial refinement", compiled["prompt"])
        self.assertIn("eyelid contours", compiled["prompt"])
        self.assertIn("Dental lock", compiled["prompt"])
        self.assertIn("Preserve every pixel", compiled["prompt"])
        self.assertTrue(
            any("backend-dependent" in note for note in compiled["capability_notes"])
        )
        self.assertTrue(
            any("dental characteristics" in item for item in compiled["post_generation_check"])
        )

    def test_multi_angle_scene_continuity_v130(self):
        parsed = cinelock.parse(
            "/character:CHR-001 /canonicalref:clear_front_portrait /sceneref:scene-001 "
            "/characterlock /strictidentity /continuity /keepoutfit "
            "/keepaccessories /keepscene /lensa85mm /f1.4 /sideprofile "
            "/softlight /cinematic /nobeautify /identitycheck"
        )
        self.assertEqual(parsed["scene_ref"], "scene-001")
        self.assertTrue(parsed["scene_lock"])
        self.assertTrue(parsed["continuity"])
        self.assertEqual(parsed["orientation"], "sideprofile")
        compiled = cinelock.compile_prompt(parsed)
        self.assertIn("cumulative drift", compiled["prompt"])
        self.assertIn("true side profile", compiled["prompt"])
        self.assertIn("Shot continuity", compiled["prompt"])
        self.assertTrue(
            any("character consistency" in item for item in compiled["post_generation_check"])
        )
        self.assertTrue(
            any("shot continuity" in item for item in compiled["post_generation_check"])
        )

    def test_multiview_anchoring_v140(self):
        parsed = cinelock.parse(
            "/character:CHR-001 /canonicalref:clear_front_portrait "
            "/multiviewlock /angleanchor:90 /geometrylock /viewconsistency "
            "/camerarotate:90 /noinvent /sideprofile /identitycheck"
        )
        self.assertEqual(parsed["angle_anchor_degrees"], 90)
        self.assertEqual(parsed["camera_rotate_degrees"], 90)
        for command in ("multiviewlock", "geometrylock", "viewconsistency", "noinvent"):
            self.assertTrue(parsed["identity_controls"][command])
        compiled = cinelock.compile_prompt(parsed)
        self.assertIn("Multi-view identity anchoring", compiled["prompt"])
        self.assertIn("unverified reconstruction", compiled["prompt"])
        self.assertIn("Rotate the camera 90 degrees", compiled["prompt"])
        self.assertTrue(
            any("cross-view identity drift" in item for item in compiled["post_generation_check"])
        )
        with self.assertRaises(cinelock.CineLockError):
            cinelock.parse("/camerarotate:90 /subjectrotate:90")

    def test_adaptive_nearest_anchor_v141(self):
        parsed = cinelock.parse(
            "/character:CHR-001 /characterlock /multiviewlock "
            "/angleanchor:nearest /strictidentity /noreinterpret "
            "/nobeautify /continuity"
        )
        self.assertEqual(parsed["angle_anchor_mode"], "nearest")
        compiled = cinelock.compile_prompt(parsed)
        self.assertIn("Reference-first, prompt-second", compiled["prompt"])
        self.assertIn("face angle is nearest", compiled["prompt"])
        with self.assertRaises(cinelock.CineLockError):
            cinelock.parse("/angleanchor:nearest /angleanchor:90")

    def test_signature_expression_v160(self):
        parsed = cinelock.parse(
            "/character:CHR-001 /signatureexpression /expressionfirst "
            "/perceptualcheck /identitycheck"
        )
        compiled = cinelock.compile_prompt(parsed)
        self.assertIn("Signature expression", compiled["prompt"])
        self.assertIn("check expression consistency first", compiled["prompt"])
        self.assertTrue(
            any("perceptual diagnostic order" in item for item in compiled["post_generation_check"])
        )

    def test_generate_preserve_conflict_rejected(self):
        with self.assertRaises(cinelock.CineLockError):
            cinelock.parse("/generate /preserve")
        with self.assertRaises(cinelock.CineLockError):
            cinelock.parse("/generate /refineonly")


class RegistryAndManifestTests(unittest.TestCase):
    def test_validate_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            reference = tmp_path / "face.jpg"
            reference.write_bytes(b"reference")
            output = tmp_path / "shot.jpg"
            output.write_bytes(b"output")
            registry = tmp_path / "identity.json"
            registry.write_text(
                json.dumps(
                    {
                        "character_id": "CHR-001",
                        "identity_version": "1.0.0",
                        "wardrobe_version": "1.0.0",
                        "approval_status": "approved",
                        "profile": {"name": "Example"},
                        "references": {
                            "face": {"path": str(reference), "status": "locked"}
                        },
                    }
                ),
                encoding="utf-8",
            )
            character = cinelock.load_character(registry)
            validation = cinelock.validate_character(character)
            self.assertTrue(validation["valid"], validation)
            parsed = cinelock.parse("/character:CHR-001 /keepface /scene:SC003 /shot:SH007")
            compiled = cinelock.compile_prompt(parsed, [character], "portrait")
            manifest = cinelock.build_manifest(
                parsed,
                compiled,
                [character],
                str(output),
                "test-provider",
                None,
                "pending_user_approval",
            )
            self.assertEqual(manifest["scene"], "SC003")
            self.assertEqual(len(manifest["output"]["sha256"]), 64)
            self.assertEqual(len(manifest["reference_files"][0]["sha256"]), 64)
            filtered = cinelock.compile_prompt(
                parsed, [character], "portrait", ["face"]
            )
            self.assertEqual(
                [item["role"] for item in filtered["reference_files"]], ["face"]
            )
            with self.assertRaises(cinelock.CineLockError):
                cinelock.compile_prompt(parsed, [character], "portrait", ["missing"])


if __name__ == "__main__":
    unittest.main()
