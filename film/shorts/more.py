# Four more vertical shorts.   python3 more.py xray|four|power|unbuild out_dir pct samples [first last step]
#   xray     a scan line turns the satellite to glass; a command wakes each payload; the scan passes back. Loops.
#   four     Luminosity, PEEC, NDANT, Nextage, each diving into the next
#   power    one shot, following sunlight: panel, EPS, battery, OBC, antenna, radio
#   flip     SquidSat turning end over end by itself: real rigid-body motion from flip_physics.py, traced by its panel tips. Loops.
#   unbuild  the finished satellite drifts apart, floats, and snaps back together. Loops.
import sys,os,json,math
ARG=sys.argv[1:];WHAT,OUT=ARG[0],os.path.abspath(ARG[1]);D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','scene');os.chdir(D);sys.path.insert(0,os.getcwd());sys.argv=['film.py','--look','milky']
import bpy
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view as w2c
os.makedirs(OUT,exist_ok=True)
ease=lambda x:(lambda x:x*x*x*(x*(6*x-15)+10))(min(max(x,0),1));ramp=lambda t,a,b:ease((t-a)/(b-a));lerp=lambda a,b,u:a+(b-a)*u;sm=lambda x:(lambda x:x*x*(3-2*x))(min(max(x,0),1));up=Vector((0,0,1))
def dump(n,o):json.dump(o,open(f'{OUT}/{n}.json','w'))
def setup(sc,film):
    cy=sc.cycles;sc.render.engine='CYCLES';sc.render.use_persistent_data=True;sc.render.resolution_x,sc.render.resolution_y=1080,1920;sc.render.resolution_percentage=int(ARG[2]);sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96
    if film:sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    cy.samples=int(ARG[3]);cy.use_denoising=True;cy.denoising_quality='FAST';cy.use_light_tree=False;cy.max_bounces=4;cy.diffuse_bounces=2;cy.glossy_bounces=3;cy.sample_clamp_indirect=4;cy.sample_clamp_direct=12;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.05
def render(sc,p):
    if os.path.exists(p):return
    sc.render.filepath=p+'.tmp.jpg';bpy.ops.render.render(write_still=True);os.replace(p+'.tmp.jpg',p)
R=lambda n:range(*([int(x) for x in ARG[4:7]] or (0,n)))
if WHAT in('xray','four','flip'):
    import types                                                # science.py swaps the shell for glass as it loads; keep the solid parts too
    X=types.ModuleType('science');X.__file__=D+'/science.py';src=open(D+'/science.py').read();k="o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(g)";assert src.count(k)==1
    exec(compile(src.replace(k,"s.__dict__.setdefault('orig',[]).append((o,o.data));"+k),X.__file__,'exec'),X.__dict__)
    S=X.Science();sc=S.sc;setup(sc,False);S.solid=[(o,o.data,m) for o,m in S.orig]
    S.cells=[o for o in S.sat.children_recursive if o.type=='MESH' and o.name.startswith(('Cell','Busbar','Bypass','Interconnect'))]
    steel=S.mat('Antenna steel',(.62,.60,.55),1,.3);S.agm=[(o,o.data.materials[0]) for o in S.ag]
    def solid(v):
        for o,g,m in S.solid:
            if m:o.data=m if v else g
        for o in S.cells:o.hide_render=not v
        for o,g in S.agm:o.data.materials[0]=steel if v else g
        if v:
            for o in S.shell+S.lum+S.mid+S.bus+S.ag:o.hide_render=False
            for o in S.peec+S.fpga+[S.patch]:o.hide_render=True
            for o in S.objs.values():o.hide_render=True
if WHAT=='xray':
    SL=[]                                                       # lamps that ride with the camera, for the solid satellite only
    for v,e,z,c in(((-5.5,2.5,5),520,3.5,(.86,.92,1)),((6,1.0,-1.5),200,2.6,(1,.86,.70)),((1.5,-3,7),160,5,(.8,.88,1))):
        l=bpy.data.lights.new('Solid light','AREA');l.energy=e;l.size=z;l.color=c;o=bpy.data.objects.new('Solid light',l);sc.collection.objects.link(o);SL.append((o,v))
    N=480;Z0,Z1=1.86,-2.75;DN,UPS=(2.4,4.8),(11.2,12.8);S.show(1,1,1,1,0)
    def cam(t):
        a=.80-.42*math.cos(2*math.pi*t/16);z=.5-.5*math.cos(2*math.pi*min(max((t-3.6)/9.6,0),1));el=.30;tg=Vector((0,0,-.62)).lerp(Vector((0,0,.02)),z);S.look(tg+Vector((math.sin(a)*math.cos(el),-math.cos(a)*math.cos(el),math.sin(el)))*math.exp(lerp(math.log(14.5),math.log(9.6),z)),tg,50,0,-.029);cr=S.cam.matrix_world.to_3x3();[setattr(o,'matrix_world',Matrix.Translation(cr@Vector(v))@(-(cr@Vector(v))).to_track_quat('-Z','Y').to_matrix().to_4x4()) for o,v in SL]
    scan=lambda t:lerp(Z0,Z1,sm((t-DN[0])/(DN[1]-DN[0]))) if t<8 else lerp(Z1,Z0,sm((t-UPS[0])/(UPS[1]-UPS[0])))
    W=.505;SC={}
    def glass(t):
        solid(False);S.show(1,1,1,1,0);S.shell and None
        u=(t-4.6)
        import numpy as np
        P=np.array([(.30,.30,1.62),(.45,.30,1.5),(.455,.05,1.2),(.455,.0,.55),(.455,0,-.5),(.44,0,-.70),(-.30,0,-.70),(-.43,0,-.75),(-.43,0,-1.4)]);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];x=np.linspace(0,d[-1],160);L=np.stack([np.interp(x,d,P[:,k]) for k in range(3)],1);g=x/d[-1]
        for i,t0 in enumerate((.2,3.4)):
            h=(u-t0)/1.7;S.lines(f'Command{i}',L[None],X.pal((g if i==0 else 1-g)[None],False),((.16*((g<h)&(i==0)))+.95*np.exp(-((((g if i==0 else 1-g)-h))/np.where((g if i==0 else 1-g)>h,.012,.07))**2))[None],.0034)
        for n,y,z,wx,wz,t0 in(('Luminosity glow',.36,1.13,.42,.42,.55),('Nextage glow',.175,-.05,.47,.47,1.35),('NDANT glow',-.255,-.05,.47,.47,2.15)):
            f=ramp(u,t0-.1,t0+.4)*(.72+.28*math.cos((u-t0)*2*math.pi/1.6)**2);e=np.array([(-wx,-wz),(wx,-wz),(wx,wz),(-wx,wz),(-wx,-wz)]);q=np.concatenate([np.linspace(e[j],e[j+1],24) for j in range(4)]);L_=np.stack([q[:,0],np.full(len(q),y),z+q[:,1]],1);S.lines(n,L_[None],X.pal(np.array([[{'Lu':.03,'Ne':.50,'ND':.25}[n[:2]]]])*np.ones((1,len(q)))),.85*f,.0030)
    if os.environ.get('HOLD'):                                   # a second longer on the title
        def late(i):h=110/30;u=(i-400)/110;return 400/30+(u**3-2*u*u+u)*h+(3*u*u-2*u**3)*80/30+(u**3-u*u)*h
        for o,_ in SL:o.hide_render=False
        for i in range(400,510):cam(late(i));bpy.context.view_layer.update();solid(True);render(sc,f'{OUT}/s{i:05d}.jpg')
        N=0
    for i in R(N):
        t=i/30;cam(t);z=scan(t);bpy.context.view_layer.update()
        pr=lambda x,y,z:(lambda v:[v.x,1-v.y])(w2c(sc,S.cam,Vector((x,y,z))));K=sorted([(sx*W,sy*W) for sx in(-1,1) for sy in(-1,1)],key=lambda c:-(Vector((c[0],c[1],0))-S.cam.matrix_world.translation).length);SC[i]=dict(z=z,ring=[pr(x,y,z) for x,y in((-W,-W),(W,-W),(W,W),(-W,W))],on=bool(DN[0]<=t<=DN[1] or UPS[0]<=t<=UPS[1]))
        so=t<=DN[1] or t>=UPS[0];gl=DN[0]<=t<=UPS[1]
        for o,_ in SL:o.hide_render=False
        if so:solid(True);render(sc,f'{OUT}/s{i:05d}.jpg')
        for o,_ in SL:o.hide_render=True
        if gl:glass(t);render(sc,f'{OUT}/g{i:05d}.jpg')
        if not i%50:print(i,flush=True)
    if not ARG[4:]:dump('scan',SC)
if WHAT=='four':
    # each payload gets 128 frames (two bars at 112.5 bpm) and overlaps its neighbours by 8 frames each side; its own clock runs a little fast so the main event lands on the second bar line
    ORD=('luminosity','peec','ndant','next');L_=128;MAP=dict(luminosity=lambda x:1.15+1.05*x,peec=lambda x:.10+.70*x,ndant=lambda x:.30+.92*x,next=lambda x:.55+1.15*x)
    VIEW=dict(luminosity=((-3.3,1.0,2.15),(0,.36,1.16),37),peec=((1.5,-6.6,41.0),(-.05,0,39.95),40),ndant=((-1.35,-3.05,.62),(0,-.24,-.02),49),next=((-.95,2.05,.72),(0,.24,-.03),43))
    N=4*L_;HE={}
    def pose(k,x):
        u=MAP[k](x);S.pose(X.T[k]+u,k);p,q,l=VIEW[k];p,q=Vector(p),Vector(q);a=.055*(x-2.1);v=p-q;v=Matrix.Rotation(a*(1 if k in('luminosity','ndant') else -1),4,'Z')@v
        z=.80+.20*(1-(1-min(max((x+.27)/1.3,0),1))**3);z*=1+1.5*sm((x-3.75)/.85)**1.6;S.look(q+v,q,l*z,0,.10)
        return u
    for g in R(N):
        for j,k in enumerate(ORD):
            x=(g-j*L_)/30
            if -8/30<=x<L_/30+8/30 and (x>=0 or j) and (g<j*L_+L_+8):
                f=f'{OUT}/{k}_{g:05d}.jpg'
                pose(k,x);h=dict(luminosity=(0,.62,1.35),peec=(-.12,-.40,40.45),ndant=(.30,-.26,.30),next=(-.05,.245,.03))[k];v=w2c(sc,S.cam,Vector(h));HE[f'{k}_{g}']=[v.x,1-v.y];render(sc,f)
        if not g%50:print(g,flush=True)
    for j,k in enumerate(ORD):
        for g in range(j*L_-8,(j+1)*L_+8):
            if not ARG[4:] and f'{k}_{g}' not in HE:continue
    if not ARG[4:]:dump('hero',HE)
if WHAT=='flip':
    import numpy as np
    Z=np.load(os.path.dirname(os.path.abspath(__file__))+'/flip.npz');FQ,FPS_=Z['quat'],int(Z['fps']);NQ=len(FQ);N=450;SH=1.35       # begins 1.35 s in, so the first flip comes at 2.4 s
    PV=sorted((o for o in bpy.data.objects if o.name.startswith('Hinge pivot')),key=lambda o:o.name);AN={}
    for f in(250,582):sc.frame_set(f);bpy.context.view_layer.update();AN[f]=[tuple(o.rotation_axis_angle) for o in PV]
    for i,o in enumerate(PV):o.animation_data_clear();o.rotation_mode='AXIS_ANGLE';o.rotation_axis_angle=AN[582 if i in(1,2) else 250][i]         # the two on the x axis open, the others still held down
    S.sat.matrix_world=Matrix.Identity(4);solid(True);bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.name.startswith('Science light'):o.hide_render=True
    for o in S.ag:
        if o.parent is None:o.parent=S.sat;o.matrix_parent_inverse=Matrix.Identity(4)
    import board_scene as BS                                     # the real antenna board in place of the CAD stand-in
    for o in S.sat.children_recursive:
        if any(k in o.name.lower() for k in('ant ','antboard','lid -','burn','door')) and o.type=='MESH' and 'pcb 3' not in o.name.lower():o.hide_render=True
    if not any(o.name.startswith('DANT') for o in S.sat.children):
        rt,_=BS.add_board('DANT',(.0060,.0060,.0075));rt.parent=S.sat;rt.matrix_basis=Matrix.Translation((0,0,1.608))@Matrix.Scale(.1,4)@Matrix.Rotation(math.pi/2,4,'Z')
    for m in bpy.data.materials:
        if m.use_nodes and 'Current level' in m.node_tree.nodes:m.node_tree.nodes['Current level'].outputs[0].default_value=0
    com=np.array(Z['com'])*10+np.array([0,0,-.02]);tips=[]
    for i in(1,2):                                               # panel tips from the model itself
        o=next(q for q in PV[i].children if q.name.startswith('D Solar Panel'));b=np.array([o.matrix_world@Vector(v) for v in o.bound_box]);lo=b[np.argsort(b[:,2])[:4]].mean(0);tips.append(np.array([lo[0],0,lo[2]]))
    print('tips',tips,'com',com,flush=True)
    def lamp(n,p,e,z,c):l=bpy.data.lights.new(n,'AREA');l.energy=e;l.size=z;l.color=c;o=bpy.data.objects.new(n,l);sc.collection.objects.link(o);o.matrix_world=Matrix.Translation(p)@(-Vector(p)).to_track_quat('-Z','Y').to_matrix().to_4x4();return o
    dg=bpy.context.evaluated_depsgraph_get()
    for x,y in((.2,.2),(-.3,.1),(.1,-.35),(.42,.42)):h=sc.ray_cast(dg,Vector((x,y,3)),Vector((0,0,-1)));print('top',x,y,h[4].name if h[0] else None,round(h[1].z,3),[m.name for m in h[4].data.materials][:3] if h[0] else '',flush=True)
    va,el=math.radians(64),math.radians(9);DI=23.6;vw=Vector((math.cos(va)*math.cos(el),-math.sin(va)*math.cos(el),math.sin(el)));S.look(vw*DI,(0,0,0),62,-.018,.026);cr=S.cam.matrix_world.to_3x3()
    lamp('Sun side',cr@Vector((-9,5,5)),1700,3.0,(1,.90,.78));lamp('Cool side',cr@Vector((8,-3,2)),620,4,(.62,.74,1));lamp('Rim',cr@Vector((5,6,-9)),1700,2.5,(.80,.86,1));lamp('Front',cr@Vector((0,1,14)),850,7,(.9,.94,1))
    for o in bpy.data.objects:                                       # shaping lamps do not show up as mirror images in the glass; one soft panel makes the glint
        if o.name in('Sun side','Cool side','Rim','Front'):o.visible_glossy=False
    g_=lamp('Glint',cr@Vector((-7,7,4)),360,5,(1,.95,.88));g_.visible_diffuse=False;g2_=lamp('Glint low',cr@Vector((7,-1,9)),190,6,(.75,.84,1));g2_.visible_diffuse=False
    def qrot(q,v):x,y,z,w=q.T;u=np.stack([x,y,z],1);c1=np.cross(u,v);return v+2*(w[:,None]*c1+np.cross(u,c1))
    path=[qrot(FQ,np.repeat((p-com)[None],NQ,0)) for p in tips];TINT=[np.array((1.,.60,.22)),np.array((.42,.40,1.))]
    def pose(t):
        i=int(round((t+SH)*FPS_))%NQ;q=FQ[i];Rm=Matrix.LocRotScale(None,__import__('mathutils').Quaternion((q[3],q[0],q[1],q[2])),None);S.sat.matrix_world=Rm@Matrix.Translation(-Vector(com));bpy.context.view_layer.update()
        env=1-ramp(t,13.2,14.9)                                  # the finished knot lets go just before the loop starts again
        for k,P in enumerate(path):
            n=int(max(t,1.0)*FPS_);j=(i-np.arange(0,n+1,4)[::-1])%NQ;age=np.arange(0,n+1,4)[::-1]/FPS_;born=t-age;A=.95*np.exp(-age/.16)+.55*np.exp(-age/.55)+.30*env*(born>=0)*np.clip(born/.4,0,1);A*=np.clip((max(t,1.)-age)/.25,0,1)
            w_=np.exp(-age/.12)[:,None];C=TINT[k][None]*(1-w_)+np.array((1,.95,.88))[None]*w_;S.lines(f'Thread {k}',P[j][None],C[None],A[None],.0019,2.2)
    sc.cycles.sample_clamp_direct=6
    print([o.name for o in S.sat.children_recursive if not o.hide_render and o.type=='MESH' and not o.name.startswith(('Cell','Busbar','Bypass','Inter'))][:80],flush=True)
    dump('events',dict(flips=[float(x-SH) for x in Z['flips']]))
    for i in R(N):pose(i/30);render(sc,f'{OUT}/{i:05d}.jpg')
if WHAT in('power','unbuild'):
    import film as M
if WHAT=='unbuild':
    F=M.Film();sc=F.sc;setup(sc,True);N=384;TF=M.T['wake']+1.9;F.pose(TF);H=(0,0,-1.)
    # part groups drift out in order, each with its own direction and delay, and all come home at once. Beats of .5333 s
    OUTT=dict(dpanels=(1.0,2.6),hinge=(1.5,2.4),panels=(1.9,3.0),rails=(3.1,3.2),plates=(3.9,3.0),payload=(4.4,3.2),base=(4.7,2.8));SNAP=(9.86,10.667);BOARDZ={'BATT':-9.5,'EPS05':-4.6,'OBC2':.3,'CONN':5.2,'DANT':1.5}
    K_=[(o,m.copy(),c.copy(),g) for g,it in F.grp.items() for o,m,c in it];BM={nm:F.b[nm]['root'].matrix_world.copy() for nm in list(F.b)};PM={nm:[(o,o.matrix_basis.copy(),b) for o,_,b,_ in F.b[nm]['parts']] for nm in F.b}
    import random
    zs=sorted({round(c.z,1) for _,_,c,g in K_ if g in('plates','payload')})
    def back(t):
        q=min(max((t-SNAP[0])/(SNAP[1]-SNAP[0]),0),1);return 1-q**3.2                                 # accelerates all the way in, stops dead
    def pose(t):
        F.pose(TF);k=back(t);fl=ramp(t,3,7)*k;rn=random.Random(3)
        for o,m,c,g in K_:
            a,d=OUTT[g];ax=0 if abs(c.x)>abs(c.y) else 1;n=Vector((math.copysign(1,c.x),0,0)) if ax==0 else Vector((0,math.copysign(1,c.y),0));fi=(ax*2+(c[ax]>0))*.16;r=random.Random(o.name.split('.')[0]+g).random()
            if g in('dpanels',):v=n*24;j=fi;tilt=(n.cross(up),.10)
            elif g=='hinge':v=n*17+up*-6;j=fi;tilt=None
            elif g=='panels':v=n*13.5;j=fi;tilt=None
            elif g=='rails':q=Vector((c.x,c.y,0));v=(q.normalized() if q.length>.5 else Vector((1,0,0)))*7.;j=.12*(c.x>0)+.24*(c.y>0);tilt=None
            elif g=='base':v=up*-13;j=0;tilt=None
            else:v=up*(c.z+1)*.62;j=.05*abs(c.z)/4;tilt=None
            e=ramp(t,a+j,a+j+d)*k;w=v*e*(1+.025*math.sin(t*1.5+fi*9))
            o.matrix_world=Matrix.Translation(w)@m;o.hide_render=False
        for nm in F.b:
            if nm=='BACK':
                e=ramp(t,3.6,6.6)*k;F.b[nm]['root'].matrix_world=Matrix.Translation(Vector((-9.5,0,-9))*e)@BM[nm]
            else:
                e=ramp(t,4.3,7.2)*k;F.b[nm]['root'].matrix_world=Matrix.Translation(up*(BOARDZ[nm]-6 if nm!='DANT' else 16.5)*e)@BM[nm]
                lift=ramp(t,5.9,8.6)*k
                for i,(o,mb,bot) in enumerate(PM[nm]):r=random.Random(nm+str(i)).random();o.matrix_basis=Matrix.Translation((0,0,(-1 if bot else 1)*(.5+1.5*r)*lift))@mb
        for o,cu,a,b in F.wires:
            e=1-ramp(t,3.0,5.2)*k if t<9 else 1-min(1,k*4);cu.bevel_factor_end=max(e,.0);o.hide_render=e<.01
        hit=math.exp(-max(0,t-SNAP[1])*2.4)*(t>=SNAP[1]);lit=max(ramp(t,6.4,7.6)*(t<SNAP[1])*k,0)
        for nm in F.b:
            for q in(' top',' bottom'):F.pulse[nm+q][0].default_value=max(0,t-6.4)*24;F.pulse[nm+q][1].default_value=.95*lit
        # camera: a slow orbit that ends exactly where it began; steps back to hold the cloud of parts, and in again with the snap
        A=math.radians(40+90*(.30*t/12.8+.70*sm((t-1.6)/6.0)));w=ramp(t,.8,6.2)*(1-ramp(t,9.4,11.0));el=math.radians(lerp(9,17,w));d=lerp(96,144,w)*(1-.035*hit);g=Vector((0,0,lerp(1.2,1.5,w)));o=Vector((math.cos(el)*math.cos(A),math.cos(el)*math.sin(A),math.sin(el)));p=g+o*d;f=-o;r=f.cross(up).normalized();u=r.cross(f)
        F.cam.matrix_world=Matrix.Translation(p)@Matrix((r,u,-f)).transposed().to_4x4();c=F.cam.data;c.lens=60;c.shift_y=.045;c.dof.focus_distance=d;c.dof.aperture_fstop=14
        ff=Vector((f.x,f.y,0)).normalized();q=lerp(1,1.35,w);z=Vector((0,0,0))
        F._light('key',z+(-r*42-ff*14+up*24)*q,z,62000*q*q*(1+.25*w),20);F._light('rim',z+(r*40+ff*30+up*14)*q,z,(230000+260000*hit)*q*q,7);F._light('fill',z+(-ff*50+up*6+r*20)*q,z,26000*q*q*(1+.7*w),30);F._light('rim2',z+(-r*36+ff*34+up*10)*q,z,(210000+260000*hit)*q*q,7)
        sw=lerp(-46,46,((t-10.667)/2.0)) if t>10.6 else -60;F._light('strip',z+r*sw-ff*40+up*4,z,60000*(1-ramp(t,12.3,12.75)) if t>10.6 and t<12.76 else 0,7);F._light('sweep',(0,0,200),z,0,1)
        for l in F.L.values():l.data.energy*=1
        bpy.context.view_layer.update()
    for e in F.edge.values():e.hide_render=True
    dump('events',dict(out={k:v[0] for k,v in OUTT.items()},snap=SNAP[1]))
    if os.environ.get('HOLD'):                                   # a second longer on the title: the last turn, from 11.0 s, slows in the middle and still meets the opening
        def late(i):h=84/30;u=(i-330)/84;return 11.+(u**3-2*u*u+u)*h+(3*u*u-2*u**3)*1.8+(u**3-u*u)*h
        for i in range(330,414):pose(late(i));[setattr(e,'hide_render',True) for e in F.edge.values()];render(sc,f'{OUT}/{i:05d}.jpg')
        R=lambda n:()
    for i in R(N):pose(i/30);[setattr(e,'hide_render',True) for e in F.edge.values()];render(sc,f'{OUT}/{i:05d}.jpg')
if WHAT=='power':
    # A line of light runs through the real parts, spread apart so the camera can fly between them. Order is the electrical one:
    # solar cells -> EPS (harvests and charges) -> battery -> back up through the EPS to the OBC -> antenna board -> radio
    F=M.Film();sc=F.sc;setup(sc,True);N=542;BAR=128/60;F.pose(M.T['wake']+1.9)
    Zb=dict(BATT=0.,EPS05=10.,OBC2=20.,DANT=30.);LIT=dict(EPS05=2*BAR,BATT=3*BAR,OBC2=4*BAR,DANT=5*BAR);t_out=6*BAR
    for o in bpy.data.objects:
        if o.type in('MESH','CURVE'):o.hide_render=True
    pan=[]                                                       # one body panel with its cells, moved to stand beside the boards
    for o,m,c in F.grp['panels']:
        if abs(c.x)>abs(c.y) and c.x<0:pan.append((o,m,c))
    pc=sum((c for _,_,c in pan),Vector())/len(pan);PX=-36.;PZ=21.
    for o,m,c in pan:o.matrix_world=Matrix.Translation((PX,0,PZ))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation(-Vector((pc.x,pc.y,0)))@m;o.hide_render=False
    bpy.context.view_layer.update()
    bb=[o.matrix_world@Vector(v) for o,_,_ in pan for v in o.bound_box];zlo,zhi,xhi=min(v.z for v in bb),max(v.z for v in bb),max(v.x for v in bb);print('panel',zlo,zhi,xhi,len(pan),flush=True)
    for nm in Zb:
        F.b[nm]['root'].matrix_world=Matrix.Translation((0,0,Zb[nm]))@M.R2
        for o in F.b[nm]['root'].children_recursive:o.hide_render=o.name.startswith('edge')
    bpy.context.view_layer.update();hw=lambda nm:F.b[nm]['root'].matrix_world@F.b[nm]['hero']
    h={nm:hw(nm) for nm in Zb};edge=-5.6                          # backplane side
    # the path, as (time, point): arrival times sit on the bar lines
    X0=xhi+.12;e1=h['EPS05'];b1=h['BATT'];o1=h['OBC2'];d1=h['DANT']
    WP=[(.55,(X0,0,zhi-1.5)),(1.35,(X0,0,PZ)),(2.35,(X0,0,zlo+1.2)),(2.85,(X0+4.5,.2,zlo+.4)),(3.6,(edge-6.5,.9,Zb['EPS05']+2.6)),(LIT['EPS05'],tuple(e1+Vector((0,0,.12)))),(LIT['EPS05']+.75,(edge-.5,-1.2,Zb['EPS05']+.5)),(LIT['EPS05']+1.35,(edge-.9,-1.5,5.)),(LIT['BATT']-.3,(edge+1.4,-1.0,Zb['BATT']+1.0)),(LIT['BATT'],tuple(b1+Vector((0,0,.12)))),(LIT['BATT']+.65,(edge-.2,1.6,Zb['BATT']+1.2)),(LIT['BATT']+1.25,(edge-1.3,1.8,10.4)),(LIT['OBC2']-.35,(edge+.6,1.2,Zb['OBC2']+1.3)),(LIT['OBC2'],tuple(o1+Vector((0,0,.12)))),(LIT['OBC2']+.8,(4.6,3.0,Zb['OBC2']+1.6)),(LIT['OBC2']+1.4,(5.2,3.4,25.5)),(LIT['DANT']-.3,(3.6,2.4,Zb['DANT']+1.3)),(LIT['DANT'],tuple(d1+Vector((0,0,.12))))]
    P=M.Keys(WP);TA,TZ=WP[0][0],WP[-1][0];NS=520
    def curve(n,w,col,em):
        cu=bpy.data.curves.new(n,'CURVE');cu.dimensions='3D';cu.bevel_depth=w;cu.bevel_resolution=2;cu.use_fill_caps=True;m=F._mat(n,col,0,.5,em);cu.materials.append(m);o=bpy.data.objects.new(n,cu);sc.collection.objects.link(o);return o,cu,next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED')
    pts=[P(TA+(TZ-TA)*k/NS) for k in range(NS+1)]
    thread,tc,tm=curve('thread',.030,(1,.62,.30),1.2);sp=tc.splines.new('POLY');sp.points.add(NS)
    for q,v in zip(sp.points,pts):q.co=(*v,1)
    head,hc_,hm=curve('head',.060,(1,.90,.74),11);sp=hc_.splines.new('POLY');sp.points.add(27)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=.15);spark=bpy.context.object;spark.data.materials.append(F._mat('spark',(1,.95,.86),0,.5,26))
    gl=bpy.data.lights.new('spark light','POINT');gl.color=(1,.74,.46);gl.shadow_soft_size=.4;go=bpy.data.objects.new('spark light',gl);sc.collection.objects.link(go)
    rings=[]
    for i in range(6):
        o,cu,pm=curve(f'ring{i}',.02,(1,.62,.34),4);sp=cu.splines.new('POLY');sp.points.add(127);sp.use_cyclic_u=True
        for k,q in enumerate(sp.points):a=2*math.pi*k/128;q.co=(math.cos(a),math.sin(a),0,1)
        rings.append((o,cu,pm))
    busbar=[o for o,_,_ in pan if o.name.startswith(('Busbar','Interconnect'))]
    # camera: angle, height, distance around the light, eased between beats so it always leads into the next board
    CK=[(0,-20,6,17,0),(1.2,-9,5,14.5,0),(2.3,-10,14,17,0),(3.3,-32,27,19,.2),(LIT['EPS05'],-52,36,14.5,.5),(LIT['EPS05']+1.0,-74,24,15.5,.35),(LIT['BATT'],-96,38,15,.5),(LIT['BATT']+1.1,-122,20,16.5,.3),(LIT['OBC2'],-146,38,14.5,.5),(LIT['OBC2']+1.1,-168,22,16.5,.35),(LIT['DANT'],-190,36,16.5,.6),(LIT['DANT']+1.0,-203,30,19,.8),(t_out,-214,27,40,1),(t_out+1.7,-228,25,70,1),(18.2,-243,24,76,1)]
    CS=M.Keys([(q[0],(math.radians(q[1]),math.radians(q[2]),math.log(q[3]))) for q in CK]);CW=M.Keys([(q[0],(q[4],0,0)) for q in CK]);wt=[math.exp(-.5*(i/4)**2) for i in range(-10,11)];sW=sum(wt)
    near=lambda t:min(Zb,key=lambda n:abs(LIT[n]-t))
    def aim(t):                                                  # follow the light, leaning toward the middle of the board it is on
        q=P(min(max(t,TA),TZ));nm=near(t);c=Vector((0,0,Zb[nm]))
        return q.lerp(Vector((h[nm].x*.55,h[nm].y*.55,Zb[nm])),CW(t)[0]*.8)
    def cam(t):
        a=Vector((0,0,0));g=Vector((0,0,0))
        for i,q in zip(range(-10,11),wt):T_=min(max(t+i*.05,0),18.1);a+=CS(T_)*q;g+=aim(T_)*q
        A,E,L=a/sW;g=g/sW;k=ramp(t,LIT['DANT']+.7,t_out+1.5);g=g.lerp(Vector((0,0,15.5)),k);d=math.exp(L);o=Vector((math.cos(E)*math.cos(A),math.cos(E)*math.sin(A),math.sin(E)));p=g+o*d;f=-o;r=f.cross(up).normalized();u=r.cross(f)
        F.cam.matrix_world=Matrix.Translation(p)@Matrix((r,u,-f)).transposed().to_4x4();c=F.cam.data;c.lens=45;c.shift_y=.03+.03*k;c.dof.use_dof=True;c.dof.focus_distance=d;c.dof.aperture_fstop=.0225/lerp(.12,.06,k);return g,d,f,r,k
    def pose(t):
        g,d,f,r,k=cam(t);out=ramp(t,17.7,18.06);n=min(max((t-TA)/(TZ-TA),0),1);on=t>=TA
        thread.hide_render=not on;tc.bevel_factor_end=max(n,.001);hv=on and t<=TZ+.02;head.hide_render=spark.hide_render=go.hide_render=not hv;gl.energy=26 if hv else 0
        tm.inputs['Emission Strength'].default_value=1.2*(1-out)*(1+1.8*k)
        if hv:
            for j,q in enumerate(hc_.splines[0].points):q.co=(*P(max(TA,t-.30*(1-j/27))),1);q.radius=(j/27)**1.3
            spark.location=go.location=P(t);s_=.8+.2*math.sin(t*23);spark.scale=(s_,s_,s_);go.location+=Vector((0,0,.35))
        for nm in Zb:
            x=t-LIT[nm];l=ramp(x,-.03,.22)*(1-out);past=ramp(x,2.0,3.0)*(1-ramp(t,t_out-.3,t_out+.3));be=(t%(BAR/4))/(BAR/4);kick=math.exp(-be*3)
            for q in(' top',' bottom'):F.pulse[nm+q][0].default_value=max(0,24*x+3*math.floor(max(0,x)/(BAR/4)));F.pulse[nm+q][1].default_value=l*(.60+.12*kick+.9*math.exp(-max(0,x)*3)+.7*math.exp(-abs(t-t_out)*2.2)*(t>=t_out))*(1-.35*past)*(1+1.1*ramp(t,t_out-.1,t_out+.9))
            F.edge[nm].hide_render=l<.02
        for q in F.edgem.node_tree.nodes:
            if q.type=='BSDF_PRINCIPLED':q.inputs['Emission Strength'].default_value=8*(1-out)
        for i,(o,cu,pm) in enumerate(rings):
            x=(t-(t_out-.02+i*BAR/2))/3.0;o.hide_render=not 0<x<1
            if 0<x<1:q=1.+34*(1-(1-x)**1.5);o.scale=(q,q,q);o.location=(d1.x,d1.y,Zb['DANT']+1.2+6*x);cu.bevel_depth=.05/q*(1+2.5*x);pm.inputs['Emission Strength'].default_value=5*(1-x)**1.2*(1-out)
        # light: sunlight pours over the panel first, then travels with the camera
        c=g;q=max(1,d/21)**.97;sun=(1-ramp(t,2.3,3.5));bo=ramp(t,-.45,.45)*(1-out);near_=1-.45*ramp(t,3,4)*(1-k);ff=Vector((f.x,f.y,0)).normalized();w=lerp(-9,12,min(1,t/2.6))
        F._light('strip',Vector((PX,0,PZ))-ff*13+up*w+r*3,Vector((PX,0,PZ+w*.35)),2300*sun*bo+.02,5.);F.L['strip'].data.color=(1,.80,.55)
        F._light('key',c+(-r*8+ff*9+up*12)*q,c,1300*bo*near_*q*q,7*q);F._light('rim',c+(r*9+ff*8+up*4)*q,c,470*bo*q*q*(1+1.4*k),1.6*q);F._light('fill',c+(-ff*13+up*7-r*2)*q,c,260*bo*near_*q*q*(1+.8*k),9*q)
        for e in('rim2','sweep'):F._light(e,(0,0,300),(0,0,0),0,1)
        F.skyv.inputs[1].default_value=.85*(1-out);F.skyv.inputs[2].default_value=.22*(1-out);bpy.context.view_layer.update()
    dump('events',dict(lit=LIT,out=t_out,start=TA));HE={}
    for i in R(N):pose(i/30);render(sc,f'{OUT}/{i:05d}.jpg')
print('ALLDONE')
