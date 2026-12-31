# Shared by the render scripts. Everything is set by environment variables so the same scripts run on any machine:
#   SQUID_OUT      folder for the rendered frames (a/ assembly, e/ orbit, s/ science, r/ release) and labels. Default: film/render/out
#   SQUID_W        width of the finished picture in pixels, 16:9. Default 1280
#   SQUID_FPS      30 or 60. Every event stays at the same time; 60 only adds frames in between. Default 30
#   SQUID_PCT      size the 3D is rendered at, as a percentage of SQUID_W (the cut scales it up). Default 70, as in the first release
#   SQUID_SAMPLES  Cycles samples per pixel. Default 8, as in the first release
#   SQUID_ONLY     optional "a-b,c-d": only these film frames (at SQUID_FPS), for stills and re-renders of one part
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__));SCENE=os.path.join(os.path.dirname(HERE),'scene')
OUT=os.environ.get('SQUID_OUT',os.path.join(HERE,'out')).replace('\\','/').rstrip('/')+'/'
W=int(os.environ.get('SQUID_W',1280));H=W*9//16;FPS=int(os.environ.get('SQUID_FPS',30));PCT=int(os.environ.get('SQUID_PCT',70));SAMPLES=int(os.environ.get('SQUID_SAMPLES',8))
assert FPS%30==0,'the film is timed in 30ths of a second'
K=FPS//30                                   # new frames per original frame
ONLY=[tuple(map(int,x.split('-'))) for x in os.environ.get('SQUID_ONLY','').split(',') if x]
def wanted(n):return not ONLY or any(a<=n<=b for a,b in ONLY)        # n: film frame at SQUID_FPS
LENGTH=5184*K                               # the locked length: 172.8 s
def setup(sc):                              # same Cycles settings as the first release, at the chosen size
    cy=sc.cycles;sc.render.resolution_x,sc.render.resolution_y=W,H;sc.render.resolution_percentage=PCT;cy.samples=SAMPLES;cy.use_denoising=True;sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96;sc.render.use_persistent_data=True
    for d in('a','e','s','r'):os.makedirs(OUT+d,exist_ok=True)
    gpu(sc)
def gpu(sc):                                # use an NVIDIA card when there is one (OptiX, then CUDA); otherwise the CPU, as before. SQUID_CPU=1 forces the CPU
    if os.environ.get('SQUID_CPU'):return
    try:
        import bpy;p=bpy.context.preferences.addons['cycles'].preferences
        for k in('OPTIX','CUDA'):
            try:p.compute_device_type=k
            except Exception:continue
            p.refresh_devices();g=[d for d in p.devices if d.type==k]
            if g:
                for d in p.devices:d.use=d.type==k
                sc.cycles.device='GPU';print('GPU',k,g[0].name);return
        print('no NVIDIA card found: rendering on the CPU')
    except Exception as e:print('GPU setup skipped',e)
def render(sc,p):
    import bpy
    sc.render.filepath=p+'.tmp.jpg';bpy.ops.render.render(write_still=True);os.replace(p+'.tmp.jpg',p)
