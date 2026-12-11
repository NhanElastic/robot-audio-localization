# Xác minh hình học microphone

## Mảng đang cấu hình trong demo

| Thuộc tính | Đo được | Ý nghĩa |
|---|---:|---|
| Số microphone | 4 | Đúng yêu cầu Phase 1 |
| Tọa độ Z | 0 m ở cả 4 mic | Nằm trên cùng mặt phẳng |
| Tâm hình học XY | (0, 0) m | Được đặt tại tâm mảng |
| Bán kính | 0.035 m (3.5 cm) | Bốn mic nằm cùng khoảng cách tới tâm |
| Khoảng cách giữa mic kề nhau | 0.0495 m (4.95 cm) | Bốn cạnh của hình thoi |
| Khoảng cách giữa mic đối diện | 0.0700 m (7.00 cm) | Hai đường chéo của hình thoi |
| Rank hình học XY | 2 | Có baseline theo hai chiều; phù hợp DOA 2D |

## Kiểm tra biên

| Trường hợp | Kết quả | Giải thích |
|---|---|---|
| Mảng demo, phẳng và có hai chiều | PASS | Constructor chấp nhận |
| Mảng phẳng đã xoay/đổi kích thước | PASS | Tọa độ cấu hình được |
| Mic thẳng hàng | CẦN LƯU Ý | Constructor chấp nhận; rank 1 gây mơ hồ hướng |
| Bốn mic trùng vị trí | CẦN LƯU Ý | Constructor chấp nhận; rank 0, không có baseline |
| Mảng không phẳng | PASS | Bị từ chối |
| 8 mic | PASS | Bị từ chối vì Phase 1 yêu cầu đúng 4 mic |
| Mic vượt ra khỏi phòng | PASS | Bị từ chối |

**Kết luận:** tọa độ hiện có tạo thành mảng phẳng 2D hợp lệ về mặt toán học. Tuy nhiên, code chưa từ chối hình học suy biến. Đây cũng **chưa phải xác minh vị trí thật của ReSpeaker**: tọa độ trong `main.py` được ghi là giả định, chưa có phép đo hoặc sơ đồ phần cứng/channel mapping để đối chiếu.

Chi tiết: [`raw_csv/09_geometry_metrics.csv`](./raw_csv/09_geometry_metrics.csv) và [`raw_csv/02_geometry_edge_cases.csv`](./raw_csv/02_geometry_edge_cases.csv).
