"""Original procedural temporary audio bed for the 4625 Gate 1 animatic. No samples, no speech, no external assets.
Synthesizes every tone and noise burst from sine partials / seeded band-limited pseudo-noise; stereo 48 kHz / 16-bit PCM.
Usage: bundled-python deliverables/01_project/build_audio.py [output relative to project root]
"""
import sys, wave, math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/(sys.argv[1] if len(sys.argv)>1 else "deliverables/08_preview/gate1_temp_audio_procedural.wav")
SR=48000; DUR=30.0; N=int(SR*DUR); T=np.arange(N,dtype=np.float64)/SR
L=np.zeros(N); R=np.zeros(N); rng=np.random.default_rng(4625)
def add(sig,start,pan=0.0,gain=1.0):
    i=int(round(start*SR)); n=min(len(sig),N-i)
    if i<0 or n<=0: return
    a=(pan+1)*math.pi/4; L[i:i+n]+=sig[:n]*gain*math.cos(a); R[i:i+n]+=sig[:n]*gain*math.sin(a)
def env_ar(n,a,r):
    e=np.ones(n); na=max(1,int(a*SR)); nr=max(1,int(r*SR)); na=min(na,n); nr=min(nr,n)
    e[:na]=np.sin(np.linspace(0,math.pi/2,na))**2; e[-nr:]*=np.cos(np.linspace(0,math.pi/2,nr))**2; return e
def pad(freqs,start,dur,a=1.0,r=1.5,level=0.04,detune=.0025,wobble=.22):
    n=int(dur*SR); tt=np.arange(n)/SR; sig=np.zeros(n)
    for j,f in enumerate(freqs):
        for d in (-detune,0.0,detune):
            ph=rng.uniform(0,2*math.pi); lfo=1+wobble*np.sin(2*math.pi*(.09+.017*j)*tt+rng.uniform(0,6.28))
            sig+=(np.sin(2*math.pi*f*(1+d)*tt+ph)+.24*np.sin(2*math.pi*2*f*(1+d)*tt+ph*.7)+.06*np.sin(2*math.pi*3*f*(1+d)*tt+ph*1.3))*lfo/3
    sig*=env_ar(n,a,r)*level/max(1,len(freqs))
    add(sig,start,-.42,1.0); add(np.roll(sig,137),start,.42,.85)
def noise_band(n,fc,bw):
    w=rng.standard_normal(n); F=np.fft.rfft(w); f=np.fft.rfftfreq(n,1/SR); W=np.exp(-.5*((f-fc)/bw)**2); return np.fft.irfft(F*W,n)/(math.sqrt(float(np.sum(W*W))/max(1,n))+1e-9)
def bell(freq,start,dur=.9,level=.05,pan=0.0,bright=1.0):
    n=int(dur*SR); tt=np.arange(n)/SR; sig=np.zeros(n)
    for mul,amp,dk in [(1,1,3.5),(2.01,.42,4.8),(2.99,.22*bright,6.0),(4.13,.15*bright,8.0),(5.45,.07*bright,10.5)]:
        sig+=amp*np.sin(2*math.pi*freq*mul*tt+rng.uniform(0,6.28))*np.exp(-dk*tt)*(1-np.exp(-180*tt))
    add(sig,start,pan,level)
def thump(start,f0=95,f1=42,dur=.42,level=.32,pan=0.0):
    n=int(dur*SR); tt=np.arange(n)/SR; ph=2*math.pi*(f0*tt+(f1-f0)*tt*tt/(2*dur)); sig=np.sin(ph)*np.exp(-tt*10.5)*(1-np.exp(-tt*260)); add(sig,start,pan,level)
def whoosh(start,dur=.65,f0=300,f1=1700,level=.085,pan0=-.45,pan1=.45,bw=900):
    n=int(dur*SR); tt=np.arange(n)/SR; u=tt/dur; k=(f1-f0)/dur; sweep=np.sin(2*math.pi*(f0*tt+.5*k*tt*tt)); air=noise_band(n,(f0+f1)/2,bw); env=(u**.7)*((1-u)**1.35)*np.maximum(0,np.sin(math.pi*u))**.55; s=(.38*sweep+.5*air)*env; add(s,start,pan0,level); add(np.roll(s,73),start,pan1,level*.78)
def tick(start,freq=1600,level=.05,pan=0.0,dur=.055):
    n=int(dur*SR); tt=np.arange(n)/SR; s=(np.sin(2*math.pi*freq*tt)+.5*np.sin(2*math.pi*freq*1.53*tt)+.35*noise_band(n,freq*1.3,2500))*np.exp(-tt*90); add(s,start,pan,level)

# -------- 0-10 s S01: quiet drifting probe / left bay / first grip and recoil
pad([55.0,82.41,110.0,164.81,196.0],0,11.8,a=1.8,r=2.6,level=.065)
pad([220.0,261.63,329.63],1.0,9.2,a=2.2,r=2.0,level=.025,detune=.004)
hh=(np.sin(2*math.pi*120*T)+.4*np.sin(2*math.pi*180*T))*(.011+.017*np.exp(-((T-1.45)/.41)**2))
L+=hh*.8; R+=np.roll(hh,193)
for off,pan,g in [(-.08,-.5,.035),(0.0,-.15,.07),(.105,.25,.05),(.19,.05,.028)]:
    n=int(.12*SR); tt=np.arange(n)/SR; zap=(noise_band(n,4300,2200)+.6*np.sin(2*math.pi*(780-900*tt)*tt))*np.exp(-tt*36); add(zap,1.333+off,pan,g)
for t0,pan,g in [(1.02,-.2,.025),(2.82,-.25,.03),(2.94,-.2,.022),(3.25,.05,.018)]: tick(t0,2100+180*rng.uniform(-1,1),g,pan,.04)
whoosh(4.58,.48,260,880,level=.045,pan0=-.45,pan1=.0,bw=600)
thump(4.917,118,55,.32,.11,-.08); tick(4.917,1180,.055,-.05,.08); tick(4.96,2350,.035,.03,.07)
whoosh(5.42,.52,1200,340,level=.11,pan0=-.12,pan1=-.42,bw=1400); thump(5.583,88,43,.46,.20,-.25)
bell(440,5.67,1.4,.048,-.1); bell(659.25,6.15,1.5,.032,.12)
for t0,f,p in [(7.0,329.63,-.05),(7.30,440,.1),(7.66,523.25,.0),(8.4,659.25,.16),(9.3,783.99,.0)]: bell(f,t0,1.8,.045,p)
pad([73.42,110.0,146.83,220.0],8.7,3.4,a=.7,r=1.4,level=.056)  # shared hold warmth around f224-240
# -------- 10-20 s S02: inspection pulse, burst, tumble and rescue catch
pad([49.0,73.42,98.0,146.83],10.2,6.3,a=1.4,r=1.3,level=.055)
pad([155.56,185.0,233.08],10.0,6.0,a=1.9,r=.9,level=.023,detune=.005,wobble=.55)
for j in range(12):
    t0=10.05+j*.42; lev=.046 if j<9 else .068; bell([293.66,349.23,440.0][j%3],t0,.62,lev,(-.22 if j%2 else .1),.75)
    if j%3==0: tick(t0+.02,1650+rng.uniform(-80,80),.022,.05,.045)
whoosh(10.9,.74,380,1200,level=.037,pan0=-.55,pan1=.18,bw=700)
for t0 in [14.02,14.12,14.21]: tick(t0,1550,.039,-.18,.05)
# burst f354 = 14.75 s: crack, downward discharge sweep and low concussion
for off,pan,g in [(-.035,-.3,.15),(.0,.05,.2),(.03,.28,.11)]:
    n=int(.38*SR); tt=np.arange(n)/SR; zap=(noise_band(n,3400,3300)+.6*np.sin(2*math.pi*(1600*tt-(900/.38)*tt*tt/2)*2*math.pi*.159))*np.exp(-tt*(16+4*off**2*1000)); add(zap,14.75+off,pan,g)
thump(14.75,132,36,.76,.44,0.0)
n=int(1.35*SR); tt=np.arange(n)/SR; sw=np.sin(2*math.pi*(1400*tt+(-1080)*tt*tt/(2*1.35)))*np.exp(-tt*2.6)*env_ar(n,.025,.7); add(sw,14.77,0.0,.071)
whoosh(15.14,1.28,1800,320,level=.14,pan0=-.2,pan1=.55,bw=1700)
whoosh(16.08,.72,1500,260,level=.07,pan0=.52,pan1=.12,bw=1200)
# C dive f398 = 16.58, catch f446 = 18.583
whoosh(16.44,.38,420,1900,level=.076,pan0=.46,pan1=.05,bw=900)
thump(18.583,105,49,.4,.24,.08); tick(18.583,1480,.085,.08,.095); tick(18.605,2670,.05,.12,.09)
for j,(f,p) in enumerate([(880,.0),(987.77,.1),(1174.66,-.08),(1318.51,.12),(1760,.0)]): bell(f,18.64+j*.045,1.5,.048,p,1.3)
pad([65.41,98.0,130.81,196.0,261.63],18.35,2.15,a=.28,r=.6,level=.06)
# -------- 20-30 s S03: measure, reverse-pull, push, lock, green wave and held resolve
pad([55.0,82.41,110.0,164.81,196.0],19.85,7.0,a=1.0,r=1.1,level=.058,wobble=.32)
for j in range(8):
    t0=20.1+j*.56; tick(t0,680+j*38,.031,-.26+j*.055,.08); bell([220,261.63,329.63,293.66][j%4],t0+.075,.5,.028,.08+j*.02,.8)
whoosh(20.9,.62,240,660,level=.05,pan0=.1,pan1=.45,bw=520)
whoosh(22.28,.74,210,940,level=.085,pan0=.0,pan1=.43,bw=620)
for j,t0 in enumerate([22.92,23.333,23.667,23.875]):
    tick(t0,760+j*84,.055,.22+j*.035,.053); thump(t0,96+j*4,62,.12,.084,.24)
# locking f580 = 24.167 s
thump(24.167,128,48,.58,.36,.29); tick(24.167,1220,.12,.29,.14); tick(24.205,2560,.07,.33,.12); tick(24.243,3090,.05,.24,.11)
pad([73.42,110.0,146.83,220.0],24.14,5.3,a=.5,r=2.9,level=.055,detune=.004,wobble=.32)
# green wave f610=25.417 arrives right->top->left->end window, staggered hand-offs
for j,(dt,f,p) in enumerate([(0,523.25,.28),(.25,659.25,.42),(.5,783.99,.55),(.75,880,.25),(1.0,1046.5,.08),(1.25,1318.51,.42),(1.583,1567.98,.0)]):
    bell(f,25.417+dt,2.9,.052+j*.004,p,1.15); bell(f*2,25.47+dt,1.6,.021,p*.6,.9)
for j in range(10):
    t0=26.1+j*.25; bell(1046.5*(2**(j%5/12)),t0,.8,.025,[.48,-.4,.25][j%3],.7)
pad([110.0,146.83,220.0,277.18,329.63,440.0,554.37],26.25,3.6,a=2.0,r=.22,level=.083,detune=.003,wobble=.18)
# corridor air bed, cross-faded at both ends
airL=noise_band(N,185,170)*.0045; airR=np.roll(noise_band(N,210,190),777)*.0042; master=env_ar(N,.35,.38)
L=(L+airL)*master; R=(R+airR)*master
peak=max(float(np.max(np.abs(L))),float(np.max(np.abs(R))))
if peak>.89:
    L*=.89/peak; R*=.89/peak
pcm=np.clip(np.stack([L,R],axis=1),-1,1); pcm=(pcm*32767).astype("<i2")
OUT.parent.mkdir(parents=True,exist_ok=True)
with wave.open(str(OUT),"wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
rms=math.sqrt(float(np.mean(L*L+R*R))/2)
print("AUDIO_OK",{"path":str(OUT.relative_to(ROOT)).replace(chr(92),"/"),"frames":N,"sample_rate":SR,"channels":2,"seconds":DUR,"peak_before_limit":round(peak,5),"peak_after":round(max(float(np.max(np.abs(L))),float(np.max(np.abs(R)))),5),"rms":round(rms,5),"bytes":OUT.stat().st_size})
