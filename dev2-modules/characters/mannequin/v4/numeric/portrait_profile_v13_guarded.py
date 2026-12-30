"""Preserve original V13 profile stages and register an additional eye-protected
hair stage for the remainder of the same authorized frame."""
import portrait_profile_v13 as base
import portrait_hair_v13_eye_guarded as guarded
base.STAGES['hair13guard']=guarded
Geometry=base.Geometry
registry=base.registry
guard=base.guard
sha=base.sha
