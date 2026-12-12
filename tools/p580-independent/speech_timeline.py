"""Consume externally aligned phoneme timestamps; no guessed audio alignment."""
import math
VOWELS={"a":"a","i":"i","u":"u","e":"e","o":"o","あ":"a","い":"i","う":"u","え":"e","お":"o"}
def animate(obj,segments,duration,fps=30):
    if not math.isfinite(duration) or duration<=0 or fps<=0: raise ValueError("Invalid audio duration")
    keys=obj.data.shape_keys
    if keys is None: raise ValueError("Missing mouth shape keys")
    names=("a","i","u","e","o","closed")
    if any(n not in keys.key_blocks for n in names): raise ValueError("Incomplete mouth keys")
    def pose(t,active):
        frame=1+t*fps
        for n in names:
            k=keys.key_blocks[n]; k.value=float(n==active); k.keyframe_insert(data_path="value",frame=frame)
    pose(0,"closed")
    previous=0.
    for segment in segments:
        start,end=float(segment["start"]),float(segment["end"])
        if not (previous<=start<end<=duration): raise ValueError("Invalid phoneme timestamps")
        active=VOWELS.get(segment["phoneme"],"closed")
        if start>previous: pose(previous,"closed")
        fade=min(.04,(end-start)/3)
        pose(start,"closed"); pose(start+fade,active); pose(end-fade,active); pose(end,"closed")
        previous=end
    pose(duration,"closed")
    return {"duration":duration,"segments":len(segments),"alignment_verified":False,"speech_sync_gate":False}
