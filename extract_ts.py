#!/usr/bin/env python3
"""Trích xuất video MPEG-TS (.ts) được giấu trong file PNG giả.

Cách dùng:
    python3 extract_ts.py file-tiktok_3.png [output.ts]

Cấu trúc file:  [PNG thật ~360 byte ... IEND] [byte 0xFF đệm] [MPEG-TS ...]
MPEG-TS gồm các packet 188 byte, mỗi packet bắt đầu bằng sync byte 0x47.
"""

import struct
import sys
from pathlib import Path

PACKET_SIZE = 188
SYNC_BYTE = 0x47
MIN_CONSECUTIVE = 5  # cần ít nhất 5 packet liên tiếp mới coi là TS thật
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
IEND_CHUNK = b"\x00\x00\x00\x00IEND\xaeB`\x82"


def find_png_end(data: bytes) -> int:
    """Vị trí ngay sau chunk IEND (hết phần PNG thật)."""
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("Không phải file PNG (sai signature).")

    # Duyệt chunk theo cấu trúc: [length 4B][type 4B][data][crc 4B]
    pos = 8
    while pos + 12 <= len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        chunk_type = data[pos + 4 : pos + 8]
        pos += 12 + length
        if chunk_type == b"IEND":
            return pos

    # Dự phòng: tìm trực tiếp byte của IEND
    idx = data.find(IEND_CHUNK)
    if idx < 0:
        raise ValueError("Không tìm thấy chunk IEND.")
    return idx + len(IEND_CHUNK)


def find_ts_start(data: bytes, start: int) -> int:
    """Tìm offset bắt đầu luồng TS: 0x47 lặp lại mỗi 188 byte, N lần liên tiếp."""
    last = len(data) - PACKET_SIZE * MIN_CONSECUTIVE
    i = data.find(bytes([SYNC_BYTE]), start)
    while 0 <= i <= last:
        if all(data[i + k * PACKET_SIZE] == SYNC_BYTE for k in range(1, MIN_CONSECUTIVE)):
            return i
        i = data.find(bytes([SYNC_BYTE]), i + 1)
    raise ValueError("Không tìm thấy luồng MPEG-TS phía sau PNG.")


def extract(input_path: Path, output_path: Path) -> None:
    data = input_path.read_bytes()
    png_end = find_png_end(data)
    ts_start = find_ts_start(data, png_end)

    # Đếm số packet hợp lệ liên tiếp, bỏ phần dư (nếu có) ở cuối.
    packets = 0
    pos = ts_start
    while pos + PACKET_SIZE <= len(data) and data[pos] == SYNC_BYTE:
        packets += 1
        pos += PACKET_SIZE
    ts_end = ts_start + packets * PACKET_SIZE

    output_path.write_bytes(data[ts_start:ts_end])

    print(f"PNG thật       : 0 .. {png_end} ({png_end} byte)")
    print(f"MPEG-TS bắt đầu: offset {ts_start}")
    print(f"Số packet      : {packets} x {PACKET_SIZE} byte")
    print(f"Dư cuối file   : {len(data) - ts_end} byte")
    print(f"Đã ghi         : {output_path} ({ts_end - ts_start} byte)")


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 extract_ts.py <input.png> [output.ts]", file=sys.stderr)
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else input_path.with_suffix(".ts")
    extract(input_path, output_path)


if __name__ == "__main__":
    main()
