"""Original music for the two shorts cut from the film.   AUDIO=../audio python3 film_music.py build|hello OUT.wav
build: D minor, 8 bars at 112.5 bpm, the exact length of the video. The tail is folded back into the opening, so it loops without a seam.
hello: no beat. One packet out, one faint packet back, and a chord that opens when the answer arrives."""
import sys,os,json,tempfile
WHO,OUT=sys.argv[1:3];HERE=os.path.dirname(os.path.abspath(__file__));LEN=512/30 if WHO=='build' else 294/30;TAIL=3.2 if WHO=='build' else 0
d=tempfile.mkdtemp();json.dump(dict(name=WHO,end=LEN+TAIL,bpm=112.5,go=12.8,grid=4,events=[]),open(d+'/events.json','w'));sys.argv=['x',d,OUT]
s=open(HERE+'/music.py').read();a=s.index('# ---- landings');b=s.index('def groove');c=s.index("if NM=='BATT':")
__file__=HERE+'/music.py';exec(compile(s[:a]+s[b:c],'music.py','exec'))                    # the instruments of the board shorts
if WHO=='build':                                                       # D minor, half-time and heavy. The rising plucked line is the wires
    S=bt/4;f=lambda t:(t-50.1)/1.2-.5                                                      # film seconds -> this short
    CH.update(i=(0,3,7,12),VI=(-4,0,3,7),iv=(-7,0,5,8),VII=(-2,2,5,10),v=(-5,2,7,10),open=(-12,0,7,12))
    def drum(t,g=1.,p=0):put('drum',B.thump(88,41,.9,.24,2.0),t,.62*g,p);put('drum',B.filt(rng.standard_normal(int(.22*SR)),'band',[180,900],1)*np.exp(-np.arange(int(.22*SR))/SR/.035)*B.env_ar(int(.22*SR),.001,.05),t,.34*g,p)   # big skin drum
    def low(c,t,d,g=1.):                                                                      # low brass and strings, an octave under the choir
        for n in CH[c][:3]:put('sus',B.horn(rng,R+n,d,fc=620,a=.10,r=.5),t,.115*g)
        put('bass',B.horn(rng,R-12+CH[c][0]+(12 if CH[c][0]<-8 else 0),d,fc=420,a=.05,r=.3),t,.34*g)
    def dark(c,t,d,g=1.,v=('oo','oh')):
        put('sus',B.pad(rng,[R+q for q in CH[c]],d+.5,fc=800,a=min(.5,d*.3),r=.6),t,.17*g)
        for n in CH[c]:put('vox',B.choir(rng,R+12+n,d+.4,k=3,a=min(.35,d*.25),r=.55,v0=v[0],v1=v[1]),t,.080*g)
    # the boards close together over a dark swell, no knocks
    put('sus',B.pad(rng,[R-12,R-5,R],3.3,fc=430,a=.5,r=.7),0,.30);put('sus',B.glass(rng,R+19,2.9,a=1.4,r=.8),.1,.05);put('vox',B.choir(rng,R+7,2.6,k=4,a=1.3,r=.5,v0='oo',v1='oh'),.5,.10)
    n_=int(2.0*SR);w_=np.linspace(0,1,n_);put('sus',B.filt(rng.standard_normal((n_,2)),'band',[120,700],1)*(w_**2.2*np.clip((1-w_)/.06,0,1))[:,None],1.0,.13);put('drum',boom(),3.0,.30)
    # the wires climb: one line that never stops rising
    CS=['open','i','VI','iv','i','VII']
    for i in range(int(3.0/S+.999),int(12.45/S)):
        t=i*S;u=(t-3)/9.3;c=(CH['i'] if t<bar*2 else CH[CS[min(5,int(t/bar+1e-6))]]);k=i%8;q=(0,1,2,3,1,2,3,2)[k];m=R+12+c[q]+12*int(u*2.2+(k>4)*.5)
        put('mal',B.pluck(m,.34,1500+2600*u,300,.05,.14),t,(.21+.17*u)*(1. if k%4==0 else .7),.6*float(np.sin(i*.55)))
        if t>=3*bar:put('lead',spic(R+c[(0,0,2,0,1,0,2,0)[k]],.26,1500+900*u),t,(.15+.13*u)*(1. if k%4==0 else .6))        # strings dig in underneath
    for i,(c,v) in enumerate((('i',.45),('VI',.65),('iv',.85),('i',1.),('VII',1.15))):
        t=(i+1)*bar;dark(c,t,bar if i<4 else bar*.82,v,('oo','oh') if i<3 else ('oh','ah'))
        if i>=1:low(c,t,bar*(.96 if i<4 else .80),.55+.15*i)
        if i>=2:drum(t,.75);drum(t+2.5*bt,.5,.2)
        if i==3:drum(t+3.5*bt,.5,-.2)
    # everything that seats is played where it lands
    J2=json.load(open(HERE+'/../audio/work/locked_events.json'))['structure'];n=dict(plates=0,hinge=0,panels=0,dpanels=0)
    for q in J2:
        t=f(q['t']);k=q['kind']
        if k in n:i=n[k];n[k]+=1
        if k=='base':put('drum',B.metal(rng,float(mt(R-12)),1.5,.5),t,.40);drum(t,.55)
        if k=='rails':put('drum',boom(),t,.60);put('drum',B.metal(rng,float(mt(R-5)),2.2,.8),t,.50);drum(t,.9)
        if k=='payload':drum(t,.65);put('drum',B.metal(rng,float(mt(R)),1.,.3),t,.20)
        if k=='plates':put('drum',B.metal(rng,float(mt(R+12)),.35,.07),t,.17,-.5+i/6);put('drum',B.grain(rng,1500,.004,.3),t,.14,-.5+i/6)
        if k=='hinge':put('drum',B.grain(rng,1300+150*i,.006,.4),t,.34,(-.6,.6,-.3,.3)[i]);put('drum',B.metal(rng,float(mt(R+12)),.4,.08),t,.14)
        if k=='panels':drum(t,.45,(-.6,.6,-.3,.3)[i]);put('drum',B.metal(rng,float(mt(R)),.8,.2),t,.16)
        if k=='dpanels':drum(t,.65+.17*i,(-.5,.5,-.2,.2)[i])                                    # four locks, each harder: the drum fill
    riser(go-bar*.9,go-.30,.20)
    # a breath of nothing, then the finished satellite
    put('drum',boom(),go,1.05);drum(go,1.3);put('drum',B.metal(rng,float(mt(R-12)),3.0,1.2),go,.42)
    dark('i',go,bar,1.35,('oh','ah'));dark('VI',go+bar,bar*.97,1.2,('ah','oh'));low('i',go,bar,1.35);low('VI',go+bar,bar*.95,1.15)
    for t,g in((2.5,.6),(3.5,.5),(4,1.),(6.5,.45)):drum(go+t*bt,g,.15 if g<.9 else 0)
    put('drum',boom(),go+bar,.55)
    for q,t,dd in((7,0,1.5),(12,1.5,1.5),(14,3,1),(15,4,2.4),(14,6.4,1.6)):                 # one broad horn line with voices on top
        t=go+t*bt;put('lead',B.horn(rng,R+q,dd*bt,fc=1300,a=.05,r=.35),t,.30);put('lead',B.horn(rng,R+12+q,dd*bt,fc=1500,a=.07,r=.35),t,.13);put('vox',B.choir(rng,R+12+q,dd*bt+.1,k=4,a=.09,r=.35,v0='oh',v1='ah'),t,.15)
    for i in range(24):
        c=CH['i' if i<16 else 'VI'];k=i%8;put('lead',spic(R+c[(0,0,2,0,1,0,2,0)[k]],.26,2200),go+i*S,.24*(1. if k%4==0 else .6)*(1-i/60))
        put('mal',B.pluck(R+24+c[(0,1,2,3,1,2,3,2)[k]],.34,3800,300,.05,.14),go+i*S,.22*(1-i/40),.6*float(np.sin(i*.55)))   # the wires, still running inside it
    TG=-14.
else:
    dn,at,up,ho=93/30,150/30,183/30,240/30
    put('sus',B.pad(rng,[R-7,R,R+7],4.6,fc=520,a=1.4,r=1.2),0,.19);put('sus',B.air(rng,[R+24,R+31],9.,a=1.5,r=1.),.2,.05);put('sus',B.glass(rng,R+31,3.0,a=1.4,r=1.2),.4,.05);put('vox',B.choir(rng,R+19,3.,k=3,a=1.2,r=1.,v0='oo',v1='oo'),1.,.07)
    pk=lambda t,lo,hi,g,p:(put('lead',B.packet(rng,float(mt(lo)),float(mt(hi)),11,.034,.06),t,g,p),put('mal',bowl(lo,1.6,.1),t,g*1.6,p))
    pk(dn,R+24,R+31,.085,.25)
    for i,q in enumerate((31,28,26,24,19,16)):t=dn+.45+i*(at-dn-.45)/6;put('mal',bowl(R+q,1.3,.15),t,.105-.005*i,.3-.12*i)          # it falls toward the Earth
    put('mal',bowl(R+12,2.6,.3),at,.17,-.3);put('drum',boom(),at,.10);put('sus',B.pad(rng,[R-3,R+4,R+7,R+12],1.3,fc=620,a=.3,r=.8),at,.11);put('vox',B.choir(rng,R+16,1.2,k=3,a=.4,r=.7,v0='oo',v1='oh'),at+.1,.05)
    pk(up,R+31,R+36,.062,-.3)
    for i,q in enumerate((19,24,26,28,31)):t=up+.5+i*(ho-up-.5)/5;put('mal',bowl(R+q,1.2,.1),t,.055+.007*i,-.3+.12*i)              # and climbs back, much fainter
    chord('I',ho,1.8,1.05,('oo','ah'));put('mal',bowl(R+24,1.8,.15),ho,.15,.1);put('mal',steel(R+36,1.3),ho,.05);put('lead',B.glass(rng,R+28,1.5,a=.15,r=.5),ho,.11);put('lead',B.glass(rng,R+31,1.2,a=.15,r=.5),ho+.5,.10);put('bass',B.pluck(R-12,1.6,500,150,.2,.8),ho,.26);TG=-18.
ir=B.make_room(1.3 if WHO=='build' else 1.5,seed=11);G=dict(drum=1.,mal=1.75,bass=.72,sus=1.6,vox=1.85,lead=1.);mix=np.zeros((B.N,2));wet=np.zeros((B.N,2),np.float32)
env=B.filt(np.abs(dry['drum']).max(1).astype(float),'low',9,1);duck=1-.35*np.clip(env/(env.max()+1e-9),0,1)*(WHO=='build')
for k,x in dry.items():
    if k=='bass':x=.6*x+.42*np.tanh(3.2*x)
    if k in('mal','lead','vox'):x=B.filt(x.astype(float),'high',150)
    if k=='sus':x=B.filt(x.astype(float),'high',90)
    y=x*(duck[:,None] if k in('sus','vox','bass') else 1);mix+=G[k]*y;wet+=((1.25 if WHO=='build' else 1.6)*SEND[k]*G[k]*y).astype(np.float32)
if WHO=='build':
    br=B.ramp([(0,1),(go-.32,1),(go-.22,.04),(go-.012,.04),(go-.002,1),(LEN+TAIL,1)])[:,None];mix*=br;wet=(wet*br).astype(np.float32)
mix+=B.reverb(wet,ir)*(B.ramp([(0,1),(go-.30,1),(go-.12,.35),(go-.01,.30),(go,1),(LEN+TAIL,1)])[:,None] if WHO=='build' else 1);mix=B.filt(mix,'high',28);mix-=(.45 if WHO=='build' else 0)*B.filt(mix,'low',95,1);mix+=(.45 if WHO=='build' else 0)*B.filt(mix,'band',[260,1800],1);mix+=(.75 if WHO=='build' else .7)*B.filt(mix,'high',2200,2)-.35*B.filt(mix,'high',7000)
n=int(round(LEN*SR));u=np.arange(n)/SR;o=mix[:n].copy()
if TAIL:tl=mix[n:];h=len(tl);w=np.clip((h-np.arange(h))/(.5*SR),0,1);o[:h]+=tl*w[:,None]
else:o*=(np.clip(u/.3,0,1)*(1-np.clip((u-(LEN-.75))/.72,0,1)**1.4))[:,None]
_lg=B.limiter_gain;B.limiter_gain=lambda x,c=-2.7:_lg(x,c);B.N=n;y,_=B.master(o,TG);B.wav24(OUT,y)
m=y.mean(1);sp=np.abs(np.fft.rfft(m))**2;fr=np.fft.rfftfreq(n,1/SR);print('bands %',[round(100*sp[(fr>=a)&(fr<b)].sum()/sp.sum(),1) for a,b in((20,120),(120,400),(400,1500),(1500,5000),(5000,16000))],'len',n/SR)
print('loud per s',[int(round(20*np.log10(np.sqrt((m[int(k*SR):int((k+1)*SR)]**2).mean())+1e-9))) for k in range(int(LEN))]);print('seam step',round(float(np.abs(y[0]-y[-1]).max()),4),'typical step',round(float(np.percentile(np.abs(np.diff(y[:,0])),95)),4))
