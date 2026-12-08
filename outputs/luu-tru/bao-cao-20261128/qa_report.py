from pathlib import Path
import re,json
import pdfplumber,pypdfium2 as pdfium
from PIL import Image,ImageDraw
from docx import Document
root=Path(__file__).parent
pdf=root/'render'/'toc-updated.pdf'
doc=Document(root/'BaoCao_Music_Discovery_Vietnam_Final_20261129.docx')
pages=pdfplumber.open(pdf)
texts=[p.extract_text() or '' for p in pages.pages]
assert len(pages.pages)==40
assert len(doc.inline_shapes)==17
assert len(doc.tables)==13
assert not any('Evaluation Only' in t or 'Error! Reference' in t or 'Error! Bookmark' in t for t in texts)
assert all(len(t.strip())>100 for t in texts)
headings=[p.text for p in doc.paragraphs if p.style.name.startswith('Heading')]
overflows=[]
for i,p in enumerate(pages.pages):
    for word in p.extract_words():
        if word['x0']<35 or word['x1']>p.width-25 or word['top']<25 or word['bottom']>p.height-25:
            overflows.append((i+1,word['text']))
assert not overflows,overflows
metrics={'pages':len(texts),'figures':len(doc.inline_shapes),'tables':len(doc.tables),'headings':len(headings),'all_pages_nonempty':True,'text_within_page_bounds':True,'checked_file':str(root/'BaoCao_Music_Discovery_Vietnam_Final_20261129.docx')}
(root/'render'/'qa-metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf8')
images=pdfium.PdfDocument(str(pdf))
out=root/'render'/'final-sheets';out.mkdir(exist_ok=True)
for start in range(0,len(images),6):
    sheet=Image.new('RGB',(1470,1420),'#dddddd')
    for slot,i in enumerate(range(start,min(start+6,len(images)))):
        im=images[i].render(scale=1).to_pil().convert('RGB').resize((480,679))
        xy=(slot%3*490,slot//3*710+25)
        sheet.paste(im,xy)
        ImageDraw.Draw(sheet).text((xy[0]+10,xy[1]-20),str(i+1),fill='black')
    sheet.save(out/f'sheet-{start//6+1}.png')
print(json.dumps(metrics))
