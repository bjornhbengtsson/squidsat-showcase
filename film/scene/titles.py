# Titles are drawn in 2D over the render, never baked into Blender.
# Drawn with Pillow from the font files in fonts/, so they look the same on any machine (no installed fonts needed).
import cv2,json,os,numpy as np,sys
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__))
LK=next((a.split('=')[1] for a in sys.argv if a.startswith('--look=')),'amber');AMB=dict(amber=(1,.64,.24),milky=(1,.80,.58),violet=(.55,.84,1))[LK];SB='film/sb' if LK=='amber' else 'film/'+LK;PRE='' if LK=='amber' else LK+'_'
# name: (title, subtitle lines, caption lines, stats lines, credit line or None)
# Facts from SSC26-P1-30 (the SquidSat SmallSat paper), except the eFuse part number, which is from the Altium BOM.
# Wording of the EPS, OBC, CONN and payload cards follows the SquidSat team's review of 30 Dec 2026.
TXT={'BATT':('BATTERY',['2S3P Li-ion Battery Board'],['Overcharge and overcurrent protection,','cell balancing and fuel gauging'],['6 x 18650   7.4 V   9750 mAh','72.2 Wh   15 A max discharge'],None),
'EPS05':('EPS',['Electrical Power System'],['Dual MPPC solar harvesting, battery charging,','regulation and power system health monitoring'],['2 x LTC3119 buck-boost   STM32F103','Rails: 12 V   5 V   3.3 V   5 V RF'],None),
'OBC2':('OBC',['On-Board Computer'],['Payload operations, spacecraft health','and commissioning over CAN'],['RP2350 Cortex-M33   9-axis IMU','32 Mbit MRAM   communication interface'],None),
'CONN':('CONN',['Payload Connector Board'],['Per-payload load switches cut a payload\'s','power on overcurrent'],['2.5 A trip per rail   8 A bus limit','TPS25983 eFuse   CAN bus'],None),
'DANT':('DANT',['Deployable Antenna Board'],['UHF turnstile antenna, circularly polarized,','released by burn wire'],['433 MHz GMSK   1 W   19200 baud','SX1278   STM32F103   Zephyr RTOS'],None),
# Payloads: none of them is developed by SDSL, so each card credits who is. Facts from the SQ-019 PDR; Luminosity band and tilt from
# the team's tuning plot and CAD; configuration immunity is from Microchip's RT PolarFire product overview, DS00005395.
# The patch antenna's realized gain is left out: the PDR's -11.85 dB is wrong (the team says about +2 to +4 dB) and no measured value is on file.
'LUM':('PROJECT PYLONS WINGS',['Power Beaming Payload'],['First metasurface to ever do wireless','power beamforming in space'],['Tuned 23.4 to 23.9 GHz   5 degree tilt','Measures transmit to receive efficiency'],'Hosted payload, not developed by SDSL'),
'PEEC':('PEEC',['Power Electronics Payload'],['How the space environment degrades SiC and','GaN switches and soft magnetic materials'],['Leakage current monitor','Magnetic core B-H and loss test'],'Payload by the Power Electronics & Energy Conversion Lab'),
'NDANT':('MPA',['Miniature Patch Antenna'],['A non-deployable patch antenna near 433 MHz'],['8.4 x 8.4 cm   2.9 MHz bandwidth'],'Hosted payload, not developed by SDSL'),
'NEXT':('LATCH',['Language-model Accelerated','Telemetry & Command Hardware'],['Runs a language model to streamline','spacecraft operations'],['Microchip RT PolarFire FPGA','Configuration immune to upsets'],'Flight computer payload donated by Nextage')}
FONT={('Inter',1):'Inter-Bold.ttf',('Inter',0):'Inter-Regular.ttf',('Mono',0):'DejaVuSansMono.ttf'};_F={}
def font(f,w,px):
    k=(f,w,round(px*4)/4)
    if k not in _F:_F[k]=ImageFont.truetype(os.path.join(HERE,'fonts',FONT[(f,w)]),k[2])
    return _F[k]
def text(d,x,y,tx,ft,f):                     # Pillow's plain layout leaves out Inter's kerning round a hyphen, which then stands apart: close it up by hand
    parts=tx.split('-') if f=='Inter' else [tx]
    for i,q in enumerate(parts):
        if i:x-=.05*ft.size;d.text((x,y),'-',font=ft,fill=255,anchor='ls');x+=ft.getlength('-')-.05*ft.size
        d.text((x,y),q,font=ft,fill=255,anchor='ls');x+=ft.getlength(q)
TITLE_W=560                                  # widest a title may be, in 1280-wide pixels: a longer name is set smaller rather than run into the picture
def lines(D):                                # text, offset below the leader line, size, opacity, font, bold, colour: all in 1280x720 pixels
    L=[(D[0],-16,84,1,'Inter',1,(1,1,1))];y=42
    for t in D[1]:L.append((t,y,29,1,'Inter',1,(1,1,1)));y+=34
    for t in D[2]:L.append((t,y,21,.86,'Inter',0,(1,1,1)));y+=27
    y+=8
    for t in D[3]:L.append((t,y,17,.95,'Mono',0,AMB));y+=24
    if D[4]:L.append((D[4],y+8,15,.80,'Inter',0,(1,1,1)))
    return L
def draw(img,nm,cx,cy,ex,dim=True,ty=None):
    H,W=img.shape[:2];k0=W/1280;g=np.linspace(0,1,W);m=1-.86*np.clip(1-g/.64,0,1)**.5;img=(img*m[None,:,None]).astype(np.uint8) if dim else img
    y=cy*720;x0=72;y=min(max(y,120),720-196) if ty is None else ty;D=TXT[nm]
    A=np.zeros((H,W),np.float32);C=np.zeros((H,W,3),np.float32)          # coverage and colour of everything drawn, then laid over the picture once
    for tx,dy,sz,al,f,w,rgb in lines(D):
        if not tx:continue
        ft=font(f,w,sz*k0)
        if dy<0 and ft.getlength(tx)>TITLE_W*k0:ft=font(f,w,sz*k0*TITLE_W*k0/ft.getlength(tx))
        im=Image.new('L',(W,H),0);text(ImageDraw.Draw(im),x0*k0,(y+dy)*k0,tx,ft,f);a=np.asarray(im,np.float32)/255*al
        C=C*(1-a[...,None])+np.array(rgb[::-1],np.float32)*a[...,None];A=A+a*(1-A)
    # leader line from the title to the part, drawn 4x and scaled down so it is as smooth as the text
    q=4;im=Image.new('L',(W*q,H*q),0);d=ImageDraw.Draw(im);s=k0*q;ex_=ex*1280-8;ey=cy*720
    d.line([(x0*s,y*s),((ex_-abs(ey-y))*s,y*s),(ex_*s,ey*s)],fill=255,width=max(1,round(1.6*s)),joint='curve');d.ellipse([(ex_-3.4)*s,(ey-3.4)*s,(ex_+3.4)*s,(ey+3.4)*s],fill=255)
    a=np.asarray(im.resize((W,H),Image.LANCZOS),np.float32)/255*.95;C=C*(1-a[...,None])+np.array(AMB[::-1],np.float32)*a[...,None];A=A+a*(1-A)
    return np.clip(img*(1-A[...,None])+C*255,0,255).astype(np.uint8)
if __name__=='__main__':
    J=json.load(open(SB+'/labels.json'))
    import glob
    for f in sorted(glob.glob(SB+'/*.png'))+(sorted(glob.glob('film/dep_*.png')) if LK=='amber' else []):
        n=f.split('/')[-1][:-4];i=cv2.imread(f)
        if n in J:i=draw(i,*J[n])
        cv2.imwrite(f'film/page/f/{PRE}{n.replace(".","_")}.jpg',i,[1,88])
