# Phản xạ âm — `max_order`

Giữ nguyên phòng, vị trí nguồn và `energy_absorption=0.3`; chỉ thay `max_order`.

| `max_order` | Độ dài response (mẫu) | Tổng năng lượng | Năng lượng sau direct + 20 ms | Tỷ lệ năng lượng đuôi |
|---:|---:|---:|---:|---:|
| 0 | 410 | 1.7636 | 0 | 0% |
| 1 | 766 | 2.9849 | 0.0329 | 1.10% |
| 3 | 1,510 | 4.5130 | 0.8168 | 18.10% |
| 10 | 4,122 | 6.0547 | 2.3635 | 39.04% |

**Đọc nhanh:** tăng bậc phản xạ làm response dài hơn và tăng năng lượng đuôi, phù hợp với mục đích mô phỏng thêm phản xạ. Năng lượng là giá trị tương đối trong cùng phép thử.

Số liệu đầy đủ: [`raw_csv/05_reflection_order.csv`](./raw_csv/05_reflection_order.csv).
