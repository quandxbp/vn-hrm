# Cấu hình Google Drive, YouTube và Nhận xét AI

Giao diện một trang gồm 3 vùng; OAuth JSON dùng chung nằm trong Thiết lập nâng cao.
Môi trường và kết quả triển khai xem Hiện trạng nhanh trong PROJECT_HANDOFF.md.

1. Vào GVNN → Cấu hình → Kết nối dịch vụ → Google Drive / YouTube bằng quản trị viên.
2. Google Drive — Nguồn video dùng chung: bấm Kết nối / cấp lại quyền Drive, chọn
   tài khoản có quyền đọc video giáo viên gửi. Có thể dùng tài khoản đang có Gemini Pro.
   Drive phục vụ cả tải video đăng YouTube và tải video gửi Gemini; không cần sở hữu
   file nếu đã được chia sẻ quyền đọc. Quyền Drive có thể khác tài khoản chủ kênh.
3. Đăng YouTube: kiểm tra tên/handle kênh đang lưu. Nếu đúng, giữ nguyên kết nối.
   Khi cần đổi/cấp lại quyền, nhập Kênh mong muốn (@handle), Lưu, rồi bấm
   Kết nối / đổi kênh YouTube bằng tài khoản chủ kênh. Kiểm tra kênh trả về.
   Cho phép xử lý nền điều khiển các tác vụ đã xếp hàng; bấm Đẩy Youtube trong
   Video buổi học để xếp hàng. Ảnh bìa/playlist/ngôn ngữ nằm trong mục thu gọn.
4. Nhận xét AI: một API key/model dùng chung cho tất cả buổi. Nếu Đã lưu API key
   được đánh dấu, để ô nhập key trống để giữ key. Chọn Xử lý trực tiếp theo cấu hình
   sync/Free Tier đã thống nhất; bật Cho phép phân tích Gemini. Tự phân tích khi gắn
   link Drive chỉ áp dụng link mới/thay đổi. Lưu trước khi bấm Kiểm tra key & model;
   nút này chỉ kiểm tra quyền key/model, không gửi video phân tích.
5. Phục hồi ban đêm: giữ 00:30–05:30 giờ Việt Nam, 5 báo cáo/đêm, tối đa 3 đêm
   cho mỗi báo cáo. Lỗi token Drive phải được cấp quyền lại; chờ đến đêm không tự sửa
   được quyền. Không tự gửi lại inference đã mất phản hồi; giữ ledger hiện có.

Thuê bao Gemini Pro và hạn mức Gemini API là hai phần riêng; thuê bao không tự
nâng hạn mức API của Odoo. API key không cần cùng Gmail với Drive hay chủ kênh.

OAuth JSON chứa Client ID/Secret và Redirect URI của ứng dụng. Chỉ nhập khi thiết
lập ban đầu/thay project; nhập lại sẽ xóa quyền Drive/YouTube cũ và tắt xử lý video.
Khi chỉ cần cấp lại quyền, dùng nút của Drive/YouTube ở vùng tương ứng.
Không đưa file JSON, API key, refresh token hoặc Client Secret vào Git/tài liệu.

Nguồn chính thức: [API key](https://ai.google.dev/gemini-api/docs/api-key),
[Google AI plans và API](https://ai.google.dev/gemini-api/docs/google-ai-plans).
