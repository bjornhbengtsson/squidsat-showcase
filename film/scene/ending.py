# Deployment and downlink, in the order the SmallSat paper gives (section 2.7): antennas, then panels, then the Vitals
# beacon until the ground acknowledges. pose(t), t in film seconds. Before 62.6 s it reuses the deploy shot's own camera.
#   blender -b -P ending.py -- --stills 65.2,67.4,71.0 --pct 75 --samples 32 --out out
import bpy,sys,os,math,argparse,numpy as np
from mathutils import Matrix,Vector
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
if '--' in sys.argv:sys.argv=[__file__]+sys.argv[sys.argv.index('--')+1:]
import board_scene as B,luminosity as LM
from bisect import bisect_right
def ease(x):x=min(max(x,0),1);return x*x*x*(x*(6*x-15)+10)
def ramp(t,a,b):return ease((t-a)/(b-a))
T=dict(uncurl=56.4,panels=59.0,tx=65.4,ground=67.4,ack=68.4,fade=71.6,end=72.6)
FR=lambda t:72+(min(t,63.6)-46.6)*30      # film time -> frame of the deploy shot, which starts 2.4 s in
SHIFT=12.0                         # the release keeps the original's wait and ends in the dark, so everything here plays 12 s later in the film than this file's own clock
# After the station's window frame has covered the lens: black, stars appear one by one, SquidSat glides in from the lower left and
# the camera goes with it, tilting down until Earth rises. Then the antennas.
DARK,GLIDE,SETTLE,OUT=48.4,50.3,57.9,62.6
REF=71.0                            # moment the free tumble passes through the attitude the glass view and the camera were built around
PHY=np.load(HERE+'/deploy.npz')     # antennas, panels and the body's reaction, integrated by deploy_physics.py
QUARTER=1.73                       # quarter wave at 433 MHz = 17.3 cm; 1 unit = 10 cm
LAST=110.6                          # back to this view after the science: Luminosity's board is still out, one last pulse, then the final orbit
# Final orbit: the camera swings left until the station is gone and Earth lies beneath, then sinks below SquidSat and looks up past
# it, so only deep space is left. It holds, still drifting, and fades to black.
PAN,SET,FADE,BLACK=112.2,126.4,130.8,134.4
RE,ZC=6371,-6791                   # Earth, 1 unit = 1 km here: SquidSat is 421 km up
# Downlink geometry. Four quarter-wave arms fed 90 degrees apart (a turnstile) radiate almost everywhere, so there is no beam:
# the cone is the part of that sphere that reaches ground which can see SquidSat at least MASK degrees above its horizon.
#   half-angle at the satellite  eta = asin(cos(MASK) RE/(RE+h)) = 67.5 deg;  footprint radius = RE (90-MASK-eta) = 1390 km
MASK=10
RINGS=((MASK,18),(36,7))          # traces: (elevation at which they reach the ground, how many)
class Ending:
    def __init__(s):
        bpy.ops.wm.open_mainfile(filepath=HERE+'/satellite.blend');sc=s.sc=bpy.context.scene;sc.frame_set(582);bpy.context.view_layer.update()
        for im in bpy.data.images:
            if 'earth' in im.name:im.filepath=HERE+'/tex/earth_patch.jpg';im.reload()
        s.sat=next(o for o in bpy.data.objects if o.name.startswith('SquidSat') and o.type=='EMPTY');s.M=s.sat.matrix_world.copy()
        s.lm=LM.setup(s.sat);LM.extend(s.lm,0);s.out=False
        import patch;patch.add_to_body(s.sat)                                    # patch antennas on the bottom unit's sides instead of solar cells
        for o in s.sat.children_recursive:
            n=o.name.lower()
            if any(k in n for k in('burn','inserts','ant ','antboard','face','door','lid -')) and 'pcb 3' not in n:o.hide_render=True
        root,_=B.add_board('DANT',(.0060,.0060,.0075));root.parent=s.sat;root.matrix_basis=Matrix.Translation((0,0,1.6+.008))@Matrix.Scale(.1,4)@Matrix.Rotation(math.pi/2,4,'Z')
        for m in bpy.data.materials:
            if m.use_nodes and 'Current level' in m.node_tree.nodes:m.node_tree.nodes['Current level'].outputs[0].default_value=0
        for o in root.children_recursive:
            if o.type=='MESH' and max(o.dimensions)>9:                       # printed antenna frame: Tough 2000 grey
                pass
        def mat(n,c,metal,rough,em=0):
            m=bpy.data.materials.new(n);m.use_nodes=True;p=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=em;return m
        niti=mat('nitinol',(.95,.88,.78),.7,.28,.10);s.ant=[]
        for k in range(4):
            cu=bpy.data.curves.new('antenna','CURVE');cu.dimensions='3D';cu.bevel_depth=.015;cu.bevel_resolution=4;sp=cu.splines.new('POLY');sp.points.add(63);cu.materials.append(niti);o=bpy.data.objects.new('Antenna %d'%(k+1),cu);sc.collection.objects.link(o);o.parent=s.sat;s.ant.append(sp)
        # downlink: faint traces filling the coverage cone, soft pulses leaving as one spherical front. Camera-facing
        # meshes rebuilt each frame, with colour and opacity stored per vertex so every edge fades out.
        def soft(n):
            m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes.new;at=N('ShaderNodeVertexColor');at.layer_name='Col';e=N('ShaderNodeEmission');e.inputs[1].default_value=1.25;tr=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');ou=N('ShaderNodeOutputMaterial')
            t.links.new(at.outputs['Color'],e.inputs[0]);t.links.new(at.outputs['Alpha'],mx.inputs[0]);t.links.new(tr.outputs[0],mx.inputs[1]);t.links.new(e.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],ou.inputs[0]);m.surface_render_method='BLENDED' if hasattr(m,'surface_render_method') else None;return m
        def grid(n,a,b,k=1):
            me=bpy.data.meshes.new(n);me.from_pydata([(0,0,0)]*(a*b*k),[],[tuple(q+l*a*b for q in(x*b+y,x*b+y+1,(x+1)*b+y+1,(x+1)*b+y)) for l in range(k) for x in range(a-1) for y in range(b-1)]);me.color_attributes.new('Col','FLOAT_COLOR','POINT');me.materials.append(soft(n));o=bpy.data.objects.new(n,me);o.visible_shadow=False;sc.collection.objects.link(o);return o
        s.NT,s.NA,s.NB=1+sum(n for _,n in RINGS),170,9;s.line=grid('Downlink',s.NA,s.NB,s.NT);sc.cycles.transparent_max_bounces=64;s.spot=grid('Ground station',25,25)
        cam=s.cam0=sc.camera;cd=cam.data.copy();cd.animation_data_clear();s.cam=bpy.data.objects.new('Ending cam',cd);sc.collection.objects.link(s.cam);cd.shift_x=cd.shift_y=0;cd.dof.use_dof=False
        # take over everything the old follow shot animated, so nothing changes hands part-way
        for n in('Plate p','Plate q'):bpy.data.objects.remove(bpy.data.objects[n])       # the old footage backdrop
        s.Mf=s.sat.matrix_world.copy();s.sat.animation_data_clear();s._hinges();s.sat.rotation_mode='QUATERNION'
        for n,v in(('Sun',4.92),('Footage fill',0)):l=bpy.data.objects[n].data;l.animation_data_clear();l.energy=v
        s.mp=bpy.data.materials['Earth'].node_tree.nodes['Ground track'];s.map0=Vector(s.mp.inputs['Location'].default_value);bpy.data.materials['Earth'].node_tree.animation_data_clear()
        cm=cam.matrix_world.copy();s.P0=cm.translation.copy();s.R0=cm.to_3x3();s.L0=cam.data.lens;s.F0=-(s.R0@Vector((0,0,1)));s.mid=s.Mf@Vector((0,0,-.3))
        s.src=s.sat.matrix_world@Vector((0,0,1.66));x,y=-.285,-.205                      # where the ground station sits in the closing frame (fractions of its width)
        s.c1=s._end(1);ray=(s.c1.to_3x3()@Vector((x*36/s.L0,y*36/s.L0,-1))).normalized();c=Vector((0,0,ZC));oc=s.c1.translation-c;b=oc.dot(ray)
        s.gnd=s.c1.translation+ray*(-b-math.sqrt(b*b-(oc.length_squared-RE*RE)));
        o=np.array(s.src);C=np.array([0,0,ZC],float);up=o-C;H=np.linalg.norm(up);up/=H;a=np.cross(up,[0,1,0]);a/=np.linalg.norm(a);bb=np.cross(up,a);G=[np.array(s.gnd)]
        for k,(el,n) in enumerate(RINGS):
            e=math.radians(el);lam=math.pi/2-e-math.asin(math.cos(e)*RE/H)
            for p in(np.arange(n)+.5*k)/n*2*math.pi:G.append(C+RE*(math.cos(lam)*up+math.sin(lam)*(math.cos(p)*a+math.sin(p)*bb)))
        G=np.array(G)-o;s.R=np.linalg.norm(G,axis=1);s.D=G/s.R[:,None];s.O=np.repeat(o[None],len(G),0)                 # trace 0 goes to the ground station
        ax=np.array(s.M.to_3x3()@Vector((0,0,1)));ax/=np.linalg.norm(ax);s.gain=np.sqrt((1+(s.D@ax)**2)/2)      # field of an ideal turnstile about SquidSat's long axis
        s._clear()
    def _end(s,u):          # closing camera: the deploy shot's last frame, easing back a little so SquidSat stays whole
        mid=s.sat.matrix_world@Vector((0,0,-.3));r=s.R0@Vector((1,0,0));back=s.P0-s.F0*2.2*u+r*.9*u
        R=s.R0.copy();return Matrix.Translation(back)@R.to_4x4()
    def _clear(s):
        # The body shadows part of the pattern. Start each trace on whichever antenna arm gives it a path that never touches
        # SquidSat, on screen or in space; a direction with no such path is in shadow and is left out.
        s.pose(67.9,line=False);M=np.array(s.sat.matrix_world);arms=[]
        hid=[o for o in s.sc.objects if o.name.startswith('Antenna') and o.type=='CURVE']
        for o in hid:o.hide_viewport=True
        for o in s.sc.objects:                                                   # backdrop planes and the signal itself are not obstacles
            if o.type=='MESH' and o.name.startswith(('Plate','Downlink','Ground station')):o.hide_viewport=True;hid.append(o)
        bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();W,Hh=320,180;masks=[]
        cams=[np.array(s._end(u)) for u in(.05,1)]
        for m in cams:
            k=np.zeros((Hh,W),np.uint8)
            for y in range(Hh):
                for x in range(W):
                    d=m[:3,:3]@np.array([(x+.5-W/2)/W*36/s.L0,-(y+.5-Hh/2)/W*36/s.L0,-1]);h=s.sc.ray_cast(dg,Vector(m[:3,3]),Vector(d).normalized(),distance=30)
                    k[y,x]=h[0]
            q=np.pad(k,2);masks.append(np.max([q[i:i+Hh,j:j+W] for i in range(5) for j in range(5)],0))       # grown by 2 pixels (same as a 5x5 dilate), without needing OpenCV inside Blender
        for o in hid:o.hide_viewport=False
        cand=[(M@np.array([math.cos(a)*q,math.sin(a)*q,1.655,1]))[:3] for a in(0,1.5*math.pi) for q in(2.15,1.9,1.65,1.4,1.15)]          # the two arms on the Earth side
        keep=[]
        for j in range(s.NT):
            tgt=s.O[j]+s.D[j]*s.R[j];best=None
            for c in cand:
                v=tgt-c;R=np.linalg.norm(v);v/=R;bad=0
                for m,k in zip(cams,masks):
                    o=m[:3,3];D0=np.linalg.norm(c-o);g=np.linspace(0,1,300)*R/(R+D0);P=c+(D0*g/(1-g))[:,None]*v;q=(P-o)@m[:3,:3];z=-q[:,2];ok=z>.5
                    X=((q[:,0]/np.where(ok,z,1)*s.L0/36+.5)*W).astype(int);Y=(Hh/2-q[:,1]/np.where(ok,z,1)*s.L0/36*W).astype(int);inn=ok&(X>=0)&(X<W)&(Y>=0)&(Y<Hh);bad+=k[Y[inn],X[inn]].sum()
                if bad==0:best=(c,v,R);use=len([1 for x in keep if np.allclose(x,c)]);keep.append(c) if use<2 else None
                if best is not None and use<2:break
            if best is None:s.gain[j]=0
            else:s.O[j],s.D[j],s.R[j]=best
        Mi=np.linalg.inv(np.array(s.sat.matrix_world));s.tgt=s.O+s.D*s.R[:,None];s.Ol=(np.c_[s.O,np.ones(len(s.O))]@Mi.T)[:,:3]
        print('traces kept',int((s.gain>0).sum()),'of',s.NT,'ground station',s.gain[0]>0)
    def _hermite(s,ks,x):
        t=[k[0] for k in ks];v=[Vector(k[1]) for k in ks]
        if x<=t[0]:return v[0]
        if x>=t[-1]:return v[-1]
        i=bisect_right(t,x)-1;h=t[i+1]-t[i];u=(x-t[i])/h
        def tan(j):
            if j in(0,len(t)-1):return v[0]*0
            a,b=(v[j]-v[j-1])/(t[j]-t[j-1]),(v[j+1]-v[j])/(t[j+1]-t[j]);return Vector([0 if p*q<=0 else 2*p*q/(p+q) for p,q in zip(a,b)])
        return v[i]*(2*u**3-3*u*u+1)+tan(i)*h*(u**3-2*u*u+u)+v[i+1]*(3*u*u-2*u**3)+tan(i+1)*h*(u**3-u*u)
    def _hinges(s):         # stowed and open angle of each panel hinge, then the old hand-made motion goes
        s.piv=[o for o in bpy.data.objects if o.name.startswith('Hinge pivot')];v=[]
        for f in(250,582):s.sc.frame_set(f);bpy.context.view_layer.update();v.append([tuple(o.rotation_axis_angle) for o in s.piv])
        s.pva=[(np.array(a),np.array(b)) for a,b in zip(*v)]
        for o in s.piv:o.animation_data_clear();o.rotation_mode='AXIS_ANGLE'
        a=PHY['att'];s.att=a;s.an=np.arange(len(PHY['ant']))/240*float(PHY['slow'][0])
    def _panels(s,t):
        P=PHY['panel'];k=min(max(int((t-T['panels'])/.005),0),len(P)-1)
        for o,(a,b),u in zip(s.piv,s.pva,P[k]):o.rotation_axis_angle=(float(a[0]+(b[0]-a[0])*u),*a[1:])
    def _att(s,x):          # attitude and offset at x seconds after the panels let go
        a=s.att;i=min(max(int(np.searchsorted(a[:,0],x)),1),len(a)-1);f=(x-a[i-1,0])/(a[i,0]-a[i-1,0]);q=lambda r:Matrix.Identity(3).to_quaternion().__class__((r[4],r[1],r[2],r[3]));return q(a[i-1]).slerp(q(a[i]),min(max(f,0),1)),Vector(a[i-1,5:]*(1-f)+a[i,5:]*f)*10
    def _drift(s,t):        # free tumble the whole time: nothing outside touches SquidSat, so its momentum never changes
        late=t>=106;x=t-T['panels'] if not late else t-(LAST-1)+30;x0=REF-T['panels'] if not late else 30
        q0,c0=s._att(x0);q,c=s._att(x);L0,R0,_=s.Mf.decompose();G=R0@q0.inverted();cm=L0-(R0@c0)
        s.sat.matrix_world=Matrix.Translation(cm+(G@q)@c)@(G@q).to_matrix().to_4x4();t=min(t,72)
        g=min(t,60)-63.6+(0 if t<60 else (min(t,66)-60)*.65+max(0,t-66)*.3);s.mp.inputs['Location'].default_value=s.map0+Vector((.0021,-.0042,0))*g
    def _open(s,t):
        F=s.F0;Q=s.P0+F*((s.mid-s.P0).dot(F));r=(Q-s.P0).length;az1,el1=math.atan2(F.y,F.x),math.asin(F.z);ez=lambda a,b:(lambda x:x*x*(3-2*x))(min(max((t-a)/(b-a),0),1))
        az=az1+math.radians(26)*(1-ez(GLIDE,OUT));el=el1+math.radians(22)*(1-ez(GLIDE+.6,SETTLE+1.2));f=Vector((math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)))
        dl=F.to_track_quat('-Z','Y').inverted()@s.R0.to_quaternion();q=f.to_track_quat('-Z','Y')@dl
        x=min(max((t-GLIDE)/(SETTLE-GLIDE),0),1);k=(1-x)**1.9;sx,sy=-1.02*k,-.30*k                 # where SquidSat sits on screen: steady glide in, then the camera matches it
        s.cam.matrix_world=Matrix.Translation(Q-q@Vector((sx*r,sy*r,-r)))@q.to_matrix().to_4x4()
    def _final(s,t,ti=None):
        sc=s.sc
        if not hasattr(s,'tw'):
            w=sc.world.node_tree;bg=w.nodes['Background'];im=w.nodes.new('ShaderNodeTexEnvironment');im.image=bpy.data.images.load(HERE+'/sky.png');s.bg0=(tuple(bg.inputs[0].default_value),bg.inputs[1].default_value);w.links.new(im.outputs[0],bg.inputs[0]);s.bg=bg;w_=sc.world;w_.cycles.sampling_method='NONE'      # the sky is a backdrop here, not a light
            l=bpy.data.lights.new('Earthshine','SUN');l.color=(.45,.65,1);l.angle=1.6;s.shine=bpy.data.objects.new('Earthshine',l);sc.collection.objects.link(s.shine);s.shine.rotation_euler=(math.pi,0,0)      # light from the lit Earth below
            g=np.random.default_rng(11);n=420;az=np.radians(g.uniform(-5,110,n));el=np.radians(g.uniform(-22,60,n));D=np.stack([np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)],1);u=np.cross(D,[0,0,1]);u/=np.linalg.norm(u,axis=1)[:,None];v=np.cross(D,u);m=np.minimum(.30+g.pareto(2.0,n)*.22,1);k=(30+26*m)[:,None]
            q=np.array([(0,0)]+[(math.cos(a),math.sin(a)) for a in np.arange(8)*math.pi/4]);R=30000;V=(D[:,None]*R+(q[None,:,:1]*u[:,None]+q[None,:,1:]*v[:,None])*k[:,None]);me=bpy.data.meshes.new('Twinkle');me.from_pydata(V.reshape(-1,3).tolist(),[],[(i*9,i*9+1+j,i*9+1+(j+1)%8) for i in range(n) for j in range(8)]);me.color_attributes.new('Col','FLOAT_COLOR','POINT');tm=s.line.data.materials[0].copy();tm.cycles.emission_sampling='NONE';me.materials.append(tm);o=s.tw=bpy.data.objects.new('Twinkle',me);o.visible_shadow=False;sc.collection.objects.link(o)
            s.twp=(m,g.uniform(.5,1.35,n),g.uniform(0,6.28,n),g.uniform(1.6,3.1,n),np.where(g.random(n)[:,None]<.4,[.72,.82,1],np.where(g.random(n)[:,None]<.6,[1,1,1],[1,.84,.66])))
        k=ramp(t,PAN+6,SET);pop=None
        if ti is not None:                                                                # opening: each star pops on in its own moment, then they sink back as bright Earth rises
            n=len(s.twp[0]);t0=DARK+.25+1.9*np.random.default_rng(5).random(n)**.8;x=np.clip((ti-t0)/.22,0,1);pop=x*x*(3-2*x)*(1+.35*np.exp(-np.clip(ti-t0,0,None)*5))*(1-.75*ramp(ti,GLIDE+2.6,SETTLE))
        s.tw.hide_render=k<=0 and pop is None;sh=1.1*k if ti is None else 1.0*(1-ramp(ti,GLIDE+3.5,OUT));s.shine.hide_render=sh<=0;s.bg.inputs[1].default_value=1.15*k;s.shine.data.energy=sh;sc.view_settings.exposure=0 if t<FADE else max(-14,math.log2(max(1e-5,1-ramp(t,FADE,BLACK))))
        if k>0 or pop is not None:                                                                          # barely there: about a tenth of each star's brightness, over 3 to 9 seconds
            m,w,p,w2,c=s.twp;t_=ti if pop is not None else t;a=m*(k if pop is None else pop)*(.66+.065*np.sin(2*math.pi*w*t_*.22+p)+.03*np.sin(w2*t_*.4+2.3*p));C=np.zeros((len(m),9,4),np.float32);C[:,:,:3]=c[:,None];C[:,0,3]=np.clip(a,0,1);s.tw.data.color_attributes['Col'].data.foreach_set('color',C.reshape(-1));s.tw.data.update();s.tw.data.update_tag()
        ks=1-k if ti is None else ramp(ti,GLIDE+2.6,SETTLE)                                # the old point stars are thinner than a pixel and shimmer, so they only show behind bright Earth
        next(q for q in bpy.data.materials['Stars'].node_tree.nodes if q.type=='EMISSION').inputs[1].default_value=ks
        if t<PAN:return
        A=s._end(1);c0=A.translation;R0=A.to_3x3();F=-(R0@Vector((0,0,1)));mid=s.sat.matrix_world@Vector((0,0,-.9));Q0=c0+F*((mid-c0).dot(F));r0=(Q0-c0).length;az0,el0=math.atan2(F.y,F.x),math.asin(F.z)
        x=(t-PAN)/(SET-PAN);u=ease((t-PAN)/9.6);ue=ease((t-PAN-5.4)/(SET-PAN-4.6))                            # swing first, sink second
        az=az0+(math.radians(47)-az0)*u+math.radians(.55)*max(0,t-SET);el=el0+(math.radians(17)-el0)*(.20*u+.80*ue);d=r0+.9*u+.16*max(0,t-SET);f=Vector((math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)));rt=Vector((math.sin(az),-math.cos(az),0));Q=Q0.lerp(mid-rt*1.5+Vector((0,0,.75)),u)      # leaves open space ahead of SquidSat, up and to the left
        tr=lambda f:f.to_track_quat('-Z','Y');q0=F.to_track_quat('-Z','Y');dl=q0.inverted()@R0.to_quaternion();q=tr(f)@dl.slerp(Matrix.Identity(3).to_quaternion(),u)
        s.cam.matrix_world=Matrix.Translation(Q-f*d)@q.to_matrix().to_4x4()
    def pose(s,t,line=True):
        late=t>=106;tf=t
        if late:t=t-LAST+T['tx']
        if late!=s.out:LM.extend(s.lm,1 if late else 0);s.out=late
        s.sc.frame_set(int(FR(t)),subframe=FR(t)%1);early=t<62.6;s.sc.camera=s.cam;s.cam.data.shift_x=0;s._drift(tf-0 if not late else tf)
        if early:s._open(t);s.cam.data.lens=s.L0;s._final(0,t)
        s._panels(t if not late else 72)
        # antennas: the simulated nitinol wire, from its stowed coil to a straight quarter wave with a fast, fading quiver
        for k,sp in enumerate(s.ant):
            x=(t if not late else 72)-T['uncurl']-.016*k;A=PHY['ant'];y=min(max(x,0)/float(PHY['slow'][0])*240,len(A)-1.001);th=A[int(y)]*(1-y%1)+A[int(y)+1]*(y%1);n=len(sp.points);nl=len(th);u=np.linspace(0,nl,n);thi=np.interp(u,np.arange(nl)+.5,th)
            a0=k*math.pi/2;p=Vector((math.cos(a0)*.50,math.sin(a0)*.50,0));ds=QUARTER/(n-1);cur=abs(th[-1])/9.7
            for i in range(n):sp.points[i].co=(p.x,p.y,1.655+.05*math.sin(3*i/n)*cur,1);p+=Vector((math.cos(a0+thi[i]),math.sin(a0+thi[i]),0))*ds
        if not early:s.cam.matrix_world=s._end(1 if late else ease((t-62.6)/9.5) if t<72.1 else 1);s.cam.data.lens=s.L0
        if not early:s._final(tf if late else 0)
        s.line.hide_render=s.spot.hide_render=t<T['tx']-.6 or not line
        if not line:return
        if t<T['tx']-.6:return
        Mw=np.array(s.sat.matrix_world);s.O=(np.c_[s.Ol,np.ones(len(s.Ol))]@Mw.T)[:,:3];v_=s.tgt-s.O;s.R=np.linalg.norm(v_,axis=1);s.D=v_/s.R[:,None]      # feed points turn with SquidSat
        cam=np.array(s.cam.matrix_world.translation);R3=np.array(s.cam.matrix_world.to_3x3());o=s.O[:,None];D0=np.linalg.norm(np.array(s.src)-cam)
        # g = r/(r+D0) runs evenly on screen. It depends only on range r, so a pulse at one g is a sphere centred on the antennas
        ge=s.R/(s.R+D0);f=np.linspace(0,1,s.NA);g=f[None]*ge[:,None];z=D0*g/(1-g);P=o+z[...,None]*s.D[:,None]
        v=P-cam;dep=np.maximum(np.linalg.norm(v,axis=2),1e-3);fwd=-(v@R3[:,2]);near=np.minimum(dep,60+2*g);P=cam+v*(near/dep)[...,None];N=np.cross(v,s.D[:,None]);N/=np.maximum(np.linalg.norm(N,axis=2),1e-6)[...,None]
        u=v/dep[...,None];oc=cam-np.array([0,0,ZC]);b_=u@oc;over=np.clip((RE*RE-(oc@oc-b_*b_))/(RE*60),0,1)*(b_<0)      # 1 where the trace is seen against the ground: needs more colour there to show on cloud
        main=np.zeros(s.NT);main[0]=1;vis=np.clip((fwd-1.5)/5,0,1);vis=vis*vis*(3-2*vis)*np.clip((g-.012)/.10,0,1)           # fades near the lens and at the feed point
        y=np.linspace(-1,1,s.NB);W=near*(.0028+.0018*main)[:,None]*(1+.35*over);V=P[:,:,None]+(y[None,None]*W[...,None])[...,None]*N[:,:,None]
        out=1-(ramp(t,T['tx']+1.7,T['tx']+2.6) if late else ramp(t,T['ack']+1.9,T['ack']+2.9));base=(.015+.022*main)[:,None]*ramp(t,T['tx']-.6,T['tx']+.4)*out*np.ones_like(g);amp=np.zeros_like(g)
        for t0,dr in((T['tx'],1),)+(((T['ack'],-1),) if not late else ()):       # one Vitals beacon down the whole cone, one acknowledgement up a single line (the ground Yagi is narrow)
            h=(t-t0)/1.9
            if -.1<h<1.15:q=h if dr>0 else 1-h;w=np.where((g-q)*dr>0,.016,.075);amp+=(.55*main+(.30*(1-main) if dr>0 else 0))[:,None]*np.exp(-((g-q)/w)**2)*min(1,max(0,h*8))
        k=s.gain[:,None]*vis;base*=k;amp*=k;base*=1+2.2*over
        core=np.exp(-(y/.24)**2);halo=np.exp(-(y/.55)**2)*np.clip(1-abs(y),0,1);A=np.clip(base[...,None]*core+amp[...,None]*(.85*core+.32*halo),0,1)
        C=np.array([(1,.72,.36),(1,.50,.24),(.96,.30,.24),(.86,.20,.42)]);x=g*3;i=np.minimum(x.astype(int),2);x=(x-i)[...,None];col=C[i]*(1-x)+C[i+1]*x;ov=over[...,None];col=col*(1-ov)+np.array([.90,.10,.26])*ov;hot=np.clip(amp,0,1)[...,None]*(.55-.45*ov);col=col*(1-hot)+np.array([1,.93,.84])*hot
        def put(o,V,col,A):
            me=o.data;me.vertices.foreach_set('co',V.astype(np.float32).reshape(-1));me.color_attributes['Col'].data.foreach_set('color',np.concatenate([col,A[...,None]],-1).astype(np.float32).reshape(-1));me.update()
        put(s.line,V,np.repeat(col[:,:,None],s.NB,2),A)
        hit=sum(math.exp(-(t-t0-1.9)*2.2)*min(1,(t-t0-1.9)*10) for t0 in(T['tx'],) if t>t0+1.9);g=np.linspace(-1,1,25);X,Y=np.meshgrid(g,g,indexing='ij');r2=X*X+Y*Y;size=near[0,-1]*.034;c=P[0,-1]
        put(s.spot,c+size*(X[...,None]*R3[:,0]+Y[...,None]*R3[:,1]),np.broadcast_to(np.array([1,.50,.16]),(25,25,3)),np.clip((.85*np.exp(-r2/.012)+.30*np.exp(-r2/.12))*np.clip(1-r2,0,1)*.8*min(1,hit),0,1))
        bpy.context.view_layer.update()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stills');p.add_argument('--pct',type=int,default=50);p.add_argument('--samples',type=int,default=24);p.add_argument('--out',default='out');a=p.parse_args()
    E=Ending();sc=E.sc;sc.cycles.samples=a.samples;sc.render.resolution_percentage=a.pct;sc.render.image_settings.file_format='PNG';os.makedirs(a.out,exist_ok=True)
    for t in map(float,a.stills.split(',')):E.pose(t-SHIFT);sc.render.filepath=os.path.abspath(f'{a.out}/end_{t:05.1f}.png');bpy.ops.render.render(write_still=True);print('STILL',t,flush=True)
