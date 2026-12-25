"""Fail-closed check: tree candidate GLBs must be registered before viewer, never placeable."""
import hashlib
import json
import struct
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
OBJECTS = ROOT / "dev2-modules/objects"


class TreeMasterViewerRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads((OBJECTS / "registry.json").read_text(encoding="utf-8"))
        cls.viewer = (OBJECTS / "viewer.html").read_text(encoding="utf-8")
        cls.listing = (OBJECTS / "registry.html").read_text(encoding="utf-8")
        cls.graph = (OBJECTS / "object-graph.mjs").read_text(encoding="utf-8")

    def test_both_tree_candidates_registered_with_actual_glb(self):
        ids = [x["id"] for x in self.registry["items"]]
        self.assertEqual(len(ids), len(set(ids)), "duplicate central master IDs")
        for species in ("BROADLEAF", "CONIFER"):
            key = f"NATURE_TREE_VOLUMETRIC_{species}_CANDIDATE"
            item = next(x for x in self.registry["items"] if x["id"] == key)
            self.assertEqual(item["status"], "candidate")
            self.assertTrue(item["viewerEnabled"])
            self.assertFalse(item["approved"])
            self.assertFalse(item["registrationReady"])
            self.assertFalse(item["qualityReview"]["photorealistic"])
            self.assertFalse(item["qualityReview"]["mobilePerformance"])
            self.assertEqual(item["categoryId"], "map_tile")
            model = item["candidateModel"]
            self.assertTrue(model.startswith("unified/engine/candidates/" + key + "/"))
            data = (OBJECTS / model).read_bytes()
            self.assertGreater(len(data), 2000)
            self.assertEqual(struct.unpack_from("<4sII", data), (b"glTF", 2, len(data)))
            if item.get("candidateRevision"):
                self.assertEqual(hashlib.sha256(data).hexdigest(), item["candidateRevision"])
            self.assertIn(key, model)
            # Inspect the embedded glTF JSON chunk; a valid GLB header alone is insufficient.
            chunk_len, chunk_type = struct.unpack_from("<I4s", data, 12)
            self.assertEqual(chunk_type, b"JSON")
            self.assertGreater(chunk_len, 100)
            self.assertLessEqual(chunk_len + 20, len(data))
            gltf = json.loads(data[20:20 + chunk_len].decode("utf-8"))
            self.assertEqual(gltf["asset"]["version"], "2.0")
            self.assertTrue(gltf.get("scenes"))
            self.assertTrue(gltf.get("nodes"))
            self.assertTrue(gltf.get("meshes"))
            self.assertTrue(gltf.get("materials"))
            self.assertEqual(gltf.get("scene", 0), 0)
            self.assertTrue(gltf.get("buffers"))
            self.assertTrue(gltf.get("bufferViews"))
            self.assertTrue(gltf.get("accessors"))
            for mesh in gltf["meshes"]:
                for primitive in mesh.get("primitives", []):
                    self.assertLess(primitive.get("material", 0), len(gltf["materials"]))
                    for accessor_index in primitive.get("attributes", {}).values():
                        self.assertGreaterEqual(accessor_index, 0)
                        self.assertLess(accessor_index, len(gltf["accessors"]))
            # GLB may contain geometry without photographic PBR; never infer visual approval.
            self.assertFalse(item["qualityReview"]["pbrMaterials"])
            self.assertTrue(any(mesh.get("primitives") for mesh in gltf["meshes"]))
            self.assertTrue(all("POSITION" in primitive.get("attributes", {})
                                for mesh in gltf["meshes"] for primitive in mesh.get("primitives", [])))

    def test_candidate_metadata_matches_master_and_blocks_quality_promotion(self):
        for species in ("BROADLEAF", "CONIFER"):
            key = f"NATURE_TREE_VOLUMETRIC_{species}_CANDIDATE"
            item = next(x for x in self.registry["items"] if x["id"] == key)
            meta_path = item["candidateMetadata"]
            self.assertTrue(meta_path.startswith(f"unified/engine/candidates/{key}/"))
            metadata = json.loads((OBJECTS / meta_path).read_text(encoding="utf-8"))
            self.assertEqual(metadata["species"], species.lower())
            self.assertEqual(metadata["dimensions"], item["dimensions"])
            self.assertFalse(metadata["approved"])
            self.assertFalse(metadata["photorealismVerified"])
            self.assertIsNone(metadata["pbrEvidence"])
            self.assertIsNone(metadata["cyclesEvidence"])
            self.assertTrue({"NO_LICENSED_PHOTO_PBR", "NO_MOBILE_PERFORMANCE_TEST"}.issubset(set(metadata["qualityBlockers"])))
            self.assertEqual(item["visualReview"], "pending")
            self.assertFalse(item["registrationReady"])
            self.assertGreater(metadata["triangles"], 0)
            self.assertLessEqual(metadata["triangles"], 20000)
            self.assertAlmostEqual(metadata["measuredBoundsM"]["height"], item["dimensions"]["height_m"], delta=0.02)

    def test_viewer_and_listing_resolve_only_from_master(self):
        self.assertIn("fetch('./registry.json", self.viewer)
        self.assertIn("buildObjectGraph(registry", self.viewer)
        self.assertIn("graph.resolve(id,{allowCandidate:true})", self.viewer)
        self.assertIn("model.src=candidateURL.href", self.viewer)
        self.assertIn("fetchTimeout('./registry.json", self.listing)
        self.assertIn("graph.resolve(x.id,{allowCandidate:true})", self.listing)

    def test_generator_keeps_quality_closed_and_real_geometry(self):
        generator = (OBJECTS / "unified/engine/build_volumetric_tree_blender.py").read_text(encoding="utf-8")
        registration = (ROOT / "qa/register_volumetric_tree_candidates.py").read_text(encoding="utf-8")
        self.assertIn("def leaf_blade(", generator)
        self.assertIn("flush_leaves()", generator)
        self.assertNotIn("primitive_ico_sphere_add", generator)
        self.assertIn('"approved":False', generator)
        self.assertIn('"photorealismVerified":False', generator)
        self.assertIn('"registrationReady": False', registration)
        self.assertIn('hashlib.sha256(glb).hexdigest()', registration)
        self.assertIn("REFUSE_OVERWRITE_GOOD_ASSET", registration)
        self.assertLess(registration.index("REFUSE_OVERWRITE_GOOD_ASSET"),
                        registration.index('(destination / "candidate.glb").write_bytes(glb)'))

    def test_conifer_main_limb_foliage_is_outside_twig_loops(self):
        import ast
        source = (OBJECTS / "unified/engine/build_volumetric_tree_blender.py").read_text(encoding="utf-8")
        ast.parse(source)
        self.assertIn("Add main-limb needle coverage once per branch", source)
        self.assertIn("2.399963229728653", source)
        self.assertIn("Phyllotactic spiral avoids stacked", source)
        self.assertIn("Crown-volume clusters: each twig carries a three-dimensional leaf rosette", source)
        self.assertIn("Distribute the same eight slender, needle-like meshes as a 3D tuft", source)
        self.assertIn("max(.022,branch_len*.026)", source)
        self.assertIn("max(.021,branch_len*.025)", source)
        self.assertIn("at=min(.94,max(.12,(q+rng.uniform(.05,1.10))/3.8))", source)
        self.assertIn('reach*rng.uniform(.49,1.13)', source)
        self.assertIn('reach*rng.uniform(.45,1.16)', source)
        self.assertIn("side*sign*branch_len*rng.uniform(.20,.39)", source)
        self.assertIn("if needle:", source)
        self.assertIn("for split in (-1,1):", source)
        self.assertIn("needle=True", source)
        self.assertIn("Two triangular faces per thin, bent needle", source)
        self.assertIn("azimuth_base=n*2.399963229728653", source)
        self.assertIn("cluster=p.lerp(end,rng.uniform(.70,.95))", source)
        marker = source.index("  # Add main-limb needle coverage once per branch")
        self.assertIn("  if args.species==\"conifer\":", source[marker:marker + 250])
        self.assertIn("   for needle in range(2):", source[marker:marker + 250])
        self.assertNotIn("    for needle in range(2):", source[marker:marker + 250])
        self.assertLess(marker, source.index("flush_leaves()\n# Join"))

    def test_quality_gate_cannot_place_unapproved_candidates(self):
        self.assertIn("q?.photorealistic===true", self.graph)
        self.assertIn("q?.mobilePerformance===true", self.graph)
        self.assertIn("isPhotorealisticApproved(row)", self.graph)
        for species in ("BROADLEAF", "CONIFER"):
            item = next(x for x in self.registry["items"] if x["id"] == f"NATURE_TREE_VOLUMETRIC_{species}_CANDIDATE")
            self.assertFalse(all(item["qualityReview"].get(k) is True for k in
                                 ("photorealistic", "geometry", "pbrMaterials", "seams", "mobilePerformance")))



    def test_candidate_cycles_images_registered_for_review_only(self):
        from pathlib import Path
        root=Path(__file__).resolve().parents[1]
        source=(root/'qa/register_volumetric_tree_candidates.py').read_text()
        workflow=(root/'.github/workflows/dev2-volumetric-trees.yml').read_text()
        self.assertIn('"reviewImages": review_images',source)
        self.assertIn('MISSING_CYCLES_REVIEW_IMAGE',source)
        self.assertIn('for angle in 0 120 240',workflow)
        self.assertIn('x["reviewImages"][view]',workflow)
        self.assertIn('"active": False',source)
        self.assertIn('"approved": False',source)

if __name__ == "__main__":
    unittest.main()
