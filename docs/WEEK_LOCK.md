# Khóa tuần học

Production và local đã nâng ngày 09/11/2026: GVNN **17.0.1.19.1**, Video
**17.0.1.11.0**, Review **17.0.2.3.4**. Hiện trạng triển khai mới nhất xem
[PROJECT_HANDOFF.md](PROJECT_HANDOFF.md).

## Sử dụng

Từ bản **17.0.1.19.1**, bấm dòng tuần mở form tổng quan; không sửa trực tiếp
trên list nữa. Form có tổng số buổi, đã dạy/nghỉ, điểm danh, thời lượng và bảng theo
giáo viên; vẫn có nút Khóa/Mở khóa. Số liệu đọc theo quyền, không ghi lại vào tuần.

Vào **GVNN → Lịch học → Tuần học**, Quản lý bấm **Khóa tuần** trên dòng tuần cần
khóa. Cột Đã khóa thể hiện trạng thái; có thể hiện thêm Người khóa/Thời điểm khóa.
Muốn sửa lại, Quản lý bấm **Mở khóa**. Giáo vụ không có quyền khóa/mở khóa.
Tất cả tuần có sẵn mặc định chưa khóa; upgrade không tự khóa tuần nào.

Khi khóa, không thể thêm/sửa/xóa buổi học trong tuần, chuyển buổi ra/vào tuần,
đổi học viên/điểm danh/giờ/hệ số/ghi chú hoặc link video. Áp dụng cả ORM/import/RPC,
admin/sudo và context `edu_payroll_internal`; không chỉ disable giao diện.
Ngoại lệ duy nhất, theo yêu cầu ngày 20/12/2026: mã và tên playlist bài Speaking Test
(`test_playlist_id/title`) do tác vụ đăng video tự lưu, không mở qua context hay RPC.
Các bản ghi học viên và phần video có guard riêng, kể cả đổi session_id để né khóa.
Ngày của buổi và week_id đều được đối chiếu để không né bằng cách bỏ/chuyển week_id.
Tuần đã khóa cũng không thể đổi số tuần/khoảng ngày hoặc bị xóa.

Form và cả hai list buổi học readonly theo `paid or week_locked`. Form có thông
báo tuần khóa. Link riêng của giáo viên vẫn xem lịch/link/nhận xét được, nhưng ẩn
form nhập recording và điểm danh; các POST từ trang cũ trả 409. Mở khóa tuần không
mở khóa kỳ lương: tháng chốt vẫn bảo vệ như trước. Có thể đọc/tính tổng lương tuần
khóa; muốn thao tác chốt/mở kỳ lương làm thay đổi paid/đơn giá snapshot thì cần mở
khóa tuần liên quan trước. Thay bảng giá không tự đổi đơn giá buổi thuộc tuần khóa.

## Tác vụ video/AI và đồng thời

Không hủy/kill yêu cầu đang chạy, không reset ledger hoặc analysis_started. Khóa
tuần kiểm tra trạng thái và advisory lock video 87421/AI 87425; nếu đang xử lý phải
chờ hoàn tất rồi khóa lại. Guard giữ khóa chia sẻ trên hàng tuần khi đang lưu,
thao tác khóa tuần lấy khóa độc quyền; guard khóa hàng buổi và đọc lại date/week_id
để không dùng cache cũ khi có người chuyển lịch đồng thời.

Các job còn queued được giữ lại. Cron bỏ qua tuần khóa, không đổi sang failed hoặc
tự chạy lại khi khóa tuần. Sau mở khóa, worker tiếp tục theo cờ xử lý nền và chính
sách hiện có; không tạo yêu cầu thay thế. Lịch cũ chưa có week_id vẫn được worker
xử lý bình thường. Nút bulk upload bỏ qua tuần khóa; upload/AI từng buổi bị chặn.
Lịch sử và báo cáo đã có vẫn đọc được. Không đổi các tác vụ dọn cache đã có.

## Kiểm tra

Đã chạy **263 test đạt, 0 lỗi** trên `gvnn_video_test_20261109` với cả ba addon,
mock provider, không upload/phân tích thật. Log:
`artifacts/week-lock-all-tests-rerun-20261109.log`. Test mới phủ CRUD, chuyển tuần,
CRUD dữ liệu con, sudo/context, quyền, ba endpoint giáo viên, khóa lương độc lập,
job queued và tác vụ đang chạy. Nghiệp vụ lịch/lương/video/AI cũ cùng được chạy lại.

Đã upgrade local đúng DB `kimacademy`, xác minh view theo quyền và bundle CSS/JS,
HTTP 200. 320 buổi và 55 job giữ nguyên hash trước/sau; mọi tuần vẫn mở, cron 0,
gửi thật tắt. Backup/verify: `artifacts/week-lock-local-20261109/`. Chưa kiểm tra
tương tác trực quan desktop/mobile do công cụ browser lỗi timeoutMs đã ghi trong
bàn giao. Sau đó đã chạy lại **266 test đạt** và deploy cả ba addon lên production;
backup `C:\KimAcademy\backups\week-overview-20261109`, worker/23 cron đã phục hồi.
323 buổi và toàn bộ lịch sử/tiền production nguyên vẹn; mọi tuần vẫn mở. Lần deploy
sau vẫn tuân thủ pause/checkpoint/backup, không dùng gói release cũ ghi đè.
