"""Adversarial checks for metadata that must never promote a research model."""

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bonaire_extensions", ROOT / "tools/extensions.py")
extensions = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(extensions)


class Extensions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "extensions/entries").mkdir(parents=True)
        self.entry = json.loads((ROOT / "extensions/entries/ternary-bonsai-2-9b.json").read_text())
        self.entry["recipe"] = None
        self.entry["prepared_receipt"] = None
        self.path = self.root / "extensions/entries" / (self.entry["name"] + ".json")
        self.save()

    def save(self):
        self.path.write_text(json.dumps(self.entry))

    def check(self):
        self.save()
        return extensions.validate(self.root, self.path)

    def add_prepared(self):
        source = self.entry["source_weights"]
        receipt = {
            "format": "BONAIRE-PREPARED-WEIGHTS-RECEIPT-1",
            "package": self.entry["name"], "state": "prepared",
            "contains_weights": True, "inference_supported": False,
            "manifest_sha256": "a" * 64, "source": copy.deepcopy(source),
            "source_reconstruction": {"sha256": source["published_sha256"],
                                      "bytes": source["published_file_bytes"], "byte_exact": True},
            "files": {name: {"bytes": 128, "sha256": "b" * 64}
                      for name in extensions.PAYLOADS},
        }
        self.receipt = receipt
        self.receipt_path = self.root / "prepared.json"
        self.save_prepared()

    def save_prepared(self):
        self.receipt_path.write_text(json.dumps(self.receipt))
        self.entry["prepared_receipt"] = {
            "path": "prepared.json", "sha256": hashlib.sha256(self.receipt_path.read_bytes()).hexdigest()}

    def test_research_remains_nonrunnable(self):
        result = self.check()
        self.assertEqual(result["state"], "research")
        self.assertIs(result["inference_supported"], False)
        self.assertIs(result["console_qualified"], False)
        self.assertIs(result["source_digest_verified"], False)

    def test_prepared_receipt_never_promotes_inference(self):
        self.add_prepared()
        result = self.check()
        self.assertEqual(result["state"], "prepared")
        self.assertIs(result["inference_supported"], False)
        self.assertIs(result["console_qualified"], False)

    def test_artifact_package_id_can_name_its_exact_quantization(self):
        self.add_prepared()
        self.receipt["package"] = "ternary-bonsai-2-9b-ptq"
        self.save_prepared()
        self.assertEqual(self.check()["state"], "prepared")

    def test_inventory_provenance_flag_is_not_source_identity(self):
        self.add_prepared()
        self.receipt["source"]["whole_file_digest_verified"] = False
        self.save_prepared()
        self.assertEqual(self.check()["state"], "prepared")

    def test_cannot_self_attest_inference(self):
        self.entry["inference_supported"] = True
        with self.assertRaisesRegex(ValueError, "fields must"):
            self.check()

    def test_wrong_device_or_isa_rejected(self):
        for field, value in (("device", "other-console"), ("isa", "gfx1151")):
            original = self.entry["target"][field]
            self.entry["target"][field] = value
            with self.assertRaisesRegex(ValueError, "original 2013"):
                self.check()
            self.entry["target"][field] = original

    def test_boolean_is_not_a_contract_version(self):
        self.entry["target"]["package_contract"] = True
        with self.assertRaisesRegex(ValueError, "original 2013"):
            self.check()

    def test_reconstruction_must_match_source_identity(self):
        self.add_prepared()
        self.receipt["source_reconstruction"]["sha256"] = "0" * 64
        self.save_prepared()
        with self.assertRaisesRegex(ValueError, "reconstruct the exact"):
            self.check()

    def test_equal_hash_with_wrong_source_size_rejected(self):
        self.add_prepared()
        self.receipt["source_reconstruction"]["bytes"] -= 1
        self.save_prepared()
        with self.assertRaisesRegex(ValueError, "reconstruct the exact"):
            self.check()

    def test_missing_payload_identity_rejected(self):
        self.add_prepared()
        del self.receipt["files"]["source.padding.bin"]
        self.save_prepared()
        with self.assertRaisesRegex(ValueError, "required payload"):
            self.check()

    def test_receipt_cannot_claim_runtime_ready(self):
        self.add_prepared()
        self.receipt["inference_supported"] = True
        self.save_prepared()
        with self.assertRaisesRegex(ValueError, "deny inference"):
            self.check()

    def test_receipt_cannot_change_published_quantization(self):
        self.add_prepared()
        self.receipt["source"]["file"] = "different-quant.gguf"
        self.save_prepared()
        with self.assertRaisesRegex(ValueError, "source differs"):
            self.check()

    def test_changed_evidence_rejected_without_new_hash(self):
        self.add_prepared()
        self.receipt_path.write_text(self.receipt_path.read_text() + " ")
        with self.assertRaisesRegex(ValueError, "reference hash differs"):
            self.check()

    def test_recipe_cannot_reference_another_model(self):
        recipe = self.root / "recipe.json"
        recipe.write_text('{"package":"another-model"}')
        self.entry["recipe"] = {"path": "recipe.json", "sha256": extensions.sha256_file(recipe)}
        with self.assertRaisesRegex(ValueError, "another package"):
            self.check()

    def test_reference_path_cannot_escape_through_symlink(self):
        self.add_prepared()
        link = self.root / "link.json"
        link.symlink_to(self.receipt_path)
        self.entry["prepared_receipt"]["path"] = "link.json"
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.check()

    def test_duplicate_json_fields_rejected(self):
        self.path.write_text('{"format":"BONAIRE-EXTENSION-1","format":"BONAIRE-EXTENSION-1"}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            extensions.validate(self.root, self.path)

    def test_source_url_cannot_carry_credentials(self):
        self.entry["source"]["repository"] = "https://token@example.com/source"
        with self.assertRaisesRegex(ValueError, "without credentials"):
            self.check()

    def test_source_digest_uses_path_and_contents_and_ignores_git_directory(self):
        source = self.root / "source"
        source.mkdir()
        (source / "a").write_bytes(b"first")
        (source / ".git").mkdir()
        (source / ".git/config").write_bytes(b"ignored")
        expected = "sha256:" + hashlib.sha256(b"a\0first").hexdigest()
        self.assertEqual(extensions.tree_digest(source), expected)
        (source / "a").rename(source / "b")
        self.assertNotEqual(extensions.tree_digest(source), expected)

    def test_source_digest_refuses_symlinks(self):
        source = self.root / "source"
        source.mkdir()
        (source / "a").symlink_to(self.path)
        with self.assertRaisesRegex(ValueError, "symlink"):
            extensions.tree_digest(source)

    def test_stale_index_fails_until_regenerated(self):
        self.assertEqual(extensions.main(["--root", str(self.root), "index"]), 0)
        self.assertEqual(extensions.main(["--root", str(self.root), "check"]), 0)
        self.entry["description"] = "Changed after index generation"
        self.save()
        self.assertEqual(extensions.main(["--root", str(self.root), "check"]), 1)

    def schema_validator(self):
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / "extensions/schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        return Draft202012Validator(schema)

    def test_json_schema_accepts_every_current_entry(self):
        validator = self.schema_validator()
        for path in sorted((ROOT / "extensions/entries").glob("*.json")):
            with self.subTest(entry=path.name):
                validator.validate(json.loads(path.read_text()))

    def test_json_schema_and_checker_agree_on_semver(self):
        validator = self.schema_validator()
        for version in ("0.1.0", "12.34.567", "0x1x0", "01.2.3", "1.2", "1.2.3.4"):
            with self.subTest(version=version):
                self.entry["version"] = version
                expected = bool(extensions.VERSION.fullmatch(version))
                self.assertEqual(validator.is_valid(self.entry), expected)
                if expected:
                    self.check()
                else:
                    with self.assertRaises(ValueError):
                        self.check()

    def test_json_schema_and_checker_agree_on_urls_and_unknown_claims(self):
        validator = self.schema_validator()
        for url, expected in (("https://source.example/source", True),
                              ("https://example.com/a b", False),
                              ("https://token@example.com/source", False),
                              ("http://example.com/source", False),
                              ("https://example.com/source#fragment", False)):
            with self.subTest(url=url):
                self.entry["source"]["repository"] = url
                self.assertEqual(validator.is_valid(self.entry), expected)
                if expected:
                    self.check()
                else:
                    with self.assertRaises(ValueError):
                        self.check()
        self.entry["source"]["repository"] = "https://source.example/source"
        self.entry["inference_supported"] = True
        self.assertFalse(validator.is_valid(self.entry))
        with self.assertRaises(ValueError):
            self.check()


if __name__ == "__main__":
    unittest.main()
