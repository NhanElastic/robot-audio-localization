# Thêm file nhiễu môi trường

Chương trình mong đợi file `datasets/noise/interference.wav`.

Trong workspace hiện tại, file này đã có sẵn: đoạn 10 giây từ kênh `ch01` của
`PCAFETER_16k.zip`, ở 16 kHz. File WAV không được Git theo dõi để tránh commit
dữ liệu âm thanh lớn; nếu file chưa có sau khi clone project, hãy tải và trích
xuất theo hướng dẫn bên dưới.

Có thể lấy một WAV mono 16 kHz trong bộ dữ liệu nghiên cứu **DEMAND**. Ví dụ,
tải [`PCAFETER_16k.zip`](https://zenodo.org/records/1227121/files/PCAFETER_16k.zip?download=1)
từ trang chính thức bên dưới, giải nén và chọn một kênh WAV làm
`interference.wav`. Đây là tiếng ồn quán ăn/căng-tin, phù hợp để thử một môi
trường ồn; đoạn nhiễu phải dài ít nhất bằng đoạn speech.

Nguồn: Thiemann, Ito & Vincent (2013), *DEMAND: A collection of multi-channel
recordings of acoustic noise in diverse environments*:
https://zenodo.org/records/1227121

Bộ dữ liệu được công bố theo giấy phép **CC BY-SA 3.0**. Nếu chia sẻ lại dữ
liệu, cần ghi công và tuân theo điều khoản ShareAlike của giấy phép.

DEMAND có bản ghi 16 kênh và cung cấp WAV ở 16 kHz. Demo dùng một kênh làm
nguồn mono, không dùng trực tiếp như bản ghi nền 4-mic tương ứng với ReSpeaker.

Lưu ý: trong `main.py`, file mono này được đặt như một nguồn nhiễu có hướng
(mặc định 135 độ, cách dàn mic 2 m). Đây là cách tạo nhiễu cạnh tranh đơn giản,
không mô phỏng đầy đủ trường âm phân tán của căng-tin.
