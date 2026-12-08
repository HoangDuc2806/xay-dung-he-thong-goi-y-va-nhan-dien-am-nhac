from pathlib import Path
import json, math, textwrap
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
FIG=OUT/'figures'; FIG.mkdir(exist_ok=True)
def load(s): return json.loads((ROOT/s).read_text(encoding='utf-8'))
evalrec=load('backend/data/recommendation-four-methods/evaluation.json')
classic=load('backend/data/vietnamese-modern-800/full/classic-evaluation.json')
clap=load('backend/data/vietnamese-modern-800/full/clap-evaluation.json')
catalog=load('backend/data/vietnamese-modern-800/full/catalog.json')

FONT='C:/Windows/Fonts/arial.ttf'
def font(n): return ImageFont.truetype(FONT,n)
def canvas(w=1700,h=1050):
    im=Image.new('RGB',(w,h),'white'); return im,ImageDraw.Draw(im)
def label(d,xy,txt,size=29,fill='#111111',anchor='mm'):
    d.multiline_text(xy,txt,font=font(size),fill=fill,anchor=anchor,align='center',spacing=7)
def box(d,rect,txt,size=29,ellipse=False):
    (d.ellipse if ellipse else d.rounded_rectangle)(rect,fill='#f3f5f7',outline='#253647',width=3,**({} if ellipse else {'radius':14}))
    x1,y1,x2,y2=rect; label(d,((x1+x2)/2,(y1+y2)/2),txt,size)
def arrow(d,a,b,dashed=False):
    if dashed:
        length=math.dist(a,b)
        for i in range(0,int(length),20):
            t=i/length; u=min(i+11,length)/length
            d.line((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u),fill='#40566d',width=3)
    else: d.line((a,b),fill='#40566d',width=3)
    angle=math.atan2(b[1]-a[1],b[0]-a[0]); r=15
    d.polygon([b,(b[0]-r*math.cos(angle-.5),b[1]-r*math.sin(angle-.5)),(b[0]-r*math.cos(angle+.5),b[1]-r*math.sin(angle+.5))],fill='#40566d')
def save(im,name): im.save(FIG/(name+'.png')); return name
def sequence(name,actors,steps):
    h=210+len(steps)*104
    im,d=canvas(1700,h); xs=[100+i*1500/(len(actors)-1) for i in range(len(actors))]
    for x,a in zip(xs,actors):
        box(d,(x-95,24,x+95,118),a,28)
        for y in range(125,h-20,22): d.line((x,y,x,y+11),fill='#9aa4af',width=2)
    for n,(a,b,t,ret) in enumerate(steps):
        y=182+n*104
        if a==b:
            d.line((xs[a],y,xs[a]+68,y,xs[a]+68,y+28,xs[a],y+28),fill='#40566d',width=3)
            label(d,(xs[a]-15 if a==len(actors)-1 else xs[a]+80,y-16),t,28,anchor='rm' if a==len(actors)-1 else 'lm')
        else:
            label(d,((xs[a]+xs[b])/2,y-27),t,30)
            arrow(d,(xs[a],y),(xs[b],y),ret)
    save(im,name)

# UML use case overview with all user-facing functional groups.
im,dr=canvas(1700,1450)
dr.rectangle((330,50,1330,1380),outline='#253647',width=3)
label(dr,(830,86),'Music Discovery Vietnam',35)
def actor(d,x,y,title):
    d.ellipse((x-20,y-70,x+20,y-30),outline='#253647',width=3)
    d.line((x,y-30,x,y+45),fill='#253647',width=3); d.line((x-40,y,x+40,y),fill='#253647',width=3)
    d.line((x,y+45,x-35,y+90),fill='#253647',width=3);d.line((x,y+45,x+35,y+90),fill='#253647',width=3)
    label(d,(x,y+125),title,26)
actor(dr,120,220,'Khách')
actor(dr,120,780,'Người dùng\nđã đăng nhập')
actor(dr,1530,240,'Supabase Auth')
actor(dr,1530,650,'Spotify')
actor(dr,1530,1050,'AudD / AcoustID')
ucs=[('Tài khoản và khôi phục mật khẩu',200),('Tìm kiếm và xem thông tin bài hát',340),('Kết nối Spotify và điều khiển phát',480),('Ghi âm hoặc tải tệp để nhận diện',620),('So sánh ba phương pháp nội bộ',760),('Xem lịch sử nhận diện',900),('Sở thích và gợi ý cùng phản hồi',1040),('Playlist yêu thích và lịch sử nghe',1180),('Khám phá và nghe kho âm thanh nội bộ',1320)]
for t,y in ucs:
    box(dr,(480,y-48,1190,y+48),t,29,True)
    dr.line((160,780,480,y),fill='#8593a2',width=2)
for y in [200,340]:dr.line((160,220,480,y),fill='#8593a2',width=2)
for y in [200]:dr.line((1190,y,1490,240),fill='#8593a2',width=2)
for y in [340,480]:dr.line((1190,y,1490,650),fill='#8593a2',width=2)
dr.line((1190,620,1490,1050),fill='#8593a2',width=2)
save(im,'usecase')

im,dr=canvas(1700,1100)
for rect,t in [((70,70,620,230),'Trình duyệt\nNext.js 14 • React • Audio • Spotify SDK'),((1050,70,1630,230),'Dịch vụ ngoài\nSpotify • AudD • AcoustID • MusicBrainz'),((70,430,620,610),'FastAPI\nAuth • API nghiệp vụ • xử lý âm thanh'),((1050,430,1630,610),'Supabase\nAuth • PostgREST • PostgreSQL và RLS'),((70,840,620,1020),'Artifact cục bộ\nChỉ mục NPZ • mô hình JSON • CLAP'),((1050,840,1630,1020),'Công cụ chạy offline\nChuẩn bị dữ liệu • lập chỉ mục • đánh giá')]:box(dr,rect,t,30)
for a,b,t,xy in [((345,230),(345,430),'HTTPS và Bearer token',(545,330)),((620,150),(1050,150),'OAuth và phát nhạc',(835,110)),((620,520),(1050,520),'token người dùng',(835,480)),((620,450),(1110,230),'tra cứu API',(760,320)),((345,610),(345,840),'nạp chỉ mục',(500,720)),((1050,920),(620,920),'sinh artifact',(835,880))]:arrow(dr,a,b);label(dr,xy,t,25)
arrow(dr,(600,210),(1150,430),True);label(dr,(1250,350),'Auth và truy cập RLS',23)
save(im,'architecture')

sequence('seq_auth',['Người dùng','Next.js','Supabase\nAuth','FastAPI','PostgREST'],[(0,1,'Nhập thông tin tài khoản',False),(1,2,'Đăng nhập hoặc đăng ký',False),(2,1,'Phiên và access token hoặc lỗi',True),(1,3,'Gọi API kèm Bearer token',False),(3,2,'GET /auth/v1/user xác minh token',False),(2,3,'Thông tin người dùng hợp lệ',True),(3,4,'Truy vấn với token người dùng',False),(4,3,'Dữ liệu theo chính sách RLS',True),(3,1,'Kết quả hoặc lỗi 401 / 503',True)])
sequence('seq_spotify',['Người dùng','Next.js','FastAPI','Spotify API','Spotify SDK'],[(0,1,'Tìm tên bài hoặc nghệ sĩ',False),(1,2,'Yêu cầu tìm kiếm',False),(2,3,'Tra cứu metadata',False),(3,2,'Danh sách bài hát',True),(2,1,'Kết quả tìm kiếm',True),(0,1,'Kết nối Spotify và cấp quyền PKCE',False),(1,3,'Đổi authorization code lấy token',False),(1,4,'Khởi tạo player và thiết bị',False),(0,1,'Chọn phát bài hát',False),(1,3,'Chuyển thiết bị và lệnh phát',False),(4,1,'Trạng thái trình phát',True)])
sequence('seq_local',['Người dùng','Next.js','FastAPI','Bộ giải mã','Matcher\nvà chỉ mục'],[(0,1,'Ghi micro hoặc chọn tệp WAV',False),(1,2,'POST local hoặc local/compare + token',False),(2,3,'Kiểm tra tệp và chuẩn hóa PCM',False),(3,2,'WAV mono 11025 Hz hoặc lỗi',True),(2,4,'Chạy phương pháp đã chọn',False),(4,4,'Trích đặc trưng và so khớp',False),(4,2,'Ứng viên và kiểm tra ngưỡng',True),(2,1,'matched / not_found hoặc lỗi 503',True),(1,0,'Tên bài điểm khớp và thời gian',True)])
sequence('seq_cloud',['Người dùng','Next.js','FastAPI','Dịch vụ\nnhận diện','PostgREST'],[(0,1,'Chọn nhận diện dịch vụ',False),(1,2,'POST /api/identify + tệp và token',False),(2,2,'Xác thực kiểm tra và giải mã tệp',False),(2,3,'AudD: gửi audio; AcoustID: fingerprint',False),(3,2,'Metadata / không tìm thấy / lỗi',True),(2,4,'Lưu recognition_history khi xử lý hợp lệ',False),(4,2,'Kết quả lưu hoặc cảnh báo',True),(2,1,'Kết quả và phương pháp thực tế',True),(1,0,'Hiển thị và cho xem lịch sử',True)])
sequence('seq_recommend',['Người dùng','Next.js','FastAPI','Catalog và\nSupabase','Mô hình\ncục bộ'],[(0,1,'Chọn sở thích hoặc thuật toán',False),(1,2,'GET /api/recommendations',False),(2,3,'Đọc sở thích phản hồi và catalog',False),(3,2,'Dữ liệu được phép truy cập',True),(2,4,'Tạo hồ sơ hạt giống và xếp hạng',False),(4,2,'Điểm nội dung / KNN / SVD / Hybrid',True),(2,2,'Lọc bài ẩn đã biết và giới hạn nghệ sĩ',False),(2,1,'Bài gợi ý cùng algorithm thực tế',True),(0,1,'Thích lưu bỏ qua hoặc không thích',False),(1,2,'POST /feedback',False),(2,3,'Lưu tín hiệu cho lần xếp hạng sau',False)])
sequence('seq_library',['Người dùng','Next.js','FastAPI','Supabase\nAuth','PostgREST'],[(0,1,'Tạo playlist hoặc thêm bài yêu thích',False),(1,2,'API playlist / favorites + token',False),(2,3,'Xác minh phiên',False),(3,2,'user_id đã xác thực',True),(2,4,'Đọc ghi với token và chủ sở hữu',False),(4,2,'RLS kiểm soát dòng rồi trả kết quả',True),(2,1,'Playlist hoặc trạng thái thao tác',True),(1,0,'Cập nhật thư viện cá nhân',True)])
sequence('seq_audio',['Người dùng','Next.js','FastAPI','Audio tags\nvà chỉ mục','Tệp WAV'],[(0,1,'Chọn bài trong kho nội bộ',False),(1,2,'GET recommendations/audio-content',False),(2,3,'Tra vector nhãn và lịch sử gần đây',False),(3,2,'Xếp hạng và giải thích nhãn chung',True),(2,1,'Bài gợi ý và URL audio',True),(1,2,'GET audio-content/{id}/audio + token',False),(2,4,'Xác minh id và đọc tệp trong kho',False),(4,2,'Luồng âm thanh',True),(2,1,'Phản hồi âm thanh cho HTML Audio',True)])

im,dr=canvas(1700,1060)
entities=[(70,80,'auth.users\nid'),(70,390,'profiles và preferences\nuser_id'),(70,740,'favorites • listening_history\nrecognition_history • feedback'),(680,80,'playlists\nid • user_id'),(680,390,'playlist_tracks\nplaylist_id • track_id'),(680,740,'playlist_items\nplaylist_id • track_id'),(1230,80,'music_catalog\nid • metadata • source'),(1230,390,'music_fingerprint_points\ntrack_id • hash • offset_ms')]
for x,y,t in entities:box(dr,(x,y,x+390,y+145),t,27)
for a,b,t,xy in [((460,150),(680,150),'1 → N',(565,115)),((260,225),(260,390),'1 → 1',(340,300)),((160,225),(160,740),'1 → N',(80,590)),((875,225),(875,390),'1 → N',(955,300)),((1010,225),(1010,740),'1 → N',(1100,590)),((1425,225),(1425,390),'1 → N',(1500,300)),((460,810),(1230,150),'feedback → catalog',(1170,790))]:arrow(dr,a,b);label(dr,xy,t,25)
label(dr,(850,1000),'Playlist dùng định danh provider; không mặc định FK tới music_catalog',27)
save(im,'data_model')

def equation(name,lines):
    formulas={
      'eq_stft':['X(m,k) = Σₙ x[n+mH] w[n] exp(−j2πkn/N),   n = 0 … N−1','h = H(fₐ, fᵦ, Δt),      δ = t_reference − t_query'],
      'eq_mfcc':['mel(f) = 2595 log₁₀(1 + f/700)','cᵣ = √(2/M) Σᵦ log(Eᵦ) cos[πr(b+1/2)/M],   b = 0 … M−1','d(i,j) = 1 − q̂ᵢᵀ r̂ⱼ'],
      'eq_dtw':['D(i,j) = min { D(i−1,j−1) + d(i,j),','                       D(i−1,j−2) + d(i,j),','                       D(i−2,j−1) + d(i−1,j) + d(i,j) }'],
      'eq_content':['idf(t) = log[(1+N)/(1+df(t))] + 1,      tf(t,i) ∈ {0,1}','vᵢ = (tfᵢ · idf) / ‖tfᵢ · idf‖₂,      sim(i,j) = vᵢᵀvⱼ'],
      'eq_svd':['Aᵤᵢ = log(1+nᵤᵢ),      Âᵤ = Aᵤ / ‖Aᵤ‖₂','Â ≈ Uₖ Σₖ Vₖᵀ,      zᵢ = Vₖ[i,:] √Σₖ','pᵤ = (Σᵢ wᵤᵢ ẑᵢ) / ‖Σᵢ wᵤᵢ ẑᵢ‖₂,      s(u,j) = ẑⱼᵀpᵤ'],
      'eq_hybrid':['s_H(u,i) = α s̄_CF(u,i) + (1−α) s̄_CB(u,i)','s̄(u,i) = s(u,i) / maxⱼ s(u,j),      α = 0.7'],
      'eq_metrics':['P@K = |Rᵤᴷ ∩ Tᵤ| / K,      Recall@K = |Rᵤᴷ ∩ Tᵤ| / |Tᵤ|','DCG@K = Σᵣ relᵣ / log₂(r+1),      nDCG@K = DCG@K / IDCG@K','FAR = N_unknown accepted / N_unknown']}
    lines=formulas[name];im,d=canvas(1700,80+len(lines)*90)
    for n,l in enumerate(lines):d.text((30,35+n*90),l,font=ImageFont.truetype('C:/Windows/Fonts/cambria.ttc',40),fill='black')
    save(im,name)
equation('eq_stft',[r'$X(m,k)=\sum_{n=0}^{N-1}x[n+mH]w[n]e^{-j2\pi kn/N}$',r'$h=H(f_a,f_b,\Delta t),\quad \delta=t_{reference}-t_{query}$'])
equation('eq_mfcc',[r'$mel(f)=2595\log_{10}(1+f/700)$',r'$c_r=\sqrt{2/M}\sum_{b=0}^{M-1}\log(E_b)\cos[\pi r(b+1/2)/M]$',r'$d(i,j)=1-\hat q_i^T\hat r_j$'])
equation('eq_dtw',[r'$D(i,j)=\min\{D(i-1,j-1)+d(i,j),$',r'$\qquad D(i-1,j-2)+d(i,j),$',r'$\qquad D(i-2,j-1)+d(i-1,j)+d(i,j)\}$'])
equation('eq_content',[r'$idf(t)=\log\frac{1+N}{1+df(t)}+1,\quad tf(t,i)\in\{0,1\}$',r'$v_i=\frac{tf_i\cdot idf}{\|tf_i\cdot idf\|_2},\quad sim(i,j)=v_i^Tv_j$'])
equation('eq_svd',[r'$A_{ui}=\log(1+n_{ui}),\quad \hat A_u=A_u/\|A_u\|_2$',r'$\hat A\approx U_k\Sigma_k V_k^T,\quad z_i=V_k[i,:]\Sigma_k^{1/2}$',r'$p_u=\frac{\sum_i w_{ui}\hat z_i}{\|\sum_i w_{ui}\hat z_i\|_2},\quad s(u,j)=\hat z_j^Tp_u$'])
equation('eq_hybrid',[r'$s_H(u,i)=\alpha\bar s_{CF}(u,i)+(1-\alpha)\bar s_{CB}(u,i)$',r'$\bar s(u,i)=s(u,i)/\max_j s(u,j),\quad \alpha=0.7$'])
equation('eq_metrics',[r'$P@K=|R_u^K\cap T_u|/K,\quad Recall@K=|R_u^K\cap T_u|/|T_u|$',r'$DCG@K=\sum_{r=1}^{K}\frac{rel_r}{\log_2(r+1)},\quad nDCG@K=DCG@K/IDCG@K$',r'$FAR=N_{unknown\ accepted}/N_{unknown}$'])

doc=Document()
sec=doc.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.top_margin=Cm(2.1);sec.bottom_margin=Cm(2);sec.left_margin=Cm(2.8);sec.right_margin=Cm(2)
for s in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3','Caption']:
    st=doc.styles[s];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
    st.font.size=Pt(13 if s=='Normal' else 11 if s=='Caption' else 17 if s=='Heading 1' else 14)
    st.paragraph_format.space_after=Pt(6)
doc.styles['Normal'].paragraph_format.line_spacing=1.23
doc.styles['Normal'].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
for s in ['Heading 1','Heading 2','Heading 3']:doc.styles[s].paragraph_format.keep_with_next=True
doc.styles['Heading 1'].paragraph_format.page_break_before=True
for style in doc.styles:
    if style.type==1:
        rpr=style.element.get_or_add_rPr()
        rfonts=rpr.find(qn('w:rFonts'))
        if rfonts is not None:
            for key in list(rfonts.attrib):
                if 'Theme' in key: del rfonts.attrib[key]
            for key in ['ascii','hAnsi','eastAsia','cs']:rfonts.set(qn('w:'+key),'Times New Roman')
        ppr=style.element.get_or_add_pPr()
        for border in list(ppr.findall(qn('w:pBdr'))):ppr.remove(border)
        if style.name=='Title':
            border=OxmlElement('w:pBdr');bottom=OxmlElement('w:bottom');bottom.set(qn('w:val'),'nil');border.append(bottom);ppr.append(border)
foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');foot._p.append(field)
def p(t,style=None):
    para=doc.add_paragraph(t,style)
    if '/' in t or '_' in t or t.startswith('SHA-256') or t.startswith('['):para.alignment=WD_ALIGN_PARAGRAPH.LEFT
    return para
def h(t,l=2):doc.add_heading(t,l)
def note(t):
    a=p('GHI CHÚ BỔ SUNG HÌNH: '+t);a.runs[0].italic=True
def fig(name,caption,source,width=16):
    a=doc.add_paragraph();a.alignment=WD_ALIGN_PARAGRAPH.CENTER
    a.paragraph_format.keep_with_next=True
    a.add_run().add_picture(str(FIG/(name+'.png')),width=Cm(width))
    c=p(caption,'Caption');c.alignment=WD_ALIGN_PARAGRAPH.CENTER;c.paragraph_format.keep_with_next=True
    s=p('Nguồn: '+source);s.alignment=WD_ALIGN_PARAGRAPH.CENTER
    for r in s.runs:r.font.size=Pt(10);r.italic=True
def table(caption,headers,rows,widths=None):
    a=p(caption,'Caption');a.paragraph_format.keep_with_next=True
    t=doc.add_table(rows=1, cols=len(headers));t.autofit=False
    if widths:
        for c,w in zip(t.columns,widths):c.width=Cm(w)
    for c,txt in zip(t.rows[0].cells,headers):c.text=str(txt)
    for row in rows:
        for c,txt in zip(t.add_row().cells,row):c.text=str(txt)
    for i,row in enumerate(t.rows):
        pr=row._tr.get_or_add_trPr()
        if i==0:pr.append(OxmlElement('w:tblHeader'))
        for j,c in enumerate(row.cells):
            if widths:c.width=Cm(widths[j])
            tcpr=c._tc.get_or_add_tcPr();b=OxmlElement('w:tcBorders')
            for side in ['top','left','bottom','right']:
                el=OxmlElement('w:'+side);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');b.append(el)
            tcpr.append(b);sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E3E9EF' if i==0 else 'FFFFFF' if i%2 else 'F6F7F8');tcpr.append(sh)
            for para in c.paragraphs:
                para.paragraph_format.line_spacing=1.05;para.paragraph_format.space_after=Pt(5);para.paragraph_format.space_before=Pt(5)
                para.alignment=WD_ALIGN_PARAGRAPH.LEFT
                para.paragraph_format.keep_together=True
                if len(t.rows)<=7:para.paragraph_format.keep_with_next=i<len(t.rows)-1
                for r in para.runs:r.font.size=Pt(10.5);r.bold=i==0
        no_split=OxmlElement('w:cantSplit');pr.append(no_split)
    p('')

# Cover retains the institutional information and topic in the supplied report.
for text in ['TRƯỜNG ĐẠI HỌC KIẾN TRÚC ĐÀ NẴNG','KHOA CÔNG NGHỆ THÔNG TIN']:
    a=p(text);a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.runs[0].bold=True
p('');p('')
a=p('BÁO CÁO ĐỒ ÁN TỐT NGHIỆP','Title');a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.runs[0].bold=True;a.runs[0].font.size=Pt(23)
p('')
a=p('XÂY DỰNG HỆ THỐNG NGHE NHẠC THÔNG MINH TÍCH HỢP NHẬN DIỆN ÂM THANH VÀ GỢI Ý NHẠC');a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.runs[0].font.size=Pt(18);a.runs[0].bold=True
a=p('Music Discovery Vietnam');a.alignment=WD_ALIGN_PARAGRAPH.CENTER
for _ in range(7):p('')
a=p('Đà Nẵng năm 2026');a.alignment=WD_ALIGN_PARAGRAPH.CENTER
h('TÓM TẮT',1)
p('Music Discovery Vietnam là ứng dụng web kết hợp tìm kiếm, phát nhạc, nhận diện bản ghi từ âm thanh và gợi ý theo sở thích. Hệ thống dùng Next.js và React ở giao diện, FastAPI ở máy chủ, Supabase Auth và PostgreSQL cho dữ liệu người dùng. Báo cáo trình bày cơ sở lý thuyết, các mô hình trong mã nguồn, thiết kế hệ thống và kết quả thực hiện đến ngày 28 tháng 11 năm 2026.')
p('Ba phương pháp nhận diện nội bộ gồm Landmark fingerprint, MFCC kết hợp subsequence DTW và CLAP huấn luyện sẵn. Kho tham chiếu mới có 800 bản nhạc Việt với toàn bộ thời lượng bản ghi. Trên 120 truy vấn từ 10 bài trong kho, Landmark nhận đúng 87 truy vấn, MFCC–DTW đúng 51 và CLAP đúng 25. Với 24 truy vấn ngoài kho, số lượt nhận nhầm tương ứng là 4, 10 và 6. Phép thử dùng đoạn cắt số và biến đổi nhân tạo; chưa thể suy rộng thành chất lượng thu micro trong mọi môi trường.')
p('Phần gợi ý có bốn lựa chọn chính: nội dung TF-IDF, User-based KNN, Hybrid và AI dựa trên randomized truncated SVD 48 chiều. Item-KNN và độ phổ biến được giữ làm đối chứng. Trên tập ListenBrainz gồm 3.283 người nghe, 2.000 bài và 167.468 sự kiện, Hybrid mới đạt Recall@10 bằng 0,142083 và nDCG@10 bằng 0,118452; Item-KNN đạt lần lượt 0,145172 và 0,118809. Như vậy mô hình mang nhãn AI hoặc Hybrid chưa mặc nhiên tốt nhất. Ngoài ra, nhánh gợi ý dựa trên nhãn suy ra từ âm thanh của kho 800 bài đạt Precision@10 bằng 0,333166 theo tiêu chí cùng nhãn thể loại nguồn; đây là phép đo nhất quán thể loại, không phải mức hài lòng người dùng.')
p('Từ khóa: nhận diện bản ghi, Landmark, MFCC, DTW, CLAP, TF-IDF, KNN, SVD, Hybrid, ListenBrainz.')
h('MỤC LỤC',1)
p('Mục lục tự động theo tiêu đề và số trang của tài liệu.')
toc=OxmlElement('w:fldSimple');toc.set(qn('w:instr'),'TOC \\o "1-2" \\h \\z \\u');doc.add_paragraph()._p.append(toc)
h('MỞ ĐẦU',1)
h('Lý do chọn đề tài')
p('Người nghe thường cần xác định tên bài từ một đoạn âm thanh hoặc tìm các bài tiếp theo phù hợp với sở thích. Nhận diện và gợi ý giải quyết hai nhiệm vụ khác nhau nhưng có thể kết nối trong cùng trải nghiệm: nhận ra bài đang nghe, tìm metadata, mở bài để phát và tiếp tục khám phá. Đề tài tập trung xây dựng luồng này cùng thư viện cá nhân, thay vì chỉ xây dựng một trang hiển thị danh sách nhạc.')
h('Mục tiêu và phạm vi')
p('Mục tiêu là xây dựng ứng dụng có xác thực, tìm kiếm và phát nhạc, quản lý playlist và yêu thích, nhận diện âm thanh và gợi ý có thể so sánh. Nhận diện nội bộ tìm lại cùng bản ghi đã lập chỉ mục; không bao gồm nhận giai điệu ngân nga và không bảo đảm nhận bản cover hoặc remix khác. Gợi ý học từ dữ liệu nghe ListenBrainz độc lập và metadata; dữ liệu Spotify phục vụ tích hợp tìm kiếm và phát nhạc theo luồng riêng.')
p('Đối tượng đánh giá gồm độ tìm đúng bản ghi, từ chối bài ngoài kho, độ trễ và chất lượng xếp hạng. Việc có mã nguồn tích hợp không đồng nghĩa mọi dịch vụ đã được kiểm thử trực tuyến trên máy trình diễn. Báo cáo tách kết quả artifact đã có khỏi các bước cần ghi hình hoặc đo bổ sung.')
h('Phương pháp và bố cục')
p('Quá trình thực hiện gồm khảo sát lý thuyết, chuẩn bị dữ liệu, cài đặt thuật toán, thiết kế API, tích hợp giao diện và đánh giá. Chương 1 trình bày lý thuyết. Chương 2 mô tả dữ liệu, từng phương pháp và kết quả định lượng. Chương 3 trình bày kiến trúc, use case, thiết kế dữ liệu và các sơ đồ tuần tự. Chương 4 mô tả sản phẩm đã làm được, quy trình chạy, kiểm chứng và công việc đang hoàn thiện. Phụ lục chỉ ra nguồn mã và những hình cần bổ sung.')

h('CHƯƠNG 1 CƠ SỞ LÝ THUYẾT',1)
h('1.1 Âm thanh số và bài toán nhận diện bản ghi')
p('Âm thanh số là chuỗi mẫu biên độ theo thời gian. Tần số lấy mẫu xác định số mẫu mỗi giây; số kênh mô tả mono hoặc stereo; độ sâu bit liên quan cách lượng tử hóa biên độ. Chuẩn hóa đầu vào giúp các bản tham chiếu và truy vấn dùng cùng cách biểu diễn. Trong đồ án, bộ so khớp nội bộ dùng WAV PCM16 mono 11.025 Hz. Đây là lựa chọn triển khai để cân bằng dữ liệu và chi phí xử lý, không phải tần số mặc định của mô hình CLAP.')
p('Bài toán nhận diện có tập tham chiếu gồm các bản ghi đã biết và một truy vấn ngắn. Hệ thống trích đặc trưng, tìm ứng viên và quyết định chấp nhận hoặc từ chối. Cần phân biệt tìm đúng tên bài hát với tìm đúng bản ghi: bản live, remix và bản gốc có thể cùng tên nhưng khác tín hiệu. Một hệ thống luôn trả ứng viên đứng đầu sẽ nhận nhầm bài ngoài kho, vì vậy ngưỡng và phép thử ngoài kho là thành phần bắt buộc của đánh giá.')
h('1.2 Biến đổi thời gian tần số và Landmark fingerprint')
p('STFT chia tín hiệu thành các khung chồng lấn, nhân cửa sổ rồi biến đổi Fourier để mô tả năng lượng theo thời gian và tần số. Trong công thức dưới, N là số mẫu mỗi khung, H là bước nhảy, w là cửa sổ và k là chỉ số tần số. Landmark chọn đỉnh phổ, ghép đỉnh mốc và đỉnh đích thành khóa theo hai tần số cùng khoảng cách thời gian [1].')
fig('eq_stft','Hình 1.1 Công thức STFT và khóa Landmark','Tác giả biên soạn và vẽ lại từ nguyên lý [1]; ký hiệu khớp triển khai landmark_fingerprint.py.')
p('Khi truy vấn, mỗi khóa trùng tạo một phiếu cho bản ghi và độ lệch thời gian. Cụm phiếu nhất quán thể hiện một đoạn truy vấn nằm tại vị trí tương ứng trong bản gốc. Hàm băm chỉ tạo khóa tra cứu; bằng chứng nhận diện đến từ nhiều khóa trùng và sự nhất quán thời gian. Lập chỉ mục Landmark không phải huấn luyện mạng học sâu. Đặc trưng này phù hợp với tìm lại cùng bản ghi hơn là đo hai bài có cùng thể loại.')
h('1.3 MFCC và căn chỉnh chuỗi bằng DTW')
p('MFCC mô tả bao phổ của âm thanh sau khi quy đổi sang thang Mel, tính năng lượng qua các bộ lọc, lấy log và biến đổi cosine rời rạc. Hệ số r mô tả một thành phần cepstrum; M là số bộ lọc, E_b là năng lượng ở bộ lọc b. Công thức minh họa dưới dùng chuẩn hóa DCT-II và bỏ C0 như mã nguồn của đồ án [2].')
fig('eq_mfcc','Hình 1.2 Thang Mel hệ số MFCC và chi phí cosine','Tác giả vẽ lại công thức nền [2] và đối chiếu mfcc_dtw.py.')
p('DTW tìm đường căn chỉnh giữa hai chuỗi đặc trưng. Với subsequence DTW, điểm bắt đầu trên bản tham chiếu được để tự do vì truy vấn có thể nằm ở giữa bài. Mã nguồn dùng các bước (1,1), (1,2), (2,1) và cộng chi phí theo tiến độ truy vấn; công thức dưới biểu diễn các nhánh truy hồi đó. Điều kiện biên và lấy chi phí kết thúc được cài riêng, không sử dụng trực tiếp hàm librosa [3].')
fig('eq_dtw','Hình 1.3 Truy hồi subsequence DTW trong đồ án','Tác giả diễn giải từ mfcc_dtw.py; tham khảo nguyên lý căn chỉnh chuỗi [3].')
p('Sau căn chỉnh, chi phí thấp cho thấy hai chuỗi MFCC tương tự. Hệ thống vẫn cần ngưỡng để từ chối trường hợp không đủ bằng chứng. Việc quét nhiều bản tham chiếu làm tăng chi phí tính toán và có thể tạo ứng viên tương tự về âm sắc nhưng khác bản ghi.')
h('1.4 Biểu diễn âm thanh bằng CLAP')
p('CLAP học không gian biểu diễn chung giữa âm thanh và văn bản bằng học tương phản. Hai bộ mã hóa tạo vector, sau đó projection đưa chúng về cùng không gian; độ gần phản ánh liên hệ giữa nội dung nghe và mô tả [4]. Đồ án nạp checkpoint laion/larger_clap_music đã huấn luyện sẵn, dùng nhánh audio để truy hồi âm thanh và nhánh text để tạo nhãn mô tả [5].')
p('Với truy hồi bản ghi, vector truy vấn và tham chiếu được chuẩn hóa L2 rồi tính tích vô hướng tương đương cosine. Vì không gian học còn thể hiện nội dung và phong cách, cosine cao chưa đủ bảo đảm cùng bản ghi. Đồ án không huấn luyện lại hoặc fine-tune CLAP. Việc hiệu chỉnh ngưỡng chấp nhận chỉ thay quy tắc quyết định, không thay trọng số mạng.')
p('Hai ứng dụng CLAP cần được tách rõ. Nhận diện so vector đoạn truy vấn với cửa sổ bản tham chiếu để tìm đúng bản ghi. Gợi ý từ âm thanh chuyển mức phù hợp với nhãn thể loại, tâm trạng và nhạc cụ thành vector mô tả rồi tìm bài có đặc trưng gần nhau. Hai nhiệm vụ có nhãn đánh giá và tiêu chí thành công khác nhau.')
h('1.5 Lọc nội dung bằng TF IDF và cosine')
p('Gợi ý nội dung mô tả mỗi bài bằng tập token metadata như nghệ sĩ, album, thể loại, tâm trạng và ngôn ngữ. TF-IDF giảm trọng số token xuất hiện ở nhiều bài, sau đó cosine so sánh vector. Trong đồ án, term frequency là nhị phân vì token được lưu dưới dạng tập hợp; IDF được làm trơn và vector được chuẩn hóa L2 [6].')
fig('eq_content','Hình 1.4 TF IDF nhị phân và độ tương đồng nội dung','Tác giả vẽ lại từ công thức [6] và content_recommendation.py.')
p('Hồ sơ người dùng là tập bài hạt giống kèm trọng số. Điểm ứng viên được tổng hợp từ mức tương đồng với các hạt giống. Cách này hỗ trợ bài mới có metadata nhưng chịu ảnh hưởng của độ đầy đủ và độ đúng của nhãn. Một bài thiếu metadata không có đủ bằng chứng để suy ra sở thích chỉ từ tên hiển thị.')
h('1.6 Lọc cộng tác theo người dùng và theo bài hát')
p('Lọc cộng tác dùng tương tác của nhiều người để tìm quan hệ giữa người nghe hoặc giữa bài hát. User-based KNN tìm hồ sơ cộng đồng gần hồ sơ truy vấn rồi cộng trọng số các bài những người gần nhất đã nghe. Item-based KNN học láng giềng cho từng bài từ các lượt nghe chung. Hai cách có cấu trúc truy hồi khác nhau dù cùng dùng độ tương đồng và thông tin tương tác.')
p('Trong mã nguồn, số lần nghe n được nén bằng log(1+n), giảm ảnh hưởng của việc nghe lặp quá nhiều. Hồ sơ cộng đồng được chuẩn hóa, điểm User-KNN còn giảm theo mức chồng lấp: overlap/(overlap+4). Quy tắc này giảm sự tin cậy khi hai hồ sơ chỉ trùng rất ít bài. Giá trị K và các hệ số là tham số của triển khai, cần ghi cùng artifact đánh giá.')
h('1.7 Gợi ý bằng phân rã ma trận SVD')
p('Phân rã ma trận hạng thấp tìm không gian tiềm ẩn từ ma trận tương tác. Truncated SVD giữ một số thành phần chính thay vì toàn bộ chiều; randomized SVD dùng phép chiếu ngẫu nhiên để giảm kích thước bài toán trước khi phân rã [7]. Mã nguồn đồ án tự triển khai bằng NumPy, không gọi lớp TruncatedSVD của scikit-learn.')
fig('eq_svd','Hình 1.5 Không gian vector tiềm ẩn từ SVD','Tác giả biên soạn theo nguyên lý [7] và fit_learned_models trong train_recommender.py.')
p('Vector bài được lấy từ V_k nhân căn bậc hai giá trị kỳ dị rồi chuẩn hóa. Vector gu là tổng có trọng số các vector bài hạt giống và được chuẩn hóa trước khi so ứng viên. Nhãn ai_based trên giao diện tương ứng phương pháp SVD này; không phải một mạng nơ-ron gợi ý được huấn luyện riêng. Bài chưa có tương tác học thường cần nhánh nội dung hoặc fallback.')
h('1.8 Kết hợp Hybrid và khởi đầu lạnh')
p('Hybrid kết hợp điểm cộng tác với điểm nội dung sau chuẩn hóa trên các ứng viên. Trong đồ án, khi artifact có learned_models, nguồn cộng tác là User-KNN; nếu không có, mã hỗ trợ dùng Item-KNN. Vì vậy tên Hybrid phải đi cùng phiên bản mô hình. Trọng số được chọn trên validation nằm trước test theo thời gian.')
fig('eq_hybrid','Hình 1.6 Công thức kết hợp Hybrid của phiên bản mới','Tác giả vẽ từ score_method trong collaborative.py; hệ số theo artifact gợi ý mới.')
p('Khởi đầu lạnh xảy ra khi người dùng chưa có tín hiệu hoặc bài mới chưa có tương tác. Hệ thống có thể dùng sở thích khai báo, metadata hoặc độ phổ biến thực trong tập học. Kết quả trả về cần cho biết nhánh thực tế để tránh gọi một danh sách phổ biến là gợi ý cá nhân hóa.')
h('1.9 Chỉ số và nguyên tắc đánh giá')
p('Nhận diện dùng recall trong kho, tỷ lệ chấp nhận nhầm ngoài kho FAR và độ trễ phân vị p50, p95. Gợi ý dùng Precision@K, Recall@K, nDCG@K, Hit Rate và độ phủ catalog. Với R là danh sách gợi ý và T là tập bài phù hợp chưa nghe của một người, các công thức dưới được tính cho từng người rồi lấy trung bình như công cụ đánh giá của dự án.')
fig('eq_metrics','Hình 1.7 Các chỉ số đánh giá sử dụng trong báo cáo','Tác giả biên soạn theo evaluate trong train_recommender.py và công cụ đánh giá nhận diện.')
p('Test chỉ dùng báo cáo kết quả; calibration hoặc validation dùng chọn ngưỡng và tham số. Các đoạn cắt khác nhau của cùng một bài không phải các bài độc lập. Độ trễ phải ghi phạm vi đo, trạng thái nạp mô hình và điều kiện thiết bị. Chất lượng offline không thay cho đánh giá trải nghiệm của người dùng thật.')

h('CHƯƠNG 2 MÔ HÌNH VÀ ĐÁNH GIÁ MÔ HÌNH',1)
h('2.1 Tổng quan các phương pháp có trong mã nguồn')
table('Bảng 2.1 Danh mục phương pháp được triển khai',['Nhóm','Phương pháp','Vai trò và bằng chứng'],[
('Nhận diện','Landmark v2','Tự cài trích đỉnh phổ, băm cặp và bỏ phiếu độ lệch'),('Nhận diện','MFCC và subsequence DTW','Baseline xử lý tín hiệu; tự cài bằng NumPy'),('Nhận diện','CLAP audio embedding','Checkpoint sẵn có; không fine-tune'),('Dịch vụ nhận diện','AudD và Chromaprint AcoustID','Tích hợp ngoài; không công bố là mô hình tự huấn luyện'),('Gợi ý chính','Content-based, User-KNN, Hybrid, ai_based SVD','Bốn lựa chọn PROJECT_METHODS'),('Gợi ý đối chứng','Item-KNN và Popularity','Có mã chấm điểm và số liệu cùng tập test'),('Gợi ý âm thanh','CLAP prompt tags và cosine','Nhánh riêng cho kho âm thanh nội bộ'),('Dự phòng','Metadata theo sở thích','Quy tắc tại recommendation.py')],[2.3,4.6,9.3])
p('Báo cáo sử dụng bộ đánh giá bốn phương pháp mới ở backend/data/recommendation-four-methods và bộ nhận diện toàn thời lượng ở backend/data/vietnamese-modern-800/full. Cấu hình đường dẫn trong backend/.env.local hiện trỏ tới các bộ này. Các artifact cũ trong backend/artifacts vẫn tồn tại để truy vết nhưng không được trộn số liệu vào bảng mới.')
h('2.2 Dataset nhận diện và gợi ý từ âm thanh')
p('Kho mới có 800 mục tham chiếu, định dạng WAV PCM16 mono 11.025 Hz với toàn bộ bản ghi, tổng thời lượng khoảng 57,07 giờ theo full/catalog.json. Phiên bản catalog ở thư mục cha là các đoạn trích khoảng 39–45 giây, vì vậy hai manifest có hash và phạm vi khác nhau. Bảng và kết quả nhận diện trong chương này dùng bản full, không dùng đoạn trích cũ.')
table('Bảng 2.2 Phân bố nhãn thể loại của kho 800 mục',['Nhãn nguồn','Số mục','Tỷ lệ'],[(g,n,f'{n/8:.2f}%') for g,n in Counter(t['genre'] for t in catalog['tracks']).items()],[8,4,4.2])
p('Nguồn được ghi ở từng mục của manifest: noticy/vmusic có 439 mục; ndnm2k3/ballad-vietnamese có 100; ndnm2k3/rb-vietnamese có 100; ndnm2k3/hiphop-vietnamese có 99; các phần 2–6 của sonlest/vietnamese-music-dataset-version3 có tổng 62 mục. Đường dẫn Kaggle, tên entry gốc, SHA-256, thời lượng và tệp cục bộ được giữ để truy nguyên. Danh sách URL đầy đủ nằm ở Phụ lục A.')
p('Nhãn thể loại chủ yếu đến từ thư mục nguồn, chưa phải nhãn đã được chuyên gia nghe và xác nhận cho toàn bộ kho. Có 299 mục chưa có trường artist; không suy đoán nghệ sĩ hoặc năm phát hành từ ngày upload. 800 mục catalog cũng chưa mặc nhiên là 800 tác phẩm hoàn toàn khác nhau: việc loại audio trùng cần dựa trên hash và đối chiếu phiên bản. Nguồn phân phối dataset không tự chứng minh quyền phát lại từng bản ghi; khi công bố sản phẩm cần xác minh quyền sử dụng riêng.')
p('Bộ Wikimedia Commons 13 bản ghi của lần thử trước vẫn có trong backend/data/recognition/manifest.json và ATTRIBUTION.md. Bộ đó gồm 10 bản tham chiếu, một bản ngoài kho để hiệu chỉnh và hai bản ngoài kho để test. Nó phục vụ truy vết kết quả cloud cũ; không phải nguồn của toàn bộ kho nhạc Việt mới.')
note('Hình 2.1 Phân bố thể loại và thời lượng kho 800 bài. Lấy số liệu từ full/catalog.json; ghi rõ nhãn nguồn và không dùng biểu đồ để khẳng định độ đại diện toàn bộ nhạc Việt.')
h('2.3 Tiền xử lý và xây dựng kho tham chiếu')
p('Tệp đầu vào được kiểm tra định dạng, MIME, dung lượng và thời lượng trước khi giải mã. Nhánh nội bộ chuẩn hóa về PCM mono ở 11.025 Hz để Landmark, MFCC và CLAP cùng nhận một tín hiệu. Các tệp tạm được quản lý trong thư mục tạm theo lượt xử lý. Đầu vào sai, quá giới hạn và bộ chỉ mục chưa sẵn sàng được trả dưới mã lỗi khác nhau.')
p('Công cụ lập chỉ mục tạo đặc trưng từng bản tham chiếu và metadata tương ứng trong NPZ. Lần chạy full ghi max_reference_seconds bằng 786,971 giây; chỉ mục Landmark và MFCC có kích thước 1.910.023.973 byte theo artifact. CLAP tạo 50.966 cửa sổ tham chiếu. Hash manifest của hai phép đo là 0745edecbb006327ac3bb1bd1e0b571567d84f6f5f07b9e399239d149d2e8e85, giúp kiểm tra chúng dùng cùng kho.')
h('2.4 Landmark fingerprint trong dự án')
p('landmark_fingerprint.py dùng FFT 2.048 mẫu, hop 512, dải khoảng 260–3.500 Hz. Mỗi khung chọn tối đa bốn cực đại, lượng tử hóa vị trí tần số, ghép đỉnh theo các khoảng khung 5, 8, 12, 18, 25 và 35. BLAKE2s với digest 8 byte tạo khóa. Bộ chỉ mục lưu khóa cùng thời gian để đếm bằng chứng nhất quán theo bản ghi và offset.')
p('Bộ đánh giá full dùng tối đa 700 điểm truy vấn và ngưỡng đã chọn từ calibration là 0,08785714285714286. Ngưỡng phụ thuộc cách lấy mẫu, kho và hàm điểm; không thể dùng như xác suất đúng. Trong luồng RPC của cơ sở dữ liệu, số điểm lấy mẫu và điều kiện phiếu còn phụ thuộc settings, nên kết quả local NPZ không được xem là phép đo trực tiếp tốc độ RPC Supabase.')
h('2.5 MFCC và subsequence DTW trong dự án')
p('mfcc_dtw.py dùng FFT 1.024, hop 512, 40 bộ lọc Mel từ khoảng 80 đến 5.000 Hz, log năng lượng và DCT-II giữ C1–C13. Mỗi vector được chuẩn hóa; tín hiệu quá nhỏ hoặc quá ngắn trả đặc trưng rỗng. C0 bị loại để giảm ảnh hưởng thành phần mức năng lượng tổng thể.')
p('Truy vấn được so với chuỗi tham chiếu bằng subsequence DTW, dùng chi phí cosine không âm. Chi phí cuối chia theo chiều dài truy vấn; lớp so khớp chuyển về điểm và kiểm tra ngưỡng hiệu chỉnh. Bộ full ghi ngưỡng 0,8933750726282597 cho phương pháp này. Chi phí quét tham chiếu khiến cách tiếp cận phù hợp vai trò baseline và cần tối ưu khi tăng quy mô.')
h('2.6 CLAP trong nhận diện nội bộ')
p('audio_embedding.py cố định checkpoint laion/larger_clap_music ở revision a0b4534a14f58e20944452dff00a22a06ce629d1. Nguồn và SHA-256 checkpoint được kiểm tra trước khi nạp; suy luận chỉ dùng tệp cục bộ. Dữ liệu chuẩn hóa được chia cửa sổ 8 giây, hop 4 giây và đổi tần số lấy mẫu theo frontend đặc trưng của CLAP. Vector projection được chuẩn hóa trước khi so cosine.')
p('Truy vấn được so với các cửa sổ theo vị trí tương ứng, tổng hợp theo ứng viên rồi kiểm tra điểm đầu và khoảng cách với ứng viên thứ hai. Lần full chọn threshold bằng 0,9986249506473541 và margin bằng 0 trên calibration. Margin bằng 0 cho thấy lần hiệu chỉnh chưa đòi hỏi độ cách biệt dương; chỉ có ba truy vấn ngoài kho ở calibration nên cần thêm bài để chọn ngưỡng ổn định. Không có quá trình fine-tune trọng số CLAP trên 800 bài.')
h('2.7 Giao thức và kết quả nhận diện')
p('Calibration gồm 33 truy vấn: 30 trong kho và ba ngoài kho, với điều kiện sạch, nhiễu 10 dB và 0 dB. Test gồm 144 truy vấn dài 8 giây: 120 từ 10 bài trong kho và 24 từ hai bài ngoài kho; các vị trí kiểm tra khác vị trí hiệu chỉnh. Mỗi điều kiện sạch, gain 0,3, nhiễu 10 dB và 0 dB có 30 truy vấn trong kho và sáu ngoài kho. Đây là số truy vấn, không phải số bài độc lập.')
rows=[]
for k,title in [('landmark','Landmark'),('mfcc_dtw','MFCC DTW'),('audio_embedding','CLAP')]:
    v=(clap if k=='audio_embedding' else classic)['results'][k]
    rows.append((title,f"{round(v['known_recall']*120)}/120",f"{v['known_recall']:.4f}",f"{round(v['unknown_false_accept_rate']*24)}/24",f"{v['latency_ms_p50']:.2f}",f"{v['latency_ms_p95']:.2f}"))
table('Bảng 2.3 Nhận diện trên cùng bộ test của kho full',['Phương pháp','Đúng trong kho','Recall','Nhận nhầm ngoài kho','p50 ms','p95 ms'],rows,[3,2.5,2,3,2.8,2.9])
p('Nguồn số liệu: full/classic-evaluation.json và full/clap-evaluation.json. Landmark có recall cao nhất nhưng vẫn nhận nhầm 4/24 truy vấn ngoài kho. MFCC–DTW nhận đúng 51/120 và nhận nhầm 10/24; CLAP nhận đúng 25/120 và nhận nhầm 6/24. Tốc độ CLAP trong lần đo offline thấp hơn về thời gian xử lý, nhưng không bù được số bỏ sót lớn nếu mục tiêu ưu tiên đúng bản ghi. Các độ trễ này không bao gồm toàn bộ luồng giao diện, mạng, xác thực và tải mô hình lần đầu.')
p('Phân tích điều kiện cho thấy Landmark có recall 0,80 ở sạch và gain 0,3; giảm xuống 0,733333 ở nhiễu 10 dB và 0,566667 ở 0 dB. MFCC–DTW đạt 0,866667 ở sạch nhưng còn 0,033333 ở 10 dB và 0 ở 0 dB. CLAP đạt 0,566667 ở sạch, 0 ở gain 0,3, 0,233333 ở 10 dB và 0,033333 ở 0 dB. Các kết quả này gợi ý cần kiểm tra thêm chuẩn hóa mức âm lượng và hiệu chỉnh CLAP trên bộ ngoài kho rộng hơn.')
note('Hình 2.2 Biểu đồ recall và FAR cho ba phương pháp từ Bảng 2.3; Hình 2.3 recall theo điều kiện âm thanh; Hình 2.4 p50 và p95. Ghi nguồn artifact và tách biểu đồ tỷ lệ khỏi biểu đồ thời gian.')
p('Dự án còn có phép thử qua endpoint web ở _checks/web-benchmark/summary.json: 40 truy vấn từ 10 bài trong kho và 10 bài ngoài kho, hai điều kiện sạch và nhiễu 10 dB. Landmark đúng 20/20 trong kho và nhận nhầm 2/20 ngoài kho; MFCC–DTW đúng 10/20 và nhầm 1/20; CLAP đúng 1/20 và không nhận nhầm ngoài kho. Đây là bộ truy vấn và phạm vi đo khác với test full 144 truy vấn, nên được trình bày riêng, không cộng gộp. Gọi endpoint web với tệp số chưa phải phát loa và ghi micro vật lý.')
h('2.8 Tích hợp và đánh giá dịch vụ ngoài')
p('AudD nhận audio do backend chuẩn bị rồi trả metadata [8]. AcoustID nhận fingerprint Chromaprint và thời lượng để tra cứu [9]. Hai dịch vụ có kho tham chiếu riêng. Cách tích hợp, khóa ứng dụng và hạn mức ảnh hưởng tính sẵn sàng; đồ án không suy diễn thuật toán nội bộ của nhà cung cấp từ kết quả API.')
p('Artifact cloud ngày 21/11/2026 dùng 13 bản mở với 26 yêu cầu dự kiến cho mỗi dịch vụ, gồm sạch và nhiễu 10 dB. AudD hoàn thành 26 lượt: 14 khớp chuỗi tên và nghệ sĩ, hai không tìm thấy, 10 cần đối chiếu metadata. Tỷ lệ khớp metadata là 53,85%; p50 bằng 1.363,21 ms và p95 bằng 1.826,64 ms. Đây chưa phải độ chính xác danh tính bản ghi đã được kiểm toán.')
p('AcoustID có hai yêu cầu lỗi và không có lượt nhận diện hoàn thành hợp lệ; chẩn đoán cũ ghi lỗi khóa ứng dụng. Không gán tỷ lệ đúng bằng 0 và không kết luận thuật toán AcoustID kém hơn. Kết quả cloud cũ không đại diện cho kho 800 bài Việt mới. Cần chạy lại với cấu hình hợp lệ và đối chiếu đúng phiên bản bài nếu muốn có bảng so sánh mới.')
note('Hình 2.5 Tóm tắt cloud với bốn trạng thái khớp metadata, cần xem lại, không tìm thấy và lỗi dịch vụ; dùng artifact cloud hiện có hoặc thay bằng lần đo mới có nhật ký.')
h('2.9 Dataset gợi ý ListenBrainz và cách chia')
p('Dữ liệu học hành vi đến từ ListenBrainz official incremental dump, giấy phép CC0-1.0 cho dữ liệu lượt nghe theo manifest [10]. Công cụ đọc 6.177.546 lượt, chọn 167.468 sự kiện của 3.283 người và 2.000 bài. Bản ghi thiếu tên hoặc nghệ sĩ bị loại; các submission được nhận diện có nguồn Spotify cũng bị loại trong bộ chuẩn bị này. Tập dữ liệu là metadata và sự kiện nghe, không chứa audio Spotify.')
table('Bảng 2.4 Quy mô và cách chia dữ liệu gợi ý',['Thuộc tính','Giá trị'],[('Số lượt đọc ban đầu','6.177.546'),('Sự kiện được chọn','167.468'),('Người nghe và bài','3.283 người và 2.000 bài'),('Train và test','144.628 và 22.840 sự kiện'),('Mốc train test UTC','12/11/2026 17:30:40'),('Mốc validation bên trong train UTC','12/11/2026 13:53:26'),('Người đủ điều kiện đánh giá','1.154'),('Bài mục tiêu mới khác nhau','1.671')],[8,8.2])
p('Catalog bài được chọn từ phần train với tối thiểu ba người nghe; mẫu người dùng được lấy theo hash xác định. Test chỉ giữ người có lịch sử train và bài mục tiêu chưa nghe trong train. Với User-KNN, vector của chính người đang được chấm bị loại khỏi tập láng giềng. Quy trình này ngăn trường hợp tự dùng hồ sơ của người đó làm hàng xóm để tăng kết quả. Validation ở phía trước test được dùng chọn hệ số Hybrid.')
note('Hình 2.6 Pipeline đọc dump, làm sạch, chọn mẫu, chia thời gian và xuất mô hình. Vẽ mốc validation nằm trong train, không vẽ tách ngẫu nhiên 80 20.')
h('2.10 Bốn phương pháp gợi ý chính và các baseline')
h('2.10.1 Nội dung TF IDF',3)
p('content_recommendation.py tạo token có tiền tố trường, dùng TF nhị phân và IDF làm trơn, sau đó xây láng giềng cosine. Tổng trọng số từ các bài hạt giống tạo điểm ứng viên. Catalog mới chỉ có metadata vẫn có thể tham gia nhánh này thông qua chỉ mục nội dung động; không được tự tạo số lượt nghe cộng tác cho bài mới.')
h('2.10.2 User based KNN',3)
p('recommendation_models.py nạp các vector cộng đồng từ artifact. Hồ sơ truy vấn dùng trọng số log1p số lần nghe; phản hồi like hoặc save cộng trọng số và các bài đã ẩn được loại. Điểm gần người nghe được hiệu chỉnh theo overlap/(overlap+4), chọn tối đa 40 người gần nhất rồi cộng đóng góp của các bài họ nghe. Hệ thống lưu vector số và định danh bài, không cần công bố danh tính người nghe trong artifact phục vụ.')
h('2.10.3 AI based dùng randomized truncated SVD',3)
p('fit_learned_models tạo ma trận nghe log1p rồi chuẩn hóa hàng. Phép chiếu ngẫu nhiên dùng seed 13, hạng tối đa 48, thêm tối đa 12 chiều trung gian và hai lượt power iteration trước SVD. Vector bài được tính từ right singular vectors nhân căn giá trị kỳ dị, chuẩn hóa và xuất sang artifact. Suy luận tính vector gu từ các hạt giống, so cosine với các vector bài và chỉ giữ điểm dương.')
h('2.10.4 Hybrid và các thuật toán đối chứng',3)
p('Hybrid mới dùng User-KNN khi có learned_models, kết hợp điểm nội dung với hệ số cộng tác 0,7 đã chọn trên user_hybrid_validation. Nếu thiếu một nguồn điểm, trả nguồn còn lại và ghi nhãn phương pháp thực tế. Item-KNN vẫn được hỗ trợ: học đồng xuất hiện bài với tối đa 100 láng giềng, shrinkage 5, user_balance 0,25 và tối thiểu hai người cho một cặp. Popularity dùng độ phổ biến trong mẫu ListenBrainz, không phải bảng xếp hạng Spotify.')
p('Khi đưa ra giao diện, thứ hạng còn chịu điều kiện sở thích, bài đã biết, phản hồi dislike/skip, nghệ sĩ bị chặn, loại trùng và giới hạn số bài mỗi nghệ sĩ. Do đó bảng offline đo thuật toán trước các điều chỉnh của ứng dụng. Việc người dùng bấm thích làm thay đổi hồ sơ chấm điểm ở lần gọi sau; không tự chạy lại toàn bộ huấn luyện cộng đồng.')
h('2.11 Kết quả gợi ý trên cùng tập test')
rr=evalrec['evaluation']
table('Bảng 2.5 Kết quả gợi ý mới với K bằng 10',['Phương pháp','P@10','R@10','nDCG@10','Hit@10','Coverage'],[(title,*[f'{rr[key][v]:.6f}' for v in ['precision@10','recall@10','ndcg@10','hit_rate@10','catalog_coverage']]) for key,title in [('content_based','TF IDF'),('user_knn','User KNN'),('hybrid','Hybrid mới'),('ai_based','SVD 48 chiều'),('item_knn','Item KNN'),('popularity_baseline','Popularity')]],[3.4,2.5,2.5,2.6,2.6,2.6])
p('Nguồn: khối evaluation của data/recommendation-four-methods/evaluation.json, thời điểm huấn luyện 27/11/2026 17:58:58 UTC. Không sử dụng số ở baseline_on_same_test để thay vào kết quả mới. Item-KNN đứng cao nhất về Recall@10 và nDCG@10 trong bảng này; Hybrid mới đứng cao nhất trong bốn lựa chọn chính về hai chỉ số đó. SVD có độ phủ cao nhất 0,858 nhưng độ đúng xếp hạng thấp hơn. Cần đánh giá đồng thời chất lượng, độ phủ và trải nghiệm thay vì coi nhãn AI là bằng chứng hiệu quả tốt hơn.')
p('So với User-KNN, Hybrid mới tăng Recall@10 từ 0,132983 lên 0,142083 và nDCG@10 từ 0,113355 lên 0,118452. Chênh lệch chưa có khoảng tin cậy hoặc kiểm định ý nghĩa thống kê, nên kết luận chỉ giới hạn trên mẫu hiện tại. Mẫu ListenBrainz chưa được chứng minh đại diện cho thói quen người dùng Việt Nam và thiếu tương tác cho bài ngoài tập học.')
note('Hình 2.7 So sánh Recall@10 và nDCG@10 của sáu phương pháp; Hình 2.8 chất lượng và coverage. Ghi chính xác Hybrid mới dùng User-KNN và dùng toàn bộ số từ cùng khối evaluation.')
h('2.12 Gợi ý nội dung trực tiếp từ kho âm thanh')
p('build_audio_content_tags.py dùng CLAP text encoder tạo vector từ hai prompt tiếng Anh cho mỗi nhãn. Có ba nhóm nhãn: bảy thể loại, năm tâm trạng và sáu mô tả âm thanh. Điểm cosine trung bình theo audio được chuẩn hóa theo catalog rồi softmax trong từng nhóm. Đây là nhãn suy luận, không phải chú thích người nghe xác nhận; hệ thống có thể đưa ra nhãn mạnh nhất và nhãn chung để giải thích vì sao hai bài gần nhau.')
p('audio_content_recommendation.py trừ phân bố đều 1/số nhãn trong từng nhóm trước khi chuẩn hóa vector. Điểm gần bài hạt giống được tính bằng cosine; nếu có lịch sử gần đây, ngữ cảnh kết hợp 0,8 vector hạt giống và 0,2 trung bình lịch sử với trọng số giảm 0,65 theo thứ tự. Audio trùng hash và audio đã nghe trong ngữ cảnh bị loại. Nhánh này khác SVD vì dùng âm thanh và prompt thay vì học ma trận nghe.')
table('Bảng 2.6 Đánh giá nhất quán thể loại của nhánh audio content',['Chỉ số','Giá trị'],[('Catalog và truy vấn','800 mục và 796 truy vấn'),('Precision@10','0,333166'),('Recall@10','0,016498'),('nDCG@10','0,338538'),('Precision@10 của chọn ngẫu nhiên','0,268231')],[10,6.2])
p('Nguồn: full/audio-content-evaluation.json. Nhãn phù hợp được định nghĩa là cùng source genre với bài truy vấn và loại audio trùng. Precision cao hơn baseline ngẫu nhiên khoảng 0,064935 điểm tuyệt đối. Recall thấp còn liên quan số bài cùng thể loại lớn so với danh sách 10 bài. Phép đo chỉ phản ánh mức nhất quán thể loại; không chứng minh gợi ý hợp tâm trạng hoặc được người dùng thích. Không so trực tiếp bảng này với bảng ListenBrainz vì nhãn và mẫu số khác nhau.')
note('Hình 2.9 Ví dụ bài hạt giống và các bài gợi ý kèm nhãn chung; Hình 2.10 Precision@10 của audio content và ngẫu nhiên. Có thể chụp màn hình nhánh kho nội bộ sau khi chọn bài.')
h('2.13 Giới hạn và kế hoạch đánh giá tiếp')
p('Các phép đo hiện tại có phạm vi nhỏ hơn quy mô catalog. Nhận diện mới kiểm tra 10 bài trong kho và hai bài ngoài kho; calibration chỉ có một bài ngoài kho. Nhiễu được tạo số, chưa mô phỏng đầy đủ loa, phòng, micro và codec. Với CLAP, mức trùng lặp giữa nhạc công khai và dữ liệu pretraining chưa được xác định. Độ trễ khác nhau giữa chạy offline, gọi endpoint và khởi động lạnh cần được đo riêng.')
p('Bước tiếp theo là lấy mẫu phân tầng theo thể loại và độ dài, dùng nhiều bài ngoài kho độc lập, khóa calibration trước khi test, bổ sung ghi âm qua loa–micro và báo khoảng tin cậy theo bài. Với gợi ý, cần đo thêm đa dạng, tính mới, độ ổn định, chất lượng sau bộ lọc giao diện và phản hồi người dùng thật. Chưa có thí nghiệm này thì không điền số hoặc vẽ biểu đồ giả.')

h('CHƯƠNG 3 KIẾN TRÚC VÀ THIẾT KẾ HỆ THỐNG',1)
h('3.1 Yêu cầu và tác nhân hệ thống')
p('Tác nhân sử dụng gồm khách và người đã đăng nhập. Khách tiếp cận màn hình công khai, tìm kiếm theo cấu hình trang và luồng tạo tài khoản hoặc khôi phục mật khẩu. Người đã đăng nhập sử dụng các API bảo vệ để quản lý dữ liệu cá nhân, nhận diện và khám phá. Các tác nhân hỗ trợ gồm Supabase Auth, Spotify, AudD, AcoustID cùng nguồn metadata. Người vận hành chuẩn bị catalog và artifact qua công cụ dòng lệnh; không ghi nhận có màn hình quản trị đầy đủ khi source chưa có.')
fig('usecase','Hình 3.1 Sơ đồ use case tổng thể của ứng dụng','Tác giả vẽ từ frontend/src/app và các router FastAPI hiện có.',16)
p('Sơ đồ gom các thao tác gần nhau để bao quát hệ thống. Đường liên kết biểu thị tác nhân tham gia use case, không biểu diễn thứ tự gọi API. Điều kiện đăng nhập được thực thi tại API và chính sách dữ liệu; Supabase Auth kiểm tra phiên cho các use case bảo vệ dù không nối lặp tới từng hình ellipse. Công cụ offline được mô tả ở kiến trúc và quy trình vận hành, không giả định là chức năng quản trị trên web.')
table('Bảng 3.1 Đặc tả các nhóm use case',['Nhóm','Điều kiện và luồng chính','Ngoại lệ cần xử lý'],[('Tài khoản','Đăng ký, xác thực email, đăng nhập, phục hồi, đổi mật khẩu','Phiên hết hạn hoặc cấu hình redirect'),('Tìm kiếm và phát','Tìm metadata, kết nối Spotify, chọn bài và điều khiển player','Chưa cấp quyền hoặc thiết bị chưa sẵn sàng'),('Nhận diện','Chọn phương pháp, ghi/tải audio, xem kết quả','Tệp không hợp lệ, ngoài kho, thiếu chỉ mục'),('Khám phá','Lưu sở thích, chọn thuật toán, xem bài và gửi phản hồi','Cold start hoặc thiếu mô hình'),('Thư viện','Tạo sửa xóa playlist, thêm bỏ bài, yêu thích và lịch sử','Không phải chủ sở hữu hoặc bài trùng'),('Kho nội bộ','Chọn bài, xem nhãn, nghe và lấy bài tương tự','Tệp thiếu hoặc id không có trong catalog')],[3,7.7,5.5])
h('3.2 Kiến trúc thành phần')
p('Giao diện Next.js tổ chức các trang auth, search, identify, discover, library, settings và callback Spotify. FastAPI điều phối API nghiệp vụ và thuật toán. Supabase Auth xác minh người dùng; PostgreSQL lưu hồ sơ, thư viện, sở thích và phản hồi. PostgREST nhận access token người dùng để áp RLS. Một số hàm frontend truy cập Supabase bằng phiên người dùng, nên kiến trúc không được vẽ như mọi thao tác đều bắt buộc đi qua FastAPI.')
fig('architecture','Hình 3.2 Kiến trúc thành phần và các đường trao đổi chính','Tác giả vẽ theo main.py, core/auth.py, core/supabase.py và frontend/src/lib.')
p('Kho mô hình nằm trên đĩa máy chủ: JSON cho recommender, NPZ cho đặc trưng, checkpoint CLAP và các tệp audio tham chiếu. Tác vụ chuẩn bị và đánh giá chạy offline; request phục vụ chỉ nạp artifact và suy luận. Phát Spotify diễn ra qua cơ chế Spotify API và SDK, trong khi audio nội bộ được cấp qua endpoint riêng. Hai luồng không dùng chung kho tệp Spotify tải về.')
h('3.3 Thiết kế dữ liệu')
fig('data_model','Hình 3.3 Quan hệ dữ liệu nghiệp vụ chính','Tác giả vẽ theo các migration 20261012, 20261015 và 20261113; nhóm bảng được chú thích trong phần văn bản.')
p('profiles và user_music_preferences gắn với người dùng; playlists có nhiều playlist_tracks hoặc playlist_items tùy API. favorites và listening_history lưu định danh theo provider, không mặc định tham chiếu mọi bài về music_catalog. user_music_feedback có khóa bài trong music_catalog; music_fingerprint_points giữ Landmark theo track_id. recognition_history lưu kết quả và trạng thái nhận diện dịch vụ. JSON/NPZ của mô hình và chỉ mục cục bộ là artifact ngoài PostgreSQL.')
table('Bảng 3.2 Vai trò các nhóm dữ liệu',['Bảng hoặc artifact','Thông tin chính','Mục đích'],[('profiles','id và thông tin hồ sơ','Thông tin người dùng'),('playlists và hai bảng bài playlist','user_id, playlist_id, provider, track_id','Thư viện cá nhân'),('favorites và listening_history','user_id, provider, track_id, thời gian','Yêu thích và lịch sử nghe'),('user_music_preferences','genres, moods, languages, artists','Sở thích khai báo'),('user_music_feedback','track_id và action','Hạt giống hoặc loại bài'),('music_catalog','title, artist, metadata, source','Ứng viên gợi ý và metadata'),('music_fingerprint_points','track_id, hash, offset_ms','Nhận diện Landmark qua RPC'),('recognition_history','status, duration_seconds, results','Lịch sử nhánh dịch vụ'),('JSON NPZ checkpoint','vector, đặc trưng, ngưỡng và hash','Suy luận và tái lập thực nghiệm')],[5.3,5.3,5.6])
p('Dự án còn hai bảng playlist_items và playlist_tracks do các giai đoạn phát triển khác nhau. Không giả định chúng tự đồng bộ nếu chưa có mã thực hiện. Các bảng nền quảng cáo có migration nhưng chưa đủ bằng chứng để xem là chức năng quảng cáo đang hoạt động trong sản phẩm. Thiết kế dữ liệu trong báo cáo tập trung vào luồng đã có API và giao diện.')
h('3.4 Thiết kế API và hợp đồng kết quả')
table('Bảng 3.3 Các API trọng tâm',['Nhóm','Endpoint','Ý nghĩa'],[('Tài khoản','GET /api/me; /api/profile','Xác minh phiên và hồ sơ'),('Nhạc','/api/spotify/*','Tìm kiếm hoặc metadata Spotify theo route'),('Thư viện','/api/favorites; /api/playlists','Quản lý dữ liệu cá nhân'),('Bài playlist','/api/playlists/{id}/tracks hoặc /items','Hai API cho hai bảng tương ứng'),('Lịch sử','/api/listening-history','Đọc ghi xóa lịch sử nghe'),('Nhận diện dịch vụ','POST /api/identify','Nhánh cấu hình AudD AcoustID hoặc hybrid'),('Nhận diện nội bộ','POST /api/identify/local','Chọn landmark mfcc_dtw audio_embedding'),('So sánh','POST /api/identify/local/compare','Cùng một tệp cho các phương pháp'),('Trạng thái và kho','GET /api/identify/status; /local-catalog','Kiểm tra sẵn sàng và danh mục tham chiếu'),('Lịch sử nhận diện','GET /api/identify/history; /{recognition_id}','Xem lịch sử nhánh dịch vụ'),('Gợi ý','GET /api/recommendations','method, bài gợi ý và algorithm thực tế'),('Sở thích phản hồi','/api/recommendations/preferences; /feedback','Đọc ghi hồ sơ và tín hiệu'),('Nhánh audio','/api/recommendations/audio-content','Gợi ý từ nhãn âm thanh'),('Audio cục bộ','/api/recommendations/audio-content/{id}/audio','Phát tệp trong kho được cấu hình')],[3,8,5.2])
p('Kết quả nhận diện dùng status matched hoặc not_found, danh sách bản ghi và recognition_method; điểm là điểm của từng phương pháp. Chế độ so sánh trả elapsed_ms cho từng nhánh. Lỗi 401 phản ánh phiên không hợp lệ; 413 phản ánh quá dung lượng hoặc thời lượng; 415 phản ánh định dạng; 422 phản ánh nội dung đầu vào không đạt; 503 phản ánh công cụ, mô hình hoặc dịch vụ chưa sẵn sàng. Không chuyển mọi lỗi thành không tìm thấy.')
h('3.5 Sơ đồ tuần tự xác thực và phân quyền')
fig('seq_auth','Hình 3.4 Tuần tự đăng nhập và truy cập API bảo vệ','Tác giả vẽ theo core/auth.py và core/supabase.py.')
p('FastAPI gọi Supabase Auth để xác minh token rồi dùng user_id đã xác thực, thay vì tin user_id do request tùy ý gửi lên. Truy vấn dữ liệu người dùng mang token của chính phiên đó để RLS tiếp tục áp dụng [11]. Nếu token sai hoặc hết hạn, dừng trước thao tác dữ liệu. Nếu Auth không liên lạc được, trả lỗi dịch vụ thay vì tạo người dùng giả.')
h('3.6 Sơ đồ tuần tự tìm kiếm và phát Spotify')
fig('seq_spotify','Hình 3.5 Tuần tự tìm kiếm kết nối và phát Spotify','Tác giả vẽ theo router spotify và mã OAuth player ở frontend; tham khảo SDK [12].')
p('Tìm metadata phía backend và cấp quyền nghe của người dùng là hai luồng khác nhau. Client Credentials hỗ trợ truy vấn phía máy chủ; PKCE cấp quyền cho người nghe và SDK tạo thiết bị phát trong trình duyệt. Player chỉ phát khi tài khoản, quyền, thiết bị và điều kiện dịch vụ đáp ứng. Báo cáo không mô tả hệ thống lưu tệp âm thanh Spotify vào kho huấn luyện.')
h('3.7 Sơ đồ tuần tự nhận diện nội bộ')
fig('seq_local','Hình 3.6 Tuần tự nhận diện và so sánh các phương pháp nội bộ','Tác giả vẽ theo local_test_audio và run_local_methods trong identify.py.')
p('Nhánh nội bộ nhận WAV PCM theo giới hạn 5–15 giây; phần chuẩn bị kiểm tra dung lượng tối đa không vượt mức nhỏ hơn giữa cấu hình upload và 8 MB. API so sánh có tùy chọn include_embedding để chạy thêm CLAP. Các nhánh đọc cùng dữ liệu chuẩn hóa nhưng có chỉ mục và ngưỡng riêng. Chỉ chấp nhận ứng viên sau khi kiểm tra điều kiện của đúng phương pháp. Nhánh local không được tự mặc định có lưu recognition_history như nhánh dịch vụ.')
h('3.8 Sơ đồ tuần tự nhận diện bằng dịch vụ')
fig('seq_cloud','Hình 3.7 Tuần tự nhận diện dịch vụ và ghi lịch sử','Tác giả vẽ theo identify.py, audd_recognition.py và music_recognition.py.')
p('Cấu hình hiện đọc được đặt recognition mode là audd. Mã nguồn vẫn hỗ trợ acoustid, landmark và hybrid; đường gọi cụ thể phụ thuộc mode và khóa sẵn có. Khi dùng AcoustID, backend tạo fingerprint bằng fpcalc; khi dùng AudD, gửi đoạn audio đã chuẩn bị. Lưu lịch sử là thao tác có xử lý ngoại lệ riêng: lỗi ghi lịch sử được log cảnh báo và không tự biến một kết quả nhận diện hợp lệ thành nhận sai.')
h('3.9 Sơ đồ tuần tự gợi ý và phản hồi')
fig('seq_recommend','Hình 3.8 Tuần tự xếp hạng gợi ý và cập nhật phản hồi','Tác giả vẽ từ recommendations.py và collaborative.py.')
p('API đọc catalog, sở thích và phản hồi; tùy ngữ cảnh có thể dùng hồ sơ ListenBrainz công khai được chỉ định. Các hạt giống được đưa vào phương pháp yêu cầu rồi áp quy tắc nghiệp vụ. Trường algorithm phản ánh nguồn điểm thực tế sau fallback, khác requested_method nếu thiếu bằng chứng. Lượt phản hồi được lưu để ảnh hưởng lần xếp hạng tiếp theo, không phải bước huấn luyện SVD ngay trong request.')
h('3.10 Sơ đồ tuần tự thư viện cá nhân')
fig('seq_library','Hình 3.9 Tuần tự quản lý playlist và yêu thích','Tác giả vẽ theo các router playlists favorites và lớp SupabaseRestClient.')
p('Người dùng thao tác lên playlist của mình; backend xác minh quyền chủ sở hữu và PostgREST tiếp tục thực thi RLS. Luồng đọc, sửa và xóa dùng cùng nguyên tắc. Với các hàm frontend truy cập Supabase trực tiếp, token phiên vẫn quyết định dữ liệu nhìn thấy. Việc có bộ lọc user_id trong giao diện không thay cho chính sách dữ liệu ở máy chủ.')
h('3.11 Sơ đồ tuần tự gợi ý và phát kho nội bộ')
fig('seq_audio','Hình 3.10 Tuần tự khám phá và nghe âm thanh nội bộ','Tác giả vẽ theo audio_content_recommendation.py và endpoint audio-content.')
p('API xác minh mã bài có trong kho, lấy vector nhãn và loại audio trùng đã xuất hiện trong ngữ cảnh, sau đó trả danh sách cùng nhãn giải thích. Luồng âm thanh đi qua endpoint bảo vệ đọc tệp của đúng catalog. Chức năng này hoạt động độc lập với player Spotify và không chứng minh quyền phân phối công khai của mọi tệp nguồn.')
h('3.12 Thiết kế giao diện và xử lý trạng thái')
p('Các trang chính dùng điều hướng chung, thẻ bài và thanh phát. Trang identify tách phương pháp nội bộ và nguồn dịch vụ, hiển thị thời gian và trạng thái. Trang discover cho lưu sở thích, chọn phương pháp và gửi phản hồi; nhánh audio content đưa thêm nhãn giải thích. Library tập hợp playlist, yêu thích và lịch sử; settings hỗ trợ thông tin tài khoản và kết nối cần thiết.')
p('Giao diện phải phân biệt đang nạp, chưa có dữ liệu, không tìm thấy và lỗi dịch vụ. Khi micro bị từ chối quyền, người dùng cần vẫn có cách chọn tệp. Khi mô hình thiếu, trang cần phản ánh chưa sẵn sàng thay vì hiển thị số liệu giả. Khi phát nhạc thất bại, cần kiểm tra phiên, quyền và thiết bị, không tự ghi đó là một lượt nghe thành công.')
note('Hình 3.11 Bố cục các trang chính, có thể ghép ảnh trang chủ, identify, discover và library. Chụp sau khi dữ liệu thật đã nạp; che thông tin tài khoản và khóa.')

h('CHƯƠNG 4 TRIỂN KHAI VÀ KẾT QUẢ THỰC HIỆN',1)
h('4.1 Tổ chức mã nguồn và công nghệ')
p('Frontend dùng Next.js 14.2.15, React 18, TypeScript, Tailwind CSS, TanStack Query, React Hook Form và Zod theo package.json. Backend dùng FastAPI và Pydantic, các service xử lý âm thanh bằng NumPy cùng thư viện mô hình cần thiết. Supabase cung cấp Auth và dữ liệu PostgreSQL; migrations lưu trong thư mục supabase/migrations. FFmpeg và fpcalc là công cụ phụ trợ cho các nhánh giải mã và fingerprint.')
table('Bảng 4.1 Tổ chức source và sản phẩm tương ứng',['Thư mục','Trách nhiệm'],[('frontend/src/app','Trang chức năng và callback xác thực'),('frontend/src/components và src/lib','UI, player, client API và dữ liệu'),('backend/app/routers','API nhận diện, gợi ý và dữ liệu cá nhân'),('backend/app/services','Thuật toán, mô hình và tích hợp dịch vụ'),('backend/tools','Chuẩn bị catalog, lập chỉ mục, huấn luyện, đánh giá'),('backend/data','Audio, dump, checkpoint và artifact dữ liệu mới'),('backend/artifacts','Artifact các phiên thực nghiệm trước'),('backend/tests','Kiểm thử thuật toán API và luồng dữ liệu'),('supabase/migrations','Schema chính sách và hàm cơ sở dữ liệu')],[6.3,9.9])
h('4.2 Các chức năng đã xây dựng')
p('Phần tài khoản đã có đăng ký, đăng nhập, khôi phục và cập nhật mật khẩu, cùng API lấy hồ sơ phiên. Phần nghe nhạc đã có tìm kiếm Spotify, kết nối OAuth và player dùng SDK. Thư viện có CRUD playlist, bài playlist, yêu thích và lịch sử. Các chức năng này có mã triển khai nhưng phiên hoạt động thật vẫn phụ thuộc cấu hình Supabase, Spotify và điều kiện tài khoản của máy demo.')
p('Phần nhận diện có ghi âm hoặc chọn tệp, chọn Landmark, MFCC–DTW, CLAP và so sánh cùng truy vấn. Backend kiểm tra sẵn sàng của công cụ, chỉ mục và mô hình; có danh mục bài tham chiếu để thử trong phạm vi kho. Nhánh dịch vụ hỗ trợ AudD và AcoustID, có API đọc lịch sử. Kho tham chiếu đã được mở rộng lên 800 mục với toàn thời lượng, giúp thử cả đoạn ở giữa và cuối bài thay vì chỉ đầu bài.')
p('Phần gợi ý đã có bốn phương pháp chính trên giao diện và API, mô hình học offline từ ListenBrainz, lưu sở thích và phản hồi, điều kiện loại bài/ nghệ sĩ và cơ chế fallback. Nhánh audio content dùng toàn bộ kho 800 mục để tạo mô tả thể loại, tâm trạng, âm thanh và xếp bài tương tự. Đây là hai đường gợi ý khác nhau: học hành vi và khai thác nội dung audio.')
note('Hình 4.1 Đăng nhập và tài khoản; Hình 4.2 tìm kiếm và player Spotify; Hình 4.3 playlist và yêu thích. Mỗi hình cần chú thích thao tác đã thực hiện và trạng thái kết quả thật.')
h('4.3 Quy trình chuẩn bị và chạy hệ thống')
p('Chuẩn bị cấu hình cục bộ cho frontend và backend, bảo đảm URL, callback và CORS tương thích với địa chỉ sử dụng. Áp migration đúng môi trường, chuẩn bị catalog và chỉ mục, kiểm tra fingerprint hoặc CLAP sẵn sàng trước khi mở trang nhận diện. Nạp checkpoint trước buổi trình diễn để tách thời gian khởi động lạnh khỏi thời gian xử lý truy vấn.')
p('Các đường dẫn cấu hình hiện tại trỏ tới data/vietnamese-modern-800/full/classic-index.npz và classic-evaluation.json; nhánh embedding trỏ tới clap-index.npz và clap-evaluation.json; gợi ý dùng data/recommendation-four-methods/recommender.json. Mode dịch vụ là audd. Các đường dẫn tương đối cần được giải quyết đúng thư mục backend; đây là cấu hình đọc được, không phải bằng chứng tiến trình đang chạy đã nạp lại mọi thay đổi.')
p('Tại frontend chạy npm run dev để phát triển; tại backend chạy máy chủ app.main:app bằng môi trường Python đã cài requirements. Kiểm tra /api/health và các endpoint trạng thái trước demo. Chạy kiểm tra kiểu, test và build ở đúng thư mục dự án khi cần chốt phiên bản. Chi tiết tham số công cụ offline phải lấy từ --help của từng script để dùng đúng phiên bản, tránh sao chép lệnh cũ không còn phù hợp.')
h('4.4 Kết quả thực nghiệm đã có')
p('Lần đánh giá mới xác nhận Landmark dẫn đầu recall trên 120 truy vấn trong kho 800 mục, còn CLAP có recall thấp và nhạy với giảm biên độ. Bộ API 40 truy vấn cũng ưu tiên Landmark về điểm cân bằng trong phạm vi của nó. Các artifact ghi được thời gian, ngưỡng và hash để đối chiếu. Những số liệu này giúp lựa chọn phương pháp mặc định có bằng chứng, đồng thời giữ hai baseline còn lại để nghiên cứu.')
p('Gợi ý ListenBrainz mới cho thấy Hybrid cải thiện so với User-KNN nhưng Item-KNN vẫn nhỉnh hơn về một số chỉ số chính; SVD tăng coverage và cần cải thiện độ đúng. Nhánh audio content cho kết quả cùng thể loại nhiều hơn chọn ngẫu nhiên trên tiêu chí nguồn. Chưa có đánh giá người dùng hoặc kiểm định để khẳng định phương pháp nào luôn hay hơn trong trải nghiệm thực tế.')
p('Kết quả AudD và AcoustID hiện lưu từ bộ nhỏ ngày 21/11. Cần giữ nguyên trạng thái chưa phân xử của 10 lượt metadata và lỗi khóa AcoustID. Không dùng tỷ lệ trên bộ này để quảng bá độ chính xác nhận diện nhạc Việt của phiên bản 800 bài.')
note('Hình 4.4 Màn hình nhận diện matched và not_found; Hình 4.5 so sánh cùng một đoạn giữa ba phương pháp; Hình 4.6 khám phá bốn phương pháp; Hình 4.7 kho nội bộ và nhãn giải thích. Nên chụp đúng id bài, phương pháp và thời điểm đo.')
h('4.5 Kiểm thử chức năng và cách ghi nhận bằng chứng')
p('Source có các bài kiểm thử cho xác thực, thư viện, nhận diện, fingerprint, CLAP, gợi ý cộng tác, so sánh thuật toán và audio content. Tồn tại tệp test cho thấy phạm vi kiểm tra được lập trình, nhưng không đủ để tuyên bố tất cả test đang pass ở phiên bản hiện tại. Báo cáo giữ kết quả định lượng đã có trong artifact và dành phần chốt test chức năng cho lần chạy nghiệm thu có nhật ký.')
table('Bảng 4.2 Kịch bản nghiệm thu và bằng chứng cần lưu',['Kịch bản','Kết quả mong đợi','Bằng chứng bổ sung'],[('Hai tài khoản độc lập','Không đọc sửa thư viện của nhau','Ảnh và phản hồi API đã che token'),('Tệp WAV trong kho','Trả đúng bản ghi và phương pháp','Tệp id thời điểm cùng JSON'),('Bài ngoài kho','Từ chối hoặc ghi nhận nhận nhầm rõ ràng','Danh tính bài và kết quả thô'),('Tệp quá ngắn hoặc sai kiểu','Mã lỗi và thông báo đúng','Ảnh giao diện hoặc log kiểm thử'),('Thiếu model hoặc sai hash','503 và trạng thái chưa sẵn sàng','Log đã loại khóa'),('Thích và bỏ qua bài','Danh sách sau phản hồi tuân thủ quy tắc','Hai ảnh trước sau cùng hồ sơ'),('Chọn bốn phương pháp','requested_method và algorithm rõ ràng','Phản hồi API và danh sách'),('Phát Spotify hoặc audio nội bộ','Player cập nhật đúng trạng thái','Ảnh hoặc video demo thật'),('Build và kiểm thử source','Lệnh hoàn tất trên phiên bản bàn giao','Nhật ký ngày chạy và cấu hình')],[4.1,6.2,5.9])
note('Hình 4.8 Kết quả chạy kiểm thử và build tại phiên bản bàn giao. Chỉ chèn ảnh thật, ghi ngày chạy và số test; không lấy số test từ README của giai đoạn cũ.')
h('4.6 Công việc đang hoàn thiện và các hạn chế')
p('Về dữ liệu, cần bổ sung nghệ sĩ cho các mục thiếu, đối chiếu định danh bản ghi và giấy phép, kiểm tra audio trùng và chất lượng nhãn nguồn. Về nhận diện, cần mở rộng số bài tham gia test, thêm nhiều bài ngoài kho, đo thu âm thực và nghiên cứu giảm thời gian Landmark trên kho lớn. CLAP cần hiệu chỉnh mức âm lượng, đánh giá ngưỡng và xem xét mô hình chuyên fingerprint nếu mục tiêu là cùng bản ghi.')
p('Về gợi ý, cần đo sau các bộ lọc ứng dụng, đối chiếu người dùng Việt, cải thiện bài mới thiếu tương tác và kiểm tra sự đa dạng. SVD hiện chưa vượt baseline Item-KNN nên hướng tiếp là cải thiện biểu diễn và lựa chọn siêu tham số theo validation, thay vì kết luận chỉ vì có AI. Nhãn tâm trạng và nhạc cụ do prompt cần được nghe đối chiếu trên mẫu có nhãn người đánh giá.')
p('Về vận hành, cần kiểm thử đầy đủ OAuth trên máy demo, sự sẵn sàng của mô hình, quyền dữ liệu theo tài khoản, phục hồi khi API ngoài lỗi và tải đồng thời. Các bước này là công việc hoàn thiện; không ghi là đã vận hành công khai hoặc phục vụ số lượng lớn người dùng khi chưa có kết quả đo.')
h('4.7 Lộ trình tiếp theo')
p('Giai đoạn gần nhất là chốt phiên bản dữ liệu và hash, chạy nghiệm thu các luồng chính, chụp ảnh theo danh sách bổ sung, khóa test nhận diện và công bố bảng kết quả theo điều kiện. Sau đó bổ sung phép đo loa–micro với nhiều thiết bị và phòng, kiểm tra hiệu quả sau lọc gợi ý và lấy phản hồi người dùng. Khi mở rộng triển khai, ưu tiên tối ưu chỉ mục, giám sát độ trễ và xác minh quyền sử dụng nội dung trước khi tăng quy mô phục vụ.')
h('KẾT LUẬN',1)
p('Đề tài đã xây dựng hệ thống web tích hợp nhận diện, khám phá âm nhạc và quản lý thư viện cá nhân, đồng thời tổ chức các phương pháp thành những nhánh có thể đối chiếu. Kho 800 mục toàn thời lượng và bộ ListenBrainz độc lập giúp chuyển việc đánh giá từ mô tả giao diện sang các chỉ số tái kiểm tra được. Các thuật toán hiện có gồm Landmark, MFCC–DTW, CLAP, nội dung TF-IDF, User-KNN, Item-KNN, SVD, Hybrid và gợi ý từ nhãn audio.')
p('Trong phạm vi phép đo mới, Landmark là lựa chọn nhận diện hiệu quả nhất về recall; các phương pháp vẫn có lỗi ngoài kho và cần đo thực địa. Hybrid có lợi so với User-KNN nhưng chưa vượt Item-KNN ở mọi chỉ số; CLAP và SVD cần được đánh giá đúng nhiệm vụ. Thành quả của đồ án nằm ở việc tích hợp các luồng, có dữ liệu và bằng chứng đánh giá, cùng cơ chế giải thích giới hạn rõ ràng. Hướng tiếp theo là nâng chất lượng dữ liệu, mở rộng phép đo độc lập và hoàn thiện trải nghiệm trên môi trường sử dụng thật.')

h('TÀI LIỆU THAM KHẢO',1)
refs=[
('Avery Wang (2003). An Industrial Strength Audio Search Algorithm. ISMIR.','https://www.ee.columbia.edu/~dpwe/papers/Wang03-shazam.pdf'),
('librosa. MFCC, tài liệu phiên bản 0.11.0; tham khảo định nghĩa đặc trưng.','https://librosa.org/doc/0.11.0/generated/librosa.feature.mfcc.html'),
('librosa. Dynamic Time Warping, tài liệu 0.11.0, dẫn Fundamentals of Music Processing của Meinard Müller.','https://librosa.org/doc/0.11.0/generated/librosa.sequence.dtw.html'),
('Yusong Wu và cộng sự. Large scale Contrastive Language Audio Pretraining with Feature Fusion and Keyword to Caption Augmentation. arXiv 2211.06687.','https://arxiv.org/abs/2211.06687'),
('LAION. Model card larger_clap_music; checkpoint dùng trong source.','https://huggingface.co/laion/larger_clap_music'),
('scikit-learn. Feature extraction, TF IDF và biểu diễn văn bản.','https://scikit-learn.org/stable/modules/feature_extraction.html#text-feature-extraction'),
('scikit-learn. TruncatedSVD, nguyên lý giảm chiều bằng truncated và randomized SVD.','https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.TruncatedSVD.html'),
('AudD. Music Recognition API Documentation.','https://docs.audd.io/'),
('AcoustID. Web Service Documentation.','https://acoustid.org/webservice'),
('MetaBrainz Foundation. ListenBrainz Data. URL dump và hash cụ thể nằm trong evaluation.json.','https://listenbrainz.org/data/'),
('Supabase. Row Level Security.','https://supabase.com/docs/guides/database/postgres/row-level-security'),
('Spotify for Developers. Web Playback SDK.','https://developer.spotify.com/documentation/web-playback-sdk'),
('Music Discovery Vietnam. Mã nguồn và artifact cục bộ đối chiếu ngày 28/11/2026.','Xem Phụ lục A; đường dẫn tương đối từ thư mục gốc dự án.')]
for i,(title,url) in enumerate(refs,1):p(f'[{i}] {title} {url}')
p('Các nguồn lý thuyết và tài liệu kỹ thuật trực tuyến được đối chiếu ngày 28/11/2026. Những công thức và sơ đồ trong báo cáo do tác giả biên soạn hoặc vẽ lại, có ghi nguồn ngay dưới hình. Bằng chứng về thuật toán thực tế và kết quả của đồ án lấy từ source và artifact [13], không lấy số liệu hiệu năng của nhà cung cấp làm kết quả của hệ thống.')

h('PHỤ LỤC A ĐỐI CHIẾU SOURCE VÀ DỮ LIỆU',1)
h('A.1 Đường dẫn mã nguồn')
table('Bảng A.1 Đối chiếu nội dung với file triển khai',['Nội dung','File trong backend trừ khi ghi khác'],[('Landmark','app/services/landmark_fingerprint.py'),('MFCC DTW','app/services/mfcc_dtw.py'),('CLAP','app/services/audio_embedding.py'),('Nạp và quyết định local','app/services/local_recognition.py'),('API nhận diện','app/routers/identify.py'),('TF IDF','app/services/content_recommendation.py'),('Hồ sơ Hybrid và fallback','app/services/collaborative.py'),('User KNN và SVD suy luận','app/services/recommendation_models.py'),('Huấn luyện gợi ý','tools/train_recommender.py'),('Nhãn âm thanh','tools/build_audio_content_tags.py'),('Gợi ý từ âm thanh','app/services/audio_content_recommendation.py'),('API gợi ý và phát local','app/routers/recommendations.py'),('Phân quyền API','app/core/auth.py và app/core/supabase.py'),('Trang và client','frontend/src/app và frontend/src/lib')],[5.8,10.4])
h('A.2 Artifact được dùng cho các bảng')
for text in ['Bảng 2.2 và quy mô kho: backend/data/vietnamese-modern-800/full/catalog.json. Bản catalog ở thư mục cha có phạm vi đoạn trích khác, không thay thế cho full.', 'Bảng 2.3: backend/data/vietnamese-modern-800/full/classic-evaluation.json và clap-evaluation.json. Tổng hợp: full/comparison.json. Hai báo cáo có cùng manifest_sha256; không ghép với index của lần thử khác.', 'Phép đo qua API 40 truy vấn: backend/data/vietnamese-modern-800/_checks/web-benchmark/summary.json. Không cộng số này vào test full.', 'Bảng 2.4 và 2.5: backend/data/recommendation-four-methods/evaluation.json, khối evaluation. Mô hình phục vụ cùng thư mục là recommender.json; bản backend/artifacts/recommender.json cũ chưa có learned_models.', 'Bảng 2.6: backend/data/vietnamese-modern-800/full/audio-content-evaluation.json; nhãn audio tại full/audio-content-tags.json.', 'Cloud: backend/artifacts/cloud_evaluation_20261121/results.json và acoustid_diagnostic.json. Nguồn âm thanh mở cũ: backend/data/recognition/manifest.json và ATTRIBUTION.md.']:p(text)
h('A.3 Nguồn dataset và truy nguyên')
p('Các URL dưới đây được ghi trong manifest cục bộ để truy nguyên dữ liệu nhập. Thông tin nhãn và giấy phép của từng bản ghi cần được đối chiếu với nguồn phát hành trước khi phân phối; việc có URL dataset không thay cho xác nhận quyền đối với từng tệp audio.')
for slug in sorted({t['slug'] for t in catalog['tracks']}):p('https://www.kaggle.com/datasets/'+slug)
p('Dump ListenBrainz sử dụng: '+evalrec['source_url'])
p('SHA-256 dump: '+evalrec['sha256'])
p('SHA-256 manifest full: '+classic['manifest_sha256'])
p('SHA-256 CLAP bundle: '+clap['bundle_sha256'])
h('A.4 Tái lập kết quả')
p('Chốt source, môi trường thư viện và manifest trước khi chạy. Dùng --help của tools.prepare_open_audio, tools.evaluate_recognition, tools.evaluate_audio_embedding, tools.train_recommender và tools.build_audio_content_tags để lấy tham số đúng phiên bản. Xuất sang thư mục phiên đo mới; lưu cấu hình, hash, thời gian, thiết bị, kết quả từng truy vấn và bảng tổng hợp. Kiểm tra index và ngưỡng cùng phiên trước khi cập nhật đường dẫn phục vụ.')
p('Tách calibration và test theo vị trí cắt và bài ngoài kho độc lập; không thay ngưỡng sau khi xem test rồi tiếp tục gọi kết quả đó là test cuối. Với cloud, xác nhận số yêu cầu dự kiến và hạn mức trước khi chạy, giữ nguyên trạng thái lỗi hoặc cần đối chiếu. Với gợi ý, chỉ tính lịch sử trước mốc dự đoán và loại chính vector người đang chấm khỏi láng giềng. Lưu log kiểm thử giao diện riêng khỏi bảng offline.')
h('PHỤ LỤC B DANH SÁCH HÌNH CẦN BỔ SUNG',1)
p('Các sơ đồ kiến trúc, use case, dữ liệu, bảy luồng tuần tự và công thức đã được chèn trong tài liệu. Các mục dưới đây dành cho biểu đồ kết quả và ảnh chụp thực tế; giữ các ghi chú tại vị trí tương ứng cho tới khi có hình thật.')
table('Bảng B.1 Kế hoạch bổ sung hình',['Vị trí','Nội dung cần thêm','Nguồn hoặc yêu cầu'],[('2.1','Phân bố dataset','full/catalog.json'),('2.2 đến 2.4','Recall FAR điều kiện và độ trễ','classic-evaluation và clap-evaluation cùng phiên'),('2.5','Trạng thái nhận diện cloud','Kết quả cloud có mẫu số rõ ràng'),('2.6','Pipeline dữ liệu ListenBrainz','Chia theo thời gian và validation bên trong train'),('2.7 và 2.8','Chất lượng và độ phủ gợi ý','evaluation mới, sáu phương pháp'),('2.9 và 2.10','Ví dụ audio content và baseline','Nhãn thật và audio-content-evaluation'),('3.11','Bố cục các trang','Ảnh giao diện phiên bản bàn giao'),('4.1 đến 4.3','Tài khoản tìm kiếm player thư viện','Ảnh luồng thật trên máy demo'),('4.4 đến 4.7','Nhận diện so sánh và gợi ý','Cùng đầu vào và phương pháp rõ ràng'),('4.8','Test typecheck và build','Ảnh log chạy mới có ngày và kết quả')],[3,6,7.2])
p('Khi thêm hình, giữ số hình theo chương, chú thích mô tả điều được chứng minh và nguồn bên dưới. Với biểu đồ, ghi đơn vị, mẫu số và phạm vi phép đo. Với ảnh giao diện, che token, email cá nhân và thông tin bí mật trước khi đưa vào bản nộp.')

# Hyperlinks in bibliography remain ordinary URLs for Word auto-linking; update TOC on open.
settings=doc.settings.element
up=OxmlElement('w:updateFields');up.set(qn('w:val'),'true');settings.append(up)
final=OUT/'BaoCao_Music_Discovery_Vietnam_Final_20261129.docx'
doc.save(final)
print(final)
print('paragraphs',len(doc.paragraphs),'tables',len(doc.tables),'figures',len(doc.inline_shapes))
