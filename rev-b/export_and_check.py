from pathlib import Path
import sexpdata as s,json,csv
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--rev-c',action='store_true')
rev_c=parser.parse_args().rev_c
r=Path(__file__).resolve().parent
if rev_c:r=r.parent/'rev-c'
d=s.loads((r/'kicad/edith-hdmi.net').read_text())
def k(a,n):return next((x for x in a if isinstance(x,list) and str(x[0])==n),None)
out={'components':[],'nets':[]}
sch=s.loads((r/'kicad/edith-hdmi.kicad_sch').read_text()); state={}
for a in sch:
 if isinstance(a,list) and str(a[0])=='symbol':
  p=next(x for x in a if isinstance(x,list) and str(x[0])=='property' and x[1]=='Reference')
  state[p[2]]={'uuid':k(a,'uuid')[1],'dnp':str(k(a,'dnp')[1])=='yes' if k(a,'dnp') else False}
out['root_uuid']=k(sch,'uuid')[1]
for c in k(d,'components')[1:]:
 obj={n:k(c,n)[1] if k(c,n) else '' for n in ['ref','value','footprint']}
 obj.update(state.get(obj['ref'],{}));out['components'].append(obj)
for n in k(d,'nets')[1:]:
 nodes=[]
 for x in n:
  if isinstance(x,list) and str(x[0])=='node':nodes.append({t:k(x,t)[1] for t in ['ref','pin']})
 out['nets'].append({'name':k(n,'name')[1],'nodes':nodes})
lookup={(x['ref'],x['pin']):n['name'].lstrip('/') for n in out['nets'] for x in n['nodes']}
# Independent datasheet/official-example invariants, not ERC suppression.
for pin,net in {'1':'HPD_5V','3':'TMDS_D2_P','5':'TMDS_D2_N','6':'TMDS_D1_P','8':'TMDS_D1_N','9':'TMDS_D0_P','11':'TMDS_D0_N','12':'TMDS_CK_P','14':'TMDS_CK_N','17':'DDC_SCL_5V','18':'DDC_SDA_5V','19':'+5V_HDMI'}.items():assert lookup['J102',pin]==net,(pin,lookup['J102',pin])
for pin in ['4','7','10','13','16','SH']:assert lookup['J102',pin]=='GND'
if rev_c:
 # RP2350A QFN-60 pin diagram, in GPIO order. Physical pad 31 is GPIO19.
 rp_pads=(2,3,4,5,7,8,9,10,12,13,14,15,16,17,18,19,27,28,29,31,32,33,34,35,36,37,40,41,42,43)
 rp_gpio=json.loads((r/'gpio-map.json').read_text())
 assert set(rp_gpio)=={str(gpio) for gpio in range(len(rp_pads))}
 for gpio,pin in enumerate(rp_pads):
  assert lookup['U1',str(pin)]==rp_gpio[str(gpio)], (gpio,pin)
 for pin in (1,2,42,43,*range(46,66)):assert lookup['U101',str(pin)]=='GND'
 assert lookup['U101','26'].startswith('unconnected-')
 for pin,net in {3:'+3V3',4:'WIFI_BOOT',39:'ESP_PROG_TX',40:'ESP_PROG_RX',45:'WIFI_EN'}.items():
  assert lookup['U101',str(pin)]==net
 for pin,net in {5:'WIFI_RTS',6:'WIFI_CTS',14:'CAM_XCLK_3V3',28:'WIFI_RX',29:'WIFI_TX'}.items():
  assert lookup['U101',str(pin)]==net
 for cam,esp,net in [(3,36,'CAM_SDA'),(5,35,'CAM_SCL'),(7,34,'CAM_VSYNC'),(9,27,'CAM_HREF'),
                     (12,30,'CAM_Y9'),(14,15,'CAM_Y8'),(16,16,'CAM_Y7'),(17,17,'CAM_PCLK'),
                     (18,18,'CAM_Y6'),(19,19,'CAM_Y2'),(20,20,'CAM_Y5'),(21,21,'CAM_Y3'),(22,22,'CAM_Y4')]:
  assert lookup['J101',str(cam)]==lookup['U101',str(esp)]==net
else:
 for pin in ['9','19']:assert lookup['U101',pin]=='GND'
 for pin in ['13','14']:assert lookup['U101',pin].startswith('unconnected-')
for pin,net in {'16':'HSTX_D0_P','17':'HSTX_D0_N','18':'HSTX_CK_P','19':'HSTX_CK_N','27':'HSTX_D2_P','28':'HSTX_D2_N','29':'HSTX_D1_P','31':'HSTX_D1_N'}.items():assert lookup['U1',pin]==net
for i in range(8):
 vals=[lookup['R'+str(110+i),p] for p in ['1','2']]
 assert vals[0].startswith('HSTX_') and vals[1].startswith('TMDS_')
assert state['R9']['dnp'], 'R9 must not connect GPIO0 to flash chip select'
(r/'board-netlist.json').write_text(json.dumps(out,indent=2))
with (r/'BOM-DRAFT.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Ref','Value','Footprint','Populate','Release status'])
 w.writerows((c['ref'],c['value'],c['footprint'],'DNP' if c['dnp'] else 'yes','DRAFT - exact MPN/rating review required') for c in out['components'])
print('Checked Type D pin map, HSTX mapping, series resistors, ESP32 pad mapping and flash-CS DNP.')
print(len(out['components']),'components;',len(out['nets']),'nets.')
