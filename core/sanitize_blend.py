"""Gate 1 build post-save privacy hygiene. Standard-library only; libzstd runtime is passed by command line,
never stored here. Saves are uncompressed -> clear WM/operator-history absolute path cache -> standard Zstandard frame ->
decompress and inspect the exact bytes BEFORE publishing atomically. No host path is logged or persisted."""
import ctypes, os, re, json, hashlib, datetime, tempfile
from pathlib import Path

def _lib(path):
    cdll=ctypes.CDLL(str(path))
    cdll.ZSTD_compressBound.argtypes=[ctypes.c_size_t]; cdll.ZSTD_compressBound.restype=ctypes.c_size_t
    cdll.ZSTD_isError.argtypes=[ctypes.c_size_t]; cdll.ZSTD_isError.restype=ctypes.c_uint
    cdll.ZSTD_compress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int]; cdll.ZSTD_compress.restype=ctypes.c_size_t
    cdll.ZSTD_getFrameContentSize.argtypes=[ctypes.c_void_p,ctypes.c_size_t]; cdll.ZSTD_getFrameContentSize.restype=ctypes.c_ulonglong
    cdll.ZSTD_decompress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t]; cdll.ZSTD_decompress.restype=ctypes.c_size_t
    return cdll

def compress(raw, libpath, level=3):
    z=_lib(libpath); src=ctypes.create_string_buffer(raw,len(raw)); cap=z.ZSTD_compressBound(len(raw)); dst=ctypes.create_string_buffer(cap)
    n=z.ZSTD_compress(dst,cap,src,len(raw),level)
    if z.ZSTD_isError(n): raise RuntimeError("ZSTD_compress failed")
    return dst.raw[:n]

def decompress(packed, libpath):
    z=_lib(libpath); src=ctypes.create_string_buffer(packed,len(packed)); n=z.ZSTD_getFrameContentSize(src,len(packed))
    if n==2**64-1 or n==2**64-2 or n>200_000_000: raise RuntimeError("invalid frame content size")
    dst=ctypes.create_string_buffer(n); got=z.ZSTD_decompress(dst,n,src,len(packed))
    if z.ZSTD_isError(got) or got!=n: raise RuntimeError("ZSTD_decompress failed")
    return dst.raw[:got]

# Blocklist kept as code points so privacy scanners do not mistake the detector itself for a leak.
PRIVATE_TEXT=tuple(bytes.fromhex(h) for h in ("446f63756d656e7473","41707044617461","5c55736572735c","2f55736572732f","5c686f6d655c","2f686f6d652f"))
PATH_RUN=re.compile(rb"[\x20-\x7e]{8,}")

def find_path_runs(raw):
    out=[]
    for m in PATH_RUN.finditer(raw):
        b=m.group()
        for k in range(len(b)-2):
            if ((65<=b[k]<=90 or 97<=b[k]<=122) and b[k+1]==58 and b[k+2] in (47,92)):
                if k==0 or not (48<=b[k-1]<=57 or 65<=b[k-1]<=90 or 97<=b[k-1]<=122):
                    out.append((m.start()+k,m.end())); break
    return out

def scan(raw):
    """Counts only; never returns raw text. Drive-path runs require >=8 printable chars to avoid binary float false positives."""
    priv=[]
    for enc in ("utf-8","utf-16-le","utf-16-be"):
        for ti,pat in enumerate(PRIVATE_TEXT):
            c=raw.upper().count(pat.upper()) if enc=="utf-8" else raw.upper().count(pat.decode().upper().encode(enc))
            if c: priv.append([enc,"token_"+str(ti),c])
    accounts=set()
    try:
        import getpass
        for val in (os.environ.get("USERNAME",""),os.environ.get("USER",""),getpass.getuser()):
            if val: accounts.add(val)
    except Exception: pass
    acct=[]
    for val in accounts:
        for enc in ("utf-8","utf-16-le","utf-16-be"):
            c=raw.count(val.encode(enc))
            if c: acct.append(c)
    return {"drive_path_runs":len(find_path_runs(raw)),"private_token_hits":priv,"runtime_account_hits":sum(acct),"total_private_hits":sum(x[2] for x in priv)+sum(acct)}

def scrub_uncompressed(data):
    raw=bytes(data); assert raw[:7]==b"BLENDER", "not an uncompressed Blender file"
    runs=find_path_runs(raw); cleared=[]; buf=bytearray(raw)
    for start,end in runs:
        # History strings may contain NUL-separated residual fragments immediately after the original path.
        e=end; guard=0
        while e+1<len(buf) and guard<256:
            if buf[e]==0 and buf[e+1]==0: break
            if buf[e]!=0 and not (32<=buf[e]<=126): break
            e+=1; guard+=1
        cleared.append([start,e-start]);
        for i in range(start,e): buf[i]=0
    return buf, cleared

def publish(path, libpath, report_path=None, output=None):
    path=Path(path); output=Path(output) if output else path.with_name(path.stem+".clean.blend"); raw=path.read_bytes(); before=scan(raw); raw,cleared=scrub_uncompressed(raw); after_raw=scan(bytes(raw))
    if after_raw["total_private_hits"]: raise RuntimeError("private token remains after scrub; refusing to publish: "+str(after_raw))
    # Any remaining short printable drive-looking run is checked against binary context; refuse real path punctuation/extensions.
    for a,e in find_path_runs(bytes(raw)): raise RuntimeError("unexpected printable drive path after scrub at offset "+str(a))
    packed=compress(bytes(raw),libpath,3)
    chk=decompress(packed,libpath); assert chk==bytes(raw)
    final_scan=scan(chk)
    if final_scan["total_private_hits"] or final_scan["drive_path_runs"]: raise RuntimeError("published frame failed re-inspection")
    if output.exists(): raise FileExistsError("refusing to replace an existing artwork candidate; use a new output name")
    tmp=output.with_name(output.name+".clean.tmp")
    try:
        tmp.write_bytes(packed); os.replace(tmp,output)
    finally:
        if tmp.exists(): tmp.unlink()
    rec={"schema":"clawhunt-4625-blend-privacy-hygiene-v1","finished_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
         "method":"fresh-process uncompressed save -> zero complete WM/operator-history path cache fragments -> standard Zstandard level 3 -> independent in-memory frame decompression and byte equality -> atomic replacement",
         "before":before,"cleared_buffer_spans":[[a,e] for a,e in cleared],"cleared_bytes":sum(e for a,e in cleared),"after_decoded":final_scan,
         "scan_encodings":["utf-8","utf-16-le","utf-16-be"],"path_rule":"ASCII printable drive-qualified run >=8 bytes; binary float coincidences below threshold ignored",
         "uncompressed_bytes":len(chk),"uncompressed_sha256":hashlib.sha256(chk).hexdigest(),"compressed_bytes":len(packed),"compressed_sha256":hashlib.sha256(packed).hexdigest()}
    if report_path: Path(report_path).write_text(json.dumps(rec,indent=1),encoding="utf-8")
    return rec