# Music Discovery Vietnam

Hệ thống **nhận diện nhạc** và **gợi ý nhạc** cho người nghe Việt Nam (đồ án tốt nghiệp).

- **Nhận diện:** landmark fingerprint, MFCC + DTW, Chromaprint/AcoustID, AudD và audio embedding (CLAP).
- **Gợi ý:** content-based (TF-IDF + cosine trên nghệ sĩ, album, thể loại, mood, thẻ nhạc) là phương pháp chính, kết hợp hybrid với dữ liệu lượt nghe (ListenBrainz).
- **Phát nhạc:** Spotify Web Playback SDK. Spotify chỉ dùng để tìm, hiển thị và phát bài; việc xếp hạng gợi ý chạy trên kho nhạc của dự án.

## Công nghệ

| Phần | Công nghệ |
|---|---|
| Backend | FastAPI, Python 3.12, SQLAlchemy, Alembic |
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS |
| Dữ liệu và đăng nhập | Supabase (PostgreSQL, Auth, RLS) |
| Dữ liệu nhạc | MusicBrainz, ListenBrainz, Spotify Web API |

## Cấu trúc thư mục

```
backend/     FastAPI: app/ (routers, services), tools/ (đánh giá, huấn luyện), tests/, artifacts/
frontend/    Next.js: src/app (trang), src/components, src/lib
supabase/    migrations/ (schema, RLS) và seeds/ (dữ liệu mẫu)
docs/        Hướng dẫn chi tiết từng giai đoạn
outputs/     Kết quả đánh giá nhận diện 800 bài và kho nhạc tổng hợp
```

## Chạy thử

Cần Python 3.12, Node.js 18 trở lên và một project Supabase (chạy các file trong `supabase/migrations` theo thứ tự).

**Backend**
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # macOS/Linux: cp .env.example .env, rồi điền giá trị
uvicorn app.main:app --reload --port 8000
```
API: http://localhost:8000/docs

**Frontend**
```bash
cd frontend
copy .env.example .env.local      # macOS/Linux: cp .env.example .env.local, rồi điền giá trị
npm install
npm run dev
```
Mở http://localhost:3000

Không bao giờ commit `.env`, `.env.local` hay `service_role` key. Chỉ commit các file `.env.example`.

## Kiểm thử

```bash
cd backend && pytest
cd frontend && npm run typecheck && npm test
```

## Dữ liệu và mô hình nặng

`backend/data/` (âm thanh, chỉ mục, môi trường Python) không nằm trong repo. Tạo lại bằng các script trong `backend/tools/`, ví dụ `setup_audio_embedding.py`, `train_recommender.py` và `evaluate_recognition.py`. Một số tính năng cần cài thêm `requirements-audio-ai.txt` (PyTorch, CLAP).

## Tài liệu

Hướng dẫn cấu hình Supabase, Spotify, nhận diện và gợi ý theo từng giai đoạn: [docs/HUONG_DAN_CHI_TIET.md](docs/HUONG_DAN_CHI_TIET.md).
