"""Synthetic GLB regression tests; no changes to game assets or object master."""
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("audit_asset_categories.py")
spec = importlib.util.spec_from_file_location("nature_audit", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def glb_bytes(document, binary=b""):
    payload = json.dumps(document, separators=(",", ":")).encode("utf-8")
    payload += b" " * ((-len(payload)) % 4)
    chunks = [struct.pack("<I4s", len(payload), b"JSON") + payload]
    if binary:
        binary += b"\\0" * ((-len(binary)) % 4)
        chunks.append(struct.pack("<I4s", len(binary), bytes((66, 73, 78, 0))) + binary)
    body = b"".join(chunks)
    return struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body


class AuditGlbTest(unittest.TestCase):
    def check_document(self, document, binary=b""):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.glb"
            path.write_bytes(glb_bytes(document, binary))
            return audit.inspect_glb(path)

    def test_valid_unindexed_triangle(self):
        doc = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 36}],
               "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 36}],
               "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
               "materials": [{}]}
        result = self.check_document(doc, bytes(36))
        self.assertEqual(result["triangleCount"], 1)
        self.assertTrue(result["checks"]["binChunkPresent"])
        self.assertTrue(result["checks"]["pbrDefined"])
        self.assertFalse(result["checks"]["explicitPbrParameters"])
        self.assertEqual(audit.classify_glb_issues(result)["hardFailures"], [])

    def test_declared_binary_buffer_without_bin_chunk_is_hard_failure(self):
        doc = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 36}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
               "accessors": [{"count": 3, "type": "VEC3", "componentType": 5126}]}
        result = self.check_document(doc)
        self.assertFalse(result["checks"]["requiredBinaryPayloadPresent"])
        self.assertIn("REQUIRED_BINARY_PAYLOAD_MISSING",
                      audit.classify_glb_issues(result)["hardFailures"])

    def test_declared_binary_length_exceeds_actual_payload(self):
        doc = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 72}],
               "bufferViews": [{"buffer": 0, "byteLength": 36}],
               "accessors": [{"bufferView": 0, "count": 3, "type": "VEC3", "componentType": 5126}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}]}
        result = self.check_document(doc, bytes(36))
        self.assertTrue(result["checks"]["binChunkPresent"])
        self.assertFalse(result["checks"]["declaredBinaryLengthFits"])
        self.assertIn("DECLARED_BINARY_LENGTH_EXCEEDS_PAYLOAD",
                      audit.classify_glb_issues(result)["hardFailures"])

    def test_buffer_view_cannot_exceed_declared_buffer(self):
        doc = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 36}],
               "bufferViews": [{"buffer": 0, "byteOffset": 20, "byteLength": 24}],
               "accessors": [{"bufferView": 0, "count": 3, "type": "VEC3", "componentType": 5126}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}]}
        result = self.check_document(doc, bytes(36))
        self.assertEqual(result["invalidBufferViewIndices"], [0])
        self.assertIn("BUFFERVIEWSWITHINDECLAREDBUFFERS_NOT_VERIFIED",
                      audit.classify_glb_issues(result)["hardFailures"])

    def test_accessor_byte_range_overflows_buffer_view(self):
        doc = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 36}],
               "bufferViews": [{"buffer": 0, "byteLength": 36}],
               "accessors": [{"bufferView": 0, "byteOffset": 8, "count": 3,
                              "type": "VEC3", "componentType": 5126}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}]}
        result = self.check_document(doc, bytes(36))
        self.assertEqual(result["invalidAccessorByteRanges"], [0])
        self.assertIn("ACCESSORBYTERANGESVALID_NOT_VERIFIED",
                      audit.classify_glb_issues(result)["hardFailures"])

    def test_invalid_accessor_reference(self):
        doc = {"asset": {"version": "2.0"}, "accessors": [{"bufferView": 4, "count": 3}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}]}
        result = self.check_document(doc)
        self.assertEqual(result["invalidAccessorIndices"], [0])
        self.assertFalse(result["checks"]["accessorReferencesValid"])
        self.assertIn("ACCESSORREFERENCESVALID_NOT_VERIFIED", audit.classify_glb_issues(result)["hardFailures"])

    def test_real_master_guardrail_cannot_bypass_quality_gate(self):
        master = SCRIPT.parent.parents[2] / "registry.json"
        data = json.loads(master.read_text(encoding="utf-8"))
        matches = [row for row in data["items"] if row.get("id") == "FIELD_GUARDRAIL_001"]
        self.assertEqual(len(matches), 1, "guardrail must exist exactly once in object master")
        guardrail = matches[0]
        self.assertEqual(guardrail.get("placementRole"), "road_guardrail")
        self.assertTrue(guardrail.get("viewerEnabled"))
        self.assertTrue(guardrail.get("candidateModel", "").endswith(".glb"))
        if not guardrail.get("approved"):
            self.assertFalse(guardrail.get("registrationReady"),
                             "unapproved guardrail must not become placement-ready")
        self.assertEqual(guardrail.get("status"), "candidate")

    def test_guardrail_prototype_cannot_be_published(self):
        root = SCRIPT.parent.parents[2]
        metadata = json.loads((root / "generated/FIELD_GUARDRAIL_001/candidate.json").read_text(encoding="utf-8"))
        structure = json.loads((root / "generated/FIELD_GUARDRAIL_001/structure.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["assetId"], "FIELD_GUARDRAIL_001")
        self.assertEqual(metadata["sourceMode"], "structured_prototype")
        self.assertTrue(metadata["approvalRequired"])
        self.assertFalse(metadata["registrationReady"])
        self.assertFalse(metadata["publicationAllowed"])
        self.assertEqual(structure["objectId"], "FIELD_GUARDRAIL_001")
        self.assertTrue(structure["parts"])
        self.assertTrue(all(part.get("shape") == "box" for part in structure["parts"]),
                        "current guardrail is a box prototype, not verified photoreal geometry")

    def test_existing_guardrail_is_roads_only_and_unapproved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "dev2-modules" / "objects"
            root.mkdir(parents=True)
            registry = root / "registry.json"
            registry.write_text(json.dumps({"items": [
                {"id": "FIELD_GUARDRAIL_001", "categoryId": "building",
                 "placementRole": "road_guardrail", "approved": False,
                 "candidateModel": "generated/FIELD_GUARDRAIL_001/candidate.glb"}
            ]}), encoding="utf-8")
            roads = audit.inventory_registry(registry, "roads")
            trees = audit.inventory_registry(registry, "trees")
            self.assertEqual(roads["mapTileCount"], 1)
            self.assertEqual(trees["mapTileCount"], 0)
            self.assertFalse(roads["items"][0]["approved"])
            self.assertEqual(roads["summary"]["missingInCheckout"], 1)

    def test_current_master_all_relevant_rows_classified_once(self):
        master = SCRIPT.parent.parents[2] / "registry.json"
        items = json.loads(master.read_text(encoding="utf-8"))["items"]
        coverage = audit.master_coverage(items)
        self.assertEqual(coverage["total"], coverage["classified"])
        self.assertEqual(coverage["unclassified"], [])
        self.assertEqual(coverage["duplicateIds"], [])
        self.assertIn("NATURE_REBUILD_FORESTFLOOR_REVISION", coverage["groups"]["vegetation"])
        self.assertIn("PHOTO_PBR_RESEARCH_ROAD_20261226", coverage["groups"]["roads"])

    def test_lineage_conflict_and_unknown_fail_coverage(self):
        rows = [{"id": "UNKNOWN", "categoryId": "map_tile"},
                {"id": "NATURE_REBUILD_ROAD_REVISION", "domain": "map_tile",
                 "generationRecipeKey": "grass"}]
        cover = audit.master_coverage(rows)
        self.assertEqual(cover["classified"], 0)
        self.assertEqual(len(cover["unclassified"]), 2)

    def test_missing_reference_and_unsafe_paths_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "dev2-modules" / "objects"
            root.mkdir(parents=True)
            registry = root / "registry.json"
            registry.write_text(json.dumps({"items": [
                {"id": "NATURE_REBUILD_ROAD", "categoryId": "map_tile",
                 "candidateModel": "../../../outside.glb"},
                {"id": "NATURE_REBUILD_COBBLESTONE", "categoryId": "map_tile"},
                {"id": "PHOTO_PBR_RESEARCH_ROAD_20261226", "categoryId": "map_tile",
                 "candidateModel": "absent.glb"}
            ]}), encoding="utf-8")
            report = audit.audit("roads", {"items": [{"key": "road", "name": "road",
                                 "shape": "ground", "source": "test"}]}, registry=registry)
            summary = report["masterInventory"]["summary"]
            self.assertEqual(summary["unsafePaths"], 1)
            self.assertEqual(summary["missingInCheckout"], 1)
            self.assertEqual(summary["noModelReferences"], 1)
            self.assertTrue(audit.regression_failed(report))

    def test_truncated_header_is_hard_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.glb"
            path.write_bytes(b"bad")
            result = audit.inspect_glb(path)
            self.assertIn("GLB_HEADER_TRUNCATED", audit.classify_glb_issues(result)["hardFailures"])


if __name__ == "__main__":
    unittest.main()
