"""Package reviewable design sources without router runtimes or trial outputs."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
r=Path(__file__).resolve().parent
out=r.parent/'edith-rev-b-KiCad-DRAFT.zip'
files=[]
for f in r.iterdir():
    if f.is_file() and f.suffix in {'.md','.py','.json','.csv','.pdf','.png'}:
        files.append(f)
for f in (r/'kicad').rglob('*'):
    if f.is_file() and f.suffix in {'.kicad_pro','.kicad_sch','.kicad_pcb','.kicad_sym','.kicad_mod','.txt'} and f.name != 'core.kicad_sch':
        files.append(f)
for name in ['fp-lib-table','sym-lib-table']:
    files.append(r/'kicad'/name)
for name in ['AP63203.pdf','ESP32-C3-WROOM-02.pdf','TPD4E05U06.pdf','dvi_out_hstx_encoder.c','rp2350a.zip']:
    files.append(r/'research'/name)
with ZipFile(out,'w',ZIP_DEFLATED) as z:
    for f in sorted(set(files)):
        z.write(f,'edith-rev-b/'+f.relative_to(r).as_posix())
with ZipFile(out) as z:
    assert z.testzip() is None
    print(out, len(z.namelist()), 'files;', out.stat().st_size, 'bytes; CRC verified')
