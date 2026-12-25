"""HTTP smoke for the exact registry/list/viewer and candidate GLB paths.

This checks served files and MIME/bytes, not WebGL or image quality.
"""
import contextlib
import http.server
import json
import pathlib
import socketserver
import struct
import threading
import urllib.request
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WEBROOT = ROOT / "dev2-modules/objects"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEBROOT), **kwargs)

    def log_message(self, *_):
        pass


class HTTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


class TreeMasterHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def get(self, path):
        with urllib.request.urlopen(self.base + "/" + path, timeout=8) as response:
            self.assertEqual(response.status, 200)
            return response.read(), response.headers.get_content_type()

    def test_real_http_routes_from_master(self):
        registry_data, content_type = self.get("registry.json")
        self.assertEqual(content_type, "application/json")
        items = json.loads(registry_data)["items"]
        for page in ("registry.html", "viewer.html"):
            body, mime = self.get(page)
            self.assertEqual(mime, "text/html")
            self.assertGreater(len(body), 1000)
        for species in ("BROADLEAF", "CONIFER"):
            object_id = f"NATURE_TREE_VOLUMETRIC_{species}_CANDIDATE"
            item = next(x for x in items if x["id"] == object_id)
            self.assertTrue(item["viewerEnabled"])
            self.assertEqual(item["status"], "candidate")
            self.assertFalse(item["approved"])
            self.assertFalse(item["registrationReady"])
            self.assertEqual(item["visualReview"], "pending")
            self.assertNotEqual(item.get("status"), "approved")
            for gate in ("photorealistic", "geometry", "pbrMaterials", "seams", "mobilePerformance"):
                self.assertFalse(item["qualityReview"][gate], f"{object_id}: {gate} must fail closed")
            model_path = item["candidateModel"]
            self.assertFalse(model_path.startswith("/"))
            self.assertNotIn("..", pathlib.PurePosixPath(model_path).parts)
            self.assertEqual(pathlib.PurePosixPath(model_path).suffix, ".glb")
            with urllib.request.urlopen(urllib.request.Request(self.base + "/" + model_path, method="HEAD"), timeout=8) as head:
                self.assertEqual(head.status, 200)
                self.assertIn(head.headers.get_content_type(), ("model/gltf-binary", "application/octet-stream"))
                length = head.headers.get("Content-Length")
                if length is not None:
                    self.assertGreater(int(length), 2000)
            body, mime = self.get(model_path)
            self.assertIn(mime, ("model/gltf-binary", "application/octet-stream"))
            self.assertEqual(struct.unpack_from("<4sII", body), (b"glTF", 2, len(body)))
            self.assertGreater(len(body), 2000)
            if length is not None:
                self.assertEqual(int(length), len(body), f"{object_id}: HEAD/GET length mismatch")


if __name__ == "__main__":
    unittest.main()
