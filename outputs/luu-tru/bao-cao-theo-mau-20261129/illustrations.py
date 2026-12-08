from pathlib import Path
import json,math,wave,textwrap
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent/'figures';OUT.mkdir(exist_ok=True)
def font(n,bold=False):return ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if bold else 'arial.ttf'),n)
def make(w=1800,h=1000):
    im=Image.new('RGB',(w,h),'white');return im,ImageDraw.Draw(im)
def text(d,xy,s,n=32,anchor='mm',bold=False):d.multiline_text(xy,s,font=font(n,bold),fill='#17212b',anchor=anchor,align='center',spacing=9)
def save(im,name):im.save(OUT/(name+'.png'));return name
def box(d,rect,s,n=31):
    d.rounded_rectangle(rect,radius=16,fill='#eff3f6',outline='#334d65',width=3)
    text(d,((rect[0]+rect[2])/2,(rect[1]+rect[3])/2),s,n)
def arrow(d,a,b):
    d.line((a,b),fill='#405d78',width=4);angle=math.atan2(b[1]-a[1],b[0]-a[0]);r=20
    d.polygon([b,(b[0]-r*math.cos(angle-.5),b[1]-r*math.sin(angle-.5)),(b[0]-r*math.cos(angle+.5),b[1]-r*math.sin(angle+.5))],fill='#405d78')
def flow(name,labels,note='',cols=3):
    rows=math.ceil(len(labels)/cols);w=1800;h=100+rows*300
    im,d=make(w,h)
    coords=[]
    for i,s in enumerate(labels):
        row,logical=divmod(i,cols);col=logical if row%2==0 else cols-1-logical
        x=65+col*590;y=55+row*280
        box(d,(x,y,x+480,y+170),'\n'.join(textwrap.wrap(s,25)),33);coords.append((x,y))
        if logical:
            if row%2==0:arrow(d,(x-110,y+85),(x,y+85))
            else:arrow(d,(x+590,y+85),(x+480,y+85))
        elif i:arrow(d,(x+240,y-110),(x+240,y))
    if note:text(d,(w/2,h-40),note,29)
    return save(im,name)
def bars(name,labels,series,series_labels,title,unit='',maximum=None):
    im,d=make(1800,1040);text(d,(900,55),title,38,bold=True)
    x0,y0,x1,y1=180,170,1690,810
    maximum=maximum or max(max(a) for a in series)*1.2
    colors=['#355d80','#8cabc3','#c29a54','#9ca8b3']
    for k in range(6):
        y=y1-(y1-y0)*k/5;d.line((x0,y,x1,y),fill='#dce1e5',width=2)
        text(d,(x0-20,y),f'{maximum*k/5:.2f}'.rstrip('0').rstrip('.'),27,anchor='rm')
    d.line((x0,y0,x0,y1,x1,y1),fill='#425261',width=3)
    bw=min(130,(x1-x0)/(len(labels)*(len(series)+1.4)))
    for i,l in enumerate(labels):
        center=x0+(i+.5)*(x1-x0)/len(labels)
        for j,vals in enumerate(series):
            a=center+(j-(len(series)-1)/2)*bw*1.12;v=vals[i];y=y1-v/maximum*(y1-y0)
            d.rectangle((a-bw/2,y,a+bw/2,y1),fill=colors[j])
            text(d,(a,y-26),f'{v:.4f}' if maximum<=1.5 else f'{v:.1f}',27)
        text(d,(center,y1+45),'\n'.join(textwrap.wrap(l,17)),29)
    for j,l in enumerate(series_labels):
        xx=170+j*440;d.rectangle((xx,950,xx+35,977),fill=colors[j]);text(d,(xx+50,964),l,28,anchor='lm')
    if unit:text(d,(65,130),unit,26,anchor='lm')
    return save(im,name)

def make_all():
    flow('web_layers',['Trình duyệt hiển thị giao diện','FastAPI xử lý yêu cầu','Dữ liệu và dịch vụ tích hợp','Phản hồi JSON và trạng thái','Cập nhật thành phần React','Người dùng tiếp tục thao tác'],'Sơ đồ nguyên lý ứng dụng web trong đồ án')
    flow('component_tree',['Bố cục ứng dụng','Điều hướng và trạng thái phiên','Trang tìm kiếm hoặc khám phá','Thẻ bài hát dùng lại','Hành động thích và phát','Thanh player dùng chung'],'Minh họa thành phần giao diện không phải ảnh chụp sản phẩm')
    flow('api_lifecycle',['Nhận yêu cầu HTTP','Xác minh token khi cần','Kiểm tra kiểu và giới hạn','Gọi service nghiệp vụ','Đọc ghi theo quyền người dùng','Trả JSON hoặc mã lỗi'],'Nguyên lý kiểm tra nhiều lớp ở API')
    flow('auth_principle',['Đăng nhập Supabase Auth','Nhận phiên và access token','Gửi token tới API bảo vệ','Xác minh danh tính người dùng','Truy vấn với token của phiên','RLS kiểm soát từng dòng'],'Xác thực danh tính và phân quyền dữ liệu là hai bước riêng')
    flow('audio_pipeline',['Audio đầu vào','Giải mã và đổi số kênh','Chuẩn hóa WAV PCM','Tạo phổ hoặc đặc trưng','Tra chỉ mục tham chiếu','Chấp nhận hoặc từ chối'],'Tổng quan bài toán nhận diện cùng bản ghi')
    flow('mfcc_pipeline',['Tín hiệu và chia khung','Nhân cửa sổ Hann','FFT và phổ công suất','40 bộ lọc Mel','Log năng lượng và DCT','13 hệ số C1 đến C13'],'Theo các bước trong mfcc_dtw.py')
    flow('clap_pipeline',['Audio và chia cửa sổ','Chuẩn hóa theo bộ xử lý','Biểu diễn log Mel','Audio encoder đã học sẵn','Projection và chuẩn hóa L2','Cosine với các vector kho'],'Đồ án dùng checkpoint sẵn có không fine tune')
    flow('metadata_pipeline',['Metadata từng bài','Tập token theo trường','TF nhị phân và IDF','Chuẩn hóa vector L2','So cosine với hạt giống','Xếp hạng các ứng viên'],'Ví dụ token artist album genres moods và language')
    flow('svd_pipeline',['Ma trận lượt nghe','Log một cộng số lượt','Chuẩn hóa từng người nghe','Phép chiếu ngẫu nhiên','Phân rã hạng thấp','Vector bài và vector gu'],'Học từ tương tác độc lập với tín hiệu âm thanh')
    flow('hybrid_pipeline',['Hồ sơ hạt giống','Điểm hành vi cộng đồng','Điểm tương đồng nội dung','Chuẩn hóa từng nguồn điểm','Kết hợp có trọng số','Lọc và trả nhánh thực tế'],'Hệ số được chọn ở validation trước khi đánh giá test')
    flow('tag_pipeline',['Audio tham chiếu','Vector CLAP của audio','Prompt thể loại tâm trạng âm thanh','Độ gần audio với prompt','Trọng số nhãn theo nhóm','Gợi ý và nhãn giải thích'],'Nhãn suy luận cần phân biệt với nhãn do con người xác nhận')
    flow('offline_serving',['Manifest và dữ liệu gốc','Lập chỉ mục hoặc học mô hình','Hiệu chỉnh và đánh giá','Lưu hash và phiên bản','Nạp artifact vào API','Suy luận khi có truy vấn'],'Tách tác vụ offline khỏi thời gian xử lý yêu cầu web')
    flow('listenbrainz_pipeline',['Dump ListenBrainz','Làm sạch định danh','Chọn mẫu từ dữ liệu train','Chia theo thời gian','Validation nằm trong train','Huấn luyện và đánh giá test'],'Không dùng lịch sử sau mốc dự đoán làm hạt giống')
    im,d=make(1800,740)
    for row,items in enumerate([['Kho 800 mục WAV','Nhận diện và gợi ý audio','Độ đúng bản ghi hoặc thể loại'],['Lượt nghe ListenBrainz','Học gu từ tương tác','Chất lượng thứ hạng gợi ý']]):
        for col,item in enumerate(items):
            x=65+col*590;y=55+row*280;box(d,(x,y,x+480,y+170),'\n'.join(textwrap.wrap(item,25)),33)
            if col:arrow(d,(x-110,y+85),(x,y+85))
    text(d,(900,690),'Hai dataset có vai trò và nhãn đánh giá khác nhau',29);save(im,'dataset_roles')
    flow('decision_flow',['Âm thanh đủ điều kiện','Mô hình và chỉ mục sẵn sàng','Tìm ứng viên tốt nhất','Kiểm tra ngưỡng riêng','Matched nếu đủ bằng chứng','Not found nếu dưới ngưỡng'],'Lỗi công cụ hoặc đầu vào phải trả mã lỗi riêng')
    flow('test_plan',['Chốt manifest và hash','Khóa calibration và validation','Sinh truy vấn độc lập','Chạy các phương pháp','Giữ kết quả từng lượt','Tổng hợp và phân tích lỗi'],'Không điều chỉnh ngưỡng dựa trên kết quả test cuối')
    flow('app_features',['Tài khoản và phiên','Tìm kiếm và nghe nhạc','Nhận diện và so sánh','Khám phá và phản hồi','Playlist và yêu thích','Lịch sử và thiết lập'],'Các nhóm chức năng theo mã nguồn Music Discovery Vietnam')
    flow('data_version',['Tệp nguồn và xuất xứ','Manifest có SHA 256','Chỉ mục tham chiếu tương ứng','Ngưỡng cùng phiên dữ liệu','Đường dẫn cấu hình phục vụ','Kiểm tra sẵn sàng trước demo'],'Không ghép chỉ mục mới với báo cáo ngưỡng cũ')

    cat=json.loads((ROOT/'backend/data/vietnamese-modern-800/full/catalog.json').read_text(encoding='utf8'))
    tracks=cat['tracks']
    from collections import Counter
    genres=Counter(t['genre'] for t in tracks)
    labels=['Ballad','Nhạc trẻ','Pop','Rap','R&B']
    bars('genre_counts',labels,[[genres[k] for k in ['ballad','nhac_tre','pop','rap','rnb']]],['Số mục'],'Phân bố nhãn nguồn của kho 800 mục','Số mục',320)
    groups=Counter(t['slug'].split('/')[0] for t in tracks)
    bars('source_counts',list(groups),[list(groups.values())],['Số mục'],'Nguồn phân phối được ghi trong manifest','Số mục',500)
    durations=np.array([t['duration_seconds']/60 for t in tracks])
    bins=[0,3,4,5,6,14];cnt=np.histogram(durations,bins)[0]
    bars('duration_counts',['Dưới 3','3 đến 4','4 đến 5','5 đến 6','6 đến 14'],[cnt.tolist()],['Số mục'],'Phân bố thời lượng bản ghi tham chiếu','Phút và số mục',max(cnt)*1.2)
    c=json.loads((ROOT/'backend/data/vietnamese-modern-800/full/classic-evaluation.json').read_text(encoding='utf8'))['results']
    a=json.loads((ROOT/'backend/data/vietnamese-modern-800/full/clap-evaluation.json').read_text(encoding='utf8'))['results']['audio_embedding']
    vals=[c['landmark'],c['mfcc_dtw'],a]
    bars('recognition_rates',['Landmark','MFCC DTW','CLAP'],[[v['known_recall'] for v in vals],[v['unknown_false_accept_rate'] for v in vals]],['Recall trong kho','Nhận nhầm ngoài kho'],'Kết quả nhận diện trên test của kho full','Tỷ lệ',1)
    bars('recognition_latency',['Landmark','MFCC DTW','CLAP'],[[v['latency_ms_p50'] for v in vals],[v['latency_ms_p95'] for v in vals]],['p50','p95'],'Thời gian xử lý truy vấn trong phép đo offline','Mili giây',16000)
    bars('recognition_conditions',['Sạch','Biên độ 0,3','Nhiễu 10 dB','Nhiễu 0 dB'],[[v['conditions'][key]['known_recall'] for key in ['clean','gain_03','noise_10db','noise_0db']] for v in vals],['Landmark','MFCC DTW','CLAP'],'Recall trong kho theo điều kiện âm thanh','Tỷ lệ',1)
    r=json.loads((ROOT/'backend/data/recommendation-four-methods/evaluation.json').read_text(encoding='utf8'))['evaluation']
    keys=['content_based','hybrid','ai_based','popularity_baseline']
    bars('recommendation_scores',['TF IDF','Hybrid','SVD','Phổ biến'],[[r[k]['recall@10'] for k in keys],[r[k]['ndcg@10'] for k in keys]],['Recall@10','nDCG@10'],'Các phương pháp gợi ý trong phạm vi báo cáo','Giá trị',.18)
    bars('recommendation_coverage',['TF IDF','Hybrid','SVD','Phổ biến'],[[r[k]['catalog_coverage'] for k in keys]],['Coverage'],'Độ phủ catalog trong cùng phép đo gợi ý','Tỷ lệ',1)
    bars('audio_content_score',['Audio content','Ngẫu nhiên'],[[.333166,.268231]],['Precision@10'],'Mức nhất quán thể loại của gợi ý âm thanh','Giá trị',.4)

    # Real source audio illustrations, never synthetic evaluation results.
    audio=ROOT/'backend/data/vietnamese-modern-800/full'/tracks[0]['file']
    with wave.open(str(audio),'rb') as w:
        fs=w.getframerate();w.setpos(20*fs);samples=np.frombuffer(w.readframes(8*fs),dtype='<i2').astype(float)/32768
    im,d=make(1800,760);text(d,(900,50),'Dạng sóng đoạn âm thanh tham chiếu 8 giây',37,bold=True)
    x0,x1,y0,y1=140,1710,130,610
    for j in range(5):
        y=y0+(y1-y0)*j/4;d.line((x0,y,x1,y),fill='#e4e8eb',width=2);text(d,(x0-25,y),str(round(1-j*.5,1)),25,anchor='rm')
    dec=samples[::max(1,len(samples)//1550)]
    d.line([(x0+i*(x1-x0)/(len(dec)-1),(y0+y1)/2-v*(y1-y0)/2) for i,v in enumerate(dec)],fill='#345e80',width=2)
    for j in range(9):text(d,(x0+j*(x1-x0)/8,y1+35),str(j),27)
    text(d,(900,710),'Thời gian giây • biên độ chuẩn hóa',28);save(im,'waveform')
    n=1024;hop=128
    frames=np.lib.stride_tricks.sliding_window_view(samples,n)[::hop]*np.hanning(n)
    spec=np.abs(np.fft.rfft(frames,axis=1))**2
    db=10*np.log10(np.maximum(spec,1e-10));db=np.clip((db-db.max()+70)/70,0,1)
    mx=int(5000*n/fs);arr=np.flipud(db[:,:mx].T)
    rgb=np.stack([255*np.maximum(arr-.25,0)/.75,210*arr,255*(1-arr)*.65+20],axis=-1).clip(0,255).astype('uint8')
    im,d=make(1800,950);text(d,(900,50),'Phổ thời gian tần số của cùng đoạn âm thanh',37,bold=True)
    im.paste(Image.fromarray(rgb).resize((1480,650)),(190,130))
    for j in range(6):text(d,(165,780-j*130),str(j*1000),27,anchor='rm')
    for j in range(9):text(d,(190+j*1480/8,820),str(j),27)
    text(d,(900,900),'Thời gian giây • tần số Hz • màu biểu thị năng lượng tương đối',28);save(im,'spectrogram')
    im,d=make(1800,900);text(d,(900,50),'Các đỉnh phổ và cặp mốc tần số thời gian',36,bold=True)
    im.paste(Image.fromarray(rgb).resize((1480,600)),(190,120))
    points=[]
    for timeidx in range(10,min(len(frames),590),32):
        row=spec[timeidx,:mx];inds=np.argpartition(row,-3)[-3:]
        for ind in inds:
            x=190+timeidx/(len(frames)-1)*1480;y=720-ind/mx*600;points.append((x,y));d.ellipse((x-7,y-7,x+7,y+7),fill='white',outline='black',width=2)
    for i in range(0,min(24,len(points)-5),3):d.line((points[i],points[i+4]),fill='#fafafa',width=3)
    text(d,(900,820),'Minh họa nguyên lý ghép đỉnh; không phải toàn bộ chỉ mục Landmark',28);save(im,'landmark_peaks')
    # Schematic numerical examples.
    im,d=make(1800,950);text(d,(900,60),'Ví dụ căn chỉnh truy vấn với một phần bản tham chiếu',36,bold=True)
    for row in range(8):
        for col in range(15):
            val=abs(col-row-3);tone=int(245-min(val,9)*17);d.rectangle((240+col*85,150+row*75,325+col*85,225+row*75),fill=(tone,tone,min(255,tone+15)),outline='white',width=2)
    path=[(282+(r+3)*85,187+r*75) for r in range(8)];d.line(path,fill='#a23232',width=7)
    for xy in path:d.ellipse((xy[0]-9,xy[1]-9,xy[0]+9,xy[1]+9),fill='#a23232')
    text(d,(900,845),'Ma trận chi phí minh họa • đường đỏ là một đường căn chỉnh',29);save(im,'dtw_example')
    im,d=make(1800,900);text(d,(900,60),'Độ tương đồng cosine giữa các vector',38,bold=True)
    origin=(380,680)
    for end,lab in [((1450,290),'Vector bài tham chiếu'),((1340,190),'Vector truy vấn gần'),((570,160),'Vector khác hướng')]:
        arrow(d,origin,end);text(d,(end[0],end[1]-45),lab,29)
    text(d,(1000,760),'Cosine gần 1 khi hướng gần nhau; không phải xác suất đúng',30);save(im,'cosine_example')
    im,d=make(1800,820);text(d,(900,50),'Tách dữ liệu theo thời gian và vai trò từng tập',38,bold=True)
    rects=[(160,200,790,390,'Train học mô hình'),(790,200,1160,390,'Validation'),(1160,200,1670,390,'Test báo cáo')]
    for x0,y0,x1,y1,lab in rects:box(d,(x0,y0,x1,y1),lab,32)
    arrow(d,(160,530),(1670,530));text(d,(900,590),'Thời gian tăng dần',31)
    text(d,(900,700),'Validation là phần giữ lại phía cuối train; test không dùng để chọn ngưỡng',29);save(im,'temporal_split')
    return tracks[0]['title']

if __name__=='__main__':print(make_all())
