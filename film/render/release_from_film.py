# The release shot (film 1:12.8 to 1:26.8) is footage plus a small SquidSat with its panels still folded, so none of the
# team's changes show in it, and its working files (the GIF frames, the SquidSat pass) are not in the repo. This lifts those
# 420 frames from the first release instead.   python release_from_film.py squidsat_film_1_picture_only.mp4
import sys,os,subprocess;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import settings as S,imageio_ffmpeg
os.makedirs(S.OUT+'r',exist_ok=True)
subprocess.check_call([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-i',sys.argv[1],'-vf','select=between(n\\,2184\\,2603)','-fps_mode','passthrough','-start_number','0','-q:v','1','-qmin','1',S.OUT+'r/f%04d.jpg'])
open(S.OUT+'r/from_film.txt','w').write('lifted from '+os.path.basename(sys.argv[1])+'\n');print(len(os.listdir(S.OUT+'r'))-1,'frames')
