# Hệ số ban đầu và hệ số tính tiền thực tế

**Đã deploy production .128 ngày 13/11/2026**, giữ phiên bản. Gồm gợi ý tiền AI
chỉ giảm dưới ngưỡng 25/50 phút, làm tròn hệ số bước 0,1. Các mục chỉ-dev bên dưới
là lịch sử trước deploy; xem biên bản release cuối tài liệu.

## Quy tắc đã chốt

- `student_hours_base`, `teacher_hours_base`: hệ số theo kế hoạch ban đầu.
- `student_hours`, `teacher_hours`: hệ số thực tế dùng tính học phí/lương như cũ.
  Đây là hệ số tiền, không phải số giờ đồng hồ. Giá học viên vẫn 200.000đ/1,0;
  giá giáo viên giữ quy tắc đơn giá riêng, điểm danh và trả khi vắng hiện hành.
- Khi tạo: nếu chỉ nhập hệ số thực tế, lấy luôn làm hệ số ban đầu. Nếu chỉ nhập
  hệ số ban đầu, điền thực tế bằng ban đầu. Giữ nguyên số 0, không thay bằng 0,5.
- Khi sao chép ngày/tuần hoặc duplicate: lấy hệ số BAN ĐẦU sang cả hai cặp trường,
  không mang lý do hay mức giảm của buổi cũ sang buổi mới.
- AI chỉ cảnh báo; không tự sửa hệ số hoặc tạo lượt phân tích vì sửa tiền.
- Bỏ qua cột PHÚT lịch sử: không thể xác định đó là phút dạy hay phút thiếu.
- Khi đối chiếu Excel cũ, M là thời lượng tham khảo, N là hệ số học viên, O là hệ số giáo viên. Giữ số 0 nhập chủ đích, phân biệt với ô trống. Không suy hệ số từ thời lượng. Xem [quy tắc giá giáo viên](TEACHER_PRICING.md) và [ngoại lệ của đợt nhập tháng 10](OCTOBER_2026_IMPORT.md).

## Quyền và thao tác

Từ đợt production 04/12, Giáo vụ và Quản lý sửa hệ số thực tế trong popover của từng cột.
Lý do **tùy chọn**. Giờ học viên dùng `student_hours_adjustment_reason`, giờ giáo viên
dùng `billing_adjustment_reason`. Để trống khi sửa trong popover giữ ghi chú cũ.
Chỉ Quản lý sửa mốc ban đầu trên buổi đã lưu và xem tiền. Giữ khóa tuần, khóa lương
và tracking. Xem [model hiện hành](../custom-addons/edu_gvnn/models/session_billing_baseline.py).

Các mục dưới đây là lịch sử triển khai, gồm cả quy định nhập lý do đã được thay thế.

## Chuyển đổi và hiện trạng — 13/11/2026

Chỉ áp dụng dev .105 và source đối chiếu D:, CHƯA deploy production.
Model `models/session_billing_baseline.py` dùng `_auto_init` nhận biết cột mới rồi
chụp hệ số hiện có bằng SQL, không sửa dữ liệu tính tiền/khóa/write_date.
`billing_baseline_origin=legacy` cho buổi cũ; buổi mới là `planned`. Upgrade lại
không ghi đè mốc đã lưu. Không coi mốc legacy là kế hoạch gốc đã được xác minh.

320 buổi dev đã có mốc; hash các cột nghiệp vụ cũ và bảng điểm danh, tiền/lương,
tuần, video/AI ledger trước/sau khớp. Upgrade riêng edu_gvnn, giữ 17.0.1.19.1.
Backup DB bằng scripts/dev105/Dev-105.ps1; source trước sửa và log/receipt tại
`C:\ProgramData\KimAcademySourceCopies\billing-base-dev-20261113`;
trên D: `artifacts/billing-base-dev-20261113`.

78 test đạt (8 test mới): tạo/Form, hệ số/tiền, quyền xem tiền/sửa mốc, lý do/log,
sao chép ngày/tuần, khóa tuần/lương, export và lịch giáo viên. Loại riêng 3 test
migration lịch sử thao tác toàn DB có tuần khóa: hai test migration trong
TestMonetaryFactors và test_migration_seeds_confirmed_teachers_and_keeps_locked_money
trong TestTeacherPricing. Không bỏ khóa để chạy chúng; không coi toàn bộ suite đã đạt.
View hai role và assets backend/web build đạt, tích hợp thật/cron vẫn tắt.
Kiểm tra trực quan desktop/390px chưa thực hiện: Computer Use lỗi
`foreground window did not report a process id` hai lần; đã dừng thử lặp.

## Làm gọn form Giờ tính tiền — chỉ dev, 13/11/2026

Đổi hai thẻ lặp thành bảng 2 hàng Học viên/Giáo viên và 3 cột Đối tượng/Ban đầu/Thực tế.
Số tiền tách xuống dưới, chỉ Quản lý thấy; tiếp theo là trả lương khi vắng và lý do
điều chỉnh nằm ngay trong cùng khung. Ghi chú mốc dữ liệu cũ thu nhỏ ở cuối. Mobile
xếp các phần tiền thành một cột; giữ bảng hệ số gọn. Giữ readonly/force_save/groups,
required lý do và mọi nghiệp vụ, không thay model hay giá.

Hai file: views/session_views.xml và static/src/scss/session_form.scss trong edu_gvnn.
Nâng riêng edu_gvnn bằng helper dev có backup DB; source backup và log tại
C:\ProgramData\KimAcademySourceCopies\billing-form-dev-20261113;
D: artifacts/billing-form-dev-20261113. Không dùng Computer Use theo yêu cầu người dùng;
người dùng xem bản dev để duyệt bố cục. Chưa deploy production/commit/push.
Kết quả: 10 test liên quan đạt, 0 lỗi; view theo quyền và assets build đạt. Hash
nghiệp vụ/ledger trước sau khớp, 320 buổi giữ nguyên; cron và tích hợp thật vẫn tắt.

## Form Thông tin buổi học cân đối — chỉ dev, 13/11/2026

Bố cục mới: hai cột cùng bề rộng, Lịch học + Khung giờ bên trái, Giờ tính tiền bên
phải. Dưới 992px xếp một cột. Bỏ mô tả/nhãn lặp ở đầu form; số tiền đặt cùng hàng
đối tượng trong bảng hệ số, không tách thêm thẻ số. Lý do và trả khi vắng nằm trong
khung tính tiền. Mốc dữ liệu cũ thành tooltip ngắn. Nhãn Đã chốt lương chỉ hiện khi
paid=True, tránh hiểu nhầm khóa tuần là đã chốt lương; cảnh báo khóa tuần giữ nguyên.
Không đổi nghiệp vụ, quyền, tracking, force_save và các tab/AI cards kế thừa.

Hai file trong edu_gvnn: views/session_views.xml, static/src/scss/session_form.scss.
Backup source/log: C:\ProgramData\KimAcademySourceCopies\session-form-balance-dev-20261113;
D: artifacts/session-form-balance-dev-20261113. Upgrade bằng helper dev có backup DB.
Người dùng cho phép lại Computer Use khi cần; ưu tiên kiểm tra đúng phần giao diện.
Chưa deploy production/commit/push.
Kết quả: 10 test liên quan đạt, view theo quyền và assets build đạt. Hash dữ liệu
nghiệp vụ/ledger trước/sau khớp; 320 buổi, cron và tích hợp thật tắt. Computer Use
đã kiểm tra bản dev ở desktop và responsive 390px: hai cột/stack dọc, bảng hệ số,
khung giờ và lý do không tràn ngang. Không sửa/lưu dữ liệu qua UI. Kiểm tra console
chưa kết luận vì tab DevTools không phản hồi ổn định (cached element); không coi
đây là bằng chứng console sạch. Đã đóng DevTools, thoát chế độ responsive.

13/11/2026 — Chỉ dev .105: ẩn hoàn toàn cột Lý do chỉnh giờ trên list (column_invisible=1, không còn trong menu cột). Giữ field ẩn để tooltip đọc lý do; form và quy tắc yêu cầu lý do/ghi lịch sử giữ nguyên. Khi cần điều chỉnh có lý do, nhập trên form. Upgrade riêng edu_gvnn bằng helper có backup; receipt/log: C:\ProgramData\KimAcademySourceCopies\hide-billing-reason-dev-20261113. Chưa deploy/push.

## Gợi ý tính tiền theo AI và làm tròn 0,1 — chỉ dev, 13/11/2026

Người dùng chốt chỉ GIẢM khi có cảnh báo: thực dạy dưới 25 phút cho lịch 30 phút,
hoặc dưới 50 phút cho lịch 60 phút. Dùng giây làm tròn như báo cáo AI để so ngưỡng.
Khi giảm: hệ số ban đầu × thực dạy / thời lượng theo lịch, làm tròn HALF-UP theo
bước 0,1, không vượt hệ số ban đầu. Nếu mốc cũ quá nhỏ/lẻ, giới hạn bằng bội 0,1
không lớn hơn mốc. Đủ ngưỡng thì giữ chính xác mốc, không làm tròn dữ liệu cũ.
Ví dụ 21:32/30 phút, mốc 0,5 → gợi ý 0,4; học viên 80.000đ, GV giá 135.000đ là
54.000đ. Tiền tính từ hệ số gợi ý, không làm tròn tiền độc lập gây lệch công thức.

Module edu_session_review thêm models/billing_suggestion.py và view/SCSS riêng.
Tất cả trường gợi ý không lưu, không ghi hệ số thực tế và không enqueue inference.
Chỉ dùng review mới nhất done/current/sufficient; chỉ hỗ trợ lịch 30/60 phút.
Tiền học viên hiển thị trên mỗi học viên có mặt, GV dùng đơn giá đang áp dụng và
quy tắc điểm danh/trả khi vắng hiện có. Thiếu đơn giá GV phải báo thiếu, không coi
0 là khoản trả hợp lệ. Không tăng hệ số khi video dài hơn lịch. Giảm là chênh với
mốc ban đầu; chỉ coi là khoản hoàn nếu đã thu tiền, không tạo nghiệp vụ hoàn tự động.

Form có details Gợi ý tính tiền từ AI trước ô lý do, mặc định thu gọn. Giáo vụ thấy
hệ số/phút, Quản lý mới thấy tiền/chênh lệch. Compute sudo chỉ trả thông tin suy ra;
không mở quyền đọc raw review/đơn giá cho Giáo vụ. Người dùng tự nhập hệ số thực tế
và lý do, giữ tracking và khóa tuần/lương. Không có nút áp dụng tự động.

Giữ Review 17.0.2.3.5; chỉ dev .105 và source D: đối chiếu. Backup/helper upgrade và
receipt/log tại C:\ProgramData\KimAcademySourceCopies\ai-billing-suggestion-dev-20261113
và ai-billing-rounding-dev-20261113; trên D: artifacts/ cùng tên. Lượt đầu có 12 test
đạt và hash nghiệp vụ/AI ledger không đổi; 38 gợi ý hợp lệ, 5 giảm. Computer Use lượt
đầu đã dừng do không xác định được URL, chưa xác minh trực quan riêng panel mới.
Chưa deploy production/commit/push.
Lượt làm tròn: 14 test đạt, gồm mốc 1/3 và 5/12 giữ nguyên khi đủ ngưỡng. Trường
gợi ý hệ số không đặt digits ở model để tránh tự làm tròn mốc cũ; view hiển thị
1 chữ số khi giảm, 4 chữ số khi giữ mốc. Mọi số tiền dùng đúng hệ số tính toán.
Bản cuối dùng fix-manifest.json/fix.zip; manifest.json/package.zip là lượt trước
kiểm tra phát hiện lỗi độ chính xác hiển thị. Không dùng bản trước làm release.

Nghiệm thu cuối: view theo quyền và assets build đạt; hash toàn bộ bảng nghiệp vụ/AI
ledger khớp trước/sau, vẫn 38 gợi ý/5 giảm. Không gọi Gemini, cron/tích hợp dev tắt.

## Đã deploy hệ số ban đầu, form mới và gợi ý tiền AI — 13/11/2026

Production .128/kimacademy nhận gói 23 file khác biệt từ dev .105. Bao gồm hệ số
ban đầu cho học viên/GV, lý do và tracking điều chỉnh, copy ngày/tuần dùng hệ số
ban đầu; form hai cột cân đối; ẩn cột Lý do chỉnh giờ trên list; gợi ý tính tiền AI
chỉ giảm dưới ngưỡng 25/50 cho lịch 30/60 phút và làm tròn HALF-UP bước 0,1.
Đủ ngưỡng giữ mốc ban đầu chính xác; không tăng vượt mốc, không làm tròn tiền độc
lập với hệ số. Không tự áp dụng, không gọi Gemini/requeue. Quản lý thấy tiền,
Giáo vụ chỉ thấy hệ số. Chi tiết: SESSION_BILLING_BASELINE.md.

Upgrade edu_gvnn và edu_session_review, giữ 17.0.1.19.1 và 17.0.2.3.5;
edu_video vẫn 17.0.1.11.0. Mọi buổi cũ lấy hệ số hiện tại làm mốc legacy,
không tính lại tiền hoặc suy từ PHÚT. Kiểm tra hash các cột cũ (loại 4 cột mới)
và toàn bảng điểm danh/lương/đơn giá/tuần/video/AI ledger trước/sau.

Backup DB (pg_restore --list), Odoo data, Zalo và source, kèm checksums.json:
C:\KimAcademy\backups\billing-ai-release-20261113. Gói/script/manifest/log:
C:\KimAcademy\incoming\billing-ai-release-20261113;
D: artifacts/billing-ai-release-20261113. Preflight độc lập xác minh 23 baseline
và từng file ZIP trước pause. Giữ Git HEAD a75540e6ab4b57b74bd63a7eff173695306a75b7,
working tree chưa commit, không pull/push/đổi runner.

Test mới nhất trên dev trước deploy: 14 test AI/rounding đạt; các mốc 1/3 và 5/12
đủ thời lượng giữ nguyên. Các test nền trước đó và 3 migration lịch sử loại riêng
được ghi trong SESSION_BILLING_BASELINE.md, không coi là vừa chạy lại trên production.
Form đã xem desktop/390px trên dev; panel gợi ý riêng chưa kiểm tra trực quan do
Computer Use không xác định được URL ở lượt triển khai panel.
Nghiệm thu production: 367 buổi/544 điểm danh/3 phần video bổ sung, 98 video jobs,
102 reviews/105 AI parts, 1 kỳ lương/6 dòng lương/6 đơn giá/7 tuần giữ nguyên hash
các cột cũ. Mốc legacy chụp đúng hệ số hiện tại từng buổi. 73 gợi ý hợp lệ, 14 giảm.
View theo quyền, cache/assets backend/web và 23 checksum source đạt. Đã phục hồi
đúng AI/video/Zalo và 23 cron; receipt /var/lib/odoo/billing-ai-release-20261113-flags.restored.json.
Login nội bộ/HTTPS, tunnel ready và Công dân số 8079 HTTP200. Chưa kiểm tra trực
quan sau deploy. Không gửi tin/upload/inference thật để kiểm thử.
