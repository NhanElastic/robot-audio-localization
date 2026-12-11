# Đề xuất kiểm soát RT60

**Mục tiêu:** RT60 nhập vào phải là mục tiêu có thể đo lại trong impulse response, không chỉ là con số dùng để tính vật liệu.

## Quy trình đề xuất

| Bước | Thao tác | Ghi nhận |
|---:|---|---|
| 1 | Nhập RT60 mục tiêu, kích thước phòng và sample rate | Cấu hình đầu vào |
| 2 | Dùng `pra.inverse_sabine()` để lấy absorption và `max_order` ban đầu | Giá trị khởi tạo |
| 3 | Chạy impulse ngắn qua cùng room/mic geometry | Room impulse response |
| 4 | Tính Schroeder energy decay curve; fit đoạn −5 đến −35 dB | Độ dốc suy giảm |
| 5 | Ngoại suy `RT60_est = −60 / slope` | T30 ước lượng RT60 |
| 6 | Nếu sai số vượt ngưỡng, tăng/giảm absorption trong giới hạn 0–1 rồi đo lại | Hiệu chuẩn có giới hạn |
| 7 | Dừng khi đạt ngưỡng hoặc hết số vòng; ghi PASS/FAIL | RT60 cuối, sai số, số vòng |

## Ngưỡng đề xuất để leader duyệt

| Chỉ số | Đề xuất ban đầu |
|---|---|
| Sai số RT60 chấp nhận được | ≤ 10% mục tiêu |
| Giới hạn hiệu chuẩn | Tối đa 8 lần đo |
| Tham số thay đổi trong vòng hiệu chuẩn | Chỉ `energy_absorption`; giữ phòng, mic, sample rate và `max_order` cố định |
| Điều kiện không đo được | EDC không có đủ đoạn suy giảm −5 đến −35 dB thì đánh dấu không kết luận, không tự báo PASS |

**Vì sao không chỉ dùng `inverse_sabine()`?** Kết quả hiện tại cho thấy RT60 0.25/0.50/0.75 s tương ứng T30 ước lượng 0.244/0.607/0.953 s. Công thức Sabine là giá trị khởi tạo; cần đo lại response để biết mô phỏng đạt mục tiêu đến đâu.

Đây là **thiết kế đề xuất**, chưa thêm tham số hoặc vòng hiệu chuẩn vào simulator. Trước khi triển khai, leader nên chốt ngưỡng sai số và giới hạn số lần hiệu chuẩn.
