# Miniature patch antenna (MPA), 8.4 x 8.4 cm near 433 MHz (SQ-019 PDR). The copper pattern is traced from the team's own
# layout picture (tex/mpa_patch.png: white = copper, black = substrate showing through the slots).
# The team's review of 30 Dec 2026 puts the patch on the sides of the bottom unit, in place of the solar cells there.
# Units: 1 = 100 mm, in SquidSat's own frame (z along the long axis, the bottom unit is z < -0.55).
import bpy,os,numpy as np
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__))
SIZE=.84;FACE=.52;LIFT=.003
def material():
    m=bpy.data.materials.get('MPA patch')
    if m:return m
    m=bpy.data.materials.new('MPA patch');m.use_nodes=True;t=m.node_tree;p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    i=t.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(HERE+'/tex/mpa_patch.png');i.image.colorspace_settings.name='Non-Color';i.extension='EXTEND'
    x=t.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.inputs[6].default_value=(.012,.030,.024,1);x.inputs[7].default_value=(.72,.36,.18,1)      # bare substrate, copper
    t.links.new(i.outputs[0],x.inputs[0]);t.links.new(x.outputs[2],p.inputs['Base Color']);t.links.new(i.outputs[0],p.inputs['Metallic'])
    r=t.nodes.new('ShaderNodeMapRange');r.inputs[3].default_value=.55;r.inputs[4].default_value=.34;t.links.new(i.outputs[0],r.inputs[0]);t.links.new(r.outputs[0],p.inputs['Roughness'])
    b=t.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.35;b.inputs['Distance'].default_value=.002;t.links.new(i.outputs[0],b.inputs['Height']);t.links.new(b.outputs[0],p.inputs['Normal'])
    # the slots can light up (science shot): 'MPA glow' is 0 everywhere else
    g=t.nodes.new('ShaderNodeTexImage');g.image=bpy.data.images.load(HERE+'/tex/mpa_slots.png');g.image.colorspace_settings.name='Non-Color';g.extension='EXTEND'
    v=t.nodes.new('ShaderNodeValue');v.name='MPA glow';v.outputs[0].default_value=0;mu=t.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';t.links.new(g.outputs[0],mu.inputs[0]);t.links.new(v.outputs[0],mu.inputs[1])
    p.inputs['Emission Color'].default_value=(1,.62,.26,1);t.links.new(mu.outputs[0],p.inputs['Emission Strength'])
    return m
def glow(x):bpy.data.materials['MPA patch'].node_tree.nodes['MPA glow'].outputs[0].default_value=x
def quad(name,c,n,size=SIZE):                  # a square facing n, centred on c, its top edge towards +z
    c,n=Vector(c),Vector(n);up=Vector((0,0,1));u=up.cross(n);h=size/2
    me=bpy.data.meshes.new(name);me.from_pydata([c-u*h-up*h,c+u*h-up*h,c+u*h+up*h,c-u*h+up*h],[],[(0,1,2,3)]);uv=me.uv_layers.new()
    for l,q in zip(uv.data,((0,0),(1,0),(1,1),(0,1))):l.uv=q
    me.materials.append(material());o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);return o
def add_to_body(sat):
    """Take the solar cells off the four body faces of the bottom unit and put a patch antenna on each. Returns the patches."""
    I=sat.matrix_world.inverted();gone={}
    for o in list(sat.children):               # body panels only: the deployable panels hang from their hinges, not from SquidSat itself
        if o.type!='MESH' or not o.name.startswith(('Cell','Busbar','Bypass','Interconnect')):continue
        b=np.array([I@o.matrix_world@Vector(v) for v in o.bound_box]);c=(b.min(0)+b.max(0))/2
        if c[2]>-.43 or max(abs(c[0]),abs(c[1]))<.5:continue
        ax=0 if abs(c[0])>abs(c[1]) else 1;k=(ax,1 if c[ax]>0 else -1)
        if o.name.startswith('Cell'):gone.setdefault(k,[]).append((b[:,2].min(),b[:,2].max()))
        bpy.data.objects.remove(o)
    out=[]
    for (ax,sg),zz in sorted(gone.items()):
        n=[0,0,0];n[ax]=sg;z=(min(a for a,_ in zz)+max(b for _,b in zz))/2;c=Vector(n)*(FACE+LIFT)+Vector((0,0,z))
        o=quad('Cell MPA patch %s%s'%('+' if sg>0 else '-','XY'[ax]),c,n);o.parent=sat;out.append(o)      # 'Cell' in the name: it travels with its panel in the assembly
    return out
