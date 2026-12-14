# Kim Academy • Biên nhận P0 và quyết định API cho P1

**12/12/2026 · Đạt kiểm kê tĩnh. Chờ chủ dự án duyệt lập trình P1.**

## Bằng chứng

- ZIP tại D:\Software\KIM_PRACTICE_HANDOFF.zip, SHA-256 `F156959CB1133FBADA862B97D56DA720876950451A4C55764594CE1B2192B2AD`. Chưa có hash ZIP độc lập từ bên gửi để xác thực xuất xứ.
- Đã giải nén riêng tại D:\Software\kim-academy-practice. Giữ nguyên source/ và handoff/ làm mốc. Không dùng snapshot làm web root vì chứa đáp án. Tạo bản làm việc riêng khi được duyệt.
- FILES.sha256 khớp 92/92, HANDOFF.sha256 khớp 10/10. Chính HANDOFF.sha256 không tự kê. Đối chiếu sau giải nén khớp ZIP 103/103. Bản KIM_PRACTICE_P0.md trùng bản phía Odoo.
- Hub xác nhận v30 c5270f4, không có lịch sử Git trong ZIP. So với phụ lục A cũ, 27/30 tài nguyên trùng. Hai logo và PDF lớp 7 khác đúng danh sách đã lọc trong ASSETS.md. Hub còn lọc hosting.json và sources.mjs. Không xác minh độc lập toàn bộ byte với checkout gốc.
- Xác nhận 7 migration, 6 bảng và truy vấn D1 tại src/server.js. Phòng đang dựa trên track trong hub/hub.mjs. Chưa có bản Node/PostgreSQL chạy được xác nhận. Chưa nhận dữ liệu thật hoặc bộ MP3. Chưa kiểm tra URL ngoài, quyền tài nguyên, tải hoặc máy chủ.

## Phản hồi HUB_ACK.md

Hub đồng ý kiến trúc [v2.1](../ODOO17_PRACTICE_FINAL_SPEC.md). Phía Odoo chốt quy ước sau để soạn OpenAPI khi mở P1, chưa có endpoint chạy thật. Tiền tố /api/practice/v1.

1. PUT phòng mới tạo ở trạng thái chưa thể vào. Giáo vụ dùng rotate-password cho cả lần cấp đầu tiên và các lần đổi, kèm request_id duy nhất và password_version kỳ vọng (ban đầu 0). Chỉ trả mật khẩu một lần khi thành công. Phòng chỉ nhận lượt khi đã có mật khẩu, đang bật và có chương trình hiệu lực.
2. Hub cung cấp GET /rooms/{room_ref}/password-operations/{request_id} trả trạng thái và version, không trả bí mật. Cùng yêu cầu không tăng version hai lần. Khi mất hiển thị sau thành công, Giáo vụ chủ động yêu cầu đổi lần mới. Không tự động xoay lại.
3. Odoo lưu danh sách cấp theo room_ref và roster_revision với khoảng hiệu lực, nhận diện từng thành viên bằng student_ref. Hub gắn revision khi mở lượt và kiểm tra lại khi nộp. Nếu offline, giữ bài pending tại Hub. Khi kết nối lại, đối chiếu cả thời điểm mở và nộp bằng giờ máy chủ. Nếu không đủ bằng chứng hoặc bị thu hồi giữa lượt, chờ duyệt. Không lấy roster mới nhất để đoán.
4. GET /results/{attempt_ref}/receipt?event_id=... trả 200 kèm trạng thái sự kiện và revision hiện hành, 404 nếu chưa nhận trong phạm vi được cấp. Sau 404 thử lại hữu hạn cùng event_id. Cùng ID cùng nội dung trả biên nhận cũ. Cùng ID khác nội dung hoặc cùng revision khác ID trả 409. Revision bắt đầu từ 1, chỉ tăng từng bước. Bản đến sai thứ tự trả 409 kèm revision kỳ vọng. Không phục hồi điểm đã thu hồi bằng retry.
5. completion nhận complete, incomplete hoặc unknown, độc lập đạt chuẩn. Giữ score/max_score gốc, cả hai null nếu không chấm. Không làm tròn trước khi lưu. Điểm hiển thị /10 làm tròn nửa lên một chữ số, khiên theo quy tắc từng loại đề.
6. withdrawn cần schema_version, event_id, attempt_ref, revision, status, room_ref, class_ref, student_ref và published_at. Chỉ nhận khi khớp kết quả đã có và cùng nguồn. Lấy thông tin còn lại từ lịch sử, loại khỏi tổng hợp, không xóa lịch sử.
7. Pilot giữ self_selected, không mở lịch sử bằng tên. API nhân viên và link chi tiết đóng cho tới khi chứng thực được phân công. Placement không có thành viên lớp không gửi qua API kết quả lớp.

## Phạm vi xin duyệt P1

Chỉ lập trình và kiểm thử local với dữ liệu giả. Tách bản làm việc Hub, hợp đồng OpenAPI và bridge Odoo. Một lớp Global 6 Unit 1, hai tên trùng, một người nhiều lớp. Kiểm tra mở/khóa, chọn tên Việt và Anh, nộp lặp, gián đoạn mạng, sửa 8/10 thành 9/10, thu hồi, bài không điểm và đọc chéo bị từ chối. Chưa cấp quyền GitHub, bật agent, push, deploy, dùng dữ liệu thật hay đổi site v30.
