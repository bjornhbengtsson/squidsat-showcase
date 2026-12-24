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
        # downlink: ring wavefronts travelling from the antennas to the ground station
        s.src=s.M@Vector((0,0,1.66));d=Vector((.80,.30,-.52)).normalized();c=Vector((0,0,ZC));oc=s.src-c;b=oc.dot(d);s.L=-b-math.sqrt(b*b-(oc.length_squared-RE*RE));s.d=d;s.gnd=s.src+d*s.L
        s.rings=[]
        for k in range(16):
            cu=bpy.data.curves.new('wave','CURVE');cu.dimensions='3D';cu.bevel_resolution=2;sp=cu.splines.new('POLY');sp.points.add(127);sp.use_cyclic_u=True
            for i,p in enumerate(sp.points):a=i/128*2*math.pi;p.co=(math.cos(a),math.sin(a),0,1)
            m=bpy.data.materials.new('wave');m.use_nodes=True;t=m.node_tree;t.nodes.clear();e=t.nodes.new('ShaderNodeEmission');tr=t.nodes.new('ShaderNodeBsdfTransparent');mx=t.nodes.new('ShaderNodeMixShader');ou=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(tr.outputs[0],mx.inputs[1]);t.links.new(e.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],ou.inputs[0]);cu.materials.append(m)
            o=bpy.data.objects.new('wave',cu);sc.collection.objects.link(o);o.visible_shadow=False;s.rings.append((o,cu,e,mx))
        s.glow=[]
        n=(s.gnd-c).normalized();Q=n.to_track_quat('Z','Y').to_matrix().to_4x4()
        for k in range(4):
            cu=bpy.data.curves.new('ground','CURVE');cu.dimensions='3D';cu.bevel_depth=.045;sp=cu.splines.new('POLY');sp.points.add(95);sp.use_cyclic_u=True
            for i,p in enumerate(sp.points):a=i/96*2*math.pi;p.co=(math.cos(a),math.sin(a),0,1)
            m=mat('ground',(1,.62,.26),0,.5,0);cu.materials.append(m);o=bpy.data.objects.new('ground',cu);sc.collection.objects.link(o);s.glow.append((o,m,Matrix.Translation(s.gnd+n*.6)@Q))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1,segments=24,ring_count=12);o=bpy.context.object;o.visible_shadow=False;s.dotm=mat('station',(1,.62,.24),0,.5,0);o.data.materials.append(s.dotm);o.matrix_world=Matrix.Translation(s.gnd+n*1.);s.dot=o
        cam=s.cam0=sc.camera;cd=cam.data.copy();cd.animation_data_clear();s.cam=bpy.data.objects.new('Ending cam',cd);sc.collection.objects.link(s.cam);cd.shift_x=cd.shift_y=0;cd.dof.use_dof=False
        s.P0=cam.matrix_world.translation.copy();s.L0=cam.data.lens;s.F0=-(cam.matrix_world.to_3x3()@Vector((0,0,1)));s.U0=cam.matrix_world.to_3x3()@Vector((0,1,0))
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
        top=s.M@Vector((0,0,1.55));mid=s.M@Vector((0,0,.4));V=lambda *a:Vector(a);R=s.M.to_3x3();side=R@V(1,0,0);fr=R@V(0,1,0);up=R@V(0,0,1)
        c2=top+V(-6.4,-3.2,2.4);b=s.d
        c3=s.src-b*7.4+V(0,0,1)*1.75+b.cross(V(0,0,1)).normalized()*-1.55
        pos=s._hermite([(62.6,s.P0),(64.6,c2),(66.8,c3),(72.6,c3-b*1.8)],t)
        tg0=s.P0+s.F0*(s.P0-mid).length;tgt=s._hermite([(62.6,tg0),(64.6,s.M@Vector((0,0,.55))),(66.8,s.src+b*9+V(0,0,-.35)),(72.6,s.src+b*9+V(0,0,-.35))],t)
        f=(tgt-pos).normalized();u=s.U0.lerp(V(0,0,1),ramp(t,62.6,65.5));r=f.cross(u).normalized();u=r.cross(f);s.cam.matrix_world=Matrix.Translation(pos)@Matrix((r,u,-f)).transposed().to_4x4();s.cam.data.lens=s._hermite([(62.6,(s.L0,0,0)),(64.6,(34,0,0)),(66.8,(31,0,0))],t)[0]
        # wavefronts, spaced evenly in log distance so they nest cleanly on screen
        Q=s.d.to_track_quat('Z','Y').to_matrix().to_4x4();on=t-T['tx'];LG=math.log(s.L/.5);PER=T['ground']-T['tx']
        for k,(o,cu,e,mx) in enumerate(s.rings):
            x=(on-k*.27)
            if x<=0:o.hide_render=True;continue
            w=(x/PER)%(16*.27/PER) if 16*.27>PER else x/PER
            if w>=1:o.hide_render=True;continue
            o.hide_render=False;z=.5*math.exp(LG*w);rad=.34*z**.80;o.matrix_world=Matrix.Translation(s.src+s.d*z)@Q@Matrix.Scale(rad,4);cu.bevel_depth=.0085
            C=[(1,.62,.22),(1,.34,.10),(.85,.10,.32),(.42,.08,.95),(.30,.14,1)];y=w*4;i=min(int(y),3);c=[C[i][j]*(1-(y-i))+C[i+1][j]*(y-i) for j in range(3)];e.inputs[0].default_value=(*c,1);e.inputs[1].default_value=1.5;mx.inputs[0].default_value=min(1,w*9)*(1-.35*w)
        g=t-T['ground'];s.dot.hide_render=g<0
        if g>=0:s.dotm.node_tree.nodes[0].inputs;p=next(q for q in s.dotm.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Emission Strength'].default_value=2.6*(.6+.4*math.exp(-(g%.52)*5));W=s.dot.matrix_world.translation.copy();s.dot.matrix_world=Matrix.Translation(W)@Matrix.Scale(2.3*ramp(g,0,.25)+.01,4)
        for k,(o,m,M) in enumerate(s.glow):
            x=g-k*.52;x=(x%2.08)/2.08 if x>0 else -1;o.hide_render=x<0
            if x>=0:o.matrix_world=M@Matrix.Scale(4+46*x,4);next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=2.2*(1-x)**1.2
        bpy.context.view_layer.update()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stills');p.add_argument('--pct',type=int,default=50);p.add_argument('--samples',type=int,default=24);p.add_argument('--out',default='out');a=p.parse_args()
    E=Ending();sc=E.sc;sc.cycles.samples=a.samples;sc.render.resolution_percentage=a.pct;sc.render.image_settings.file_format='PNG';os.makedirs(a.out,exist_ok=True)
    for t in map(float,a.stills.split(',')):E.pose(t);sc.render.filepath=os.path.abspath(f'{a.out}/end_{t:05.1f}.png');bpy.ops.render.render(write_still=True);print('STILL',t,flush=True)
