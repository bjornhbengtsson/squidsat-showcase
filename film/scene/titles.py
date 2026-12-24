# Titles are drawn in 2D over the render, never baked into Blender.
import cv2,json,numpy as np,cairocffi as cairo,sys
LK=next((a.split('=')[1] for a in sys.argv if a.startswith('--look=')),'amber');AMB=dict(amber=(1,.64,.24),milky=(1,.80,.58),violet=(.55,.84,1))[LK];SB='film/sb' if LK=='amber' else 'film/'+LK;PRE='' if LK=='amber' else LK+'_'
# Facts from SSC26-P1-30 (the SquidSat SmallSat paper), except the eFuse part number, which is from the Altium BOM
TXT={'BATT':('BATTERY','2S3P Li-ion Battery Board',['Overcharge and overcurrent protection,','cell balancing and fuel gauging'],['6 x 18650   7.4 V   9750 mAh','72.2 Wh   15 A max discharge']),
'EPS05':('EPS','Electrical Power System',['Dual MPPC solar harvesting, battery','charging and regulation, under Zephyr RTOS'],['2 x LTC3119 buck-boost   STM32F103','Rails: 12 V   5 V   3.3 V   5 V RF']),
'OBC2':('OBC','On-Board Computer',['Payload operations, spacecraft health','and commissioning over CAN'],['RP2350 Cortex-M33   9-axis IMU','32 Mbit MRAM   external CAN controller']),
'CONN':('CONN','Payload Connector Board',['Per-rail load switches cut a payload\'s','power on overcurrent'],['2.5 A trip per rail   8 A bus limit','TPS25983 eFuse   CAN bus']),
'DANT':('DANT','Deployable Antenna Board',['UHF turnstile antenna, circularly polarized,','released by burn wire'],['433 MHz GMSK   1 W   19200 baud','SX1278   STM32F103   Zephyr RTOS']),
# payload facts from the SQ-019 PDR; Luminosity band and tilt from the team's tuning plot and CAD; configuration immunity is from Microchip's RT PolarFire product overview, DS00005395
'LUM':('LUMINOSITY','Power Beaming Payload',['A reconfigurable metasurface steers RF','power from transmitter to receiver'],['Tuned 23.4 to 23.9 GHz   5 degree tilt','Measures transmit to receive efficiency']),
'PEEC':('PEEC','Power Electronics Payload',['Watches how space radiation degrades','SiC and GaN power switches'],['Leakage current monitor','Magnetic core B-H and loss test']),
'NDANT':('NDANT','Non-Deployable Antenna',['A miniature patch antenna near 433 MHz',''],['8.4 x 8.4 cm   2.9 MHz bandwidth','Realized gain -11.85 dB']),
'NEXT':('NEXTAGE','Flight Computer',['Runs parallel computing benchmarks','to earn flight heritage'],['Microchip RT PolarFire FPGA','Configuration immune to upsets'])}
def draw(img,nm,cx,cy,ex,dim=True,ty=None):
    H,W=img.shape[:2];k0=W/1280;g=np.linspace(0,1,W);m=1-.86*np.clip(1-g/.64,0,1)**.5;img=(img*m[None,:,None]).astype(np.uint8) if dim else img
    b=cv2.cvtColor(img,cv2.COLOR_BGR2BGRA).copy();s=cairo.ImageSurface.create_for_data(memoryview(b).cast('B'),cairo.FORMAT_RGB24,W,H);k=cairo.Context(s);k.scale(k0,k0);y=cy*720;x0=72
    y=min(max(y,120),720-196) if ty is None else ty;D=TXT[nm];g2=0 if D[2][1] else 27
    L=[(D[0],-16,84,1,'Inter',1,(1,1,1)),(D[1],42,29,1,'Inter',1,(1,1,1)),(D[2][0],76,21,.86,'Inter',0,(1,1,1)),(D[2][1],103,21,.86,'Inter',0,(1,1,1)),(D[3][0],138-g2,17,.95,'DejaVu Sans Mono',0,AMB),(D[3][1],162-g2,17,.95,'DejaVu Sans Mono',0,AMB)]
    for tx,dy,sz,al,f,w,rgb in L:
        k.select_font_face(f,cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD if w else cairo.FONT_WEIGHT_NORMAL);k.set_font_size(sz);k.set_source_rgba(*rgb,al);k.move_to(x0,y+dy);k.show_text(tx)
    k.set_source_rgba(*AMB,.95);k.set_line_width(1.6);k.move_to(x0,y);k.line_to(ex*1280-8-abs(cy*720-y),y);k.line_to(ex*1280-8,cy*720);k.stroke();k.arc(ex*1280-8,cy*720,3.4,0,7);k.fill();s.flush();return cv2.cvtColor(b,cv2.COLOR_BGRA2BGR)
if __name__=='__main__':
    J=json.load(open(SB+'/labels.json'))
    import glob
    for f in sorted(glob.glob(SB+'/*.png'))+(sorted(glob.glob('film/dep_*.png')) if LK=='amber' else []):
        n=f.split('/')[-1][:-4];i=cv2.imread(f)
        if n in J:i=draw(i,*J[n])
        cv2.imwrite(f'film/page/f/{PRE}{n.replace(".","_")}.jpg',i,[1,88])
