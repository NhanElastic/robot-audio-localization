# Mixing và SNR

SNR đo trên tín hiệu target và phần nhiễu còn lại sau khi trộn. Sai số là trị tuyệt đối giữa SNR đo và mức yêu cầu.

| SNR đặt (dB) | SNR đo (dB) | Sai số (dB) | Kết quả |
|---:|---:|---:|---|
| −10 | −10.000 | < 0.001 | PASS |
| −5 | −5.000 | < 0.001 | PASS |
| 0 | 0.000 | < 0.001 | PASS |
| 5 | 5.000 | < 0.001 | PASS |
| 10 | 10.000 | < 0.001 | PASS |
| 15 | 15.000 | < 0.001 | PASS |
| 20 | 20.000 | < 0.001 | PASS |

**Đọc nhanh:** `mix_target_with_interference()` đặt đúng tỷ lệ công suất ở cả mức target yếu hơn và mạnh hơn nhiễu. Các ca thiếu nhiễu, nhiễu công suất 0 và sai số kênh đều bị từ chối.

## Nhiều nguồn nhiễu cùng lúc

| Nguồn nhiễu có hướng | Nhiễu nền 4 kênh | SNR đặt (dB) | SNR đo sau trộn (dB) | Kết quả |
|---:|---|---:|---:|---|
| 1 | Không | 5 | 5.000 | PASS |
| 2 | Không | 5 | 5.000 | PASS |
| 3 | Không | 5 | 5.000 | PASS |
| 1 | Có, Gaussian tổng hợp | 5 | 5.000 | PASS |

**Lưu ý:** các ca 2–3 nguồn phát lại cùng đoạn PCAFETER ở nhiều hướng để kiểm tra tổng công suất nhiễu; chúng không đại diện cho các bản ghi môi trường độc lập. Nhiễu Gaussian chỉ là stress test cho đầu vào `background_noise`.

Số liệu: [`raw_csv/08_snr_mixing.csv`](./raw_csv/08_snr_mixing.csv) và [`raw_csv/10_snr_multiple_sources.csv`](./raw_csv/10_snr_multiple_sources.csv).
