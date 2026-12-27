"""Single generation/registration eligibility policy. Never grants visual approval."""
import json
from pathlib import Path

LIMIT = 5


def candidate_decision(by_id, key):
    canonical = "NATURE_REBUILD_" + key.upper()
    revision = canonical + "_REVISION"
    oid = revision if revision in by_id else canonical
    prior = by_id.get(oid)
    if prior is None:
        return oid, "ELIGIBLE"
    if prior.get("status") == "approved" or prior.get("approved") is True or prior.get("registrationReady") is True:
        return oid, "PROTECTED_APPROVED"
    if prior.get("status") != "candidate":
        return oid, "UNKNOWN_STATUS"
    cycle = prior.get("photorealRevisionCycle")
    if type(cycle) is not int or not 0 <= cycle <= LIMIT:
        return oid, "INVALID_REVISION_COUNT"
    if prior.get("visualReview") == "seam_review_pending":
        return oid, "AWAITING_SEAM_QA"
    if cycle >= LIMIT:
        return oid, "EXHAUSTED"
    if prior.get("visualReview") == "pending":
        return oid, "PENDING_VISUAL_REVIEW"
    if prior.get("visualReview") != "rejected":
        return oid, "UNKNOWN_REVIEW_STATE"
    if prior.get("generationHoldReason"):
        return oid, "DESIGN_HOLD"
    return oid, "ELIGIBLE"


def plan(registry, keys, known):
    ids = {row["id"]: row for row in registry["items"]}
    if len(ids) != len(registry["items"]):
        raise ValueError("DUPLICATE_MASTER_ID")
    if len(keys) != len(set(keys)) or not set(keys) <= set(known):
        raise ValueError("UNKNOWN_OR_DUPLICATE_RECIPE_KEY")
    return [{"key": key, "id": oid, "decision": decision}
            for key in keys for oid, decision in [candidate_decision(ids, key)]]


def from_root(root, keys):
    recipes = json.loads((root / "unified/engine/nature/recipes.json").read_text())
    registry = json.loads((root / "registry.json").read_text())
    return plan(registry, keys, [r["key"] for r in recipes["items"]])
