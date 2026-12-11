# Direct sound

So sánh thời điểm truyền âm tính từ khoảng cách hình học với vị trí peak của impulse ở từng mic. Các khoảng dưới đây là min–max trên 4 mic.

| Góc nguồn / khoảng cách | Truyền âm hình học (mẫu) | Peak đo được (mẫu) | Độ trễ thừa (mẫu) | Sai số còn lại sau khi trừ 40 mẫu |
|---|---:|---:|---:|---:|
| 0° / 1.0 m | 45.015–48.280 | 85–88 | 39.720–40.324 | ≤ 0.324 mẫu |
| 45° / 1.5 m | 68.826–71.135 | 109–111 | 39.865–40.174 | ≤ 0.174 mẫu |
| 225° / 2.0 m | 92.147–94.456 | 132–134 | 39.544–39.853 | ≤ 0.456 mẫu |

**Đọc nhanh:** các kênh đều có offset chung khoảng 40 mẫu (2.5 ms); sau khi trừ offset, peak khớp thời gian truyền hình học trong khoảng nửa mẫu. Báo cáo ghi nhận hiện tượng, chưa kết luận nguyên nhân của offset.

Số liệu từng mic: [`raw_csv/04_direct_sound.csv`](./raw_csv/04_direct_sound.csv).
