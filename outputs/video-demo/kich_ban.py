"""Kịch bản lời thuyết minh cho video quay màn hình.

'text' là phụ đề hiển thị; 'say' (nếu có) là cách viết để giọng đọc tiếng Việt phát âm đúng hơn.
"""

PHAT_AM = [
    ("Music Discovery Việt Nam", "Miu dích Đít cơ vơ ri Việt Nam"),
    ("Landmark", "Len mác"), ("Shazam", "Sa dam"), ("Spotify", "Sì pót ti phai"),
    ("Supabase", "Su pa bết"), ("Next.js", "Nếch giây ét"), ("FastAPI", "Phát A P I"),
    ("content-based", "con ten bết"), ("MFCC", "em ép xê xê"), ("DTW", "đê tê vê kép"),
    ("CLAP", "cờ láp"), ("mood", "mút"), ("Indie pop", "In đi pốp"), ("playlist", "pờ lây lít"),
    ("website", "quép sai"), ("web", "quép"),
]


def say(text):
    for a, b in PHAT_AM:
        text = text.replace(a, b)
    return text


def canh(ten):
    return [
        ("trang_chu", [
            f"Xin chào, mình là {ten}.",
            "Hôm nay mình giới thiệu Music Discovery Việt Nam, website nhận diện bài hát và gợi ý âm nhạc.",
            "Ngay trên trang chủ, ứng dụng gợi ý những bài hợp gu, dựa trên các bài mình đã thích.",
            "Kéo xuống là bài nổi bật, danh sách chọn nhanh theo nghệ sĩ, và các kệ nhạc theo thể loại.",
        ]),
        ("tim_kiem", [
            "Muốn tìm một bài hát, mình gõ tên vào thanh tìm kiếm.",
            "Kết quả lấy từ danh mục Spotify. Mình có thể phát ngay trên web, thả tim, hoặc thêm vào playlist.",
        ]),
        ("nhan_dien", [
            "Tính năng chính của ứng dụng là nhận diện bài hát.",
            "Mình chọn thuật toán Landmark, nhận diện bằng dấu vân tay âm thanh, giống cách Shazam làm.",
            "Mình có thể thu âm qua micro, hoặc tải lên một đoạn ghi âm. Ở đây mình tải lên đoạn mười giây.",
            "Bấm nhận diện, hệ thống so khớp đoạn này với kho tám trăm bản thu.",
            "Kết quả trả về tên bài hát, kèm điểm khớp và nút tìm bài này trên Spotify.",
            "Ngoài Landmark, mình còn cài đặt MFCC kết hợp DTW, và mô hình AI CLAP để so sánh độ chính xác.",
        ]),
        ("kham_pha", [
            "Tiếp theo là trang Khám phá.",
            "Dựa trên các bài mình đã thích, hệ thống gợi ý theo phương pháp content-based, xếp theo độ tương đồng về nghệ sĩ, thể loại, mood và thẻ nhạc.",
        ]),
        ("thu_vien", [
            "Trong Thư viện, mình quản lý playlist, bài yêu thích và lịch sử nghe.",
            "Dữ liệu lưu trên Supabase, có phân quyền để mỗi tài khoản chỉ thấy dữ liệu của mình.",
        ]),
        ("ket", [
            "Về công nghệ, giao diện dùng Next.js, máy chủ FastAPI xử lý âm thanh, cơ sở dữ liệu là Supabase.",
            "Cảm ơn mọi người đã theo dõi phần giới thiệu của mình.",
        ]),
    ]
