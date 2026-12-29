import tempfile
import unittest
from pathlib import Path
from prepare_front_fit_ci import digest, validate, stage, verify

class FrontFitCI(unittest.TestCase):
    def sample(self, image_hash="a"*64, base_hash="b"*64):
        return {"image_path":"repo:images/顔.webp","image_sha256":image_hash,
                "base_path":"repo:assets/common.glb","base_sha256":base_hash}
    def test_bounds_and_default(self):
        x=validate(self.sample())
        self.assertEqual((x["rounds"],x["per_round"],x["jobs"]),(5,16,2))
        for k,v in (("rounds",6),("per_round",101),("jobs",0),("jobs",True)):
            with self.assertRaises(ValueError):validate(dict(self.sample(),**{k:v}))
    def test_authorization_only_exact_source_and_base(self):
        import json
        import prepare_front_fit_ci
        row=json.loads(Path(prepare_front_fit_ci.__file__).with_name("regression-authorizations.json").read_text())["generations"][0]
        exact=self.sample(row["source_sha256"],row["base_sha256"])
        self.assertEqual(validate(dict(exact,rounds=10))["rounds"],10)
        for cfg in (dict(exact,image_sha256="a"*64),dict(exact,base_sha256="b"*64)):
            with self.assertRaises(ValueError):validate(dict(cfg,rounds=6))
        with self.assertRaises(ValueError):validate(dict(exact,rounds=11))
    def test_no_arbitrary_paths_or_json(self):
        for spec in ("repo:../x.jpg","repo:/tmp/x.jpg","artifact:../x.jpg","https://example.test/x.jpg","repo:x.json"):
            with self.assertRaises(ValueError):validate(dict(self.sample(),image_path=spec))
        with self.assertRaises(ValueError):validate(dict(self.sample(),landmarks={}))
        with self.assertRaises(ValueError):validate(dict(self.sample(),base_sha256="nah"))
    def test_artifact_requires_identity(self):
        cfg=dict(self.sample(),base_path="artifact:common.glb")
        with self.assertRaises(ValueError):validate(cfg)
        cfg.update(artifact_run_id="123",artifact_name="common-source")
        self.assertEqual(validate(cfg)["artifact_run_id"],"123")
        with self.assertRaises(ValueError):validate(dict(cfg,artifact_name="bad\nname"))
    def test_staging_hash_guard_and_original_protection(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); repo=root/"repo"; artifact=root/"artifact"
            (repo/"images").mkdir(parents=True);artifact.mkdir()
            img=repo/"images/顔.webp";img.write_bytes(b"synthetic-image-data")
            glb=artifact/"common.glb";glb.write_bytes(b"synthetic-model-data")
            cfg=validate(dict(self.sample(digest(img),digest(glb)),
                         base_path="artifact:common.glb",artifact_run_id="1",
                         artifact_name="existing"))
            staged=stage(cfg,repo,artifact,root/"staging")
            verify(staged)
            self.assertEqual(Path(staged["image"]["staged"]).read_bytes(),img.read_bytes())
            self.assertEqual(Path(staged["base"]["staged"]).read_bytes(),glb.read_bytes())
            with self.assertRaises(ValueError):stage(dict(cfg,base_sha256="0"*64),repo,artifact,root/"bad")
            glb.write_bytes(b"changed")
            with self.assertRaises(ValueError):verify(staged)
    def test_symlink_escape_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); repo=root/"repo"; (repo/"images").mkdir(parents=True)
            outside=root/"outside.png";outside.write_bytes(b"private")
            (repo/"images/顔.webp").symlink_to(outside)
            cfg=validate(self.sample(digest(outside),"0"*64))
            with self.assertRaises(ValueError):stage(cfg,repo,root/"artifact",root/"staging")
if __name__=="__main__":unittest.main()

