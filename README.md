# Trích xuất MPEG-TS từ PNG

Công cụ trích xuất video MPEG-TS (`.ts`) được giấu trong file PNG.

## Vấn đề

Một số nguồn video HLS ngụy trang các segment `.ts` thành ảnh PNG. Mở file lên chỉ thấy một ảnh nhỏ (ví dụ `file-tiktok_3.png` là ảnh cờ Ba Lan 199×133), nhưng dung lượng lại rất lớn (~2 MB).

## Cách giấu video

Trình xem ảnh đọc đến chunk `IEND` là dừng, nên mọi dữ liệu phía sau bị bỏ qua. File được ghép như sau:

```
[ PNG thật ... IEND ] [ byte 0xFF đệm ] [ luồng MPEG-TS ]
```

Với `file-tiktok_3.png`:

| Phần | Offset | Nội dung |
|---|---|---|
| PNG thật | 0 – 360 | `IHDR`, `pHYs`, `IDAT`, `IEND` |
| Đệm | 360 – 495 | Byte `0xFF` |
| MPEG-TS | 495 – hết file | 10.954 packet × 188 byte |

## Cách nhận biết MPEG-TS

MPEG-TS chia thành các packet cố định 188 byte, mỗi packet bắt đầu bằng sync byte `0x47`. Script tìm vị trí mà `0x47` lặp lại mỗi 188 byte, ít nhất 5 packet liên tiếp, để tránh nhầm với byte `0x47` ngẫu nhiên.

Luồng TS của file này mở đầu bằng `47 40 00 12 00 00 B0 0D ...`, tức packet PAT (Program Association Table).

## Yêu cầu

- Python 3.6 trở lên
- Không cần cài thư viện nào (chỉ dùng thư viện chuẩn)

## Cách dùng

```bash
# Ghi ra file-tiktok_3.ts (cùng tên, đổi đuôi)
python3 extract_ts.py file-tiktok_3.png

# Chọn tên file xuất
python3 extract_ts.py file-tiktok_3.png video.ts
```

Kết quả mẫu:

```
PNG thật       : 0 .. 360 (360 byte)
MPEG-TS bắt đầu: offset 495
Số packet      : 10954 x 188 byte
Dư cuối file   : 0 byte
Đã ghi         : file-tiktok_3.ts (2059352 byte)
```

## Cách hoạt động

1. Kiểm tra signature PNG, rồi duyệt từng chunk (`[length 4B][type 4B][data][crc 4B]`) đến `IEND` để biết ảnh thật kết thúc ở đâu.
2. Tìm điểm bắt đầu luồng MPEG-TS sau `IEND`.
3. Đếm các packet hợp lệ liên tiếp, bỏ phần dư (nếu có), rồi ghi ra file `.ts`.

## Xem hoặc chuyển đổi video

File `.ts` mở được bằng VLC hoặc các trình phát hỗ trợ MPEG-TS. Nếu đã cài [ffmpeg](https://ffmpeg.org/), có thể chuyển sang mp4 mà không cần encode lại:

```bash
ffmpeg -i file-tiktok_3.ts -c copy out.mp4
```

## Cấu trúc thư mục

| File | Mô tả |
|---|---|
| `extract_ts.py` | Script trích xuất `.ts` từ PNG |
| `file-tiktok_3.png` | File PNG chứa video |
| `file-tiktok_3.ts` | Video MPEG-TS đã trích ra |
| `Flag_of_Poland.png`, `Flag_of_Poland.svg` | Ảnh cờ Ba Lan |

## Lưu ý

- Script chỉ xử lý trường hợp video nằm ngay sau `IEND`. Nếu nguồn dùng cách giấu khác (mã hóa, XOR, đổi header), cần xử lý thêm.
- Segment HLS có thể bị mã hóa AES-128. Khi đó file `.ts` trích ra sẽ không phát được nếu thiếu key.
