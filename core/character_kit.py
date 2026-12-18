"""Skinned procedural astronauts: armature, deform meshes, ten-finger gloves, facial feature rig.
Analytic two-bone IK is baked to pose bones by build_scene.bake_animation; control empties live at palm-contact targets.
"""
import bpy, math
from mathutils import Vector, Quaternion, Euler, Matrix
import geom_kit as gk
import scene_spec as S

FINGER_NAMES = ["index", "middle", "ring", "pinky"]

def make_rig(ch, d):
    data = bpy.data.armatures.new("RIG_"+ch)
    ob = bpy.data.objects.new("RIG_"+ch, data); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = data.edit_bones
    def mk(name, head, tail, parent=None, roll_ref=None, deform=True):
        b = eb.new(name); b.head = Vector(head); b.tail = Vector(tail)
        if parent: b.parent = eb[parent]
        b.use_deform = deform; b.use_connect = False
        if roll_ref is not None: b.align_roll(Vector(roll_ref))
        return b
    mk("root", (0,0,0), (0,0,0.12))
    mk("spine", (0,0,0.03), (0,0,d["spine_top"]), "root")
    mk("chest", (0,0,d["spine_top"]), (0,0,d["chest_top"]), "spine")
    mk("head", (0,0,d["neck_top"]), (0,0,d["head_top"]), "chest")
    hand_rest = {}
    for s in S.SIDES:
        sg = 1 if s == "L" else -1
        sh, el, wr, palm = S.REST_ARM[ch][s]
        mk("upper_arm."+s, sh, el, "chest", (0,-1,0))
        mk("forearm."+s, el, wr, "upper_arm."+s, (0,-1,0))
        y = (palm - wr).normalized(); xref = Vector((1,0,0))
        xh = (xref - y*xref.dot(y)).normalized(); zh = xh.cross(y).normalized()
        H = d["hand"] * d["glove_scale"]
        mk("hand."+s, wr, wr + y*H, "forearm."+s, zh)
        def local(lx,ly,lz): return wr + xh*lx + y*ly + zh*lz
        finger_defs = []
        scale = (H/0.105) * d["finger_scale"]
        lens = [0.044*scale, 0.034*scale, 0.026*scale]
        xs = [0.031,0.0105,-0.0105,-0.031]
        radii = [0.0135,0.014,0.013,0.0115]
        for fi, fn in enumerate(FINGER_NAMES):
            l = abs(xs[fi])/0.031
            ln = [L*(1.0-0.10*fi*0.0) for L in lens]
            if fi==3: ln=[l*0.82 for l in lens]
            if fi==2: ln=[L*0.94 for L in lens]
            cur = local(xs[fi]*scale, H*0.70, 0.0)
            par = "hand."+s
            for si in range(3):
                nm = f"finger_{fn}_{si}.{s}"
                nxt = cur + y*ln[si]
                mk(nm, cur, nxt, par, zh)
                r0 = radii[fi]*scale*(1.0-0.10*si); r1=r0*0.88
                finger_defs.append(dict(name=nm, head=cur.copy(), tail=nxt.copy(), r0=r0, r1=r1, part=si, finger=fn))
                cur=nxt; par=nm
        # thumb: two phalanges opposing the four-finger wrap
        tbase = local(-0.038*scale, H*0.32, 0.010*scale)
        tdir = Vector((-0.58,0.76,0.30)); tdir.normalize()
        tdir_w = xh*tdir.x + y*tdir.y + zh*tdir.z
        tlen=[0.042*scale,0.034*scale]
        cur=tbase; par="hand."+s
        for si in range(2):
            nm=f"thumb_{si}.{s}"; nxt=cur+tdir_w*tlen[si]
            mk(nm,cur,nxt,par,zh)
            r0=0.0155*scale*(1.0-0.12*si); r1=r0*0.86
            finger_defs.append(dict(name=nm, head=cur.copy(), tail=nxt.copy(), r0=r0,r1=r1,part=si,finger="thumb"))
            cur=nxt; par=nm
        hand_rest[s]=dict(wrist=wr.copy(), y=y, x=xh, z=zh, H=H, fingers=finger_defs, palm=palm.copy())
        hip,knee,ankle,toe=S.rest_leg_points(d,sg)
        mk("thigh."+s,hip,knee,"root",(0,-1,0)); mk("shin."+s,knee,ankle,"thigh."+s,(0,-1,0)); mk("foot."+s,ankle,toe,"shin."+s,(1,0,0))
    # facial driver bones (rigidly skinned features, one bone per functional feature)
    for nm in ["brow.L","brow.R","lidU.L","lidU.R","lidL.L","lidL.R","eye.L","eye.R","mouth","cheek.L","cheek.R"]:
        mk("face_"+nm, (0,-d["face_r"]*0.9,d["head_center"]), (0,-d["face_r"]*0.9,d["head_center"]+0.03), "head")
    bpy.ops.object.mode_set(mode='OBJECT')
    data.display_type = 'OCTAHEDRAL'; ob.show_in_front = False
    ob["role"] = "skinned astronaut "+ch; ob["rest_pose_units"] = "metres"
    return ob, hand_rest

PALETTES = {
"A": dict(suit=(225,211,186), suit2=(205,192,170), primary=(230,108,40), secondary=(244,172,76), dark=(42,47,56),
          glove=(238,115,42), glove_dark=(115,54,30), boots=(52,48,48), strap=(92,60,42), skin=(201,139,104), skin_shade=(172,113,84),
          hair=(83,47,34), iris=(72,45,31), lip=(104,48,42), teeth=(244,235,215), metal=(187,140,86), emission=(255,150,62)),
"B": dict(suit=(216,224,222), suit2=(190,205,208), primary=(27,138,160), secondary=(63,195,208), dark=(24,48,60),
          glove=(52,194,214), glove_dark=(22,92,114), boots=(36,64,74), strap=(24,102,124), skin=(215,158,124), skin_shade=(184,125,97),
          hair=(28,36,48), iris=(44,112,128), lip=(132,66,62), teeth=(246,241,227), metal=(164,178,172), emission=(80,224,240)),
"C": dict(suit=(231,223,210), suit2=(212,201,198), primary=(118,73,190), secondary=(167,121,235), dark=(43,35,68),
          glove=(137,86,210), glove_dark=(74,46,128), boots=(52,42,76), strap=(83,54,140), skin=(174,119,91), skin_shade=(144,94,74),
          hair=(44,28,52), iris=(93,63,67), lip=(122,56,66), teeth=(244,236,222), metal=(188,166,132), emission=(190,144,255)),
}
SKIN_STYLES = {"A": "warm", "B": "light", "C": "brown"}

def make_palette(ch):
    p=PALETTES[ch]; M={}
    def m(key,name,c,**kw): M[key]=gk.get_mat(f"{ch}_{name}", c, **kw); return M[key]
    m("suit","Suit_Enamel",p["suit"],rough=0.62,coat=0.10)
    m("suit2","Suit_Panel",p["suit2"],rough=0.55,coat=0.15)
    m("primary","Color_Armor",p["primary"],rough=0.32,coat=0.35)
    m("secondary","Trim_Accent",p["secondary"],rough=0.38,coat=0.25)
    m("dark","Graphite_Rubber",p["dark"],rough=0.52,metallic=0.15)
    m("glove","Glove_Leather",p["glove"],rough=0.46)
    m("glove_dark","Glove_PalmGrip",p["glove_dark"],rough=0.66)
    m("boots","Boot_Shell",p["boots"],rough=0.46,coat=0.12)
    m("strap","Webbing",p["strap"],rough=0.78)
    m("skin","Skin",p["skin"],rough=0.48,coat=0.06)
    m("skin_shade","Lid_Skin",p["skin_shade"],rough=0.52)
    M["blush"]=gk.get_mat(f"{ch}_Skin_Blush", tuple(int(c*0.94+ (22 if i==0 else 0)) for i,c in enumerate(p["skin"])),rough=0.5)
    m("hair","Hair_Brow",p["hair"],rough=0.66)
    m("iris","Iris",p["iris"],rough=0.22,coat=0.5)
    m("pupil","Pupil",(12,12,18),rough=0.18,coat=0.5)
    m("lip","Mouth_Interior",p["lip"],rough=0.55)
    m("teeth","Teeth",p["teeth"],rough=0.3)
    m("metal","Worn_Brass",p["metal"],metallic=0.72,rough=0.34)
    m("emission","Status_MiniLight",p["emission"],rough=0.3,emission=p["emission"],emit_strength=3.2)
    m("eye_white","Eye_White",(242,236,224),rough=0.25,coat=0.4)
    M["glass"]=gk.get_mat("Helmet_Visor_Glass",(186,220,235),alpha=0.11,rough=0.06,metallic=0.0,coat=0.8,ior=1.45)
    M["glass_rim"]=gk.get_mat("Helmet_Visor_Rim",(120,186,206),metallic=0.4,rough=0.16,alpha=0.34)
    return M

def torso_weights(z, d):
    """Smooth root->spine->chest skin-weight gradient along torso height."""
    st=d["spine_top"]; ct=d["chest_top"]
    a=S.ease((z+0.085)/(0.16))       # root -> spine
    b=S.ease((z-(st-0.08))/(0.17))   # spine -> chest
    wr=max(0.0,1.0-a); ws=max(0.0,a*(1.0-b)); wc=max(0.0,a*b)
    tot=wr+ws+wc
    return {"root":wr/tot,"spine":ws/tot,"chest":wc/tot}

def build_body(ch,d,rig,M,hand_rest):
    B=gk.Part(f"{ch}_Body")
    hc=d["head_center"]; tr=d["torso_r"]; st=d["spine_top"]; ct=d["chest_top"]
    # --- pelvis & belt
    B.add(*gk.uvsphere((0,0,-0.005),(d["hip_half"]*1.62,tr[1]*0.86,0.115),seg=20,rings=10),M["suit2"],"root")
    v,_=gk.torus(d["hip_half"]*1.38,0.029,seg=28,sides=8,p0=(0,0,0.035),axis='Z',squash=0.82)
    B.add(v,_,M["strap"],"root")
    # belt buckle
    B.add(*gk.uvsphere((0,-tr[1]*.92,0.035),(0.055,0.028,0.048),seg=12,rings=7),M["metal"],"root")
    # hip side packs / plates
    for s in S.SIDES:
        sg=1 if s=="L" else -1
        B.add(*gk.uvsphere((sg*(d["hip_half"]*1.74),tr[1]*.20,-.015),(0.054,0.072,0.088),seg=12,rings=8),M["primary"] if ch!="B" else M["strap"],"root")
        B.add(*gk.uvsphere((sg*(d["hip_half"]*1.78),tr[1]*.20,-.01),(0.018,0.045,0.045),seg=10,rings=6),M["secondary"],"root")
    # --- torso soft suit (continuous skinned ellipsoid)
    cz=(st+ct)*.5; rz=(ct-st)*.66
    v,f=gk.uvsphere((0,0,cz),(tr[0],tr[1],rz),seg=28,rings=16)
    wts=[torso_weights(p.z,d) for p in v]
    B.add(v,f,M["suit"],wts)
    # Continuous soft-suit waist/abdomen liner: a single sealed, skinned under-volume
    # bridging the pelvis upper dome to the lower chest ellipsoid. It sits behind the
    # hard chest/pelvis shells and follows the same root->spine->chest skin gradient,
    # so body pitch bends the fabric instead of exposing background between shells.
    bz=0.68*st-0.008
    brx=tr[0]*0.83; bry=tr[1]*0.88; brz=0.135+(st-0.235)*0.15
    v,f=gk.uvsphere((0,0,bz),(brx,bry,brz),seg=28,rings=20)
    wts=[torso_weights(p.z,d) for p in v]
    B.add(v,f,M["suit"],wts)
    # shoulder yoke / collar base
    B.add(*gk.uvsphere((0,0,ct-0.035),(tr[0]*.90,tr[1]*.74,0.10),seg=22,rings=10),M["suit2"],"chest")
    # --- chest armor plate, straps, front pack
    B.add(*gk.uvsphere((0,-tr[1]*.79,cz+rz*.08),(tr[0]*.70,0.066,rz*.66),seg=22,rings=12),M["primary"] if ch!="B" else M["suit2"],"chest")
    if ch=="A":
        # thick cream vest panels and twin orange straps
        B.add(*gk.uvsphere((0,-tr[1]*.80,cz-rz*.32),(tr[0]*.56,0.062,rz*.40),seg=20,rings=10),M["secondary"],"spine")
        for sg in (-1,1):
            pts=[Vector((sg*tr[0]*.46,-tr[1]*.80,ct-.085)),Vector((sg*tr[0]*.54,-tr[1]*.92,cz+.02)),Vector((sg*tr[0]*.46,-tr[1]*.80,cz-rz*.56))]
            vv,ff=gk.tube(pts[0],pts[1],0.026,0.027,sides=8,rings=3); B.add(vv,ff,M["strap"],"chest")
            vv,ff=gk.tube(pts[1],pts[2],0.027,0.024,sides=8,rings=3); B.add(vv,ff,M["strap"],"spine")
            B.add(*gk.uvsphere((sg*tr[0]*.55,-tr[1]*.98,cz+.02),(0.036,0.022,0.036),seg=10,rings=6),M["metal"],"chest")
        # utility pouch chest right
        B.add(*gk.uvsphere((tr[0]*.35,-tr[1]*.97,cz-rz*.40),(.085,.052,.072),seg=16,rings=9),M["suit2"],"chest")
        B.add(*gk.uvsphere((tr[0]*.35,-tr[1]*1.05,cz-rz*.28),(.075,.022,.028),seg=12,rings=7),M["dark"],"chest")
    elif ch=="B":
        # long peacock diagonal bib + ivory vent panel
        B.add(*gk.uvsphere((0,-tr[1]*.80,cz-rz*.18),(tr[0]*.62,0.070,rz*.73),seg=20,rings=12),M["primary"],"chest")
        B.add(*gk.uvsphere((0,-tr[1]*.88,cz+rz*.12),(tr[0]*.34,0.044,rz*.48),seg=18,rings=10),M["suit"],"chest")
        # diagonal sling from character left shoulder to right hip
        p0=Vector((tr[0]*.62,-tr[1]*.64,ct-.07)); p1=Vector((0,-tr[1]*1.02,cz+.04)); p2=Vector((-tr[0]*.68,-tr[1]*.74,st-.02))
        vv,ff=gk.tube(p0,p1,0.030,0.032,sides=8,rings=4); B.add(vv,ff,M["strap"],"chest")
        vv,ff=gk.tube(p1,p2,0.032,0.028,sides=8,rings=4); B.add(vv,ff,M["strap"],"spine")
        B.add(*gk.uvsphere((0,-tr[1]*1.07,cz+.04),(.042,.026,.042),seg=12,rings=7),M["metal"],"chest")
        for k in range(3):
            B.add(*gk.uvsphere((-.03, -tr[1]*.93+0.012, cz-rz*.27+k*.036),(.095,.024,.012),seg=12,rings=6),M["dark"],"chest")
        # tall thin tool rack silhouette on back
        B.add(*gk.box((0,tr[1]*.93,cz+.07),(.185,.070,.44)),M["dark"],"chest")
        B.add(*gk.uvsphere((0,tr[1]*1.00,cz+.10),(.145,.046,.23),seg=16,rings=9),M["strap"],"chest")
        for k,(ox,rad,h0,h1,mat) in enumerate([(-.062,0.024,cz-.02,ct+.24,"metal"),(-.012,0.020,cz+.01,ct+.30,"secondary"),(0.044,0.017,cz-.03,ct+.16,"metal"),(0.083,0.014,cz-.08,ct+.22,"dark")]):
            B.add(*gk.tube((ox,tr[1]*1.035,h0),(ox+ (0.015 if k==1 else 0),tr[1]*1.035,h1),rad,rad,sides=10,rings=2),M[mat],"chest")
            B.add(*gk.uvsphere((ox+(0.015 if k==1 else 0),tr[1]*1.035,h1),(rad*1.35,rad*1.35,rad*1.2),seg=10,rings=6),M["metal"] if k!=1 else M["emission"],"chest")
        B.add(*gk.tube((.085,tr[1]*1.035,ct+.22),(.115,tr[1]*1.075,ct+.38),0.008,0.005,sides=6,rings=2),M["metal"],"chest")
    else:
        # C: compact violet side panels + cream center, slim
        B.add(*gk.uvsphere((0,-tr[1]*.80,cz+.005),(tr[0]*.46,0.064,rz*.72),seg=20,rings=11),M["suit2"],"chest")
        for sg in (-1,1):
            B.add(*gk.uvsphere((sg*tr[0]*.58,-tr[1]*.74,cz+.01),(tr[0]*.23,0.068,rz*.68),seg=16,rings=9),M["strap"],"spine")
            B.add(*gk.uvsphere((sg*tr[0]*.65,-tr[1]*.86,cz+.04),(.042,.032,.073),seg=12,rings=7),M["secondary"],"chest")
        for k in range(3):
            B.add(*gk.uvsphere((0,-tr[1]*.94,cz-rz*.28+k*.038),(.055,.030,.013),seg=12,rings=6),M["primary"],"chest")
        # big tether reel at back-right hip
        cx=0.095; cy=tr[1]*.88+0.04; cz2=0.005
        B.add(*gk.torus(0.078,0.030,seg=28,sides=10,p0=(cx,cy,cz2),axis='Y'),M["primary"],"root")
        vv,ff=gk.torus(0.060,0.017,seg=28,sides=8,p0=(cx,cy+0.006,cz2),axis='Y'); B.add(vv,ff,M["dark"],"root")
        vv,ff=gk.torus(0.040,0.014,seg=24,sides=8,p0=(cx,cy+0.012,cz2),axis='Y'); B.add(vv,ff,M["metal"],"root")
        vv,ff=gk.uvsphere((cx,cy+0.011,cz2),(.034,.034,.034),seg=18,rings=10); B.add(vv,ff,M["secondary"],"root")
        # short dangling tether ribbon to back pouch
        pts=[Vector((cx-.02,cy-.02,cz2-.085)),Vector((cx-.045,cy-.008,cz2-.15)),Vector((cx-.025,cy+.015,cz2-.21)),Vector((cx+.012,cy+.02,cz2-.18))]
        for i in range(len(pts)-1):
            vv,ff=gk.tube(pts[i],pts[i+1],0.010,0.009,sides=6,rings=1,caps=True); B.add(vv,ff,M["secondary"],"root")
    # waist side ribs / soft hose accent on back left
    # --- neck seal + collar ring
    neck_z0=ct-.015; neck_z1=d["neck_top"]+.025
    B.add(*gk.tube((0,0,neck_z0),(0,0,neck_z1),0.085*d["glove_scale"]+0.025,0.075,16,rings=1),M["dark"],"chest")
    v,_=gk.torus(d["helmet"][0]*.68,0.034,seg=28,sides=10,p0=(0,0,neck_z1-.012),axis='Z',squash=0.92); B.add(v,_,M["metal"] if ch!="C" else M["primary"],"chest")
    v,_=gk.torus(d["helmet"][0]*.70,0.018,seg=28,sides=8,p0=(0,0,neck_z1+.012),axis='Z',squash=0.92); B.add(v,_,M["dark"],"chest")
    # --- arms
    for s in S.SIDES:
        sg=1 if s=="L" else -1
        sh,el,wr,palm=S.REST_ARM[ch][s]
        arm_r=d["arm_r"]; fr=d["fore_r"]
        sleeve_mat = M["primary"] if ch=="B" else M["suit"]
        B.add(*gk.tube(sh,el,arm_r*1.07,arm_r*.93,sides=14,rings=3),sleeve_mat,"upper_arm."+s)
        B.add(*gk.uvsphere(sh+(el-sh)*.50,(arm_r*1.04,arm_r*1.04,(el-sh).length*.46),seg=14,rings=8,rot=(el-sh).to_track_quat('Z','Y').to_matrix()),M["secondary"] if ch=="B" else M["suit"],"upper_arm."+s)
        # shoulder armor / bell pauldron
        paul = sh + Vector((sg*0.025,0,0.018))
        pr = arm_r*1.52 if ch=="A" else arm_r*1.36
        B.add(*gk.uvsphere(paul,(pr*1.10,pr*1.02,pr*.94),seg=20,rings=12),M["primary"],"upper_arm."+s)
        B.add(*gk.torus(pr*.86,pr*.115,seg=22,sides=8,p0=paul+Vector((sg*pr*.08,0,-pr*.24)),axis=Vector((sg*.20,0,1)).normalized(),squash=0.95),M["secondary"],"upper_arm."+s)
        # upper sleeve colour band (dark or accent) and cuff
        v1=sh+(el-sh)*.37; v2=sh+(el-sh)*.48
        B.add(*gk.tube(v1,v2,arm_r*1.015,arm_r*1.015,sides=14,rings=1),M["secondary"] if ch=="B" else (M["strap"] if ch=="A" else M["primary"]),"upper_arm."+s)
        # elbow guard
        B.add(*gk.uvsphere(el,(arm_r*.97,arm_r*1.02,arm_r*.97),seg=16,rings=10),M["primary"] if ch=="C" else M["suit2"],"forearm."+s)
        fore_mat = M["primary"] if ch=="B" else M["suit"]
        B.add(*gk.tube(el,wr,fr*1.05,fr*.82,sides=14,rings=3),fore_mat,"forearm."+s)
        # forearm guard plate accent
        B.add(*gk.uvsphere(el+(wr-el)*.56+Vector((sg*.010,-fr*.74,0)),(fr*.84,.034,(wr-el).length*.36),seg=16,rings=9,rot=(wr-el).to_track_quat('Z','Y').to_matrix()),M["secondary"] if ch=="B" else M["strap"],"forearm."+s)
        # ribbed cuff rings
        for k,t in enumerate((0.80,0.88,0.95)):
            c=el+(wr-el)*t; rr=fr*(1.0-(1.0-.82)*t)
            vv,ff=gk.torus(rr*1.04,fr*.13,seg=18,sides=7,p0=c,axis=(wr-el).normalized()); B.add(vv,ff,M["secondary"] if k==1 else M["dark"],"forearm."+s)
        if ch=="B":
            # color-block diagnostic bars on right forearm (character's right), warm coral/amber/cyan
            if s=="R":
                dirf=(wr-el).normalized(); refx=dirf.cross(Vector((0,1,0))).normalized(); refz=refx.cross(dirf).normalized()
                cols=[gk.get_mat("Diag_Coral",(255,100,72),rough=.3,emission=(255,110,75),emit_strength=2.2),
                      gk.get_mat("Diag_Amber",(255,190,70),rough=.3,emission=(255,182,65),emit_strength=2.4),
                      gk.get_mat("Diag_Cyan",(90,232,255),rough=.3,emission=(95,232,255),emit_strength=2.4)]
                for k in range(3):
                    c=el+(wr-el)*(.58+.075*k)
                    # outer-front surface
                    c2=c + Vector((-0.018, -fr*.82, 0.022))
                    B.add(*gk.box(c2,(.085,.020,.018),rot=(wr-el).to_track_quat('Z','Y').to_matrix()),cols[k],"forearm."+s)
        # glove: wrist cuff + palm + back plate + fingers
        hr=hand_rest[s]; xh=hr["x"]; yh=hr["y"]; zh=hr["z"]; H=hr["H"]; wr=hr["wrist"]
        def wl(lx,ly,lz): return wr+xh*lx+yh*ly+zh*lz
        gs=d["glove_scale"]
        # cuff torus around wrist bone axis
        vv,ff=gk.torus(fr*.92,fr*.28,seg=18,sides=8,p0=wl(0,-.008,0),axis=yh); B.add(vv,ff,M["primary"] if ch=="A" else M["glove"],"hand."+s)
        # palm: rounded soft-suit ellipsoid
        pc=wl(0,H*.48,0)
        v,f=gk.uvsphere(pc,(0.048*gs,H*.44,0.029*gs),seg=20,rings=12); B.add(v,f,M["glove"],"hand."+s)
        # heel pad
        B.add(*gk.uvsphere(wl(0,H*.16,0.011*gs),(0.044*gs,H*.24,0.025*gs),seg=16,rings=9),M["glove_dark"],"hand."+s)
        # tactile back-of-hand armor plate (opposite the curling palm side)
        B.add(*gk.uvsphere(wl(0,H*.50,-.026*gs),(0.041*gs,H*.34,.012*gs),seg=18,rings=9),M["primary"] if ch in ("A","C") else M["dark"],"hand."+s)
        # knuckle bumps
        for fi,fn in enumerate(FINGER_NAMES):
            xo=[0.031,0.0105,-0.0105,-0.031][fi]*(H/0.105)*d["finger_scale"]
            B.add(*gk.uvsphere(wl(xo,H*.80,-.025*gs),(.013*gs,.022*gs,.012*gs),seg=10,rings=6),M["secondary"] if ch=="A" else M["metal"],"hand."+s)
        # digits
        for fd in hr["fingers"]:
            mat=M["glove"] if fd["part"]<2 else M["glove_dark"]
            if fd["finger"]=="thumb": mat=M["glove"] if fd["part"]==0 else M["glove_dark"]
            B.add(*gk.tube(fd["head"],fd["tail"],fd["r0"],fd["r1"],sides=9,rings=1),mat,fd["name"])
            B.add(*gk.uvsphere(fd["head"],(fd["r0"]*1.08,fd["r0"]*1.08,fd["r0"]*1.08),seg=10,rings=6),mat,fd["name"])
            B.add(*gk.uvsphere(fd["tail"],(fd["r1"]*1.04,fd["r1"]*1.04,fd["r1"]*1.04),seg=10,rings=6),mat,fd["name"])
            if fd["part"]==2 or (fd["finger"]=="thumb" and fd["part"]==1):
                # textured grip pad ring near fingertip (simply darker material already set)
                pass
        # --- legs
        hip,knee,ankle,toe=S.rest_leg_points(d,sg)
        thigh_r=d["thigh_r"]; shin_r=d["shin_r"]
        B.add(*gk.tube(hip,knee,thigh_r*1.04,thigh_r*.84,sides=14,rings=3),M["suit"],"thigh."+s)
        B.add(*gk.uvsphere(hip,(thigh_r*1.02,thigh_r*1.04,thigh_r*1.04),seg=14,rings=8),M["suit2"],"thigh."+s)
        # outer thigh armor strip
        B.add(*gk.uvsphere(hip+(knee-hip)*.55+Vector((sg*thigh_r*.72,-.012,0)),(thigh_r*.46,.064,(knee-hip).length*.32),seg=14,rings=8,rot=(knee-hip).to_track_quat('Z','Y').to_matrix()),M["primary"] if ch=="C" else M["strap"],"thigh."+s)
        if ch=="A":
            # tool holster strap on left thigh
            vv,ff=gk.torus(thigh_r*.96,thigh_r*.15,seg=20,sides=7,p0=hip+(knee-hip)*.56,axis=(knee-hip).normalized(),squash=1.0); B.add(vv,ff,M["strap"],"thigh."+s)
            if s=="R":
                hc2=hip+(knee-hip)*.59+Vector((-thigh_r*.82,-.035,0))
                B.add(*gk.tube(hc2+Vector((0,0,-.075)),hc2+Vector((0,0,.075)),.032,.035,sides=12,rings=1),M["dark"],"thigh."+s)
                B.add(*gk.uvsphere(hc2+Vector((0,0,.085)),(.037,.035,.034),seg=12,rings=7),M["secondary"],"thigh."+s)
        # knee joint + kneepad
        B.add(*gk.uvsphere(knee,(shin_r*.98,shin_r*.98,shin_r*.98),seg=16,rings=9),M["dark"],"shin."+s)
        kpad=knee+Vector((0,-shin_r*.82,.004))
        B.add(*gk.uvsphere(kpad,(shin_r*(1.28 if ch=="C" else 1.02),shin_r*.66,shin_r*(1.20 if ch=="C" else 1.02)),seg=16,rings=10),M["primary"] if ch in ("A","C") else M["secondary"],"shin."+s)
        # shin suit + armour greave
        B.add(*gk.tube(knee,ankle,shin_r*.94,shin_r*.72,sides=14,rings=3),M["suit2"] if ch!="B" else M["dark"],"shin."+s)
        B.add(*gk.uvsphere(knee+(ankle-knee)*.44+Vector((0,-shin_r*.70,0)),(shin_r*.74,.042,(ankle-knee).length*.33),seg=14,rings=8,rot=(ankle-knee).to_track_quat('Z','Y').to_matrix()),M["primary"] if ch=="C" else M["strap"],"shin."+s)
        # ankle cuff
        vv,ff=gk.torus(shin_r*.79,shin_r*.19,seg=18,sides=8,p0=ankle,axis=(ankle-knee).normalized()); B.add(vv,ff,M["metal"],"shin."+s)
        # boot shell along foot bone
        fdir=(toe-ankle).normalized(); fmid=ankle+(toe-ankle)*.58
        rot=fdir.to_track_quat('Z','Y').to_matrix()
        B.add(*gk.uvsphere(fmid,(d["foot"]*.60,d["foot"]*.56,(toe-ankle).length*.62),seg=18,rings=10,rot=rot),M["boots"],"foot."+s)
        B.add(*gk.uvsphere(ankle+fdir*(toe-ankle).length*.93,(d["foot"]*.52,d["foot"]*.48,d["foot"]*.26),seg=16,rings=8,rot=rot),M["primary"] if ch!="B" else M["secondary"],"foot."+s)
        # tread grooves on sole
        for k in range(3):
            c=ankle+fdir*(toe-ankle).length*(.36+.18*k)+Vector((0,0,-d["foot"]*.31))
            B.add(*gk.uvsphere(c,(d["foot"]*.42,.036,.018),seg=12,rings=6),M["dark"],"foot."+s)
    # --- head skin, ears, hair cap
    fx=d["face_r"]*1.03; fy=d["face_r"]*0.91; fz=d["face_r"]*1.13
    hcvec=Vector((0,-0.010,hc))
    B.add(*gk.uvsphere(hcvec,(fx,fy,fz),seg=26,rings=16),M["skin"],"head")
    for sg in (-1,1):
        B.add(*gk.uvsphere((sg*fx*.97,0.0,hc-.005),(fx*.20,fy*.23,fz*.27),seg=12,rings=8),M["skin"],"head")
    # stylised soft hair cap at back/top
    B.add(*gk.uvsphere((0,0.012,hc+fz*.46),(fx*.99,fy*.97,fz*.58),seg=22,rings=12),M["hair"],"head")
    B.add(*gk.uvsphere((0,-fy*.20,hc+fz*.82),(fx*.70,fy*.75,fz*.23),seg=20,rings=10),M["hair"],"head")
    # nose
    B.add(*gk.uvsphere((0,-fy*.985,hc-fz*.05),(fx*.14,fy*.15,fz*.16),seg=16,rings=10),M["skin"],"head")
    # --- helmet bubble and hardware
    hr=d["helmet"]; hc_h=(0,-.004,hc+.012)
    B.add(*gk.uvsphere(hc_h,hr,seg=32,rings=20),M["glass"],"head")
    # collar ring hugging neck
    vv,ff=gk.torus(hr[0]*.63,hr[0]*.18,seg=30,sides=10,p0=(0,0,d["neck_top"]+.003),axis='Z',squash=0.92); B.add(vv,ff,M["dark"],"chest")
    vv,ff=gk.torus(hr[0]*.64,hr[0]*.055,seg=30,sides=8,p0=(0,0,d["neck_top"]+.022),axis='Z',squash=0.92); B.add(vv,ff,M["metal"] if ch!="C" else M["secondary"],"chest")
    # ear-side comm pods (accent colour) and rear latch
    for sg in (-1,1):
        B.add(*gk.uvsphere((sg*hr[0]*.95,0.0,hc+.005),(hr[0]*.17,hr[1]*.26,hr[2]*.22),seg=16,rings=10),M["primary"] if ch!="B" else M["dark"],"head")
        B.add(*gk.uvsphere((sg*hr[0]*1.07,0.0,hc+.005),(hr[0]*.07,hr[1]*.16,hr[2]*.11),seg=12,rings=8),M["metal"] if ch=="A" else M["secondary"],"head")
    B.add(*gk.uvsphere((0,hr[1]*.91,hc+.08),(hr[0]*.24,hr[1]*.17,hr[2]*.24),seg=14,rings=8),M["dark"],"head")
    B.add(*gk.uvsphere((0,hr[1]*.96,hc+.08),(hr[0]*.12,hr[1]*.10,hr[2]*.12),seg=12,rings=7),M["primary"] if ch!="B" else M["secondary"],"head")
    # helmet painted accent band along side/top (thin torus ring around X at y offset)
    axis_x=Vector((1,0,0)); p0=Vector((0,hr[1]*.03,hc+.012))
    if ch!="B":
        vv,ff=gk.torus(hr[0]*1.0,hr[0]*.055,seg=28,sides=7,p0=Vector((0,hr[1]*.22,hc+.02)),axis='Y',squash=hr[2]/hr[0]); B.add(vv,ff,M["secondary"],"head")
    if ch=="C":
        # small side lamp with bright lavender lens (signature)
        lp=Vector((hr[0]*.93,-hr[1]*.24,hc+hr[2]*.22))
        B.add(*gk.uvsphere(lp,(hr[0]*.18,hr[1]*.24,hr[2]*.18),seg=16,rings=10),M["dark"],"head")
        B.add(*gk.uvsphere(lp+Vector((hr[0]*.11,-.012,.008)),(hr[0]*.105,hr[1]*.16,hr[2]*.115),seg=16,rings=9),M["emission"],"head")
        B.add(*gk.uvsphere(lp+Vector((-hr[0]*.06,-.03,-hr[2]*.08)),(hr[0]*.09,hr[1]*.08,hr[2]*.08),seg=12,rings=8),M["metal"],"head")
    elif ch=="A":
        # short brass antenna stub with warm tip behind ear
        B.add(*gk.tube((hr[0]*.62,hr[1]*.55,hc+hr[2]*.52),(hr[0]*.78,hr[1]*.72,hc+hr[2]*1.04),hr[0]*.085,hr[0]*.06,sides=10,rings=1),M["metal"],"head")
        B.add(*gk.uvsphere((hr[0]*.78,hr[1]*.72,hc+hr[2]*1.07),(hr[0]*.11,hr[1]*.11,hr[2]*.11),seg=12,rings=7),M["emission"],"head")
    else:
        # tiny status beacon on comm pod
        B.add(*gk.uvsphere((-hr[0]*1.05,hr[1]*.10,hc+hr[2]*.16),(hr[0]*.075,hr[1]*.10,hr[2]*.085),seg=12,rings=7),M["emission"],"head")
    body=B.build(rig)
    return body

def build_face(ch,d,rig,M):
    F=gk.Part(f"{ch}_Face")
    hc=d["head_center"]; r=d["face_r"]
    fx=r*1.03; fy=r*.91; fz=r*1.13; hcv=Vector((0,-.010,hc))
    eye_dx=fx*.43; eye_y=-fy*.875; eye_z=hc+fz*.15
    erx=r*.275; ery=r*.175; erz=r*.335
    # We need material directly; helper closure
    def add(verts,faces,mat,bone): F.add(verts,faces,mat,bone)
    # eyes: whites fixed to head, irises/pupils/highlights driven by eye bones
    for s in ("L","R"):
        sg=1 if s=="L" else -1
        ec=Vector((sg*eye_dx,eye_y,eye_z))
        add(*gk.uvsphere(ec,(erx,ery,erz),seg=24,rings=14),M["eye_white"],"head")
        # iris sits on front curved surface of sclera
        ic=ec+Vector((0,-ery*.86,0.0))
        add(*gk.uvsphere(ic,(erx*.55,ery*.38,erz*.55),seg=20,rings=12),M["iris"],"face_eye."+s)
        pc=ic+Vector((0,-ery*.28,0))
        add(*gk.uvsphere(pc,(erx*.28,ery*.23,erz*.30),seg=18,rings=10),M["pupil"],"face_eye."+s)
        # catchlights
        add(*gk.uvsphere(pc+Vector((-erx*.12,-ery*.22,erz*.14)),(erx*.095,ery*.10,erz*.11),seg=10,rings=6),M["teeth"],"face_eye."+s)
        add(*gk.uvsphere(pc+Vector((erx*.075,-ery*.21,-erz*.085)),(erx*.045,ery*.06,erz*.055),seg=8,rings=5),M["teeth"],"face_eye."+s)
        # upper and lower lid shells (same skin, slightly darker)
        uc=Vector((sg*eye_dx,eye_y-ery*.13,eye_z+erz*.78))
        add(*gk.uvsphere(uc,(erx*1.17,ery*1.03,erz*.49),seg=22,rings=11),M["skin_shade"],"face_lidU."+s)
        lc=Vector((sg*eye_dx,eye_y-ery*.06,eye_z-erz*.77))
        add(*gk.uvsphere(lc,(erx*1.09,ery*.98,erz*.30),seg=22,rings=11),M["skin"],"face_lidL."+s)
        # lash line just above opening
        add(*gk.uvsphere((sg*eye_dx,eye_y-ery*.67,eye_z+erz*.57),(erx*.95,ery*.23,erz*.075),seg=18,rings=8),M["hair"],"face_lidU."+s)
        # eyebrows expressive thick soft arches
        bc=Vector((sg*eye_dx*1.04,eye_y-ery*.36,eye_z+erz*1.62))
        rot=Matrix.Rotation(math.radians(-sg*8),3,'Y')
        add(*gk.uvsphere(bc,(erx*1.17,ery*.54,erz*.25),seg=18,rings=9,rot=rot),M["hair"],"face_brow."+s)
    # cheeks soft discs
    for sg in (-1,1):
        add(*gk.uvsphere((sg*fx*.55,-fy*.865,hc-fz*.26),(fx*.20,.016,fz*.11),seg=16,rings=8),M["blush"],"face_cheek."+("L" if sg>0 else "R"))
    # mouth: dark open oval + small lower lip volume
    mz=hc-fz*.43; my=-fy*.955
    add(*gk.uvsphere((0,my,mz),(r*.285,.018,r*.082),seg=24,rings=12),M["lip"],"face_mouth")
    add(*gk.uvsphere((0,my-.004,mz-r*.082),(r*.23,.022,r*.050),seg=20,rings=10),M["skin_shade"],"face_mouth")
    add(*gk.uvsphere((0,my-.005,mz+r*.082),(r*.20,.020,r*.036),seg=20,rings=10),M["skin_shade"],"face_mouth")
    # small upper teeth glimmer, driven with mouth (scales small)
    add(*gk.uvsphere((0,my-.010,mz+r*.045),(r*.15,.011,r*.023),seg=16,rings=8),M["teeth"],"face_mouth")
    face=F.build(rig)
    return face