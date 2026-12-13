"""Generate a KiCad 9 reference interface and an explicitly non-electrical floorplan.
The OLED interface is transcribed from Brilliant Labs MK12 v2, sheet 5.
This is NOT the AliExpress module pinout and NOT a fabrication release.
"""
from pathlib import Path
import uuid, json, csv
import sexpdata as sx

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'kicad'
OUT.mkdir(exist_ok=True)
uid=lambda: str(uuid.uuid4())
q=lambda s: json.dumps(str(s))
rootid=uid()
parts=[]
def text(t,x,y,size=1.27):
    parts.append(f'(text {q(t)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid {q(uid())}))')
def wire(x1,y1,x2,y2):
    parts.append(f'(wire (pts (xy {x1} {y1}) (xy {x2} {y2})) (stroke (width 0) (type default)) (uuid {q(uid())}))')
def label(t,x,y):
    parts.append(f'(label {q(t)} (at {x} {y} 0) (effects (font (size 1 1)) (justify left bottom)) (uuid {q(uid())}))')

# Fully self-contained library symbols: no external library-table dependency.
pins='\n'.join(f'(pin passive line (at -5.08 {-i*2.54} 0) (length 2.54) (name {q(str(i+1))} (effects (font (size 1 1)))) (number {q(str(i+1))} (effects (font (size 1 1)))))' for i in range(51))
conn=f'''(symbol "Edith:OLED_Reference_51" (pin_names (offset 1)) (in_bom yes) (on_board yes)
 (property "Reference" "J" (at 0 4 0) (effects (font (size 1.27 1.27))))
 (property "Value" "REFERENCE_ONLY" (at 0 2 0) (effects (font (size 1.27 1.27))))
 (symbol "OLED_Reference_51_0_1" (rectangle (start -2.54 1.27) (end 2.54 -128.27) (stroke (width .254) (type default)) (fill (type background))))
 (symbol "OLED_Reference_51_1_1" {pins}))'''
cap='''(symbol "Edith:C" (pin_names (offset 0)) (in_bom yes) (on_board yes)
 (property "Reference" "C" (at 2.54 1.27 0) (effects (font (size 1 1))))
 (property "Value" "C" (at 2.54 -1.27 0) (effects (font (size 1 1))))
 (symbol "C_0_1"
 (polyline (pts (xy -2.54 .762) (xy 2.54 .762)) (stroke (width .254) (type default)) (fill (type none)))
 (polyline (pts (xy -2.54 -.762) (xy 2.54 -.762)) (stroke (width .254) (type default)) (fill (type none))))
 (symbol "C_1_1"
 (pin passive line (at 0 3.81 270) (length 3.048) (name "~" (effects (font (size 1 1)))) (number "1" (effects (font (size 1 1)))))
 (pin passive line (at 0 -3.81 90) (length 3.048) (name "~" (effects (font (size 1 1)))) (number "2" (effects (font (size 1 1)))))))'''
def instance(lib,ref,val,x,y,n):
    parts.append(f'''(symbol (lib_id {q(lib)}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {q(uid())})
      (property "Reference" {q(ref)} (at {x+5} {y-3} 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Value" {q(val)} (at {x+5} {y} 0) (effects (font (size 1.0 1.0)) (justify left)))
      {''.join(f'(pin {q(i)} (uuid {q(uid())}))' for i in range(1,n+1))}
      (instances (project "edith-display-reference" (path "/{rootid}" (reference {q(ref)}) (unit 1)))))''')

mapping={1:'GND',2:'VCCP',3:'VCAL',4:'VG255',5:'VGO',6:'VOFS',7:'VREF',8:'OLED_10V',9:'GND',10:'OLED_1V8',11:'MCLK_1V8',12:'XHD_1V8',13:'XVD_1V8',14:'GND',15:'XCLR_1V8',41:'SPI_CLK_1V8',42:'SPI_CS_1V8',43:'SPI_MOSI_1V8',44:'SPI_MISO_1V8',45:'NC',46:'GND',47:'GND',48:'OLED_1V8',49:'GND',50:'OLED_1V8',51:'VCCP'}
mapping.update({p:f'DD{23-p}_1V8' for p in range(16,24)})
mapping.update({p:f'DD{39-p}_1V8' for p in range(24,32)})
mapping.update({p:'GND' for p in range(32,41)})
text('ECX336CN / MONOCLE REFERENCE INTERFACE',20,14,2)
text('PRELIMINARY - NOT THE VERIFIED GLASSES PINOUT - DO NOT FABRICATE',20,21,1.5)
text('Transcribed from Brilliant Labs MK12 v2 (2023-01-03), sheet 5. CERN-OHL-P v2.\nReference connector: Molex 504070-5191. No footprint assigned until module confirmed.\nAll external video/control labels are in the 1.8 V domain. Never connect 3.3 V GPIO directly.',20,29)
instance('Edith:OLED_Reference_51','J1','51-pin REFERENCE ONLY',101.6,53.34,51)
for p,net in sorted(mapping.items()):
    y=round(53.34+(p-1)*2.54,4)
    if net=='NC':
        parts.append(f'(no_connect (at 96.52 {y}) (uuid {q(uid())}))')
    else:
        wire(76.2,y,96.52,y); label(net,76.2,y)
caps=[('C1','2.2uF','VCCP'),('C2','1uF','VCAL'),('C3','1uF','VG255'),('C4','1uF','VGO'),('C5','1uF','VOFS'),('C6','1uF','VREF'),('C7','2.2uF','VCCP'),('C8','4.7uF','VCCP'),('C9','100nF','XCLR_1V8'),('C10','100nF','OLED_10V'),('C11','100nF','OLED_10V'),('C12','100nF','OLED_1V8'),('C13','100nF','OLED_1V8')]
for i,(ref,val,net) in enumerate(caps):
    x=160.02+(i%3)*40.64; y=66.04+(i//3)*22.86
    instance('Edith:C',ref,val,x,y,2)
    wire(x,y-3.81,x,y-7.62); label(net,x,y-7.62)
    wire(x,y+3.81,x,y+7.62); label('GND',x,y+7.62)
text('Reference-only notes:\n- R34 / R35 calibration resistors are DNI in the source and are omitted here.\n- Capacitor voltage ratings, dielectric and bias derating remain to be selected.\n- Regulators, sequencing, translators and controller are NOT implemented here.\n- Passive reference symbols do not validate supply drive or sequencing.\n- RGB565 is NOT established by the 16-wire bus; verify the video format.\n- Match this transcription against the source PDF before any implementation.',140,183,1.1)
sch=f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid {q(rootid)}) (paper "A3")
 (title_block (title "Edith - display reference only") (date "2026-11-15") (rev "PRELIMINARY") (comment 1 "Brilliant Labs reference transcription; NOT verified for purchased module"))
 (lib_symbols {conn} {cap})
 {chr(10).join(parts)}
 (sheet_instances (path "/" (page "1")))
)'''
# Parse independently before handing off to KiCad's own parser.
sx.loads(sch)
(OUT/'edith-display-reference.kicad_sch').write_text(sch,encoding='utf-8')
(OUT/'edith-display-reference.kicad_pro').write_text(json.dumps({'meta':{'filename':'edith-display-reference.kicad_pro','version':1}},indent=2))
with (ROOT/'research/monocle-reference-pinout-NOT-glasses.csv').open('w',newline='') as f:
    w=csv.writer(f); w.writerow(['reference_connector_pin','signal','status'])
    for p,n in sorted(mapping.items()): w.writerow([p,n,'Monocle MK12 v2 only; NOT confirmed for AliExpress module'])

print('Generated reference schematic and reference-only pin map.')

(OUT/"Edith.kicad_sym").write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") ' + conn.replace('"Edith:OLED_Reference_51"','"OLED_Reference_51"') + cap.replace('"Edith:C"','"C"') + ')',encoding="utf-8")
(OUT/"sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "Edith") (type "KiCad") (uri "${KIPRJMOD}/Edith.kicad_sym") (options "") (descr "Reference-only symbols")))',encoding="utf-8")
