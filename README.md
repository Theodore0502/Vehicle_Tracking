
# Realtime Vehicle Tracker - Hà Nội

Dự án mô phỏng 100 phương tiện (xe) di chuyển liên tục trên bản đồ Hà Nội, cập nhật mỗi 5 giây.

## Cấu trúc thư mục

- `app.py` — ứng dụng Streamlit chính (giao diện web)
- `data/boundary/hanoi_boundary.geojson` — boundary xấp xỉ khu vực Hà Nội
- `data/routes/route_*.geojson` — 100 tuyến đường ngẫu nhiên trong Hà Nội
- `utils/simulate_vehicle.py` — logic mô phỏng di chuyển xe
- `requirements.txt` — danh sách thư viện Python cần cài

## Cách chạy

1. Tạo và kích hoạt môi trường ảo (tuỳ chọn nhưng nên làm):

```bash
python -m venv .venv
source .venv/bin/activate  # Mac/Linux
.venv\Scripts\activate   # Windows
```

2. Cài đặt thư viện:

```bash
pip install -r requirements.txt
```

3. Chạy ứng dụng:

```bash
streamlit run app.py
```

4. Mở trình duyệt theo đường link Streamlit in ra (thường là http://localhost:8501).

## Tính năng

- Bản đồ nền sáng (CartoDB Positron), hiển thị boundary Hà Nội và 100 tuyến đường.
- 100 phương tiện được gán ngẫu nhiên vào các tuyến, di chuyển liên tục dọc theo tuyến.
- Cập nhật vị trí mỗi 5 giây, sử dụng `streamlit_autorefresh`.
- Sidebar hiển thị tổng số phương tiện và cho phép lọc theo khoảng tốc độ.
- Layout 2 cột: bản đồ bên trái, bảng thông tin phương tiện bên phải.
- Map giữ nguyên vị trí zoom/pan giữa các lần refresh.

Bạn có thể chỉnh sửa số lượng xe, tốc độ, hoặc thay đổi boundary/tuyến đường thật từ OSM nếu muốn nâng cấp đồ án.
