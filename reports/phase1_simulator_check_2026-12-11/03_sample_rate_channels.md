# Sample rate và kênh

| Kiểm tra | Đầu vào | Sau khi nạp/mô phỏng | Kết quả |
|---|---|---|---|
| Speech | 48 kHz, stereo | Mono 16 kHz, 34,646 mẫu (2.165 s) | PASS |
| PCAFETER | 16 kHz, mono | Mono 16 kHz, 160,000 mẫu (10 s) | PASS |
| Nhiễu sau khi cắt | 16 kHz, mono | 16 kHz, 34,646 mẫu | PASS |
| Target sau mô phỏng | 16 kHz | 4 kênh, 58,290 mẫu | PASS |
| Nhiễu sau mô phỏng | 16 kHz | 4 kênh, 58,256 mẫu | PASS |
| Sau khi trộn | 16 kHz | 4 kênh, 58,290 mẫu | PASS |
| Estimator nhận audio 48 kHz | 48 kHz | Bị từ chối do không khớp array 16 kHz | PASS |

**Đọc nhanh:** các kênh trong mỗi output có cùng số mẫu và cùng sample rate. Target và nhiễu dài khác nhau 34 mẫu sau mô phỏng do đường truyền; mixer đệm phần ngắn hơn trước khi cộng. Độ trễ âm học giữa mic là có chủ đích, không phải lệch đồng hồ.

Chi tiết: [`raw_csv/03_sample_rate_and_channels.csv`](./raw_csv/03_sample_rate_and_channels.csv).
