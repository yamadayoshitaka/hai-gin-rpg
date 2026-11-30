# 灰銀のレゾナンス：4方向画像投影・独立顔再構成（P22）
This is the permanent project-specific production method, not a generic face morphing method. Future chats: retrieve this file and the latest self-contained P22_face_reconstruction_tool.zip before modifying faces.
1. Generate and preserve character-specific front, right profile, back, oblique reference images. Register fixed source hashes, equal-scale aligned crops, and actual pixel masks. Do not substitute generic estimates or a common female face.
2. Build independent per-character head/hair/bust geometry from the actual four image silhouettes (signed distance fields, regularized volume, marching cubes). Keep all 12 reference crops and all original artwork.
3. Reproject actual 3D triangles onto the four source views, measure IoU, and compare image overlays internally. Improve geometry and vertex colors separately. Prefer anatomical landmarks and separate mesh topology to arbitrary face scaling.
4. P21: Taubin smoothing, localized facial relief, stable angular image colour weights, sRGB to linear conversion, metallic=0.
5. P22: ten guarded geometry passes, each seven weighted Laplacian smoothing steps with mild anti-shrink and 1.2% P21 anchor. Protect midline nose/lips. Accept only when each raster IoU remains >= initial - .018 and RMS Laplacian displacement does not increase. If rejected try half-step; otherwise revert. Then reproject 512px artwork with front/side/back/oblique sector weights, reject pale background, preserve front eye/face detail, infer crown with color limits. Verify actual GLB watertight and finite. Render 4 directions plus top internally. Record each iteration in audit.json.
6. Do not equate silhouette IoU or smoothness with visual approval. Present GLB for review; avoid unnecessary deployment. Game integration only after separate eyes, eyelids, mouth/teeth, hair/beard anatomy, material and facial morphs are completed and checked.
## Recovery
Self-contained archive P22_face_reconstruction_tool.zip contains P19_four_view_reference_master.zip, p20_reconstruct.py, P21/refine_p21.py, P22/refine_p22.py, audit.json, latest three GLBs. Extract archive into ROOT and run:
python -m pip install numpy scipy scikit-image opencv-python pillow trimesh numba
python ROOT/p20_reconstruct.py ROOT/P19_four_view_reference_master.zip ROOT/P20
python ROOT/P21/refine_p21.py ROOT
python ROOT/P22/refine_p22.py ROOT
Do not delete reference assets or latest standalone restoration package. Do not preserve intermediate GLBs unnecessarily; regenerate with code. Original binary images are in the archive, not committed to this repository. This repository document is a project workflow registration, not an installed ChatGPT plugin.
## P22 measured
Commander 10/10 accepted, Laplacian RMS .045299 -> .030282 px. Garan 10/10 .046266 -> .030260. Shion 10/10 .050032 -> .033701. All watertight. Remaining side seams and fused static mesh, unrigged. No production deploy.