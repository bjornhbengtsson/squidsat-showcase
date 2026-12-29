"""Original music for the board shorts. Reads each short's events.json, so every part that lands is a note on the grid.
    AUDIO=/path/to/film/audio python3 music.py EVENTS_DIR OUT.wav
One motif for all of them, the SquidSat theme (scale steps 3 5 | 8 7 | 5 6), in six moods. Wood, water bowls, glass, hand percussion and voices; all synthesised."""
import sys,os,json,numpy as np
sys.path.insert(0,os.environ.get('AUDIO',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','audio')))
import build as B
SR=B.SR;J=json.load(open(sys.argv[1]+'/events.json'));NM=J['name'];END=J['end'];B.N=int(round(END*SR));B.DUR=END;rng=np.random.default_rng(sum(map(ord,NM))*7)
bt=60/J['bpm'];bar=4*bt;go=J['go'];mt=B.mtof
def steel(m,dur=.9,h=.6):                                             # steel pan: a bright mallet, the octave and twelfth singing after it
    n=int(dur*SR);t=np.arange(n)/SR;f=float(mt(m))*(1+.004*np.exp(-t/.03));p=2*np.pi*np.cumsum(f)/SR
    y=np.sin(p)*np.exp(-t/.30)+.42*np.sin(2.003*p+.4)*np.exp(-t/.20)*(1-np.exp(-t/.012))+.20*h*np.sin(3.01*p+1)*np.exp(-t/.10)+.07*h*np.sin(4.1*p)*np.exp(-t/.05);return y*B.env_ar(n,.002,.1)
def bowl(m,dur=1.8,bend=.35):                                         # water bowl: glassy ring whose pitch leans as the water moves
    n=int(dur*SR);t=np.arange(n)/SR;f=float(mt(m))*2**((bend*np.exp(-t/.10)-.18*bend*np.sin(2*np.pi*3.1*t)*np.exp(-t/.5))/12);p=2*np.pi*np.cumsum(f)/SR
    y=np.sin(p)*np.exp(-t/.55)+.30*np.sin(2.71*p+.7)*np.exp(-t/.16)+.12*np.sin(5.1*p+.2)*np.exp(-t/.05);return y*B.env_ar(n,.002,.25)
def block(m,dur=.16):
    n=int(dur*SR);t=np.arange(n)/SR;f=float(mt(m));y=np.sin(2*np.pi*f*t)*np.exp(-t/.022)+.6*np.sin(2*np.pi*1.52*f*t+.5)*np.exp(-t/.012)+.25*B.filt(rng.standard_normal(n),'band',[1800,5200],1)*np.exp(-t/.004);return y*B.env_ar(n,.0008,.03)
def shake(dur=.09,b=1.):n=int(dur*SR);t=np.arange(n)/SR;return B.filt(rng.standard_normal(n),'high',5200)*np.minimum(1,t/.012)*np.exp(-t/.028)*b
def spic(m,dur=.32,fc=2600):                                          # short bowed strings
    n=int(dur*SR);t=np.arange(n)/SR;o=np.zeros((n,2));f=float(mt(m))
    for d,p in((-7,-.6),(-2,-.2),(3,.2),(8,.6)):o+=B.pan2(B.saw(f*2**(d/1200),n,rng.random()),p)/4
    return B.filt(o,'low',fc)*(np.minimum(1,t/.012)*np.exp(-t/.13))[:,None]*B.env_ar(n,.003,.05)[:,None]
def boom(g=1.):return B.thump(74,38,1.5,.42,1.8)*g
K=dict(build=2,hello=3,BATT=2,EPS05=0,OBC2=7,CONN=5,DANT=3,ALL=2)[NM];R=48+K             # key: D, C, G, F, E flat, D
dry=dict(drum=B.buf(),mal=B.buf(),bass=B.buf(),sus=B.buf(),vox=B.buf(),lead=B.buf());SEND=dict(drum=.10,mal=.24,bass=.03,sus=.34,vox=.42,lead=.38)
def put(k,x,t,g,p=0):B.add(dry[k],x,t,g,p)
CH=dict(I=(0,4,7,14),vi=(-3,0,4,11),IV=(-7,0,4,7+2),V=(-5,2,7,12),ii=(-10,2,5,9),sus=(-5,0,2,7),iii=(-8,4,7,11))
def chord(c,t,d,g=1.,vow=('oo','ah'),hi=12,air=True):
    ns=[R+12+q for q in CH[c]]
    put('sus',B.pad(rng,[n for n in ns],d+.5,fc=1100,a=min(.5,d*.3),r=.6),t,.15*g)
    for j,n in enumerate(ns[1:]):put('vox',B.choir(rng,n,d+.45,k=3,a=min(.35,d*.25),r=.55,v0=vow[0],v1=vow[1]),t,.085*g)
    if air:put('sus',B.air(rng,[ns[1]+12,ns[2]+12],d+.4,a=.4,r=.6),t,.05*g)
def bass(c,t,d,g=1.):put('bass',B.pluck(R-12+CH[c][0]+(12 if CH[c][0]<-8 else 0),d,900,180,.10,max(.25,d*.6)),t,.42*g)
TH=[4,7,12,11,7,9];
def lead(steps,t0,d,g=1.,hi=12,voxy=True):                           # the motif: bowed glass doubled by a high voice and a steel pan attack
    for j,q in enumerate(steps):
        t=t0+j*d;m=R+12+hi+q;put('lead',B.glass(rng,m,d*1.15+.25,a=.07,r=.4),t,.115*g);put('lead',steel(m,1.1),t,.13*g,-.15)
        if voxy:put('vox',B.choir(rng,m,d*1.1+.2,k=4,a=.09,r=.35,v0='oh',v1='ah'),t,.13*g)
# ---- landings: the parts play an ostinato. Pitch comes from the written pattern, place in the stereo field from where the part lands
PAT=dict(BATT=[0,7,12,7,14,7,12,4],EPS05=[0,7,14,16,12,7,18,14,0,7,14,19,12,16,18,14],OBC2=[0,12,7,12,3+0*1,12,10,7,0,12,7,14,12,7,5,7],CONN=[0,7,12,4,7,16,0,9,12,5,9,16],DANT=[0,7,12,16,12,7],ALL=[0,7,12,14,7,16,12,7])[NM]
if NM=='OBC2':PAT=[-3,9,4,9,0,9,7,4,-3,9,4,11,9,4,2,4]                 # before the processor lands it circles the relative minor
slots={}
for t,x,y,v,h in J['events']:slots.setdefault((round(t*1000),0 if h==2 else 1),[]).append((x,y,v,h))
step=bt/J['grid'];first=min(k[0] for k in slots)/1000
for (ms,_),q in sorted(slots.items()):
    t=ms/1000;i=round(t/step);px=float(np.clip(np.mean([a[0] for a in q])/5,-.85,.85));big=any(a[3]==1 for a in q);fin=any(a[3]==2 for a in q);r=(t%(4*bar if NM!='ALL' else 4.))
    loc=(t%4.)/1.75 if NM=='ALL' else (t-first)/max(.1,go-first);g=.55+.45*min(1,loc)
    if fin:continue
    m=R+12+PAT[i%len(PAT)];ac=1.0 if i%J['grid']==0 else .62
    if NM in('BATT','ALL'):put('mal',B.wood(rng,m,.6,.7,1.3),t,.30*g*ac,px)
    if NM in('EPS05',) or (NM=='ALL' and 4<=t<8):put('mal',steel(m+12,.7),t,.20*g*ac,px)
    if NM=='OBC2' or (NM=='ALL' and 8<=t<12):put('mal',block(84+PAT[i%len(PAT)]%12),t,.20*g*ac,px);put('mal',B.pluck(m,.30,2600,300,.05,.12),t,.17*g*ac,-px*.6)
    if NM=='CONN' or (NM=='ALL' and 12<=t<16):put('mal',B.wood(rng,m+12,.4,1.,.8),t,.26*g*ac,px);put('drum',shake(.08),t,.10*g*ac,.3)
    if NM=='DANT' or (NM=='ALL' and 16<=t<20):put('mal',bowl(m+12,1.6),t,.20*g*ac,px)
    for a in q[:5]:put('drum',B.grain(rng,rng.uniform(2600,5200),.0016,.5),t+rng.uniform(0,.012),.05,float(np.clip(a[0]/5,-.9,.9)))
    if big:put('drum',B.thump(92,60,.35,.09,1.4),t,.34,px*.5);put('mal',B.wood(rng,R+PAT[i%len(PAT)]%12,.8,.4,2.),t,.22,px*.5)
def groove(t0,t1,kick,clapp,shk,n,g=1.):
    s=bar/n;i=0
    while t0+i*s<t1-1e-6:
        t=t0+i*s;k=i%n
        if kick[k%len(kick)]=='x':put('drum',B.thump(78,46,.4,.13,1.7),t,.34*g);put('drum',B.grain(rng,1900,.004,.4),t,.12*g)
        if clapp[k%len(clapp)] in 'xo':put('drum',B.clap(rng,.24,1150+rng.uniform(-60,60)),t,(.50 if clapp[k%len(clapp)]=='x' else .24)*g,rng.uniform(-.3,.3))
        if shk[k%len(shk)] in 'xo':put('drum',shake(),t,(.19 if shk[k%len(shk)]=='x' else .10)*g,.35)
        i+=1
def ost(t0,t1,cs,cd,inst,g,div,pat,oct=12):
    i=0
    while t0+i*div<t1-1e-6:
        t=t0+i*div;c=CH[cs[min(len(cs)-1,int((t-t0+1e-6)/cd))]];q=pat[i%len(pat)]
        if q is not None:put('mal',inst(R+oct+c[q%4]+12*(q//4)),t,g*(1 if i%4==0 else .7),.5*np.sin(i*.9))
        i+=1
def riser(t0,t1,g=.2):
    n=int((t1-t0)*SR);u=np.linspace(0,1,n);x=B.filt(rng.standard_normal((n,2)),'band',[500,3800],1)*(u**2.6)[:,None];put('sus',x*B.env_ar(n,.01,.012)[:,None],t0,g)
def hit(t,g=1.):put('drum',boom(),t,.50*g);put('drum',B.clap(rng,.3,900),t,.26*g);put('drum',B.metal(rng,float(mt(R)),1.6,.6),t,.16*g);put('mal',bowl(R+24,2.2,.2),t,.14*g);put('mal',steel(R+36,1.4),t,.07*g)
if NM=='BATT':                                                        # weight: half-time, low bass, the current feels heavy
    put('sus',B.pad(rng,[R-3,R+4,R+9],go+.2,fc=520,a=1.2,r=.3),0,.24);put('sus',B.glass(rng,R+28,2.4,a=1.0,r=1.1),.2,.05);chord('sus',bar,bar,.55,('oo','oh'));riser(go-bar*.75,go);hit(go,1.1)
    cs=['I','vi','IV'];[(chord(c,go+i*bar,bar),[bass(c,go+i*bar+k*bt/2,bt/2,1.1 if k%4==0 else .7) for k in range(8)]) for i,c in enumerate(cs)];lead(TH,go,2*bt);groove(go,END-.5*bt,'x.....x.x.......','........x......o','x.o.x.o.x.o.x.oo',16);ost(go,END-.5*bt,cs,bar,lambda m:B.wood(rng,m,.5,.7,1.2),.15,bt/4,[0,None,2,1,None,3,2,None])
if NM=='EPS05':                                                       # sunrise: bright pans, everything opens upward
    put('sus',B.pad(rng,[R,R+7,R+14],go+.2,fc=700,a=1.6,r=.3),0,.20);put('sus',B.glass(rng,R+31,go,a=2.2,r=.6),.1,.06);chord('IV',2*bar,bar,.55,('oo','oh'));riser(go-bar,go,.16);hit(go,.8)
    cs=['I','vi','IV'];[(chord(c,go+i*bar,bar,.95+.15*i),[bass(c,go+i*bar+k*bt,bt,1.) for k in(0,1.5,2,3)]) for i,c in enumerate(cs)];lead(TH,go,2*bt,1.05);groove(go,END-.5*bt,'x.....x...x.....','....x.......x..o','x.xoxxxox.xoxxxo',16,.85);ost(go,END-.5*bt,cs,bar,lambda m:steel(m,.6),.12,bt/4,[0,2,3,1,4,3,2,3,1,2,5,3,4,2,3,1],24)
if NM=='OBC2':                                                        # the mind wakes: ticking blocks, then everything at once
    put('sus',B.pad(rng,[R-3,R+4,R+7],go+.1,fc=600,a=1.4,r=.25),0,.18)
    for k in range(int(go/bt)):put('drum',block(91 if k%4 else 96),k*bt,.10,.4 if k%2 else -.4)
    chord('sus',go-bar,bar-.12,.6,('oo','oh'));riser(go-bar,go-.06,.2);hit(go,1.25)
    cs=['I','vi','IV'];[(chord(c,go+i*bar,bar),[bass(c,go+i*bar+k*bt/2,bt/2,1. if k in(0,3,6) else .55) for k in range(8)]) for i,c in enumerate(cs)];lead(TH,go,2*bt);groove(go,END-.5*bt,'x..x..x...x..x..','....x.o.....x.oo','xoxoxoxoxoxoxoxo',16);ost(go,END-.5*bt,cs,bar,lambda m:B.pluck(m,.28,3200,400,.05,.11),.17,bt/4,[0,3,1,4,2,5,3,1,0,3,2,4,1,5,3,2],12)
if NM=='CONN':                                                        # playful hands in threes; the trip stops everyone, then they come back louder
    put('sus',B.pad(rng,[R,R+7,R+12],go+.1,fc=620,a=1.2,r=.25),0,.17);[put('drum',B.clap(rng,.2,1300),k*bt+bt*2/3,.10,(-1)**k*.5) for k in range(4,int(go/bt))];chord('ii',go-bar,bar-.1,.5,('oo','oh'));riser(go-bar*.75,go,.14);hit(go,.9)
    tr=4*bar;bk=tr+2*bt;chord('I',go,bar);bass('I',go,bt);[bass('I',go+k*bt,bt/1.5,.8) for k in(1,2,3)];lead(TH[:2],go,2*bt);groove(go,tr,'x...x.x...x.','..xo.x..xo.x','xoxxoxxoxxox',12)
    ost(go,tr,['I'],bar,lambda m:B.wood(rng,m,.4,.9,.9),.20,bt/3,[0,2,1,3,2,4,1,3,5,2,4,1],24)
    n=int(.5*SR);t=np.arange(n)/SR;put('drum',B.thump(150,30,.5,.16,2.2),tr,.7);put('drum',block(70),tr,.4);put('bass',np.sin(2*np.pi*np.cumsum(180*np.exp(-t/.14)+28)/SR)*np.exp(-t/.2)*B.env_ar(n,.003,.1),tr,.34)
    put('mal',bowl(R+31,1.4,.8),tr+bt,.16,-.4);put('mal',bowl(R+36,1.2,.8),tr+bt*5/3,.12,.4);riser(tr+bt,bk,.16);hit(bk,1.2)
    chord('vi',bk,2*bt,1.1);chord('IV',bk+2*bt,4*bt,1.15);[bass('vi',bk+k*bt,bt/1.5) for k in(0,1)];[bass('IV',bk+k*bt,bt/1.5) for k in(2,3,4,5)];lead(TH[2:],bk,1.5*bt,1.1);groove(bk,END-.4*bt,'x...x.x...x.','..xx.x..xx.x','xxxxxxxxxxxx',12,1.1);ost(bk,END-.4*bt,['vi','IV','IV'],2*bt,lambda m:B.wood(rng,m,.4,.9,.9),.22,bt/3,[0,2,1,3,2,4,1,3,5,2,4,1],24)
if NM=='DANT':                                                        # majesty: voices and bowls, a ring for every radio ring
    put('sus',B.pad(rng,[R-7,R,R+7],go+.2,fc=560,a=1.6,r=.3),0,.22);chord('IV',bar*.5,bar*.75,.6,('oo','oh'));chord('sus',bar*1.25,bar*.75,.8,('oo','ah'));riser(go-bar*.6,go,.16);hit(go,1.15)
    for i,(c,d) in enumerate((('I',2),('vi',2),('IV',2),('I',2))):chord(c,go+2*i*bt,2*bt,1.25,('oh','ah'));bass(c,go+2*i*bt,2*bt,1.1)
    lead([4,7,12,11,7,9,12,16],go,bt,1.15);groove(go,END-.5*bt,'x.....x.....','......x....o','x.xx.xx.xx.x',12,.7);ost(go,END-.5*bt,['I','vi','IV','I'],2*bt,lambda m:bowl(m,.9,.2),.085,bt/3,[0,1,2,3,4,3],24)
    for i in range(5):
        t=go+(.5+i)*4*bt/1.5
        if t<END-.8:put('lead',B.packet(rng,float(mt(R+36)),float(mt(R+43)),9,.024,.05),t,.045,0);put('mal',bowl(R+36,1.8,.1),t,.10)
if NM=='ALL':                                                         # each board adds a player; the last chord has all of them
    put('sus',B.pad(rng,[R-7,R,R+7],2.2,fc=560,a=1.0,r=.3),0,.20)
    cs=['I','vi','IV','ii','V'];mel=[[4,7],[12,11],[7,9],[12,14],[11,14]]
    for k,c in enumerate(cs):
        t=k*4.;riser(t+1.2,t+2.,.13);hit(t+2,.7+.07*k);chord(c,t+2,2.0,.75+.07*k);chord(c,t+4,2.0,.42,('oo','oo'),air=False) if k<4 else chord('V',22-2,.02+0.0+.4,.3);lead(mel[k],t+2,1.,.85+.05*k)
        for q in range(4):bass(c,t+2+q*bt,bt,.95);(k<4) and bass(c,t+4+q*bt,bt,.6)
        groove(t+2,t+4,'x...x...x...x...','....x.......x...' if k else '................','x.o.x.o.x.o.x.o.' if k>1 else '................',16,.8+.05*k)
        if k:groove(t,t+2,'x.......x.......','................','o.o.o.o.o.o.o.o.',16,.6)
    f=20.;riser(f-.0,f+1.,.12);hit(f+0.,.9);hit(f+2,1.15);chord('I',f,2.,1.2);chord('IV',f+2,1.,1.15);chord('I',f+3,1.,1.2);lead([16,14,12,7,9,12],f,.5+1/6,1.15);[bass(c,f+q*bt,bt) for q,c in enumerate(['I']*4+['IV']*2+['I']*2)];groove(f,END-.25,'x...x...x...x...','....x.......x..o','xoxoxoxoxoxoxoxo',16,1.05)
    ost(f,END-.25,['I','I','IV','I'],1.,lambda m:steel(m,.6),.10,.125,[0,2,3,1,4,3,2,3],24);ost(f,END-.25,['I','I','IV','I'],1.,lambda m:B.wood(rng,m,.4,.8),.14,.125,[0,None,2,1,None,3,2,None],12)
# ---- mix: bus levels, one room, a gentle duck under the kick, loud enough for a phone
ir=B.make_room(.85,seed=11);G=dict(drum=1.0,mal=1.75,bass=.72,sus=1.6,vox=1.85,lead=1.0);mix=np.zeros((B.N,2));wet=np.zeros((B.N,2),np.float32)
lo=np.abs(dry['drum']).max(1);env=B.filt(lo.astype(float),'low',9,1);duck=1-.35*np.clip(env/(env.max()+1e-9),0,1)
for k,x in dry.items():
    if k=='bass':x=(.6*x+.42*np.tanh(3.2*x)).astype(np.float32)              # harmonics, so the bass line is heard without a subwoofer
    if k in('mal','lead','vox'):x=B.filt(x.astype(float),'high',150).astype(np.float32)
    if k=='sus':x=B.filt(x.astype(float),'high',90).astype(np.float32)
    y=x*(duck[:,None] if k in('sus','vox','bass') else 1);mix+=G[k]*y;wet+=(SEND[k]*G[k]*y).astype(np.float32)
wt=B.reverb(wet,ir)
if NM=='CONN':w=B.ramp([(0,1),(4*bar,1),(4*bar+.25,.12),(4*bar+2*bt-.02,.12),(4*bar+2*bt,1),(END,1)]);wt=wt*w[:,None]
mix+=wt;mix=B.filt(mix,'high',28);mix+=1.5*B.filt(mix,'high',2200,2)-.35*B.filt(mix,'high',7000)              # presence, so it carries on a phone speaker
u=np.arange(B.N)/SR;mix*=(np.clip(u/.012,0,1)*(1-np.clip((u-(END-.42))/.40,0,1)**1.6))[:,None]
_lg=B.limiter_gain;B.limiter_gain=lambda x,c=-2.7:_lg(x,c);y,_=B.master(mix,-14.0);B.wav24(sys.argv[2],y)
sp=np.abs(np.fft.rfft(y.mean(1)))**2;fr=np.fft.rfftfreq(len(y),1/SR);tot=sp.sum();print(NM,'bands %',{f'{a}-{b}':round(100*sp[(fr>=a)&(fr<b)].sum()/tot,1) for a,b in((20,120),(120,400),(400,1500),(1500,5000),(5000,16000))},'clip',float(np.abs(y).max()))
for k,x in dry.items():print('  ',k,'rms dB',round(20*np.log10(np.sqrt((x**2).mean())*G[k]+1e-9),1),end='')
print()
