"""Gate 1 low-res EEVEE animatic proxy renderer, shared-slot compliant chunks.
Saved candidate is NOT modified. Native temporal sampling: every film frame f=1..720 is independently
rendered at 24 fps via the saved animated camera markers. Low render sampling (<=4 spp) and 640x360 only;
NO frame dropping, no interpolation, no repeated-frame substitution. CLI after --: --samples 2 --first 1 --count 60
--outdir artifacts/animatic_r15_frames --progress artifacts/animatic_r15_progress.json.
A resumable progress file is accepted only for the SAME candidate SHA and settings; every earlier PNG is
verified byte-for-byte before rendering more. Always launched via shared serial wrapper + receipt logger.
"""
import bpy, sys, time, json, datetime, struct, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
def arg(n,d): return argv[argv.index(n)+1] if n in argv else d
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
samples=int(arg("--samples","2")); first=int(arg("--first","1")); count=int(arg("--count","60"))
assert 1<=samples<=4 and 1<=first<=720 and 1<=count<=720 and first+count-1<=720
OUT=ROOT/arg("--outdir","artifacts/animatic_r15_frames"); OUT.mkdir(parents=True,exist_ok=True)
PROG=ROOT/arg("--progress","artifacts/animatic_r15_progress.json")
TOTAL=720; CAND=Path(bpy.data.filepath); CAND_SHA=sha(CAND); CAND_BYTES=CAND.stat().st_size; SCRIPT_SHA=sha(Path(__file__))
SCHEMA="clawhunt-4625-animatic-proxy-samples-v2"
CAND_VERSION="G1-candidate-2026-12-18-r15-continuous-waist-art-geometry"
def strip_png(path):
    b=Path(path).read_bytes(); assert b[:8]==bytes([137,80,78,71,13,10,26,10]); out=[b[:8]]; i=8
    while i<len(b):
        n=struct.unpack(">I",b[i:i+4])[0]; typ=b[i+4:i+8]; chunk=b[i:i+12+n]; i+=12+n
        if typ in (b"IHDR",b"IDAT",b"IEND"): out.append(chunk)
        if typ==b"IEND": break
    assert i==len(b); Path(path).write_bytes(b"".join(out))
sc=bpy.context.scene
assert sc.frame_start==1 and sc.frame_end==720 and sc.render.fps==24 and sc.render.fps_base==1.0
assert sc.render.resolution_x==640 and sc.render.resolution_y==360 and sc.render.resolution_percentage==100
assert sc.render.engine=="BLENDER_EEVEE" and CAND.stem=="clawhunt_4625_gate1_candidate_r15_review"
assert sc.get("candidate_version")==CAND_VERSION, "progress/rendering must bind the r15 candidate version"
# In-memory render overrides only. Never save the quick proxy settings over the candidate.
sc.eevee.taa_render_samples=samples
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.image_settings.color_depth='8'; sc.render.image_settings.compression=25
if PROG.exists():
    data=json.loads(PROG.read_text(encoding="utf-8"))
    assert data.get("schema")==SCHEMA, "stale or unknown progress schema; start with a fresh progress path"
    for k,v in dict(samples=samples,fps=24,total_frames=720,resolution=[640,360],candidate_sha256=CAND_SHA,candidate_bytes=CAND_BYTES,candidate_version=CAND_VERSION).items():
        assert data.get(k)==v, ("progress identity mismatch",k)
else:
    data={"schema":SCHEMA,"policy":"EEVEE low-sampling proxy at native24fps; every frame1..720 independently rendered; not a final render","samples":samples,"fps":24,"total_frames":720,"resolution":[640,360],"candidate_sha256":CAND_SHA,"candidate_bytes":CAND_BYTES,"candidate_version":CAND_VERSION,"entries":[]}
by={}; seen=set()
for e in data.get("entries",[]):
    f=e["frame"]; assert isinstance(f,int) and 1<=f<=720 and f not in seen; seen.add(f)
    p=ROOT/e["file"]; assert p.is_file() and p.stat().st_size==e["bytes"] and sha(p)==e["sha256"], ("prior PNG integrity failure",f)
    assert e.get("candidate_sha256")==CAND_SHA and e.get("samples")==samples, ("prior entry identity failure",f)
    by[f]=e
data["entries"]=sorted(by.values(),key=lambda e:e["frame"]); data["render_script_sha256"]=SCRIPT_SHA
t0=time.time()
for frame in range(first,first+count):
    k=frame; f=frame; p=OUT/f"native_{f:04d}.png"; sc.frame_set(f); sc.render.filepath=str(p); t=time.time()
    bpy.ops.render.render(write_still=True); assert p.exists(); strip_png(p)
    rec={"frame":f,"camera":sc.camera.name,"file":p.relative_to(ROOT).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p),"seconds":round(time.time()-t,3),"samples":samples,"candidate_sha256":CAND_SHA}
    by[k]=rec
    data["entries"]=sorted(by.values(),key=lambda e:e["frame"]); data["updated_utc"]=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"); PROG.write_text(json.dumps(data,indent=1),encoding="utf-8")
    print("ANIMATIC_NATIVE_FRAME",f,sc.camera.name,rec["seconds"],rec["bytes"],flush=True)
assert sha(CAND)==CAND_SHA and CAND.stat().st_size==CAND_BYTES, "candidate changed during render"
print("ANIMATIC_CHUNK_OK",first,count,"samples",samples,"elapsed_s",round(time.time()-t0,2),"total_logged",len(data["entries"]),"candidate_sha256",CAND_SHA,flush=True)
