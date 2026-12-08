import sys,json
from pathlib import Path
sys.path.insert(0,'C:/Users/default.LAPTOP-AHOIE0PE/AppData/Local/Temp/music-report-render-deps')
import aspose.words as aw
out=Path(__file__).parent
source=out/'BaoCao_Music_Discovery_Vietnam_Final_20261129.docx'
d=aw.Document(str(source))
print('loaded',flush=True)
d.update_fields()
print('fields updated',flush=True)
d.update_page_layout()
print('pages',d.page_count,flush=True)
d.save(str(out/'render'/'aspose-preview.pdf'))
print('saved',flush=True)
collector=aw.layout.LayoutCollector(d)
items=[]
for para in d.get_child_nodes(aw.NodeType.PARAGRAPH,True):
    para=para.as_paragraph()
    if para.paragraph_format.style_identifier in [aw.StyleIdentifier.HEADING1,aw.StyleIdentifier.HEADING2]:
        items.append([para.to_string(aw.SaveFormat.TEXT).strip(),collector.get_start_page_index(para)])
(out/'render'/'heading-pages.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8')
