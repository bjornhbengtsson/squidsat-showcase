# Deployment and downlink, in the order the SmallSat paper gives (section 2.7): antennas, then panels, then the Vitals
# beacon until the ground acknowledges. pose(t), t in film seconds. Before 62.6 s it reuses the deploy shot's own camera.
#   blender -b -P ending.py -- --stills 65.2,67.4,71.0 --pct 75 --samples 32 --out out
import bpy,sys,os,math,argparse,numpy as np
from mathutils import Matrix,Vector
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
if '--' in sys.argv:sys.argv=[__file__]+sys.argv[sys.argv.index('--')+1:]
import board_scene as B
from bisect import bisect_right
def ease(x):x=min(max(x,0),1);return x*x*x*(x*(6*x-15)+10)
def ramp(t,a,b):return ease((t-a)/(b-a))
T=dict(uncurl=56.4,panels=58.4,tx=65.4,ground=68.0,ack=69.6,fade=71.6,end=72.6)
FR=lambda t:72+(min(t,63.6)-46.6)*30      # film time -> frame of the deploy shot, which starts 2.4 s in
QUARTER=1.73                       # quarter wave at 433 MHz = 17.3 cm; 1 unit = 10 cm
RE,ZC=6371,-6791
class Ending:
    def __init__(s):
        bpy.ops.wm.open_mainfile(filepath=HERE+'/satellite.blend');sc=s.sc=bpy.context.scene;sc.frame_set(582);bpy.context.view_layer.update()
        for im in bpy.data.images:
            if 'earth' in im.name:im.filepath=HERE+'/tex/earth_patch.jpg';im.reload()
        s.sat=next(o for o in bpy.data.objects if o.name.startswith('SquidSat') and o.type=='EMPTY');s.M=s.sat.matrix_world.copy()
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
        # downlink: a faint line from the antennas to the ground, with soft pulses along it. Both are camera-facing
        # meshes rebuilt each frame, with colour and opacity stored per vertex so every edge fades out.
        def soft(n):
            m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes.new;at=N('ShaderNodeVertexColor');at.layer_name='Col';e=N('ShaderNodeEmission');e.inputs[1].default_value=1.25;tr=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');ou=N('ShaderNodeOutputMaterial')
            t.links.new(at.outputs['Color'],e.inputs[0]);t.links.new(at.outputs['Alpha'],mx.inputs[0]);t.links.new(tr.outputs[0],mx.inputs[1]);t.links.new(e.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],ou.inputs[0]);m.surface_render_method='BLENDED' if hasattr(m,'surface_render_method') else None;return m
        def grid(n,a,b):
            me=bpy.data.meshes.new(n);me.from_pydata([(0,0,0)]*(a*b),[],[(x*b+y,x*b+y+1,(x+1)*b+y+1,(x+1)*b+y) for x in range(a-1) for y in range(b-1)]);me.color_attributes.new('Col','FLOAT_COLOR','POINT');me.materials.append(soft(n));o=bpy.data.objects.new(n,me);o.visible_shadow=False;sc.collection.objects.link(o);return o
        s.NA,s.NB=220,13;s.line=grid('Downlink',s.NA,s.NB);s.spot=grid('Ground station',25,25)
        cam=s.cam0=sc.camera;cd=cam.data.copy();cd.animation_data_clear();s.cam=bpy.data.objects.new('Ending cam',cd);sc.collection.objects.link(s.cam);cd.shift_x=cd.shift_y=0;cd.dof.use_dof=False
        cm=cam.matrix_world.copy();s.P0=cm.translation.copy();s.R0=cm.to_3x3();s.L0=cam.data.lens;s.F0=-(s.R0@Vector((0,0,1)))
        s.src=s.sat.matrix_world@Vector((0,0,1.66));x,y=-.285,-.205                      # where the ground station sits in the closing frame (fractions of its width)
        s.c1=s._end(1);ray=(s.c1.to_3x3()@Vector((x*36/s.L0,y*36/s.L0,-1))).normalized();c=Vector((0,0,ZC));oc=s.c1.translation-c;b=oc.dot(ray)
        s.gnd=s.c1.translation+ray*(-b-math.sqrt(b*b-(oc.length_squared-RE*RE)));s.d=(s.gnd-s.src).normalized();s.L=(s.gnd-s.src).length
    def _end(s,u):          # closing camera: the deploy shot's last frame, easing back a little so SquidSat stays whole
        mid=s.sat.matrix_world@Vector((0,0,-.3));r=s.R0@Vector((1,0,0));back=s.P0-s.F0*2.2*u+r*.9*u
        R=s.R0.copy();return Matrix.Translation(back)@R.to_4x4()
    def _hermite(s,ks,x):
        t=[k[0] for k in ks];v=[Vector(k[1]) for k in ks]
        if x<=t[0]:return v[0]
        if x>=t[-1]:return v[-1]
        i=bisect_right(t,x)-1;h=t[i+1]-t[i];u=(x-t[i])/h
        def tan(j):
            if j in(0,len(t)-1):return v[0]*0
            a,b=(v[j]-v[j-1])/(t[j]-t[j-1]),(v[j+1]-v[j])/(t[j+1]-t[j]);return Vector([0 if p*q<=0 else 2*p*q/(p+q) for p,q in zip(a,b)])
        return v[i]*(2*u**3-3*u*u+1)+tan(i)*h*(u**3-2*u*u+u)+v[i+1]*(3*u*u-2*u**3)+tan(i+1)*h*(u**3-u*u)
    def pose(s,t):
        s.sc.frame_set(int(FR(t)),subframe=FR(t)%1);early=t<62.6;s.sc.camera=s.cam0 if early else s.cam
        # antennas: spring wire uncurls from a coil on the board edge to a straight quarter wave
        for k,sp in enumerate(s.ant):
            x=(t-T['uncurl']-.10*k)/1.5;u=0 if x<=0 else 1-math.exp(-4.2*x)*math.cos(9.5*x);kap=4.6*(1-u);a0=k*math.pi/2;q=Vector((math.cos(a0)*.50,math.sin(a0)*.50,0));p=q.copy();n=len(sp.points);ds=QUARTER/(n-1)
            for i in range(n):
                sp.points[i].co=(p.x,p.y,1.655+.02*math.sin(3*i/n)*(1-u),1);th=a0+kap*(i*ds);p+=Vector((math.cos(th),math.sin(th),0))*ds
        if not early:s.cam.matrix_world=s._end(ease((t-62.6)/9.5) if t<72.1 else 1);s.cam.data.lens=s.L0
        s.line.hide_render=s.spot.hide_render=t<T['tx']-.6
        if t<T['tx']-.6:return
        cam=s.cam.matrix_world.translation;D0=(s.src-cam).length;cs=(s.d.dot((s.src-cam).normalized()));K=s.L/(D0+cs*s.L);N=(s.src-cam).cross(s.d).normalized()
        f=np.linspace(0,1,s.NA);z=np.clip(f*K*D0/np.maximum(1-f*K*cs,1e-6),0,s.L);z[-1]=s.L
        P=np.array(s.src)+z[:,None]*np.array(s.d);dep=np.linalg.norm(P-np.array(cam),axis=1);near=np.minimum(dep,D0+2*f);P=np.array(cam)+(P-np.array(cam))*(near/dep)[:,None];dep=near      # same place on screen, but drawn in front of the atmosphere
        y=np.linspace(-1,1,s.NB)
        W=dep*.0052;V=P[:,None]+(y[None,:]*W[:,None])[...,None]*np.array(N)
        base=.24*ramp(t,T['tx']-.6,T['tx']+.4)*(1-ramp(t,T['fade']-.8,T['fade']+.2))*np.minimum(1,f*14);amp=np.zeros_like(f)
        for t0,dr in((T['tx'],1),(T['tx']+1.25,1),(T['tx']+2.5,1),(T['ack']+.2,-1)):       # three Vitals beacons down, one acknowledgement up
            h=(t-t0)/1.9
            if -.1<h<1.15:q=h if dr>0 else 1-h;w=np.where((f-q)*dr>0,.018,.10);amp+=.95*np.exp(-((f-q)/w)**2)*min(1,max(0,h*8))
        core=np.exp(-(y/.20)**2);halo=np.exp(-(y/.55)**2)*np.clip(1-abs(y),0,1);A=np.clip(base[:,None]*core+amp[:,None]*(.85*core+.32*halo),0,1)
        C=np.array([(1,.72,.36),(1,.50,.24),(.96,.30,.24),(.86,.20,.42)]);g=f*3;i=np.minimum(g.astype(int),2);col=C[i]*(1-(g-i))[:,None]+C[i+1]*(g-i)[:,None];hot=np.clip(amp,0,1)[:,None]*.55;col=col*(1-hot)+np.array([1,.93,.84])*hot
        def put(o,V,col,A):
            me=o.data;me.vertices.foreach_set('co',V.reshape(-1));me.color_attributes['Col'].data.foreach_set('color',np.concatenate([col,A[...,None]],-1).astype(np.float32).reshape(-1));me.update()
        put(s.line,V,np.repeat(col[:,None],s.NB,1),A)
        hit=sum(math.exp(-(t-t0-1.9)*2.2)*min(1,(t-t0-1.9)*10) for t0 in(T['tx'],T['tx']+1.25,T['tx']+2.5) if t>t0+1.9);R3=np.array(s.cam.matrix_world.to_3x3());g=np.linspace(-1,1,25);X,Y=np.meshgrid(g,g,indexing='ij');r2=X*X+Y*Y;size=dep[-1]*.034;c=P[-1]
        put(s.spot,c+size*(X[...,None]*R3[:,0]+Y[...,None]*R3[:,1]),np.broadcast_to(np.array([1,.50,.16]),(25,25,3)),np.clip((.85*np.exp(-r2/.012)+.30*np.exp(-r2/.12))*np.clip(1-r2,0,1)*(.0+min(1,hit)),0,1))
        bpy.context.view_layer.update()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stills');p.add_argument('--pct',type=int,default=50);p.add_argument('--samples',type=int,default=24);p.add_argument('--out',default='out');a=p.parse_args()
    E=Ending();sc=E.sc;sc.cycles.samples=a.samples;sc.render.resolution_percentage=a.pct;sc.render.image_settings.file_format='PNG';os.makedirs(a.out,exist_ok=True)
    for t in map(float,a.stills.split(',')):E.pose(t);sc.render.filepath=os.path.abspath(f'{a.out}/end_{t:05.1f}.png');bpy.ops.render.render(write_still=True);print('STILL',t,flush=True)
