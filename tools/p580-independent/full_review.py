import bpy, cv2, numpy as np
from pathlib import Path
from masks import process
from recognition import recognize, REGIONS
import mediapipe as mp

def run(head, components, cells, root, front):
    root=Path(root)
    report={"releaseApproved":False,"stages":{}}
    from hair_checkpoint import restore,save
    cached=restore(cells,root,head,components)
    if cached is not None:
        head,components,report=cached
        report["hair_checkpoint"]="restored"
    else:
        for c in cells:
            if c["group"]!="hair": continue
            target=root/"mask_review"/c["id"]; target.mkdir(parents=True,exist_ok=True)
            try:
                process(cv2.cvtColor(cv2.imread(c["processed_file"]),cv2.COLOR_BGR2RGB),target)
            except ValueError as e:
                report["stages"][c["id"]]=str(e)
        from hair_measurement_review import measure
        measurement=measure(cells,root)
        report['hair_measurement']={'records':len(measurement['records']),'semantic_registration_verified':False}
        from hair_preview import preview_hair
        try:
            from hair_registered_fit import register
            refs=register(cells,root,front)
            report["hair"]=preview_hair(head,cells,root,refs)
        except ValueError as e:
            report["hair"]={"status":"blocked","reason":str(e)}
        save(cells,root,head,components,report)
    # Source expression displacement in the frontal plane, normalized by stable nose/eye anchors.
    aliases={"joy":"joy","anger":"anger","sad":"sadness","surprise":"surprise","blink":"blink","eyes_closed":"blink","lips_closed":"closed"}
    aliases.update({"viseme_"+v.upper():v for v in "aiueo"})
    targets={}
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.7) as detector:
        def points(rgb):
            h,w=rgb.shape[:2]; ratio=min(1.,1024/max(h,w))
            a=cv2.resize(rgb,None,fx=ratio,fy=ratio)
            return recognize(a,detector)[0]/ratio
        try: neutral=points(front["rgb"])
        except ValueError: neutral=None
        if neutral is not None:
            stable=[33,263,168,1]
            p=front["projection"]; inverse=np.linalg.pinv(p[:,:3])
            for c in cells:
                name=aliases.get(c["id"].split("_",1)[-1])
                if name is None or name in targets: continue
                try: target=points(cv2.cvtColor(cv2.imread(c["processed_file"]),cv2.COLOR_BGR2RGB))
                except ValueError: continue
                a=target[stable]; b=neutral[stable]
                ac=a-a.mean(0); bc=b-b.mean(0)
                scale=float((ac*bc).sum()/max((ac*ac).sum(),1e-9))
                if scale<=0: continue
                target=(target-a.mean(0))*scale+b.mean(0)
                delta=(target-neutral)@inverse.T
                for obj in [head]+components:
                    ids=list(REGIONS.get(obj.name,sorted(set(i for r in REGIONS.values() for i in r))))
                    xy=np.array([tuple(v.co) for v in obj.data.vertices])@p[:,:3].T+p[:,3]
                    shift=np.zeros((len(xy),3)); weight=np.zeros(len(xy))
                    for i in ids:
                        w=np.maximum(0,1-np.linalg.norm(xy-neutral[i],axis=1)/(np.linalg.norm(p[0,:3])*.012))**2
                        shift+=w[:,None]*delta[i]; weight+=w
                    shift/=np.maximum(weight[:,None],1)
                    # Regularize viseme displacement over connected topology, preserving the neutral jaw.
                    if name in "aiueo" or name=="closed":
                        from scipy.sparse import csr_matrix
                        edges=np.array([tuple(e.vertices) for e in obj.data.edges],dtype=int)
                        if len(edges):
                            i,j=edges.T
                            adj=csr_matrix((np.ones(len(i)*2),(np.r_[i,j],np.r_[j,i])),shape=(len(xy),len(xy)))
                            degree=np.maximum(np.asarray(adj.sum(1)).ravel(),1)
                            lip=neutral[list(REGIONS["lips"])]
                            dist=np.min(np.linalg.norm(xy[:,None,:]-lip[None,:,:],axis=2),axis=1)
                            influence=np.clip(1-dist/(np.linalg.norm(p[0,:3])*.009),0,1)
                            for _ in range(6):
                                shift+=.35*influence[:,None]*((adj@shift)/degree[:,None]-shift)
                            # Bound displacement outside the measured lip region.
                            shift*=influence[:,None]
                    xyz=np.array([tuple(v.co) for v in obj.data.vertices])
                    depth=xyz@np.asarray(front["direction"])
                    shift[depth<np.median(depth)]=0
                    if obj.data.shape_keys is None: obj.shape_key_add(name="Basis")
                    key=obj.shape_key_add(name=name)
                    co=np.array([tuple(v.co) for v in obj.data.vertices])+shift
                    key.data.foreach_set("co",co.astype(np.float32).ravel())
                targets[name]=True
    from motion import expression_clips
    expression_clips({head.name:head},sorted(targets))
    report["expressions"]={"generated":sorted(targets),"clips_registered":sorted(targets),"verified":False}
    from motion import hair_motion
    for obj in list(bpy.context.scene.objects):
        if obj.type!="MESH" or not obj.name.startswith("hair_") or obj.hide_get(): continue
        xyz=np.array([tuple(v.co) for v in obj.data.vertices])
        if not len(xyz): continue
        z=xyz[:,2]; span=max(float(np.ptp(z)),1e-6)
        roots=np.flatnonzero(z>=z.max()-.15*span).tolist()
        offsets=np.zeros_like(xyz); offsets[:,0]=.003*((z.max()-z)/span)**2
        hair_motion(obj,roots,offsets)
    from animated_hair_audit import inspect
    hair_parts=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.startswith(("hair_","scalp_lock_","braid_","bun_coil_"))]
    report["animated_collision"]=inspect(head,hair_parts,root)
    report["speech_sync_verified"]=False
    report["motion_verified"]=False
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.type=="MESH" and not obj.hide_get() and not obj.hide_render: obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(root/"joint_head_review"/"full_review.glb"),export_format="GLB",use_selection=True)
    return report
