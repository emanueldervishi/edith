"""Run with KiCad's bundled Python. This is an area study, not a PCB circuit."""
import pcbnew as p
from pathlib import Path
b=p.BOARD()
b.SetCopperLayerCount(4)
def xy(x,y): return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def line(x1,y1,x2,y2,layer):
    s=p.PCB_SHAPE(); s.SetShape(p.SHAPE_T_SEGMENT); s.SetStart(xy(x1,y1)); s.SetEnd(xy(x2,y2)); s.SetLayer(layer); s.SetWidth(p.FromMM(.15)); b.Add(s)
def rect(x,y,w,h,layer):
    line(x,y,x+w,y,layer); line(x+w,y,x+w,y+h,layer); line(x+w,y+h,x,y+h,layer); line(x,y+h,x,y,layer)
def text(t,x,y,size=1):
    v=p.PCB_TEXT(b); v.SetText(t); v.SetPosition(xy(x,y)); v.SetTextSize(xy(size,size)); v.SetTextThickness(p.FromMM(.15)); v.SetLayer(p.Dwgs_User); b.Add(v)
rect(100,100,85,55,p.Edge_Cuts)
text('EDITH AREA STUDY ONLY - NO CIRCUIT / NO ROUTING',142.5,95,1.3)
for x,y,w,h,t in [(103,104,17,17,'POWER\nUSB / 3V3\n1V8 / 10V'),(125,107,22,22,'RP2350B\nflash / clock\ndecoupling'),(153,104,28,12,'WI-FI MODULE\nANTENNA CLEARANCE TBD'),(153,121,28,16,'LEVEL SHIFTERS\nVIDEO / SPI'),(153,141,28,10,'GLASSES FPC\nPINOUT UNKNOWN'),(103,139,18,12,'SPI CAMERA\nCONNECTOR TBD'),(126,138,20,13,'SWD / BOOT\nTEST POINTS')]:
    rect(x,y,w,h,p.Dwgs_User); text(t,x+w/2,y+h/2,.9)
text('85 x 55 mm provisional bench-board envelope; NOT confirmed mechanical size',142.5,160,.9)
text('No footprints, nets or tracks. Do not order. See README.md.',142.5,164,1)
p.SaveBoard(str(Path(__file__).resolve().parent/'kicad/edith-area-study.kicad_pcb'),b)
print('Saved non-electrical floorplan.')
