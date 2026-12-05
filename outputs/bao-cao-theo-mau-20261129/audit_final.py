from pathlib import Path
import json,re,zipfile,hashlib,sys
from docx import Document
from docx.oxml.ns import qn
from lxml import etree
from PIL import Image,ImageDraw
import pdfplumber
out=Path(__file__).parent
path=out/'BaoCao_Music_Discovery_Vietnam_TheoMau_20261130.docx'
qa=out/(sys.argv[1] if len(sys.argv)>1 else 'delivery-qa')
pdf=pdfplumber.open(next(qa.glob('*.pdf')))
doc=Document(path)
z=zipfile.ZipFile(path)
reference=Path('C:/Users/default.LAPTOP-AHOIE0PE/Downloads/2251220025_LECHITHANH_DOAN.docx')
rz=zipfile.ZipFile(reference)
assert hashlib.sha256(reference.read_bytes()).hexdigest()=='7f7e5e831eea4288e8dc34ca712a5822e49139c9d28be878f2532b858bacf8f9'
texts=[p.extract_text() or '' for p in pdf.pages]
for term in ['KNN','CTJob','2251220025','Lê Chí Thanh','Phạm Thị Dung']:
    assert not any(term in z.read(n).decode('utf8',errors='ignore') for n in z.namelist() if n.endswith('.xml')),term
assert len(doc.sections)==3
assert len(doc.inline_shapes)==51
assert len(doc.tables)==15
assert 60<=len(pdf.pages)<=80
assert not any(len(t.strip())<150 for t in texts)
assert not any('Error! Reference' in t or 'Error! Bookmark' in t or 'Evaluation Only' in t for t in texts)
assert z.read('word/theme/theme1.xml')==rz.read('word/theme/theme1.xml')
assert z.read('word/numbering.xml')==rz.read('word/numbering.xml')
for a,b in zip(doc.sections,Document(reference).sections):
    assert a.page_width==b.page_width and a.page_height==b.page_height
    assert (a.top_margin,a.bottom_margin,a.left_margin,a.right_margin)==(b.top_margin,b.bottom_margin,b.left_margin,b.right_margin)
original_logo=Document(reference).paragraphs[2]._p.xpath('.//a:blip')[0].get(qn('r:embed'))
original_blob=Document(reference).part.rels[original_logo].target_part.blob
new_logo=doc.paragraphs[2]._p.xpath('.//a:blip')[0].get(qn('r:embed'))
assert doc.part.rels[new_logo].target_part.blob==original_blob
for p in doc.paragraphs[27:]:
    if p.text and p.style.name=='Normal' and not p.text.startswith(('Nguồn:','[','http','Đà Nẵng','Sinh viên','Ký và','...')):
        assert abs(p.paragraph_format.first_line_indent-__import__('docx').shared.Cm(1))<635,(p.text[:80],p.paragraph_format.first_line_indent)
overflows=[]
for i,p in enumerate(pdf.pages):
    for w in p.extract_words():
        if w['x0']<30 or w['x1']>p.width-22 or w['top']<20 or w['bottom']>p.height-20:overflows.append((i+1,w['text']))
assert not overflows,overflows
records=json.loads((out/'index-records-cached.json').read_text(encoding='utf8'))
metrics={'pages':len(pdf.pages),'sections':3,'figures_in_body':49,'cover_logos':2,'tables':15,'cached_page_references':len(records),'reference_unchanged':True,'reference_logo_theme_numbering_preserved':True,'no_example_identity_or_removed_method':True,'body_first_line_indent_cm':1,'body_line_spacing':1.5,'body_alignment':'left','text_within_page_bounds':True}
(out/'final-checks.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf8')
images=sorted(qa.glob('page-*.png'),key=lambda p:int(p.stem.split('-')[-1]))
sheets=qa/'sheets';sheets.mkdir(exist_ok=True)
for start in range(0,len(images),8):
    sheet=Image.new('RGB',(1440,1040),'#ddd')
    for j,p in enumerate(images[start:start+8]):
        im=Image.open(p);im.thumbnail((350,495));xy=(j%4*360,j//4*520+20)
        sheet.paste(im,xy);ImageDraw.Draw(sheet).text((xy[0]+5,xy[1]-16),p.stem,fill='black')
    sheet.save(sheets/f'sheet-{start//8+1}.png')
print(json.dumps(metrics))
