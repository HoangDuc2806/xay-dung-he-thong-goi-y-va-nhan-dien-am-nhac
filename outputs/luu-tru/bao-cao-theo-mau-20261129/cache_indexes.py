from pathlib import Path
import re,json,zipfile,sys,hashlib
from lxml import etree
import pdfplumber
out=Path(__file__).parent
render=out/(sys.argv[1] if len(sys.argv)>1 else 'qa-v2')
pdf=pdfplumber.open(next(render.glob('*.pdf')))
records=json.loads((out/'index-records.json').read_text(encoding='utf8'))
norm=lambda s:re.sub(r'\s+','',s).casefold()
texts=[p.extract_text() or '' for p in pdf.pages]
body_start=next(i for i,t in enumerate(texts) if norm(t).startswith(norm('MỞ ĐẦU')))
front={'TÓM TẮT','LỜI NÓI ĐẦU VÀ CẢM ƠN','CAM ĐOAN','DANH MỤC CHỮ VIẾT TẮT'}
for r in records:
    candidates=range(2,body_start) if r['text'] in front else range(body_start,len(texts))
    matches=[i for i in candidates if norm(r['text']) in norm(texts[i])]
    if not matches:raise ValueError('Not found in PDF: '+r['text'])
    if len(matches)>1:
        starts=[i for i in matches if norm(texts[i]).startswith(norm(r['text']))]
        if starts:matches=starts
    i=matches[0];last=texts[i].splitlines()[-1].strip()
    if not re.fullmatch(r'[ivxlcdm]+|\d+',last,re.I):raise ValueError((i,last))
    r['page']=last;r['physical_page']=i+1
mapping={r['name']:r['page'] for r in records}
path=out/'BaoCao_Music_Discovery_Vietnam_TheoMau_20261130.docx'
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with zipfile.ZipFile(path) as z:members={n:z.read(n) for n in z.namelist()}
reference=Path('C:/Users/default.LAPTOP-AHOIE0PE/Downloads/2251220025_LECHITHANH_DOAN.docx')
with zipfile.ZipFile(reference) as rz:
    for part in ['word/numbering.xml','word/fontTable.xml','word/footer1.xml']:
        if part in members and part in rz.namelist():members[part]=rz.read(part)
xml=etree.fromstring(members['word/document.xml'])
n=0
for fld in xml.xpath('//w:fldSimple',namespaces=ns):
    instr=fld.get('{'+ns['w']+'}instr','');m=re.search(r'PAGEREF\s+(\w+)',instr)
    if m and m[1] in mapping:
        ts=fld.xpath('.//w:t',namespaces=ns)
        if ts:ts[0].text=mapping[m[1]];n+=1
members['word/document.xml']=etree.tostring(xml,encoding='UTF-8',xml_declaration=True,standalone=True)
tmp=path.with_suffix('.cache.docx')
with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
    for name,data in members.items():z.writestr(name,data)
tmp.replace(path)
(out/'index-records-cached.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
print('Cached references',n,'pages',len(pdf.pages),'main starts physical',body_start+1)
