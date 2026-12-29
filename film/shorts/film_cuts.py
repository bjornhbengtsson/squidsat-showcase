# The two shorts taken from the film's own scenes, re-framed for 9:16.
#   python3 film_cuts.py build|hello out_dir pct samples [first last step]
import sys,os,json,math
ARG=sys.argv[1:];OUT=os.path.abspath(ARG[1]);D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','scene');os.chdir(D);sys.path.insert(0,os.getcwd());sys.argv=['film.py','--look','milky']
import bpy
ez=lambda t,a,b:(lambda x:x*x*x*(x*(6*x-15)+10))(min(max((t-a)/(b-a),0),1))
os.makedirs(OUT,exist_ok=True)
if ARG[0]=='build':
    import film as M;F=M.Film();SPEED=1.2;T0=50.1;N=527                     # film time 50.1 to 71.2, a fifth faster; 0.5 s of it dissolves back into the first frames
    def pose(i):
        t=T0+i/30*SPEED;F.pose(min(t,71.05));h=ez(t,M.T['wake']-1.4,M.T['wake']+1.6);c=F.cam.data;c.lens=62+10*ez(t,54,57)-20*h;c.shift_y=.082*h
else:
    import ending as G;F=G.Ending();T0=62.3;N=294
    def pose(i):
        t=T0+i/30;F.pose(min(t,71.9),line=False);c=F.cam.data;c.sensor_fit='AUTO';c.shift_x=HX;c.shift_y=HY;c.lens*=HL
    HX,HY,HL=[float(x) for x in os.environ.get('H','-.115,-.075,.70').split(',')]
sc=F.sc;sc.render.resolution_x,sc.render.resolution_y=1080,1920;cy=sc.cycles;sc.render.engine='CYCLES';sc.render.use_persistent_data=True;sc.view_settings.view_transform='AgX' if ARG[0]=='build' else sc.view_settings.view_transform
if ARG[0]=='build':sc.view_settings.look='AgX - Medium High Contrast'
sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96;cy.use_denoising=True;cy.denoising_quality='FAST';cy.samples=int(ARG[3]);cy.max_bounces=4;cy.sample_clamp_indirect=4;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.05;sc.render.resolution_percentage=int(ARG[2])
a=[int(x) for x in ARG[4:7]];print('frames',N,flush=True)
if ARG[0]=='hello':                                   # the signal is drawn in the edit from these projected points: a narrow bundle from the antenna feed to one spot on the ground
    from bpy_extras.object_utils import world_to_camera_view as w2c
    from mathutils import Vector
    pose(round((65.4-T0)*30));dg=bpy.context.evaluated_depsgraph_get();Cw=F.cam.matrix_world.copy();c=F.cam.data;fr=[Cw@v for v in c.view_frame(scene=sc)]                      # corners: right top, right bottom, left bottom, left top
    def ground(x,y):
        q=fr[3]+(fr[0]-fr[3])*x+(fr[2]-fr[3])*y;d=(q-Cw.translation).normalized();o=Cw.translation
        for _ in range(12):
            ok,p,n,_i,ob,_m=sc.ray_cast(dg,o,d)
            if not ok:return None
            if 'earth' in ob.name.lower():return p
            o=p+d*1e-3
    G0=ground(.36,.79);print('ground',G0);SPR=[(.0,.0)]+[(.045*math.cos(a),.020*math.sin(a)) for a in [k*math.pi/4 for k in range(8)]];TG=[ground(.36+x,.79+y) or G0 for x,y in SPR];J={}
    for i in range(N):
        pose(i);O=F.sat.matrix_world@Vector((-.35,0,1.70)) if False else F.sat.matrix_world@Vector((0,0,1.70));J[i]=[[list(w2c(sc,F.cam,O.lerp(g,k/60)))[:2] for k in range(61)] for g in TG]
    json.dump(J,open(OUT+'/signal.json','w'))
for i in range(*(a or (0,N))):
    p=f'{OUT}/{i:05d}.jpg'
    if i>=N or os.path.exists(p):continue
    pose(i);sc.render.filepath=p+'.tmp.jpg';bpy.ops.render.render(write_still=True);os.replace(p+'.tmp.jpg',p)
print('ALLDONE')
