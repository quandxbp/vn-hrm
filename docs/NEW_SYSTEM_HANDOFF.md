# Bàn giao: tạo hệ thống mới từ giao diện hiện tại

Ngày ghi nhận: 03/11/2026 (Asia/Bangkok).

## Quyết định đã chốt với người dùng

- Tiếp tục dùng Odoo 17 và tái sử dụng theme của project hiện tại.
- Hệ thống mới có nội dung và nghiệp vụ quản lý khác. Không mặc định mang nghiệp vụ giáo dục sang.
- Người dùng sẽ tự copy project sang một folder mới, rồi mở folder đó để làm việc tiếp.
- Chưa có tên hệ thống mới, đường dẫn folder mới hay danh sách nghiệp vụ mới.
- Tại thời điểm bàn giao, chỉ khảo sát source và viết tài liệu này; chưa tách theme, sửa code hay dựng môi trường mới.

## Bản đồ source đã kiểm tra

- `custom-addons/muk_theme`: bộ theme backend; `muk_web_theme` phụ thuộc các module chatter, dialog, appsbar và colors cùng bộ.
- `custom-addons/vnpt_base`: tùy chỉnh nền, assets backend và template đăng nhập; manifest phụ thuộc `base`, `web`. Cần kiểm tra nội dung trước khi tái sử dụng.
- `custom-addons/edu_landing`: website Kim Academy, nội dung giáo dục và giao diện đăng nhập. Cần chọn lọc phần đăng nhập/theme; không cài toàn bộ chỉ để lấy hình thức.
- `custom-addons/vnpt_hrm_dashboard`: dashboard OWL; manifest hiện phụ thuộc `edu_gvnn`. Cần tách bố cục khỏi dữ liệu và action nghiệp vụ cũ.
- `custom-addons/edu_gvnn`, `edu_video`, `edu_session_review`, `edu_zalo` và `services/zalo-bridge`: nghiệp vụ/tích hợp hiện tại, chưa được yêu cầu chuyển sang hệ thống mới.
- `docker-compose.yml`: Odoo 17, PostgreSQL 15; cổng web 8069; command hiện có `-u vnpt_base`. Có volume database, filestore và Zalo riêng.

## Công việc đầu tiên khi mở folder mới

1. Xác nhận cwd là bản copy, đọc hướng dẫn áp dụng trong folder và kiểm tra Git trước khi chỉnh sửa. Không thao tác nhầm project gốc.
2. Xác nhận tên hệ thống và các phần giao diện cần giữ: đăng nhập, thanh menu, màu/font, list/form, dashboard; website giới thiệu quyết định riêng.
3. Khảo sát phụ thuộc và assets thực tế để tách bộ khung giao diện dùng lại.
4. Thiết lập môi trường độc lập: Compose project name, cổng, database và volumes riêng. Kiểm tra tên volume cố định, external volumes, mount và cấu hình DB trước khi chạy.
5. Dùng database mới cho bộ khung. Không dùng lại database/filestore vận hành, credential, phiên đăng nhập hoặc tích hợp gửi tin/upload/AI của hệ thống cũ.
6. Tạo module nền giao diện và module nghiệp vụ mẫu phù hợp với hệ thống mới, thay thương hiệu và loại bỏ phụ thuộc nghiệp vụ giáo dục trong phần được tái sử dụng.

Mốc đầu tiên mong muốn: hệ thống mới đăng nhập được, giữ giao diện hiện tại, có menu riêng và một màn quản lý mẫu trên database mới.

## Lưu ý khi tiếp tục

- File này ghi lại hướng đi đã thống nhất; chưa phải bằng chứng việc tách hệ thống đã hoàn tất.
- Các README/handoff cũ mô tả vận hành Kim Academy, không phải yêu cầu triển khai hệ thống mới. Không chạy lệnh deploy/restore từ đó theo mặc định.
- Copy source không tự copy dữ liệu trong Docker volumes. Không khởi động bản copy bằng cấu hình cũ trước khi kiểm tra cách ly môi trường.
- Không xóa hàng loạt module hay đổi Git remote trước khi kiểm tra các thay đổi có sẵn và xác định kế hoạch cho bản copy.
- Lần khảo sát gặp Git `dubious ownership` trong sandbox; chưa thay cấu hình Git để xử lý.

## Câu nhắn để tiếp tục ở folder mới

> Đọc `docs/NEW_SYSTEM_HANDOFF.md`. Đây là bản copy để xây hệ thống mới bằng Odoo 17, tái sử dụng theme hiện tại. Hãy kiểm tra folder và cấu hình cách ly trước, rồi bắt đầu tách bộ khung giao diện theo tài liệu. Giữ nguyên project gốc.
