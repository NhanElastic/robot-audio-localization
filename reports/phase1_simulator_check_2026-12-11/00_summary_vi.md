# Kiểm tra simulator — tóm tắt

- **12 ca DOA:** sai số góc trung vị **13.51°**, lớn nhất **179.92°**.
- **Hình học:** mảng cấu hình có rank 2; code vẫn nhận mảng mic thẳng hàng hoặc trùng vị trí.
- **SNR:** khớp mức đặt từ **−10 đến 20 dB**, cả khi trộn 1–3 nguồn nhiễu.
- **RT60:** đề xuất quy trình hiệu chuẩn T30 riêng; chưa thay đổi code.
- Đây là kiểm tra mô phỏng, chưa xác minh phần cứng hoặc phòng thật.
- **Không sửa code thiết kế/kiểm chứng.** Dữ liệu đầy đủ nằm trong [`raw_csv/`](./raw_csv/).

| Checklist | Báo cáo |
|---|---|
| DOA simulator và ca ngẫu nhiên | [01_doa_scenarios.md](./01_doa_scenarios.md) |
| Hình học microphone | [02_geometry.md](./02_geometry.md) |
| Sample rate và đồng bộ kênh | [03_sample_rate_channels.md](./03_sample_rate_channels.md) |
| Direct sound | [04_direct_sound.md](./04_direct_sound.md) |
| Phản xạ — `max_order` | [05_reflections.md](./05_reflections.md) |
| Hấp thụ — `energy_absorption` | [06_absorption.md](./06_absorption.md) |
| RT60 | [07_rt60.md](./07_rt60.md) |
| Thiết kế kiểm soát RT60 | [09_rt60_control_design.md](./09_rt60_control_design.md) |
| Mixing và SNR | [08_snr.md](./08_snr.md) |
