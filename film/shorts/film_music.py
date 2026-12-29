"""Original music for the two shorts cut from the film.   AUDIO=../audio python3 film_music.py build|hello OUT.wav
build: 8 bars at 112.5 bpm, the exact length of the video. The tail is folded back into the opening, so it loops without a seam.
hello: no beat. One packet out, one faint packet back, and a chord that opens when the answer arrives."""
import sys,os,json,tempfile
WHO,OUT=sys.argv[1:3];HERE=os.path.dirname(os.path.abspath(__file__));LEN=512/30 if WHO=='build' else 294/30;TAIL=3.2 if WHO=='build' else 0
d=tempfile.mkdtemp();json.dump(dict(name=WHO,end=LEN+TAIL,bpm=112.5,go=12.8,grid=4,events=[]),open(d+'/events.json','w'));sys.argv=['x',d,OUT]
s=open(HERE+'/music.py').read();a=s.index('# ---- landings');b=s.index('def groove');c=s.index("if NM=='BATT':")
__file__=HERE+'/music.py';exec(compile(s[:a]+s[b:c],'music.py','exec'))                    # the instruments of the board shorts
if WHO=='build':
    S=bt/4;f=lambda t:(t-50.1)/1.2-.5                                                      # film seconds -> this short
    # 0: the bare stack, waiting
    chord('sus',0,bar,.62,('oo','oo'));put('sus',B.pad(rng,[R-12,R-5],bar*2,fc=420,a=.2,r=.8),0,.20)
    for i,q in enumerate((24,19,14,12)):put('mal',bowl(R+q,1.8,.2),i*bt,.13,(-1)**i*.4)
    for i in range(5):t=2.93-(4-i)*bt/6;put('mal',B.wood(rng,R+12+(0,4,7,12,16)[i],.5,.8,1.3),t,.26,-.4+.2*i);put('drum',B.thump(100,62,.25,.07,1.4),t,.20)   # five boards close up
    # the wires climb: one line that never stops rising
    CS=['sus','vi','IV','I','vi','V']
    for i in range(int(3.0/S+.999),int(12.27/S)):
        t=i*S;u=(t-3)/9.3;c=CH[CS[min(5,int(t/bar+1e-6))]];k=i%8;q=(0,1,2,3,1,2,3,2)[k];m=R+12+c[q]+12*int(u*2.2+(k>4)*.5)
        put('mal',B.pluck(m,.34,1500+2600*u,300,.05,.14),t,(.12+.12*u)*(1. if k%4==0 else .7),.6*float(np.sin(i*.55)))
        if u>.45:put('mal',steel(m+12,.5),t,.045+.05*u,-.5*float(np.sin(i*.55)))
    for i,(c,v) in enumerate((('vi',.5),('IV',.65),('I',.85),('vi',.95),('V',1.))):
        t=(i+1)*bar;chord(c,t,bar,v,('oo','oh' if i<3 else 'ah'))
        for k in range(8):
            if i>=2 or k in(0,3,6):bass(c,t+k*bt/2,bt/2,(.6+.12*i)*(1 if k in(0,3,6) else .6))
    groove(2*bar,3*bar,'x.......x.......','................','..x...x...x...x.',16,.6);groove(3*bar,5*bar,'x.....x.x.......','....x.......x..o','x.o.x.o.x.o.x.o.',16,.85);groove(5*bar,5.75*bar,'x...x...x...','....x..x..xx','xoxoxoxoxoxo',16,1.)
    # everything that seats is played where it lands
    J2=json.load(open(HERE+'/../audio/work/locked_events.json'))['structure'];n=dict(plates=0,hinge=0,panels=0,dpanels=0)
    for q in J2:
        t=f(q['t']);k=q['kind']
        if k in n:i=n[k];n[k]+=1
        if k=='base':put('drum',B.metal(rng,float(mt(R-5)),1.3,.4),t,.34);put('drum',B.thump(84,50,.5,.14,1.6),t,.42)
        if k=='rails':put('drum',boom(),t,.48);put('drum',B.metal(rng,float(mt(R)),1.8,.6),t,.40);put('mal',bowl(R+24,2,.2),t,.16)
        if k=='payload':put('drum',B.thump(92,52,.45,.12,1.6),t,.42);put('mal',B.wood(rng,R,.8,.4,2.),t,.34)
        if k=='plates':put('mal',B.wood(rng,R+12+(0,4,7,12,16,19,24)[i],.4,.9,1.),t,.20,-.5+i/6)
        if k=='hinge':put('mal',block(86+2*i),t,.26,(-.6,.6,-.3,.3)[i])
        if k=='panels':put('drum',B.clap(rng,.24,1000+90*i),t,.40,(-.6,.6,-.3,.3)[i]);put('drum',B.thump(110,70,.25,.07,1.4),t,.24)
        if k=='dpanels':m=R+24+(2,7,11,14)[i];put('mal',steel(m,1.),t,.26,(-.5,.5,-.2,.2)[i]);put('mal',bowl(m,1.4,.2),t,.12);put('drum',B.clap(rng,.2,1300),t,.24)
    # the finished satellite: the theme, wide open
    riser(go-bar*.75,go,.17);hit(go,1.15);chord('I',go,bar,1.2,('oh','ah'));chord('IV',go+bar,bar*.95,1.05,('ah','oo'))
    for k in range(8):bass('I',go+k*bt/2,bt/2,1. if k%3==0 else .6)
    for k in(0,2,4):bass('IV',go+bar+k*bt/2,bt,.8)
    for q,t,dd in((4,0,1),(7,1,1),(12,2,1.5),(11,3.5,.5),(7,4,1.5),(9,5.5,2.2)):lead([q],go+t*bt,dd*bt,1.15)
    groove(go,go+1.5*bar,'x.....x...x.....','....x.......x..o','x.o.x.o.x.o.x.o.',16,.9);ost(go,go+1.5*bar,['I','IV'],bar,lambda m:B.wood(rng,m,.45,.8,1.),.14,bt/4,[0,2,3,1,4,3,2,3],12);TG=-14.
else:
    dn,at,up,ho=93/30,150/30,183/30,240/30
    put('sus',B.pad(rng,[R-7,R,R+7],5.4,fc=520,a=1.4,r=1.2),0,.24);put('sus',B.air(rng,[R+24,R+31],9.,a=1.5,r=1.),.2,.05);put('sus',B.glass(rng,R+31,3.0,a=1.4,r=1.2),.4,.05);put('vox',B.choir(rng,R+19,3.,k=3,a=1.2,r=1.,v0='oo',v1='oo'),1.,.07)
    pk=lambda t,lo,hi,g,p:(put('lead',B.packet(rng,float(mt(lo)),float(mt(hi)),11,.034,.06),t,g,p),put('mal',bowl(lo,1.6,.1),t,g*1.6,p))
    pk(dn,R+24,R+31,.085,.25)
    for i,q in enumerate((31,28,26,24,19,16)):t=dn+.45+i*(at-dn-.45)/6;put('mal',bowl(R+q,1.3,.15),t,.060-.004*i,.3-.12*i)          # it falls toward the Earth
    put('mal',bowl(R+12,2.6,.3),at,.17,-.3);put('drum',boom(),at,.10);put('sus',B.pad(rng,[R-3,R+4,R+7,R+12],3.0,fc=760,a=.8,r=1.),at,.17);put('vox',B.choir(rng,R+16,2.6,k=3,a=.7,r=.9,v0='oo',v1='oh'),at+.1,.08)
    pk(up,R+31,R+36,.034,-.3)
    for i,q in enumerate((19,24,26,28,31)):t=up+.5+i*(ho-up-.5)/5;put('mal',bowl(R+q,1.2,.1),t,.026+.006*i,-.3+.12*i)              # and climbs back, much fainter
    chord('I',ho,1.8,1.05,('oo','ah'));put('mal',bowl(R+24,1.8,.15),ho,.15,.1);put('mal',steel(R+36,1.3),ho,.05);put('lead',B.glass(rng,R+28,1.5,a=.15,r=.5),ho,.11);put('lead',B.glass(rng,R+31,1.2,a=.15,r=.5),ho+.5,.10);put('bass',B.pluck(R-12,1.6,500,150,.2,.8),ho,.26);TG=-18.
ir=B.make_room(.85 if WHO=='build' else 1.5,seed=11);G=dict(drum=1.,mal=1.75,bass=.72,sus=1.6,vox=1.85,lead=1.);mix=np.zeros((B.N,2));wet=np.zeros((B.N,2),np.float32)
env=B.filt(np.abs(dry['drum']).max(1).astype(float),'low',9,1);duck=1-.35*np.clip(env/(env.max()+1e-9),0,1)*(WHO=='build')
for k,x in dry.items():
    if k=='bass':x=.6*x+.42*np.tanh(3.2*x)
    if k in('mal','lead','vox'):x=B.filt(x.astype(float),'high',150)
    if k=='sus':x=B.filt(x.astype(float),'high',90)
    y=x*(duck[:,None] if k in('sus','vox','bass') else 1);mix+=G[k]*y;wet+=((1 if WHO=='build' else 1.6)*SEND[k]*G[k]*y).astype(np.float32)
mix+=B.reverb(wet,ir);mix=B.filt(mix,'high',28);mix+=(1.5 if WHO=='build' else .7)*B.filt(mix,'high',2200,2)-.35*B.filt(mix,'high',7000)
n=int(round(LEN*SR));u=np.arange(n)/SR;o=mix[:n].copy()
if TAIL:tl=mix[n:];h=len(tl);w=np.clip((h-np.arange(h))/(.5*SR),0,1);o[:h]+=tl*w[:,None]
else:o*=(np.clip(u/.3,0,1)*(1-np.clip((u-(LEN-.75))/.72,0,1)**1.4))[:,None]
_lg=B.limiter_gain;B.limiter_gain=lambda x,c=-2.7:_lg(x,c);B.N=n;y,_=B.master(o,TG);B.wav24(OUT,y)
m=y.mean(1);sp=np.abs(np.fft.rfft(m))**2;fr=np.fft.rfftfreq(n,1/SR);print('bands %',[round(100*sp[(fr>=a)&(fr<b)].sum()/sp.sum(),1) for a,b in((20,120),(120,400),(400,1500),(1500,5000),(5000,16000))],'len',n/SR)
print('loud per s',[int(round(20*np.log10(np.sqrt((m[int(k*SR):int((k+1)*SR)]**2).mean())+1e-9))) for k in range(int(LEN))]);print('seam step',round(float(np.abs(y[0]-y[-1]).max()),4),'typical step',round(float(np.percentile(np.abs(np.diff(y[:,0])),95)),4))
