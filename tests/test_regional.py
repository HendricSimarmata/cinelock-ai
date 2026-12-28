"""Local contract tests. File stubs verify data flow only, never visual similarity."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import cinelock as cl


class RegionalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "fictional.json"
        self.c = self.load("fictional")
        self.real = self.load("real")

    def load(self, kind):
        original = ROOT / "examples" / f"{kind}.example.json"
        path = self.root / f"{kind}.json"
        path.write_bytes(original.read_bytes())
        data = cl.load_character(path)
        for ref in data["references"]:
            asset = self.root / ref["path"]
            asset.parent.mkdir(exist_ok=True)
            asset.write_bytes(ref["role"].encode())
        return data

    def compile(self, commands="", roles=None):
        return cl.compile_prompt(cl.parse(commands), [self.c], reference_roles=roles)

    def cli(self, *args, status=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cl.main(list(map(str, args)))
        self.assertEqual(code, status, err.getvalue())
        return out.getvalue() if not status else err.getvalue()

    def test_array_registry_is_checked_and_missing_paths_fail(self):
        example = self.load("character")
        self.assertEqual(len(cl.validate_character(example)["references"]), 2)
        (self.root / example["references"][0]["path"]).unlink()
        self.assertFalse(cl.validate_character(example)["valid"])

    def test_registry_errors_are_visible(self):
        for bad in [[], "oops", [{}], [None], [self.c["references"][0]] * 2]:
            with self.subTest(bad=bad):
                self.assertFalse(cl.validate_character({**self.c, "references": bad})["valid"])
        self.c["references"][0]["reference_status"] = "canonical_reference"
        self.assertFalse(cl.validate_character(self.c)["valid"])

    def test_lifecycle_does_not_mutate_source(self):
        self.c["lifecycle"] = "draft"
        self.c["approval"] = dict.fromkeys(self.c["approval"], "pending")
        before = deepcopy(self.c)
        a = cl.review_character(self.c, stage="calibrating")
        b = cl.review_character(a, lock=("face", "chest"))
        self.assertEqual(b["approval"]["waist"], "pending")
        c = cl.review_character(b, stage="validating")
        with self.assertRaisesRegex(cl.CineLockError, "every region"):
            cl.review_character(c, stage="locked")
        d = cl.review_character(c, lock=tuple(c["approval"]))
        e = cl.review_character(d, stage="locked")
        f = cl.review_character(e, stage="production")
        self.assertEqual(f["lifecycle"], "production")
        self.assertEqual(self.c, before)
        for frozen in (e, f):
            with self.assertRaises(cl.CineLockError):
                cl.review_character(frozen, reopen=("face",))

    def test_reopen_preserves_other_regions(self):
        c = cl.review_character(self.c, stage="validating")
        before = deepcopy(c)
        update = cl.review_character(c, stage="calibrating", reopen=("chest",))
        self.assertEqual(c, before)
        self.assertEqual(update["approval"], {**before["approval"], "chest": "calibrating"})
        self.assertEqual(update["regional_references"], before["regional_references"])

    def test_invalid_decisions(self):
        for args in [dict(stage="production"), dict(stage="locked"), dict(lock=("feet",)),
                     dict(lock=("face",), reopen=("face",)), dict(reopen=("hips",)), {}]:
            with self.subTest(args=args), self.assertRaises(cl.CineLockError):
                cl.review_character(self.c, **args)
        for field, value in [("approval", {"face": "locked"}), ("lifecycle", "locked"),
                             ("lifecycle", "draft"), ("approval_status", "approved")]:
            self.assertFalse(cl.validate_character({**self.c, field: value})["valid"])

    def test_partial_refinement(self):
        original = deepcopy(self.c)
        result = self.compile("/character:DEMO-001 /refineonly /target:waist,hips /preservelocked")
        self.assertIn("Refine only these regions: waist, hips", result["prompt"])
        self.assertIn("Preserve locked regions", result["prompt"])
        self.assertNotIn("approved body proportions", result["prompt"])
        self.assertFalse(self.c["locks"]["body"])
        self.assertNotIn("micro-level facial refinement", result["prompt"])
        self.assertEqual(result["character_plans"][0]["targets"], ["waist", "hips"])
        self.assertEqual(self.c, original)
        for target in ("face", "eyes", "waist,chest", "legs"):
            with self.assertRaises(cl.CineLockError):
                self.compile(f"/refineonly /target:{target}")
        with self.assertRaises(cl.CineLockError):
            self.compile("/refineonly")
        with self.assertRaises(cl.CineLockError):
            self.compile("/refine /target:hips /closeup")

    def test_body_lock_exempts_only_explicit_unlocked_targets(self):
        self.c["locks"]["body"] = True
        for flags in ("", "/keepbody", "/strictidentity"):
            result = self.compile(f"/refineonly /target:waist,hips {flags}")
            self.assertIn("body proportions outside the targeted regions", result["prompt"])
            self.assertNotIn("approved body proportions", result["prompt"])
            self.assertIn("Preserve locked regions", result["prompt"])
        with self.assertRaisesRegex(cl.CineLockError, "Locked target"):
            self.compile("/refineonly /target:chest /keepbody")

    def test_parent_child_lock_overlap(self):
        self.c["approval"]["eyes"] = "calibrating"
        with self.assertRaisesRegex(cl.CineLockError, "Locked target"):
            self.compile("/target:eyes /refine")
        self.c["approval"].update(face="calibrating", eyes="locked")
        with self.assertRaisesRegex(cl.CineLockError, "Locked target"):
            self.compile("/target:face /refine")

    def test_exclusive_and_closeup(self):
        result = self.compile("/exclusive:chest=REF-01 /referencecheck /fullbody")
        self.assertIn("chest: use REF-01 exclusively", result["prompt"])
        (self.root / "references/torso.jpg").unlink()
        with self.assertRaisesRegex(cl.CineLockError, "exclusive reference"):
            self.compile("/fullbody")
        with self.assertRaisesRegex(cl.CineLockError, "Missing primary"):
            cl.review_character(self.c, lock=("chest",))
        close = self.compile("/closeup")
        self.assertNotIn("chest", close["character_plans"][0]["regions"])
        self.assertNotIn("96 cm", close["prompt"])
        self.assertNotIn("REF-01", [r["role"] for r in close["reference_files"]])

    def test_role_filter_cannot_remove_exclusive(self):
        roles = ["REF-02", "REF-03", "REF-04", "REF-05"]
        with self.assertRaisesRegex(cl.CineLockError, "exclusive"):
            self.compile(roles=roles)
        self.c["regional_references"]["chest"]["supporting"] = ["REF-05"]
        self.assertFalse(cl.validate_character(self.c)["valid"])

    def test_no_shot_can_replace_exclusive_or_locked(self):
        self.c["approval"]["chest"] = "calibrating"
        for command in ("/regionref:chest=REF-02", "/exclusive:face=REF-03"):
            with self.assertRaises(cl.CineLockError):
                self.compile(command)
        self.compile("/regionref:waist=REF-02")
        self.assertEqual(self.c["regional_references"]["waist"]["primary"], "REF-05")

    def test_angle_changes_geometry_only(self):
        self.c["regional_references"]["facial_profile"]["supporting"] = ["REF-05"]
        a = self.compile("/front /angleanchor:nearest")["character_plans"][0]["regions"]
        b = self.compile("/sideprofile /angleanchor:nearest")["character_plans"][0]["regions"]
        self.assertEqual(a["facial_profile"]["role"], "REF-05")
        self.assertEqual(b["facial_profile"]["role"], "REF-03")
        for key in ("face", "chest", "waist"):
            self.assertEqual(a[key], b[key])

    def test_support_order(self):
        (self.root / "references/eyes.jpg").unlink()
        result = self.compile()["character_plans"][0]["regions"]
        self.assertEqual(result["eyes"]["reason"], "supporting")
        self.assertEqual(result["eyes"]["role"], "REF-05")

    def test_real_and_fictional_are_scoped(self):
        p = cl.parse("/character:DEMO-001 /character:CHR-001 /keepbody")
        result = cl.compile_prompt(p, [self.c, self.real])
        self.assertEqual([p["character_type"] for p in result["character_plans"]], ["fictional", "real"])
        self.assertNotIn("None cm", result["prompt"])
        with self.assertRaises(cl.CineLockError):
            self.compile("/charactertype:real")
        with self.assertRaises(cl.CineLockError):
            self.compile("/character:wrong")
        self.c.pop("anatomy")
        self.c["character_type"] = "real"
        self.assertFalse(cl.validate_character(self.c)["valid"])

    def test_non_identity_roles_excluded(self):
        self.c["references"][0]["status"] = "pose_outfit_only"
        with self.assertRaisesRegex(cl.CineLockError, "Ineligible"):
            self.compile()
        legacy = self.load("character")
        legacy["references"][1]["status"] = "pose_outfit_only"
        prompt = cl.compile_prompt(cl.parse(""), [legacy])["prompt"]
        self.assertIn("only for pose and wardrobe", prompt)
        self.assertNotIn("clear_front_portrait, side_angle_reference", prompt)

    def test_ambiguous_roles(self):
        other = deepcopy(self.c)
        other["character_id"] = "OTHER"
        with self.assertRaisesRegex(cl.CineLockError, "ambiguous"):
            cl.compile_prompt(cl.parse(""), [self.c, other], reference_roles=["REF-05"])
        refs = [f"{c['character_id']}:{r['role']}" for c in [self.c, other] for r in c["references"]]
        self.assertEqual(len(cl.compile_prompt(cl.parse(""), [self.c, other], reference_roles=refs)
                             ["reference_files"]), 10)

    def test_anatomy_and_registry_locks(self):
        self.c["locks"]["body"] = True
        result = self.compile("/anatomycheck")
        self.assertIn("approved body proportions", result["prompt"])
        self.assertIn("height 165 cm", result["prompt"])
        self.assertEqual(result["character_plans"][0]["anatomy"]["ratios"],
                         {"waist_to_hip": 0.7, "bust_to_hip": 0.96})
        self.c["anatomy"]["measurements_cm"]["waist"] = 69
        self.assertIn("waist-to-hip ratio 0.69", self.compile()["prompt"])
        self.assertTrue(any("not-verifiable" in k for k in result["post_generation_check"]))
        for value in [False, -1, 0, "165", float("nan"), float("inf")]:
            self.c["anatomy"]["height_cm"] = value
            self.assertFalse(cl.validate_character(self.c)["valid"])
        self.real["anatomy"] = {"height_cm": 165, "measurement_source": "fictional_design"}
        self.assertFalse(cl.validate_character(self.real)["valid"])

    def test_dsl(self):
        p = cl.parse("/charactertype:FICTIONAL /AnatomyLock /proportionlock /skeletonlock "
                     "/volumelock /nobodyreshape /exclusive:CHEST=Ref-01")
        self.assertEqual(p["regional_overrides"]["chest"]["primary"], "Ref-01")
        self.assertTrue(p["locks"]["body"])
        for cmd in ["/target:hips", "/charactertype:other", "/refine /target:headz",
                    "/regionref:face=X /exclusive:face=Y", "/regionref:bad=X",
                    "/regionref:eyes", "/refine /target:hips /generate", "/angleanchor:nan"]:
            with self.subTest(command=cmd), self.assertRaises(cl.CineLockError):
                cl.parse(cmd)
        with self.assertRaises(cl.CineLockError):
            cl.compile_prompt(cl.parse("/preservelocked"))

    def test_manifest_contains_resolved_review_state(self):
        p = cl.parse("/refineonly /target:waist,hips")
        out = self.root / "result.png"
        out.write_bytes(b"test")
        manifest = cl.build_manifest(p, cl.compile_prompt(p, [self.c]), [self.c], str(out),
                                     "mock", None, "pending_user_approval")
        self.assertEqual(manifest["manifest_version"], "1.7.0")
        self.assertEqual(manifest["character_plans"][0]["approval"]["face"], "locked")
        self.assertEqual(manifest["character_plans"][0]["targets"], ["waist", "hips"])
        self.assertEqual(len(manifest["reference_files"]), 5)
        self.assertTrue(all(ref["sha256"] for ref in manifest["reference_files"]))

    def test_review_cli_preserves_original(self):
        old = self.path.read_bytes()
        directory = self.root / "next"
        directory.mkdir()
        update = directory / "new.json"
        self.cli("review", self.path, "--lock", "waist,hips", "--out", update)
        self.assertEqual(self.path.read_bytes(), old)
        self.assertTrue(cl.validate_character(cl.load_character(update))["valid"])
        self.assertEqual(cl.load_character(update)["approval"]["hips"], "locked")
        self.cli("review", self.path, "--lock", "waist", "--out", self.path, status=2)
        self.assertEqual(self.path.read_bytes(), old)

    def test_portable_export_roundtrip(self):
        archive = self.root / "character.zip"
        self.cli("export", self.path, "--out", archive)
        self.cli("export", self.path, "--out", archive, status=2)
        with ZipFile(archive) as package:
            self.assertIsNone(package.testzip())
            hashes = json.loads(package.read("manifest.json"))["files"]
            self.assertEqual(len(hashes), 9)
            for file, digest in hashes.items():
                self.assertEqual(hashlib.sha256(package.read(file)).hexdigest(), digest)
            self.assertNotIn(str(self.root), package.read("identity.json").decode())
            self.assertIn("REF-01 exclusively", package.read("prompt.txt").decode())
            package.extractall(self.root / "roundtrip")
        portable = cl.load_character(self.root / "roundtrip/identity.json")
        self.assertTrue(cl.validate_character(portable)["valid"])
        self.assertEqual(cl.compile_prompt(cl.parse(""), [portable])["character_plans"],
                         self.compile()["character_plans"])

    def test_repeated_decisions_and_conflicts(self):
        updated = json.loads(self.cli("review", self.path, "--lock", "waist", "--lock", "hips"))
        self.assertEqual(set(updated["approval"].values()), {"locked"})
        with self.assertRaisesRegex(cl.CineLockError, "non-target"):
            self.compile("/target:hips /refine /regionref:waist=REF-02")
        with self.assertRaisesRegex(cl.CineLockError, "non-target"):
            self.compile("/target:hips /refine /expression:happy")
        with self.assertRaisesRegex(cl.CineLockError, "scene reference"):
            self.compile("/sceneref:REF-05")

    def test_duplicate_json_fields_fail(self):
        self.path.write_text('{"approval":{"face":"locked","face":"pending"}}')
        with self.assertRaisesRegex(cl.CineLockError, "Duplicate JSON field"):
            cl.load_character(self.path)

    def test_cli_compile_and_reject_locked_edit(self):
        command = "/character:DEMO-001 /refineonly /target:waist,hips /preservelocked /anatomycheck"
        result = json.loads(self.cli("compile", "--character-file", self.path, command))
        self.assertTrue(result["prompt"].startswith("Edit the supplied canvas"))
        err = self.cli("compile", "--character-file", self.path, "/refine /target:chest", status=2)
        self.assertIn("Locked target", err)

    def test_documented_examples_parse(self):
        import re
        for file in ("README.md", "examples/commands.md", "docs/slash-commands.md", "docs/specification.md"):
            text = (ROOT / file).read_text(encoding="utf-8")
            for example in re.findall(r"\x60\x60\x60text\n(.*?)\x60\x60\x60", text, re.S):
                if " /" in example or example.lstrip().startswith("/"):
                    with self.subTest(file=file, example=example):
                        cl.parse(example)

    def test_zip_does_not_include_unmapped_assets(self):
        self.c["references"].append({**self.c["references"][0], "role": "UNUSED", "path": "other.jpg"})
        marker = b"private-unmapped-fixture-84fe6bfc"
        (self.root / "other.jpg").write_bytes(marker)
        archive = self.root / "character.zip"
        cl.export_package(self.c, archive)
        with ZipFile(archive) as package:
            self.assertNotIn("UNUSED", package.read("identity.json").decode())
            self.assertFalse(any("UNUSED" in name for name in package.namelist()))
            for info in package.infolist():
                self.assertNotIn(marker, package.read(info), info.filename)

    def add_scene(self, character, role="room"):
        ref = {**self.c["references"][0], "role": role, "path": f"{role}.jpg"}
        (self.root / ref["path"]).write_bytes(b"approved room")
        character["references"].append(ref)
        return ref

    def test_scene_is_attached_once_without_becoming_identity(self):
        self.add_scene(self.c)
        p = cl.parse("/sceneref:room /referencecheck")
        for roles in (None, [r["role"] for r in self.c["references"]]):
            result = cl.compile_prompt(p, [self.c], reference_roles=roles)
            files = [r for r in result["reference_files"] if r["role"] == "room"]
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0]["purpose"], "scene")
            self.assertNotIn("room", json.dumps(result["character_plans"][0]["regions"]))
            self.assertIn("with role room", result["prompt"])
            out = self.root / "shot.png"
            out.write_bytes(b"result")
            manifest = cl.build_manifest(p, result, [self.c], str(out), "mock", None, "pending")
            scene = [r for r in manifest["reference_files"] if r["purpose"] == "scene"]
            self.assertEqual([r["sha256"] for r in scene], [hashlib.sha256(b"approved room").hexdigest()])
        self.assertNotIn("room", [r["role"] for r in self.compile()["reference_files"]])

    def test_scene_must_be_available_approved_and_selected(self):
        with self.assertRaises(cl.CineLockError):
            self.compile("/sceneref:unknown")
        roles = [r["role"] for r in self.c["references"]]
        room = self.add_scene(self.c)
        with self.assertRaises(cl.CineLockError):
            self.compile("/sceneref:room", roles)
        for status in ("pose_outfit_only", "pending"):
            room["status"] = status
            with self.assertRaises(cl.CineLockError):
                self.compile("/sceneref:room")
        room["status"] = "approved"
        (self.root / room["path"]).unlink()
        with self.assertRaises(cl.CineLockError):
            self.compile("/sceneref:room")

    def test_scene_must_be_separate_even_for_hidden_regions_and_aliases(self):
        with self.assertRaises(cl.CineLockError):
            self.compile("/closeup /sceneref:REF-01")
        room = self.add_scene(self.c)
        room["path"] = self.c["references"][0]["path"]
        with self.assertRaises(cl.CineLockError):
            self.compile("/sceneref:room")

    def test_scene_rejects_registered_wardrobe_regardless_of_selection(self):
        room = self.add_scene(self.c)
        roles = [r["role"] for r in self.c["references"]]
        self.c["references"].append({**room, "role": "wardrobe", "status": "pose_outfit_only"})
        for selected in (None, roles, roles + ["wardrobe"]):
            with self.subTest(selected=selected), self.assertRaisesRegex(
                    cl.CineLockError, "scene reference.*wardrobe"):
                self.compile("/sceneref:room", selected)

    def test_scene_rejects_another_characters_wardrobe(self):
        room = self.add_scene(self.c)
        self.real["references"].append({**room, "role": "wardrobe", "status": "pose_outfit_only"})
        with self.assertRaisesRegex(cl.CineLockError, "scene reference.*wardrobe"):
            cl.compile_prompt(cl.parse("/sceneref:room"), [self.c, self.real])

    def test_distinct_wardrobe_is_attached_only_when_selected(self):
        self.add_scene(self.c)
        roles = [r["role"] for r in self.c["references"]]
        self.add_scene(self.c, "wardrobe")["status"] = "pose_outfit_only"
        for selected, expected in ((None, []), (roles, []), (roles + ["wardrobe"], ["pose_outfit"])):
            with self.subTest(selected=selected):
                files = self.compile("/sceneref:room", selected)["reference_files"]
                self.assertEqual([r["role"] for r in files if r["purpose"] == "scene"], ["room"])
                self.assertEqual([r["purpose"] for r in files if r["role"] == "wardrobe"], expected)

    def test_multicharacter_scene_lookup(self):
        self.add_scene(self.c)
        self.add_scene(self.real)
        with self.assertRaises(cl.CineLockError):
            cl.compile_prompt(cl.parse("/sceneref:room"), [self.c, self.real])
        result = cl.compile_prompt(cl.parse("/sceneref:CHR-001:room"), [self.c, self.real])
        scene = [r["character_id"] for r in result["reference_files"] if r["role"] == "room"]
        self.assertEqual(scene, ["CHR-001"])

    def test_external_scene_is_distinct_from_named_primary(self):
        self.add_scene(self.c, role="primary")
        manual = self.compile("/sceneref")
        self.assertFalse(any(r["purpose"] == "scene" for r in manual["reference_files"]))
        self.assertTrue(any("manually" in note for note in manual["capability_notes"]))
        named = self.compile("/sceneref:primary")
        self.assertIn("with role primary", named["prompt"])
        self.assertEqual([r["role"] for r in named["reference_files"] if r["purpose"] == "scene"],
                         ["primary"])

    def test_scene_cannot_be_reassigned_to_an_identity_region(self):
        self.add_scene(self.c)
        with self.assertRaisesRegex(cl.CineLockError, "scene reference"):
            self.compile("/sceneref:room /regionref:waist=room")
        self.c["references"][-1].update(provenance_type="unapproved_ai_generation",
                                        reference_status="unverified_reference")
        with self.assertRaisesRegex(cl.CineLockError, "Unapproved scene"):
            self.compile("/sceneref:room")

    def test_scene_never_enters_legacy_identity_list(self):
        old = self.load("character")
        ref = self.add_scene(old)
        ref.update(provenance_type="original_photograph", reference_status="canonical_reference")
        result = cl.compile_prompt(cl.parse("/sceneref:room"), [old])
        self.assertNotIn("room", result["prompt"].split("Preserve the character")[0])
        self.assertEqual(len([r for r in result["reference_files"] if r["purpose"] == "scene"]), 1)

    def test_closeup_excludes_anatomy_from_plan_and_manifest(self):
        p = cl.parse("/closeup /identitycheck")
        result = cl.compile_prompt(p, [self.c])
        out = self.root / "closeup.jpg"
        out.write_bytes(b"face")
        manifest = cl.build_manifest(p, result, [self.c], str(out), "mock", None, "pending")
        for obj in (result, manifest):
            self.assertNotIn("anatomy", obj["character_plans"][0])
            self.assertNotIn("measurements_cm", json.dumps(obj))
        self.assertIn("measurements_cm", self.compile("/fullbody")["character_plans"][0]["anatomy"])

    def test_manifest_resolves_output_only_in_working_directory(self):
        home, work = self.root / "home", self.root / "work"
        home.mkdir()
        work.mkdir()
        (home / "shot.jpg").write_bytes(b"unrelated")
        p = cl.parse("/fullbody")
        result = cl.compile_prompt(p, [self.c])
        args = (p, result, [self.c], "shot.jpg", "mock", None, "pending")
        # Simulate an identically named file in the user's home directory.
        with patch.object(cl, "HOME", home, create=True), patch.object(Path, "home", return_value=home):
            previous = Path.cwd()
            try:
                os.chdir(work)
                with self.assertRaisesRegex(cl.CineLockError, "Output file not found"):
                    cl.build_manifest(*args)
                Path("shot.jpg").write_bytes(b"correct")
                output = cl.build_manifest(*args)["output"]
                self.assertEqual(output["sha256"], hashlib.sha256(b"correct").hexdigest())
            finally:
                os.chdir(previous)

    @unittest.skipUnless(os.name == "posix", "POSIX creation permissions")
    def test_zip_owner_only_at_creation_and_no_overwrite(self):
        dest = self.root / "owner.zip"
        mask = os.umask(0o022)
        try:
            cl.export_package(self.c, dest)
        finally:
            os.umask(mask)
        self.assertEqual(stat.S_IMODE(dest.stat().st_mode), 0o600)
        original = dest.read_bytes()
        with self.assertRaises(FileExistsError):
            cl.export_package(self.c, dest)
        self.assertEqual(dest.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
