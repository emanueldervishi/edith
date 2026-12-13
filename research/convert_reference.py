from pathlib import Path
import sexpdata as s
p=next(Path('research/rp2350b-reference').rglob('*.kicad_sch'))
d=s.loads(p.read_text())
def conv(x):
    if not isinstance(x,list): return x
    if x and str(x[0]) in ['in_pos_files','duplicate_pin_numbers_are_jumpers','do_not_autoplace','body_style']: return None
    if x and str(x[0])=='version': return [s.Symbol('version'),20250114]
    if x and str(x[0])=='generator_version': return [s.Symbol('generator_version'),'9.0']
    return [z for y in x if (z:=conv(y)) is not None]
Path('kicad/rp2350-core.kicad_sch').write_text(s.dumps(conv(d)),encoding='utf-8')
