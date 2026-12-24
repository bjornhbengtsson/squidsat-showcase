import os,bpy,pickle,sys,math,numpy as np,random
from mathutils import Matrix,Vector
def newmat(n):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();return m,t
MC={}
def comp_mat(c):
    c=tuple(round(x,2) for x in c)
    if c in MC:return MC[c]
    m,t=newmat('c%s'%(c,));o=t.nodes.new('ShaderNodeOutputMaterial');p=t.nodes.new('ShaderNodeBsdfPrincipled');l=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c];p.inputs['Base Color'].default_value=(*l,1)
    sat=max(c)-min(c);metal=(sat<.09 and .55<max(c)<.93) or (c[0]>.6 and c[1]>.45 and c[2]<.55*c[0] and sat>.2)
    p.inputs['Metallic'].default_value=1 if metal else 0;p.inputs['Roughness'].default_value=.28 if metal else .42;t.links.new(p.outputs[0],o.inputs[0]);MC[c]=m;return m
def board_mat(name,od,side,mask,copper=(.95,.62,.25)):
    m,t=newmat(name);N=t.nodes.new;L=t.links.new
    o=N('ShaderNodeOutputMaterial');p=N('ShaderNodeBsdfPrincipled')
    def img(f,interp='Linear'):
        i=N('ShaderNodeTexImage');i.image=bpy.data.images.load(f'{od}/{side}_{f}.png');i.image.colorspace_settings.name='Non-Color';i.interpolation=interp;return i
    mk=img('masks');s=N('ShaderNodeSeparateColor');L(mk.outputs[0],s.inputs[0])   # R=copper G=exposed B=silk (BGR on disk)
    def mix(f,a,b):
        x=N('ShaderNodeMix');x.data_type='RGBA'
        if hasattr(f,'links'):L(f,x.inputs[0])
        for v,k in((a,6),(b,7)):
            if isinstance(v,tuple):x.inputs[k].default_value=(*v,1)
            else:L(v,x.inputs[k])
        return x.outputs[2]
    def M(op,a,b=None):
        x=N('ShaderNodeMath');x.operation=op
        for i,v in enumerate((a,b)):
            if v is None:continue
            if isinstance(v,(int,float)):x.inputs[i].default_value=v
            else:L(v,x.inputs[i])
        return x.outputs[0]
    base=mix(s.outputs[0],tuple(c*.45 for c in mask),mask);ex=M('MULTIPLY',s.outputs[0],s.outputs[1]);base=mix(ex,base,copper);base=mix(M('MULTIPLY',s.outputs[2],M('SUBTRACT',1,s.outputs[1])),base,(.82,.82,.82))
    hole=img('hole');base=mix(hole.outputs[0],base,(.004,.004,.004));L(base,p.inputs['Base Color']);L(M('MULTIPLY',ex,M('SUBTRACT',1,hole.outputs[0])),p.inputs['Metallic']);p.inputs['Roughness'].default_value=.3;p.inputs['Coat Weight'].default_value=.4
    b=N('ShaderNodeBump');b.inputs['Strength'].default_value=.25;b.inputs['Distance'].default_value=.05;L(s.outputs[0],b.inputs['Height']);L(b.outputs[0],p.inputs['Normal'])
    # current: bright heads running out along each net from its driving pin, with an exponential tail
    d=img('dist','Closest');n=img('net','Closest');mm_=M('MULTIPLY',d.outputs[0],65535/200.);on=M('GREATER_THAN',n.outputs[0],.02)
    front=N('ShaderNodeValue');front.name='Current mm';front.outputs[0].default_value=30
    ph=M('MULTIPLY',n.outputs[0],37.0);x=M('SUBTRACT',M('ADD',front.outputs[0],ph),mm_);y=M('FLOORED_MODULO',x,26.0);tail=M('EXPONENT',M('DIVIDE',y,-4.5));gate=M('GREATER_THAN',x,0)
    amt=N('ShaderNodeValue');amt.name='Current level';amt.outputs[0].default_value=1
    e=M('MULTIPLY',M('MULTIPLY',M('ADD',M('MULTIPLY',tail,9.),.12),on),M('MULTIPLY',gate,amt.outputs[0]))
    cr=N('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(.02,.35,1,1);cr.color_ramp.elements[1].color=(.55,.95,1,1);L(tail,cr.inputs[0]);L(cr.outputs[0],p.inputs['Emission Color']);L(e,p.inputs['Emission Strength'])
    L(p.outputs[0],o.inputs[0]);return m
def add_board(name,mask,S=.1,T=1.6):
    od=os.path.join(os.path.dirname(os.path.abspath(__file__)),'bd',name);b=pickle.load(open(od+'/board.pkl','rb'));col=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(col);root=bpy.data.objects.new(name,None);col.objects.link(root)
    P=b['outline'];w,h=b['size'];n=len(P);V=[(x*S,y*S,z*S) for z in(-T/2,T/2) for x,y in P];F=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    me=bpy.data.meshes.new(name);me.from_pydata(V,[],F);u=me.uv_layers.new()
    for lp in me.loops:
        x,y,z=V[lp.vertex_index];u.data[lp.index].uv=(x/S/w+.5,y/S/h+.5)
    em,t=newmat(name+' edge');o=t.nodes.new('ShaderNodeOutputMaterial');p=t.nodes.new('ShaderNodeBsdfPrincipled');p.inputs['Base Color'].default_value=(.32,.28,.14,1);t.links.new(p.outputs[0],o.inputs[0])
    for m in(board_mat(name+' top',od,'top',mask),board_mat(name+' bottom',od,'bot',mask),em):me.materials.append(m)
    me.polygons[0].material_index=1;me.polygons[1].material_index=0
    for q in me.polygons[2:]:q.material_index=2
    ob=bpy.data.objects.new(name+' PCB',me);col.objects.link(ob);ob.parent=root;comps=[]
    for a in b['parts']:
        V=[];F=[];mi=[];ms=[]
        for c,v,t in a['meshes']:
            k=len(V);V+=(v*S).tolist();F+=(t+k).tolist();m=comp_mat(c);ms.append(m) if m not in ms else None;mi+=[ms.index(m)]*len(t)
        me=bpy.data.meshes.new(a['ref']);me.from_pydata(V,[],F);[me.materials.append(m) for m in ms];me.polygons.foreach_set('material_index',mi);me.polygons.foreach_set('use_smooth',[True]*len(F));me.update();me.set_sharp_from_angle(angle=.5)
        ob=bpy.data.objects.new(f"{name} {a['ref']}",me);col.objects.link(ob);ob.parent=root;M=Matrix.Translation((a['x']*S,a['y']*S,(-T/2 if a['bot'] else T/2)*S))
        if a['bot']:M=M@Matrix.Rotation(math.pi,4,'X')
        ob.matrix_local=M;comps.append(ob)
    return root,comps
if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';cy=sc.cycles;cy.samples=32;cy.use_denoising=True;cy.max_bounces=5;cy.sample_clamp_indirect=4
    sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.view_settings.view_transform='AgX'
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.006,.008,.014,1)
    add_board(sys.argv[1],eval(sys.argv[2]))
    def area(p,sz,e,c):
        l=bpy.data.lights.new('a','AREA');l.size=sz;l.energy=e;l.color=c;o=bpy.data.objects.new('a',l);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(-Vector(p)).to_track_quat('-Z','Y').to_euler()
    area((-9,7,9),7,420,(.75,.85,1));area((10,-3,5),4,260,(1,.72,.5));area((0,12,3),8,160,(.4,.55,1))
    cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co;cam.lens=55
    for i,(p,tg) in enumerate((((-4,-12,9.5),(0,0,0)),((-5.2,-3.8,2.6),(-.6,.2,0)))):
        co.location=p;co.rotation_euler=(Vector(tg)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.dof.use_dof=i==1;cam.dof.focus_distance=(Vector(tg)-Vector(p)).length;cam.dof.aperture_fstop=.9
        sc.render.filepath=f'{sys.argv[1]}_{i}.png';bpy.ops.render.render(write_still=True)
