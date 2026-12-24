# Luminosity payload, current design: the board rides out on a thin boom that unwinds from a housing.
# Dimensions are read off the team's SolidWorks side view, scaled so the bottom plate to metasurface edge is 97.15 mm.
# Not visible in that view and therefore assumed: every width along x, and the spool inside the housing.
# Units: 1 = 100 mm, in SquidSat's own frame. +y is the open face of the top unit.
import bpy,math
from mathutils import Matrix,Vector
TILT=math.radians(5);META=(0,.325,1.131);BOARD_Y=2.503;STOWED=-2.015;TRAVEL=-STOWED
OUTER=('Cell','Busbar','Bypass','Interconnect','PCB 3','Squid','3U','2U','D Solar','2.5')
def build(sat,coll):
    inv=sat.matrix_world.inverted()
    for o in list(sat.children_recursive):                       # retire the earlier short-rail version
        if o.type!='MESH' or o.name.startswith(OUTER) or(o.parent and o.parent.name.startswith('Hinge')):continue
        c=inv@(sum((o.matrix_world@Vector(b) for b in o.bound_box),Vector())/8)
        if .54<c.z<1.53:bpy.data.objects.remove(o)
    def mat(n,c,metal,rough):
        m=bpy.data.materials.get(n)
        if m:return m
        m=bpy.data.materials.new(n);m.use_nodes=True;p=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
    blk=mat('LUM black board',(.012,.012,.016),.1,.32);hous=mat('LUM housing',(.055,.055,.06),.55,.38);alu=mat('LUM aluminium',(.62,.63,.66),1,.30);steel=mat('LUM boom steel',(.62,.63,.68),.65,.34);cop=mat('LUM copper',(.72,.36,.18),1,.34);gold=mat('LUM gold pin',(.95,.62,.22),1,.28);res=mat('LUM adapter',(.10,.10,.115),0,.5)
    fixed=[];moving=[]
    def add(n,m,mt,bev=0):
        o=bpy.data.objects.new('LUM '+n,m);m.materials.append(mt);coll.objects.link(o);o.parent=sat
        if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=2
        return o
    def box(n,c,d,mt,rx=0,L=fixed,bev=.003):
        x,y,z=[q/2 for q in d];m=bpy.data.meshes.new(n);m.from_pydata([(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);o=add(n,m,mt,bev);o.matrix_basis=Matrix.Translation(c)@Matrix.Rotation(rx,4,'X');L.append(o);return o
    def cyl(n,c,r,h,mt,ax='Z',seg=32,L=fixed):
        V=[(r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),z) for z in(-h/2,h/2) for i in range(seg)];m=bpy.data.meshes.new(n);m.from_pydata(V,[],[(i,(i+1)%seg,seg+(i+1)%seg,seg+i) for i in range(seg)]+[tuple(range(seg))[::-1],tuple(range(seg,2*seg))]);o=add(n,m,mt,.002);o.matrix_basis=Matrix.Translation(c)@(Matrix.Rotation(math.pi/2,4,'Y') if ax=='X' else Matrix.Identity(4));L.append(o);return o
    box('lower deck',(0,.005,.585),(.95,.95,.017),blk);box('upper deck',(0,-.10,1.452),(.95,.74,.017),blk)
    for sx in(-1,1):box('upper deck side',(sx*.452,.375,1.452),(.045,.21,.017),blk)
    for x in(-.40,.40):
        for y in(-.42,.43):
            for z0,z1 in((.594,.915),(.918,1.233),(1.236,1.443)):cyl('post',(x,y,(z0+z1)/2),.0275,z1-z0,alu,seg=6)
    # boom housing: two side plates, bearing, spool
    for sx in(-1,1):
        box('housing side',(sx*.165,-.10,.897),(.03,.585,.605),hous,bev=.005);cyl('bearing outer',(sx*.184,-.11,.897),.085,.012,alu,'X');cyl('bearing race',(sx*.189,-.11,.897),.062,.012,hous,'X');cyl('bearing inner',(sx*.194,-.11,.897),.050,.012,alu,'X');cyl('shaft',(sx*.198,-.11,.897),.034,.018,steel,'X');cyl('guide pin',(sx*.182,.025,.897),.020,.012,alu,'X')
        for y in(-.345,.127):cyl('housing hole',(sx*.181,y,1.132),.017,.006,blk,'X')
        box('foot',(sx*.215,-.206,.610),(.09,.337,.033),hous);box('foot bracket',(sx*.190,-.305,.675),(.022,.135,.10),hous)
        for y in(-.182,-.102):cyl('foot screw',(sx*.225,y,.643),.030,.030,alu,seg=24)
        for y in(-.345,-.265):cyl('bracket screw',(sx*.205,y,.660),.018,.012,alu,'X')
    cyl('spool',(0,-.11,.897),.215,.27,steel,'X',64)
    # microcontroller board under the upper deck, header pins through it
    box('controller',(-.0,-.105,1.434),(.23,.57,.013),blk)
    for sx in(-1,1):
        for i in range(20):y=-.361+.027*i;box('pin',(sx*.095,y,1.475),(.007,.007,.10),gold,bev=0);box('pin base',(sx*.095,y,1.466),(.025,.025,.012),blk,bev=0)
    for y,d in((-.02,(.09,.05,.04)),(-.20,(.07,.07,.018)),(.07,(.05,.035,.03))):box('controller part',(0,y,1.42),d,hous)
    # tilted metasurface and its top wedge
    box('metasurface',META,(.84,.054,.852),cop,-TILT);box('metasurface mount',(0,.278,1.50),(.80,.105,.085),res)
    # boom tip: bracket and transmit/receive board
    box('tip bracket',(0,2.427,.692),(.30,.10,.133),hous,L=moving,bev=.004);box('transmit receive board',(0,BOARD_Y,1.043),(.80,.052,.848),blk,L=moving,bev=.004)
    for sx in(-.09,.09):cyl('tip screw',(sx,2.45,.622),.016,.014,alu,L=moving)
    # boom strip, a unit long in y and stretched to length: a shallow curved tape so it holds itself straight
    n=11;V=[];w=.125
    for y in(0,1):
        for dz in(0,.011):
            for i in range(n):x=-w+2*w*i/(n-1);V.append((x,y,.022*(x/w)**2+dz))
    q=lambda a,b,i:a*2*n+b*n+i;F=[]
    for i in range(n-1):F+=[(q(0,0,i),q(1,0,i),q(1,0,i+1),q(0,0,i+1)),(q(0,1,i),q(0,1,i+1),q(1,1,i+1),q(1,1,i)),(q(0,0,i),q(0,0,i+1),q(0,1,i+1),q(0,1,i)),(q(1,0,i),q(1,1,i),q(1,1,i+1),q(1,0,i+1))]
    F+=[(q(0,0,0),q(0,1,0),q(1,1,0),q(1,0,0)),(q(0,0,n-1),q(1,0,n-1),q(1,1,n-1),q(0,1,n-1))];m=bpy.data.meshes.new('boom');m.from_pydata(V,[],F);strip=add('boom',m,steel)
    P=dict(fixed=fixed,moving=moving,strip=strip,base=[o.matrix_basis.copy() for o in moving]);extend(P,0);bpy.context.view_layer.update();return P
def extend(P,u):                                                 # u: 0 stowed, 1 fully out
    d=STOWED*(1-u)
    for o,m in zip(P['moving'],P['base']):o.matrix_basis=Matrix.Translation((0,d,0))@m
    y0=-.05;P['strip'].matrix_basis=Matrix.Translation((0,y0,.672))@Matrix.Diagonal((1,2.38+d-y0,1,1))
