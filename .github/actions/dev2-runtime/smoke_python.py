import io
import numpy as np
from PIL import Image
from jsonschema import Draft202012Validator

a = np.array([[1, 2], [3, 4]], dtype=np.float64)
assert np.allclose(a @ np.linalg.inv(a), np.eye(2))
pixels = np.zeros((8, 8, 4), dtype=np.uint8)
pixels[2:6, 2:6] = [255, 0, 0, 255]
buf = io.BytesIO()
Image.fromarray(pixels).save(buf, format="PNG")
buf.seek(0)
with Image.open(buf) as im:
    assert np.array_equal(np.asarray(im), pixels)
validator = Draft202012Validator({"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}}})
validator.validate({"id": "smoke"})
assert not validator.is_valid({"id": 1})
assert not validator.is_valid({})
print("DEV2_SMOKE_PYTHON_OK")
