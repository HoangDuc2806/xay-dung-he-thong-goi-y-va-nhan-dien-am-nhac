from pathlib import Path
from copy import deepcopy
import zipfile,re
from lxml import etree
out=Path(__file__).parent
source=out/'Music_Discovery_Vietnam_BaoCaoDoAn_SuaMucLuc_20261130.docx'
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};W='{'+ns['w']+'}'
with zipfile.ZipFile(source) as z:parts={n:z.read(n) for n in z.namelist()}
root=etree.fromstring(parts['word/document.xml']);count=0
for p in root.xpath('//w:p',namespaces=ns):
    children=list(p);i=0
    while i<len(children):
        chars=children[i].xpath('.//w:fldChar',namespaces=ns)
        if not any(c.get(W+'fldCharType')=='begin' for c in chars):i+=1;continue
        separate=None;end=None
        for j in range(i+1,len(children)):
            cs=children[j].xpath('.//w:fldChar',namespaces=ns)
            if any(c.get(W+'fldCharType')=='separate' for c in cs):separate=j
            if any(c.get(W+'fldCharType')=='end' for c in cs):end=j;break
        if separate is None or end is None:i+=1;continue
        code=''.join(''.join(e.xpath('.//w:instrText/text()',namespaces=ns)) for e in children[i:separate+1])
        if not re.search(r'\bPAGEREF\b',code):i=end+1;continue
        value=''.join(''.join(e.xpath('.//w:t/text()',namespaces=ns)) for e in children[separate+1:end])
        run=etree.Element(W+'r');t=etree.SubElement(run,W+'t');t.text=value
        for child in children[i:end+1]:p.remove(child)
        p.insert(i,run);count+=1;children=list(p);i+=1
assert count==137,count
assert not root.xpath('//w:instrText[contains(text(),"PAGEREF")]',namespaces=ns)
assert not root.xpath('//w:fldChar',namespaces=ns)
parts['word/document.xml']=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
with zipfile.ZipFile(out/'qa-cached-preview-correct.docx','w',zipfile.ZIP_DEFLATED) as z:
    for n,b in parts.items():z.writestr(n,b)
print('Preview materialized',count,'page fields; deliverable retains native fields')
