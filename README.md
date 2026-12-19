# Music Discovery Vietnam

> **Đồ án tốt nghiệp:** Xây dựng hệ thống nghe nhạc thông minh tích hợp nhận diện âm thanh và gợi ý nhạc
>
> | | |
> |---|---|
> | Sinh viên | Hoàng Văn Hoàng Đức (MSSV 2251220024) |
> | Giảng viên hướng dẫn | Nguyễn Năng Hùng Vân |
> | Trường / Khoa | Trường đại học Kiến Trúc Đà Nẵng, khoa CNTT |
> | Năm | 2026 |

Ứng dụng web **nghe nhạc thông minh** kết hợp **nhận diện bài hát từ âm thanh** và **gợi ý nhạc dựa trên nội dung** (content-based).

![CI](https://github.com/HoangDuc2806/xay-dung-he-thong-goi-y-va-nhan-dien-am-nhac/actions/workflows/ci.yml/badge.svg)

## Ảnh chụp giao diện

<!-- Chép ảnh vào docs/images/ rồi bỏ dấu chú thích ở các dòng dưới. -->
<!-- ![Trang Nhận diện](docs/images/nhan-dien.png) -->
<!-- ![Trang Khám phá](docs/images/kham-pha.png) -->

## Chức năng

- **Tài khoản và thư viện cá nhân:** đăng ký, đăng nhập (Supabase Auth); playlist, yêu thích và lịch sử nghe, được bảo vệ bằng Row Level Security.
- **Tìm kiếm và phát nhạc:** tìm bài qua Spotify Web API, phát bằng Spotify Web Playback SDK (cần tài khoản Spotify Premium).
- **Nhận diện bài hát:** ghi âm hoặc tải tệp lên, chọn một trong ba phương pháp tự cài đặt hoặc so sánh cả ba trên cùng đoạn âm thanh:
  - **Landmark fingerprint** (kiểu Shazam): nhanh, bền với nhiễu.
  - **MFCC + subsequence DTW:** chính xác nhưng chậm hơn.
  - **CLAP embedding:** độ chính xác thấp, dùng để so sánh.
  - Có thể gắn thêm dịch vụ ngoài AudD hoặc AcoustID qua biến môi trường (tùy chọn).
- **Gợi ý nhạc content-based (trang Khám phá):** lấy bài Spotify yêu thích gần nhất làm hạt giống, tìm bài tương tự trong danh mục gợi ý bằng **TF-IDF + cosine** trên nghệ sĩ, album, thể loại, mood, thẻ nhạc và ngôn ngữ, rồi tìm từng bài trên Spotify để phát. Mỗi bài có dòng lý do. Nếu bài hạt giống chưa có trong danh mục, hệ thống xếp theo nghệ sĩ, cộng tác viên và album.
- **Gợi ý từ âm thanh (thực nghiệm):** gắn nhãn thể loại, mood và âm sắc bằng CLAP rồi so cosine (`backend/tools/build_audio_content_tags.py`).
- **Chống lạm dụng:** tìm kiếm Spotify công khai có giới hạn tốc độ theo IP và cache kết quả 5 phút.

## Kết quả thực nghiệm

Kho tham chiếu gồm 800 tệp WAV (796 bản thu phân biệt, khoảng 57 giờ) từ các bộ dữ liệu nhạc Việt công khai trên Kaggle.

| Phương pháp | Tỷ lệ nhận đúng (800 đoạn sạch) |
|---|---|
| MFCC + DTW | 98,50% |
| Landmark | 97,63% (trung vị 1,89 giây) |
| CLAP | 22,63% |

Gợi ý từ đặc trưng âm thanh đạt Precision@10 = 33,32% (796 truy vấn, tiêu chí cùng thể loại). Số liệu chi tiết nằm trong `outputs/recognition-full-800/`.

## Công nghệ

| Phần | Công nghệ |
|---|---|
| Backend | FastAPI, Python 3.12, NumPy; PyTorch, Transformers và SciPy cho CLAP (tùy chọn) |
| Frontend | Next.js 14 (App Router), React, TypeScript, Tailwind CSS |
| Dữ liệu và đăng nhập | Supabase (PostgreSQL, Auth, RLS) |
| Nhạc | Spotify Web API và Web Playback SDK |
| CI | GitHub Actions (pytest, typecheck, vitest, next build) |

## Cấu trúc thư mục

```
backend/
  app/core/         cấu hình, xác thực, xử lý lỗi, giới hạn tốc độ và cache
  app/routers/      API: identify, recommendations, spotify, favorites, playlists, history...
  app/services/     landmark_fingerprint, mfcc_dtw, audio_embedding, local_recognition,
                    content_recommendation (TF-IDF), audio_content_recommendation
  tools/            đánh giá, benchmark và tạo nhãn âm thanh
  tests/            pytest
  artifacts/        kết quả đánh giá đã lưu
frontend/src/       app (trang), components, lib (API client, gợi ý Spotify)
supabase/           migrations (schema, RLS) và seeds
docs/               tài liệu lịch sử các giai đoạn đầu
outputs/            kết quả nhận diện 800 bài và kho nhạc tổng hợp
.github/workflows/  CI
```

## Cài đặt và chạy

Yêu cầu: Python 3.12, Node.js 18 trở lên, một project Supabase và một ứng dụng Spotify Developer.

1. **Supabase:** chạy các tệp trong `supabase/migrations` theo thứ tự ngày (SQL Editor hoặc Supabase CLI). Bật Email Auth và thêm `http://localhost:3000/auth/callback` vào Redirect URLs.
2. **Backend**
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   copy .env.example .env.local      # macOS/Linux: cp .env.example .env.local (backend đọc .env.local), rồi điền giá trị
   uvicorn app.main:app --reload --port 8000
   ```
   Tài liệu API: http://localhost:8000/docs. Muốn dùng CLAP, cài thêm `requirements-audio-ai.txt` và chạy `python -m tools.setup_audio_embedding --download`.
3. **Frontend**
   ```bash
   cd frontend
   copy .env.example .env.local      # macOS/Linux: cp .env.example .env.local, rồi điền giá trị
   npm install
   npm run dev
   ```
   Mở http://localhost:3000. Dùng cùng một tên máy (`localhost` hoặc `127.0.0.1`) cho `NEXT_PUBLIC_API_URL`, Redirect URI của Spotify và Redirect URLs của Supabase.

Không commit `.env`, `.env.local`, khóa `service_role` hay `SPOTIFY_CLIENT_SECRET`. Chỉ commit các tệp `.env.example`.

### Biến môi trường tùy chọn của backend

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `SPOTIFY_SEARCH_RATE_LIMIT_PER_MINUTE` | `120` | Số yêu cầu tìm kiếm Spotify mỗi phút cho mỗi IP (`0` là tắt) |
| `RATE_LIMIT_TRUST_FORWARDED_FOR` | `false` | Đặt `true` chỉ khi backend chạy sau reverse proxy đáng tin cậy |

## Kiểm thử

```bash
cd backend && pytest
cd frontend && npm run typecheck && npm test
```

GitHub Actions chạy các bước trên (kèm `next build`) cho mỗi lần push lên `main`, `dev` và mỗi pull request.

## Dữ liệu không nằm trong repo

Âm thanh, chỉ mục và mô hình nặng (`backend/data/`) không được đưa lên git. Quyền sử dụng từng tệp âm thanh cần được đối chiếu với nguồn phát hành trước khi phân phối lại.

## Giới hạn

- Phép thử nhận diện chính dùng đoạn WAV sạch, chưa bao quát bản thu qua loa và micro; mẫu ngoài kho chỉ có 10 đoạn.
- Danh mục gợi ý có 2.000 bài, phần lớn là nhạc quốc tế; nhiều bài Việt phải dùng cách xếp hạng dự phòng theo nghệ sĩ.
- Chưa có khảo sát người nghe; đánh giá gợi ý mới dựa trên tiêu chí cùng thể loại.
- AcoustID chưa có kết quả hợp lệ trong phép thử dịch vụ.
- Spotify ở chế độ phát triển chỉ cho một số ít người dùng đã được thêm tên, và phát nhạc cần tài khoản Premium.

## Tài liệu

Các hướng dẫn cấu hình theo từng giai đoạn đầu của dự án: [docs/HUONG_DAN_CHI_TIET.md](docs/HUONG_DAN_CHI_TIET.md) (tài liệu lịch sử).
