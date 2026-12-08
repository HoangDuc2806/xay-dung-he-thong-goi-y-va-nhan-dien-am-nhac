from PIL import Image, ImageDraw, ImageFont
# Ve lai Hinh 3.7 (activity.png) va Hinh 3.12 (sequence.png). Chay: python draw.py
import os
_LIN='/usr/share/fonts/truetype/liberation/LiberationSans-'
F=_LIN+'Regular.ttf' if os.path.exists(_LIN+'Regular.ttf') else 'C:/Windows/Fonts/arial.ttf'
FB=_LIN+'Bold.ttf' if os.path.exists(_LIN+'Bold.ttf') else 'C:/Windows/Fonts/arialbd.ttf'
OUT=os.path.dirname(os.path.abspath(__file__))
def f(n,b=False): return ImageFont.truetype(FB if b else F,n)
K='#000000'
def text(d,xy,s,n=34,b=False,bg=False):
    if bg:
        bb=d.multiline_textbbox(xy,s,font=f(n,b),anchor='mm',align='center',spacing=8); d.rectangle((bb[0]-6,bb[1]-4,bb[2]+6,bb[3]+4),fill='white')
    d.multiline_text(xy,s,font=f(n,b),fill=K,anchor='mm',align='center',spacing=8)
def rbox(d,c,w,h,s,n=34,b=False,r=22):
    x,y=c; d.rounded_rectangle((x-w/2,y-h/2,x+w/2,y+h/2),r,outline=K,width=3,fill='white'); text(d,c,s,n,b)
def box(d,c,w,h,s,n=34):
    x,y=c; d.rectangle((x-w/2,y-h/2,x+w/2,y+h/2),outline=K,width=3,fill='white'); text(d,c,s,n)
def diamond(d,c,w,h,s,n=30):
    x,y=c; d.polygon([(x,y-h/2),(x+w/2,y),(x,y+h/2),(x-w/2,y)],outline=K,fill='white',width=3); text(d,c,s,n,True)
def arrow(d,pts,dash=False):
    for a,b in zip(pts,pts[1:]):
        if dash:
            import math
            L=math.dist(a,b); n=int(L//18)
            for i in range(n):
                if i%2==0:
                    t0,t1=i/n,(i+1)/n
                    d.line([(a[0]+(b[0]-a[0])*t0,a[1]+(b[1]-a[1])*t0),(a[0]+(b[0]-a[0])*t1,a[1]+(b[1]-a[1])*t1)],fill=K,width=3)
        else: d.line([a,b],fill=K,width=3)
    (x1,y1),(x2,y2)=pts[-2],pts[-1]
    import math; ang=math.atan2(y2-y1,x2-x1); s=16
    d.polygon([(x2,y2),(x2-s*math.cos(ang-0.45),y2-s*math.sin(ang-0.45)),(x2-s*math.cos(ang+0.45),y2-s*math.sin(ang+0.45))],fill=K)

# ---------- activity ----------
W,H=1700,1600
im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
cx=430; bw=640
rbox(d,(cx,80),bw,90,'Mở trang Khám phá',34,True)
arrow(d,[(cx,125),(cx,195)])
diamond(d,(cx,270),660,150,'Có bài hạt giống\ntừ mục yêu thích?')
arrow(d,[(cx+330,270),(1000,270)]); text(d,(880,240),'Chưa có',28)
box(d,(1310,270),620,110,'Hướng dẫn lưu bài yêu thích')
arrow(d,[(cx,345),(cx,415)]); text(d,(cx+40,380),'Có',28)
rbox(d,(cx,470),bw,100,'Tra bài hạt giống trong catalog\n(tên bài và nghệ sĩ)',32)
arrow(d,[(cx,520),(cx,580)])
diamond(d,(cx,655),660,150,'Bài hạt giống\ncó trong catalog?')
arrow(d,[(cx,730),(cx,800)]); text(d,(cx+40,765),'Có',28)
rbox(d,(cx,870),bw,130,'Xếp hạng content-based trên catalog\n(TF-IDF và độ tương đồng cosine\ntheo nghệ sĩ, album, thể loại, tâm trạng, thẻ)',28)
arrow(d,[(cx,935),(cx,1005)])
rbox(d,(cx,1065),bw,110,'Tìm từng bài trên Spotify,\nkhớp tên bài và nghệ sĩ',32)
arrow(d,[(cx+330,655),(1310,655),(1310,800)]); text(d,(880,625),'Không có',28)
rbox(d,(1310,860),620,110,'Tìm ứng viên trên Spotify\ntheo nghệ sĩ chính',32)
arrow(d,[(1310,915),(1310,1005)])
rbox(d,(1310,1065),620,110,'Chấm điểm nghệ sĩ, cộng tác viên\nvà album trùng với bài hạt giống',30)
arrow(d,[(cx,1120),(cx,1230)])
arrow(d,[(1310,1120),(1310,1175),(cx+120,1175),(cx+120,1230)])
rbox(d,(cx,1290),bw,110,'Loại bài đã thích, đã nghe, trùng tên;\nlấy tối đa 10 bài',30)
arrow(d,[(cx,1345),(cx,1415)])
rbox(d,(cx,1475),bw,100,'Hiển thị danh sách kèm lý do gợi ý',32,True)
im.save(os.path.join(OUT,'activity.png'))

# ---------- sequence ----------
W,H=2060,1900
im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
xs=[170,640,1080,1490,1880]; names=['Người nghe','Trang Khám phá','Thư viện cá nhân','Backend gợi ý\n(catalog)','Spotify']
for x,nm in zip(xs,names):
    rbox(d,(x,80),330,110,nm,32,True)
    y=140
    while y<1840: d.line([(x,y),(x,y+18)],fill=K,width=3); y+=36
def msg(i,j,y,s,dash=False,n=29):
    a,b=xs[i],xs[j]; arrow(d,[(a,y),(b+(-6 if b>a else 6),y)],dash); text(d,((a+b)/2,y-28),s,n,bg=True)
y=220
msg(0,1,y,'Mở trang Khám phá'); y+=110
msg(1,2,y,'Đọc bài đã thích, lịch sử nghe'); y+=100
msg(2,1,y,'Bài hạt giống, bài đã biết',True); y+=110
msg(1,3,y,'POST /metadata/search (tên bài, nghệ sĩ)'); y+=100
msg(3,1,y,'Mã bài hạt giống trong catalog',True); y+=110
msg(1,3,y,'GET /similar/{id}?method=content_based'); y+=100
msg(3,1,y,'Bài tương tự (TF-IDF, cosine) kèm lý do',True); y+=110
msg(1,4,y,'Tìm từng bài theo spotify_search_query'); y+=100
msg(4,1,y,'Kết quả bài hát Spotify',True); y+=60
rbox(d,(xs[1],y+85),560,150,'Khớp tên bài và nghệ sĩ\nLoại bài đã biết, trùng tên\nLấy tối đa 10 bài',30); y+=210
# alt frame
top=y; d.rectangle((60,top,2020,top+250),outline=K,width=3)
d.rectangle((60,top,520,top+50),outline=K,width=3,fill='#eeeeee'); text(d,(290,top+25),'alt: không có trong catalog',26,True)
msg(1,4,top+120,'Tìm ứng viên theo nghệ sĩ chính',False,28)
msg(4,1,top+210,'Bài của nghệ sĩ; chấm điểm nghệ sĩ, cộng tác viên, album',True,26)
y=top+340
msg(1,0,y,'Hiển thị gợi ý kèm lý do',True)
im=im.crop((0,0,W,y+80)); im.save(os.path.join(OUT,'sequence.png'))
