# Báo cáo Phase 2 — benchmark 4 thuật toán DOA

## Bảng tổng hợp

| Thuật toán | Median error ° | MAE ° | Max error ° | Ca ≤10° % | Ca ≤20° % | Runtime TB ms |
| --- | --- | --- | --- | --- | --- | --- |
| GCC-PHAT | 6.80 | 20.98 | 84.46 | 53.3 | 66.7 | 64.997 |
| SRP-PHAT | 48.00 | 62.27 | 126.00 | 33.3 | 40.0 | 29.209 |
| MUSIC | 5.00 | 22.00 | 108.00 | 66.7 | 73.3 | 17.393 |
| NORMMUSIC | 10.00 | 21.00 | 79.00 | 53.3 | 80.0 | 24.496 |

Số liệu gồm 15 ca chung cho cả 4 thuật toán. Runtime là trung bình 5 lần đo sau 1 lần warm-up cho mỗi estimator/ca.

## Kết luận và vấn đề theo thuật toán

| Thuật toán | Điểm mạnh (rút từ số liệu) | Vấn đề chính gặp phải | Đánh giá tốc độ & độ ổn định |
| --- | --- | --- | --- |
| GCC-PHAT | Sai số thấp ở SNR từ +5 dB; giữ sai số thấp khi góc tách 15°. | Sai số tăng rõ ở SNR ≤0 dB; lệch hơn 10° tại RT60 0.8 s. | Runtime TB khoảng 65 ms; sai số 3.43° lặp ở 7/15 ca. |
| SRP-PHAT | Đạt sai số ≤10° ở góc tách 15°; đạt 10° ở phòng ngủ/trọ. | Sai trên 100° ngay cả ở SNR +5 và +10 dB; sai lớn nhất ở góc tách 180°. | Runtime TB khoảng 29 ms; sai số cao ở nhiều ca SNR dương. |
| MUSIC | Sai số thấp ở RT60 0.8 s và các ca quét góc tách; nhanh nhất trong 4 thuật toán. | Sai lệch lớn ở SNR ≤0 dB; cao nhất trong nhóm tại SNR 0 dB. | Runtime TB khoảng 17 ms; kết quả thay đổi mạnh giữa SNR thấp và các điều kiện còn lại. |
| NORMMUSIC | Có ca sai số thấp hơn MUSIC, nổi bật ở SNR 0 dB; tốt ở góc tách 15°. | Sai lệch tăng ở RT60 0.8 s; lỗi lớn ở phòng hành lang. | Runtime TB khoảng 24 ms; có ngoại lệ runtime cao ở hành lang. |

### So sánh ngắn: MUSIC vs NORMMUSIC

- NORMMUSIC có sai số thấp hơn ở 8/15 ca, cao hơn ở 7/15 ca; MAE tổng thể thấp hơn MUSIC 1.00°.
- Khác biệt tốt nhất: tại SNR 0 dB, NORMMUSIC sai ít hơn 100°.
- Khác biệt tệ nhất: tại phòng hành lang, NORMMUSIC sai nhiều hơn 59°.

## Theo từng yếu tố

### SNR

| SNR dB | Thuật toán | N | Median° | MAE° | Max° | ≤10° % | Runtime ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| -10 | GCC-PHAT | 1 | 84.46 | 84.46 | 84.46 | 0.00 | 46.05 |
| -10 | SRP-PHAT | 1 | 111.00 | 111.00 | 111.00 | 0.00 | 25.63 |
| -10 | MUSIC | 1 | 82.00 | 82.00 | 82.00 | 0.00 | 12.31 |
| -10 | NORMMUSIC | 1 | 79.00 | 79.00 | 79.00 | 0.00 | 12.53 |
| -5 | GCC-PHAT | 1 | 59.05 | 59.05 | 59.05 | 0.00 | 50.65 |
| -5 | SRP-PHAT | 1 | 102.00 | 102.00 | 102.00 | 0.00 | 25.39 |
| -5 | MUSIC | 1 | 66.00 | 66.00 | 66.00 | 0.00 | 19.91 |
| -5 | NORMMUSIC | 1 | 73.00 | 73.00 | 73.00 | 0.00 | 16.06 |
| +0 | GCC-PHAT | 1 | 56.57 | 56.57 | 56.57 | 0.00 | 44.58 |
| +0 | SRP-PHAT | 1 | 110.00 | 110.00 | 110.00 | 0.00 | 20.99 |
| +0 | MUSIC | 1 | 108.00 | 108.00 | 108.00 | 0.00 | 12.19 |
| +0 | NORMMUSIC | 1 | 8.00 | 8.00 | 8.00 | 100.00 | 15.19 |
| +5 | GCC-PHAT | 1 | 3.43 | 3.43 | 3.43 | 100.00 | 50.95 |
| +5 | SRP-PHAT | 1 | 109.00 | 109.00 | 109.00 | 0.00 | 38.01 |
| +5 | MUSIC | 1 | 5.00 | 5.00 | 5.00 | 100.00 | 19.82 |
| +5 | NORMMUSIC | 1 | 4.00 | 4.00 | 4.00 | 100.00 | 15.30 |
| +10 | GCC-PHAT | 1 | 3.43 | 3.43 | 3.43 | 100.00 | 50.17 |
| +10 | SRP-PHAT | 1 | 112.00 | 112.00 | 112.00 | 0.00 | 23.12 |
| +10 | MUSIC | 1 | 3.00 | 3.00 | 3.00 | 100.00 | 13.77 |
| +10 | NORMMUSIC | 1 | 9.00 | 9.00 | 9.00 | 100.00 | 13.47 |
| +15 | GCC-PHAT | 1 | 3.43 | 3.43 | 3.43 | 100.00 | 96.78 |
| +15 | SRP-PHAT | 1 | 17.00 | 17.00 | 17.00 | 0.00 | 30.76 |
| +15 | MUSIC | 1 | 3.00 | 3.00 | 3.00 | 100.00 | 20.39 |
| +15 | NORMMUSIC | 1 | 14.00 | 14.00 | 14.00 | 0.00 | 23.33 |

### RT60

Mức 0.40 s dùng lại ca SNR=5 dB ở nhóm SNR; ba mức còn lại là các ca mới.

| RT60 s | Thuật toán | N | Median° | MAE° | Max° | ≤10° % | Runtime ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.25 | GCC-PHAT | 1 | 3.43 | 3.43 | 3.43 | 100.00 | 90.36 |
| 0.25 | SRP-PHAT | 1 | 5.00 | 5.00 | 5.00 | 100.00 | 33.61 |
| 0.25 | MUSIC | 1 | 11.00 | 11.00 | 11.00 | 0.00 | 19.25 |
| 0.25 | NORMMUSIC | 1 | 10.00 | 10.00 | 10.00 | 100.00 | 20.23 |
| 0.40 | GCC-PHAT | 1 | 3.43 | 3.43 | 3.43 | 100.00 | 50.95 |
| 0.40 | SRP-PHAT | 1 | 109.00 | 109.00 | 109.00 | 0.00 | 38.01 |
| 0.40 | MUSIC | 1 | 5.00 | 5.00 | 5.00 | 100.00 | 19.82 |
| 0.40 | NORMMUSIC | 1 | 4.00 | 4.00 | 4.00 | 100.00 | 15.30 |
| 0.60 | GCC-PHAT | 1 | 3.43 | 3.43 | 3.43 | 100.00 | 49.21 |
| 0.60 | SRP-PHAT | 1 | 45.00 | 45.00 | 45.00 | 0.00 | 29.28 |
| 0.60 | MUSIC | 1 | 26.00 | 26.00 | 26.00 | 0.00 | 16.22 |
| 0.60 | NORMMUSIC | 1 | 13.00 | 13.00 | 13.00 | 0.00 | 17.85 |
| 0.80 | GCC-PHAT | 1 | 15.96 | 15.96 | 15.96 | 0.00 | 102.01 |
| 0.80 | SRP-PHAT | 1 | 48.00 | 48.00 | 48.00 | 0.00 | 36.07 |
| 0.80 | MUSIC | 1 | 5.00 | 5.00 | 5.00 | 100.00 | 21.74 |
| 0.80 | NORMMUSIC | 1 | 17.00 | 17.00 | 17.00 | 0.00 | 22.23 |

### Góc tách hai nguồn

Góc tách 90° dùng lại ca SNR=5 dB ở nhóm SNR.

| Góc tách ° | Thuật toán | N | Median° | MAE° | Max° | ≤10° % | Runtime ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 15 | GCC-PHAT | 1 | 3.43 | 3.43 | 3.43 | 100.00 | 92.16 |
| 15 | SRP-PHAT | 1 | 8.00 | 8.00 | 8.00 | 100.00 | 31.64 |
| 15 | MUSIC | 1 | 2.00 | 2.00 | 2.00 | 100.00 | 18.93 |
| 15 | NORMMUSIC | 1 | 0.00 | 0.00 | 0.00 | 100.00 | 19.96 |
| 45 | GCC-PHAT | 1 | 30.00 | 30.00 | 30.00 | 0.00 | 52.98 |
| 45 | SRP-PHAT | 1 | 10.00 | 10.00 | 10.00 | 100.00 | 26.43 |
| 45 | MUSIC | 1 | 2.00 | 2.00 | 2.00 | 100.00 | 15.84 |
| 45 | NORMMUSIC | 1 | 1.00 | 1.00 | 1.00 | 100.00 | 16.63 |
| 90 | GCC-PHAT | 1 | 3.43 | 3.43 | 3.43 | 100.00 | 50.95 |
| 90 | SRP-PHAT | 1 | 109.00 | 109.00 | 109.00 | 0.00 | 38.01 |
| 90 | MUSIC | 1 | 5.00 | 5.00 | 5.00 | 100.00 | 19.82 |
| 90 | NORMMUSIC | 1 | 4.00 | 4.00 | 4.00 | 100.00 | 15.30 |
| 180 | GCC-PHAT | 1 | 26.31 | 26.31 | 26.31 | 0.00 | 50.58 |
| 180 | SRP-PHAT | 1 | 126.00 | 126.00 | 126.00 | 0.00 | 24.09 |
| 180 | MUSIC | 1 | 1.00 | 1.00 | 1.00 | 100.00 | 14.03 |
| 180 | NORMMUSIC | 1 | 11.00 | 11.00 | 11.00 | 0.00 | 14.40 |

### Loại phòng

Bảng dùng ca SNR=5 dB làm phòng khách đối chứng và 3 ca đổi phòng.

| Loại phòng | Thuật toán | N | Median° | MAE° | Max° | ≤10° % | Runtime ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Phòng dài/hành lang rộng | GCC-PHAT | 1 | 3.43 | 3.43 | 3.43 | 100.00 | 98.49 |
| Phòng dài/hành lang rộng | SRP-PHAT | 1 | 113.00 | 113.00 | 113.00 | 0.00 | 37.38 |
| Phòng dài/hành lang rộng | MUSIC | 1 | 10.00 | 10.00 | 10.00 | 100.00 | 25.62 |
| Phòng dài/hành lang rộng | NORMMUSIC | 1 | 69.00 | 69.00 | 69.00 | 0.00 | 130.22 |
| Phòng họp/lớp | GCC-PHAT | 1 | 11.57 | 11.57 | 11.57 | 0.00 | 50.44 |
| Phòng họp/lớp | SRP-PHAT | 1 | 8.00 | 8.00 | 8.00 | 100.00 | 28.11 |
| Phòng họp/lớp | MUSIC | 1 | 3.00 | 3.00 | 3.00 | 100.00 | 17.54 |
| Phòng họp/lớp | NORMMUSIC | 1 | 2.00 | 2.00 | 2.00 | 100.00 | 16.34 |
| Phòng khách | GCC-PHAT | 1 | 3.43 | 3.43 | 3.43 | 100.00 | 50.95 |
| Phòng khách | SRP-PHAT | 1 | 109.00 | 109.00 | 109.00 | 0.00 | 38.01 |
| Phòng khách | MUSIC | 1 | 5.00 | 5.00 | 5.00 | 100.00 | 19.82 |
| Phòng khách | NORMMUSIC | 1 | 4.00 | 4.00 | 4.00 | 100.00 | 15.30 |
| Phòng ngủ/trọ | GCC-PHAT | 1 | 6.80 | 6.80 | 6.80 | 100.00 | 49.56 |
| Phòng ngủ/trọ | SRP-PHAT | 1 | 10.00 | 10.00 | 10.00 | 100.00 | 27.63 |
| Phòng ngủ/trọ | MUSIC | 1 | 3.00 | 3.00 | 3.00 | 100.00 | 13.31 |
| Phòng ngủ/trọ | NORMMUSIC | 1 | 5.00 | 5.00 | 5.00 | 100.00 | 13.70 |

## Thiết lập đo

- Audio được quét từ `datasets/speech/*.wav` và `datasets/noise/*.wav`, nạp bằng `load_mono_wav`, downmix mono/resample 16 kHz; noise được cắt theo độ dài speech.
- Seed chọn cặp audio: 42. Lựa chọn được cân bằng để mọi file WAV được dùng ít nhất một lần; cùng cặp audio và cùng tín hiệu 4 kênh được đưa cho cả bốn thuật toán trong mỗi ca.
- Mảng 4-mic được đặt ở tâm phòng. Mỗi nguồn được giữ cách tường ít nhất 0.50 m. Điều chỉnh khoảng cách đã áp dụng: `separation_15deg`: noise 2.000->1.812 m; `separation_45deg`: noise 2.000->1.812 m; `room_bedroom`: target 1.500->1.443 m; noise 2.000->1.732 m; `room_hallway`: target 1.500->1.443 m
- `energy_absorption` và `max_order` lấy từ `pra.inverse_sabine` cho RT60 và kích thước của từng ca.
- T30 là kết quả `pra.experimental.measure_rt60(..., decay_db=30)` trên RIR từ nguồn target đến microphone M0; hàm trả về RT60 ngoại suy từ đoạn suy giảm 30 dB.
- Runtime là trung bình 5 lần đo sau 1 lần warm-up. Sai số là góc vòng 360° trong khoảng 0–180°.

### Lưu ý về độ tin cậy số liệu

- Mỗi mức trong các bảng theo yếu tố chỉ có N=1; cặp speech/noise được chọn theo seed, có cặp lặp và cặp khác nhau giữa các mức, nên chưa tách bạch hoàn toàn ảnh hưởng của biến khảo sát và file audio.
- Trong 5 ca dùng `1111.wav` làm speech, SRP-PHAT đều sai trên 100°, kể cả ở SNR +5 và +10 dB; đây là quan sát trên bộ ca này, không xác định nguyên nhân.
- GCC-PHAT có sai số 3.43° lặp ở 7/15 ca; runtime NORMMUSIC đạt 130.22 ms ở phòng hành lang.

## Phụ lục — 15 ca chi tiết

Khoảng cách nguồn dưới đây là khoảng cách thực tế sau khi áp dụng điều kiện cách tường ít nhất 0.50 m.

| Ca | Nhóm | Phòng | Kích thước m | RT60 s | SNR dB | Tách ° | Target az/r | Noise az/r | Absorption | max_order | T30 s | Speech | Noise | GCC-PHAT: azimuth (error, runtime) | SRP-PHAT: azimuth (error, runtime) | MUSIC: azimuth (error, runtime) | NORMMUSIC: azimuth (error, runtime) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| snr_-10dB | Quét SNR | Phòng khách | 6×4.5×3 | 0.40 | -10 | 90 | 60°/1.500m | 150°/2.000m | 0.2789 | 54 | 0.43 | 1111.wav | noise1111.wav | 144° (err 84.46°, 46.051 ms) | 171° (err 111.00°, 25.630 ms) | 142° (err 82.00°, 12.315 ms) | 139° (err 79.00°, 12.533 ms) |
| snr_-5dB | Quét SNR | Phòng khách | 6×4.5×3 | 0.40 | -5 | 90 | 60°/1.500m | 150°/2.000m | 0.2789 | 54 | 0.43 | 2222.wav | noise2222.wav | 119° (err 59.05°, 50.651 ms) | 162° (err 102.00°, 25.387 ms) | 126° (err 66.00°, 19.910 ms) | 133° (err 73.00°, 16.055 ms) |
| snr_+0dB | Quét SNR | Phòng khách | 6×4.5×3 | 0.40 | 0 | 90 | 60°/1.500m | 150°/2.000m | 0.2789 | 54 | 0.43 | 1111.wav | noise3333.wav | 117° (err 56.57°, 44.583 ms) | 170° (err 110.00°, 20.986 ms) | 168° (err 108.00°, 12.191 ms) | 52° (err 8.00°, 15.187 ms) |
| snr_+5dB | Quét SNR | Phòng khách | 6×4.5×3 | 0.40 | 5 | 90 | 60°/1.500m | 150°/2.000m | 0.2789 | 54 | 0.43 | 1111.wav | noise2222.wav | 63° (err 3.43°, 50.946 ms) | 169° (err 109.00°, 38.011 ms) | 65° (err 5.00°, 19.824 ms) | 56° (err 4.00°, 15.304 ms) |
| snr_+10dB | Quét SNR | Phòng khách | 6×4.5×3 | 0.40 | 10 | 90 | 60°/1.500m | 150°/2.000m | 0.2789 | 54 | 0.43 | 1111.wav | noise2222.wav | 63° (err 3.43°, 50.165 ms) | 172° (err 112.00°, 23.124 ms) | 63° (err 3.00°, 13.770 ms) | 51° (err 9.00°, 13.473 ms) |
| snr_+15dB | Quét SNR | Phòng khách | 6×4.5×3 | 0.40 | 15 | 90 | 60°/1.500m | 150°/2.000m | 0.2789 | 54 | 0.43 | 3333.wav | noise3333.wav | 63° (err 3.43°, 96.781 ms) | 43° (err 17.00°, 30.758 ms) | 63° (err 3.00°, 20.394 ms) | 46° (err 14.00°, 23.327 ms) |
| rt60_0.25s | Quét RT60 | Phòng khách | 6×4.5×3 | 0.25 | 5 | 90 | 60°/1.500m | 150°/2.000m | 0.4462 | 34 | 0.24 | 3333.wav | noise1111.wav | 63° (err 3.43°, 90.361 ms) | 55° (err 5.00°, 33.613 ms) | 71° (err 11.00°, 19.245 ms) | 70° (err 10.00°, 20.234 ms) |
| rt60_0.60s | Quét RT60 | Phòng khách | 6×4.5×3 | 0.60 | 5 | 90 | 60°/1.500m | 150°/2.000m | 0.1859 | 82 | 0.67 | 2222.wav | noise3333.wav | 63° (err 3.43°, 49.210 ms) | 15° (err 45.00°, 29.280 ms) | 86° (err 26.00°, 16.224 ms) | 47° (err 13.00°, 17.848 ms) |
| rt60_0.80s | Quét RT60 | Phòng khách | 6×4.5×3 | 0.80 | 5 | 90 | 60°/1.500m | 150°/2.000m | 0.1394 | 109 | 0.93 | 3333.wav | noise2222.wav | 76° (err 15.96°, 102.009 ms) | 12° (err 48.00°, 36.066 ms) | 65° (err 5.00°, 21.737 ms) | 43° (err 17.00°, 22.234 ms) |
| separation_15deg | Quét góc tách | Phòng khách | 6×4.5×3 | 0.40 | 5 | 15 | 60°/1.500m | 75°/1.812m | 0.2789 | 54 | 0.43 | 3333.wav | noise2222.wav | 63° (err 3.43°, 92.157 ms) | 52° (err 8.00°, 31.641 ms) | 62° (err 2.00°, 18.933 ms) | 60° (err 0.00°, 19.962 ms) |
| separation_45deg | Quét góc tách | Phòng khách | 6×4.5×3 | 0.40 | 5 | 45 | 60°/1.500m | 105°/1.812m | 0.2789 | 54 | 0.43 | 2222.wav | noise1111.wav | 90° (err 30.00°, 52.981 ms) | 50° (err 10.00°, 26.425 ms) | 62° (err 2.00°, 15.843 ms) | 61° (err 1.00°, 16.635 ms) |
| separation_180deg | Quét góc tách | Phòng khách | 6×4.5×3 | 0.40 | 5 | 180 | 60°/1.500m | 240°/2.000m | 0.2789 | 54 | 0.43 | 1111.wav | noise1111.wav | 34° (err 26.31°, 50.579 ms) | 186° (err 126.00°, 24.091 ms) | 61° (err 1.00°, 14.034 ms) | 49° (err 11.00°, 14.396 ms) |
| room_bedroom | Đổi phòng | Phòng ngủ/trọ | 4×3.5×2.8 | 0.40 | 5 | 90 | 60°/1.443m | 150°/1.732m | 0.2256 | 62 | 0.40 | 2222.wav | noise3333.wav | 67° (err 6.80°, 49.559 ms) | 50° (err 10.00°, 27.627 ms) | 63° (err 3.00°, 13.311 ms) | 65° (err 5.00°, 13.703 ms) |
| room_meeting | Đổi phòng | Phòng họp/lớp | 8×6×3 | 0.40 | 5 | 90 | 60°/1.500m | 150°/2.000m | 0.3222 | 51 | 0.46 | 2222.wav | noise3333.wav | 72° (err 11.57°, 50.436 ms) | 52° (err 8.00°, 28.111 ms) | 63° (err 3.00°, 17.543 ms) | 62° (err 2.00°, 16.337 ms) |
| room_hallway | Đổi phòng | Phòng dài/hành lang rộng | 10×3.5×3.2 | 0.40 | 5 | 90 | 60°/1.443m | 150°/2.000m | 0.2884 | 58 | 0.62 | 3333.wav | noise1111.wav | 63° (err 3.43°, 98.492 ms) | 173° (err 113.00°, 37.379 ms) | 70° (err 10.00°, 25.618 ms) | 129° (err 69.00°, 130.220 ms) |

Chi tiết đầy đủ: `raw_csv/doa_4algo_results.csv` (60 dòng kết quả estimator/ca).
