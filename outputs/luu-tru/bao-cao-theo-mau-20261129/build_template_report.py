from pathlib import Path
from copy import deepcopy
from io import BytesIO
import json,re,hashlib,zipfile
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.table import Table

ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
REF=Path('C:/Users/default.LAPTOP-AHOIE0PE/Downloads/2251220025_LECHITHANH_DOAN.docx')
SRC=ROOT/'outputs/bao-cao-20261128/BaoCao_Music_Discovery_Vietnam_Final_20261129.docx'
OLD=ROOT/'outputs/bao-cao-20261128/figures';FIG=OUT/'figures'
FINAL=OUT/'BaoCao_Music_Discovery_Vietnam_TheoMau_20261130.docx'
assert hashlib.sha256(REF.read_bytes()).hexdigest()=='7f7e5e831eea4288e8dc34ca712a5822e49139c9d28be878f2532b858bacf8f9'
doc=Document(REF);src=Document(SRC)
sections=[deepcopy(s._sectPr) for s in doc.sections]
covers=[deepcopy(p._p) for p in doc.paragraphs[:52]]
body=doc._element.body
for el in list(body):body.remove(el)
body.append(deepcopy(sections[-1]))

for n in ['Normal','Normal (Web)','Heading 1','Heading 2','Heading 3','Heading 4','Caption','TOC Heading']:
    if n not in doc.styles:continue
    st=doc.styles[n];st.font.name='Times New Roman';st.font.size=Pt(13);st.font.color.rgb=RGBColor(0,0,0)
    rpr=st.element.get_or_add_rPr();rf=rpr.find(qn('w:rFonts'))
    if rf is not None:
        for k in list(rf.attrib):
            if 'Theme' in k:del rf.attrib[k]
        for k in ['ascii','hAnsi','eastAsia','cs']:rf.set(qn('w:'+k),'Times New Roman')
    pf=st.paragraph_format;pf.space_before=Pt(0);pf.space_after=Pt(3);pf.line_spacing=1.5
    pf.first_line_indent=Cm(1);pf.alignment=WD_ALIGN_PARAGRAPH.LEFT
    for tag in ['numPr','pBdr']:
        for e in list(st.element.get_or_add_pPr().findall(qn('w:'+tag))):e.getparent().remove(e)
for n in ['Heading 1','Heading 2','Heading 3','Heading 4','TOC Heading']:
    if n not in doc.styles:continue
    st=doc.styles[n];st.font.bold=True;st.paragraph_format.first_line_indent=Cm(0)
    st.paragraph_format.keep_with_next=True;st.paragraph_format.space_before=Pt(8);st.paragraph_format.space_after=Pt(5)
doc.styles['Heading 1'].font.size=Pt(15)
doc.styles['Heading 1'].paragraph_format.page_break_before=True
doc.styles['Heading 1'].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
doc.styles['Caption'].font.size=Pt(12);doc.styles['Caption'].font.italic=False
doc.styles['Caption'].paragraph_format.first_line_indent=Cm(0)
doc.styles['Caption'].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
if 'Report Index' not in doc.styles:doc.styles.add_style('Report Index',WD_STYLE_TYPE.PARAGRAPH)
st=doc.styles['Report Index'];st.font.name='Times New Roman';st.font.size=Pt(11)
st.paragraph_format.line_spacing=1.1;st.paragraph_format.space_after=Pt(3);st.paragraph_format.first_line_indent=Cm(0)
st.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT

def insert(el):body.insert(len(body)-1,el)
def p(t='',style=None,indent=True):
    para=doc.add_paragraph(t,style)
    para.alignment=WD_ALIGN_PARAGRAPH.LEFT
    para.paragraph_format.first_line_indent=Cm(1 if indent else 0)
    para.paragraph_format.line_spacing=1.5;para.paragraph_format.space_after=Pt(3)
    return para
def h(t,level=2):return doc.add_heading(t,level)
def caption(t):
    x=p(t,'Caption',False);x.alignment=WD_ALIGN_PARAGRAPH.CENTER;x.paragraph_format.keep_with_next=True;return x
def fig(name,title,source,old=False,width=15.9):
    f=(OLD if old else FIG)/(name+'.png')
    a=p('',indent=False);a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.paragraph_format.keep_with_next=True
    a.paragraph_format.line_spacing=1;a.add_run().add_picture(str(f),width=Cm(width))
    c=caption('Hình X '+title)
    s=p('Nguồn: '+source,indent=False);s.alignment=WD_ALIGN_PARAGRAPH.CENTER;s.paragraph_format.line_spacing=1.15
    for r in s.runs:r.italic=True;r.font.size=Pt(10)
    return c
def table(title,headers,rows,widths=None):
    if title!='Các chữ viết tắt sử dụng trong báo cáo':caption('Bảng X '+title)
    t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
    for c,v in zip(t.rows[0].cells,headers):c.text=str(v)
    for row in rows:
        for c,v in zip(t.add_row().cells,row):c.text=str(v)
    for i,row in enumerate(t.rows):
        trpr=row._tr.get_or_add_trPr();trpr.append(OxmlElement('w:cantSplit'))
        if i==0:trpr.append(OxmlElement('w:tblHeader'))
        for j,c in enumerate(row.cells):
            if widths:c.width=Cm(widths[j])
            tcpr=c._tc.get_or_add_tcPr();bd=OxmlElement('w:tcBorders')
            for s in ['top','left','bottom','right']:
                e=OxmlElement('w:'+s);e.set(qn('w:val'),'single');e.set(qn('w:color'),'D9D9D9');e.set(qn('w:sz'),'4');bd.append(e)
            tcpr.append(bd);sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EAEAEA' if i==0 else 'FFFFFF');tcpr.append(sh)
            for a in c.paragraphs:
                a.alignment=WD_ALIGN_PARAGRAPH.LEFT;a.paragraph_format.first_line_indent=Cm(0)
                a.paragraph_format.line_spacing=1.1;a.paragraph_format.space_after=Pt(4);a.paragraph_format.space_before=Pt(4)
                if len(t.rows)<=7:a.paragraph_format.keep_with_next=i<len(t.rows)-1
                for r in a.runs:r.font.size=Pt(11);r.bold=i==0
    return t
def marker(name):
    a=p('[[INDEX_'+name+']]',indent=False)
    return a
def end_section(sect):
    a=p('',indent=False);a.paragraph_format.space_after=Pt(0);a.paragraph_format.line_spacing=1
    a._p.get_or_add_pPr().append(deepcopy(sect))

# Reuse the reference cover elements and logo, with deliberate reflow.
TOPIC='ĐỀ TÀI: XÂY DỰNG HỆ THỐNG NGHE NHẠC THÔNG MINH TÍCH HỢP NHẬN DIỆN ÂM THANH VÀ GỢI Ý NHẠC'
for cover in range(2):
    base=cover*26
    keep=[0,1,2,3,4,5,6,11,12,13,14,15,25]
    for idx in keep:
        node=deepcopy(covers[base+idx])
        # Place the section break after the second cover as a separate paragraph.
        for e in node.xpath('.//w:sectPr'):e.getparent().remove(e)
        insert(node);a=Paragraph(node,doc._body)
        a.paragraph_format.first_line_indent=Cm(0);a.paragraph_format.line_spacing=1.15
        a.paragraph_format.space_after=Pt(6);a.paragraph_format.space_before=Pt(0)
        a.paragraph_format.keep_with_next=False
        a.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if idx==0 and cover==1:a.paragraph_format.page_break_before=True
        if idx==5:a.text=TOPIC;a.paragraph_format.space_after=Pt(16)
        if idx==6:a.text='';a.paragraph_format.space_after=Pt(55)
        if idx in [11,12,13,14,15]:
            label={11:'Giảng viên hướng dẫn',12:'Sinh viên thực hiện',13:'Mã số sinh viên',14:'Lớp',15:'Khóa'}[idx]
            a.text=f'{label}:  ...........................................................'
            a.alignment=WD_ALIGN_PARAGRAPH.LEFT;a.paragraph_format.left_indent=Cm(.7)
            a.paragraph_format.space_after=Pt(7)
        if idx==25:a.text='Đà Nẵng, năm 2026';a.paragraph_format.space_before=Pt(85)
        for r in a.runs:
            r.font.name='Times New Roman';r.font.size=Pt(14 if idx in [0,1,5] else 19 if idx in [3,4] else 13)
            r.bold=idx in [0,1,3,4,5];r.italic=idx==25;r.font.color.rgb=RGBColor(0,0,0)
    if cover==1:end_section(sections[0])

h('TÓM TẮT',1)
p('Tên đề tài: Xây dựng hệ thống nghe nhạc thông minh tích hợp nhận diện âm thanh và gợi ý nhạc',indent=False)
p('Sinh viên thực hiện: ...........................................................',indent=False)
p('Mã số sinh viên: ...................................    Lớp: ........................',indent=False)
p('Music Discovery Vietnam là ứng dụng web kết hợp tìm kiếm, nghe nhạc, nhận diện bài hát từ âm thanh và khám phá các bài phù hợp với sở thích. Hệ thống sử dụng Next.js và React ở giao diện, FastAPI ở backend, Supabase Auth để xác thực và PostgreSQL để lưu dữ liệu nghiệp vụ. Nội dung báo cáo tập trung vào việc xây dựng các luồng chức năng, tổ chức dữ liệu, triển khai thuật toán và đánh giá kết quả có thể đối chiếu với mã nguồn.')
p('Nhận diện nội bộ được triển khai theo ba hướng: Landmark fingerprint, MFCC kết hợp subsequence DTW và vector âm thanh từ CLAP huấn luyện sẵn. Dataset tham chiếu hiện có 800 mục WAV toàn thời lượng trong source. Trên 120 truy vấn từ 10 bài trong kho, ba phương pháp lần lượt tìm đúng 87, 51 và 25 truy vấn. Trên 24 truy vấn ngoài kho, số lần chấp nhận nhầm là 4, 10 và 6. Những số liệu này phản ánh bộ test hiện có, không có nghĩa toàn bộ 800 bài đã được kiểm thử độc lập.')
p('Phần gợi ý được trình bày theo ba hướng TF-IDF trên metadata, Hybrid kết hợp nội dung với tín hiệu hành vi và SVD 48 chiều. Dữ liệu tương tác ListenBrainz được tổ chức riêng với 3.283 người nghe, 2.000 bài và 167.468 sự kiện. Trên phép chia theo thời gian, Hybrid đạt Recall@10 bằng 0,142083 và nDCG@10 bằng 0,118452. Nhánh gợi ý từ đặc trưng audio của kho 800 mục đạt Precision@10 bằng 0,333166 theo tiêu chí cùng thể loại nguồn. Chất lượng cảm nhận của người dùng và độ đúng bản ghi cần được đánh giá theo các giao thức khác nhau.')
p('Từ khóa: nhận diện âm thanh, Landmark, MFCC, DTW, CLAP, TF-IDF, Hybrid, SVD, ListenBrainz.',indent=False)
h('LỜI NÓI ĐẦU VÀ CẢM ƠN',1)
p('Sự phát triển của các nền tảng âm nhạc trực tuyến làm cho việc tiếp cận một số lượng lớn bản nhạc trở nên thuận tiện, nhưng đồng thời đặt ra nhu cầu nhận diện nội dung đang nghe và tìm kiếm những bài tiếp theo phù hợp. Từ nhu cầu đó, em lựa chọn thực hiện đề tài xây dựng hệ thống nghe nhạc thông minh tích hợp nhận diện âm thanh và gợi ý nhạc. Đề tài tạo cơ hội vận dụng kiến thức về lập trình web, cơ sở dữ liệu, xử lý tín hiệu và học máy trong một sản phẩm có các luồng sử dụng cụ thể.')
p('Trong quá trình thực hiện, em tìm hiểu nguyên lý biểu diễn âm thanh, cách tổ chức kho tham chiếu, phương pháp đánh giá nhận diện và gợi ý, đồng thời xây dựng các chức năng tài khoản, thư viện và phát nhạc. Báo cáo trình bày mối liên hệ giữa cơ sở lý thuyết, lựa chọn triển khai và bằng chứng thực nghiệm; các hạn chế được phân tích để xác định công việc cần tiếp tục hoàn thiện.')
p('Em xin gửi lời cảm ơn đến quý thầy cô Khoa Công nghệ Thông tin, Trường Đại học Kiến trúc Đà Nẵng đã truyền đạt kiến thức chuyên môn trong quá trình học tập. Em cũng xin cảm ơn giảng viên hướng dẫn đã dành thời gian góp ý cho việc xác định phạm vi đề tài, cách triển khai và hình thức trình bày báo cáo.')
p('Do giới hạn về thời gian, dữ liệu và kinh nghiệm, sản phẩm và báo cáo vẫn còn những điểm cần bổ sung. Em mong nhận được các nhận xét của quý thầy cô để tiếp tục cải thiện chất lượng dữ liệu, đánh giá mô hình và hoàn thiện hệ thống. Em xin chân thành cảm ơn!')
for t in ['Đà Nẵng, ngày ...... tháng ...... năm 2026','Sinh viên thực hiện','........................................']:
    a=p(t,indent=False);a.alignment=WD_ALIGN_PARAGRAPH.RIGHT
h('CAM ĐOAN',1)
p('Em xin cam đoan rằng báo cáo được hoàn thiện trên cơ sở quá trình tìm hiểu và thực hiện đề tài xây dựng hệ thống nghe nhạc thông minh tích hợp nhận diện âm thanh và gợi ý nhạc. Các nội dung tham khảo, thư viện và mô hình sử dụng trong hệ thống được trình bày theo nguồn tương ứng; các kết quả thực nghiệm được đối chiếu với dữ liệu và artifact lưu trong dự án.')
p('Những phương pháp sử dụng mô hình huấn luyện sẵn hoặc dịch vụ bên ngoài được ghi rõ phạm vi tích hợp. Các số liệu chưa được thực nghiệm hoặc kiểm chứng không được trình bày như kết quả đã đạt. Em chịu trách nhiệm kiểm tra lại thông tin, nguồn dữ liệu, quyền sử dụng nội dung và tính chính xác của bản báo cáo trước khi ký xác nhận và nộp cho Hội đồng.')
for t in ['Đà Nẵng, ngày ...... tháng ...... năm 2026','Sinh viên thực hiện','Ký và ghi rõ họ tên','........................................']:
    a=p(t,indent=False);a.alignment=WD_ALIGN_PARAGRAPH.RIGHT
for title,name in [('MỤC LỤC','CONTENTS'),('DANH SÁCH HÌNH ẢNH','FIGURES'),('DANH SÁCH BẢNG','TABLES')]:
    h(title,1);marker(name)
h('DANH MỤC CHỮ VIẾT TẮT',1)
table('Các chữ viết tắt sử dụng trong báo cáo',['Từ viết tắt','Diễn giải','Ý nghĩa sử dụng'],[
('API','Application Programming Interface','Giao diện trao đổi giữa các thành phần'),('HTTP','Hypertext Transfer Protocol','Giao thức yêu cầu và phản hồi web'),('JSON','JavaScript Object Notation','Định dạng dữ liệu API'),('PCM','Pulse Code Modulation','Biểu diễn mẫu âm thanh'),('FFT','Fast Fourier Transform','Thuật toán biến đổi Fourier'),('STFT','Short Time Fourier Transform','Biểu diễn phổ theo thời gian'),('MFCC','Mel Frequency Cepstral Coefficients','Đặc trưng bao phổ theo thang Mel'),('DTW','Dynamic Time Warping','Căn chỉnh hai chuỗi đặc trưng'),('CLAP','Contrastive Language Audio Pretraining','Mô hình biểu diễn audio và text'),('TF IDF','Term Frequency Inverse Document Frequency','Trọng số đặc trưng metadata'),('SVD','Singular Value Decomposition','Phân rã ma trận hạng thấp'),('RLS','Row Level Security','Kiểm soát truy cập từng dòng dữ liệu'),('PKCE','Proof Key for Code Exchange','Bảo vệ trao đổi mã cấp quyền OAuth'),('FAR','False Acceptance Rate','Tỷ lệ nhận nhầm truy vấn ngoài kho'),('nDCG','Normalized Discounted Cumulative Gain','Chất lượng thứ hạng gợi ý'),('WAV','Waveform Audio File Format','Định dạng âm thanh chuẩn hóa')],[2.4,6.4,7.2])
end_section(sections[1])

# Import source elements with their image relationships, replacing only report content.
image_map={}
for rid,rel in src.part.rels.items():
    if rel.reltype.endswith('/image'):
        blob=rel.target_part.blob
        if hashlib.sha256(blob).digest()==hashlib.sha256((OLD/'seq_recommend.png').read_bytes()).digest():
            blob=(FIG/'seq_recommend.png').read_bytes()
        newrid,_=doc.part.get_or_add_image(BytesIO(blob));image_map[rid]=newrid
    elif rel.reltype.endswith('/hyperlink'):
        image_map[rid]=doc.part.relate_to(rel.target_ref,rel.reltype,is_external=True)
chunks={};current=None
for el in src._element.body:
    if el.tag==qn('w:p'):
        a=Paragraph(el,src._body)
        if a.style.name=='Heading 1':current=a.text.strip()
    if current:chunks.setdefault(current,[]).append(el)

def imported(el):
    cp=deepcopy(el)
    for n in cp.iter():
        for key,val in list(n.attrib.items()):
            if key in [qn('r:embed'),qn('r:id'),qn('r:link')] and val in image_map:n.set(key,image_map[val])
    for n in list(cp.xpath('.//w:sectPr'))+list(cp.xpath('.//w:bookmarkStart'))+list(cp.xpath('.//w:bookmarkEnd')):
        n.getparent().remove(n)
    return cp
def txt(el):return ''.join(el.itertext()) if False else ''.join(el.xpath('.//w:t/text()'))
def replace_text_node(el,s):
    a=Paragraph(el,doc._body);a.text=s
def copy_chunk(key):
    for el in chunks.get(key,[]):
        if el.tag==qn('w:sectPr'):continue
        insert(imported(el))

copy_chunk('MỞ ĐẦU')
h('CHƯƠNG 1 TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT',1)
p('Chương này hệ thống hóa các khái niệm và công nghệ làm nền tảng cho đề tài. Nội dung được trình bày từ kiến trúc web và biểu diễn dữ liệu đến xử lý âm thanh, các mô hình gợi ý và phương pháp đánh giá. Tham số triển khai cụ thể, dữ liệu và kết quả của đồ án được tập trung ở Chương 2 để phân biệt kiến thức lý thuyết với bằng chứng thực nghiệm.')
h('1.1 Tổng quan bài toán và kiến trúc ứng dụng web')
p('Một ứng dụng web tổ chức tương tác thông qua trình duyệt, máy chủ và các nguồn dữ liệu. Trình duyệt tiếp nhận thao tác, gửi yêu cầu và biểu diễn kết quả; backend xử lý nghiệp vụ, truy cập dữ liệu và kết nối dịch vụ; cơ sở dữ liệu lưu trạng thái cần duy trì giữa các phiên sử dụng. Cách phân chia này giúp mỗi thành phần có trách nhiệm rõ ràng và có thể kiểm tra độc lập.')
p('Trong bài toán âm nhạc, tìm kiếm metadata, nhận diện bản ghi và gợi ý là ba nhiệm vụ liên quan nhưng không tương đương. Tìm kiếm đối chiếu từ khóa với tên bài hoặc nghệ sĩ. Nhận diện đối chiếu tín hiệu âm thanh với bản tham chiếu. Gợi ý xếp hạng bài theo sự phù hợp đối với một hồ sơ hoặc một ngữ cảnh. Một kết quả nhận diện có thể tạo từ khóa tìm kiếm và sau đó trở thành bài hạt giống cho gợi ý.')
fig('web_layers','Nguyên lý trao đổi giữa các lớp của ứng dụng web','Tác giả vẽ dựa trên cách tổ chức frontend và backend của Music Discovery Vietnam [13].')
p('Việc phân tách các tác vụ cũng giúp tránh diễn giải sai dữ liệu. Catalog có tên một bài không có nghĩa hệ thống đã có audio để nhận diện bài đó. Kết nối một dịch vụ phát nhạc không tự tạo lịch sử tương tác để huấn luyện mô hình. Vì vậy thiết kế cần xác định rõ nguồn metadata, nguồn audio và nguồn tín hiệu sở thích trước khi chọn thuật toán.')
h('1.2 Công nghệ giao diện và mô hình thành phần')
p('React tổ chức giao diện bằng các thành phần có thể tái sử dụng. Mỗi thành phần nhận dữ liệu đầu vào, quản lý trạng thái cần thiết và trả về cấu trúc hiển thị. Việc ghép các thành phần nhỏ giúp những hành động chung như chọn bài, thích bài hoặc mở chi tiết có cách hoạt động nhất quán trên nhiều trang [14].')
p('Next.js bổ sung tổ chức trang, bố cục và điều hướng cho ứng dụng React. Dự án sử dụng phiên bản 14 với thư mục app; các trang tìm kiếm, nhận diện và khám phá chia sẻ những phần giao diện chung nhưng có nguồn dữ liệu và trạng thái riêng. Khi mô tả lý thuyết cần phân biệt khả năng của framework với chức năng thực tế đã được triển khai trong source [15].')
fig('component_tree','Mô hình tái sử dụng thành phần giao diện','Tác giả vẽ theo cấu trúc frontend/src/app và frontend/src/components [13]; khái niệm thành phần tham khảo [14].')
p('Giao diện âm nhạc còn có trạng thái bất đồng bộ: đang tải danh sách, đang ghi micro, đang nhận diện hoặc player chưa sẵn sàng. Một thao tác mạng có thể thành công, không có dữ liệu hoặc thất bại. Thiết kế trạng thái rõ ràng giúp người dùng hiểu điều gì đang diễn ra và cung cấp bằng chứng khi kiểm thử từng luồng.')
p('TypeScript bổ sung mô tả kiểu ở thời điểm phát triển; việc kiểm tra kiểu không thay cho kiểm tra dữ liệu thật khi request đến backend. Cùng một trường track_id có thể mang ý nghĩa khác nhau giữa provider Spotify và kho nội bộ. Do đó hợp đồng dữ liệu cần kèm nguồn, kiểu định danh và các trường bắt buộc thay vì chỉ sử dụng chuỗi không có ngữ cảnh.')
h('1.3 Backend API và kiểm tra dữ liệu')
p('API định nghĩa cách các thành phần gửi yêu cầu, truyền dữ liệu và nhận phản hồi. Trong mô hình HTTP, phương thức và đường dẫn xác định thao tác, phần đầu mang thông tin như token, còn phần thân chứa dữ liệu gửi lên. JSON phù hợp với metadata và trạng thái; tệp âm thanh được truyền theo cơ chế upload để backend có thể kiểm tra định dạng và giới hạn riêng.')
p('FastAPI hỗ trợ xây API bằng kiểu dữ liệu Python, kiểm tra đầu vào và mô tả OpenAPI. Cơ chế dependency cho phép tổ chức các bước dùng chung như đọc cấu hình, xác thực và lấy client dữ liệu [16]. Trong đồ án, route tiếp nhận request, service thực hiện thuật toán, còn lớp core quản lý những trách nhiệm xuyên suốt. Phân chia này thuận tiện cho kiểm thử từng phần.')
fig('api_lifecycle','Các bước kiểm tra và xử lý một yêu cầu API','Tác giả vẽ theo backend/app/core và backend/app/routers [13]; đặc trưng nền tảng tham khảo [16].')
p('Mã phản hồi phải phân biệt nguyên nhân. Phiên không hợp lệ khác với tệp âm thanh quá ngắn; không tìm thấy bản ghi khác với thiếu chỉ mục hoặc lỗi dịch vụ. Nếu gộp tất cả thành một thông báo chung, số liệu đánh giá sẽ lẫn lỗi thuật toán với lỗi vận hành. Đối với nhận diện, dữ liệu trả về cần có trạng thái, danh tính bản ghi, phương pháp và các cảnh báo liên quan.')
h('1.4 Cơ sở dữ liệu xác thực và phân quyền')
p('Cơ sở dữ liệu quan hệ tổ chức dữ liệu bằng các bảng và ràng buộc. Khóa chính xác định một dòng; khóa ngoại diễn tả quan hệ và có thể ngăn dữ liệu tham chiếu tới đối tượng không tồn tại. Các quy tắc như một playlist thuộc về một người dùng cần được thể hiện bằng cả thiết kế schema và kiểm tra quyền khi thao tác, không chỉ bằng vị trí của nút trên giao diện.')
p('Xác thực trả lời câu hỏi người đang thực hiện là ai, còn phân quyền xác định người đó được truy cập dữ liệu nào. Supabase Auth cung cấp cơ chế phiên và token cho ứng dụng [17]. RLS trong PostgreSQL kiểm soát quyền trên từng dòng theo chính sách được khai báo; token người dùng cần được chuyển đúng xuống lớp dữ liệu để chính sách có đủ ngữ cảnh [11].')
fig('auth_principle','Quan hệ giữa xác thực phiên và phân quyền từng dòng','Tác giả vẽ theo core/auth.py và core/supabase.py [13]; tham khảo khái niệm Auth [17] và RLS [11].')
p('Một API không được tin user_id tùy ý trong request để quyết định chủ sở hữu. Hệ thống cần lấy danh tính từ phiên đã được xác minh, sau đó kiểm tra quyền trên tài nguyên yêu cầu. Khi so sánh hai tài khoản trong kiểm thử, điều cần chứng minh là tài khoản thứ hai không thể đọc hoặc thay đổi dữ liệu riêng của tài khoản thứ nhất bằng cách đổi tham số.')
h('1.5 Âm thanh số và chuẩn hóa tín hiệu')
p('Tín hiệu âm thanh liên tục được số hóa thành chuỗi mẫu biên độ. Tần số lấy mẫu là số mẫu mỗi giây; số kênh mô tả cách lưu âm thanh mono hoặc stereo; độ sâu bit mô tả số mức lượng tử hóa. Một tệp có đuôi WAV vẫn có thể có codec, số kênh và tần số khác nhau, nên phần giải mã phải kiểm tra nội dung thực thay vì chỉ dựa vào tên tệp.')
p('Chuẩn hóa đầu vào giúp những phương pháp nhận diện nhận cùng một loại dữ liệu. Dự án dùng PCM16 mono 11.025 Hz trong nhánh so khớp nội bộ. Khi chuyển về một kênh, cần tránh làm mất hoàn toàn thành phần tín hiệu do cách phối kênh; khi hạ tần số lấy mẫu cần xét lọc chống aliasing. Việc đổi tần số không tự khôi phục phần thông tin đã mất trong bản thu gốc.')
fig('audio_pipeline','Chuỗi chuẩn hóa và xử lý trong nhận diện bản ghi','Tác giả vẽ theo audio_decode.py, mfcc_dtw.py và identify.py [13].')
fig('waveform','Dạng sóng của một đoạn âm thanh trong source','Tác giả tính từ giây 20 đến 28 của mục Anh Tự Do Nhưng Cô Đơn trong full/catalog.json; đây là minh họa tín hiệu, không phải phép đo chất lượng nhận diện.')
p('Dạng sóng cho biết sự thay đổi biên độ theo thời gian, giúp quan sát đoạn gần im lặng, clipping hoặc thay đổi mức âm lượng. Tuy nhiên hai đoạn có dạng sóng trông khác nhau vẫn có thể đến từ cùng bản ghi khi một đoạn đã qua thiết bị thu. Vì vậy hệ thống thường chuyển tín hiệu sang đặc trưng ổn định hơn trước khi tìm ứng viên.')
h('1.6 Phân tích phổ và biến đổi Fourier ngắn hạn')
p('Biến đổi Fourier biểu diễn tín hiệu bằng các thành phần tần số. Âm nhạc biến đổi theo thời gian nên một phổ duy nhất cho toàn bộ bài khó mô tả các sự kiện cục bộ. STFT chia tín hiệu thành các khung có chồng lấn rồi thực hiện biến đổi trên từng khung. Cách biểu diễn này tạo một ma trận thời gian và tần số, còn màu trong spectrogram thường mô tả năng lượng tương đối [18].')
fig('eq_stft','Biểu thức STFT và khóa đặc trưng Landmark','Tác giả biên soạn công thức nền theo [1] và đối chiếu landmark_fingerprint.py [13].',True)
p('Trong công thức, x là chuỗi mẫu, N là độ dài khung, H là bước nhảy và w là cửa sổ. Khung dài phân biệt tần số tốt hơn nhưng làm mờ thời điểm xảy ra sự kiện; khung ngắn xác định thời điểm tốt hơn nhưng độ phân giải tần số giảm. Cửa sổ như Hann làm giảm ảnh hưởng của biên khung không liên tục. Đây là những đánh đổi thiết kế, không có một cấu hình tốt nhất cho mọi nhiệm vụ.')
fig('spectrogram','Phổ thời gian tần số của cùng đoạn audio minh họa','Tác giả tính trực tiếp từ audio tham chiếu ở giây 20 đến 28, FFT 1.024 và hop 128; không dùng hình này thay cho kết quả test.')
p('Trước khi so sánh kết quả giữa các phương pháp cần biết chúng có cùng tín hiệu chuẩn hóa hay không. Một thay đổi về lấy mẫu, cửa sổ hoặc giới hạn thời lượng có thể làm khác số đặc trưng được tạo. Vì vậy các tham số và phiên bản dữ liệu cần được ghi cùng artifact, thay vì chỉ lưu tên thuật toán.')
h('1.7 Nhận diện bằng Landmark fingerprint')
p('Fingerprint âm thanh là một biểu diễn rút gọn dùng tìm lại bản ghi. Landmark chọn các đỉnh phổ nổi bật rồi ghép đỉnh mốc và đỉnh đích theo khoảng cách thời gian. Một khóa được tạo từ hai vị trí tần số và độ lệch thời gian; nhiều khóa kết hợp tạo dấu hiệu đủ đặc trưng để truy hồi cùng bản ghi [1].')
fig('landmark_peaks','Minh họa đỉnh phổ và cách ghép cặp Landmark','Tác giả vẽ trên spectrogram của đoạn audio thật trong source; các cặp được chọn để giải thích nguyên lý, không phải toàn bộ khóa của chỉ mục.')
p('Khi truy vấn, các khóa trùng được liên kết với bài tham chiếu và thời điểm của chúng. Nếu truy vấn nằm ở một đoạn của bản gốc, những cặp khớp đúng có xu hướng tập trung vào cùng độ lệch giữa thời gian tham chiếu và thời gian truy vấn. Việc đếm phiếu theo độ lệch giúp phân biệt bằng chứng nhất quán với các trùng hợp rời rạc.')
p('Đặc trưng này hướng đến cùng bản ghi hơn là cùng thể loại. Một bản cover hoặc bản phối khác có thể giữ giai điệu nhưng thay cấu trúc phổ và không khớp fingerprint. Ngược lại, một đoạn bản gốc qua nhiễu hoặc giảm biên độ vẫn có thể giữ đủ đỉnh để nhận lại. Mức độ bền vững cần được đo bằng truy vấn ngoài kho và các điều kiện thu khác nhau.')
p('Lập chỉ mục Landmark là quá trình trích và lưu đặc trưng, không phải huấn luyện một mạng nơ-ron. Hiệu chỉnh ngưỡng xác định lượng bằng chứng cần để chấp nhận ứng viên. Khi quy mô kho, số khóa lấy mẫu hoặc hàm điểm thay đổi, ngưỡng cũ có thể không còn phù hợp và cần được kiểm tra lại.')
h('1.8 Đặc trưng MFCC và bao phổ âm thanh')
p('MFCC mô tả dạng bao phổ bằng cách đi qua ngân bộ lọc theo thang Mel. Năng lượng phổ được gộp vào các dải, lấy log rồi biến đổi cosine rời rạc để thu một số hệ số. Thang Mel biểu diễn tần số theo một quy đổi gần với cách cảm nhận độ cao âm, còn bước log làm giảm mức chênh lệch năng lượng lớn giữa các dải [2].')
fig('mfcc_pipeline','Quy trình tạo chuỗi MFCC trong đồ án','Tác giả vẽ theo mfcc_features và _filters trong mfcc_dtw.py [13].')
fig('eq_mfcc','Thang Mel và biểu thức hệ số MFCC','Tác giả biên soạn công thức nền theo [2] và cách chuẩn hóa DCT trong source [13].',True)
p('Trong công thức, E_b là năng lượng tại bộ lọc thứ b, M là số bộ lọc và r là chỉ số cepstrum. Đồ án dùng 40 bộ lọc và giữ C1 đến C13, bỏ C0 nhằm giảm ảnh hưởng thành phần liên quan mức năng lượng tổng. Cách tính và chuẩn hóa cụ thể phải được nêu rõ vì MFCC từ hai thư viện hoặc hai cấu hình không nhất thiết có cùng giá trị.')
p('MFCC biểu diễn đặc điểm âm sắc và biến đổi theo thời gian. Chỉ lấy trung bình toàn bài có thể làm mất thông tin thứ tự; giữ chuỗi vector cho phép căn chỉnh một đoạn với các vị trí trong tham chiếu. Tuy nhiên sự giống nhau về bao phổ không bảo đảm hai đoạn là cùng bản ghi, nên cần thêm quy tắc quyết định và đánh giá ngoài kho.')
h('1.9 Căn chỉnh chuỗi bằng subsequence DTW')
p('DTW tìm một đường đi qua ma trận chi phí để ghép các phần tử của hai chuỗi. Phương pháp cho phép vị trí tương ứng dịch chuyển trong giới hạn bước đi, thay vì buộc hai vector ở cùng chỉ số phải khớp nhau. Với subsequence DTW, truy vấn có thể khớp vào một đoạn trong tham chiếu mà không bắt buộc bắt đầu từ thời điểm đầu bài [3].')
fig('dtw_example','Ví dụ ma trận chi phí và đường căn chỉnh','Tác giả tạo ví dụ số để minh họa nguyên lý subsequence DTW [3]; đây không phải ma trận kết quả của test nhận diện.')
fig('eq_dtw','Các nhánh truy hồi DTW được sử dụng trong source','Tác giả biểu diễn từ subsequence_dtw trong mfcc_dtw.py [13].',True)
p('Chi phí cục bộ của đồ án dựa trên độ không tương đồng cosine giữa các vector đã chuẩn hóa. Những bước (1,1), (1,2) và (2,1) cho phép căn chỉnh có thay đổi tốc độ tương đối trong phạm vi nhất định. Chi phí đường đi được chuẩn hóa theo tiến độ truy vấn để tránh ưu tiên không hợp lý những đường dài hoặc ngắn khác nhau.')
p('Độ phức tạp so chuỗi tăng theo số khung của truy vấn và tham chiếu. Khi phải quét nhiều bài, tổng thời gian có thể lớn hơn một hệ thống tra cứu bằng khóa đã lập chỉ mục. Một hướng tối ưu là giảm số ứng viên trước khi căn chỉnh chi tiết, nhưng mọi tối ưu cần được kiểm tra lại để bảo đảm không làm mất những bài đúng.')
h('1.10 Audio embedding và mô hình CLAP')
p('Embedding là vector số biểu diễn đối tượng trong một không gian đặc trưng. CLAP học liên hệ giữa audio và mô tả ngôn ngữ bằng học tương phản: cặp phù hợp được kéo gần hơn so với cặp không phù hợp. Sau bộ mã hóa và projection, audio và text có thể được so trong một không gian chung [4], [5].')
fig('clap_pipeline','Quá trình tạo vector âm thanh bằng CLAP','Tác giả vẽ theo audio_embedding.py [13]; nguyên lý mô hình tham khảo [4], [5].')
fig('cosine_example','Minh họa ý nghĩa hình học của độ tương đồng cosine','Tác giả vẽ ví dụ hình học; các vector trong hình không phải vector của bản nhạc cụ thể.')
p('Cosine đo góc giữa hai vector; khi đã chuẩn hóa L2, nó tương đương tích vô hướng. Giá trị gần một cho biết hai biểu diễn cùng hướng nhưng không phải xác suất đúng. Với mô hình có tính ngữ nghĩa, hai bản nhạc cùng phong cách có thể gần nhau dù không phải cùng bản ghi. Đó là lý do phải phân biệt truy hồi nội dung với nhận diện danh tính audio.')
p('Đồ án dùng checkpoint đã huấn luyện sẵn và suy luận cục bộ. Phần nhận diện so vector truy vấn với các cửa sổ tham chiếu; phần gợi ý từ audio so sự phù hợp với các prompt mô tả. Hiệu chỉnh threshold thay đổi quyết định chấp nhận, còn fine-tune thay đổi trọng số mô hình. Báo cáo không xem hai thao tác này là một.')
p('Việc lưu revision và SHA-256 checkpoint giúp xác định đúng trọng số dùng khi đánh giá. Khi chuyển CPU sang GPU hoặc thay cách tạo đặc trưng, vẫn cần kiểm tra mức chênh lệch đầu ra và thời gian nạp. Số đo sau khi mô hình đã sẵn sàng không thay thế độ trễ lần gọi đầu của ứng dụng.')
h('1.11 Gợi ý nội dung bằng TF IDF')
p('Gợi ý nội dung sử dụng thuộc tính của bài như nghệ sĩ, album và thẻ mô tả. Mỗi trường được biến thành token có tiền tố để tránh nhập nhằng. Một token phổ biến ở rất nhiều bài thường có khả năng phân biệt thấp hơn token hiếm; IDF làm giảm đóng góp tương đối của những token phổ biến [6].')
fig('metadata_pipeline','Quy trình gợi ý từ metadata','Tác giả vẽ theo content_recommendation.py và collaborative.py [13].')
fig('eq_content','TF IDF nhị phân và độ tương đồng cosine','Tác giả biên soạn theo [6] và biểu thức đang cài đặt trong source [13].',True)
p('Trong đồ án, TF là nhị phân vì token được lưu dưới dạng tập hợp. IDF dùng công thức làm trơn và vector được chuẩn hóa L2. Hồ sơ hạt giống gồm những bài đã có tín hiệu tích cực cùng trọng số; điểm ứng viên tổng hợp mức gần với các hạt giống. Cách này giúp bài mới có metadata tham gia xếp hạng mà chưa cần có nhiều lượt nghe.')
p('Phương pháp phụ thuộc chất lượng metadata. Trường nghệ sĩ thiếu hoặc thể loại không được chuẩn hóa có thể tạo vector quá nghèo nàn. Việc chỉ trả bài cùng nghệ sĩ cũng có thể làm giảm độ đa dạng. Do đó cần đánh giá cả độ đúng theo nhãn giữ lại và độ phủ catalog, đồng thời kiểm soát lặp bài và lặp nghệ sĩ trong lớp phục vụ.')
h('1.12 Biểu diễn sở thích bằng phân rã ma trận SVD')
p('Ma trận tương tác mô tả số lần một người nghe một bài. Dữ liệu thường thưa vì mỗi người chỉ tiếp cận một phần catalog. SVD hạng thấp tạo các thành phần tiềm ẩn để xấp xỉ cấu trúc của ma trận, từ đó biểu diễn bài trong một không gian có số chiều nhỏ hơn số người hoặc số bài ban đầu [7].')
fig('svd_pipeline','Quy trình học và sử dụng vector tiềm ẩn','Tác giả vẽ từ fit_learned_models và RecommendationModels trong source [13].')
fig('eq_svd','Các bước tạo vector bài và vector gu từ SVD','Tác giả biên soạn theo nguyên lý [7] và triển khai NumPy trong train_recommender.py [13].',True)
p('Số lượt nghe được nén bằng log(1+n) để giảm tác động quá lớn của nghe lặp. Sau chuẩn hóa theo từng người, phép chiếu ngẫu nhiên hỗ trợ tạo không gian trung gian trước khi phân rã. Trong triển khai hiện có, vector bài được lấy từ các thành phần phải và căn giá trị kỳ dị rồi chuẩn hóa; vector gu là tổng có trọng số của các bài hạt giống.')
p('Tên AI trên giao diện cần được giải thích bằng phương pháp thực tế. Trong đồ án, ai_based tương ứng SVD, không phải một mạng nơ-ron gợi ý được huấn luyện từ đầu. Một mô hình phức tạp hơn về biểu diễn vẫn có thể có độ đúng thấp hơn baseline nếu dữ liệu, tham số hoặc nhãn đánh giá chưa phù hợp. Kết luận phải dựa vào kết quả cùng giao thức.')
h('1.13 Hybrid và bài toán khởi đầu lạnh')
p('Hybrid kết hợp nhiều nguồn bằng chứng để hạn chế điểm yếu của từng nguồn. Trong đồ án, nhánh kết hợp dùng điểm tương đồng nội dung và điểm hành vi cộng đồng. Hai nguồn có miền giá trị khác nhau nên được chuẩn hóa trước khi cộng có trọng số. Việc chọn hệ số cần dựa trên validation thay vì nhìn kết quả test rồi điều chỉnh.')
fig('hybrid_pipeline','Các nguồn điểm và bước kết hợp Hybrid','Tác giả vẽ theo score_method và rank_collaborative trong collaborative.py [13].')
fig('eq_hybrid','Công thức kết hợp điểm đã chuẩn hóa','Tác giả biểu diễn từ hàm score_method; hệ số theo artifact của phiên đánh giá gợi ý [13].',True)
p('Khởi đầu lạnh xảy ra khi người dùng chưa có lịch sử hoặc bài mới chưa có tương tác. Sở thích khai báo, metadata và độ phổ biến trong dữ liệu có thể cung cấp phương án dự phòng. Kết quả trả về phải chỉ ra phương pháp thực tế sau fallback, vì một danh sách phổ biến không chứng minh đã học được sở thích của người đang sử dụng.')
p('Sau tính điểm, ứng dụng có thể loại bài đã biết, bài bị ẩn và nghệ sĩ bị chặn, đồng thời điều chỉnh mức đa dạng. Những quy tắc này làm cho thứ tự trên web khác với thứ tự của thuật toán thuần. Vì vậy một bảng đánh giá offline cần được chú thích phạm vi trước bộ lọc hay sau bộ lọc, tránh so các số đo không cùng đối tượng.')
h('1.14 Gợi ý từ nhãn mô tả âm thanh')
p('Một nhánh gợi ý khác khai thác trực tiếp tín hiệu audio. Với CLAP, các prompt mô tả thể loại, tâm trạng hoặc âm thanh có thể được đưa qua text encoder rồi so với vector audio. Tập điểm theo nhãn tạo một cách mô tả có thể diễn giải bằng ngôn ngữ, thuận tiện khi trình bày vì sao hai bài được xem là gần nhau.')
fig('tag_pipeline','Quy trình tạo nhãn audio và gợi ý có giải thích','Tác giả vẽ theo build_audio_content_tags.py và audio_content_recommendation.py [13].')
p('Mức phù hợp với một prompt là suy luận của mô hình, không phải nhãn chân lý do người nghe xác nhận. Các prompt có thể có mức điểm nền khác nhau, vì vậy source chuẩn hóa theo catalog rồi tính trọng số trong từng nhóm. Cách diễn giải cần nêu rõ nhãn suy luận và chỉ dùng tiêu chí đánh giá tương ứng với dữ liệu đang có.')
p('Nguồn thể loại của dataset có thể được dùng để đo mức nhất quán của các bài được gợi ý. Tuy nhiên cùng nhãn nguồn không đồng nghĩa cùng tâm trạng, độ mới hoặc mức hài lòng. Một kết quả nhận diện bản ghi tốt và một kết quả gợi ý tốt cũng không dùng chung nhãn đúng sai, vì hai nhiệm vụ có mục tiêu khác nhau.')
h('1.15 Giao thức đánh giá mô hình')
p('Đánh giá cần xác định đối tượng, đơn vị đếm và nhãn. Với nhận diện, có thể đếm truy vấn tìm đúng bài trong kho, truy vấn ngoài kho bị chấp nhận và thời gian xử lý. Với gợi ý, nhãn có thể là bài người dùng nghe trong phần dữ liệu giữ lại hoặc bài cùng thể loại nguồn. Thay đổi cách định nghĩa phù hợp sẽ làm thay đổi ý nghĩa của chỉ số.')
fig('eq_metrics','Các chỉ số xếp hạng và tỷ lệ chấp nhận nhầm','Tác giả biên soạn theo công cụ đánh giá gợi ý và nhận diện trong source [13].',True)
p('Precision@K đo phần phù hợp trong danh sách K bài; Recall@K đo phần mục tiêu được tìm lại; nDCG quan tâm cả vị trí xuất hiện của bài phù hợp. Độ phủ catalog đo phạm vi bài có thể được đề xuất trên tập người đang chấm. Các chỉ số cần được tính trên cùng tập ứng viên và cùng cách loại bài đã nghe mới có thể so sánh trực tiếp.')
fig('temporal_split','Vai trò của train validation và test theo thời gian','Tác giả vẽ theo temporal_split, tune_hybrid và evaluate trong train_recommender.py [13].')
p('Calibration dùng chọn ngưỡng của nhận diện; validation dùng chọn tham số hoặc hệ số kết hợp; test dùng báo cáo kết quả sau khi lựa chọn đã được khóa. Nhiều đoạn cắt của một bài không phải nhiều bài độc lập. Khi báo số lượng test cần tách số bài, số truy vấn, số vị trí và số điều kiện biến đổi để người đọc đánh giá mức độ đa dạng của phép đo.')
p('Độ trễ p50 mô tả thời gian điển hình và p95 thể hiện phần chậm hơn của phân bố. Một phép đo chỉ chạy thuật toán sau khi nạp index khác với thời gian toàn bộ API hoặc thời gian từ thao tác người dùng đến kết quả. Các thành phần giải mã, xác thực, truyền mạng và khởi động lạnh cần được ghi rõ trong phạm vi đo.')
h('1.16 Các dịch vụ âm nhạc tích hợp')
p('Spotify cung cấp metadata và cơ chế phát qua API, OAuth cùng Web Playback SDK [12]. Luồng PKCE dùng bộ kiểm chứng để bảo vệ trao đổi mã cấp quyền; quyền nghe thuộc về tài khoản người dùng đang kết nối [19]. Tìm kiếm metadata phía máy chủ và cấp quyền phát phía trình duyệt là hai luồng khác nhau, không thể thay thế cho nhau.')
p('AudD nhận audio và trả thông tin nhận diện khi dịch vụ tìm được nội dung [8]. AcoustID dùng fingerprint và thời lượng để tra cứu; trong đồ án fingerprint được tạo bằng Chromaprint trước khi gọi dịch vụ [9]. Kho tham chiếu và thuật toán của nhà cung cấp không thuộc quyền kiểm soát của ứng dụng. Không gán một thuật toán tự cài cho dịch vụ nếu tài liệu không công bố bằng chứng.')
p('Lỗi cấu hình, mất mạng và hết hạn mức cần được đếm riêng với trường hợp không tìm thấy bài. Số liệu dịch vụ ngoài thường bao gồm thời gian mạng, nên không so trực tiếp với thời gian tính toán cục bộ nếu chưa chuẩn hóa phạm vi. Khi tích hợp, các khóa bí mật được quản lý qua cấu hình máy chủ và không đưa vào ảnh chụp báo cáo.')
h('1.17 Kết luận chương 1')
table('Liên hệ giữa lý thuyết và các nhiệm vụ của đồ án',['Nền tảng','Vai trò','Nội dung đánh giá'],[('Ứng dụng web và API','Kết nối thao tác với dữ liệu và mô hình','Luồng chức năng và trạng thái lỗi'),('STFT và Landmark','Tìm cùng bản ghi bằng đặc trưng phổ','Recall trong kho và FAR'),('MFCC và DTW','So khớp chuỗi đặc trưng âm sắc','Độ đúng và chi phí quét tham chiếu'),('CLAP','Vector audio và mô tả nội dung','Nhận diện hoặc nhất quán thể loại'),('TF IDF và SVD','Biểu diễn nội dung và sở thích','Precision Recall nDCG và coverage'),('Hybrid','Kết hợp nhiều nguồn điểm','Chất lượng trên cùng phép chia dữ liệu')],[4,6,6])
p('Các cơ sở lý thuyết trên định hướng việc chọn dữ liệu, mô hình và phép đo. Chương 2 trình bày triển khai và thực nghiệm.')

# Reuse the existing model, architecture and implementation chapters, revising scope.
copy_chunk('CHƯƠNG 2 MÔ HÌNH VÀ ĐÁNH GIÁ MÔ HÌNH')
copy_chunk('CHƯƠNG 3 KIẾN TRÚC VÀ THIẾT KẾ HỆ THỐNG')
copy_chunk('CHƯƠNG 4 TRIỂN KHAI VÀ KẾT QUẢ THỰC HIỆN')
copy_chunk('KẾT LUẬN')
copy_chunk('TÀI LIỆU THAM KHẢO')
copy_chunk('PHỤ LỤC A ĐỐI CHIẾU SOURCE VÀ DỮ LIỆU')

# Revise report-only scope and references to the removed standalone method.
replace_exact={
'CHƯƠNG 2 MÔ HÌNH VÀ ĐÁNH GIÁ MÔ HÌNH':'CHƯƠNG 2 DỮ LIỆU MÔ HÌNH VÀ ĐÁNH GIÁ',
'2.10 Bốn phương pháp gợi ý chính và các baseline':'2.10 Các phương pháp gợi ý trong phạm vi báo cáo',
'2.10.3 AI based dùng randomized truncated SVD':'2.10.2 Gợi ý bằng randomized truncated SVD',
'2.10.4 Hybrid và các thuật toán đối chứng':'2.10.3 Hybrid và phương án đối chứng',
}
revisions={
'Catalog bài được chọn từ phần train':'Catalog bài được chọn từ phần train với tối thiểu ba người nghe; mẫu người dùng được lấy theo hash xác định. Test chỉ giữ người có lịch sử train và bài mục tiêu chưa nghe trong train. Validation nằm trước test và được dùng để chọn hệ số Hybrid. Những số liệu trong chương này thuộc một phiên dữ liệu và một giao thức đánh giá thống nhất.',
'Hybrid mới dùng User-KNN':'Hybrid kết hợp điểm hành vi cộng đồng với điểm nội dung sau chuẩn hóa. Hệ số dành cho nguồn hành vi bằng 0,7 được chọn trên user_hybrid_validation. Nếu một nguồn không tạo được điểm, source dùng nguồn còn lại và trả nhãn phương pháp thực tế. Popularity là đối chứng dựa trên độ phổ biến của mẫu ListenBrainz, không phải bảng xếp hạng Spotify.',
'Nguồn: khối evaluation của data/recommendation-four-methods':'Nguồn: khối evaluation của data/recommendation-four-methods/evaluation.json, thời điểm huấn luyện 27/11/2026 17:58:58 UTC. Bảng tập trung vào TF-IDF, Hybrid, SVD và đối chứng độ phổ biến. Trong phạm vi các hàng được trình bày, Hybrid có Recall@10 và nDCG@10 cao nhất, còn SVD có coverage cao nhất. Việc lược bớt một phương pháp không làm thay đổi các số đo của những hàng còn lại.',
'So với User-KNN':'Chênh lệch giữa các phương pháp hiện chưa có khoảng tin cậy hoặc kiểm định ý nghĩa thống kê. Kết luận vì vậy chỉ giới hạn trên mẫu đã đo. Dữ liệu ListenBrainz chưa được chứng minh đại diện cho thói quen nghe của người dùng Việt Nam và còn thiếu tương tác cho các bài ngoài tập học.',
'Gợi ý ListenBrainz mới cho thấy':'Kết quả ListenBrainz cho thấy Hybrid tốt hơn nhánh nội dung và SVD trên các chỉ số xếp hạng đang trình bày, trong khi SVD có độ phủ cao hơn. Nhánh audio content đề xuất các bài cùng thể loại nguồn nhiều hơn chọn ngẫu nhiên. Chưa có đánh giá người dùng hoặc kiểm định để khẳng định phương pháp nào luôn phù hợp nhất trong trải nghiệm thực tế.',
'Về gợi ý, cần đo sau':'Về gợi ý, cần đo sau các bộ lọc ứng dụng, đối chiếu với người dùng Việt, cải thiện bài mới thiếu tương tác và kiểm tra sự đa dạng. Hướng tiếp theo là lựa chọn siêu tham số theo validation, phân tích lỗi của vector tiềm ẩn và đánh giá nhãn prompt bằng người nghe thay vì kết luận hiệu quả chỉ dựa trên tên AI.',
'Đề tài đã xây dựng hệ thống web tích hợp':'Đề tài đã xây dựng hệ thống web tích hợp nhận diện, khám phá âm nhạc và quản lý thư viện cá nhân. Kho 800 mục toàn thời lượng và bộ ListenBrainz độc lập giúp tổ chức các phép đo có thể đối chiếu. Phạm vi thuật toán trình bày gồm Landmark, MFCC–DTW, CLAP, TF-IDF, SVD, Hybrid và gợi ý từ nhãn audio.',
'Trong phạm vi phép đo mới, Landmark':'Trong phạm vi phép đo hiện có, Landmark là lựa chọn nhận diện tốt nhất về recall, nhưng vẫn có lỗi ngoài kho và cần đánh giá thực địa. Hybrid đạt chất lượng xếp hạng tốt trong những phương pháp được trình bày, còn CLAP và SVD cần được diễn giải đúng theo nhiệm vụ và nhãn. Hướng tiếp theo là nâng chất lượng dữ liệu, mở rộng phép đo độc lập và hoàn thiện trải nghiệm trên môi trường sử dụng thật.',
}
remove_user_section=False
for el in list(body):
    if el.tag==qn('w:p'):
        t=txt(el)
        if t=='2.10.2 User based KNN':remove_user_section=True;body.remove(el);continue
        if remove_user_section:
            if t.startswith('2.10.3 '):remove_user_section=False
            else:body.remove(el);continue
        if t.startswith('GHI CHÚ BỔ SUNG HÌNH:'):
            if any(x in t for x in ['Hình 2.1','Hình 2.2','Hình 2.5','Hình 2.6','Hình 2.7','Hình 2.9']):body.remove(el);continue
            replace_text_node(el,'GHI CHÚ BỔ SUNG ẢNH GIAO DIỆN: '+re.sub(r'Hình \d+\.\d+\s*','',t.split(':',1)[-1]).strip())
            continue
        if t in replace_exact:replace_text_node(el,replace_exact[t]);continue
        for start,new in revisions.items():
            if t.startswith(start):replace_text_node(el,new);break
    elif el.tag==qn('w:tbl'):
        ta=Table(el,doc._body)
        for row in list(ta.rows)[1:]:
            if any('KNN' in c.text or 'Item-KNN' in c.text or 'User-KNN' in c.text for c in row.cells):
                if row.cells[0].text=='Gợi ý chính':
                    row.cells[1].text='TF-IDF, Hybrid và SVD';row.cells[2].text='Các phương pháp gợi ý được trình bày trong báo cáo'
                elif row.cells[0].text=='Gợi ý đối chứng':
                    row.cells[1].text='Popularity';row.cells[2].text='Độ phổ biến trong dữ liệu ListenBrainz'
                elif 'SVD suy luận' in row.cells[0].text:row.cells[0].text='SVD suy luận'
                else:el.remove(row._tr)

for para in doc.paragraphs:
    if any(x in para.text for x in ['bốn phương pháp','bốn lựa chọn','sáu phương pháp','User-KNN','Item-KNN']):
        s=para.text.replace('bốn phương pháp','các phương pháp').replace('bốn lựa chọn','các lựa chọn').replace('sáu phương pháp','các phương pháp').replace('User-KNN','tín hiệu hành vi').replace('Item-KNN','phương pháp đối chứng')
        para.text=s
for ta in doc.tables:
    for row in ta.rows:
        for cell in row.cells:
            for a in cell.paragraphs:
                if 'bốn phương pháp' in a.text:a.text=a.text.replace('bốn phương pháp','các phương pháp')

# Insert new visual evidence at relevant locations, not as ornamental blank pages.
def after_paragraph(prefix,callback):
    target=next((a for a in doc.paragraphs if a.text.startswith(prefix)),None)
    if target is None:raise ValueError(prefix)
    before=set(body)
    callback()
    fresh=[el for el in list(body) if el not in before and el.tag!=qn('w:sectPr')]
    position=body.index(target._p)+1
    for el in fresh:body.remove(el)
    for el in fresh:body.insert(position,el);position+=1

after_paragraph('2.2 Dataset nhận diện',lambda:(p('Dataset 800 mục được mô tả trong chương này chính là kho audio đang có trong source, được ghi bởi full/catalog.json. Nó được dùng cho nhận diện nội bộ và nhánh gợi ý từ nội dung âm thanh. Dataset ListenBrainz phục vụ học sở thích từ lượt nghe được mô tả ở mục riêng; hai bộ không được gộp thành một dataset huấn luyện duy nhất.'),fig('dataset_roles','Phân biệt hai nguồn dữ liệu chính của đồ án','Tác giả vẽ theo manifest kho audio và artifact gợi ý ListenBrainz [13].')))
after_paragraph('Bảng 2.2',lambda:None) if False else None
after_paragraph('Nhãn thể loại chủ yếu',lambda:(fig('genre_counts','Phân bố thể loại nguồn của 800 mục âm thanh','Tác giả tổng hợp trường genre trong backend/data/vietnamese-modern-800/full/catalog.json.'),fig('source_counts','Số mục theo nhóm tài khoản phân phối dataset','Tác giả tổng hợp trường slug trong full/catalog.json; tên nguồn không thay cho xác nhận quyền của từng bản ghi.'),fig('duration_counts','Phân bố thời lượng toàn bản ghi của dataset','Tác giả tính duration_seconds trong full/catalog.json và chuyển sang phút.')))
after_paragraph('2.3 Tiền xử lý',lambda:fig('data_version','Các thành phần cần đi cùng một phiên kho tham chiếu','Tác giả vẽ theo manifest, chỉ mục NPZ và các báo cáo threshold của source [13].'))
after_paragraph('Nguồn số liệu: full/classic-evaluation',lambda:(fig('recognition_rates','Recall trong kho và tỷ lệ nhận nhầm ngoài kho','Tác giả vẽ từ full/classic-evaluation.json và full/clap-evaluation.json; 120 truy vấn trong kho và 24 ngoài kho.'),fig('recognition_latency','Độ trễ p50 và p95 của ba phương pháp nhận diện','Tác giả vẽ từ cùng hai artifact nhận diện; thời gian thuật toán offline không phải thời gian toàn bộ giao diện.')))
after_paragraph('Phân tích điều kiện cho thấy',lambda:fig('recognition_conditions','Ảnh hưởng của điều kiện âm thanh tới recall','Tác giả vẽ từ khối conditions của hai artifact nhận diện full; mỗi điều kiện có 30 truy vấn trong kho.'))
after_paragraph('2.9 Dataset gợi ý',lambda:fig('listenbrainz_pipeline','Pipeline chuẩn bị dữ liệu tương tác ListenBrainz','Tác giả vẽ theo read_dump, temporal_split và evaluate trong train_recommender.py [13].'))
after_paragraph('Chênh lệch giữa các phương pháp',lambda:(fig('recommendation_scores','Recall và nDCG của các phương pháp được trình bày','Tác giả vẽ từ khối evaluation của data/recommendation-four-methods/evaluation.json; cùng 1.154 người được chấm.'),fig('recommendation_coverage','Độ phủ catalog của các phương pháp gợi ý','Tác giả vẽ từ catalog_coverage của cùng artifact gợi ý; giá trị trên catalog 2.000 bài.')))
after_paragraph('Nguồn: full/audio-content-evaluation',lambda:fig('audio_content_score','So sánh nhất quán thể loại với lựa chọn ngẫu nhiên','Tác giả vẽ từ full/audio-content-evaluation.json; chỉ phản ánh tiêu chí cùng source genre, không phải hài lòng người dùng.'))
after_paragraph('4.1 Tổ chức mã nguồn',lambda:fig('app_features','Các nhóm chức năng của sản phẩm','Tác giả tổng hợp frontend/src/app và backend/app/routers [13].'))
after_paragraph('4.3 Quy trình chuẩn bị',lambda:fig('offline_serving','Tách chuẩn bị mô hình offline và phục vụ online','Tác giả vẽ theo backend/tools, các service nạp artifact và API của dự án [13].'))
after_paragraph('4.5 Kiểm thử chức năng',lambda:fig('test_plan','Quy trình ghi nhận và tổng hợp kết quả kiểm thử','Tác giả biên soạn dựa trên các công cụ evaluate và yêu cầu tái lập của dự án [13].'))

# Add chapter summaries in the same structural role as the reference.
after_paragraph('2.13 Giới hạn và kế hoạch',lambda:None)
for nexttitle,title,text in [
('CHƯƠNG 3','2.14 Kết luận chương 2','Hai dataset có nhiệm vụ riêng. Kết quả hiện có ưu tiên Landmark cho nhận diện và Hybrid trong các phương pháp gợi ý được trình bày. Các kết luận chỉ áp dụng cho dữ liệu và điều kiện đã đo.'),
('CHƯƠNG 4','3.13 Kết luận chương 3','Thiết kế hệ thống liên kết các use case với thành phần, dữ liệu và những thông điệp cụ thể trong sơ đồ tuần tự. Việc phân biệt API bảo vệ, luồng phát Spotify và luồng audio nội bộ giúp xác định đúng trách nhiệm và quyền truy cập. Thiết kế này là cơ sở cho cách triển khai, kiểm thử và ghi hình sản phẩm ở chương tiếp theo.'),
('KẾT LUẬN','4.8 Kết luận chương 4','Sản phẩm đã có các nhóm chức năng và bộ thực nghiệm có thể truy vết trong source. Những ảnh cần bổ sung, kiểm thử trực tuyến và hạn chế dữ liệu được ghi rõ thay vì xem là phần đã nghiệm thu. Công việc tiếp theo tập trung chốt bản chạy, kiểm tra quyền dữ liệu, đo micro thực và đánh giá chất lượng gợi ý sau bộ lọc ứng dụng.')]:
    target=next(a for a in doc.paragraphs if a.text.startswith(nexttitle) and a.style.name=='Heading 1')
    a=h(title);b=p(text);body.remove(a._p);body.remove(b._p);idx=body.index(target._p);body.insert(idx,a._p);body.insert(idx+1,b._p)

# Extra primary references for the expanded theoretical technology sections.
refend=next(a for a in doc.paragraphs if a.text.startswith('Các nguồn lý thuyết'))
extra=[
'[14] React. Describing the UI. https://react.dev/learn/describing-the-ui',
'[15] Next.js. App Router Documentation. https://nextjs.org/docs/app',
'[16] FastAPI. Features. https://fastapi.tiangolo.com/features/',
'[17] Supabase. Auth Overview. https://supabase.com/docs/guides/auth',
'[18] SciPy. Short Time Fourier Transform. https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.stft.html',
'[19] Spotify for Developers. Authorization Code with PKCE Flow. https://developer.spotify.com/documentation/web-api/tutorials/code-pkce-flow']
for text in extra:
    a=p(text,indent=False);body.remove(a._p);refend._p.addprevious(a._p)

h('PHỤ LỤC B CÁC ẢNH GIAO DIỆN CẦN BỔ SUNG',1)
p('Các công thức, sơ đồ và biểu đồ định lượng trong bản này đã được chèn. Danh sách dưới đây dành cho ảnh chụp sản phẩm và bằng chứng chạy thật; không chèn ảnh mô phỏng như ảnh nghiệm thu. Khi bổ sung, ghi ngày, nguồn và trạng thái chức năng, đồng thời che thông tin cá nhân và khóa dịch vụ.')
table('Các ảnh chụp cần hoàn thiện trước khi nộp',['Nội dung','Điều cần thể hiện','Vị trí đề nghị'],[('Trang chủ và tìm kiếm','Danh sách bài từ request thật','Chương 4 phần chức năng'),('Đăng nhập và tài khoản','Thành công hoặc thông báo xác thực','Chương 4 phần tài khoản'),('Player Spotify','Bài đang phát và trạng thái thiết bị','Chương 4 phần nghe nhạc'),('Nhận diện trong kho','Tệp hoặc đoạn thu và danh tính đúng','Chương 4 phần nhận diện'),('Bài ngoài kho','Not found hoặc lỗi nhận nhầm được ghi lại','Chương 4 phần kiểm chứng'),('So sánh ba phương pháp','Cùng đầu vào với thời gian từng nhánh','Chương 4 phần nhận diện'),('Gợi ý và phản hồi','Danh sách trước sau một thao tác thích','Chương 4 phần khám phá'),('Kho audio nội bộ','Nhãn giải thích và các bài tương tự','Chương 4 phần khám phá'),('Playlist và yêu thích','Thao tác thêm bỏ hoặc tạo playlist','Chương 4 phần thư viện'),('Kiểm thử và build','Lệnh kết quả ngày chạy và phiên bản','Chương 4 phần nghiệm thu')],[4,7,5])

# Apply paragraph rhythm and remove stretch-producing formatting throughout new content.
for jc in body.xpath('.//w:jc'):
    if jc.get(qn('w:val'))=='start':jc.set(qn('w:val'),'left')
    elif jc.get(qn('w:val'))=='end':jc.set(qn('w:val'),'right')
for spacing in list(body.xpath('.//w:spacing'))+list(doc.styles.element.xpath('.//w:spacing')):
    for key in ['beforeAutospacing','afterAutospacing']:
        if qn('w:'+key) in spacing.attrib:del spacing.attrib[qn('w:'+key)]
cover_nodes=set([e for e in list(body)[:len([x for x in list(body) if x.tag==qn('w:p') and x in []])]]) if False else set()
for i,a in enumerate(doc.paragraphs):
    if i<26:continue # The two edited cover patterns have their own layout.
    if a.style.name.startswith('Heading') or a.style.name=='TOC Heading':
        a.paragraph_format.first_line_indent=Cm(0)
        a.paragraph_format.keep_with_next=True
        if a.style.name=='Heading 1':a.alignment=WD_ALIGN_PARAGRAPH.CENTER
    elif a._p.xpath('.//w:drawing'):
        a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.paragraph_format.first_line_indent=Cm(0);a.paragraph_format.line_spacing=1
    elif a.style.name=='Caption' or re.match(r'^(Hình|Bảng)\s+X\b',a.text):
        a.style=doc.styles['Caption'];a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.paragraph_format.first_line_indent=Cm(0)
        a.paragraph_format.line_spacing=1.15
    elif a.text.startswith('Nguồn:'):
        a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.paragraph_format.first_line_indent=Cm(0);a.paragraph_format.line_spacing=1.1
    elif a.text and not a.text.startswith('[['):
        if a.alignment!=WD_ALIGN_PARAGRAPH.RIGHT:a.alignment=WD_ALIGN_PARAGRAPH.LEFT
        a.paragraph_format.first_line_indent=Cm(0 if a.text.startswith('[') or a.text.startswith('http') else 1)
        a.paragraph_format.line_spacing=1.5;a.paragraph_format.space_after=Pt(3);a.paragraph_format.space_before=Pt(0)
    ppr=a._p.get_or_add_pPr()
    for el in list(ppr.findall(qn('w:jc'))):
        if el.get(qn('w:val')) in ['distribute','thaiDistribute']:el.set(qn('w:val'),'left')
    for br in list(a._p.xpath('.//w:br')):
        if br.get(qn('w:type')) not in ['page','column']:br.getparent().remove(br)
    for run in a.runs:
        if not run.text:continue
        run.font.name='Times New Roman'
        if not(a.style.name=='Caption' or a.text.startswith('Nguồn:')):run.font.size=Pt(15 if a.style.name=='Heading 1' else 13)
        rpr=run._r.get_or_add_rPr()
        for tag in ['spacing','w','fitText']:
            for n in list(rpr.findall(qn('w:'+tag))):rpr.remove(n)
        rf=rpr.find(qn('w:rFonts'))
        if rf is not None:
            for key in list(rf.attrib):
                if 'Theme' in key:del rf.attrib[key]
for ta in doc.tables:
    for row in ta.rows:
        for cell in row.cells:
            for a in cell.paragraphs:
                a.alignment=WD_ALIGN_PARAGRAPH.LEFT;a.paragraph_format.first_line_indent=Cm(0)
                a.paragraph_format.line_spacing=1.15;a.paragraph_format.space_after=Pt(4)
                for r in a.runs:r.font.name='Times New Roman';r.font.size=Pt(11)

# Number captions in their final order and create bookmarks for native page references.
records=[];chapter='0';counts={};bid=1000
def bookmark(a,name):
    global bid
    begin=OxmlElement('w:bookmarkStart');begin.set(qn('w:id'),str(bid));begin.set(qn('w:name'),name)
    end=OxmlElement('w:bookmarkEnd');end.set(qn('w:id'),str(bid));bid+=1
    a._p.insert(0,begin);a._p.append(end)
for a in doc.paragraphs:
    if a.style.name=='Heading 1':
        match=re.match(r'CHƯƠNG (\d)',a.text)
        if match:chapter=match.group(1)
        elif a.text.startswith('PHỤ LỤC '):chapter=a.text.split()[2]
    cap=re.match(r'^(Hình|Bảng)\s+(?:X|\d+\.\d+|[AB]\.\d+)\s*(.*)',a.text)
    if cap and a.style.name=='Caption':
        kind,title=cap.groups();key=(kind,chapter);counts[key]=counts.get(key,0)+1
        a.text=f'{kind} {chapter}.{counts[key]} {title.strip()}'
        a.style=doc.styles['Caption'];a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.paragraph_format.first_line_indent=Cm(0)
        a.paragraph_format.keep_with_next=kind=='Bảng'
        name='mdvn_'+('fig' if kind=='Hình' else 'table')+'_'+chapter+'_'+str(counts[key]);bookmark(a,name)
        records.append({'kind':kind,'name':name,'text':a.text,'level':0})
    elif a.style.name in ['Heading 1','Heading 2'] and a.text.strip():
        if a.text in ['MỤC LỤC','DANH SÁCH HÌNH ẢNH','DANH SÁCH BẢNG']:continue
        name='mdvn_heading_'+str(bid);bookmark(a,name)
        records.append({'kind':'heading','name':name,'text':a.text,'level':1 if a.style.name=='Heading 1' else 2})

def entry(record):
    a=doc.add_paragraph(style='Report Index');a.paragraph_format.left_indent=Cm(.6 if record['level']==2 else 0)
    tabs=a.paragraph_format.tab_stops
    from docx.enum.text import WD_TAB_ALIGNMENT,WD_TAB_LEADER
    tabs.add_tab_stop(Cm(15.8-(.6 if record['level']==2 else 0)),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
    link=OxmlElement('w:hyperlink');link.set(qn('w:anchor'),record['name'])
    r=OxmlElement('w:r');tt=OxmlElement('w:t');tt.text=record['text'];r.append(tt);link.append(r);a._p.append(link)
    a.add_run('\t')
    numeral=' \\* roman ' if record['text'] in ['TÓM TẮT','LỜI NÓI ĐẦU VÀ CẢM ƠN','CAM ĐOAN','DANH MỤC CHỮ VIẾT TẮT'] else ''
    f=OxmlElement('w:fldSimple');f.set(qn('w:instr'),' PAGEREF '+record['name']+' \\h '+numeral)
    rr=OxmlElement('w:r');t=OxmlElement('w:t');t.text='99';rr.append(t);f.append(rr);a._p.append(f)
    return a
for name,kind in [('CONTENTS','heading'),('FIGURES','Hình'),('TABLES','Bảng')]:
    target=next(a for a in doc.paragraphs if a.text=='[[INDEX_'+name+']]')
    subset=[r for r in records if r['kind']==kind]
    for r in subset:
        a=entry(r);body.remove(a._p);target._p.addprevious(a._p)
    body.remove(target._p)

# Remove example project metadata and resources outside the preserved template slots.
used={v for el in doc._element.iter() for k,v in el.attrib.items() if k in [qn('r:id'),qn('r:embed'),qn('r:link')]}
for rid,rel in list(doc.part.rels.items()):
    if rel.reltype.endswith(('/image','/hyperlink')) and rid not in used:del doc.part.rels[rid]
    elif rel.reltype.endswith('/footnotes') and not doc._element.xpath('.//w:footnoteReference'):del doc.part.rels[rid]
    elif rel.reltype.endswith('/endnotes') and not doc._element.xpath('.//w:endnoteReference'):del doc.part.rels[rid]
    elif rel.reltype.endswith('/comments') and not doc._element.xpath('.//w:commentReference'):del doc.part.rels[rid]
for i,node in enumerate(doc._element.xpath('.//wp:docPr'),1):node.set('id',str(i))
doc.core_properties.author='';doc.core_properties.last_modified_by='';doc.core_properties.title='Music Discovery Vietnam'
doc.core_properties.subject='Báo cáo đồ án tốt nghiệp';doc.core_properties.comments=''
settings=doc.settings.element
for el in list(settings.findall(qn('w:updateFields'))):settings.remove(el)
up=OxmlElement('w:updateFields');up.set(qn('w:val'),'true');settings.append(up)
alltext='\n'.join(a.text for a in doc.paragraphs)+'\n'+'\n'.join(c.text for t in doc.tables for row in t.rows for c in row.cells)
assert 'KNN' not in alltext and 'User-KNN' not in alltext
for forbidden in ['Lê Chí Thanh','2251220025','Phạm Thị Dung','CTJob','22CT1']:
    assert forbidden not in alltext,forbidden
doc.save(FINAL)
(OUT/'index-records.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
print(FINAL)
print('paragraphs',len(doc.paragraphs),'tables',len(doc.tables),'images',len(doc.inline_shapes),'sections',len(doc.sections),'index entries',len(records))
