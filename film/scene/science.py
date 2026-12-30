# Science mission: SquidSat turns to glass and each payload runs its experiment. pose(t), t in film seconds.
#   python3 science.py -- --stills 73.5,79.5 --pct 75 --samples 32 --out out
# Real: positions, Luminosity layout (CAD and motion), the patch antenna's size, band and copper pattern. Drawn, not simulated: fields, crystal, FPGA activity. PEEC and
# Nextage have no detailed CAD, so PEEC is shown as the crystal it studies and Nextage as a plain board with its FPGA.
import bpy,sys,os,math,argparse,numpy as np
from mathutils import Matrix,Vector
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
if '--' in sys.argv:sys.argv=[__file__]+sys.argv[sys.argv.index('--')+1:]
import luminosity as LM,patch as PA
MPA_Y,MPA_Z=-(PA.FACE+PA.LIFT),-.84                 # the patch antenna's face: outside the bottom unit, on the -y side
def ease(x):x=min(max(x,0),1);return x*x*x*(x*(6*x-15)+10)
def ramp(t,a,b):return ease((t-a)/(b-a))
T=dict(open=71.0,luminosity=76.3,peec=84.6,ndant=92.4,next=99.9,home=107.4,end=113.4)       # each payload holds long enough to read its title
PAL=np.array([(1,.62,.20),(1,.28,.30),(.52,.24,1),(.16,.42,1),(1,.62,.20)])         # gold, rose, violet, blue, cyclic so it can show phase
def pal(p,cyc=True):
    x=(np.asarray(p)%1 if cyc else np.clip(p,0,.9999)*.75)*4;i=x.astype(int);f=(x-i)[...,None];return PAL[i]*(1-f)+PAL[i+1]*f
class Science:
    def __init__(s):
        bpy.ops.wm.open_mainfile(filepath=HERE+'/satellite.blend');sc=s.sc=bpy.context.scene;sc.frame_set(582);sat=s.sat=bpy.data.objects['SquidSat'];sat.animation_data_clear()
        for c in list(sat.constraints):sat.constraints.remove(c)
        sat.matrix_world=Matrix.Identity(4);bpy.context.view_layer.update()
        s.lm=LM.setup(sat)
        for o in bpy.data.objects:
            if o.name in('Earth cap','Atmosphere shell') or o.name.startswith('Plate') or(o.parent and o.parent.name=='ISS') or o.type=='LIGHT':o.hide_render=True
        g=s.ghost=bpy.data.materials.new('Glass outline');g.use_nodes=True;t=g.node_tree;t.nodes.clear();N=t.nodes.new;lw=N('ShaderNodeLayerWeight');lw.inputs[0].default_value=.18;e=N('ShaderNodeEmission');e.inputs[0].default_value=(.26,.34,1,1);e.inputs[1].default_value=.42;tr=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');ou=N('ShaderNodeOutputMaterial');mu=N('ShaderNodeMath');mu.operation='MULTIPLY_ADD';mu.inputs[1].default_value=.30;mu.inputs[2].default_value=.012
        t.links.new(lw.outputs['Facing'],mu.inputs[0]);t.links.new(mu.outputs[0],mx.inputs[0]);t.links.new(tr.outputs[0],mx.inputs[1]);t.links.new(e.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],ou.inputs[0])
        s.shell=[];s.lum=[];s.mid=[];s.bus=[]
        for o in sat.children_recursive:
            if o.type!='MESH':continue
            n=o.name;b=np.array([o.matrix_world@Vector(v) for v in o.bound_box]);lo,hi=b.min(0),b.max(0);c=(lo+hi)/2
            if n.startswith(('Cell','Busbar','Bypass','Interconnect')):o.hide_render=True;continue
            if n.startswith(('3U ND','2U ND','D Solar','Squid Rail','Squid_','2U Board','Rod 2nd')) or c[2]>1.53:
                o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(g);s.shell.append(o);continue
            (s.lum if c[2]>.5 else s.mid if c[2]>-.6 else s.bus).append(o)
        def mat(n,c,metal,rough):
            m=bpy.data.materials.new(n);m.use_nodes=True;p=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
        s.mat=mat
        cd=bpy.data.cameras.new('Science cam');s.cam=bpy.data.objects.new('Science cam',cd);sc.collection.objects.link(s.cam);sc.camera=s.cam;cd.clip_end=1e5;cd.clip_start=.01
        for p,en,sz in(((3,-4,3.4),120,2),((-4,-2,1),55,2),((1.5,5,3),110,2),((3,3,-2),25,3),((-2.6,1.6,4.2),130,1.6),((-3.5,.2,.2),30,1.5)):
            l=bpy.data.lights.new('Science light','AREA');l.energy=en;l.size=sz;o=bpy.data.objects.new('Science light',l);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(-Vector(p)).to_track_quat('-Z','Y').to_euler()
        sc.cycles.transparent_max_bounces=64
        # black boards, matching the assembly half of the film
        blk=mat('Black board',(.012,.012,.016),.1,.32)
        for o in s.lum+s.mid+s.bus:
            if any(m and m.name=='FR4 board' for m in o.data.materials):o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(blk)
        import json;s.oc=json.load(open(HERE+'/orbit_camera.json'));s.ag=[]
        am=bpy.data.materials.new('Glass antenna');am.use_nodes=True;tt=am.node_tree;tt.nodes.clear();em=tt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.42,.50,1,1);em.inputs[1].default_value=.55;oo=tt.nodes.new('ShaderNodeOutputMaterial');tt.links.new(em.outputs[0],oo.inputs[0])
        for k in range(4):
            cu=bpy.data.curves.new('Glass antenna','CURVE');cu.dimensions='3D';cu.bevel_depth=.010;sp=cu.splines.new('POLY');sp.points.add(1);a=k*math.pi/2
            for p,q in zip(sp.points,(.5,2.23)):p.co=(q*math.cos(a),q*math.sin(a),1.655,1)
            cu.materials.append(am);o=bpy.data.objects.new('Glass antenna',cu);sc.collection.objects.link(o);s.ag.append(o)
        s.objs={};s._ndant();s._next();s._peec()
    # ---- glowing geometry: quads with colour and opacity per vertex
    def _soft(s,n,k=1.3):
        m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes.new;at=N('ShaderNodeVertexColor');at.layer_name='Col';e=N('ShaderNodeEmission');e.inputs[1].default_value=k;tr=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');ou=N('ShaderNodeOutputMaterial')
        t.links.new(at.outputs['Color'],e.inputs[0]);t.links.new(at.outputs['Alpha'],mx.inputs[0]);t.links.new(tr.outputs[0],mx.inputs[1]);t.links.new(e.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],ou.inputs[0]);return m
    def mesh(s,n,V,F,C,A,k=1.3):
        V=np.asarray(V,float).reshape(-1,3);C=np.broadcast_to(C,(len(V),3));A=np.broadcast_to(A,(len(V),));o=s.objs.get(n)
        if o is None:
            me=bpy.data.meshes.new(n);me.materials.append(s._soft(n,k));o=s.objs[n]=bpy.data.objects.new(n,me);o.visible_shadow=False;s.sc.collection.objects.link(o)
        me=o.data
        if len(me.vertices)!=len(V):me.clear_geometry();me.from_pydata([(0,0,0)]*len(V),[],F);me.color_attributes.new('Col','FLOAT_COLOR','POINT')
        me.vertices.foreach_set('co',V.astype(np.float32).reshape(-1));me.color_attributes['Col'].data.foreach_set('color',np.c_[C,np.clip(A,0,1)].astype(np.float32).reshape(-1));me.update();o.hide_render=False
    def tiles(s,n,P,u,v,C,A,k=1.3):              # P (m,3) centres; u,v half edges
        P=np.asarray(P);V=np.stack([P-u-v,P+u-v,P+u+v,P-u+v],1);m=len(P);s.mesh(n,V,[tuple(range(4*i,4*i+4)) for i in range(m)],np.repeat(C,4,0),np.repeat(np.broadcast_to(A,(m,)),4),k)
    def lines(s,n,L,C,A,w,k=1.3):                # L (m,q,3) polylines facing the camera, C (m,q,3), A (m,q)
        L=np.asarray(L,float);m,q,_=L.shape;c=np.array(s.cam.matrix_world.translation);d=np.gradient(L,axis=1);v=L-c;N=np.cross(v,d);N/=np.maximum(np.linalg.norm(N,axis=2),1e-9)[...,None];y=np.linspace(-1,1,7);dep=np.linalg.norm(v,axis=2)
        V=L[:,:,None]+(y[None,None]*w*dep[...,None])[...,None]*N[:,:,None];a=np.exp(-(y/.30)**2)*.85+np.exp(-(y/.6)**2)*(1-abs(y))*.3;AA=np.broadcast_to(A,(m,q))[...,None]*a
        F=[(l*q*7+i*7+j,l*q*7+i*7+j+1,l*q*7+i*7+j+8,l*q*7+i*7+j+7) for l in range(m) for i in range(q-1) for j in range(6)];s.mesh(n,V,F,np.repeat(np.broadcast_to(C,(m,q,3)).reshape(-1,3),7,0),AA.reshape(-1),k)
    def box(s,n,c,d,m,rot=None):
        bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.name=n;o.scale=d;o.location=c;o.data.materials.append(m);b=o.modifiers.new('b','BEVEL');b.width=.004;b.segments=2;return o
    # ---- joins with the orbit shots: the same camera, expressed in SquidSat's own frame
    def orbit_cam(s,t):
        j=s.oc;x=min(max((t-62.6)/9.5,0),1);u=x*x*x*(x*(6*x-15)+10) if t<72.1 else 1;P,F,R=Vector(j['P0']),Vector(j['F0']),Matrix(j['R0']);return Matrix(j['M']).inverted()@(Matrix.Translation(P-F*2.2*u+(R@Vector((1,0,0)))*.9*u)@R.to_4x4())
    def blend_cam(s,t,k):                          # k=0: this shot's own view, k=1: the orbit camera. SquidSat's place on screen, its distance, the lens and the attitude all ease together
        if k<=0:return
        A=s.cam.matrix_world.copy();d=s.cam.data;B=s.orbit_cam(t);c=Vector((0,0,0));pa,pb=A.inverted()@c,B.inverted()@c;la,lb=d.lens,s.oc['L0'];xa,ya=pa.x/-pa.z*la-d.shift_x*36,pa.y/-pa.z*la-d.shift_y*36;xb,yb=pb.x/-pb.z*lb,pb.y/-pb.z*lb
        q=A.to_quaternion().slerp(B.to_quaternion(),k);l=math.exp(math.log(la)*(1-k)+math.log(lb)*k);D_=math.exp(math.log(-pa.z)*(1-k)+math.log(-pb.z)*k);hx,hy=d.shift_x*(1-k),d.shift_y*(1-k);x,y=(xa*(1-k)+xb*k+hx*36)/l*D_,(ya*(1-k)+yb*k+hy*36)/l*D_
        s.cam.matrix_world=Matrix.Translation(c-q@Vector((x,y,-D_)))@q.to_matrix().to_4x4();d.lens=l;d.shift_x,d.shift_y=hx,hy      # the lens shift eases out too, or the perspective pops
    def look(s,p,q,l,sh=0,sy=0):
        s.cam.matrix_world=Matrix.Translation(p)@(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_matrix().to_4x4();s.cam.data.lens=l;s.cam.data.shift_x=sh;s.cam.data.shift_y=sy
    # ---- payload models without CAD detail
    def _ndant(s):                                # the patch antenna on the outside of the bottom unit, and the panel it sits on (shown only in its own shot)
        s.patch=PA.quad('MPA patch',(0,MPA_Y,MPA_Z),(0,-1,0));s.mpa=[s.patch];s.mpab=[s.box('MPA panel',(0,MPA_Y+.013,MPA_Z-.02),(.90,.02,.99),s.mat('MPA panel',(.012,.012,.016),.1,.32))]
        for p,en in(((1.6,MPA_Y-3.2,MPA_Z+1.6),70),((-2.4,MPA_Y-2.2,MPA_Z+.4),22)):
            l=bpy.data.lights.new('MPA light','AREA');l.energy=en;l.size=2;o=bpy.data.objects.new('MPA light',l);s.sc.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector((0,MPA_Y,MPA_Z))-Vector(p)).to_track_quat('-Z','Y').to_euler();s.mpab.append(o)
    def _next(s):
        s.fpga=[s.box('FPGA package',(0,.215,-.05),(.36,.035,.36),s.mat('Ceramic package',(.055,.055,.065),.2,.42)),s.box('FPGA lid',(0,.236,-.05),(.25,.008,.25),s.mat('Lid',(.03,.03,.04),.8,.28))]
        for x,z in((-.33,.24),(-.33,.08),(-.33,-.08),(-.33,-.24),(.33,.2),(.33,0),(.33,-.2)):s.fpga.append(s.box('Memory',(x,.202,z-.05),(.12,.02,.09),bpy.data.materials['Ceramic package']))
        s.mid+=s.fpga
    def _peec(s):                                 # silicon carbide: each Si bonded to four C. Zinc-blende stacking, drawn far larger than life at (0,0,40)
        a=.36;B=np.array([(0,0,0),(0,.5,.5),(.5,0,.5),(.5,.5,0)]);G=np.array([(i,j,k) for i in range(-6,7) for j in range(-4,5) for k in range(-4,5)]);S=((G[:,None]+B[None]).reshape(-1,3))*a;C=S+a/4
        box=lambda P:P[(abs(P[:,0])<1.45)&(abs(P[:,1])<.40)&(abs(P[:,2])<.95)];S,C=box(S),box(C);s.Si,s.Cc=S,C
        def balls(n,P,r,m):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=r,location=(0,0,-500));b=bpy.context.object;b.name=n+' ball';b.data.materials.append(m);[setattr(p,'use_smooth',True) for p in b.data.polygons]
            obs=[]
            for q in P:o=bpy.data.objects.new(n,b.data);s.sc.collection.objects.link(o);o.location=q+np.array([0,0,40]);obs.append(o)
            return obs
        s.si=balls('Silicon',S,.058,s.mat('Silicon atom',(.80,.50,.22),.55,.30));s.cc=balls('Carbon',C,.036,s.mat('Carbon atom',(.16,.12,.34),.4,.32))
        E=[(p,q) for p in S for q in C if np.linalg.norm(p-q)<a*.4331];s.bond=np.array(E);s.peec=s.si+s.cc
        for p,en in(((2.5,-4,43),130),((-3,-3,41),45),((0,4,42),90)):
            l=bpy.data.lights.new('Crystal light','AREA');l.energy=en;l.size=2;o=bpy.data.objects.new('Crystal light',l);s.sc.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector((0,0,40))-Vector(p)).to_track_quat('-Z','Y').to_euler()
    def show(s,shell,lumo,mid,bus,peec):
        for L,v in((s.ag,shell and bus),(s.shell,shell),(s.lum,lumo),(s.mid,mid),(s.bus,bus),(s.peec,peec),(s.mpa,shell and bus),(s.mpab,0)):
            for o in L:o.hide_render=not v
        for o in s.objs.values():o.hide_render=True
    def pose(s,t,shot=None):                       # shot: force one, for the dissolves, which need two at once
        o=list(T);i=[k for k in o[:-1] if t>=T[k]][-1:] or['open'];k=shot or i[0];getattr(s,'_t_'+k)(t,t-T[k])
        # zoom through the joins: push into the subject as it fades, and let the next one settle. On the way home it runs backwards
        e=T[o[o.index(k)+1]];z=lambda a,b:(lambda x:x*x*(3-2*x))(min(max((t-a)/(b-a),0),1));f=1.
        if k in('luminosity','peec','ndant','next'):a_=.84 if k=='luminosity' else .70;f*=a_+(1-a_)*(1-(1-min(max((t-T[k]+.45)/1.5,0),1))**3)
        if k in('luminosity','peec','ndant'):f*=1+.75*z(e-.8,e+.55)
        if k=='next':f*=1-.42*z(e-.8,e+.55)
        s.cam.data.lens*=f
    def _t_open(s,t,u,back=False):                            # the acknowledgement runs down the harness and wakes each payload in turn
        s.show(1,1,1,1,0);LM.extend(s.lm,1 if back else 0);a=.95-.05*u;z=0 if back else (lambda x:x*x*(3-2*x))(min(max((u-3.9)/1.95,0),1));D_=7.82*math.exp(math.log(4.1/7.82)*z);el=.331;tg=Vector((0,0,.06)).lerp(Vector((0,.12,1.05)),z);s.look(tg+Vector((math.sin(a)*math.cos(el),-math.cos(a)*math.cos(el),math.sin(el)))*D_,tg,46,-.15+.04*z,.085*z)
        if back:s.cam.data.lens*=1+1.1*(1-min(max((t-T['home']+.45)/2.2,0),1))**3        # pulling back out of the payloads; before the blend, so both moves share one centre
        sm=lambda a,b:(lambda x:x*x*(3-2*x))(min(max((t-a)/(b-a),0),1));s.blend_cam(t,1-sm(70.7,74.9) if not back else sm(T['home']-.3,T['home']+3.4))
        P=np.array([(.30,.30,1.62),(.45,.30,1.5),(.455,.05,1.2),(.455,.0,.55),(.455,0,-.5),(.44,0,-.70),(-.30,0,-.70),(-.43,0,-.75),(-.43,0,-1.4)]);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];x=np.linspace(0,d[-1],160);L=np.stack([np.interp(x,d,P[:,k]) for k in range(3)],1);g=x/d[-1];h=(u-.3)/1.7
        if back:g=1-g;h=(back-.2)/1.9;u=4
        s.lines('Command',L[None],pal(g[None],False),(.16*((g<h)|bool(back))+.95*np.exp(-((g-h)/np.where(g>h,.012,.07))**2))[None],.0032)
        for n,y,z,wx,wz,t0 in(('Luminosity glow',.36,1.13,.42,.42,2.2),('Nextage glow',.175,-.05,.47,.47,2.6),('NDANT glow',MPA_Y-.008,MPA_Z,.47,.47,3.0)):
            f=ramp(u,t0-.1,t0+.4);e=np.array([(-wx,-wz),(wx,-wz),(wx,wz),(-wx,wz),(-wx,-wz)]);q=np.concatenate([np.linspace(e[j],e[j+1],24) for j in range(4)]);L=np.stack([q[:,0],np.full(len(q),y),z+q[:,1]],1);s.lines(n,L[None],pal(np.array([[{'Lu':.03,'Ne':.50,'ND':.25}[n[:2]]]])*np.ones((1,len(q)))),.75*f,.0026)
    def _t_luminosity(s,t,u):                      # the board slides out on its rail, then power beams across the gap and back.
        # Reconfigurable reflector: each cell's phase cancels its path length, so every path arrives in step
        s.show(0,1,0,0,0);k=ramp(u,.3,2.6);LM.extend(s.lm,k)
        for o in s.lum:
            if o.name.startswith('PCB 3'):o.hide_render=True                      # panel release boards, not part of the payload
        a=.10*(u/7-.5);s.look((-3.3*math.cos(a),.75+3.3*math.sin(a),1.95),(0,.33,1.02),41,-.11,.085)
        # 23.6 GHz (the team tunes 23.4 to 23.9): wavelength 12.7 mm, half-wave cells of 6.35 mm. The transmitter sits on the
        # metasurface normal (incidence 0) and the receiver off it, so the surface has to bend the reflection.
        ce,n,up=LM.surface(s.lm);lam=.127;M=12;g=(np.arange(M)-(M-1)/2)*lam/2;X,Z=[q.ravel() for q in np.meshgrid(g,g,indexing='ij')];P=ce+X[:,None]*np.array([1,0,0])+Z[:,None]*up+.004*n
        yb=LM.BOARD_Y+LM.TRAVEL*k;ye=LM.BOARD_Y+LM.TRAVEL;zt=ce[2]+n[2]/n[1]*(ye-ce[1]);tx=np.array([0,yb,zt]);rx=np.array([0,yb,zt-.32])
        rt,rr=np.linalg.norm(P-tx,axis=1),np.linalg.norm(P-rx,axis=1);ph=(rt+rr)/lam;s.tiles('Unit cells',P,np.array([.0272,0,0]),.0272*up,pal(ph),.08+.82*ramp(u,2.6,3.5),.9)
        Q=np.linspace(-1,1,5);pt=np.array([(x,z) for x in Q for z in Q])*.055
        for nm,c,gl in(('TX patch',tx,.9*ramp(u,2.6,3.1)),('RX patch',rx,.95*ramp(u,4.2,5.2))):
            s.tiles(nm,np.stack([c[0]+pt[:,0],np.full(25,c[1]),c[2]+pt[:,1]],1),np.array([.0115,0,0]),np.array([0,0,.0115]),np.repeat(pal([.02 if nm[0]=='T' else .52]),25,0),.12+gl)
        sel=np.arange(M*M).reshape(M,M)[2::4,1::3].ravel();f=np.linspace(0,1,90)[None,:,None];on=(ramp(u,2.9,3.5),ramp(u,3.7,4.4))
        for q,(nm,A,B,off,c) in enumerate((('Beam out',np.repeat(tx[None],len(sel),0),P[sel],0,.05),('Beam back',P[sel],np.repeat(rx[None],len(sel),0),1,.50))):
            L=A[:,None]*(1-f)+B[:,None]*f;r=np.linalg.norm(B-A,axis=1)[:,None]*f[...,0]/.90;w=((r+off-u*.50)*2.0)%1;s.lines(nm,L,pal(np.full(L.shape[:2],c)),on[q]*(.09+.62*np.exp(-((w-.5)/.12)**2)),.0013)
    def _t_peec(s,t,u):                            # one heavy ion through silicon carbide: a permanent leakage path
        s.show(0,0,0,0,1);a=.20+.03*u;c=np.array([0,0,40.]);s.look((6.4*math.sin(a),-6.4*math.cos(a),40.9),(0,0,40),45,-.19)
        p0,dr=np.array([-.30,-.40,1.9]),np.array([.22,.0,-1.]);dr/=np.linalg.norm(dr);hit=1.6;prog=(u-hit)/.25;dmg=ramp(u,hit,hit+.5);rng=np.random.RandomState(4)
        for obs,P in((s.si,s.Si),(s.cc,s.Cc)):
            v=P-p0;al=v@dr;rad=v-al[:,None]*dr;rn=np.linalg.norm(rad,axis=1);k=np.exp(-(rn/.26)**2)*dmg;J=rng.normal(0,1,P.shape)*.085;N=P+(rad/np.maximum(rn,.03)[:,None]*.16+J)*k[:,None]+c
            for o,q in zip(obs,N):o.location=q
        v=s.bond.mean(1)-p0;rad=np.linalg.norm(v-(v@dr)[:,None]*dr,axis=1);k=1-dmg*(rad<.32);s.lines('Bonds',s.bond+c,np.array([.42,.36,.62]),k[:,None]*.34,.0011,.7)
        x=np.linspace(0,3.9,160);L=p0+c+x[:,None]*dr;g=x/3.9;fl=np.exp(-max(0,u-hit)*3.2)*(u>hit)
        s.lines('Ion',L[None],pal(np.full((1,160),.02)),((g<prog)*(.95*fl)+.95*np.exp(-((g-prog)/.02)**2)*(prog<1.1)*(u>hit-.1))[None],.0045,2.2)
        ins=(L[:,2]<40.95)&(L[:,2]>39.05);w=(g*7-u*.8)%1;s.lines('Leakage',L[None],pal(np.full((1,160),.30)),(ins*dmg*(.40+.60*np.exp(-((w-.5)/.13)**2)))[None],.0062,2.0)
    def _t_ndant(s,t,u):                           # half-wave standing wave on the patch: strong at two edges, zero across the middle
        s.show(0,0,0,0,0);a=-.50+.03*u;s.look((2.9*math.sin(a),MPA_Y+.01-2.9*math.cos(a),MPA_Z+.67),(0,MPA_Y+.01,MPA_Z+.01),52,-.15)      # the same view as before, moved with the patch
        for o in s.mpa+s.mpab:o.hide_render=False
        M=21;g=(np.arange(M)-(M-1)/2)*.0395;X,Z=[q.ravel() for q in np.meshgrid(g,g,indexing='ij')];ph=math.cos(2*math.pi*.55*u-.6);E=np.sin(math.pi*Z/.84)*ph;on=ramp(u,.4,1.2);A=on*np.abs(E)**.8*.85
        s.tiles('Patch field',np.stack([X,np.full(M*M,MPA_Y-.003),MPA_Z+Z],1),np.array([.0175,0,0]),np.array([0,0,.0175]),np.where((E>0)[:,None],PAL[0],PAL[2]),A,1.0)
        xs=np.linspace(-.40,.40,12);q=np.linspace(0,1,40);L=[];C=[];AA=[]
        for x in xs:
            for sg in(1,-1):
                for R in(.055,.10,.16):
                    th=q*math.pi;L.append(np.stack([np.full(40,x),MPA_Y-.001-R*.95*np.sin(th),MPA_Z+sg*(.42+R*.0-R*np.cos(th)*.8)],1));C.append(np.repeat((PAL[0] if sg*ph>0 else PAL[2])[None],40,0));AA.append(on*abs(ph)*(.50 if R<.06 else .34 if R<.12 else .2)*np.sin(np.clip(q,.03,.97)*math.pi)**.3)
        s.lines('Fringing field',L,np.array(C),np.array(AA),.0011)
    def _t_next(s,t,u):                            # parallel benchmark on the FPGA; a particle passes through and the configuration holds
        s.show(1,0,1,0,0);a=math.pi+.52-.03*u;s.look((1.75*math.sin(a)*1,.24-1.75*math.cos(a),.62),(0,.24,-.06),50,-.17)
        for o in s.shell:o.hide_render=True
        M=16;g=(np.arange(M)-(M-1)/2)*.0148;X,Z=[q.ravel() for q in np.meshgrid(g,g,indexing='ij')];rng=np.random.RandomState(2);w=(X+Z)*3.2+rng.rand(M*M)*.18-u*.55;on=ramp(u,.3,1.1);A=on*(.16+.80*np.exp(-(((w%1)-.5)/.16)**2));P=np.stack([X,np.full(M*M,.2425),-.05+Z],1);C=pal(.12+.62*(X+Z+.23)/.46,False)
        hit=3.0;r=np.hypot(X-.03,Z-.02);f=math.exp(-max(0,u-hit)*2.6)*(u>hit);A=np.maximum(A,f*np.exp(-(r/.026)**2));C=C*(1-(f*np.exp(-(r/.026)**2))[:,None])+f*np.exp(-(r/.026)**2)[:,None]
        s.tiles('Logic fabric',P,np.array([.0060,0,0]),np.array([0,0,.0060]),C,A,1.2)
        q=np.linspace(0,1,60);L=[];AA=[]
        for x,z in((-.33,.24),(-.33,.08),(-.33,-.08),(-.33,-.24),(.33,.2),(.33,0),(.33,-.2)):
            for k in range(4):
                o=(k-1.5)*.016;sg=np.sign(x);p=np.array([(x-sg*.06,z+o),(x-sg*.09-sg*abs(o),z+o),(sg*.21,z*.55+o),(sg*.18,z*.55+o)]);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];y=q*d[-1];L.append(np.stack([np.interp(y,d,p[:,0]),np.full(60,.1955),-.05+np.interp(y,d,p[:,1])],1));AA.append(on*(.22+.7*np.exp(-((((q*1.3+k*.23+z*2-u*.7)%1)-.5)/.10)**2)))
        s.lines('Data lanes',L,pal(np.linspace(.70,.15,60)[None]*np.ones((len(L),1)),False),np.array(AA),.0014)
        d=np.array([.35,-1.,-.55]);d/=np.linalg.norm(d);x=np.linspace(-1.2,.5,90);h=(u-hit)*9;s.lines('Particle',(np.array([.03,.2425,-.03])+x[:,None]*d)[None],np.ones((1,90,3)),(.85*np.exp(-((x-h)/np.where(x>h,.01,.22))**2)*(abs(h)<2)+.35*f*(x<0)*np.exp(x*2.5))[None],.0016,1.8)
    def _t_home(s,t,u):s._t_open(t,u,back=max(u,.01))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stills');p.add_argument('--pct',type=int,default=50);p.add_argument('--samples',type=int,default=24);p.add_argument('--out',default='out');a=p.parse_args()
    E=Science();sc=E.sc;sc.cycles.samples=a.samples;sc.render.resolution_percentage=a.pct;sc.render.image_settings.file_format='PNG';os.makedirs(a.out,exist_ok=True)
    for t in map(float,a.stills.split(',')):E.pose(t);sc.render.filepath=os.path.abspath(f'{a.out}/sci_{t:05.1f}.png');bpy.ops.render.render(write_still=True);print('STILL',t,flush=True)
