"""Rev B electrical draft: existing HDMI driver retained, port-to-port cable.
Run using system Python with sexpdata. PCB placement is a separate script.
"""
from pathlib import Path
import sexpdata as s, json, uuid, copy, math
import argparse

BASE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--rev-c',action='store_true')
rev_c=parser.parse_args().rev_c
R=BASE.parent/'rev-c' if rev_c else BASE
K=R/'kicad'; K.mkdir(exist_ok=True)
LIB=Path('C:/Program Files/KiCad/9.0/share/kicad/symbols')
S=s.Symbol
def uid():return str(uuid.uuid4())
def key(a,k):return next((v for v in a if isinstance(v,list) and str(v[0])==k),None)
def prop(a,k):return next((v for v in a if isinstance(v,list) and str(v[0])=='property' and v[1]==k),None)
def parse(t):return s.loads(t)
def q(t):return json.dumps(str(t))
def clean(a):
 if not isinstance(a,list):return a
 if a and str(a[0]) in ['duplicate_pad_numbers_are_jumpers','embedded_fonts','units','uuid','path','sheetfile','sheetname','net','tstamp','locked','unlocked']:return None
 return [z for v in a if (z:=clean(v)) is not None]

# Retain and re-use the manufacturer's physical land patterns, not guessed packages.
original_pcb=s.loads(next((BASE/'research/rp2350a-reference').rglob('*.kicad_pcb')).read_text())
fps={}; libdir=K/'Edith.pretty';libdir.mkdir(exist_ok=True)
for fp in original_pcb:
 if not isinstance(fp,list) or str(fp[0])!='footprint':continue
 ref=prop(fp,'Reference')[2]; name=fp[1].split(':')[-1]; fps[ref]='Edith:'+name
 obj=clean(copy.deepcopy(fp)); obj[1]=name
 placement=key(fp,'at'); rotation=placement[3] if placement and len(placement)>3 else 0
 for v in obj:
  if isinstance(v,list) and str(v[0])=='pad':
   pa=key(v,'at')
   if pa and len(pa)>3:pa[3]=(pa[3]-rotation)%360
 obj=[v for v in obj if not (isinstance(v,list) and str(v[0]) in ['at','model'])]
 obj=[v for v in obj if not (isinstance(v,list) and str(v[0])=='property' and v[1] not in ['Reference','Value'])]
 if ref.startswith('SW'):
  # KiCad 9 native artwork; retain the reference's four distinct terminal IDs.
  native=Path('C:/Program Files/KiCad/9.0/share/kicad/footprints/Button_Switch_SMD.pretty/SW_Push_1P1T_NO_Vertical_Wuerth_434133025816.kicad_mod')
  obj=s.loads(native.read_text());obj[1]=name
  for v in obj:
   if isinstance(v,list) and str(v[0])=='pad':
    a=key(v,'at');v[1]=str((1 if a[2]<0 else 3)+(1 if a[1]>0 else 0))
 (libdir/(name+'.kicad_mod')).write_text(s.dumps(obj))

d=s.loads((BASE/'kicad/core.kicad_sch').read_text())
rid=key(d,'uuid')[1]
key(d,'paper')[1]='A1'
title=key(d,'title_block'); title[:]=parse('(title_block (title "EDITH Rev B - RP2350A / Wi-Fi / HDMI cable") (date "2026-11-15") (rev "B-DRAFT") (comment 1 "Electrical and placement draft. NOT fabrication released.") (comment 2 "Core derived from Raspberry Pi Ltd minimal reference, MIT."))')

def discard_point(x,y):return (x<110 and y<85) or (x>305 and y>90) or y>245
def discard(a):
 if not isinstance(a,list):return False
 tag=str(a[0])
 if tag in ['text','text_box','rectangle','polyline','image']:return True
 at=key(a,'at')
 if tag in ['symbol','label','junction','no_connect'] and at:return discard_point(at[1],at[2])
 if tag=='wire':
  pts=key(a,'pts');return all(discard_point(z[1],z[2]) for z in pts[1:])
 return False
d=[x for x in d if not discard(x)]
symbols=key(d,'lib_symbols')

# All names below are electrical nets, shared with the retained core labels.
gp={0:'WIFI_RX',1:'WIFI_TX',2:'WIFI_RTS',3:'WIFI_CTS',4:'DDC_SDA_3V3',5:'DDC_SCL_3V3',6:'CAM_SDA',7:'CAM_SCL',8:'CAM_MISO',9:'CAM_CS',10:'CAM_SCK',11:'CAM_MOSI',12:'HSTX_D0_P',13:'HSTX_D0_N',14:'HSTX_CK_P',15:'HSTX_CK_N',16:'HSTX_D2_P',17:'HSTX_D2_N',18:'HSTX_D1_P',19:'HSTX_D1_N',20:'HPD_3V3',21:'SPARE21',22:'WIFI_EN',23:'WIFI_BOOT',24:'SPARE24',25:'SPARE25',26:'ADC26',27:'ADC27',28:'ADC28',29:'ADC29'}
rename={f'GPIO{i}'+(f'_ADC{i-26}' if i>=26 else ''):n for i,n in gp.items()}
if rev_c:
 gp.update({6:'IMU_SDA',7:'IMU_SCL',8:'IMU_INT',9:'USER_KEY',10:'I2S_BCLK',11:'I2S_WS',21:'I2S_MIC',24:'I2S_SPK',25:'AMP_EN'})
 rename={f'GPIO{i}'+(f'_ADC{i-26}' if i>=26 else ''):n for i,n in gp.items()}
 key(d,'paper')[1]='A0'
 title[:]=parse('(title_block (title "EDITH Rev C - RP2350A / ESP32-S3 / OV5640") (rev "C-DRAFT") (comment 1 "Schematic development. Core derived from Raspberry Pi minimal reference, MIT."))')
for x in d:
 if isinstance(x,list) and str(x[0])=='label':x[1]=rename.get(x[1],x[1])
 if isinstance(x,list) and str(x[0])=='symbol':
  p=prop(x,'Reference')
  if p and p[2] in fps:
   f=prop(x,'Footprint')
   if f:f[2]=fps[p[2]]
def project_names(x):
 if isinstance(x,list):
  if x and str(x[0])=='project':x[1]='edith-hdmi'
  for v in x:project_names(v)
project_names(d)
def fix_source_grid(a):
 if isinstance(a,list):
  if a and str(a[0]) in ['at','xy'] and len(a)>2 and a[1]==354.33 and a[2]==45.085:a[2]=45.72
  for v in a:fix_source_grid(v)
fix_source_grid(d)

cache={}; added={}; manifest={}
def resolve(lib,name):
 if lib not in cache:
  a=s.loads((LIB/(lib+'.kicad_sym')).read_text())
  cache[lib]={v[1]:v for v in a if isinstance(v,list) and str(v[0])=='symbol'}
 obj=copy.deepcopy(cache[lib][name]); ext=key(obj,'extends')
 if ext:
  parent=resolve(lib,ext[1]); old=parent[1]
  override={v[1] for v in obj if isinstance(v,list) and str(v[0])=='property'}
  parent=[v for v in parent if not (isinstance(v,list) and str(v[0])=='property' and v[1] in override)]
  parent.extend(v for v in obj[2:] if isinstance(v,list) and str(v[0])!='extends')
  for v in parent:
   if isinstance(v,list) and str(v[0])=='symbol':v[1]=v[1].replace(old+'_',name+'_')
  parent[1]=name;obj=parent
 return obj
def library(lib,name):
 id=lib+'_'+name
 if id not in added:
  obj=resolve(lib,name);obj[1]='Edith:'+id
  # Child symbol suffixes must match the new name.
  for v in obj:
   if isinstance(v,list) and str(v[0])=='symbol':v[1]=v[1].replace(name+'_',id+'_')
  added[id]=obj;symbols.append(obj)
 return added[id]
def walkpins(obj):
 result=[]
 for v in obj:
  if isinstance(v,list) and str(v[0])=='symbol':
   result += [p for p in v if isinstance(p,list) and str(p[0])=='pin']
 return result
def addtext(t,x,y,size=1.5):
 d.append(parse(f'(text {q(t)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid {q(uid())}))'))
def label(net,x,y,ang=0):
 d.append(parse(f'(label {q(net)} (at {x:.5f} {y:.5f} {ang}) (effects (font (size 1.0 1.0)) (justify left bottom)) (uuid {q(uid())}))'))
def component(lib,name,ref,val,x,y,nets,fp=None,dnp=False):
 obj=library(lib,name); id=obj[1]; pins=walkpins(obj)
 x=round(x/1.27)*1.27;y=round(y/1.27)*1.27
 f=fp if fp is not None else (prop(obj,'Footprint')[2] if prop(obj,'Footprint') else '')
 attrs=f'''(symbol (lib_id {q(id)}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp {'yes' if dnp else 'no'}) (uuid {q(uid())})
 (property "Reference" {q(ref)} (at {x+4} {y-4} 0) (effects (font (size 1.1 1.1)) (justify left)))
 (property "Value" {q(val)} (at {x+4} {y-1.5} 0) (effects (font (size 1 1)) (justify left)))
 (property "Footprint" {q(f)} (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))
 {''.join('(pin '+q(key(p,'number')[1])+' (uuid '+q(uid())+'))' for p in pins)}
 (instances (project "edith-hdmi" (path "/{rid}" (reference {q(ref)}) (unit 1)))))'''
 d.append(parse(attrs))
 for p in pins:
  number=key(p,'number')[1]; pos=key(p,'at'); px=x+pos[1];py=y-pos[2]; angle=pos[3]
  net=nets.get(number)
  if net is None:
   d.append(parse(f'(no_connect (at {px:.5f} {py:.5f}) (uuid {q(uid())}))'));continue
  dx,dy={0:(-1,0),90:(0,1),180:(1,0),270:(0,-1)}[angle]
  ex=px+dx*5.08;ey=py+dy*5.08
  d.append(parse(f'(wire (pts (xy {px:.5f} {py:.5f}) (xy {ex:.5f} {ey:.5f})) (stroke (width 0) (type default)) (uuid {q(uid())}))'))
  label(net,ex,ey,90 if dy else 0)
 manifest[ref]={'value':val,'footprint':f,'nets':nets,'dnp':dnp}
 return obj
def res(ref,val,n1,n2,x,y,dnp=False):return component('Device','R',ref,val,x,y,{'1':n1,'2':n2},'Resistor_SMD:R_0402_1005Metric',dnp)
def cap(ref,val,n1,n2,x,y,size='0402_1005'):return component('Device','C',ref,val,x,y,{'1':n1,'2':n2},'Capacitor_SMD:C_'+size+'Metric')
def tp(ref,net,x,y):return component('Connector','TestPoint',ref,net,x,y,{'1':net},'TestPoint:TestPoint_Pad_D1.0mm')

addtext('RP2350A CORE / 16 MB FLASH / 12 MHz / USB / SWD',18,15,2.5)
addtext('HSTX video uses GPIO12-19. R9 is DNP in upstream reference; leave DNP.\nNo OLED power rails here: the existing Sony driver retains that function.',18,25)
if not rev_c:
 addtext('External regulated 5 V prototype. No battery charger fitted.\nDo not apply raw Li-ion to this 5 V-only input.\nDriver-board power requirement remains unverified.',18,50)
addtext('RP2350 USB programming pads carry D+/D- and ground.\nPower the controller through its dedicated power input.',18,74)

# Rev C hardware replaces the Rev B power, Wi-Fi and buffered camera blocks.
if rev_c:
 from runpy import run_path
 run_path(str(R/'hardware.py'),init_globals=globals())
else:
 # Source power: buck converter replaces the reference's hot linear regulator.
 component('Regulator_Switching','AP63203WU','U100','AP63203WU-7 / 3V3',455,55,{'1':'+3V3','2':'+5V_SYS','3':'+5V_SYS','4':'GND','5':'BUCK_SW','6':'BUCK_BST'})
 component('Device','L','L100','TBD 3.9uH / Isat>=3.5A',505,55,{'1':'BUCK_SW','2':'+3V3'},'Inductor_SMD:L_Wuerth_MAPI-4020')
 cap('C100','100nF / 16V','BUCK_BST','BUCK_SW',495,85)
 cap('C101','10uF / 10V','+5V_SYS','GND',420,95,'0805_2012')
 cap('C102','22uF / 6.3V','+3V3','GND',535,95,'0805_2012')
 cap('C103','22uF / 6.3V','+3V3','GND',575,95,'0805_2012')
 component('Connector_Generic','Conn_01x02','J100','5V INPUT / keyed cable',425,140,{'1':'+5V_IN','2':'GND'},'Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal')
 component('Device','Fuse','F100','1A fuse / rating provisional',470,140,{'1':'+5V_IN','2':'+5V_SYS'},'Fuse:Fuse_0603_1608Metric')
 component('Device','Fuse','F101','100mA HDMI source fuse',530,140,{'1':'+5V_SYS','2':'+5V_HDMI'},'Fuse:Fuse_0603_1608Metric')
 cap('C104','100nF / 16V','+5V_HDMI','GND',575,140)
 addtext('5 V -> 3.3 V BUCK / 2 A IC RATING',405,17,2.5)
 addtext('Actual continuous load is thermally limited; verify on the slim PCB.\nL100: select exact 3.9uH part with Isat >=3.5A and low DCR.\nHDMI +5V is for source signalling, NOT the display power budget.',405,170)

 # Wi-Fi module is rotated on the PCB to fit its 14.3 mm side across the arm.
 wifi={'1':'+3V3','2':'WIFI_EN','3':'WIFI_RTS','4':'WIFI_CTS','5':'WIFI_RX','6':'WIFI_TX','7':'ESP_IO8','8':'WIFI_BOOT','9':'GND','10':'ESP_IO10','11':'ESP_PROG_RX','12':'ESP_PROG_TX','13':'GND','14':'ESP_IO18','15':'ESP_IO3','16':'ESP_IO2','17':'ESP_IO1','18':'ESP_IO0','19':'GND'}
 for n in ['10','13','14','15','17','18']:wifi.pop(n)
 component('RF_Module','ESP32-C3-WROOM-02U','U101','ESP32-C3-WROOM-02U-N4',465,250,wifi)
 for ref,net,x in [('R100','WIFI_EN',535),('R101','WIFI_BOOT',565),('R102','ESP_IO2',595),('R103','ESP_IO8',625)]:res(ref,'10k','+3V3',net,x,225)
 cap('C105','1uF','WIFI_EN','GND',535,260)
 cap('C106','10uF / 6.3V','+3V3','GND',575,260,'0805_2012')
 cap('C107','100nF','+3V3','GND',610,260)
 for i,net in enumerate(['ESP_PROG_RX','ESP_PROG_TX','WIFI_BOOT','WIFI_EN','GND']):tp('TP'+str(100+i),net,420+i*35,310)
 addtext('WI-FI / EXTERNAL 2.4 GHz ANTENNA',405,195,2.5)
 addtext('Host UART: RP TX -> ESP GPIO6; RP RX <- ESP GPIO7.\nFlow control: RP CTS <- ESP GPIO4; RP RTS -> ESP GPIO5.\nConfigure coprocessor firmware for these UART pins. Programming UART is GPIO20/21.\nRP firmware must release EN/BOOT during startup; boot strap pull-ups are fitted.\nExternal antenna and RF connector cable clearance are required.',405,335)

 # Camera is a custom cable interface to a buffered SPI camera, NOT MIPI CSI.
 cam={'1':'+3V3','2':'GND','3':'CAM_SCK','4':'CAM_MOSI','5':'CAM_MISO','6':'CAM_CS','7':'CAM_SDA','8':'CAM_SCL'}
 component('Connector_Generic','Conn_01x08','J101','SPI CAMERA / CUSTOM PINOUT',705,245,cam,'Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal')
 res('R104','4.7k','+3V3','CAM_SDA',680,290);res('R105','4.7k','+3V3','CAM_SCL',720,290)
 res('R106','10k','+3V3','CAM_CS',760,290)
 cap('C108','10uF','+3V3','GND',680,330,'0805_2012');cap('C109','100nF','+3V3','GND',720,330)
 addtext('BUFFERED SPI CAMERA',660,195,2.5)
 addtext('Cable pin map is custom: adapt to the selected camera.\nArducam buffered SPI module is a candidate.\nNot compatible with bare CSI camera ribbons.',660,355)

# Micro-HDMI Type D has different contact numbering from Type A.
hdmi={'1':'HPD_5V','3':'TMDS_D2_P','4':'GND','5':'TMDS_D2_N','6':'TMDS_D1_P','7':'GND','8':'TMDS_D1_N','9':'TMDS_D0_P','10':'GND','11':'TMDS_D0_N','12':'TMDS_CK_P','13':'GND','14':'TMDS_CK_N','16':'GND','17':'DDC_SCL_5V','18':'DDC_SDA_5V','19':'+5V_HDMI','SH':'GND'}
component('Connector','HDMI_D_1.4','J102','Molex 46765-1001 / MICRO HDMI',1090 if rev_c else 710,82,hdmi,'Connector_Video:HDMI_Micro-D_Molex_46765-1xxx')
for i,n in enumerate(['D0_P','D0_N','CK_P','CK_N','D2_P','D2_N','D1_P','D1_N']):res('R'+str(110+i),'270','HSTX_'+n,'TMDS_'+n,30+i*43,305)
addtext('HSTX -> DVI-D OVER MICRO-HDMI',18,260,2.5)
addtext('Direct resistor output follows Raspberry Pi HSTX example. Compatibility must be tested.\nNo HDMI audio, HDCP, CEC, ARC or Ethernet is implemented. Use an HDMI-rated short ribbon assembly.\nThe existing driver must accept the selected DVI video mode; panel resolution alone does not establish this.',18,270)

# Two low-capacitance ESD arrays. Library pin names define IO and NC positions.
esd_obj=resolve('Power_Protection','TPD4E05U06DQA')
for idx,signals in enumerate([['TMDS_D0_P','TMDS_D0_N','TMDS_CK_P','TMDS_CK_N'],['TMDS_D2_P','TMDS_D2_N','TMDS_D1_P','TMDS_D1_N']]):
 nets={};ch=0
 for p in walkpins(esd_obj):
  name=key(p,'name')[1];num=key(p,'number')[1]
  if name=='GND':nets[num]='GND'
  elif 'NC' not in name and str(p[1])!='no_connect':
   nets[num]=signals[ch];ch+=1
 assert ch==4,(ch,nets)
 component('Power_Protection','TPD4E05U06DQA','U'+str(102+idx),'TPD4E05U06DQA',65+idx*120,375,nets)

# DDC is open drain: translate only these slow control signals, never TMDS.
for idx,bus in enumerate(['SDA','SCL']):
 x=300+idx*100
 component('Transistor_FET','BSS138','Q'+str(100+idx),'BSS138',x,380,{'1':'+3V3','2':'DDC_'+bus+'_3V3','3':'DDC_'+bus+'_5V'})
 res('R'+str(120+idx*2),'2.2k','+3V3','DDC_'+bus+'_3V3',x-25,425)
 res('R'+str(121+idx*2),'2.2k','+5V_HDMI','DDC_'+bus+'_5V',x+25,425)
res('R124','10k','HPD_5V','HPD_3V3',490,400)
res('R125','15k','HPD_3V3','GND',535,400)
addtext('DDC EDID LEVEL TRANSLATION / HPD DIVIDER',275,350,2)
addtext('Sink +5 V domain must not reach RP2350 inputs directly.\nVerify DDC rise time with the actual cable. ESD on control/power lines\nremains a release-review item; high-speed arrays are included above.',275,455)

# Debug pads and spare GPIO access; no bulky headers along the arm.
debug_nets=['USB_D+','USB_D-','GND','SWCLK','SWD','RUN','+3V3',gp[21],gp[24],gp[25],'ADC26','ADC27','ADC28','ADC29']
for i,n in enumerate(debug_nets):
 tp('TP'+str(110+i),n,30+(i%7)*43,480+(i//7)*32)
addtext('PROGRAM / TEST PADS',18,460,2)
if not rev_c:
 addtext('Rev B supersedes the direct-Sony ribbon concept.\nDriver-board HDMI port stays installed. No port-replacement interposer.\nBoard envelope 80 x 16 mm is provisional. Existing driver fit is separate.\nNo battery charging or driver-board supply connection is assumed.\nDo not fabricate: receiver compatibility, mechanical fit, routing, thermal\nand electrical validation are still outstanding.',610,420,1.8)

# ERC declarations for known passive power paths: external input, fused paths,
# buck output after L100, RP2350 core output after L1, and filtered VREG_AVDD.
flag_nets=['GND','+5V_HDMI','+1V1','VREG_AVDD'] if rev_c else ['GND','+5V_SYS','+5V_HDMI','+3V3','+1V1','VREG_AVDD']
for i,n in enumerate(flag_nets):
 component('power','PWR_FLAG','#FLG'+str(100+i),'PWR_FLAG',430+(i%3)*48,500+(i//3)*25,{'1':n},'')

# Export local library definitions for editability and ERC library checks.
local=[]
for obj in symbols[1:]:
 a=copy.deepcopy(obj); old=a[1];new=old.split(':',1)[-1];a[1]=new
 # Keep original library naming in lib_id for core symbols; write separate libs below.
 local.append((old.split(':',1)[0],a))
bylib={}
for name,a in local:bylib.setdefault(name,[]).append(a)
entries=[]
for name,objs in bylib.items():
 safe=name.replace(' ','_').replace(':','_')
 (K/(safe+'.kicad_sym')).write_text(s.dumps([S('kicad_symbol_lib'),[S('version'),20241209],[S('generator'),'kicad_symbol_editor'],*objs]))
 entries.append(f'(lib (name {q(name)}) (type "KiCad") (uri "${{KIPRJMOD}}/{safe}.kicad_sym") (options "") (descr "Local copied symbols; original licenses apply"))')
(K/'sym-lib-table').write_text('(sym_lib_table (version 7) '+''.join(entries)+')')
(K/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Edith") (type "KiCad") (uri "${KIPRJMOD}/Edith.pretty") (options "") (descr "Raspberry Pi reference footprints, MIT")))')
(K/'edith-hdmi.kicad_sch').write_text(s.dumps(d))
(K/'edith-hdmi.kicad_pro').write_text(json.dumps({'meta':{'filename':'edith-hdmi.kicad_pro','version':1}},indent=2))
(R/'parts-added.json').write_text(json.dumps(manifest,indent=2))
(R/'gpio-map.json').write_text(json.dumps(gp,indent=2))
print('Generated Rev', 'C' if rev_c else 'B', 'electrical draft with',len(manifest),'added symbols.')

