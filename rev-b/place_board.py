"""Generate an electrically netlisted but UNROUTED placement draft using KiCad Python.
This intentionally exports no manufacturing files.
"""
from pathlib import Path
import json, pcbnew as p, wx
app=wx.App(False)
R=Path(__file__).resolve().parent;K=R/'kicad'
data=json.loads((R/'board-netlist.json').read_text())
b=p.BOARD();b.SetCopperLayerCount(4);b.GetDesignSettings().SetBoardThickness(p.FromMM(.8))
ds=b.GetDesignSettings();nc=ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(p.FromMM(.15));nc.SetTrackWidth(p.FromMM(.15));nc.SetViaDiameter(p.FromMM(.5));nc.SetViaDrill(p.FromMM(.25))
ds.m_MinClearance=p.FromMM(.15);ds.m_TrackMinWidth=p.FromMM(.15);ds.m_CopperEdgeClearance=p.FromMM(.25)
def xy(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def line(x1,y1,x2,y2,layer=p.Edge_Cuts):
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(xy(x1,y1));s.SetEnd(xy(x2,y2));s.SetLayer(layer);s.SetWidth(p.FromMM(.1));b.Add(s)
for a in [(100,100,180,100),(180,100,180,116),(180,116,100,116),(100,116,100,100)]:line(*a)
def text(t,x,y,size=.7,layer=p.Dwgs_User):
 s=p.PCB_TEXT(b);s.SetText(t);s.SetPosition(xy(x,y));s.SetTextSize(xy(size,size));s.SetTextThickness(p.FromMM(.12));s.SetLayer(layer);b.Add(s)
text('EDITH REV B - 80 x 16 mm - PLACEMENT ONLY / UNROUTED',140,96,1.0)
text('MICRO HDMI -> HDMI RIBBON CABLE -> EXISTING DRIVER (UNCHANGED)',140,120,.85)
text('NO FABRICATION RELEASE | RF ANTENNA / PLUG / ENCLOSURE CLEARANCES UNVERIFIED',140,123,.65)
nets={};padnets={}
for n in data['nets']:
 ni=p.NETINFO_ITEM(b,n['name']);b.Add(ni);nets[n['name']]=ni
 for node in n['nodes']:padnets[node['ref'],node['pin']]=ni

fixed={'J102':(104,108,270),'U102':(109.8,104,0),'U103':(109.8,112,0),'U1':(120,108,0),'U3':(133,108,0),'X1':(127,103,0),'L1':(126,109,0),'U100':(149,105,0),'L100':(155,104,0),'U101':(169.75,108,0),'J100':(156.5,112.4,0),'J101':(144.5,112.4,0),'C101':(149,101.2,0),'C100':(146,102,0),'SW1':(134,102,0),'SW2':(141,102,0)}
fixed_back={'C102':(154,104,0),'C103':(158,104,0),'C6':(123,112,0),'C7':(126,111,0),'C8':(117,109,0),'C10':(120,110,0),'C11':(122,110,0),'C12':(117,106,0),'C13':(119,106,0),'C14':(121,106,0),'C15':(123,106,0),'C16':(117,108,0),'C17':(119,108,0),'C18':(121,108,0),'C9':(123,109,0),'R3':(123,107.5,0),'C3':(126,102,0),'C4':(128,102,0),'R2':(128,104,0),'C2':(133,109,0),'R1':(130,107,0),'C19':(130,110,0),'C106':(166,105,0),'C107':(166,108,0),'C105':(164,110,0),'R100':(162,110,0)}
fixed_back['C17']=(118.5,112,0);fixed_back['C18']=(120.8,112,0)
for i in range(8):fixed['R'+str(110+i)]=(113+(i//4)*2,102.5+(i%4)*3,0)
placed=[];fps={}
def bbox(fp):
 r=fp.GetBoundingBox(False,False)
 return (p.ToMM(r.GetX()),p.ToMM(r.GetY()),p.ToMM(r.GetRight()),p.ToMM(r.GetBottom()))
def movecenter(fp,x,y):
 a=bbox(fp);c=xy((a[0]+a[2])/2,(a[1]+a[3])/2);fp.Move(xy(x,y)-c)
def overlap(a,c,gap=.25):return not(a[2]+gap<=c[0] or c[2]+gap<=a[0] or a[3]+gap<=c[1] or c[3]+gap<=a[1])
for c in data['components']:
 if not c['footprint']:raise RuntimeError('Missing footprint '+c['ref'])
 lib,name=c['footprint'].split(':',1)
 path=K/'Edith.pretty' if lib=='Edith' else Path('C:/Program Files/KiCad/9.0/share/kicad/footprints')/(lib+'.pretty')
 fp=p.FootprintLoad(str(path),name)
 if fp is None:raise RuntimeError(c['ref']+' footprint not found '+c['footprint'])
 fp.SetReference(c['ref']);fp.SetValue(c['value']);fp.Reference().SetVisible(False);fp.Value().SetVisible(False)
 fp.SetFPID(p.LIB_ID(lib,name))
 fp.SetAttributes(fp.GetAttributes() & ~p.FP_EXCLUDE_FROM_BOM)
 fp.SetPath(p.KIID_PATH('/'+data['root_uuid']+'/'+c['uuid']))
 if c['dnp']:fp.SetAttributes(fp.GetAttributes()|p.FP_DNP)
 b.Add(fp)
 for pad in fp.Pads():
  ni=padnets.get((c['ref'],pad.GetNumber()))
  if ni:pad.SetNet(ni)
 fps[c['ref']]=fp

# Primary parts are on top; remaining decoupling, debug and support parts pack
# on the bottom for a transparent space study. This is NOT routing-aware placement.
for ref,(x,y,rot) in fixed.items():
 fp=fps[ref];fp.SetOrientationDegrees(rot);movecenter(fp,x,y);placed.append((ref,'F',bbox(fp)))
back=[]
for ref,(x,y,rot) in fixed_back.items():
 fp=fps[ref];fp.Flip(fp.GetPosition(),False);fp.SetOrientationDegrees(rot);movecenter(fp,x,y);back.append((ref,'B',bbox(fp)))
for ref,fp in sorted(fps.items(),key=lambda kv: -(bbox(kv[1])[2]-bbox(kv[1])[0])*(bbox(kv[1])[3]-bbox(kv[1])[1])):
 if ref in fixed or ref in fixed_back:continue
 fp.Flip(fp.GetPosition(),False)
 found=False
 for j in range(28):
  if found:break
  for i in range(136):
   x=109+i*.5;y=101+j*.5
   movecenter(fp,x,y);a=bbox(fp)
   if a[0]<108 or a[2]>179.5 or a[1]<100.5 or a[3]>115.5:continue
   if any(overlap(a,z[2]) for z in back):continue
   back.append((ref,'B',a));found=True;break
 if not found:raise RuntimeError('No placement space for '+ref)
placed.extend(back)
collisions=[]
for i,(r1,side,a) in enumerate(placed):
 for r2,s2,c in placed[i+1:]:
  if side==s2 and overlap(a,c,0):collisions.append([r1,r2])
for ref,fp in fps.items():
 # Include assembly references without crowding the silkscreen.
 fp.Reference().SetLayer(p.F_Fab if fp.GetLayer()==p.F_Cu else p.B_Fab)
 fp.Reference().SetTextSize(xy(.6,.6));fp.Reference().SetVisible(True)
 for g in fp.GraphicalItems():
  if g.GetLayer() in [p.F_SilkS,p.B_SilkS]:
   a=g.GetBoundingBox()
   if p.ToMM(a.GetX())<100.1 or p.ToMM(a.GetRight())>179.9 or p.ToMM(a.GetY())<100.1 or p.ToMM(a.GetBottom())>115.9:g.SetLayer(p.F_Fab if g.GetLayer()==p.F_SilkS else p.B_Fab)
text('HDMI',104,108,.7,p.F_SilkS)
text('B DRAFT',145,108,.65,p.F_SilkS)
for layer in [p.In1_Cu,p.In2_Cu]:
 z=p.ZONE(b);z.SetLayer(layer);z.SetNetCode(nets['GND'].GetNetCode());z.SetLocalClearance(p.FromMM(.15));z.SetMinThickness(p.FromMM(.15));z.SetPadConnection(p.ZONE_CONNECTION_FULL)
 o=z.Outline();o.NewOutline()
 for x,y in [(100.25,100.25),(179.75,100.25),(179.75,115.75),(100.25,115.75)]:o.Append(p.FromMM(x),p.FromMM(y))
 o.Outline(0).SetClosed(True)
 b.Add(z)
print('Placement finished; saving board before fill.',flush=True)
p.SaveBoard(str(K/'edith-hdmi.kicad_pcb'),b)
b=p.LoadBoard(str(K/'edith-hdmi.kicad_pcb'))
nc=b.GetDesignSettings().m_NetSettings.GetDefaultNetclass()
nc.SetClearance(p.FromMM(.15));nc.SetTrackWidth(p.FromMM(.15));nc.SetViaDiameter(p.FromMM(.5));nc.SetViaDrill(p.FromMM(.25))
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones())
print('Plane fill complete.',flush=True)
p.SaveBoard(str(K/'edith-hdmi.kicad_pcb'),b)
project={'meta':{'filename':'edith-hdmi.kicad_pro','version':1},'net_settings':{'meta':{'version':4},'classes':[{'name':'Default','clearance':.15,'track_width':.15,'via_diameter':.5,'via_drill':.25,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.15,'diff_pair_gap':.15,'diff_pair_via_gap':.15,'wire_width':6,'bus_width':12,'line_style':0}],'netclass_patterns':[]},'board':{'design_settings':{'rules':{'min_clearance':.15,'min_track_width':.15,'min_copper_edge_clearance':.25,'min_hole_clearance':.25,'min_hole_to_hole':.25,'min_through_hole_diameter':.25,'min_via_diameter':.5,'min_via_annular_width':.1,'min_text_height':.6,'min_text_thickness':.08,'min_silk_clearance':.1}}}}
project['net_settings']['meta']['version']=3
project['net_settings']['classes'][0].update({'priority':2147483647,'pcb_color':'rgba(0, 0, 0, 0.000)','schematic_color':'rgba(0, 0, 0, 0.000)'})
project['board']['design_settings']['rules']['min_through_hole_diameter']=.2
(K/'edith-hdmi.kicad_pro').write_text(json.dumps(project,indent=2))
# DSN is an optional routing experiment, not part of the authoritative KiCad
# output. KiCad 9 can raise a wx outline assertion during this export.
try:
 if not p.ExportSpecctraDSN(b,str(K/'edith-hdmi.dsn')):
  print('Optional DSN export failed; inspect the native PCB instead.')
except wx.wxAssertionError as exc:
 print('Optional DSN exporter assertion:', str(exc))
(R/'placement-report.json').write_text(json.dumps({'status':'UNROUTED / NOT FOR FABRICATION','outline_mm':[80,16],'thickness_mm':.8,'footprints':len(fps),'tracks':len(list(b.GetTracks())),'bbox_overlaps':collisions,'placements':placed},indent=2))
print('Saved',len(fps),'footprints,',len(nets),'nets, no tracks. Bounding-box overlaps:',collisions)
