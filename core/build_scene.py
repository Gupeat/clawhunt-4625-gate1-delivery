"""ClawHunt 4625 鈥?Gate 1 deterministic candidate builder.
Run inside Blender via the shared serial wrapper. No external assets or host paths.
Rebuilds the complete low-resolution proxy scene: procedural set, skinned astronauts,
analytic IK bake, prop/FX/camera/light tracks, and saves the candidate .blend.
Final 1920x1080 delivery is Gate 2 scope and is NOT rendered or claimed here.
"""
import sys as _sys; _sys.dont_write_bytecode=True
import bpy, sys, os, math, json, hashlib, traceback
from pathlib import Path
from mathutils import Vector, Quaternion, Euler, Matrix

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ART = ROOT / "artifacts"
ART.mkdir(exist_ok=True)
if str(HERE) not in sys.path: sys.path.insert(0, str(HERE))
import scene_spec as S
import geom_kit as gk
import character_kit as ck
import set_kit as sk

BLEND_NAME = "clawhunt_4625_gate1_candidate_r15_review.blend"
CANDIDATE_VERSION = "G1-candidate-2026-12-18-r15-continuous-waist-art-geometry"
# Standard Zstandard runtime for post-save sanitization is supplied as a command argument, never embedded.
ZSTD_LIB = None
if "--" in sys.argv:
    _av = sys.argv[sys.argv.index("--") + 1:]
    if "--zstd" in _av: ZSTD_LIB = _av[_av.index("--zstd") + 1]
if not ZSTD_LIB: ZSTD_LIB = os.environ.get("CLAWHUNT_LIBZSTD")
if not ZSTD_LIB or not Path(ZSTD_LIB).is_file(): raise RuntimeError("A libzstd runtime path must be supplied after -- --zstd or CLAWHUNT_LIBZSTD")
FRAMES = range(S.FRAME_START, S.FRAME_END + 1)

def rad3(deg): return Euler(tuple(math.radians(float(x)) for x in deg), 'XYZ')
def basis(x, y, z):
    return Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z)))

def reset_scene():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.armatures, bpy.data.actions):
        for b in list(coll):
            if b.users == 0: coll.remove(b)
    gk._MATS.clear()
    sc = bpy.context.scene; sc.name = "CLAWHUNT_4625_GATE1"
    sc.frame_start, sc.frame_end = S.FRAME_START, S.FRAME_END
    sc.render.fps = S.FPS; sc.render.fps_base = 1.0
    try: bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except Exception: pass

# --------------------------------------------------------------------------- materials
def make_materials():
    M = {}
    def m(key, rgb, **kw):
        M[key] = gk.get_mat(key, rgb, **kw); return M[key]
    # hero prop: graphite pressure vessel, copper clamps, pale ceramic handles
    m("Batt_Shell",(38,51,60),metallic=.72,rough=.28,coat=.18)
    m("Batt_Rib",(70,83,88),metallic=.78,rough=.32)
    m("Batt_Copper",(202,106,52),metallic=.86,rough=.23,coat=.15)
    m("Batt_BrassLight",(244,188,104),metallic=.82,rough=.24)
    m("Batt_GraphiteDark",(20,25,31),metallic=.35,rough=.36)
    m("Batt_Obsidian",(6,10,19),metallic=.25,rough=.09,coat=.55)
    m("Batt_Ceramic",(226,205,170),rough=.26,coat=.22)
    m("Batt_HandleGrip",(46,39,37),rough=.64)
    m("Batt_Crack",(19,12,12),rough=.52)
    m("Batt_CeramicGlow",(255,144,52),rough=.28,emission=(255,140,46),emit_strength=3.4)
    m("Batt_StatusRing",(255,174,70),rough=.30,emission=(255,160,55),emit_strength=2.4)
    m("Batt_ChargeTick",(255,220,160),rough=.4,emission=(255,205,135),emit_strength=2.0)
    m("Batt_Glass",(222,199,158),rough=.06,alpha=.16,coat=.6,ior=1.45)
    # corridor "Echo Spine": dark petrol lacquer, ivory panels, warm brass framing
    m("Floor_Dark",(25,37,47),metallic=.48,rough=.28,coat=.18)
    m("Floor_Grate",(33,48,58),metallic=.52,rough=.38)
    m("Floor_Bar",(12,20,28),metallic=.45,rough=.30)
    m("Floor_TrimBrass",(188,144,82),metallic=.82,rough=.25)
    m("Floor_RailLow",(26,55,62),metallic=.60,rough=.30)
    m("Floor_DadoEdge",(19,35,44),metallic=.55,rough=.36)
    m("Metal_Brass",(205,157,92),metallic=.86,rough=.24)
    m("Wall_Enamel",(82,118,124),rough=.48,coat=.22)
    m("Dado_Teal",(21,83,91),rough=.32,coat=.32)
    m("Dado_Inlay",(196,172,118),metallic=.35,rough=.32,coat=.28)
    m("Panel_Ivory",(178,175,153),rough=.48,coat=.15)
    m("RailTeal",(25,95,104),rough=.38)
    m("Cornice_Dark",(18,43,53),metallic=.40,rough=.32)
    m("Rib_Teal",(22,98,108),metallic=.22,rough=.32,coat=.30)
    m("Rib_Ivory",(218,204,172),rough=.34,coat=.26)
    m("Ceiling_Dark",(17,29,39),metallic=.32,rough=.38)
    m("Tray_Dark",(13,20,27),metallic=.52,rough=.30)
    m("Practical_Cyan",(92,220,240),rough=.3,emission=(92,220,240),emit_strength=7.0)
    m("Practical_Warm",(255,184,115),rough=.3,emission=(255,180,105),emit_strength=5.0)
    m("Bay_Interior",(77,35,26),metallic=.28,rough=.44)
    m("Bay_Frame_Copper",(168,91,53),metallic=.74,rough=.28)
    m("Bay_Rubber",(28,24,27),rough=.62)
    m("Bay_Amber",(255,136,55),rough=.4,emission=(255,132,48),emit_strength=3.8)
    m("Cradle_Metal",(105,96,89),metallic=.78,rough=.30)
    m("Cradle_Rubber",(26,29,34),rough=.56)
    m("Cradle_Coil",(188,114,68),metallic=.72,rough=.28)
    m("Cradle_Bore",(74,59,54),metallic=.60,rough=.30)
    m("Cradle_Ceramic",(213,194,160),rough=.30,coat=.22)
    for key,rgb in {"Bay_Amber":(255,132,48),"Bay_FaultLamp":(255,92,25),"Cradle_Ring":(255,176,85),
                    "Zone_top_near":(255,96,45),"Zone_top_far":(255,96,45),"Zone_left_near":(255,96,45),"Zone_left_far":(255,96,45),
                    "Zone_right_near":(255,96,45),"Zone_right_far":(255,96,45),"Zone_end_window":(255,96,45)}.items():
        # dynamic material slots already created above if cached; emission overwritten per frame by bake_fx
        obj = gk.get_mat(key,rgb,rough=.35,emission=rgb,emit_strength=3.0)
        M[key] = obj
    # space beyond the observation window
    m("Space_Deep",(4,9,23),rough=.9,emission=(5,11,28),emit_strength=.35)
    m("Planet_Ocean",(22,79,115),rough=.48,emission=(22,85,138),emit_strength=.32)
    m("Planet_Band_Cyan",(64,192,200),rough=.42,emission=(50,183,190),emit_strength=.85)
    m("Planet_Band_Gold",(230,161,83),rough=.42,emission=(231,150,76),emit_strength=.80)
    m("Planet_Band_Deep",(18,64,110),rough=.5,emission=(15,55,118),emit_strength=.42)
    m("Planet_Cloud",(190,228,222),rough=.55,emission=(185,230,222),emit_strength=.68)
    m("Planet_Aurora",(82,248,185),rough=.35,emission=(70,255,180),emit_strength=2.8)
    m("Planet_Dawn",(255,167,105),rough=.4,emission=(255,150,90),emit_strength=2.5)
    m("Truss_Dark",(18,28,43),rough=.48,metallic=.35,emission=(16,26,40),emit_strength=.12)
    m("Truss_Brass",(192,145,86),rough=.34,metallic=.70,emission=(192,145,86),emit_strength=.14)
    m("Truss_Cell",(38,105,170),rough=.28,emission=(52,138,224),emit_strength=2.5)
    # FX materials
    m("FX_Smoke",(78,52,45),rough=1.0,alpha=.30,emission=(255,120,54),emit_strength=.36)
    m("FX_Spark",(255,145,45),rough=.3,emission=(255,105,24),emit_strength=34.0)
    m("FX_SparkGreen",(96,255,164),rough=.3,emission=(96,255,175),emit_strength=22.0)
    m("FX_ArcHot",(255,144,54),rough=.3,emission=(255,92,20),emit_strength=40.0)
    m("FX_ArcCyan",(155,235,255),rough=.3,emission=(150,230,255),emit_strength=28.0)
    # supplemental environment keys
    for key,rgb,me,ro in [("Floor_GrateAlt",(29,43,54),.45,.38),("Cable_Ochre",(188,137,68),.15,.52),("Cable_Dark",(24,35,42),.15,.54),("Cable_Brass",(154,127,80),.45,.40)]:
        m(key,rgb,metallic=me,rough=ro)
    return M

def track(obj, target):
    obj.rotation_mode='QUATERNION'; obj.rotation_quaternion=(Vector(target)-obj.location).to_track_quat('-Z','Y')

def build_world_and_lights():
    sc=bpy.context.scene
    world=bpy.data.worlds.new("Space_CorridorWorld"); world.use_nodes=True; sc.world=world
    bg=world.node_tree.nodes.get("Background"); bg.inputs[0].default_value=(.025,.045,.075,1); bg.inputs[1].default_value=.36
    def area(name,loc,tgt,energy,color,size,shape='DISK'):
        ld=bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.color=color; ld.shape=shape; ld.size=size
        ob=bpy.data.objects.new(name,ld); sc.collection.objects.link(ob); ob.location=loc; track(ob,tgt); return ob
    area("L_KeyWarm",(-.45,-4.25,2.82),(-.02,.35,1.34),165,(1.0,.83,.69),3.0)
    area("L_FillCool",(.98,-3.55,2.62),(.02,.42,1.42),72,(.55,.80,1.0),2.6)
    area("L_TopWarm",(-.05,-.75,3.08),(-.04,.55,1.40),135,(1.0,.89,.74),3.2)
    area("L_RightSoft",(1.25,.74,2.46),(.12,.82,1.52),62,(.70,.89,1.0),1.8)
    area("L_BackWarm",(-.38,3.25,2.86),(-.1,.88,1.45),116,(1.0,.79,.64),3.0)
    area("L_EndCool",(.15,5.8,2.62),(.05,1.5,1.46),96,(.63,.83,1.0),2.8)
    area("L_EntranceBounce",(0,-5.3,1.8),(0,-1.5,1.34),44,(.72,.87,1.0),2.5)
    return world

# --------------------------------------------------------------------------- rig bake
def bake_armature(arm, ch, d, hand_rest, f, st, prevq, solve_trace):
    outer=prevq; prevq=prevq.setdefault(ch,{})
    sc=bpy.context.scene; arm.animation_data_create()
    rx,ry,rz=st["rot_deg"]
    pos=Vector(st["pos"]); qroot=Euler((math.radians(rx),math.radians(ry),math.radians(rz)),'XYZ').to_quaternion()
    # continuity on armature object track
    pq=outer.get("OBJ_"+ch)
    if pq is not None and qroot.dot(pq)<0: qroot=-qroot
    outer["OBJ_"+ch]=qroot.copy()
    arm.rotation_mode='QUATERNION'; arm.rotation_quaternion=qroot; arm.location=pos
    arm.keyframe_insert("location",frame=f); arm.keyframe_insert("rotation_quaternion",frame=f)
    Rroot=qroot.to_matrix(); Ri=Rroot.inverted()
    bones=arm.data.bones
    rest={b.name:b.matrix_local.copy() for b in bones}
    posed={"root":rest["root"].copy()}
    Rrest_sp=rest["spine"].to_3x3(); Rrest_ch=rest["chest"].to_3x3(); Rrest_hd=rest["head"].to_3x3()
    def rdelta(deg): return Euler(tuple(math.radians(float(v)) for v in deg),'XYZ').to_matrix()
    Rs=rdelta(st["spine"]); Rc=Rs @ rdelta(st["chest"]); Rh=Rc @ rdelta(st["head"])
    hs=Vector((0,0,.03)); hchest=Vector((0,0,d["spine_top"])); hhead=Vector((0,0,d["neck_top"]))
    newchest=hs+Rs@(hchest-hs); newhead=newchest+Rc@(hhead-hchest)
    posed["spine"]=Matrix.Translation(hs) @ (Rs @ Rrest_sp).to_4x4()
    posed["chest"]=Matrix.Translation(newchest) @ (Rc @ Rrest_ch).to_4x4()
    posed["head"]=Matrix.Translation(newhead) @ (Rh @ Rrest_hd).to_4x4()

    def set_pose_matrix(name, desired, key_scale=False):
        pb=arm.pose.bones[name]; par=bones[name].parent
        if par is not None:
            pre=posed[par.name] @ rest[par.name].inverted() @ rest[name]
        else:
            pre=rest[name]
        pose_mat=desired
        b=pre.inverted() @ pose_mat
        loc,rot,scl=b.decompose()
        pq=prevq.get(name)
        if pq is not None and rot.dot(pq)<0: rot=-rot
        pb.rotation_mode='QUATERNION'; pb.location=loc; pb.rotation_quaternion=rot
        pb.scale=scl if key_scale else (1.0,1.0,1.0)
        pb.keyframe_insert("location",frame=f,group=name); pb.keyframe_insert("rotation_quaternion",frame=f,group=name)
        if key_scale: pb.keyframe_insert("scale",frame=f,group=name)
        prevq[name]=rot.copy()
        posed[name]=desired.copy()

    # ---- arms: analytic two-bone IK, palm surface contact target and tangent wrap orientation
    for s in S.SIDES:
        sg=1 if s=="L" else -1
        hr=hand_rest[s]; H=hr["H"]; gs=d["glove_scale"]
        sh_rest,el_rest,wr_rest,palm_rest=S.REST_ARM[ch][s]
        S0=newchest+Rc@(sh_rest-hchest)
        tw=Vector(st["hands"][s]); tl=Ri@(tw-pos)
        U=d["upper"]; F=d["fore"]
        # free reach orientation
        yf=(tl-S0).normalized(); zref=Ri@Vector((0,-1,0)); zf=zref-yf*yf.dot(zref)
        if zf.length<.08: zf=Vector((0,0,1))-yf*yf.z
        zf.normalize(); xf=yf.cross(zf).normalized()
        Bfree=basis(xf,yf,zf); Dfree=Bfree @ basis(hr["x"],hr["y"],hr["z"]).transposed()
        qfree=Dfree.to_quaternion(); Wfree=tl-yf*H
        # grip orientation: palm +z toward bar axis, fingers tangent
        g=S.GRIPS[(ch,s)]; bp,bq=S.bat_state(f)
        s_local=1.0 if s=="L" else -1.0  # GRIPS local +X belongs to left hand
        r_out=bq@Vector((s_local,0,0)); barax=bq@Vector((0,0,1))
        zg=-r_out; yg=barax.cross(zg).normalized(); xg=yg.cross(zg).normalized()
        xl=Ri@xg; yl=Ri@yg; zl=Ri@zg
        Bgrip=basis(xl,yl,zl); qgrip=Dgrip_q=(Bgrip @ basis(hr["x"],hr["y"],hr["z"]).transposed()).to_quaternion()
        a=.62*H; b=.029*gs*math.sqrt(max(.0,1.0-((a-.48*H)/(H*.44))**2))
        Wgrip=tl - yl*a - zl*b
        # blend free <-> grip during approach / release
        w=0.0
        if f>=g["pre"] and f<g["post"]:
            if f<g["start"]: w=S.ease((f-g["pre"])/float(g["start"]-g["pre"]))
            elif f<=g["end"]: w=1.0
            else: w=1.0-S.ease((f-g["end"])/float(g["post"]-g["end"]))
        Dq=qfree.slerp(qgrip,w); Dh=Dq.to_matrix() @ rest["hand."+s].to_3x3()  # world rotation Dq is in armature axes
        W=Wfree.lerp(Wgrip,w)
        raw_d=(W-S0).length; maxR=U+F-.002; minR=abs(U-F)+.012
        dc=max(minR,min(maxR,raw_d)); axis=(W-S0).normalized() if raw_d>1e-8 else Vector((0,0,-1))
        Wc=S0+axis*dc
        aa=(U*U-F*F+dc*dc)/(2*dc); hh=math.sqrt(max(0.0,U*U-aa*aa))
        # r9/r10: elbows fold back/down instead of flaring laterally between adjacent crew.
        pole=Vector((sg*.15,.55,-.85)); perp=pole-axis*pole.dot(axis)
        if perp.length<1e-5: perp=Vector((0,0,1))-axis*axis.z
        perp.normalize(); E=S0+axis*aa+perp*hh
        du=(E-S0).normalized(); df=(Wc-E).normalized()
        D_up=((el_rest-sh_rest).normalized()).rotation_difference(du).to_matrix()
        D_fore=((wr_rest-el_rest).normalized()).rotation_difference(df).to_matrix()
        posed["upper_arm."+s]=Matrix.Translation(S0) @ (D_up @ rest["upper_arm."+s].to_3x3()).to_4x4()
        posed["forearm."+s]=Matrix.Translation(E) @ (D_fore @ rest["forearm."+s].to_3x3()).to_4x4()
        posed["hand."+s]=Matrix.Translation(Wc) @ Dh.to_4x4()
        # diagnostics: residual = raw wrist distance beyond chain capacity
        deficit=max(0.0,raw_d-maxR,minR-raw_d)
        key=(ch,s)
        rec=solve_trace.setdefault(key,{"deficit_frames":[],"max_deficit_m":0.0,"max_frames":[],"arm_U":U,"arm_F":F,"max_wrist_reach_m":U+F,"target_vs_shoulder_max_m":0.0,"designed_full_flexion_deg":list({"A":(55.5,73.0,58.0),"B":(57.5,73.0,58.0),"C":(55.5,73.0,58.0)}[ch])})
        if raw_d-maxR>0.0005 or minR-raw_d>0.0005:
            rec["deficit_frames"].append(f); rec["max_deficit_m"]=max(rec["max_deficit_m"],deficit)
            if len(rec["max_frames"])<12 or deficit>rec["max_frames"][-1][1]:
                rec["max_frames"].append((f,deficit)); rec["max_frames"]=sorted(rec["max_frames"],key=lambda z:-z[1])[:12]
        rec["target_vs_shoulder_max_m"]=max(rec["target_vs_shoulder_max_m"],raw_d)
        # targets are controls, not part of the deform skeleton
        tr=bpy.data.objects["IK_"+ch+"_"+s]; tr.location=tw; tr.keyframe_insert("location",frame=f)

    # ---- legs: hip-to-ankle IK, boot reaches authored pad point when reach allows
    for s in S.SIDES:
        sg=1 if s=="L" else -1
        hip,knee_r,ankle_r,toe_r=S.rest_leg_points(d,sg)
        L1=d["thigh"]; L2=d["shin"]
        tw=Vector(st["feet"][s]); tl=Ri@(tw-pos)
        ankle_des=tl-(toe_r-ankle_r)
        raw_d=(ankle_des-hip).length; maxR=L1+L2-.002; minR=abs(L1-L2)+.012
        dc=max(minR,min(maxR,raw_d)); axis=(ankle_des-hip).normalized()
        Wc=hip+axis*dc
        aa=(L1*L1-L2*L2+dc*dc)/(2*dc); hh=math.sqrt(max(0.0,L1*L1-aa*aa))
        pole=Vector((sg*.22,-1.0,.08)); perp=pole-axis*pole.dot(axis)
        if perp.length<1e-5: perp=Vector((0,-1,0))
        perp.normalize(); K=hip+axis*aa+perp*hh
        dt=(K-hip).normalized(); ds=(Wc-K).normalized()
        D_t=((knee_r-hip).normalized()).rotation_difference(dt).to_matrix()
        D_s=((ankle_r-knee_r).normalized()).rotation_difference(ds).to_matrix()
        posed["thigh."+s]=Matrix.Translation(hip) @ (D_t @ rest["thigh."+s].to_3x3()).to_4x4()
        posed["shin."+s]=Matrix.Translation(K) @ (D_s @ rest["shin."+s].to_3x3()).to_4x4()
        posed["foot."+s]=Matrix.Translation(Wc) @ rest["foot."+s].to_3x3().to_4x4()
        deficit=max(0.0,raw_d-maxR,minR-raw_d)
        rec=solve_trace.setdefault((ch,s+"_leg"),{"deficit_frames":[],"max_deficit_m":0.0,"max_frames":[],"max_ankle_reach_m":L1+L2})
        if raw_d-maxR>0.0005 or minR-raw_d>0.0005:
            rec["deficit_frames"].append(f); rec["max_deficit_m"]=max(rec["max_deficit_m"],deficit)
            if len(rec["max_frames"])<12 or deficit>rec["max_frames"][-1][1]:
                rec["max_frames"].append((f,deficit)); rec["max_frames"]=sorted(rec["max_frames"],key=lambda z:-z[1])[:12]

    # ---- facial performance: brows, lids (with deterministic blinks), gaze, cheeks, mouth
    er=st["expr"]; brow_raise,brow_tilt,mouth_open,eye_open,smile=er
    fx=d["face_r"]*1.03; fy=d["face_r"]*.91; fz=d["face_r"]*1.13; hc=d["head_center"]; r=d["face_r"]
    eye_dx=fx*.43; eye_y=-fy*.875; eye_z=hc+fz*.15; erx=r*.275; ery=r*.175; erz=r*.335
    mz=hc-fz*.43; my=-fy*.955; m_pivot=Vector((0,my,mz))
    Fh=Matrix.Translation(newhead) @ (Rh.to_4x4() @ Matrix.Translation(-hhead))
    blink_frames={"A":[87,182,281,394,511,632,704],"B":[76,163,249,331,419,501,607,691],"C":[94,201,304,389,493,571,658,711]}[ch]
    blink=max([math.exp(-((f-b)/1.45)**2) for b in blink_frames]+[0.0])
    blink=min(1.0,blink*1.08)
    def face_pose(name, D):
        desired=Fh @ D @ rest[name]
        set_pose_matrix(name,desired,key_scale=True)
    for s in S.SIDES:
        sg=1 if s=="L" else -1
        # brows: raise and tilt around their own centre in face plane
        bc=Vector((sg*eye_dx*1.04,eye_y-ery*.36,eye_z+erz*1.62))
        dz=(brow_raise-.20)*.013
        ang=sg*math.radians(brow_tilt*.92)
        D=Matrix.Translation(bc+Vector((0,0,dz))) @ Matrix.Rotation(ang,4,'Y') @ Matrix.Translation(-bc)
        face_pose("face_brow."+s,D)
        # eyes: saccadic gaze around orbit centre; smile lifts warm eye focus
        phase={"L":.2,"R":1.7}[s]*1.0 + {"A":.0,"B":.7,"C":1.4}[ch]
        yaw=4.5*math.sin(f*.037+phase)+2.2*math.sin(f*.089+phase*1.7)
        pitch=2.0*math.sin(f*.051+phase*.6)
        # converge slightly inward when looking down toward the prop during work
        ec=Vector((sg*eye_dx,eye_y,eye_z))
        D=Matrix.Translation(ec) @ Matrix.Rotation(math.radians(yaw),4,'Z') @ Matrix.Rotation(math.radians(pitch),4,'X') @ Matrix.Translation(-ec)
        face_pose("face_eye."+s,D)
        uc=Vector((sg*eye_dx,eye_y-ery*.13,eye_z+erz*.78)); lc=Vector((sg*eye_dx,eye_y-ery*.06,eye_z-erz*.77))
        dzU=(eye_open-1.0)*.012*(fz/.133) - blink*(.034*(fz/.133))
        dzL=-(eye_open-1.0)*.007*(fz/.133) + blink*(.008*(fz/.133))
        # slightly enlarge upper lid on full blink so it covers the sclera
        scU=1.0+.22*blink
        D=Matrix.Translation(uc+Vector((0,0,dzU))) @ Matrix.Diagonal((1,1,scU,1)) @ Matrix.Translation(-uc)
        face_pose("face_lidU."+s,D)
        face_pose("face_lidL."+s,Matrix.Translation((0,0,dzL)))
        # cheeks: lift with smile, puff slightly
        cc=Vector((sg*fx*.55,-fy*.865,hc-fz*.26)); sm=max(.0,smile); sc=1.0+sm*.14
        D=Matrix.Translation(cc+Vector((sg*smile*.004,0,smile*.005))) @ Matrix.Diagonal((sc,1.0,sc,1.0)) @ Matrix.Translation(-cc)
        face_pose("face_cheek."+s,D)
    # mouth: open oval scaled on X/Z around mouth centre; positive smile broadens and lifts
    sx=1.0+smile*.22+mouth_open*.12; sz=1.0+mouth_open*(2.20-.55*max(0.0,smile))+max(0.0,smile)*.06
    sx=max(.68,sx); sz=max(.78,sz)
    shift=Vector((0,0,smile*.0055-mouth_open*.0015))
    D=Matrix.Translation(m_pivot+shift) @ Matrix.Diagonal((sx,1.0,sz,1.0)) @ Matrix.Translation(-m_pivot)
    face_pose("face_mouth",D)

    # ---- write torso/limbs desired matrices to pose basis (parent-first insertion order)
    for name in ["spine","chest","head"]+["upper_arm."+s for s in S.SIDES]+["forearm."+s for s in S.SIDES]+["hand."+s for s in S.SIDES]+["thigh."+s for s in S.SIDES]+["shin."+s for s in S.SIDES]+["foot."+s for s in S.SIDES]:
        set_pose_matrix(name,posed[name])

    # ---- fingers: local X flexion toward palm (+z), calibrated against the real handle radius
    gcur=st["curls"]
    full={"A":(55.5,73.0,58.0),"B":(57.5,73.0,58.0),"C":(55.5,73.0,58.0)}[ch]
    for s in S.SIDES:
        g=float(gcur[s]); amp=g**.85
        for fd in hand_rest[s]["fingers"]:
            nm=fd["name"]; pb=arm.pose.bones[nm]; pb.rotation_mode='QUATERNION'; pb.location=(0,0,0)
            if fd["finger"]=="thumb":
                ang=amp*((8.0 if fd["part"]==0 else 20.0)*math.pi/180.0)
            else:
                bias={"index":1.0,"middle":1.025,"ring":.985,"pinky":.945}[fd["finger"]]
                ang=amp*bias*math.radians(full[fd["part"]])
            q=Quaternion((1,0,0),ang)
            pq=prevq.get(nm)
            if pq is not None and q.dot(pq)<0: q=-q
            pb.rotation_quaternion=q; pb.scale=(1,1,1)
            pb.keyframe_insert("rotation_quaternion",frame=f,group=nm); prevq[nm]=q.copy()
    return {"sphere":None}


def make_camera(name, lens):
    cd=bpy.data.cameras.new(name+"_DATA"); cd.lens=lens; cd.sensor_width=36.0; cd.sensor_fit='HORIZONTAL'; cd.clip_start=.04; cd.clip_end=45.0
    ob=bpy.data.objects.new(name,cd); bpy.context.scene.collection.objects.link(ob); ob.rotation_mode='QUATERNION'
    return ob

def build_fx(M, prop_root, ENV):
    fx={"smoke":[],"sparks":[],"arcs":[],"lights":[]}
    sc=bpy.context.scene
    # latches: pivots carry a readable inward snap at insertion lock
    fx["latches"]=[]
    for k,piv in enumerate(ENV["cradle"]["latches"]):
        th=piv.get("base_angle", math.radians(45+k*90)); radial=Vector((0,math.cos(th),math.sin(th)))
        fx["latches"].append(dict(ob=piv,base=Vector(piv.location),radial=radial))
    # drifting deep-space rigs and parallax dust
    fx["planet"]=bpy.data.objects.get("Space_PlanetRig"); fx["truss"]=bpy.data.objects.get("Space_TrussRig"); fx["dust"]=bpy.data.objects.get("Dust_Rig")
    # dynamic zonal lights (colours follow red alert -> staged green wave)
    for nm,pos,zone,gain in [("LFX_Entry",(.16,-2.62,2.62),"top_near",14.0),("LFX_Cradle",(1.10,.94,1.82),"right_near",11.0),
                             ("LFX_MidRight",(1.05,2.2,2.40),"right_far",13.0),("LFX_LeftNear",(-1.04,-1.25,2.52),"left_near",12.0),
                             ("LFX_LeftFar",(-1.04,3.25,2.45),"left_far",15.0),("LFX_End",(0.0,6.18,1.74),"end_window",16.0)]:
        ld=bpy.data.lights.new(nm,'POINT'); ld.energy=0.0; ld.color=(1,0.3,0.1); ld.shadow_soft_size=.30
        try: ld.use_shadow=False
        except Exception: pass
        ob=bpy.data.objects.new(nm,ld); sc.collection.objects.link(ob); ob.location=pos; fx["lights"].append(dict(ob=ob,zone=zone,gain=gain))
    # smoke puffs: deterministic, original procedural volumes
    for (name,start,life,tag,vel,r0,r1,seed) in S.SMOKE_PUFFS:
        v,f=gk.uvsphere((0,0,0),(1,1,1),seg=12,rings=8); ob=gk.mesh_obj("FX_Smoke_"+name,v,f,M["FX_Smoke"],smooth=True)
        fx["smoke"].append(dict(ob=ob,name=name,start=start,life=life,tag=tag,vel=Vector(vel),r0=r0,r1=r1,seed=seed))
    # sparks: event-driven glowing droplets, born in prop-local frame and left world-space
    import random
    rng=random.Random(462501)
    events=[("release",34,46,6,"hot"),("trail",56,70,3,"hot"),("inspect1",326,334,3,"hot"),("inspect2",337,342,2,"hot"),
            ("burst",350,371,12,"hot"),("flight",370,426,6,"hot"),("catch",446,458,5,"hot"),("insert",548,576,8,"hot"),("lock",580,596,8,"green")]
    for ev,a,b,count,kind in events:
        for i in range(count):
            vsp,fsp=gk.uvsphere((0,0,0),(1,1,1),seg=8,rings=5)
            ob=gk.mesh_obj(f"FX_Spark_{ev}_{i:02d}",vsp,fsp,M["FX_SparkGreen" if kind=="green" else "FX_Spark"],smooth=True)
            birth=a+rng.randint(0,min(3,b-a-1)); life=rng.randint(7,max(8,b-a)) if kind!="green" else rng.randint(10,17)
            local=Vector((rng.uniform(-.09,.09),rng.uniform(-.09,.02),rng.uniform(-.11,.15)))
            vel=Vector((rng.uniform(-.024,.024),rng.uniform(-.014,.025),rng.uniform(-.006,.034)))
            if ev=="insert" or ev=="lock": vel=Vector((rng.uniform(-.014,.018),rng.uniform(-.026,.012),rng.uniform(.010,.037)))
            if ev == "burst": rad=rng.uniform(.014,.031); vel=vel*1.85
            elif ev in ("flight","catch","lock","insert"): rad=rng.uniform(.010,.022); vel=vel*(1.45 if ev=="flight" else 1.0)
            else: rad=rng.uniform(.008,.016)
            fx["sparks"].append(dict(ob=ob,birth=birth,life=life,local=local,vel=vel,rad=rad))
    # electrical arcs as jagged emissive tubes parented to the prop so they follow its trajectory
    arc_local={
      "release_a":((.040,-.070,.174),(.155,-.018,.264),.030,"FX_ArcHot"),
      "inspect_a":((-.036,-.141,.047),(.052,-.144,-.026),.014,"FX_ArcCyan"),
      "inspect_b":((.046,-.143,-.034),(-.022,-.141,.077),.015,"FX_ArcCyan"),
      "main_a":((.075,-.090,.174),(-.064,.092,-.154),.072,"FX_ArcCyan"),
      "main_b":((-.094,.018,.140),(.105,-.105,-.115),.076,"FX_ArcHot"),
      "flight_a":((.052,-.068,.180),(-.060,.050,-.174),.060,"FX_ArcHot"),
      "catch_a":((-.046,-.115,.088),(.054,-.094,-.074),.035,"FX_ArcCyan"),
      "insert_a":((.048,.060,-.080),(-.050,-.022,.105),.050,"FX_ArcHot"),
      "lock_a":((.032,.075,.115),(-.056,-.045,-.066),.055,"FX_ArcCyan")}
    rr=random.Random(462599)
    for name,frames in S.ARC_DEFS:
        (a,b,jit,mk)=arc_local[name]; A=Vector(a); B=Vector(b); axis=(B-A).normalized()
        ref=Vector((0,0,1)) if abs(axis.z)<.9 else Vector((1,0,0)); u=axis.cross(ref).normalized(); v=axis.cross(u).normalized()
        n=8; pts=[A]
        for j in range(1,n):
            t=j/float(n); env=math.sin(math.pi*t)
            pts.append(A.lerp(B,t)+u*rr.uniform(-1,1)*jit*env+v*rr.uniform(-1,1)*jit*env)
        pts.append(B); P=gk.Part("FX_Arc_"+name)
        for j in range(n):
            thick=.034 if name.startswith("main") else .024
            rA=thick*(1-.35*j/n); rB=thick*(1-.35*(j+1)/n)
            vv,ff=gk.tube(pts[j],pts[j+1],rA,rB,sides=6,rings=1); P.add(vv,ff,M[mk],"fx")
        ob=P.build(); ob.parent=prop_root; ob["fx_only"]=True
        fx["arcs"].append(dict(ob=ob,frames=set(frames)))
    return fx

def build_fx_anim(fx, M, f, st):
    # material emission channels
    def key_em(mat, rgb, strength):
        p=mat.node_tree.nodes.get("Principled BSDF")
        p.inputs["Emission Color"].default_value=(float(rgb[0]),float(rgb[1]),float(rgb[2]),1.0)
        p.inputs["Emission Strength"].default_value=float(strength)
        p.inputs["Emission Color"].keyframe_insert("default_value",frame=f); p.inputs["Emission Strength"].keyframe_insert("default_value",frame=f)
    for z in S.GREEN_ZONES:
        rgb,gg,bb,ss=S.zone_energy(z,f); key_em(M["Zone_"+z],(rgb,gg,bb),ss)
    core,cs,ring,rs=S.battery_emission(f); key_em(M["Batt_CeramicGlow"],core,cs); key_em(M["Batt_StatusRing"],ring,rs)
    cr_r,cr_g,cr_b,cr_s=S.cradle_ring_energy(f); key_em(M["Cradle_Ring"],(cr_r,cr_g,cr_b),cr_s)
    bl_r,bl_g,bl_b,bl_s=S.bay_lamp_energy(f); key_em(M["Bay_FaultLamp"],(bl_r,bl_g,bl_b),bl_s)
    # dynamic practical point lights
    for L in fx["lights"]:
        r,g,b,s=S.zone_energy(L["zone"],f); mx=max(r,g,b,1e-4); ld=L["ob"].data; ld.color=(r/mx,g/mx,b/mx); ld.energy=L["gain"]*max(0.0,s-.025)
        burst=155.0*math.exp(-((f-353.0)/4.8)**2)
        catch=72.0*math.exp(-((f-447.0)/4.2)**2)
        alert=46.0*(S.smoother((f-372)/9.0)-S.smoother((f-438)/9.0))
        base=ld.energy
        wr=ld.color[0]*base+burst*1.0+catch*.78+alert*1.0
        wg=ld.color[1]*base+burst*.43+catch*.88+alert*.40
        wb=ld.color[2]*base+burst*.13+catch*.96+alert*.18
        total=max(1e-6,base+burst+catch+alert); ld.color=(wr/total,wg/total,wb/total); ld.energy=total
        ld.keyframe_insert("color",frame=f); ld.keyframe_insert("energy",frame=f)
    # cradle latches swing inward and seat at lock (f574..580), remain engaged
    u=S.smoother((f-574)/6.0)
    for L in fx["latches"]:
        ob=L["ob"]; ob.rotation_mode='XYZ'; ob.location=L["base"]-L["radial"]*(.029*u); ob.rotation_euler[0]=math.radians(-13.0)*u
        ob.keyframe_insert("location",frame=f); ob.keyframe_insert("rotation_euler",frame=f)
    # slow deep-space parallax
    tt=(f-1)/720.0
    if fx["planet"]:
        ob=fx["planet"]; ob.rotation_mode='XYZ'; ob.rotation_euler=(math.radians(3.0+3.0*math.sin(f*.019)),math.radians(9.0+13.0*tt),math.radians(-18.0+16.0*tt)); ob.keyframe_insert("rotation_euler",frame=f)
    if fx["truss"]:
        ob=fx["truss"]; ob.rotation_mode='XYZ'; ob.location=(-.10+.12*tt,7.95,2.02+.032*math.sin(f*.034)); ob.rotation_euler=(math.radians(1.3*math.sin(f*.032)),math.radians(-2.0+5.0*tt),math.radians(1.2*math.sin(f*.027))); ob.keyframe_insert("location",frame=f); ob.keyframe_insert("rotation_euler",frame=f)
    if fx["dust"]:
        ob=fx["dust"]; ob.location=(.028*math.sin(f*.029),.018*math.sin(f*.023+.8),.020*math.sin(f*.036)); ob.keyframe_insert("location",frame=f)
    # smoke puffs world-space after birth
    for p in fx["smoke"]:
        ob=p["ob"]; t=f-p["start"]; life=p["life"]
        if t<0 or t>life:
            ob.scale=(0,0,0); ob.location=st["battery"]["pos"]; ob.keyframe_insert("location",frame=f); ob.keyframe_insert("scale",frame=f); continue
        bp,bq=S.bat_state(p["start"]); tag=p["tag"]
        off={"bat_vent":Vector((.065,-.055,.165)),"bat_top":Vector((0,0,.232)),"bat_center":Vector((0,0,0)),"bat_rear":Vector((0,0,-.205))}[tag]
        origin=bp+bq@off
        u=t/float(life); env=(math.sin(math.pi*min(1.0,u))**.62) if 0<u<1 else 0.0
        drift=Vector((.007*math.sin(p["seed"]+t*.21),.005*math.sin(p["seed"]*1.7+t*.17),.0016*t*t*.1))
        pos=origin+p["vel"]*t+drift
        rad=S.lerp(p["r0"],p["r1"],S.ease(u))*max(.001,env)*1.42
        ob.location=pos; ob.scale=(rad,rad*.92,rad); ob.keyframe_insert("location",frame=f); ob.keyframe_insert("scale",frame=f)
    # sparks
    for q in fx["sparks"]:
        ob=q["ob"]; age=f-q["birth"]; life=q["life"]
        if age<0 or age>life:
            ob.scale=(0,0,0); ob.keyframe_insert("scale",frame=f); continue
        b=f-q["birth"]; bp,bq=S.bat_state(q["birth"]); origin=bp+bq@q["local"]
        t=float(age); pos=origin+q["vel"]*t+Vector((0,0,-.00042))*t*t
        u=t/float(life); fade=(1.0-u)**.55 * min(1.0, .4+.6*t); r=q["rad"]*fade
        ob.location=pos; ob.scale=(r,r,r); ob.keyframe_insert("location",frame=f); ob.keyframe_insert("scale",frame=f)
    # arcs visible only on authored active frames
    for a in fx["arcs"]:
        ob=a["ob"]; sc=1.0 if f in a["frames"] else 0.0; ob.scale=(sc,sc,sc); ob.keyframe_insert("scale",frame=f)

def main():
    started=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat()
    reset_scene()
    try: bpy.context.preferences.filepaths.save_version=0
    except Exception: pass
    M=make_materials(); world=build_world_and_lights()
    prop_root,shell,glass=sk.build_battery(M)
    ENV=sk.build_corridor(M); dust=sk.build_dust(M)
    rigs={}; hands={}
    for ch in S.CHAR_NAMES:
        d=S.CHAR_DIMS[ch]; rig,hr=ck.make_rig(ch,d); rigs[ch]=rig; hands[ch]=hr
        bpy.ops.object.select_all(action='DESELECT')
        pal=ck.make_palette(ch); ck.build_body(ch,d,rig,pal,hr); ck.build_face(ch,d,rig,pal)
    for ch in S.CHAR_NAMES:
        for s in S.SIDES:
            e=bpy.data.objects.new("IK_"+ch+"_"+s,None); bpy.context.scene.collection.objects.link(e); e.empty_display_type='SPHERE'; e.empty_display_size=.018; e.hide_render=True; e["role"]="palm/finger contact IK target; world-space control, not deform bone"
    cams={}
    for sh,lens in S.SHOT_LENS.items():
        cams[sh]=make_camera("CAM_"+sh,lens)
    sc=bpy.context.scene; sc.camera=cams["S01"]
    for name,fr,sh in [("S01_START",1,"S01"),("S01_END",240,"S01"),("S02_START",241,"S02"),("S02_END",480,"S02"),("S03_START",481,"S03"),("S03_END",720,"S03")]:
        mk=sc.timeline_markers.new(name,frame=fr); mk.camera=cams[sh]
    fx=build_fx(M,prop_root,ENV)
    prevq={}; solve_trace={}; prevbat=None; prevcam={}
    for f in FRAMES:
        st=S.state_at(f)
        bp=st["battery"]["pos"]; bq=st["battery"]["quat"]
        prop_root.rotation_mode='QUATERNION'; qb=Quaternion(bq)
        if prevbat is not None and qb.dot(prevbat)<0: qb=-qb
        prop_root.location=bp; prop_root.rotation_quaternion=qb; prevbat=qb.copy()
        prop_root.keyframe_insert("location",frame=f); prop_root.keyframe_insert("rotation_quaternion",frame=f)
        for ch in S.CHAR_NAMES:
            bake_armature(rigs[ch],ch,S.CHAR_DIMS[ch],hands[ch],f,st[ch],prevq,solve_trace)
        sh=S.shot_of(f); cp,ct,lens=S.camera_state(f); cam=cams[sh]; cam.location=cp
        cq=(ct-cp).to_track_quat('-Z','Y'); pc=prevcam.get(sh)
        if pc is not None and cq.dot(pc)<0: cq=-cq
        cam.rotation_quaternion=cq; prevcam[sh]=cq.copy(); cam.keyframe_insert("location",frame=f); cam.keyframe_insert("rotation_quaternion",frame=f)
        build_fx_anim(fx,M,f,st)
    # render configuration: Gate 1 proxy only
    sc.frame_start=1; sc.frame_end=720; sc.render.fps=24; sc.render.fps_base=1.0
    sc.render.resolution_x=640; sc.render.resolution_y=360; sc.render.resolution_percentage=100
    sc.render.engine='BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples=8
    except Exception: pass
    try:
        sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.image_settings.color_depth='8'; sc.render.image_settings.compression=55
    except Exception: pass
    sc.render.filepath="//render_proxy_frames/f_"
    sc.render.use_file_extension=True
    try: sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=-0.12; sc.view_settings.gamma=1.0
    except Exception as e: print("COLOR_MGMT_NOTE",str(e)[:160])
    try: sc.render.film_transparent=False
    except Exception: pass
    try: sc.render.use_motion_blur=False
    except Exception: pass
    sc["gate"]="Gate 1 candidate (low-res pre-production); rights OPEN; not an approval or final delivery"
    sc["candidate_version"]=CANDIDATE_VERSION; sc["rights_status"]="OPEN"
    sc["preview_spec"]="640x360 proxy, 24 fps, frames 1-720, 720 frames = 30.000 s"
    sc["final_spec_status"]="1920x1080 final is NOT rendered or claimed at Gate 1; requires later approval / Gate 2"
    sc["shared_sequence"]="three locked 240f shots S01 1-240, S02 241-480, S03 481-720"
    sc.frame_set(1)
    out=HERE/BLEND_NAME
    # Privacy-hardened save: raw first so the WM/operator-history cache can be cleared completely BEFORE publishing a standard zstd frame.
    # Uncompressed staging uses a fresh controlled scratch name; the published candidate is a distinct new file.
    rawstage=ART/(BLEND_NAME+".rawstage.tmp.blend")  # r10-r12: raw staging stays outside the deliverable tree
    bpy.ops.wm.save_as_mainfile(filepath=str(rawstage),compress=False,relative_remap=True)
    import sanitize_blend as sb
    try:
        hygiene=sb.publish(rawstage,ZSTD_LIB,ART/"blend_sanitization.json",output=out)
    finally:
        if rawstage.exists(): rawstage.unlink()
    print("PRIVACY_HYGIENE",json.dumps({"before":hygiene["before"],"after_decoded":hygiene["after_decoded"],"cleared_bytes":hygiene["cleared_bytes"],"uncompressed_bytes":hygiene["uncompressed_bytes"],"compressed_bytes":hygiene["compressed_bytes"]}),flush=True)
    # machine-readable diagnostics
    tr={}
    for (k,rec) in solve_trace.items():
        nm=k[0]+"."+k[1]
        r={kk:(vv if not isinstance(vv,tuple) else list(vv)) for kk,vv in rec.items() if kk!="max_frames"}
        r["max_frames"]=[list(x) for x in rec.get("max_frames",[])]; r["deficit_frame_count"]=len(rec["deficit_frames"]); r["deficit_frames_sample"]=rec["deficit_frames"][:40]
        tr[nm]=r
    data={"candidate_version":CANDIDATE_VERSION,"gate":"Gate 1 low-res candidate only","rights_status":"OPEN","build_started_utc":started,"build_finished_utc":__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),
          "blend_relative":"deliverables/01_project/"+BLEND_NAME,"blend_bytes":out.stat().st_size,"blend_sha256":hashlib.sha256(out.read_bytes()).hexdigest(),
          "proxy_spec":{"width":640,"height":360,"fps":24,"frame_start":1,"frame_end":720,"frame_count":720,"duration_s":30.0,"samples":8,"engine":"BLENDER_EEVEE"},
          "final_spec":{"width":1920,"height":1080,"status":"not rendered, Gate 2 pending approval"},
          "privacy_hygiene":{"before":hygiene["before"],"after_decoded":hygiene["after_decoded"],"cleared_bytes":hygiene["cleared_bytes"],"uncompressed_sha256":hygiene["uncompressed_sha256"]},
          "objects":len(bpy.data.objects),"meshes":len(bpy.data.meshes),"materials":len(bpy.data.materials),"actions":len(bpy.data.actions),"count_note":"Build-process counts; saved-file reopened counts are authoritative in readback hygiene report (Blender discards unsaved orphan datablocks).","solver_trace":tr}
    (ART/"r15_build_solver_stats.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    print("BUILD_OK",json.dumps({"blend_bytes":out.stat().st_size,"blend_sha256":data["blend_sha256"],"objects":data["objects"],"solver_deficits":{k:(v["deficit_frame_count"],round(v["max_deficit_m"],4)) for k,v in tr.items()}}))

if __name__=="__main__":
    try: main()
    except Exception:
        traceback.print_exc()
        raise
