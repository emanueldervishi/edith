"""Synchronize library identifiers and BOM flags on the generated placement."""
from pathlib import Path
import json
import pcbnew as p
r=Path(__file__).resolve().parent
path=r/'kicad/edith-hdmi.kicad_pcb'
b=p.LoadBoard(str(path))
parts={c['ref']:c for c in json.loads((r/'board-netlist.json').read_text())['components']}
for fp in b.GetFootprints():
    c=parts[fp.GetReference()]
    lib,name=c['footprint'].split(':',1)
    fp.SetFPID(p.LIB_ID(lib,name))
    fp.SetAttributes(fp.GetAttributes() & ~p.FP_EXCLUDE_FROM_BOM)
p.SaveBoard(str(path),b)
