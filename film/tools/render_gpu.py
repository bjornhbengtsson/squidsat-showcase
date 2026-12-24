# Renders the SquidSat deploy shot on an RTX card, then encodes the MP4.
# Usage: blender -b squidsat_deploy_follow.blend -P render_gpu.py -- [percent] [first] [last]
# percent 100 = 1280x720, 150 = 1920x1080. Stop any time: rerunning skips finished frames.
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
pct = int(a[0]) if a else 150
f0 = int(a[1]) if len(a) > 1 else 1
f1 = int(a[2]) if len(a) > 2 else 582
here = os.path.dirname(bpy.data.filepath)
out = os.path.join(here, 'frames_%d' % pct); os.makedirs(out, exist_ok=True)
s = bpy.context.scene
used = 'CPU'
try:
    p = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try: p.compute_device_type = kind
        except TypeError: continue
        p.refresh_devices()
        gpus = [d for d in p.devices if d.type == kind]
        if gpus:
            for d in p.devices: d.use = d.type == kind
            s.cycles.device = 'GPU'; used = kind + ' ' + gpus[0].name
            s.cycles.samples = 64
            break
except Exception as e:
    print('GPU setup failed:', e)
print('RENDERING WITH', used, 'at', pct, '%')
s.render.resolution_percentage = pct
s.render.use_persistent_data = True
s.render.use_overwrite = False
s.render.use_placeholder = False
s.render.image_settings.file_format = 'PNG'
s.render.filepath = os.path.join(out, 'f')
s.frame_start, s.frame_end = f0, f1
bpy.ops.render.render(animation=True)

e = bpy.data.scenes.new('encode')
e.render.resolution_x = s.render.resolution_x * pct // 100
e.render.resolution_y = s.render.resolution_y * pct // 100
e.render.resolution_percentage = 100
e.render.fps = 30
e.view_settings.view_transform = 'Standard'
e.frame_start, e.frame_end = 1, f1 - f0 + 1
ed = e.sequence_editor_create()
strips = ed.strips if hasattr(ed, 'strips') else ed.sequences
names = ['f%04d.png' % f for f in range(f0, f1 + 1)]
st = strips.new_image('film', os.path.join(out, names[0]), 1, 1)
for n in names[1:]: st.elements.append(n)
st.frame_final_duration = len(names)
if f1 == 582:
    st.blend_type = 'ALPHA_OVER'
    n = len(names)
    st.blend_alpha = 1; st.keyframe_insert('blend_alpha', frame=n - 17)
    st.blend_alpha = 0; st.keyframe_insert('blend_alpha', frame=n)
im = e.render.image_settings
if hasattr(im, 'media_type'): im.media_type = 'VIDEO'
im.file_format = 'FFMPEG'
ff = e.render.ffmpeg
ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'HIGH'; ff.gopsize = 30
e.render.filepath = os.path.join(here, 'squidsat_deploy_follow_%dp.mp4' % e.render.resolution_y)
e.render.use_file_extension = False
bpy.ops.render.render(animation=True, scene='encode')
print('DONE', e.render.filepath)
