# Benchmark 4 thuật toán — Top 30% STFT

## 1. Bảng so sánh tổng quan: Cũ (gốc) vs Mới (Top 30% + 300–2500 Hz)

Δ = mới − cũ; với tỷ lệ phần trăm, Δ tính theo điểm phần trăm.

| Thuật toán | Median° (cũ → mới; Δ) | MAE° (cũ → mới; Δ) | Max° (cũ → mới; Δ) | ≤10° % (cũ → mới; Δ) | ≤20° % (cũ → mới; Δ) | Runtime TB ms (cũ → mới; Δ) |
| --- | --- | --- | --- | --- | --- | --- |
| GCC-PHAT | 6.80 → 30.00 (+23.20) | 20.98 → 41.85 (+20.87) | 84.46 → 146.57 (+62.10) | 53.3% → 0.0% (-53.3 pp) | 66.7% → 46.7% (-20.0 pp) | 65.00 → 7.09 (-57.90) |
| SRP-PHAT | 48.00 → 8.00 (-40.00) | 62.27 → 24.53 (-37.73) | 126.00 → 83.00 (-43.00) | 33.3% → 60.0% (+26.7 pp) | 40.0% → 73.3% (+33.3 pp) | 29.21 → 19.39 (-9.82) |
| MUSIC | 5.00 → 5.00 (+0.00) | 22.00 → 23.40 (+1.40) | 108.00 → 106.00 (-2.00) | 66.7% → 66.7% (+0.0 pp) | 73.3% → 73.3% (+0.0 pp) | 17.39 → 12.04 (-5.36) |
| NORMMUSIC | 10.00 → 6.00 (-4.00) | 21.00 → 14.80 (-6.20) | 79.00 → 80.00 (+1.00) | 53.3% → 86.7% (+33.3 pp) | 80.0% → 86.7% (+6.7 pp) | 24.50 → 12.43 (-12.06) |

## 2. Kết luận & vấn đề còn lại

| Thuật toán | Thay đổi nổi bật (tốt hơn / tệ hơn) | Vấn đề còn tồn tại |
| --- | --- | --- |
| GCC-PHAT | MAE tăng dù sai số giảm ở 2/15 ca. | Còn 8 ca >20°; lớn nhất ở `separation_180deg`. |
| SRP-PHAT | MAE giảm; sai số giảm ở 12/15 ca. | Còn 4 ca >20°; lớn nhất ở `snr_-10dB`. |
| MUSIC | MAE tăng dù sai số giảm ở 6/15 ca. | Còn 4 ca >20°; lớn nhất ở `snr_+0dB`. |
| NORMMUSIC | MAE giảm; sai số giảm ở 8/15 ca. | Còn 2 ca >20°; lớn nhất ở `snr_-10dB`. |

## 3. So sánh nhanh theo nhóm yếu tố

### (a) Nhóm SNR trong 6 ca quét

| Thuật toán | SNR ≤0 dB: MAE cũ → mới (°) | SNR ≥5 dB: MAE cũ → mới (°) |
| --- | --- | --- |
| GCC-PHAT | 66.69 → 75.00 (+8.31) | 3.43 → 28.86 (+25.42) |
| SRP-PHAT | 107.67 → 77.00 (-30.67) | 79.33 → 8.33 (-71.00) |
| MUSIC | 85.33 → 88.67 (+3.33) | 3.67 → 3.00 (-0.67) |
| NORMMUSIC | 53.33 → 53.67 (+0.33) | 9.00 → 2.33 (-6.67) |

### (b) Theo RT60

RT60=0.40 s dùng ca `snr_+5dB`, cùng quy ước với báo cáo cũ.

| Thuật toán | 0.25 s: MAE cũ → mới (°) | 0.40 s: MAE cũ → mới (°) | 0.60 s: MAE cũ → mới (°) | 0.80 s: MAE cũ → mới (°) |
| --- | --- | --- | --- | --- |
| GCC-PHAT | 3.43 → 15.96 (+12.53) | 3.43 → 56.57 (+53.13) | 3.43 → 15.00 (+11.57) | 15.96 → 30.00 (+14.04) |
| SRP-PHAT | 5.00 → 5.00 (+0.00) | 109.00 → 17.00 (-92.00) | 45.00 → 3.00 (-42.00) | 48.00 → 2.00 (-46.00) |
| MUSIC | 11.00 → 5.00 (-6.00) | 5.00 → 4.00 (-1.00) | 26.00 → 28.00 (+2.00) | 5.00 → 6.00 (+1.00) |
| NORMMUSIC | 10.00 → 7.00 (-3.00) | 4.00 → 2.00 (-2.00) | 13.00 → 6.00 (-7.00) | 17.00 → 5.00 (-12.00) |

## 4. Ghi chú ngắn

- Bản cũ dùng dải tần mặc định và không lọc khung; bản mới dùng 300–2500 Hz và giữ Top 30% khung STFT.
- SRP-PHAT, MUSIC và NORMMUSIC nhận phổ STFT trong dải đã chọn, chỉ giữ các khung được xếp hạng năng lượng cao nhất.
- GCC-PHAT tính framewise trên cùng chỉ số STFT; nếu TDOA không xác định, dùng nhánh dự phòng nối khung đã chọn bằng inverse STFT rồi chạy estimator miền thời gian.
- Dùng lại 15 cặp file/thông số trong CSV cũ (seed chọn cặp: 42); runtime mới gồm tiền xử lý, 1 warm-up + 5 lần đo. Với speech `1111.wav`, SRP-PHAT còn lỗi >100° ở 0/5 ca (bản cũ: 5/5).

## 5. Bảng đối chiếu 15 ca (gọn)

| Ca | SNR | RT60 | Speech/Noise | GCC-PHAT (cũ→mới°) | SRP-PHAT (cũ→mới°) | MUSIC (cũ→mới°) | NORMMUSIC (cũ→mới°) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| snr_-10dB | -10 | 0.40 | 1111.wav / noise1111.wav | 84.46 → 75.00 | 111.00 → 83.00 | 82.00 → 90.00 | 79.00 → 80.00 |
| snr_-5dB | -5 | 0.40 | 2222.wav / noise2222.wav | 59.05 → 75.00 | 102.00 → 74.00 | 66.00 → 70.00 | 73.00 → 73.00 |
| snr_+0dB | +0 | 0.40 | 1111.wav / noise3333.wav | 56.57 → 75.00 | 110.00 → 74.00 | 108.00 → 106.00 | 8.00 → 8.00 |
| snr_+5dB | +5 | 0.40 | 1111.wav / noise2222.wav | 3.43 → 56.57 | 109.00 → 17.00 | 5.00 → 4.00 | 4.00 → 2.00 |
| snr_+10dB | +10 | 0.40 | 1111.wav / noise2222.wav | 3.43 → 15.00 | 112.00 → 2.00 | 3.00 → 3.00 | 9.00 → 1.00 |
| snr_+15dB | +15 | 0.40 | 3333.wav / noise3333.wav | 3.43 → 15.00 | 17.00 → 6.00 | 3.00 → 2.00 | 14.00 → 4.00 |
| rt60_0.25s | +5 | 0.25 | 3333.wav / noise1111.wav | 3.43 → 15.96 | 5.00 → 5.00 | 11.00 → 5.00 | 10.00 → 7.00 |
| rt60_0.60s | +5 | 0.60 | 2222.wav / noise3333.wav | 3.43 → 15.00 | 45.00 → 3.00 | 26.00 → 28.00 | 13.00 → 6.00 |
| rt60_0.80s | +5 | 0.80 | 3333.wav / noise2222.wav | 15.96 → 30.00 | 48.00 → 2.00 | 5.00 → 6.00 | 17.00 → 5.00 |
| separation_15deg | +5 | 0.40 | 3333.wav / noise2222.wav | 3.43 → 15.00 | 8.00 → 2.00 | 2.00 → 1.00 | 0.00 → 2.00 |
| separation_45deg | +5 | 0.40 | 2222.wav / noise1111.wav | 30.00 → 15.00 | 10.00 → 5.00 | 2.00 → 3.00 | 1.00 → 5.00 |
| separation_180deg | +5 | 0.40 | 1111.wav / noise1111.wav | 26.31 → 146.57 | 126.00 → 10.00 | 1.00 → 1.00 | 11.00 → 4.00 |
| room_bedroom | +5 | 0.40 | 2222.wav / noise3333.wav | 6.80 → 30.00 | 10.00 → 66.00 | 3.00 → 19.00 | 5.00 → 10.00 |
| room_meeting | +5 | 0.40 | 2222.wav / noise3333.wav | 11.57 → 18.69 | 8.00 → 11.00 | 3.00 → 4.00 | 2.00 → 6.00 |
| room_hallway | +5 | 0.40 | 3333.wav / noise1111.wav | 3.43 → 30.00 | 113.00 → 8.00 | 10.00 → 9.00 | 69.00 → 9.00 |

Chi tiết từng estimator/ca: [`raw_csv/doa_4algo_top30_results.csv`](../raw_csv/doa_4algo_top30_results.csv).
