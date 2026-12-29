# Vertical shorts, one per board. Parts land on the grid of the music and the current ignites on a downbeat.
#   python3 boards.py BATT out_dir pct samples [first last step]      writes out_dir/NNNNN.jpg and out_dir/events.json
import sys,os,json,math,random
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','scene');ARG=sys.argv[1:];OUT=os.path.abspath(ARG[1]);os.chdir(D);sys.path.insert(0,os.getcwd());sys.argv=['film.py','--look','milky']
import film as M,bpy
from mathutils import Matrix,Vector
ramp,lerp=M.ramp,M.lerp
# bpm, bars, bar where the current ignites, landing grid (steps per beat), order of landing, camera keys: bar, azimuth, elevation, distance (cm), target x,y (board cm), aperture (cm)
S={'BATT':dict(bpm=90,bars=5,go=2,grid=4,order='spiral',cam=[(0,-97,64,6.4,.1,-.5,.10),(.55,-90,58,9.5,.1,-.2,.10),(1.35,-74,48,21,0,.2,.12),(1.95,-60,42,22,-.4,.4,.12),(2.75,-32,36,9.4,-3.0,2.0,.16),(3.35,-30,34,8.8,-3.3,-1.1,.16),(4.0,-58,36,9.6,-1.5,-2.8,.16),(5.0,-88,62,25.5,0,.1,.12)]),
'EPS05':dict(bpm=120,bars=6,go=3,grid=4,order='wave',cam=[(0,-152,30,7,-1.2,-.2,.14),(.8,-142,38,11,-.4,0,.12),(1.8,-120,46,22,0,.2,.12),(2.9,-98,44,23,0,.2,.12),(3.8,-64,28,8.6,2.0,.9,.16),(4.8,-42,27,8.4,2.0,-2.0,.16),(6.0,-78,62,25.5,0,.1,.12)]),
'OBC2':dict(bpm=112.5,bars=6,go=3,grid=4,order='inward',cam=[(0,-120,68,6.2,0,1.0,.10),(.7,-108,60,9.5,0,.9,.10),(1.8,-82,48,22,0,.2,.12),(2.6,-64,46,19,0,.5,.12),(3.05,-56,46,10.5,0,1.0,.14),(4.7,-18,30,9.0,-1.5,-.1,.16),(6.0,10,64,25.5,0,0,.12)]),
'CONN':dict(bpm=120,bars=6,go=3,grid=3,order='twin',cam=[(0,-92,25,7,-3.0,1.4,.14),(.8,-90,34,12,-1.2,.9,.12),(1.8,-84,44,23,0,.2,.12),(2.9,-72,42,23.5,0,.2,.12),(3.6,-76,36,9.6,-.9,1.5,.15),(4.7,-92,37,9.4,-.2,1.5,.15),(6.0,-118,62,26,0,.1,.12)]),
'DANT':dict(bpm=80,bars=4,go=2,grid=3,order='outward',cam=[(0,38,36,9,-1.7,1.3,.14),(.45,46,42,13,-.8,.7,.12),(1.2,60,48,25,0,.2,.12),(1.95,78,46,27,0,.2,.12),(2.7,112,33,11.5,.3,.1,.18),(3.05,126,36,12.5,.4,-.4,.18),(4.0,160,63,28,0,0,.12)])}
class Short(M.Film):
    def __init__(s,nm):
        super().__init__();s.nm=nm;c=s.c=S[nm];s.bar=4*60/c['bpm'];s.beat=60/c['bpm'];s.end=c['bars']*s.bar;s.frames=round(s.end*30);s.t_go=c['go']*s.bar
        for o in bpy.data.objects:
            if o.type in('MESH','CURVE'):o.hide_render=True
        b=s.b[nm];b['root'].matrix_world=Matrix.Identity(4);s.on=set()
        for o in b['root'].children_recursive:
            if not o.name.startswith('edge'):o.hide_render=False
        s._events();K=c['cam'];s.CS=M.Keys([(k[0]*s.bar,(math.radians(k[1]),math.radians(k[2]),math.log(k[3]))) for k in K]);s.CG=M.Keys([(k[0]*s.bar,(k[4],k[5],k[6])) for k in K])
        sc=s.sc;sc.render.resolution_x,sc.render.resolution_y=1080,1920;s.cam.data.sensor_fit='AUTO'
        s._special()
        if 'dust' not in ARG:s.skyv.inputs[1].default_value,s.skyv.inputs[2].default_value=.9,.25
    def _events(s):                                    # every part gets a slot on the musical grid; tall connectors take the strong beats
        c=s.c;P=[p for p in s.b[s.nm]['parts'] if not p[2]];rnd=random.Random(s.nm);I=[]
        for i,(o,m,bot,x) in enumerate(P):
            bb=[m@Vector(q) for q in o.bound_box];cx=sum(q.x for q in bb)/8;cy=sum(q.y for q in bb)/8;v=(max(q.x for q in bb)-min(q.x for q in bb))*(max(q.y for q in bb)-min(q.y for q in bb))*max(.15,max(q.z for q in bb)-min(q.z for q in bb));r=math.hypot(cx,cy);a=(math.atan2(cy,cx)/(2*math.pi))%1
            k={'spiral':a+.12*r/6,'wave':(cx*.8+cy*.5)/12,'inward':-math.hypot(cx,cy-1.0)/7,'twin':abs(cx)/6-.15*cy/6,'outward':r/7}[c['order']]+.10*rnd.random();I.append([k,v,i,cx,cy,o,m])
        big=[q for q in I if q[1]>.5];sm=sorted((q for q in I if q[1]<=.5),key=lambda q:q[0]);step=s.beat/c['grid'];t0,t1=getattr(s,'win',None) or (.45*s.bar,s.t_go-(s.beat if s.nm!='DANT' else 1.5*s.beat));n=max(1,round((t1-t0)/step));first=math.ceil(t0/step-1e-6);s.drop={};s.ev=[]
        last={'OBC2':'RP2350','DANT':'DANT ?'}.get(s.nm);fin=[q for q in I if last and (q[5].name.startswith(last))];sm=[q for q in sm if q not in fin];big=sorted((q for q in big if q not in fin),key=lambda q:q[0])
        for j,q in enumerate(sm):sl=first+int(j/len(sm)*(n+1e-9));s.drop[q[2]]=sl*step;s.ev.append((sl*step,q[3],q[4],q[1],0))
        beats=[b*s.beat for b in range(math.ceil(t0/s.beat),int(t1/s.beat)+1)]
        for j,q in enumerate(big):tt=beats[int(j*len(beats)/len(big))] if len(big)<=len(beats) else beats[j%len(beats)];s.drop[q[2]]=tt;s.ev.append((tt,q[3],q[4],q[1],1))
        for q in fin:s.drop[q[2]]=s.t_go;s.ev.append((s.t_go,q[3],q[4],q[1],2))
        s.top=P;s.rnd=[(rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(.5,1.5)) for _ in P];s.fin={q[2] for q in fin};s.bigs={q[2] for q in big}
        json.dump(dict(name=s.nm,bpm=c['bpm'],bars=c['bars'],go=s.t_go,end=s.end,grid=c['grid'],events=sorted(s.ev)),open(OUT+'/events.json','w'))
    def _special(s):                                   # each board shows what it does: sunrise on the power system, a trip on the connector board, radio rings on the antenna board
        s.rings=[]
        if s.nm=='EPS05':s.L['strip'].data.color=(1,.66,.34)
        if s.nm=='DANT':
            for i in range(5):
                cu=bpy.data.curves.new('ring','CURVE');cu.dimensions='3D';cu.bevel_resolution=2;sp=cu.splines.new('POLY');sp.points.add(127);sp.use_cyclic_u=True
                for k,q in enumerate(sp.points):a=2*math.pi*k/128;q.co=(math.cos(a),math.sin(a),0,1)
                m=s._mat('ring%d'%i,(1,.62,.34),0,.5,4);cu.materials.append(m);o=bpy.data.objects.new('ring',cu);s.sc.collection.objects.link(o);o.hide_render=True;s.rings.append((o,cu,next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')))
        s.t_trip=4*s.bar if s.nm=='CONN' else 1e9
    def _trip(s,t):return ramp(t,s.t_trip,s.t_trip+.05)*(1-ramp(t,s.t_trip+2*s.beat,s.t_trip+2*s.beat+.05))
    def hero(s):                                       # where the leader line should point, 0..1 from the top left
        from bpy_extras.object_utils import world_to_camera_view as w2c
        v=w2c(s.sc,s.cam,s.b[s.nm]['hero']);return [v.x,1-v.y]
    def pose(s,t):
        up=Vector((0,0,1));nm=s.nm;S_=s.CS;w=[math.exp(-.5*(i/4)**2) for i in range(-9,10)];W=sum(w)
        sm=lambda K:sum((K(min(max(t+i*.07,0),s.end))*q for i,q in zip(range(-9,10),w)),Vector((0,0,0)))/W
        A,E,L=sm(S_);gx,gy,ap=sm(s.CG);d=math.exp(L);g=Vector((gx,gy,.1));o=Vector((math.cos(E)*math.cos(A),math.cos(E)*math.sin(A),math.sin(E)));p=g+o*d
        f=-o;r=f.cross(up).normalized();u=r.cross(f);s.cam.matrix_world=Matrix.Translation(p)@Matrix((r,u,-f)).transposed().to_4x4();cd=s.cam.data;cd.lens=45;cd.shift_y=.075*ramp(t,s.t_go-.6,s.t_go+.8);cd.dof.use_dof=True;cd.dof.focus_distance=d;cd.dof.aperture_fstop=.0225/ap
        for i,(o_,m,bot,x) in enumerate(s.top):
            T=s.drop[i];hv=i in s.fin or i in s.bigs;F=.95 if hv else .72;q=(t-(T-F))/F;o_.hide_render=q<=0
            if q>=1:o_.matrix_basis=m;continue
            if q>0:
                a,b_,c_,v=s.rnd[i];k=1-q**1.9;h=17*k;tw=0 if hv else 1.5*k;o_.matrix_basis=Matrix.Translation((a*1.2*k*(not hv),b_*1.2*k*(not hv),h))@m@Matrix.Rotation(tw*v,4,Vector((a,b_,c_)).normalized())
        go=s.t_go;x=t-go;on=ramp(x,-.02,.30);out=ramp(t,s.end-.34,s.end-.03);be=x/s.beat
        front=max(0,(22*x+7*(math.floor(be)+(1-(1-be%1)**2.4)) if x>0 else 0))                # a steady flow with a gentle push on every beat
        kick=math.exp(-max(0,(be%1))*3.) if x>0 else 0;flash=1.6*math.exp(-max(0,x)*3.2) if x>=0 else 0
        for q in(' top',' bottom'):s.pulse[nm+q][0].default_value=front;s.pulse[nm+q][1].default_value=(.52+.14*kick+.5*flash)*on*(1-ramp(t,s.end-.22,s.end-.02))
        tr=s._trip(t);re=1.8*math.exp(-3*(t-s.t_trip-2*s.beat)) if t>s.t_trip+2*s.beat else 0
        for q in(' top',' bottom'):s.pulse[nm+q][1].default_value*=(1-.985*tr)*(1+.6*re)
        en=next(n for n in s.edgem.node_tree.nodes if n.type=='BSDF_PRINCIPLED');en.inputs['Emission Color'].default_value=(1,.80*(1-.93*tr),.58*(1-.96*tr),1)
        for i,(o_,cu,mn) in enumerate(s.rings):
            t0=s.t_go+(.5+i)*4*s.beat/1.5;q=(t-t0)/2.2;o_.hide_render=not 0<q<1 or out>.5
            if 0<q<1:R=.8+15*(1-(1-q)**1.7);o_.scale=(R,R,R);o_.location=(.23,.28,.55+2.2*q);cu.bevel_depth=.022/R*(1+.8*q);mn.inputs['Emission Strength'].default_value=3.2*math.sin(math.pi*min(1,q*1.02))**.8*(1-q)*(1-out)
        s.edge[nm].hide_render=on<.02 or out>.98;s.edgem.node_tree.nodes[[n.name for n in s.edgem.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]].inputs['Emission Strength'].default_value=9*on*(1-out)*(.8+.4*kick)
        ff=Vector((f.x,f.y,0)).normalized();rr=r;c=Vector((g.x*.6,g.y*.6,0));bo=ramp(t,.02,.9)*(1-out);rev=ramp(t,s.end-1.15*s.bar,s.end-.35*s.bar);dim=1-(.60-.28*rev)*on
        sw=lerp(-7,8,min(max(t/(1.15*s.bar),0),1));s._light('sweep',c+rr*sw+up*3.2+ff*3.5,c+rr*sw*.35,46*ramp(t,0,.35)*(1-ramp(t,.8*s.bar,1.25*s.bar)),1.1)
        s._light('key',c-rr*8+ff*9+up*12,c,1500*bo*dim,7);s._light('rim',c+rr*9+ff*8+up*4,c,460*bo*(1-.45*on+.35*rev),1.6);s._light('fill',c-ff*13+up*7-rr*2,c,280*bo*dim,9)
        s._light('rim2',(0,0,50),(0,0,0),0,1)
        if nm=='EPS05' and x>-.3:a=math.radians(lerp(4,58,min(1,max(0,(x+.3)/(s.end-go)))));s._light('strip',c+ff*26*math.cos(a)+rr*lerp(-14,10,x/(s.end-go))+up*26*math.sin(a),c,lerp(2600,850,ramp(x,.4,2.2))*math.sin(math.pi*min(1,max(0,(x+.3)/(s.end-go)*.94)))**.8*(1-out),2.2)
        else:s._light('strip',(0,0,50),(0,0,0),0,1)
        s.skyv.inputs[1].default_value=.8*(1-out);s.skyv.inputs[2].default_value=.2*(1-out);bpy.context.view_layer.update()
class All(M.Film):                                    # all five in one climb: each board drops in above the last, builds, lights up, then the whole stack glows
    GAP=8.6
    def __init__(s):
        super().__init__();s.nm='ALL';s.beat=.5;s.bar=2.;s.end=24.;s.frames=720;s.t_go=2.;s.ev=[];s.N=[b[0] for b in M.BO]
        for o in bpy.data.objects:
            if o.type in('MESH','CURVE'):o.hide_render=True
        s.D={};EV=[]
        for k,nm in enumerate(s.N):
            c=S[nm];q=Short.__new__(Short);q.nm=nm;q.c=dict(c,grid=4);q.bar=2.2;q.beat=.5;q.t_go=2.;q.end=4.;q.win=(.375,1.75);q.b=s.b;s.b[nm]['z']=k*s.GAP;Short._events(q)
            s.D[nm]=dict(a=k*4.,drop={i:(min(v,1.75) if i not in q.fin else 2.) for i,v in q.drop.items()},top=q.top,rnd=q.rnd,heavy=q.fin|q.bigs);EV+=[(k*4+(min(e[0],1.75) if e[4]<2 else 2.),*e[1:]) for e in q.ev]
        json.dump(dict(name='ALL',bpm=120,bars=12,go=2.,end=24.,grid=4,events=sorted(EV)),open(OUT+'/events.json','w'));s.ev=EV
        K=[(0,-104,60,7.5,.1,-.4,0,.10)]
        for k,nm in enumerate(s.N):
            h=s.b[nm]['hero'];A=-104+k*38;z=k*s.GAP;K+=[(k*4+.9,A+6,44,21.5,0,.2,z,.12),(k*4+2.1,A+16,42,17,h.x*.35,h.y*.35,z,.13),(k*4+3.35,A+28,38,14.5,h.x*.6,h.y*.6,z,.14)]
        K+=[(21.9,92,37,36,0,0,2*3.7+2.3,.10),(24,118,36,37.5,0,0,2*3.7+2.3,.10)]
        s.CS=M.Keys([(q[0],(math.radians(q[1]),math.radians(q[2]),math.log(q[3]))) for q in K]);s.CG=M.Keys([(q[0],(q[4],q[5],q[6])) for q in K]);s.CA=M.Keys([(q[0],(q[7],0,0)) for q in K]);s.sc.render.resolution_x,s.sc.render.resolution_y=1080,1920
    def cur(s,t):k=min(4,int(t/4));return s.N[k],t-4*k
    def hero(s):
        from bpy_extras.object_utils import world_to_camera_view as w2c
        b=s.b[s.now];v=w2c(s.sc,s.cam,b['root'].matrix_world@b['hero']);return [v.x,1-v.y]
    def pose(s,t):
        up=Vector((0,0,1));w=[math.exp(-.5*(i/4)**2) for i in range(-9,10)];W=sum(w);sm=lambda K:sum((K(min(max(t+i*.06,0),s.end))*q for i,q in zip(range(-9,10),w)),Vector((0,0,0)))/W
        s.now,_=s.cur(t);A,E,L=sm(s.CS);g=sm(s.CG)+Vector((0,0,.1));ap=sm(s.CA)[0];d=math.exp(L);o=Vector((math.cos(E)*math.cos(A),math.cos(E)*math.sin(A),math.sin(E)));p=g+o*d;f=-o;r=f.cross(up).normalized();u=r.cross(f)
        s.cam.matrix_world=Matrix.Translation(p)@Matrix((r,u,-f)).transposed().to_4x4();cd=s.cam.data;cd.lens=45;cd.shift_y=.05*(1-ramp(t,19.6,21.4));cd.dof.use_dof=True;cd.dof.focus_distance=d;cd.dof.aperture_fstop=.0225/ap
        out=ramp(t,s.end-.4,s.end-.04);fin=ramp(t,19.8,21.4);be=(t%.5)/.5;kick=math.exp(-be*3)
        for k,nm in enumerate(s.N):
            D_=s.D[nm];x=t-D_['a'];b=s.b[nm];vis=x>-.75 or k==0;q=1-(min(1,max(0,(x+.75)/1.0)) if k else 1);b['root'].matrix_world=Matrix.Translation((0,0,k*(s.GAP+(3.7-s.GAP)*ramp(t,19.9,21.9))+30*q**2.4))
            for o_ in b['root'].children_recursive:
                if not o_.name.startswith('edge'):o_.hide_render=not vis
            for i,(o_,m,bot,_) in enumerate(D_['top']):
                T=D_['drop'][i];hv=i in D_['heavy'];F=.7 if hv else .55;q=(x-(T-F))/F;o_.hide_render=q<=0 or not vis
                if q>=1:o_.matrix_basis=m;continue
                if q>0:a,b_,c_,v=D_['rnd'][i];z=1-q**1.9;o_.matrix_basis=Matrix.Translation((a*z*(not hv),b_*z*(not hv),15*z))@m@Matrix.Rotation(0 if hv else 1.4*z*v,4,Vector((a,b_,c_)).normalized())
            y=x-2.;on=ramp(y,-.02,.25);past=ramp(x,3.9,4.7);front=max(0,24*y+3.5*(math.floor(y/.5)+(1-(1-(y%.5)/.5)**2.4)) if y>0 else 0);lv=((.52+.14*kick+.8*math.exp(-max(0,y)*3.2))*(1-.45*past*(1-fin))*(1+.8*fin))*on*(1-out)
            for e_ in(' top',' bottom'):s.pulse[nm+e_][0].default_value=front;s.pulse[nm+e_][1].default_value=lv
            s.edge[nm].hide_render=on<.02 or past*(1-fin)>.9 or out>.98
        nm,x=s.cur(t);lit=ramp(x,1.95,2.4)*(1-ramp(x,3.6,4.1)) if t<19.6 else 1;dim=1-.55*lit;bo=ramp(t,.02,.8)*(1-out);ff=Vector((f.x,f.y,0)).normalized();c=Vector((0,0,g.z-.1));q=max(1,d/21)**.96
        s._light('key',c+(-r*8+ff*9+up*12)*q,c,1500*bo*dim*q*q,7*q);s._light('rim',c+(r*9+ff*8+up*4)*q,c,460*bo*q*q*(1+.8*fin),1.6*q);s._light('fill',c+(-ff*13+up*7-r*2)*q,c,280*bo*dim*q*q,9*q)
        for e_ in('strip','rim2','sweep'):s._light(e_,(0,0,90),(0,0,0),0,1)
        s.edgem.node_tree.nodes[[n.name for n in s.edgem.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]].inputs['Emission Strength'].default_value=9*(1-out)*(.8+.4*kick);s.skyv.inputs[1].default_value=.8*(1-out);s.skyv.inputs[2].default_value=.2*(1-out);bpy.context.view_layer.update()
def setup(sc,pct,n):
    cy=sc.cycles;sc.render.engine='CYCLES';sc.render.use_persistent_data=True;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96
    cy.use_denoising=True;cy.denoising_quality='FAST';cy.samples=n;cy.use_light_tree=False;cy.max_bounces=4;cy.diffuse_bounces=2;cy.glossy_bounces=3;cy.transparent_max_bounces=8;cy.sample_clamp_indirect=4;cy.sample_clamp_direct=12;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.05;sc.render.resolution_percentage=pct
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True);F=All() if ARG[0]=='ALL' else Short(ARG[0]);setup(F.sc,int(ARG[2]),int(ARG[3]));a=[int(x) for x in ARG[4:7]];R=range(*(a or (0,F.frames)));print('frames',F.frames,'events',len(F.ev),'go',F.t_go,flush=True)
    H={}
    for i in R:
        p=f'{OUT}/{i:05d}.jpg'
        if i>=F.frames or os.path.exists(p):continue
        F.pose(i/30);H[i]=F.hero();F.sc.render.filepath=p+'.tmp.jpg';bpy.ops.render.render(write_still=True);os.replace(p+'.tmp.jpg',p)
    H={i:(F.pose(i/30),F.hero())[1] for i in range(F.frames)};json.dump(H,open(OUT+'/hero.json','w'));print('ALLDONE')
