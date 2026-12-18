"""Gate 1 low-res still renderer. Call with the candidate blend loaded; always via shared serial wrapper + receipt logger.
No args: render the frozen still set to deliverables/08_preview. Optional: --trial <relative artifacts dir> <comma frames> for diagnosis only.
"""
import bpy, sys, time, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
STILLS=[(1,"S01_first"),(32,"S01_bay_flicker"),(69,"S01_A_examines_glove"),(118,"S01_A_grab_contact"),(134,"S01_A_recoil_peak"),(174,"S01_A_steadies"),(231,"S01_A_solo_present"),(240,"S01_end"),
(241,"S02_first"),(288,"S02_B_inspects"),(326,"S02_inspect_arc"),(354,"S02_burst_peak"),(384,"S02_C_alerts_plant"),(424,"S02_C_dive_reach"),(446,"S02_C_catch_contact"),(480,"S02_end"),
(481,"S03_first"),(512,"S03_C_aligns"),(550,"S03_reverse_prep"),(568,"S03_push"),(580,"S03_locked"),(600,"S03_hands_open"),(652,"S03_green_wave"),(720,"S03_end_green")]
def strip_png(path):
    # Blender embeds a File tEXt chunk; keep only image-critical RGB chunks for a metadata-minimal low-res deliverable.
    import struct
    b=Path(path).read_bytes(); assert b[:8]==bytes([137,80,78,71,13,10,26,10]); out=[b[:8]]; i=8
    while i<len(b):
        n=struct.unpack(">I",b[i:i+4])[0]; typ=b[i+4:i+8]; chunk=b[i:i+12+n]; i+=12+n
        if typ in (b"IHDR",b"IDAT",b"IEND"): out.append(chunk)
        if typ==b"IEND": break
    Path(path).write_bytes(b"".join(out))

def main():
    sc=bpy.context.scene
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if args and args[0]=="--trial":
        out=ROOT/args[1]; out.mkdir(parents=True,exist_ok=True); frames=set(int(x) for x in args[2].split(",")); jobs=[(f,n) for f,n in STILLS if f in frames]; prefix="trial_"
    else:
        out=ROOT/"deliverables"/"08_preview"; out.mkdir(parents=True,exist_ok=True); jobs=STILLS; prefix=""
    print("RENDER_CONFIG",sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage,sc.render.engine,sc.render.fps,sc.frame_start,sc.frame_end,sc.render.filepath)
    log=[]
    for f,name in jobs:
        sc.frame_set(f); t=time.time(); cam=sc.camera.name if sc.camera else None
        shot,rest=name.split("_",1); p=out/(prefix+f"{shot}_f{f:03d}_{rest}.png")
        sc.render.filepath=str(p); bpy.ops.render.render(write_still=True)
        dt=time.time()-t; assert p.exists(); strip_png(p); log.append(dict(frame=f,semantic=name,path=str(p.relative_to(ROOT)).replace("\\","/"),camera=cam,seconds=round(dt,3),bytes=p.stat().st_size))
        print("STILL_DONE",f,name,cam,round(dt,3),p.stat().st_size if p.exists() else None,flush=True)
    (out/(prefix+"render_log.json")).write_text(json.dumps(log,indent=2),encoding="utf-8")
    print("STILLS_OK",len(log))
if __name__=="__main__": main()
