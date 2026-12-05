# Đánh giá nhận diện trên 800 mục trong kho

Đã chạy cả ba thuật toán trên cùng 810 đoạn WAV sạch, mỗi đoạn dài 8 giây. 800 mục tương ứng 796 bản thu khác nhau theo SHA-256. 10 đoạn bổ sung lấy từ các bản thu ngoài kho. Vị trí trích được chọn bằng hạt giống cố định. Tất cả lượt đều đi qua API so sánh nội bộ với ngưỡng đang cấu hình.

## Ma trận phát hiện bài trong kho

TP là lượt có bài trong kho và thuật toán trả tên bất kỳ. FN là lượt trong kho bị bỏ sót. FP là lượt ngoài kho bị gán tên. TN là lượt ngoài kho được từ chối. Bảng tiếp theo kiểm tra tên thực sự trả về.

| Phương pháp | TP | FN | FP | TN |
|---|---:|---:|---:|---:|
| Landmark | 797 | 3 | 2 | 8 |
| MFCC + DTW | 793 | 7 | 2 | 8 |
| CLAP | 203 | 597 | 1 | 9 |

### Landmark

| Dự đoán | Thực tế trong kho (800) | Thực tế ngoài kho (10) |
|---|---:|---:|
| Positive · trả tên | TP = 797 | FP = 2 |
| Negative · từ chối | FN = 3 | TN = 8 |

### MFCC + DTW

| Dự đoán | Thực tế trong kho (800) | Thực tế ngoài kho (10) |
|---|---:|---:|
| Positive · trả tên | TP = 793 | FP = 2 |
| Negative · từ chối | FN = 7 | TN = 8 |

### CLAP

| Dự đoán | Thực tế trong kho (800) | Thực tế ngoài kho (10) |
|---|---:|---:|
| Positive · trả tên | TP = 203 | FP = 1 |
| Negative · từ chối | FN = 597 | TN = 9 |

## Nhận đúng bản thu và thời gian xử lý

| Phương pháp | Đúng bản thu / 800 | Trả sai bản thu trong kho | Precision | Recall | Điểm cân bằng | Trung vị | P95 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Landmark | 781 | 16 | 97.7% | 97.6% | 88.8% | 1.89 s | 4.26 s |
| MFCC + DTW | 788 | 5 | 99.1% | 98.5% | 89.2% | 8.28 s | 11.72 s |
| CLAP | 181 | 22 | 88.7% | 22.6% | 56.3% | 1.47 s | 1.83 s |

Precision tính trên mọi lượt thuật toán trả tên. Recall tính trên 800 lượt trong kho. Điểm cân bằng là trung bình của Recall đúng bản thu và tỷ lệ từ chối đúng bài ngoài kho. Hai mã kho có âm thanh giống hệt nhau được tính là cùng bản thu. Số lượt đúng chính xác mã kho có trong summary.json.

Tổng thời gian API có trung vị 12.07 giây, P95 17.34 giây và tối đa 251.43 giây. 2/810 lượt API vượt 30 giây. Khi cộng 8 giây thu, có 2/810 lượt vượt mốc này. Lượt đầu mất 251.43 giây. P95 các lượt sau là 17.31 giây. Phép đo chưa tính độ trễ trình duyệt và mạng.

Mỗi mục chỉ có một đoạn thử. Đoạn trích trực tiếp đo khả năng nhận đúng bản thu gốc. Phát điện thoại qua loa và thu lại bằng micro cần một phép đo riêng. Kho có cả những bài đã dùng để hiệu chỉnh ngưỡng trước đây. Mười bản ngoài kho cho độ phân giải 10 điểm phần trăm mỗi lần báo nhầm.

## Nhận đúng bản thu theo thể loại

| Thể loại | Mục đã thử | Landmark | MFCC + DTW | CLAP |
|---|---:|---:|---:|---:|
| ballad | 100 | 96 | 99 | 32 |
| nhac_tre | 277 | 277 | 275 | 52 |
| pop | 54 | 50 | 52 | 12 |
| rap | 267 | 262 | 262 | 57 |
| rnb | 102 | 96 | 100 | 28 |
