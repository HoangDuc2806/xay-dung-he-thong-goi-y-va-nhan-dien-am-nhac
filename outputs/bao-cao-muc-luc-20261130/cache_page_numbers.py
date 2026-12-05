from pathlib import Path
import re,json,zipfile
from lxml import etree
import pdfplumber
OUT=Path(__file__).parent
DOC=OUT/'Music_Discovery_Vietnam_BaoCaoDoAn_SuaMucLuc_20261130.docx'
PDF=next((OUT/'qa-initial').glob('*.pdf'))
records=json.loads((OUT/'page-reference-records.json').read_text(encoding='utf8'))
norm=lambda s:re.sub(r'\s+','',s).casefold()
pdf=pdfplumber.open(PDF);texts=[p.extract_text() or '' for p in pdf.pages]
chapter=next(i for i,t in enumerate(texts) if norm(t).startswith(norm('CHƯƠNG 1')))
intro=next(i for i,t in enumerate(texts) if norm(t).startswith(norm('MỞ ĐẦU')))
intros={'MỞ ĐẦU','Lý do chọn đề tài','Mục tiêu và phạm vi','Phương pháp và bố cục'}
for record in records:
    if record['roman']:
        searchrange=range(intro,chapter) if record['text'] in intros else range(2,chapter)
    else:searchrange=range(chapter,len(texts))
    matches=[i for i in searchrange if norm(record['text']) in norm(texts[i])]
    if not matches:raise ValueError('Cannot locate '+record['text'])
    starts=[i for i in matches if norm(texts[i]).startswith(norm(record['text']))]
    i=(starts or matches)[0];number=texts[i].splitlines()[-1].strip()
    assert re.fullmatch(r'[ivxlcdm]+|\d+',number,re.I),(record,i,number)
    assert (number.isdigit()) != record['roman'],(record,number)
    record['physical_page']=i+1;record['page']=number
mapping={r['name']:r['page'] for r in records}
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};W='{'+NS['w']+'}'
with zipfile.ZipFile(DOC) as z:parts={n:z.read(n) for n in z.namelist()}
root=etree.fromstring(parts['word/document.xml']);count=0
for p in root.xpath('//w:p',namespaces=NS):
    stack=[]
    for run in p.xpath('.//w:r',namespaces=NS):
        for child in run:
            if child.tag==W+'fldChar':
                kind=child.get(W+'fldCharType')
                if kind=='begin':
                    child.set(W+'dirty','false');stack.append({'code':'','result':[],'separate':False})
                elif kind=='separate' and stack:stack[-1]['separate']=True
                elif kind=='end' and stack:
                    f=stack.pop();m=re.search(r'PAGEREF\s+(\w+)',f['code'])
                    if m:
                        assert m[1] in mapping,m[1]
                        assert f['result'],f['code']
                        f['result'][0].text=mapping[m[1]]
                        for t in f['result'][1:]:t.text=''
                        count+=1
            elif child.tag==W+'instrText' and stack:stack[-1]['code']+=child.text or ''
            elif child.tag==W+'t' and stack and stack[-1]['separate']:stack[-1]['result'].append(child)
assert count==len(records),(count,len(records))
parts['word/document.xml']=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
tmp=DOC.with_suffix('.new.docx')
with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
    for n,b in parts.items():z.writestr(n,b)
tmp.replace(DOC)
(OUT/'verified-page-numbers.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
print('Pages',len(texts),'updated page references',count)
print([(r['text'],r['page']) for r in records if r['roman']])
