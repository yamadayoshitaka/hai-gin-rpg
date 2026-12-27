"""Fail-closed contract for future anatomical quad generator; no geometry approval."""
from dataclasses import dataclass
from typing import Sequence

REQUIRED_REGIONS = frozenset(("torso","pelvis","neck","head","face","left_shoulder","right_shoulder","left_arm","right_arm","left_hand_five_fingers","right_hand_five_fingers","left_leg","right_leg","left_foot","right_foot"))
FORBIDDEN_FINAL_METHODS = frozenset(("ELLIPSOID_ASSEMBLY","VOXEL_REMESH","BLENDER_SKIN"))
@dataclass(frozen=True)
class MeshAudit:
    vertices: int
    faces: int
    components: int
    boundary_edges: int
    nonmanifold_edges: int
    quad_faces: int
    regions: Sequence[str]
    method: str
    rigged: bool
    uv_valid: bool
    weight_valid: bool
    morph_valid: bool
    render_views: Sequence[str]
    human_approved: bool = False

def validate_candidate(a: MeshAudit) -> dict:
    failures=[]
    if a.method in FORBIDDEN_FINAL_METHODS: failures.append("forbidden_final_method")
    if a.vertices<=0 or a.faces<=0: failures.append("empty_mesh")
    if a.components!=1 or a.boundary_edges or a.nonmanifold_edges: failures.append("nonmanifold_or_disconnected")
    if a.quad_faces/a.faces < .95 if a.faces>0 else True: failures.append("insufficient_quads")
    if not REQUIRED_REGIONS.issubset(a.regions): failures.append("missing_anatomical_regions")
    if not all((a.rigged,a.uv_valid,a.weight_valid,a.morph_valid)): failures.append("deformation_contract")
    if not {"front","side","back"}.issubset(a.render_views): failures.append("missing_views")
    return {"structural_pass":not failures,"failures":failures,"approved":False,"placementAllowed":False,"publicationAllowed":False,"human_review_pending":not a.human_approved}
