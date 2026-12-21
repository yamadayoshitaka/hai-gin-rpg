import sys
from PIL import Image

with Image.open(sys.argv[1]) as im:
    assert im.format == "PNG", "Expected PNG"
    assert im.mode == "RGBA", "Expected RGBA"
    assert im.size == (128, 128), "Unexpected resolution"
    alpha = im.getchannel("A")
    assert alpha.getextrema() == (0, 255), "Missing transparent or opaque pixels"
    bbox = alpha.getbbox()
    assert bbox is not None, "Empty render"
    assert 0 < bbox[0] < bbox[2] < 128 and 0 < bbox[1] < bbox[3] < 128, "Clipped foreground"
    coverage = sum(alpha.histogram()[128:]) / (128 * 128)
    assert 0.01 < coverage < 0.8, "Unexpected foreground coverage"
    print("DEV2_SMOKE_ALPHA_OK", bbox, coverage)
