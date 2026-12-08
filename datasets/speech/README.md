# Thêm file giọng nói

Đặt bản ghi giọng nói của bạn tại `datasets/speech/target.wav`.

- Nên ghi một người nói, không bật lọc khử nhiễu hoặc hiệu ứng âm thanh.
- WAV mono là tốt nhất; WAV stereo sẽ được trộn về mono.
- Có thể dùng sample rate bất kỳ; chương trình tự đổi về 16 kHz.
- Chọn đoạn nói rõ ràng, dài ít nhất 0.5 giây và tránh bị rè/clipping.

Trong mô phỏng, đây là tín hiệu của một nguồn âm đặt tại góc và khoảng cách
được khai báo trong `experiments/phase1_baseline/main.py`. Không đưa bản ghi
4-mic của ReSpeaker vào đây; simulator sẽ tự tạo tín hiệu 4 kênh.

Chạy demo từ thư mục gốc của project bằng PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m experiments.phase1_baseline.main
```
