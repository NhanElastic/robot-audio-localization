# DOA simulator — các ca thử

12 ca gồm baseline, 3 edge case và 8 ca random (seed `20261211`). Góc sai số là khoảng cách góc ngắn nhất giữa góc thật và góc MUSIC. Tất cả ca đều chạy hết.

| Ca | Phòng (m) | RT60 (s) | Target (° / m) | Nhiễu (° / m) | SNR đặt / đo (dB) | MUSIC (° / sai số °) |
|---|---|---:|---:|---:|---:|---:|
| B00 baseline | 8 × 6 × 3 | 0.50 | 45 / 1.50 | 100 / 2.00 | 5 / 5 | 52 / 7 |
| E01 góc vòng, SNR thấp | 5 × 4.5 × 2.6 | 0.25 | 355 / 1.35 | 10 / 1.65 | −5 / −5 | 16 / 21 |
| E02 nguồn đối hướng | 10 × 8 × 3.5 | 0.75 | 45 / 2.00 | 225 / 1.40 | 15 / 15 | 48 / 3 |
| E03 hai nguồn gần nhau | 7 × 5.5 × 2.8 | 0.50 | 125 / 0.75 | 140 / 1.90 | −10 / −10 | 140 / 15 |
| R01 random | 5 × 4.5 × 2.6 | 0.75 | 100.05 / 1.79 | 130.05 / 0.72 | 15 / 15 | 115 / 14.95 |
| R02 random | 10 × 8 × 3.5 | 0.25 | 322.93 / 0.70 | 337.93 / 2.62 | 15 / 15 | 324 / 1.07 |
| R03 random | 7 × 5.5 × 2.8 | 0.50 | 291.40 / 1.71 | 336.40 / 1.51 | 10 / 10 | 295 / 3.60 |
| R04 random | 7 × 5.5 × 2.8 | 0.75 | 19.66 / 1.65 | 64.66 / 2.13 | −10 / −10 | 64 / 44.34 |
| R05 random | 10 × 8 × 3.5 | 0.40 | 290.08 / 2.59 | 110.08 / 1.22 | 0 / 0 | 110 / 179.92 |
| R06 random | 8 × 6 × 3 | 0.25 | 268.93 / 1.25 | 283.93 / 2.32 | −10 / −10 | 281 / 12.07 |
| R07 random | 5 × 4.5 × 2.6 | 0.40 | 156.84 / 1.22 | 171.84 / 0.83 | 0 / 0 | 163 / 6.16 |
| R08 random | 7 × 5.5 × 2.8 | 0.40 | 207.13 / 2.02 | 282.13 / 1.23 | 5 / 5 | 254 / 46.87 |

**Đọc nhanh:** R05 gần như chọn hướng nguồn nhiễu thay vì target. Ở E03 cũng vậy: MUSIC trả 140°, đúng hướng nhiễu, khi target ở 125° và SNR là −10 dB. Đây là các ca mô phỏng một nguồn mục tiêu cộng một nguồn nhiễu; chưa phải kết quả phần cứng.

Các tham số mic, thời gian chạy và số mẫu có trong [`raw_csv/01_randomized_doa_scenarios.csv`](./raw_csv/01_randomized_doa_scenarios.csv).
