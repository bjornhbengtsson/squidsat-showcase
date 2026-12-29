"""Original music for the second set of shorts, in the dark style of the build score (D minor, low brass, choir, big skin drums, plucked wires).
    AUDIO=../audio python3 more_music.py letgo|xray|four|power|unbuild OUT.wav"""
import sys,os,json,tempfile
WHO,OUT=sys.argv[1:3];HERE=os.path.dirname(os.path.abspath(__file__));LEN=dict(letgo=441,xray=480,four=576,power=512,unbuild=384)[WHO]/30;LOOP=WHO in('xray','unbuild');TAIL=3.2 if LOOP else 0
d_=tempfile.mkdtemp();json.dump(dict(name='build',end=LEN+TAIL,bpm=75 if WHO=='xray' else 112.5,go=0,grid=4,events=[]),open(d_+'/events.json','w'));sys.argv=['x',d_,OUT]
s=open(HERE+'/music.py').read();a=s.index('# ---- landings');b=s.index('def groove');c=s.index("if NM=='BATT':");__file__=HERE+'/music.py';exec(compile(s[:a]+s[b:c],'music.py','exec'))
rng=np.random.default_rng(sum(map(ord,WHO)));S=bt/4;TOT=LEN+TAIL
CH.update(i=(0,3,7,12),VI=(-4,0,3,7),iv=(-7,0,5,8),VII=(-2,2,5,10),v=(-5,2,7,10),III=(3,7,10,15),open=(-12,0,7,12))
def noise(d,lo,hi):return B.filt(rng.standard_normal((int(d*SR),2)),'band',[lo,hi],1)
def drum(t,g=1.,p=0):n=int(.22*SR);put('drum',B.thump(88,41,.9,.24,2.0),t,.62*g,p);put('drum',B.filt(rng.standard_normal(n),'band',[180,900],1)*np.exp(-np.arange(n)/SR/.035)*B.env_ar(n,.001,.05),t,.34*g,p)
def low(c,t,d,g=1.):
    for n in CH[c][:3]:put('sus',B.horn(rng,R+n,d,fc=620,a=.10,r=.5),t,.115*g)
    put('bass',B.horn(rng,R-12+CH[c][0]+(12 if CH[c][0]<-8 else 0),d,fc=420,a=.05,r=.3),t,.34*g)
def dark(c,t,d,g=1.,v=('oo','oh'),a=None):
    put('sus',B.pad(rng,[R+q for q in CH[c]],d+.5,fc=800,a=a or min(.5,d*.3),r=.6),t,.17*g)
    for n in CH[c]:put('vox',B.choir(rng,R+12+n,d+.4,k=3,a=a or min(.35,d*.25),r=.55,v0=v[0],v1=v[1]),t,.080*g)
def wire(m,t,g=.2,br=.4,p=None):put('mal',B.pluck(m,.34,1500+2600*br,300,.05,.14),t,g,.6*float(np.sin(t*4.1)) if p is None else p)
def horn(q,t,d,g=1.):put('lead',B.horn(rng,R+q,d,fc=1300,a=.05,r=.35),t,.30*g);put('lead',B.horn(rng,R+12+q,d,fc=1500,a=.07,r=.35),t,.13*g);put('vox',B.choir(rng,R+12+q,d+.1,k=4,a=.09,r=.35,v0='oh',v1='ah'),t,.15*g)
def slam(t,g=1.):put('drum',boom(),t,1.0*g);drum(t,1.25*g);put('drum',B.metal(rng,float(mt(R-12)),3.0,1.2),t,.42*g)
def strings(c,t,g=.2,k=0,br=.5):put('lead',spic(R+CH[c][(0,0,2,0,1,0,2,0)[k%8]],.26,1500+900*br),t,g*(1. if k%4==0 else .6))
def swell(t0,t1,m,g=.1,rev=True):                                         # a struck bar heard backwards
    n=int((t1-t0)*SR);x=B.metal(rng,float(mt(m)),t1-t0,(t1-t0)*.45)[:n][::-1].copy();x*=B.env_ar(len(x),.02,.012);put('drum',x,t0,g)
GAP=[]                                                                       # (from, to): the breath before a hit
if WHO=='letgo':
    # deep space: a very low drone that leans and beats, slow resonances sweeping through noise, far-off tones, a trace of radio static
    n=int(13.2*SR);t_=np.arange(n)/SR;ev=B.env_ar(n,1.0,2.2);L_=[]
    for ch in(0,1):
        x=sum(g_*np.sin(2*np.pi*np.cumsum(f_*(1+.006*np.sin(2*np.pi*r_*t_+ch*1.3+j)))/SR+j*1.7+ch*.6)*(.65+.35*np.sin(2*np.pi*(.07+.03*j)*t_+j+ch)) for j,(f_,g_,r_) in enumerate(((36.7,1.,.05),(55.,.75,.08),(73.8,.55,.06),(110.4,.34,.11),(146.4,.20,.09),(220.9,.10,.13))));L_.append(np.tanh(1.5*x)*ev)
    put('sus',np.stack(L_,1),0,.13)
    for lo,hi,rt,ph0,g_ in((120,420,.09,0.,.34),(420,1100,.13,2.1,.13),(1500,3200,.07,4.,.034)):                     # solar wind: bands of noise that swell and pass
        x=noise(13.2,lo,hi);w=np.stack([(.5+.5*np.sin(2*np.pi*rt*t_+ph0+c_*1.9))**2 for c_ in(0,1)],1);put('sus',x[:n]*w[:len(x)]*ev[:len(x),None],0,g_)
    for t,m,d,p,g_ in((.5,19,2.6,-.7,.075),(4.7,26,3.0,.7,.070),(7.6,15,3.0,-.6,.080),(10.0,22,2.4,.5,.070)):              # distant calls, sliding slowly down
        k_=int(d*SR);u=np.arange(k_)/k_;f_=float(mt(R+m))*2**((-2.2*u**1.5+.25*np.sin(2*np.pi*3.1*u*d))/12);x=np.sin(2*np.pi*np.cumsum(f_)/SR)+.3*np.sin(2*np.pi*np.cumsum(f_*2.01)/SR);put('lead',x*np.sin(np.pi*u)**1.6,t,g_*2.1,p)
    for _ in range(46):put('drum',B.grain(rng,rng.uniform(1800,4800),.0014,.3),float(rng.uniform(.3,12.)),float(rng.uniform(.04,.12)),float(rng.uniform(-.9,.9)))
    # the deployment, as it would come through the hull: latch, spring, slide along the rails, a knock as it clears, and the pod still ringing
    P_=-.38;soft=lambda x,f_:B.filt(x,'low',f_)
    put('drum',soft(B.thump(120,64,.30,.08,1.5),700),2.36,.62,P_);put('drum',B.metal(rng,float(mt(R-7)),.9,.16),2.37,.42,P_);put('drum',B.grain(rng,900,.006,.4),2.36,.42,P_)
    k_=int(.46*SR);u=np.arange(k_)/SR;put('drum',np.sin(2*np.pi*(96*u+210*u**2)+1.8*np.sin(2*np.pi*31*u))*np.exp(-u/.16)*B.env_ar(k_,.004,.1),2.42,.42,P_)                          # the spring letting go
    k_=int(.84*SR);u=np.arange(k_)/k_;x=B.filt(rng.standard_normal(k_),'band',[260,1500],1)*(.75+.25*np.sin(2*np.pi*46*u*.84))*np.sin(np.pi*u**.8)**1.2;put('drum',x,2.46,.62,P_+.05)            # rails
    for i in range(5):put('drum',B.grain(rng,700+140*i,.005,.45),2.56+.125*i+.01*float(rng.random()),.34-.03*i,P_+.05*i)                                                               # guide rollers ticking past
    put('drum',soft(B.thump(150,82,.22,.06,1.3),900),3.22,.62,P_+.1);put('drum',B.metal(rng,float(mt(R+5)),2.4,.75),3.22,.17,P_);put('drum',B.metal(rng,float(mt(R-12)),3.0,1.1),3.24,.20,P_)
    for i in range(13):                                                      # it turns slowly as it leaves: a soft breath each turn, fainter and drifting right
        t=3.75+i*.62;k_=int(.6*SR);u=np.arange(k_)/k_;put('sus',B.pan2(B.filt(rng.standard_normal(k_),'band',[300,900],1)*np.sin(np.pi*u)**2,-.3+.07*i),t,.15*(1-i/14))
    dark('VI',3.9,2.4,.40,('oo','oo'),a=1.1);dark('i',6.2,2.8,.52,('oo','oh'),a=.9);dark('iv',8.8,2.4,.62,('oh','oh'),a=.7);low('i',6.4,2.2,.22);low('iv',8.9,2.0,.32)
    for q,t,d,g in((7,4.6,1.7,.34),(12,6.4,1.9,.48),(14,8.4,.9,.52),(15,9.3,2.0,.62)):horn(q,t,d,g*.55)
    for k in range(16):t=4.3+k*.42;wire(R+24+CH['VI' if t<6.2 else 'i' if t<8.8 else 'iv'][(0,1,2,3,2,1)[k%6]],t,.045+.03*min(1,k/12),.3)
    put('drum',boom(),12.4,.34);put('sus',B.pad(rng,[R-12,R,R+7],1.4,fc=520,a=.15,r=.8),12.4,.24);put('mal',bowl(R+19,2.,.1),12.45,.10);TG=-18.5
if WHO=='xray':                                                              # bar 3.2 s, beat .8 s
    dark('open',0,2.6,.55,('oo','oo'));low('i',0,2.2,.45);put('drum',boom(),0,.42)
    for t0,t1,up_ in((2.4,4.8,-1),(11.2,12.8,1)):                          # the scan: a sheet of glass tones sweeping with the line
        n=int((t1-t0)*SR);u=np.arange(n)/n;m=(R+36-24*u) if up_<0 else (R+12+24*u);ph=2*np.pi*np.cumsum(440*2**((m-69)/12))/SR;x=sum(np.sin(ph*k_+j)/k_ for j,k_ in enumerate((1,1.5,2.01,3.02)));put('lead',x*B.env_ar(n,.25,.25)*(1+.35*np.sin(2*np.pi*11*u*(t1-t0))),t0,.085);put('sus',noise(t1-t0,1400,4200)*B.env_ar(n,.4,.3)[:,None],t0,.045);drum(t0,.55)
    slam(4.8,.55);dark('VI',4.8,3.2,.75);low('VI',4.8,2.9,.6)
    for i,t in enumerate((5.15,5.95,6.75)):drum(t,.45+.1*i,(-.3,0,.3)[i]);put('mal',bowl(R+24+(3,7,12)[i],2.2,.15),t,.20);put('lead',B.glass(rng,R+24+(3,7,12)[i],1.6,a=.05,r=.8),t,.10)
    for k in range(int(6.2/.2)):t=4.8+k*.2;c='VI' if t<8 else 'iv';q=(0,1,2,3,1,2,3,2)[k%8];wire(R+12+CH[c][q]+12*(k%16>7),t,.20*(1. if k%4==0 else .7)*(.6+.4*min(1,k/10)),.5)
    dark('iv',8.0,3.0,.95,('oh','ah'));low('iv',8.0,2.8,.8);drum(8.0,.8);drum(9.6,.6);drum(10.4,.5,.2);dark('VII',11.0,1.55,.85,('oh','ah'));low('VII',11.2,1.3,.8);riser(11.2,12.62,.16);GAP=[(12.60,12.79)]
    slam(12.8,1.05);dark('i',12.8,3.0,1.25,('oh','ah'));low('i',12.8,2.9,1.2);[horn(q,12.8+t,d,1.) for q,t,d in((7,0,.8),(12,.8,1.2),(14,2.0,.4),(12,2.4,.9))];drum(14.4,.6);TG=-14.5
if WHO=='four':                                                              # eight bars, two for each experiment, and one to close
    CS=['i','VI','iv','v','i','III','VI','VII','i']
    for i in range(8):
        dark(CS[i],i*bar,bar,.50+.07*i,('oo','oh') if i<4 else ('oh','ah'));low(CS[i],i*bar,bar*.95,.40+.09*i)
        if i%2==0:drum(i*bar,.75+.04*i)
        drum(i*bar+2.5*bt,.35+.04*i,.2)
    for k in range(int(8*bar/S-1)):
        t=k*S;i=int(t/bar+1e-6);mute=.35 if 2*bar<=t<3*bar else 1.;q=(0,1,2,3,1,2,3,2)[k%8];wire(R+12+CH[CS[i]][q]+12*(k%8>4),t,(.17+.012*i)*mute*(1. if k%4==0 else .7),.25+.07*i)
        if t>=4*bar:strings(CS[i],t,.15+.02*(i-4),k,.3+.1*(i-4))
    for k in range(9):put('mal',bowl(R+24+(0,3,7,12,15,19,24,27,31)[k],1.2,.1),bar+k*S*.8,.07+.006*k,-.5+k/8)          # the beam crosses, then answers
    slam(3*bar,.95);n=int(.5*SR);put('drum',B.filt(rng.standard_normal(n),'band',[700,5200],1)*np.exp(-np.arange(n)/SR/.05),3*bar,.42);[put('drum',B.grain(rng,rng.uniform(1800,4200),.003,.4),3*bar+.08+float(rng.exponential(.35)),.13*float(rng.uniform(.4,1)),float(rng.uniform(-.7,.7))) for _ in range(26)]   # the strike, and the crystal settling
    for k in range(4):put('vox',B.choir(rng,R+12+(0,7)[k%2]+CH[CS[4+k//2]][0]%12,bt*2.1,k=4,a=.3,r=.5,v0='oo',v1='ah'),4*bar+k*2*bt,.17);put('sus',B.pan2(B.pad(rng,[R+(0,7)[k%2]],bt*2.1,fc=900,a=.3,r=.5).mean(1),(-.8,.8)[k%2]),4*bar+k*2*bt,.22)   # the field swaps ends
    put('drum',B.metal(rng,float(mt(R+19)),.8,.12),7*bar,.34);put('drum',B.grain(rng,3600,.004,.5),7*bar,.36)                   # a particle; the pattern does not falter
    for t,g in((7.25,.5),(7.5,.6),(7.625,.7),(7.75,.85)):drum(t*bar,g)
    riser(7*bar,8*bar-.2,.17);GAP=[(8*bar-.17,8*bar-.01)];slam(8*bar,1.1);dark('i',8*bar,2.,1.3,('oh','ah'));low('i',8*bar,1.9,1.3);horn(7,8*bar,.7);horn(12,8*bar+.8,1.2);TG=-14.
if WHO=='power':                                                             # the plucked line is the light itself; each board it reaches adds a layer
    LT=[2,3,4,5];CS=['open','open','i','VI','iv','VII','i','VI'];put('sus',B.pad(rng,[R-12,R-5,R],4.6,fc=430,a=.9,r=.7),0,.26);put('sus',B.air(rng,[R+19,R+24],4.,a=1.2,r=1.),.1,.06)
    for k in range(int(.55/S+.999),int(6*bar/S-1)):
        t=k*S;i=int(t/bar+1e-6);u=min(1,(t-.5)/12);c=CH['i' if i<2 else CS[i]];q=(0,1,2,3,1,2,3,2)[k%8];wire(R+12+c[q]+12*int(u*2.2+(k%8>4)*.5),t,(.20+.15*u)*(1. if k%4==0 else .7),u)
        if i>=3:strings(CS[i],t,.13+.05*(i-3),k,u)
    for j,i in enumerate(LT):
        t=i*bar;drum(t,.75+.12*j);put('drum',boom(),t,.30+.08*j);put('mal',bowl(R+24+(0,3,7,12)[j],2.2,.15),t,.18);dark(CS[i],t,bar*(1 if i<5 else .86),.6+.17*j,('oo','oh') if j<2 else ('oh','ah'));low(CS[i],t,bar*(.95 if i<5 else .84),.45+.2*j)
        if j>=1:drum(t+2.5*bt,.4+.08*j,.2)
        if j==3:[drum(t+x*bt,g) for x,g in((1.5,.5),(2.,.55),(2.5,.7),(3.,.8),(3.25,.95))]
    riser(5*bar+.3,6*bar-.26,.19);GAP=[(6*bar-.24,6*bar-.01)];slam(6*bar,1.15);dark('i',6*bar,bar,1.35,('oh','ah'));low('i',6*bar,bar,1.35);dark('VI',7*bar,1.9,1.15,('ah','oh'));low('VI',7*bar,1.7,1.1)
    for i in range(4):t=6*bar+i*bar/2;put('mal',bowl(R+36,2.2,.1),t,.10);put('lead',B.packet(rng,float(mt(R+24)),float(mt(R+31)),9,.030,.05),t,.040,(-.3,.3)[i%2])                    # every ring is a call
    for q,t,dd in((7,0,1.5),(12,1.5,1.5),(14,3,1),(15,4,3.2)):horn(q,6*bar+t*bt,dd*bt)
    for x,g in((2.5,.6),(3.5,.5),(4,1.),(6.5,.4)):drum(6*bar+x*bt,g)
    for k in range(26):c='i' if k<16 else 'VI';strings(c,6*bar+k*S,.22*(1-k/60),k,.9);wire(R+24+CH[c][(0,1,2,3,1,2,3,2)[k%8]],6*bar+k*S,.20*(1-k/45),1.)
    TG=-14.
if WHO=='unbuild':                                                           # six bars. It comes apart downward, floats, and slams shut on bar six
    hit_=5*bar;dark('i',0,bar,.75,('oh','oo'));low('i',0,bar*.8,.55)
    for t,m,g in((1.0,0,.5),(1.5,7,.42),(1.9,3,.5),(3.1,-5,.6),(3.9,0,.46),(4.4,-4,.5),(4.7,-12,.6)):put('drum',B.metal(rng,float(mt(R+m)),1.2,.3),t,.30*g*1.6,float(rng.uniform(-.5,.5)));put('drum',B.grain(rng,1300,.005,.4),t,.26*g,float(rng.uniform(-.5,.5)));drum(t,.55*g)
    for i,c in((1,'VI'),(2,'iv'),(3,'VI')):dark(c,i*bar,bar*1.1,.70-.1*(i-1),('oo','oh'));low(c,i*bar,bar,.50-.13*(i-1))
    for k in range(int(1.0/S+.999),int(7.9/S)):
        t=k*S;u=(t-1)/7;c=CH[('i','VI','iv','VI')[min(3,int(t/bar+1e-6))]];q=(3,2,1,0,2,1,0,1)[k%8];wire(R+12+c[q]+12*int(2.4*(1-u)+.1),t,.27*(1-.75*u)*(1. if k%4==0 else .7),1-u)      # the wires, running back down
    put('sus',B.glass(rng,R+31,2.6,a=.9,r=.9),7.0,.07);put('sus',B.glass(rng,R+26,2.4,a=.9,r=.9),7.6,.06);put('vox',B.choir(rng,R+19,2.4,k=3,a=.8,r=.8,v0='oo',v1='oo'),7.3,.10);[put('mal',bowl(R+24+q,2.,.25),t,.09,p) for q,t,p in((7,7.3,-.5),(3,8.0,.4),(0,8.6,-.2),(12,9.1,.5))]
    swell(8.7,hit_-.02,R-12,.5);swell(9.5,hit_-.02,R,.5);riser(8.9,hit_-.05,.26);[drum(t,g,p) for t,g,p in((9.87,.35,-.4),(10.13,.5,.4),(10.33,.65,-.2),(10.47,.8,.2),(10.57,.95,0))]
    slam(hit_,1.35);dark('i',hit_,bar,1.4,('oh','ah'));low('i',hit_,bar,1.4);[horn(q,hit_+t*bt,d*bt,1.05) for q,t,d in((12,0,1.5),(14,1.5,1),(15,2.5,1.4))]
    for k in range(16):strings('i',hit_+k*S,.24*(1-k/40),k,.9);wire(R+24+CH['i'][(0,1,2,3,1,2,3,2)[k%8]],hit_+k*S,.22*(1-k/50),1.)
    drum(hit_+2.5*bt,.6);TG=-14.
# ---- mix, as in film_music.py
ir=B.make_room(1.7 if WHO=='letgo' else 1.3,seed=11);G=dict(drum=1.,mal=1.75,bass=.72,sus=1.6,vox=1.85,lead=1.);mix=np.zeros((B.N,2));wet=np.zeros((B.N,2),np.float32);env=B.filt(np.abs(dry['drum']).max(1).astype(float),'low',9,1);duck=1-.35*np.clip(env/(env.max()+1e-9),0,1)
for k,x in dry.items():
    if k=='bass':x=.6*x+.42*np.tanh(3.2*x)
    if k in('mal','lead','vox'):x=B.filt(x.astype(float),'high',150)
    if k=='sus':x=B.filt(x.astype(float),'high',90 if WHO!='letgo' else 45)
    y=x*(duck[:,None] if k in('sus','vox','bass') else 1);mix+=G[k]*y;wet+=(1.25*SEND[k]*G[k]*y).astype(np.float32)
wg=np.ones((B.N,1))
for a,b in GAP:br=B.ramp([(0,1),(a-.08,1),(a,.04),(b,.04),(b+.009,1),(TOT,1)])[:,None];mix*=br;wet=(wet*br).astype(np.float32);wg*=B.ramp([(0,1),(a-.06,1),(a+.08,.35),(b,.30),(b+.01,1),(TOT,1)])[:,None]
mix+=B.reverb(wet,ir)*wg;mix=B.filt(mix,'high',28);mix-=.45*B.filt(mix,'low',95,1);mix+=.45*B.filt(mix,'band',[260,1800],1);mix+=.75*B.filt(mix,'high',2200,2)-.35*B.filt(mix,'high',7000)
n=int(round(LEN*SR));u=np.arange(n)/SR;o=mix[:n].copy()
if LOOP:tl=mix[n:];h=len(tl);o[:h]+=tl*np.clip((h-np.arange(h))/(.5*SR),0,1)[:,None]
else:o*=(np.clip(u/.05,0,1)*(1-np.clip((u-(LEN-.62))/.60,0,1)**1.4))[:,None]
_lg=B.limiter_gain;B.limiter_gain=lambda x,c=-2.7:_lg(x,c);B.N=n;y,_=B.master(o,TG);B.wav24(OUT,y);m=y.mean(1);ph_=B.filt(m,'high',300,2)
print(WHO,'len',n/SR,'loud/s',[int(round(20*np.log10(np.sqrt((m[int(k*SR):int((k+1)*SR)]**2).mean())+1e-9))) for k in range(int(LEN))]);print('  phone/s',[int(round(20*np.log10(np.sqrt((ph_[int(k*SR):int((k+1)*SR)]**2).mean())+1e-9))) for k in range(int(LEN))],'seam',round(float(np.abs(y[0]-y[-1]).max()),3))
