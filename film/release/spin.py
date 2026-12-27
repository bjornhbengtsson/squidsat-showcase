# SquidSat for the footage half: slides out straight, then tumbles at one constant rate, as a free body does. Writes spin/NNNN.png, one per film frame.
import bpy,json,math,sys,os,numpy as np
from mathutils import Matrix,Vector,Quaternion
sys.path.insert(0,'.');src=open('release.py').read().split("if __name__")[0];exec(src)
ZS=6.;PX=440;W1=(9.0,11.0)                               # sprite zoom (px per footage px), size, spin in deg/s: in the picture plane, about its own long axis
S0=SAT_EXIT=49.4                                          # source frame when the tail clears the pod
if __name__=='__main__':
    bpy.ops.wm.open_mainfile(filepath='/home/claude/cubesat_follow.blend');sc=bpy.context.scene;info=json.load(open('/home/claude/info.json'));ks=[i[3] for i in info]
    for c in bpy.data.collections:
        if c.name.startswith(('ISS','Footage')):
            for o in c.objects:o.animation_data_clear();o.hide_render=True
    for o in bpy.data.objects:
        if o.name.startswith(('Earth cap','Atmosphere','Stars')):o.visible_camera=False
    sat=bpy.data.objects['SquidSat'];cam=sc.camera;sc.frame_set(int(np.interp(48,ks,range(len(ks))))+1);bpy.context.view_layer.update()
    A0=sat.matrix_world.to_quaternion();C=cam.matrix_world.to_3x3().normalized();sat.animation_data_clear();cam.animation_data_clear();cam.data.animation_data_clear();sat.location=(0,0,0)
    cam.matrix_world=Matrix.Translation(C@Vector((0,0,61.5)))@C.to_4x4();cam.data.shift_x=cam.data.shift_y=0;cam.data.lens=9.85*ZS*61.5*36/PX
    r=sc.render;r.use_border=False;r.resolution_x=r.resolution_y=PX;r.resolution_percentage=100;r.film_transparent=True;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGBA';sc.cycles.samples=20
    sat.rotation_mode='QUATERNION';om=C@Vector((0,0,1))*math.radians(W1[0])+(A0@Vector((0,0,1)))*math.radians(W1[1]);ax=om.normalized();os.makedirs('/home/claude/spin',exist_ok=True)
    ts=np.arange(0,16,1/240);ex=float(ts[np.argmax([SAT(START+x)>=S0 for x in ts])]);print('exit',START+ex,'rate deg/s',math.degrees(om.length))
    for n in ([int(a) for a in sys.argv[1].split(',')] if len(sys.argv)>1 else range(112,int((TB-START)*FPS)+1)):
        t=START+n/FPS;d=t-(START+ex);tau=0 if d<=-.15 else (d+.15)**2/.6 if d<.15 else d              # .3 s to let go of the pod, constant after
        q=min(SAT(t),80);sc.frame_set(int(np.interp(q,ks,range(len(ks))))+1);sat.rotation_quaternion=Quaternion(ax,om.length*tau)@A0
        r.filepath=f'/home/claude/spin/{n:04d}.png';bpy.ops.render.render(write_still=True)
