from pathlib import Path
from lxml import etree
import zipfile
f=Path('C:/Users/default.LAPTOP-AHOIE0PE/Downloads/Music Discovery Vietnam_BaoCaoDoAn.docx')
z=zipfile.ZipFile(f);ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
r=etree.fromstring(z.read('word/document.xml'))
bookmarks=[x for x in r.xpath('//w:bookmarkStart',namespaces=ns) if x.get('{'+ns['w']+'}name','').startswith('mdvn_')]
print('BOOKMARKS',len(bookmarks))
for x in bookmarks[:12]:print(x.get('{'+ns['w']+'}name'),x.getparent().tag.split('}')[-1],''.join(x.getparent().xpath('.//w:t/text()',namespaces=ns))[:100])
for x in r.xpath('//w:instrText',namespaces=ns)[:4]:print('FIELD',repr(x.text),[ord(c) for c in x.text if c=='\\'])
print('BOOKMARK XML',etree.tostring(bookmarks[3].getparent(),pretty_print=True).decode()[-2000:])
print('endmarks',len(r.xpath('//w:bookmarkEnd',namespaces=ns)))
