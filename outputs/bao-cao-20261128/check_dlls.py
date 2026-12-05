import os,struct,sys
from pathlib import Path
base=Path(os.environ['TEMP'])/'music-report-libreoffice'/'program'
def imports(path):
    a=path.read_bytes();pe=struct.unpack_from('<I',a,60)[0];n=struct.unpack_from('<H',a,pe+6)[0];opt=struct.unpack_from('<H',a,pe+20)[0];magic=struct.unpack_from('<H',a,pe+24)[0]
    imp=struct.unpack_from('<I',a,pe+24+(120 if magic==523 else 104))[0]
    secs=[struct.unpack_from('<8sIIIIIIHHI',a,pe+24+opt+i*40) for i in range(n)]
    def pos(r):
        for s in secs:
            if s[2]<=r<s[2]+max(s[1],s[3]): return r-s[2]+s[4]
        return r
    q=pos(imp);out=[]
    while imp and any(a[q:q+20]):
        name=pos(struct.unpack_from('<I',a,q+12)[0]);out.append(a[name:a.index(b'\0',name)].decode());q+=20
    return out
seen=set()
def check(p):
    if p.name.lower() in seen:return
    seen.add(p.name.lower())
    for name in imports(p):
        if name.lower().startswith(('api-ms-','ext-ms-')):continue
        found=next((d/name for d in [base,Path('C:/Windows/System32')] if (d/name).is_file()),None)
        if found is None:print('MISSING',p.name,name)
        elif found.parent==base:check(found)
check(base/'soffice.exe')
check(base/'soffice.bin')
print('checked',len(seen))
