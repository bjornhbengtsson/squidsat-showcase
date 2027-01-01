# SquidSat showcase: one continuous move. pose(t) places everything for time t, so any moment can be a still.
#   blender -b -P film.py -- --stills 6.8,16.9 --look milky --pct 100 --samples 64          stills (Cycles)
#   blender -b -P film.py -- --range 0 45 --fps 12 --look milky --engine eevee --pct 50      fast motion preview
# looks: amber, milky, violet. Frames already in --out are skipped for --range, so a stopped run resumes.
import bpy,sys,os,math,json,random,bisect,argparse
from mathutils import Matrix,Vector
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import board_scene as B
if '--' in sys.argv:sys.argv=[__file__]+sys.argv[sys.argv.index('--')+1:]      # blender -b -P film.py -- args
AMB=(1,.42,.06);HOT=(1,.93,.80)
LOOKS={'amber':dict(mask=(.0065,.0066,.0072),sky=0,edge=(1,.62,.25),key=(.93,.96,1),rim=(1,.90,.78)),
'milky':dict(mask=(.0060,.0060,.0075),sky=1.0,edge=(1,.80,.58),key=(.86,.90,1),rim=(1,.84,.70)),
'violet':dict(mask=(.050,.016,.135),sky=1.0,edge=(.45,.80,1),key=(.82,.86,1),rim=(.74,.62,1))}
LOOK=LOOKS[next((b.split('=')[1] if '=' in b else sys.argv[i+1] for i,b in enumerate(sys.argv) if b.split('=')[0]=='--look'),'milky')];MILKY=LOOK is LOOKS['milky'];VIOLET=LOOK is LOOKS['violet']
def ease(x):x=min(max(x,0),1);return x*x*x*(x*(6*x-15)+10)
def ramp(t,a,b):return ease((t-a)/(b-a))
def lerp(a,b,u):return a+(b-a)*u
# name, start (parts begin to land), arrive (title), end of its beat, final height in the CAD (mm), exploded lift (cm), hero chip in board mm
HC=(-3.8,21.7)
HOLD=6.0                                          # seconds each finished board stays up, long enough to read its title
BLACKPT=.026                                      # taken off the sky, so only stars are left, no dust clouds
CELLROW=1.9                                       # cm between the two rows of 18650 cells
CELLX=(-.96,.90,2.76)                             # cm, the three cradles across the holder
PULSE=24.0                                        # mm/s the current travels along the traces
BO=[];_t=2.2
for _n,_b,_z,_l,_h in(('BATT',2.8,798.6,0,(-20.4,2.8)),('EPS05',2.8,807.7,16,(22.4,-3.5)),('OBC2',2.8,816.8,32,(.3,10.4)),('CONN',2.8,825.9,48,HC),('DANT',2.8,1066.6,41,(2.4,2.8))):
    BO.append((_n,_t,_t+_b,_t+_b+HOLD,_z,_l,_h));_t+=_b+HOLD
T=dict(back=_t,stack=_t+4.0,frame=_t+8.4);_f=T['frame'];WIRES=10.6                   # the wires climb from the stack closing until the last panel covers them
T.update(rails=_f+3.4,close=_f+7.2,wake=_f+12.0,black=_f+16.6);T.update(deploy=T['black']+1.6)
CEN=(598.7774,906.5777,1352.7422)
R2=Matrix.Rotation(math.pi/2,4,'Z')              # board x,y -> satellite: backplane edge faces -X
class Keys:
    def __init__(s,ks):s.t=[k[0] for k in ks];s.v=[Vector(k[1]) for k in ks]
    def tan(s,i):
        t,v=s.t,s.v
        if i in(0,len(t)-1):return v[0]*0
        a,b=(v[i]-v[i-1])/(t[i]-t[i-1]),(v[i+1]-v[i])/(t[i+1]-t[i]);return Vector([0 if p*q<=0 else 2*p*q/(p+q) for p,q in zip(a,b)])
    def __call__(s,x):
        t=s.t
        if x<=t[0]:return s.v[0].copy()
        if x>=t[-1]:return s.v[-1].copy()
        i=bisect.bisect_right(t,x)-1;h=t[i+1]-t[i];u=(x-t[i])/h
        return s.v[i]*(2*u**3-3*u*u+1)+s.tan(i)*h*(u**3-2*u*u+u)+s.v[i+1]*(3*u*u-2*u**3)+s.tan(i+1)*h*(u**3-u*u)
class Film:
    RIGHT=Vector((-.975,-.221,0))                     # picture right (seen from behind) while the panels close
    def __init__(s):
        # satellite CAD from the deploy shot, 1 unit = 100 mm there, 1 cm here
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(HERE+'/satellite.blend') as (src,dst):dst.collections=[c for c in src.collections if c.startswith('SquidSat')]
        sc=s.sc=bpy.context.scene;sat=None
        for c in dst.collections:sc.collection.children.link(c)
        s.sat=next(o for o in bpy.data.objects if o.name.startswith('SquidSat') and o.type=='EMPTY')
        sc.frame_set(250);bpy.context.view_layer.update()        # stowed panels
        for o in list(bpy.data.objects):
            if o.animation_data:mb=o.matrix_basis.copy();o.animation_data_clear();o.matrix_basis=mb
        s.sat.matrix_world=Matrix.Scale(10,4);s.sat.hide_render=True;bpy.context.view_layer.update()
        import luminosity;luminosity.extend(luminosity.setup(s.sat),0);bpy.context.view_layer.update()
        import patch;patch.add_to_body(s.sat);bpy.context.view_layer.update()      # patch antennas on the bottom unit's sides instead of solar cells
        s.grp={k:[] for k in('base','rails','plates','payload','panels','dpanels','hinge')}
        for o in s.sat.children_recursive:
            if o.type!='MESH':continue
            n=o.name.lower();par=o.parent.name if o.parent else ''
            c=sum(((o.matrix_world@Vector(b)) for b in o.bound_box),Vector())/8
            if any(k in n for k in('board template','backplane','tfm','sfm','c-20','burn','inserts','ant ','antboard','face','door')) and 'lid' not in n:o.hide_render=True;continue
            if 'lid' in n:o.hide_render=True;continue
            if par.startswith('Hinge pivot'):g='dpanels'
            elif any(k in n for k in('lug','pt023','comp-','washer','20-5')) and c.z<-13:g='hinge'
            elif 'solar panel' in n or any(k in n for k in('cell','busbar','bypass','interconnect','pcb 3')):g='panels'
            elif 'rail 1' in n or 'rail 2' in n:g='rails'
            elif 'baseplate_v5_2' in n or 'bp support' in n:g='base'
            elif any(k in n for k in('topplate','baseplate','board support','standoff','rod')) and 'standoff_male' not in n:g='plates'
            else:g='payload'
            s.grp[g].append((o,o.matrix_world.copy(),c))
        # boards
        s.b={}
        for nm,*_ in BO+[('BACK',)]:
            root,comps=B.add_board(nm,LOOK['mask']);P=[]
            for i,c in enumerate(comps):
                if nm=='OBC2' and ' BT1' in c.name and abs(c.matrix_basis.translation.x-3.11)<.02:bpy.data.objects.remove(c);continue
                m=c.matrix_basis.copy();bb=[m@Vector(q) for q in c.bound_box];z=sum(q.z for q in bb)/8;P.append((c,m,z<0,m.translation.x))
            s.b[nm]=dict(root=root,parts=P)
            if nm=='BATT':                           # 2S3P is six cells: the CAD holder carries three, so a second row of three sits under the first
                i=max((i for i,q in enumerate(P) if q[2]),key=lambda i:max(P[i][0].dimensions));h,m,*r=P[i];zc=sum(v[2] for v in h.bound_box)/8;FL=Matrix.Translation((0,0,zc))@Matrix.Diagonal((1,1,-1,1))@Matrix.Translation((0,0,-zc));P[i]=(h,m@FL,*r)      # the team's review: the upper holder is turned over, so the two cradles face each other
                c2=bpy.data.objects.new(h.name+' second row',h.data);bpy.data.collections[nm].objects.link(c2);c2.parent=h;c2.matrix_basis=FL@Matrix.Translation((0,0,CELLROW));s.cells=(h,c2)      # rides with the first row, so nothing new lands
        s._style();s._extras()
        s._cells()
        w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(0,0,0,1)
        w.cycles.sampling_method='NONE'                                                 # the sky lights almost nothing, and mapping 12K of stars cost 9 s a frame
        if LOOK['sky']:
            t=w.node_tree;e=t.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(HERE+'/sky.png');lp=t.nodes.new('ShaderNodeLightPath');mx=t.nodes.new('ShaderNodeMath');mx.operation='MULTIPLY_ADD';mx.inputs[1].default_value=.75;mx.inputs[2].default_value=.25
            bk_=t.nodes.new('ShaderNodeMix');bk_.data_type='RGBA';bk_.blend_type='SUBTRACT';bk_.clamp_result=True;bk_.inputs[0].default_value=1;bk_.inputs[7].default_value=(BLACKPT,BLACKPT,BLACKPT,1);t.links.new(e.outputs[0],bk_.inputs[6]);t.links.new(bk_.outputs[2],bg.inputs[0]);t.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);s.skyv=mx;t.links.new(mx.outputs[0],bg.inputs[1])
        s.L={}
        for n in('key','rim','fill','sweep','strip','rim2'):
            l=bpy.data.lights.new(n,'AREA');o=bpy.data.objects.new(n,l);sc.collection.objects.link(o);s.L[n]=o
        s.L['key'].data.color=LOOK['key'];s.L['rim'].data.color=LOOK['rim'];s.L['rim2'].data.color=(.70,.80,1)
        cd=bpy.data.cameras.new('cam');s.cam=bpy.data.objects.new('cam',cd);sc.collection.objects.link(s.cam);sc.camera=s.cam;cd.clip_start=.05;cd.clip_end=5000
        s._path()
    def _style(s):
        s.pulse={}
        for m in bpy.data.materials:
            if not m.use_nodes:continue
            N=m.node_tree.nodes
            if 'Current mm' in N:
                for n in N:
                    if n.type=='VALTORGB':s._ramp(m,n)
                    if n.type=='BSDF_PRINCIPLED':n.inputs['Roughness'].default_value=.42;n.inputs['Coat Weight'].default_value=0
                s.pulse[m.name]=(N['Current mm'].outputs[0],N['Current level'].outputs[0])
            elif m.name.startswith('FR4'):
                p=next(n for n in N if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(.007,.007,.008,1)
            elif m.name.startswith('c('):
                p=next((n for n in N if n.type=='BSDF_PRINCIPLED'),None)
                if p:                                    # pull coloured plastics toward the reference film's dark greys, keep golds
                    c=p.inputs['Base Color'].default_value;l=.3*c[0]+.6*c[1]+.1*c[2];gold=c[0]>c[2]*1.6 and p.inputs['Metallic'].default_value>.5
                    if not gold:
                        k=.22 if p.inputs['Metallic'].default_value<.5 else .55;p.inputs['Base Color'].default_value=(*[lerp(x,l,.75)*k+.004 for x in c[:3]],1)
    def _ramp(s,m,n):
        if VIOLET:n.color_ramp.elements[0].color=(.03,.22,1,1);n.color_ramp.elements[1].color=(.60,.92,1,1);return
        if not MILKY:n.color_ramp.elements[0].color=(*AMB,1);n.color_ramp.elements[1].color=(*HOT,1);return
        # Milky Way trace colour: a warped galactic band laid across the board in UV space. Core cream-gold, dust rose, arms violet, halo star blue
        t=m.node_tree;N=t.nodes.new;L=t.links.new;tc=N('ShaderNodeTexCoord');mp=N('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(0,0,.60);mp.inputs['Location'].default_value=(-.12,-.72,0);L(tc.outputs['UV'],mp.inputs[0])
        nz=N('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=3.2;nz.inputs['Detail'].default_value=5;L(tc.outputs['UV'],nz.inputs['Vector']);sp=N('ShaderNodeSeparateXYZ');L(mp.outputs[0],sp.inputs[0])
        def M(op,a,b):
            x=N('ShaderNodeMath');x.operation=op
            for i,v in enumerate((a,b)):
                if v is None:continue
                if isinstance(v,(int,float)):x.inputs[i].default_value=v
                else:L(v,x.inputs[i])
            return x.outputs[0]
        d=M('ABSOLUTE',M('ADD',sp.outputs[1],M('MULTIPLY',M('SUBTRACT',nz.outputs[0],.5),.75)),None);cr=N('ShaderNodeValToRGB');cr.color_ramp.interpolation='B_SPLINE'
        E=cr.color_ramp.elements;E[0].position=0;E[0].color=(1,.62,.26,1);E[1].position=.62;E[1].color=(.05,.16,1,1)
        for p,c in((.10,(1,.36,.13,1)),(.22,(.85,.14,.24,1)),(.36,(.36,.11,.85,1))):q=E.new(p);q.color=c
        L(d,cr.inputs[0]);mx=N('ShaderNodeMix');mx.data_type='RGBA';tail=n.inputs[0].links[0].from_socket;L(M('POWER',tail,2.2),mx.inputs[0]);L(cr.outputs[0],mx.inputs[6]);mx.inputs[7].default_value=(1,.95,.90,1)
        p=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED');L(mx.outputs[2],p.inputs['Emission Color'])
    def _cells(s):                                      # the team's second review: the 18650 cells themselves, three in each holder. They ride with the holders, so nothing new lands
        import bmesh;bm=bmesh.new();R=Matrix.Rotation(math.pi/2,4,'X')
        for x in CELLX:                                  # cradle centres measured from the holder's mesh: cells lie along y, 65 mm long, 18.3 mm across
            bmesh.ops.create_cone(bm,cap_ends=True,segments=40,radius1=.915,radius2=.915,depth=6.5,matrix=Matrix.Translation((x,-3.05,1.37))@R)
            bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=.28,radius2=.28,depth=.14,matrix=Matrix.Translation((x,.2+.06,1.37))@R)      # the positive button
        for f in bm.faces:f.smooth=abs(f.normal.y)<.5;f.material_index=0 if f.smooth and max(math.hypot(v.co.x-x,v.co.z-1.37) for v in f.verts for x in CELLX if abs(v.co.x-x)<.93)>.5 else 1
        me=bpy.data.meshes.new('18650 cells');bm.to_mesh(me);bm.free();me.materials.append(s._mat('Cell sleeve',(.06,.22,.30),0,.42));me.materials.append(s._mat('Cell cap',(.72,.72,.70),1,.32));s.cellobs=[]
        for h in s.cells:
            o=bpy.data.objects.new('18650 cells',me);bpy.data.collections['BATT'].objects.link(o);o.parent=h;s.cellobs.append(o)
    def _mat(s,name,c,metal=0,rough=.4,em=0):
        m=bpy.data.materials.new(name);m.use_nodes=True;p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=em;return m
    def _extras(s):
        # RP2350: the Altium footprint has no 3D body, so add its 10 x 10 mm QFN-80 package
        blk=s._mat('qfn',(.006,.006,.007),0,.35);bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.name='RP2350';o.scale=(1,1,.085);o.data.materials.append(blk);o.parent=s.b['OBC2']['root'];m=Matrix.Translation((.03,1.04,.08+.0425))@Matrix.Diagonal((1,1,.085,1));o.matrix_basis=m;s.b['OBC2']['parts'].append((o,m,False,0))
        # hero chip outlines
        s.edge={};e=s._mat('edge',LOOK['edge'],0,.5,9);s.edgem=e
        for nm,a,b,c,z,l,h in BO:
            best=None
            for q,m,bot,x in s.b[nm]['parts']:
                bb=[m@Vector(v) for v in q.bound_box];lo=[min(v[i] for v in bb) for i in range(3)];hi=[max(v[i] for v in bb) for i in range(3)]
                d=math.hypot((lo[0]+hi[0])/2-h[0]/10,(lo[1]+hi[1])/2-h[1]/10)
                if not bot and hi[0]-lo[0]<2 and (best is None or d<best[0]):best=(d,lo,hi)
            _,lo,hi=best;cu=bpy.data.curves.new('edge','CURVE');cu.dimensions='3D';cu.bevel_depth=.006
            for zz in(hi[2]+.004,.09):
                sp=cu.splines.new('POLY');sp.points.add(3);sp.use_cyclic_u=True
                for p,(x,y) in zip(sp.points,((lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1]))):p.co=(x,y,zz,1)
            cu.materials.append(e);q=bpy.data.objects.new('edge '+nm,cu);s.sc.collection.objects.link(q);q.parent=s.b[nm]['root'];s.edge[nm]=q;s.b[nm]['hero']=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,hi[2]));s.b[nm]['half']=(hi[0]-lo[0])/2
        # wiring (routes are a proposal, there is no harness in the CAD), satellite cm
        cols=[(.75,.03,.02),(.03,.03,.034),(.85,.55,.03),(.04,.2,.75),(.75,.75,.75)];W=[s._mat('wire%d'%i,c,0,.35) for i,c in enumerate(cols)]
        # wires.json holds routes found through free space in the CAD (route_wires.py), so nothing passes through metal
        s.wires=[];f_=T['frame'];up=Vector((0,0,1))
        START={'DANT':-.3,'LUM_TOP':.2,'LUM':.9,'MID_B':1.5,'MID_A':2.1,'SOL1':4.6,'SOL2':5.0,'SW1':5.3,'SW2':5.6};END={'DANT':WIRES,'LUM_TOP':WIRES-.3,'LUM':WIRES-1.2,'MID_B':WIRES-1.9,'MID_A':WIRES-1.5,'SOL1':8,'SOL2':8.4,'SW1':8.6,'SW2':8.8}
        for ri,b in enumerate(json.load(open(HERE+'/wires.json'))):
            r=[Vector(q) for q in b['p']];r=[Vector(b['a'])]*(b['name'][0]!='S')+r
            if (Vector(b['b'])-r[-1]).length<.6:r.append(Vector(b['b']))
            fr=[];nx=Vector((1,0,0))
            for q in range(len(r)):                       # carry one frame along the bundle so the wires stay side by side round the bends
                tg=(r[min(q+1,len(r)-1)]-r[max(q-1,0)]).normalized();nx=(nx-tg*nx.dot(tg)).normalized();fr.append((nx.copy(),tg.cross(nx)))
            for j in range(b['n']):
                cu=bpy.data.curves.new('wire','CURVE');cu.dimensions='3D';cu.bevel_depth=.045;cu.bevel_resolution=3;cu.resolution_u=10;cu.use_fill_caps=True;cu.bevel_factor_mapping_end='SPLINE';sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(r)-1)
                for q,(p,c) in enumerate(zip(sp.bezier_points,r)):
                    a=j*2*math.pi/b['n']+.12*q;p.co=c+(fr[q][0]*math.cos(a)+fr[q][1]*math.sin(a))*b['r'];p.handle_left_type=p.handle_right_type='AUTO'
                cu.materials.append(W[(j+ri)%5]);o=bpy.data.objects.new('wire',cu);s.sc.collection.objects.link(o);s.wires.append((o,cu,f_+START[b['name']]+j*.09,f_+END[b['name']]-(b['n']-j)*.07))
    def bz(s,nm,t):                                     # board height, cm
        r=next(b for b in BO if b[0]==nm);u=.60*ramp(t,T['back']-.3,T['back']+4.2)+.40*ramp(t,T['stack']-.2,T['frame']-.4) if nm!='DANT' else .68*ramp(t,T['back']-.3,T['back']+4.2)+.32*ramp(t,T['rails']+1.2,T['rails']+4.0)
        return (r[4]-CEN[1])/10+.08+r[5]*(1-u)
    def _path(s):
        P=[];G=[];Lz=[];F=[];z0=s.bz('BATT',0);c=R2@Vector((.10,-.36,0))                 # SDSL logo on the battery board
        # opening macro: camera "up" on the logo is board +y = satellite -X
        P+=[(0,(c.x+1.2,c.y,z0+3.75)),(1.8,(c.x+1.35,c.y+.06,z0+3.4))];G+=[(0,(c.x+.12,c.y,z0)),(1.8,(c.x+.12,c.y,z0))];Lz+=[(0,(62,0,0)),(1.8,(62,0,0))];F+=[(0,(2.8,0,0)),(1.8,(2.8,0,0))]
        az=math.radians(0);s.az={}
        for i,(nm,a,b,e,z,l,h) in enumerate(BO):
            zc=s.bz(nm,0)
            for tt,da,d,el in((a+(1.3 if i else 1.5),-26,23,22),(b,0,18.4 if nm!='DANT' else 19.8,38),(e-.55,22,17.0 if nm!='DANT' else 18.6,42)):
                A=math.radians(12+i*62+da);E=math.radians(el);o=Vector((math.cos(E)*math.cos(A),math.cos(E)*math.sin(A),math.sin(E)));r=Vector((-math.sin(A),math.cos(A),0));g=Vector((0,0,zc))-r*1.9
                P.append((tt,g+o*d));G.append((tt,g));Lz.append((tt,(45,0,0)));F.append((tt,(2.6,0,0)))
        def orb(tt,A,E,d,g,l=45,f=6):A,E=math.radians(A),math.radians(E);g=Vector(g);P.append((tt,g+Vector((math.cos(E)*math.cos(A),math.cos(E)*math.sin(A),math.sin(E)))*d));G.append((tt,g));Lz.append((tt,(l,0,0)));F.append((tt,(f,0,0)))
        b_=T['back'];f_=T['frame'];t0=e-.55;A0=math.degrees(A);n_=16
        for q in range(1,n_+1):                       # pull back from the antenna board, keeping it in the top of the picture while the others come into view
            tt=lerp(t0,b_+4.0,q/n_);k=ramp(tt,t0,b_+4.0);d=math.exp(lerp(math.log(18.6),math.log(108),k));w=ramp(tt,t0,t0+2.2);gz=lerp(zc,s.bz('DANT',tt)-.165*d,w);gx=g*(1-k);orb(tt,lerp(A0,322,k),lerp(42,17,k),d,(gx.x,gx.y,gz),45,lerp(2.6,8,k))
        for tt,*q in((f_-.6,356,22,50,(0,0,-6.8)),(f_+2.6,384,15,50,(0,0,-3.6),45,8),(f_+5.6,412,12,64,(0,0,.6),45,9),(f_+8.4,440,12,88,(0,0,.4),45,11),(f_+11.6,472,11,96,(0,0,0),45,11),(T['black'],508,8,86,(0,0,.3),45,11)):orb(f_*0+tt,*q)
        a_=math.radians(442);s.RIGHT=Vector((-math.sin(a_),math.cos(a_),0))
        # the camera moves in angle, height and log distance around its target, so a pull-back grows evenly instead of whipping away
        S=[];last=None
        for (tt,p),(_,g) in zip(P,G):
            v=Vector(p)-Vector(g);A=math.atan2(v.y,v.x)
            if last is not None:A+=2*math.pi*round((last-A)/(2*math.pi))
            last=A;S.append((tt,(A,math.asin(v.z/v.length),math.log(v.length))))
        s.S=Keys(S)
        s.P,s.G,s.Lz,s.F=Keys(P),Keys(G),Keys(Lz),Keys(F)
    def _soft(s,K,t):                                  # round off the starts and stops of the hops between boards; elsewhere the path is untouched
        w=max(ramp(t,e-2.0,e-1.2)*(1-ramp(t,b2+.5,b2+1.5)) for (_,_,_,e,*_),(_,_,b2,*_) in zip(BO[:-1],BO[1:]))
        if w<=0:return K(t)
        v=Vector((0,0,0));n=0
        for i in range(-12,13):q=math.exp(-.5*(i/5)**2);v+=K(t+i*.105)*q;n+=q
        return K(t).lerp(v/n,w)
    def _light(s,n,loc,tg,p,sz):
        o=s.L[n];loc,tg=Vector(loc),Vector(tg);o.data.energy=p;o.data.size=sz;o.hide_render=p<=.01;o.matrix_world=Matrix.Translation(loc)@(tg-loc).to_track_quat('-Z','Y').to_matrix().to_4x4()
    def pose(s,t):
        up=Vector((0,0,1));g,(A,E_,Ld)=s._soft(s.G,t),s._soft(s.S,t);p=g+Vector((math.cos(E_)*math.cos(A),math.cos(E_)*math.sin(A),math.sin(E_)))*math.exp(Ld)
        # camera
        u=(Vector((-1,0,0)).lerp(up,ramp(t,1.9,3.6))).normalized();f=(g-p).normalized();r=f.cross(u).normalized();u=r.cross(f);s.cam.matrix_world=Matrix.Translation(p)@Matrix((r,u,-f)).transposed().to_4x4()
        d=s.cam.data;d.lens=s.Lz(t)[0];d.dof.use_dof=True;d.dof.focus_distance=(g-p).length;d.dof.aperture_fstop=s.F(t)[0]
        cur=None
        for nm,a,b,e,z,l,h in BO:
            bd=s.b[nm];vis=t>=(0 if nm=='BATT' else a-.1);zb=s.bz(nm,t);bd['root'].matrix_world=Matrix.Translation((0,0,zb))@R2
            for o in bd['root'].children_recursive:o.hide_render=not vis
            rnd=random.Random(nm)
            for c,m,bot,x in bd['parts']:
                q=rnd.random();td=a+1.15+(b-a-1.35)*(.55*(x/10+.5)+.45*q);k=1-ramp(t,td-.8,td+.35);dz=(5+7*q)*k*(-1 if bot else 1);c.matrix_basis=Matrix.Translation((0,0,dz))@m
                if nm=='BATT' and t<1.95:c.hide_render=True
            on=ramp(t,b-.1,b+.25)*(1-ramp(t,e-.3,e+.15));w=max(ramp(t,T['wake'],T['wake']+.5)*(1-ramp(t,T['black']-.4,T['black']-.05)),.8*ramp(t,T['back']-.4,T['back']+.8)*(1-ramp(t,T['frame']-.6,T['frame'])))
            mm_,lv=s.pulse[nm+' top'];mm2,lv2=s.pulse[nm+' bottom'];mm_.default_value=mm2.default_value=max(0,t-b)*PULSE;lv.default_value=lv2.default_value=.55*max(on,w)
            s.edge[nm].hide_render=on<.02 or not vis
            if nm=='BATT':s.cells[1].hide_render=s.cellobs[0].hide_render=s.cellobs[1].hide_render=s.cells[0].hide_render
            if on>.02:cur=(nm,on)
        # backplane swings in beside the stack
        k=1-ramp(t,T['back'],T['stack']);kk=ramp(t,T['back']-.2,T['back']+.6);bk=s.b['BACK'];x=(556.0-CEN[0])/10;z=(799.6-CEN[1])/10
        M=Matrix(((0,0,1,x-26*k),(1,0,0,0),(0,1,0,z+22*k),(0,0,0,1)));bk['root'].matrix_world=M
        for o in bk['root'].children_recursive:o.hide_render=t<T['back']-.2
        for q in(' top',' bottom'):s.pulse['BACK'+q][0].default_value=max(0,t-T['back'])*PULSE;s.pulse['BACK'+q][1].default_value=.55*ramp(t,T['back']+.5,T['back']+1)*(1-ramp(t,T['frame']-.5,T['frame']))
        # structure
        def side(n):                                  # along the face, away from the middle of the picture, so panels slide in from their own side
            q=up.cross(n);return q if q.dot(s.RIGHT)*n.dot(s.RIGHT)>0 else -q
        for g_,items in s.grp.items():
            for o,m,c in items:
                rad=Vector((c.x,c.y,0));n=rad.normalized() if rad.length>.5 else Vector((1,0,0))
                t0,dv={'base':(T['rails']-.7,up*-30),'rails':(T['rails'],rad*1.1+up*38),'plates':(T['rails']+.9,up*(34+c.z)),'payload':(T['rails']+1.5 if c.z>5 else T['rails']+.6,up*(38+c.z)),'hinge':(T['close']-.3,n*22),'panels':(T['close']+.1,n*26),'dpanels':(T['close']+1.4,n*30)}[g_]
                j=(sum(map(ord,o.name))%7)*.04 if g_ in('plates',) else 0
                if g_=='panels':                      # panel and its cells move as one: use the face, not the part
                    ax=0 if abs(c.x)>abs(c.y) else 1;n=Vector((math.copysign(1,c.x),0,0)) if ax==0 else Vector((0,math.copysign(1,c.y),0));dv=n*9+side(n)*62;j=.2*(ax*2+(c[ax]>0))
                if g_ in('dpanels','hinge'):
                    ax=0 if abs(c.x)>abs(c.y) else 1;n=Vector((math.copysign(1,c.x),0,0)) if ax==0 else Vector((0,math.copysign(1,c.y),0));dv=n*28 if g_=='hinge' else n*9+side(n)*62;j=.2*(ax*2+(c[ax]>0))
                a=t0+j-(1.0 if g_ in('rails','plates','payload','panels','dpanels') else 0)   # already moving when it enters, never appearing in view
                k=1-ramp(t,t0+j,t0+j+2.1) if a==t0+j else 1.9*(1-min(1,max(0,(t-a)/(t0+j+2.1-a))))**2.6
                o.matrix_world=Matrix.Translation(dv*k)@m;o.hide_render=t<a-.02
        for o,cu,a,b in s.wires:                      # an almost steady climb: they never stop and wait
            v=min(max((t-a)/(b-a),0),1);v=v+.5*(v*v*(3-2*v)-v)*.5;cu.bevel_factor_end=v;o.hide_render=v<.002
        # light rides with the subject
        z=g.z;lg=1-ramp(t,1.7,2.6);bo=ramp(t,1.9,3.0);dim=1
        for nm,a,b,e,*_ in BO:dim=min(dim,1-.58*ramp(t,b-.2,b+.4)*(1-ramp(t,e-.4,e+.3)))
        rr=r;ff=Vector((f.x,f.y,0)).normalized()
        s._light('sweep',Vector((1.4,lerp(-6.5,2.2,min(t/2.0,1)),z+1.6)),(-.1,lerp(-2.5,.8,min(t/2,1)),z),34*ramp(t,.1,.5)*lg,.6)
        c=Vector((0,0,z));b_=T['back'];big=ramp(t,b_-.2,b_+3.0);dd=(g-p).length;kb=min(1.05,(dd/80)**1.4)*(1+1.1*ramp(t,b_+.6,b_+2.4)*(1-ramp(t,T['frame']-1.0,T['frame']+1.0))+.9*ramp(t,T['frame'],T['frame']+2)*(1-ramp(t,T['close'],T['close']+2.5)));hero=ramp(t,T['wake']-1.6,T['wake']+1.4)
        near=dict(key=(-rr*8+ff*9+up*12,1500*bo*dim,7),rim=(rr*9+ff*8+up*4,420*bo*dim,1.6),fill=(-ff*13+up*7-rr*2,300*bo*dim,9))
        far=dict(key=(-rr*42+ff*lerp(10,-14,hero)+up*lerp(34,24,hero),lerp(82000*kb,62000,hero),lerp(16,20,hero)),rim=(rr*40+ff*30+up*14,lerp(60000*kb,230000,hero),7),fill=(-ff*50+up*6+rr*lerp(12,20,hero),lerp(21000*kb,26000,hero),30))
        for k_ in near:                               # slide each lamp out while the light landing on the subject changes smoothly
            (v0,e0,s0),(v1,e1,s1)=near[k_],far[k_];v=v0.normalized().lerp(v1.normalized(),big).normalized()*math.exp(lerp(math.log(v0.length),math.log(v1.length),big))
            s._light(k_,c+v,c,lerp(e0/v0.length_squared,e1/v1.length_squared,big)*v.length_squared,lerp(s0,s1,big))
        # hero: a second rim behind the left edge, and a tall softbox whose reflection slides across the cells
        s._light('rim2',c-rr*36+ff*34+up*10,c,210000*hero,7);sw=lerp(-46,30,ramp(t,T['wake']-.4,T['wake']+4.2));s._light('strip',c+rr*sw-ff*40+up*4,c,46000*hero*ramp(t,T["wake"]-.4,T["wake"]+.8),7)
        fade=1-ramp(t,T['black']-.12,T['black'])
        if t>T['black']-.12:
            for o in s.L.values():o.data.energy*=fade
        if LOOK['sky']:s.skyv.inputs[1].default_value=.75*fade;s.skyv.inputs[2].default_value=.25*fade
        bpy.context.view_layer.update();return cur
def gpu():
    try:
        p=bpy.context.preferences.addons['cycles'].preferences
        for k in('OPTIX','CUDA'):
            try:p.compute_device_type=k
            except TypeError:continue
            p.refresh_devices();g=[d for d in p.devices if d.type==k]
            if g:
                for d in p.devices:d.use=d.type==k
                bpy.context.scene.cycles.device='GPU';print('GPU',k,g[0].name);return
    except Exception as e:print('GPU setup skipped',e)
    print('No RTX found, using CPU')
if __name__=='__main__':
    from bpy_extras.object_utils import world_to_camera_view as w2c
    p=argparse.ArgumentParser();p.add_argument('--stills');p.add_argument('--range',nargs=2,type=float);p.add_argument('--fps',type=int,default=30);p.add_argument('--pct',type=int,default=50);p.add_argument('--samples',type=int,default=24);p.add_argument('--out',default='out');p.add_argument('--look');p.add_argument('--engine',default='cycles');a=p.parse_args()
    F=Film();sc=F.sc;sc.render.engine='CYCLES' if a.engine=='cycles' else next(e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items if 'EEVEE' in e.identifier) if len(bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items) else 'BLENDER_EEVEE';gpu();cy=sc.cycles;cy.samples=a.samples;cy.use_denoising=True;cy.max_bounces=5;cy.sample_clamp_indirect=4;sc.render.use_persistent_data=True
    sc.render.resolution_x,sc.render.resolution_y=1280,720;sc.render.resolution_percentage=a.pct;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';os.makedirs(a.out,exist_ok=True);J={}
    jf=a.out+'/labels.json'
    if os.path.exists(jf):J=json.load(open(jf))
    jobs=[(t,f'{t:05.1f}') for t in map(float,a.stills.split(','))] if a.stills else [(a.range[0]+i/a.fps,f'{i:05d}') for i in range(round((a.range[1]-a.range[0])*a.fps))]
    for t,n in jobs:
        if a.range and os.path.exists(f'{a.out}/{n}.png'):continue
        cur=F.pose(t)
        if cur:
            nm=cur[0];b=F.b[nm];M=b['root'].matrix_world;v=w2c(sc,F.cam,M@b['hero']);e=min(w2c(sc,F.cam,M@(b['hero']+Vector((x*b['half'],y*b['half'],0)))).x for x in(-1,1) for y in(-1,1));J[n]=[nm,v.x,1-v.y,e]
        sc.render.filepath=os.path.abspath(f'{a.out}/{n}.png');bpy.ops.render.render(write_still=True);print('STILL',n,cur,flush=True)
        json.dump(J,open(jf,'w'))
