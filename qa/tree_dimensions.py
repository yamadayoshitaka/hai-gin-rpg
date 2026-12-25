#!/usr/bin/env python3
"""Fail-closed dimensional contract for next-generation tree candidates.

This module does not generate assets, change registry entries or approve quality.
Run: python3 -m unittest discover -s qa -p 'test_tree_dimensions.py'
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class TreeDimensions:
    species: str
    height_m: float
    crown_width_m: float
    trunk_diameter_m: float
    clear_stem_m: float

    def validate(self):
        if self.species not in ("broadleaf", "conifer"):
            raise ValueError("unsupported species")
        vals = (self.height_m, self.crown_width_m,
                self.trunk_diameter_m, self.clear_stem_m)
        if not all(isfinite(v) for v in vals):
            raise ValueError("non-finite dimensions")
        if min(vals) <= 0 or self.clear_stem_m >= self.height_m:
            raise ValueError("invalid positive dimensions / clear stem")
        if self.trunk_diameter_m >= self.crown_width_m:
            raise ValueError("trunk must be narrower than crown")
        if self.crown_width_m > 1.5 * self.height_m:
            raise ValueError("implausible crown-to-height ratio")
        return self

    @property
    def crown_radius_m(self):
        return self.crown_width_m / 2

    @property
    def trunk_radius_m(self):
        return self.trunk_diameter_m / 2


# Initial adult references, not mandatory bounds for every age or habitat.
ADULT_REFERENCE = {
    "broadleaf": TreeDimensions("broadleaf", 12.0, 8.0, 0.55, 3.0),
    "conifer": TreeDimensions("conifer", 16.0, 5.5, 0.45, 2.0),
}


def validate_candidate_metadata(metadata):
    """Require independently measured geometry and block implicit approval."""
    if metadata.get("approved") is not False or metadata.get("registryMutation") is not False:
        raise ValueError("candidate must remain unapproved and isolated")
    d = TreeDimensions(**metadata["dimensions"]).validate()
    measured = metadata["measuredBoundsM"]
    for key, expected in (("height", d.height_m), ("width", d.crown_width_m)):
        actual = float(measured[key])
        if not isfinite(actual) or abs(actual - expected) > max(0.05, expected * 0.03):
            raise ValueError("measured bounds do not match requested meters: " + key)
    pbr = metadata.get("pbrEvidence")
    cycles = metadata.get("cyclesEvidence")
    if not isinstance(pbr, dict) or pbr.get("pbrVerified") is not True or pbr.get("syntheticFixture") is not False or pbr.get("requiresManualPhotoAndLicenseReview") is not False:
        raise ValueError("independently verified non-synthetic photo-PBR evidence required")
    if not isinstance(cycles, dict) or cycles.get("renderFilesValidated") is not True or not cycles.get("reviewedBy"):
        raise ValueError("reviewed multi-angle Cycles evidence required")
    if metadata.get("photorealismVerified") is not False:
        raise ValueError("automatic geometry QA cannot assert visual acceptance")
    return d
