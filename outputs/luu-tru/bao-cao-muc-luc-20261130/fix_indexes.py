from pathlib import Path
from copy import deepcopy
import zipfile,re,json,hashlib
from lxml import etree

OUT=Path(__file__).parent
SOURCE=Path('C:/Users/default.LAPTOP-AHOIE0PE/Downloads/Music Discovery Vietnam_BaoCaoDoAn.docx')
TARGET=OUT/'Music_Discovery_Vietnam_BaoCaoDoAn_SuaMucLuc_20261130.docx'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W='{'+NS['w']+'}'
def el(n,attrs=None,text=None):
    e=etree.Element(W+n)
    for k,v in (attrs or {}).items():e.set(W+k,str(v))
    if text is not None:e.text=text
    return e
def text(p):return ''.join(p.xpath('.//w:t/text()',namespaces=NS))
def style(p):
    s=p.find('w:pPr/w:pStyle',NS);return s.get(W+'val') if s is not None else ''
def settext(p,s):
    ts=p.xpath('.//w:t',namespaces=NS)
    if ts:
        ts[0].text=s
        for t in ts[1:]:t.text=''
    else:p.append(el('r'));p[-1].append(el('t',text=s))
def addbookmark(p,name,num):
    begin=el('bookmarkStart',{'name':name,'id':num});end=el('bookmarkEnd',{'id':num})
    index=1 if len(p) and p[0].tag==W+'pPr' else 0
    p.insert(index,begin);p.append(end)
def make_entry(template,label,bookmark):
    p=deepcopy(template)
    for child in list(p):
        if child.tag!=W+'pPr':p.remove(child)
    link=el('hyperlink',{'anchor':bookmark});run=el('r');run.append(el('t',text=label));link.append(run);p.append(link)
    r=el('r');r.append(el('tab'));p.append(r)
    r=el('r');r.append(el('fldChar',{'fldCharType':'begin'}));p.append(r)
    r=el('r');code=el('instrText',text=' PAGEREF '+bookmark+' \\h \\* roman ');code.set('{http://www.w3.org/XML/1998/namespace}space','preserve');r.append(code);p.append(r)
    r=el('r');r.append(el('fldChar',{'fldCharType':'separate'}));p.append(r)
    r=el('r');r.append(el('t',text='i'));p.append(r)
    r=el('r');r.append(el('fldChar',{'fldCharType':'end'}));p.append(r)
    return p

with zipfile.ZipFile(SOURCE) as z:parts={n:z.read(n) for n in z.namelist()}
root=etree.fromstring(parts['word/document.xml']);body=root.find('w:body',NS)
paragraphs=body.findall('w:p',NS)
headings=[p for p in paragraphs if style(p)=='Heading1']
find=lambda title:next(p for p in headings if text(p)==title)
figheading=find('DANH SÁCH HÌNH ẢNH');tableheading=find('DANH SÁCH BẢNG')
settext(figheading,'DANH MỤC HÌNH ẢNH');settext(tableheading,'DANH MỤC BẢNG')
addbookmark(figheading,'mdvn_index_figures',5001);addbookmark(tableheading,'mdvn_index_tables',5002)
tocstart=find('MỤC LỤC')
tocparas=[p for p in paragraphs if body.index(tocstart)<body.index(p)<body.index(figheading) and style(p)=='ReportIndex']
if not tocparas:tocparas=[p for p in paragraphs if body.index(tocstart)<body.index(p)<body.index(figheading) and style(p)=='ReportIndex'.replace(' ','')]
if not tocparas:
    tocparas=[p for p in paragraphs if body.index(tocstart)<body.index(p)<body.index(figheading) and 'mdvn_' in etree.tostring(p).decode()]
abbrev_entry=next(p for p in tocparas if text(p).startswith('DANH MỤC CHỮ VIẾT TẮT'))
abbrev_entry.addprevious(make_entry(abbrev_entry,'DANH MỤC HÌNH ẢNH','mdvn_index_figures'))
abbrev_entry.addprevious(make_entry(abbrev_entry,'DANH MỤC BẢNG','mdvn_index_tables'))

# Preliminary Roman numbering includes the introduction; Arabic starts at Chapter 1.
intro=find('MỞ ĐẦU');chapter1=next(p for p in headings if text(p).startswith('CHƯƠNG 1'))
section_paras=[p for p in paragraphs if p.find('w:pPr/w:sectPr',NS) is not None]
oldbreak=next(p for p in section_paras if body.index(p)<body.index(intro) and p.find('w:pPr/w:sectPr/w:pgNumType',NS) is not None)
sect=oldbreak.find('w:pPr/w:sectPr',NS);sect.getparent().remove(sect)
lastintro=body[body.index(chapter1)-1]
if lastintro.tag!=W+'p':raise RuntimeError('Expected final introduction paragraph')
ppr=lastintro.find('w:pPr',NS)
if ppr is None:ppr=el('pPr');lastintro.insert(0,ppr)
ppr.append(sect)

# Targeted screenshot reminders, preserving the user's narrative.
for p in paragraphs:
    t=text(p)
    if t.startswith('GHI CHÚ BỔ SUNG ẢNH GIAO DIỆN: Đăng nhập'):
        settext(p,t+' Bổ sung ảnh trang sở thích và lựa chọn phương pháp; thể hiện nhánh xếp hạng thực tế khi có phản hồi và khi hồ sơ chưa có dữ liệu.')
    elif t.startswith('GHI CHÚ BỔ SUNG ẢNH GIAO DIỆN: Màn hình nhận diện'):
        settext(p,t+' Chụp thêm trang lịch sử nhận diện và một tình huống từ chối đầu vào hoặc dịch vụ chưa sẵn sàng.')

appendix=next(p for p in headings if text(p).startswith('PHỤ LỤC B'))
tables=body.findall('w:tbl',NS)
checklist=next(t for t in reversed(tables) if body.index(t)>body.index(appendix))
for values in [
    ['Sở thích và phương pháp gợi ý','Hồ sơ sở thích, phương pháp yêu cầu và nhánh thực tế; có ví dụ khởi đầu lạnh','Chương 4 phần khám phá'],
    ['Lịch sử nhận diện','Lượt nhận diện được lưu, thời gian, kết quả và chi tiết bản ghi','Chương 4 phần nhận diện'],
    ['Phân quyền hai tài khoản','Tài khoản B không xem hoặc sửa được playlist của tài khoản A','Chương 4 phần kiểm thử'],
]:
    row=deepcopy(checklist.findall('w:tr',NS)[-1])
    for cell,value in zip(row.findall('w:tc',NS),values):
        ps=cell.findall('w:p',NS);settext(ps[0],value)
        for extra in ps[1:]:cell.remove(extra)
    checklist.append(row)

# Normalize each page-reference field and use one numeric style per section.
roman_names=set()
for p in body.findall('w:p',NS):
    if body.index(p)>=body.index(chapter1):break
    for b in p.findall('w:bookmarkStart',NS):roman_names.add(b.get(W+'name'))
for code in root.xpath('//w:instrText',namespaces=NS):
    match=re.search(r'PAGEREF\s+(\w+)',code.text or '')
    if match:
        code.text=' PAGEREF '+match[1]+' \\h \\* '+('roman' if match[1] in roman_names else 'Arabic')+' '
        code.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
for f in root.xpath('//w:fldChar',namespaces=NS):
    if f.get(W+'fldCharType')=='begin':f.set(W+'dirty','false')
parts['word/document.xml']=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
settings=etree.fromstring(parts['word/settings.xml'])
update=settings.find('w:updateFields',NS)
if update is None:update=el('updateFields');settings.append(update)
update.set(W+'val','false')
parts['word/settings.xml']=etree.tostring(settings,encoding='UTF-8',xml_declaration=True,standalone=True)
with zipfile.ZipFile(TARGET,'w',zipfile.ZIP_DEFLATED) as z:
    for name,data in parts.items():z.writestr(name,data)

records=[]
for p in body.findall('w:p',NS):
    for b in p.findall('w:bookmarkStart',NS):
        name=b.get(W+'name','')
        if name.startswith('mdvn_'):records.append({'name':name,'text':text(p),'roman':name in roman_names})
(OUT/'page-reference-records.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
(OUT/'source-sha256.txt').write_text(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),encoding='ascii')
print(TARGET)
print('bookmarks',len(records),'Roman references',len(roman_names))
