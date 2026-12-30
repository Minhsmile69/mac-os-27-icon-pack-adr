# macOS 27 Icon Pack — Auto APK Builder (GitHub Actions)

Bộ khung tự động kéo icon PNG gốc từ `zagnut531/macOS-27-Icons`, tối ưu kích thước cho tablet, tự map `appfilter.xml` / `drawable.xml` / `icon_pack.xml` và build thành file **APK có thể cài trực tiếp**.

## Cách build ra APK (khoảng 2–3 phút, không cần cài Android Studio)

1. Tạo một repository mới trên GitHub (ví dụ: `macos27-icon-pack`).
2. Giải nén file zip này và **upload toàn bộ nội dung bên trong** lên nhánh `main` của repo (đảm bảo có cả thư mục `.github/workflows/build-apk.yml` — nếu upload trên web mà GitHub bỏ qua `.github`, hãy dùng `git push` hoặc tạo thủ công file `.github/workflows/build-apk.yml` bằng nút *Add file → Create new file*).
3. Vào tab **Actions** → chọn workflow **Build macOS 27 Icon Pack APK** → bấm **Run workflow**.
   - `icon_size`: chọn `256` (khuyên dùng cho tablet, nét và nhẹ) hoặc `512` (siêu nét nhưng APK nặng hơn).
   - `include_older_betas`: bật để giữ lại những icon chỉ có ở bản Beta cũ; luôn ưu tiên bản mới nhất (`27.3` > `27.2` > `Apple apps` > `Creator Studio` > `Beta 6..1`).
4. Đợi build xanh (~2–3 phút) → bấm vào run vừa chạy → mục **Artifacts** → tải thẳng file **`macOS27-IconPack.apk`** (đã upload dạng file trực tiếp, không cần giải nén).

## Cách áp dụng trên tablet Android
- **Nova Launcher / Lawnchair / Smart Launcher / Niagara:** Vào cài đặt launcher → Giao diện / Icon Pack → chọn **macOS 27 Icons**.
- **Samsung One UI Tab:** Dùng app **Theme Park** (trong Good Lock) → Icon → Create New → Iconpack → chọn **macOS 27 Icons**.
- **Đổi lẻ từng app:** Nhấn giữ app ngoài màn hình chính → Sửa → bấm vào biểu tượng → chọn từ **macOS 27 Icons** (có ô tìm kiếm theo tên).
