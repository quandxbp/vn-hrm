# Nhật ký Kim Academy đến 12/12/2026 — chỉ tra cứu lịch sử

Ưu tiên [bàn giao hiện hành](PROJECT_HANDOFF.md). Các phần bên dưới là biên nhận theo từng thời điểm, có thể trái nhau, không phải danh sách việc cần chạy lại. Tìm theo ngày, addon hoặc tên gói. Không thực hiện lệnh cũ khi chưa đối chiếu runbook môi trường.

# Bàn giao project Kim Academy / GVNN

## Hiện trạng nhanh — 16/11/2026

**12/12 — Practice Hub P1, chỉ local D: dữ liệu giả.** Hai bên chốt v2.1. Đã kiểm kê ZIP và giữ nguyên snapshot, xem [P0](../traodoi/P0_RECEIPT.md). Addon mới edu_practice_bridge đã cài trong DB riêng practice_lab. Hub tại D:\Software\kim-academy-practice\work, hợp đồng và Compose tại D:\Software\kim-academy-integration (README.md, contracts/openapi.json, compose.p1.yml). Project kimpracticep1, Odoo loopback 18071 và Hub 13071. Không chia sẻ hoặc commit .env/P1-LOCAL.txt. Đã kiểm tra Global 6 Unit 1 trên Edge 390/1366, nháp, phục hồi mất phản hồi, điểm đồng bộ, sửa/thu hồi và khóa phòng bằng smoke.mjs, hai tab Odoo qua check-views.mjs. Giới hạn một Unit, roster thay đổi chuyển đối soát, chưa có xác thực nhân viên liên hệ thống, chưa đo tải, chưa CI/CD hay triển khai .105/.128. Không dùng cấu hình thử này cho production.

**11/12 — Dev .105 thu gọn số dư trên Kanban Học viên.** Hiển thị số dư trên cùng hàng với nhãn và giữ badge cảnh báo. Menu Học viên mở với Đang học và Học GVNN (Online). Nhóm theo Lớp học dùng quan hệ nhiều lớp sẵn có, mỗi học viên xuất hiện ở các lớp mình tham gia. Đã nâng cấp `edu_gvnn`, Chrome kiểm tra lọc mặc định, bỏ lọc, hai nhóm lớp, bố cục 1366/390 px và CSS. Dev neutralized, cron và tích hợp gửi thật tắt. Backup `artifacts/dev105-backups/before-20261211-160749.dump`, log `C:\ProgramData\KimAcademySourceCopies\student-card-class-dev105-20261211`.

**11/12 — Production .128 nhận danh sách offline và cập nhật GVNN.** Đối chiếu riêng trên production rồi nhập 381 học viên thuộc 31 lớp. Tạo 313 hồ sơ và 12 lớp, cập nhật lớp 41/68 hồ sơ đã khớp. Giữ 78 cờ Online, lịch, điểm danh, học phí và kỳ lương. Đưa lên Kanban Giáo viên (đơn giá chỉ Quản lý), Kanban và bộ lọc Học viên, Học GVNN (Online), nhãn Buổi Testing, popover Đánh dấu nghỉ và quản lý lớp ở hồ sơ. Nâng cấp `edu_gvnn` 17.0.1.19.2 và `edu_session_review` giữ 17.0.2.3.5. So khớp 23 bảng sau upgrade, kiểm tra view/CSS và phục hồi 24 cron/worker. HTTPS login và tunnel 200. Backup `C:\KimAcademy\backups\offline-roster-prod-20261211-r2`, log/biên nhận `C:\KimAcademy\incoming\offline-roster-prod-20261211-r2`. Lượt đầu tự rollback vì kiểm tra tính cả trường sắp xếp mới. Đã xác nhận 23 bảng dữ liệu cũ khớp trên DB cách ly trước khi chạy lại.

**11/12 — Dev .105 cập nhật danh sách offline Kim English.** Rà 383 dòng trạng thái đang học thuộc 31 lớp, khớp 381 hồ sơ. Tạo 315 học viên và 13 lớp, cập nhật lớp cho 40 trong 66 hồ sơ đã khớp, 26 hồ sơ đã đúng. Alex và Robert học hai lớp, hai hồ sơ Khánh Vy và hai hồ sơ Minh Khang được giữ riêng. Đối chiếu Tú Anh LUCIE với LUICE trong Excel, giữ tên hồ sơ trên hệ thống. Giữ 76 học viên Online và trạng thái GVNN của hồ sơ cũ, giữ nhóm ONLINE khi có. Chỉ nhập hồ sơ và lớp. Checkpoint buổi học, điểm danh, học phí và kỳ lương khớp trước/sau. Backup `C:\ProgramData\KimAcademySourceCopies\offline-roster-dev105-20261211\before.dump`, biên nhận `artifacts/offline-roster-dev105-20261211/receipt.json` tại workspace D:.

**11/12 — Dev .105 có ô Học GVNN (Online) và lọc nhanh học viên.** Nâng cấp `edu_gvnn` lên `17.0.1.19.2`, đánh dấu 76 hồ sơ có tên trong lịch buổi GVNN thường. Ô này chỉnh được trong hồ sơ. Lọc Online dùng cùng lọc học phí trên Danh sách và Kanban. Cùng đợt, bỏ quản lý lớp trên buổi học, giữ nhiều lớp trên hồ sơ và đủ 90 liên kết lớp hiện có. Đánh dấu nghỉ chuyển học viên sang vắng, mở lại khôi phục điểm danh trước khi hủy. Chrome kiểm tra lọc, chuyển view, form, 1366/390 px và bundle JS/CSS. Kiểm thử Odoo đạt 58/60, hai bài cũ về nhãn nhật ký và migration gặp tuần khóa tái hiện trên source trước deploy. DB neutralized, cron và tích hợp gửi thật tắt. Backup `artifacts/dev105-backups/before-20261211-152007.dump`, log `C:\ProgramData\KimAcademySourceCopies\student-online-dev105-20261211`.

**11/12 — Dev .105 thiết kế lại thẻ Kanban Học viên.** Tách nhận diện và trạng thái khỏi khối số dư, tăng cỡ tiền, tô khối học phí đỏ/vàng theo cảnh báo và cho tên dài xuống dòng. Giữ thứ tự cảnh báo, liên hệ, bộ lọc và đường mở hồ sơ. Đã nâng cấp `edu_gvnn`, kiểm tra trực quan và tự động ở 1366/390 px, kiểm tra lọc và mở Form bằng dữ liệu giả. Đã dọn hồ sơ/tài khoản thử, giữ DB neutralized và cron/tích hợp gửi thật tắt. Backup `artifacts/dev105-backups/before-20261211-113853.dump` và `artifacts/dev105-backups/before-20261211-114422.dump`, log dưới `C:\ProgramData\KimAcademySourceCopies\student-kanban-redesign-dev105-20261211` và `student-kanban-redesign-fix-dev105-20261211`.

**11/12 — Dev .105 mở rộng bộ lọc học phí sang Kanban Học viên.** Kanban và Danh sách cùng thứ tự Hết, Gần hết, còn lại. Nút Hết dùng màu đỏ, Gần hết dùng màu vàng, trạng thái lọc giữ khi chuyển chế độ xem. Nâng cấp `edu_gvnn`. Chrome kiểm tra 1366/390 px, thứ tự, màu, lọc và chuyển view, bundle JS đạt. DB neutralized, cron/tích hợp gửi thật tắt. Backup `artifacts/dev105-backups/before-20261211-113412.dump`, log `C:\ProgramData\KimAcademySourceCopies\student-fee-kanban-dev105-20261211`.

**11/12 — Dev .105 ưu tiên cảnh báo học phí trong Danh sách học viên.** Hết học phí, Gần hết học phí rồi đến nhóm còn lại. Hai nút lọc nhanh đồng bộ với thanh tìm kiếm và có thể bật cùng lúc. Đã nâng cấp `edu_gvnn`, kiểm tra thứ tự trên dữ liệu hiện có, Chrome 1366/390 px, CSS/JS và console đạt. DB neutralized, cron và tích hợp gửi thật tắt. Backup `artifacts/dev105-backups/before-20261211-112903.dump`, log `C:\ProgramData\KimAcademySourceCopies\student-fee-list-dev105-20261211`.

**11/12 — Dev .105 có nhãn Buổi Testing và popover Đánh dấu nghỉ.** Nhãn hiện ở Điểm danh, Video, Nhận xét. Popover form và danh sách có Không nổi bật, Có chỉ bật khi có roster buổi thường. `edu_gvnn,edu_session_review` đã nâng cấp. Browser dev kiểm tra ba tab, form, đóng popover không ghi dữ liệu, kích thước 1366/390 px, CSS/JS và console đạt. Luồng ghi Có/Không, lương và học phí đã thử trên DB local tách biệt. Dev neutralized, cron và tích hợp gửi thật tắt. Backup `artifacts/dev105-backups/before-20261211-111405.dump`, log `C:\ProgramData\KimAcademySourceCopies\session-cancel-testing-dev105-20261211`.

**10/12 — Production .128 sửa ngắt trang PDF Chi tiết tiết dạy.** Nâng cấp `edu_gvnn` với một file QWeb. PDF chi tiết chỉ hiện tiêu đề cột ở đầu bảng giáo viên để tránh đè chữ ở trang tiếp theo. Đã xuất thử Agency 10 trang và GV trực tiếp 12 trang trên production; kiểm tra trực quan điểm ngắt trang trên dev với 29 tiết mỗi mẫu. 22 bảng nghiệp vụ khớp checkpoint, 24 cron và cờ worker đã phục hồi, HTTPS/tunnel 200. Backup `C:\KimAcademy\backups\payroll-pdf-page-break-prod-20261210`, log `C:\KimAcademy\incoming\payroll-pdf-page-break-prod-20261210`.

**10/12 — Dev .105 sửa ngắt trang PDF Chi tiết tiết dạy.** Bảng in chỉ hiện tiêu đề cột ở đầu mỗi bảng giáo viên và để bảng tự ngắt trang. Xem trước vẫn có thẻ tên và cuộn ngang. Đồng bộ cả phần Ngày và cách xuống dòng tên khi in từ production trước đó. `edu_gvnn` đã nâng cấp. Hai mẫu QA có 29 tiết mỗi mẫu, 6 trang mỗi PDF. Kiểm tra ảnh đầu từng trang chi tiết và tọa độ chữ: đủ các dòng theo thứ tự, không lặp hoặc chồng tiêu đề. HTTP 200, DB neutralized, cron/tích hợp gửi thật tắt. Backup `artifacts/dev105-backups/before-20261210-115231.dump`, log `C:\ProgramData\KimAcademySourceCopies\payroll-pdf-page-break-dev105-20261210`.

**10/12 — Production .128 sửa tràn tên học sinh trong PDF đối soát.** Thay riêng `edu_gvnn/report/payroll_report.xml`. Bản in có cột rộng cố định, bỏ khung tên và cho xuống dòng trong ô, giữ nhãn Nghỉ. Bản xem trước giữ thẻ. Đã kiểm tra ảnh PDF với tên dài giả trên dev, xuất thử Agency (10 trang) và GV trực tiếp (12 trang) trên production. 22 bảng khớp checkpoint, worker/cờ và 24 cron phục hồi, HTTPS/tunnel đạt. Backup `C:\KimAcademy\backups\payroll-pdf-student-wrap-prod-20261210`, log `C:\KimAcademy\incoming\payroll-pdf-student-wrap-prod-20261210`.

**10/12 — Production .128 rút gọn cột ngày trong Chi tiết tiết dạy.** Bỏ cột Tuần và dòng thứ ở cả hai bảng đối soát. Cột Ngày chỉ hiển thị `dd/mm/yyyy`, dòng tổng căn theo 7 cột. Nâng cấp `edu_gvnn`; HTML xem trước và cả hai PDF production đạt, CSS và HTTPS/tunnel đạt, 22 bảng khớp checkpoint và 24 cron cùng cờ worker đã phục hồi. Backup `C:\KimAcademy\backups\payroll-date-only-prod-20261210`, log `C:\KimAcademy\incoming\payroll-date-only-prod-20261210`.

**09/12 — Production .128 nhận Kanban Học viên và giao diện đối soát từ dev.** Menu Học viên mặc định Kanban, còn Danh sách/Form. Nút Đối soát gộp hai lựa chọn Agency/GV trực tiếp. Chi tiết tiết dạy có nhãn tuần, ngày/thứ, giờ và thời lượng, thẻ học viên và nhãn Nghỉ, badge SPEAKING. Giữ nút Tính lương/Chốt lương đã lên trước. Nâng cấp `edu_gvnn`; 22 bảng khớp checkpoint, phục hồi 24 cron và cờ AI/video/Zalo, Zalo bridge không restart. Hai mẫu PDF A4 ngang xuất được (9 trang Agency, 10 trang GV trực tiếp), bundle CSS/JS thực tế và HTTPS/tunnel đạt. Kiểm tra trình duyệt 1366/390 px thực hiện trên dev. Backup `C:\KimAcademy\backups\kanban-student-payroll-ui-prod-20261209`, log `C:\KimAcademy\incoming\kanban-student-payroll-ui-prod-20261209`.

**09/12 — Production .128 cập nhật hai nút Tính lương và Chốt lương.** Ghép đúng hai thay đổi XML/SCSS lên nền production, nâng cấp `edu_gvnn`. View và CSS backend đã kiểm tra; hộp thoại chốt và hai kích thước 1366/390 px được thử trên dev. 22 bảng nghiệp vụ khớp checkpoint, khôi phục 24 cron và cờ worker theo snapshot, HTTPS/tunnel 200. Backup DB, filestore, Zalo và source tại `C:\KimAcademy\backups\payroll-action-buttons-prod-20261209`, log trong `C:\KimAcademy\incoming\payroll-action-buttons-prod-20261209`.

**09/12 — Dev .105 thêm Danh sách học sinh và badge SPEAKING vào chi tiết hai bảng đối soát.** Bỏ hai cột Trạng thái và Loại buổi. Badge thay nhãn Loại lớp ở buổi testing. Giữ danh sách điểm danh của buổi học, hiển thị dấu gạch khi buổi testing chưa có học sinh trong dữ liệu. Đã kiểm tra xem trước ở 1366/390 px và hai PDF trên kỳ thử đã chốt, đối chiếu tiền giữ nguyên. Nâng cấp `edu_gvnn`, backup `artifacts/dev105-backups/before-20261209-215117.dump`, log tại `C:\ProgramData\KimAcademySourceCopies\payroll-report-students-dev105-20261209`.

**09/12 — Dev .105 gom hai nút đối soát thành dropdown cạnh tiêu đề Kỳ lương.** Hai mục Agency và GV trực tiếp mở đúng wizard. Kiểm tra browser 1366/390 px và cú pháp bundle JavaScript đã biên dịch đạt. Nâng cấp `edu_gvnn`, backup `artifacts/dev105-backups/before-20261209-214550.dump`, log tại `C:\ProgramData\KimAcademySourceCopies\payroll-reconciliation-dropdown-dev105-20261209`.

**09/12 — Production .128 đã có wizard xem trước cho Đối soát Agency và GV trực tiếp.** Áp dụng 9 file, nâng cấp `edu_gvnn`. Quản lý mở được cả hai wizard và xuất PDF A4 ngang, 7 trang mỗi mẫu trên dữ liệu kiểm tra. Bảng in dùng chung mẫu với xem trước, CSS bundle đạt. 22 bảng nghiệp vụ khớp checkpoint, giữ khóa kỳ lương và giá trị Agency. Đã phục hồi 24 cron và cờ AI/YouTube/Zalo, đăng nhập HTTPS và tunnel trả 200. Backup tại `C:\KimAcademy\backups\payroll-report-preview-prod-20261209`, log tại `C:\KimAcademy\incoming\payroll-report-preview-prod-20261209`.

**09/12 — Dev .105 có wizard xem trước cho Đối soát Agency và Đối soát GV trực tiếp.** Hai wizard dùng chung mẫu với PDF A4 ngang. Giữ phạm vi khoản lương và phần chênh lệch Agency; chi tiết thêm tuần, gộp khoảng giờ, có trạng thái, loại lớp và đơn giá. Kiểm tra hai modal ở 1366/390 px, xuất hai PDF từ fixture khóa kỳ và đối chiếu số lương giữ nguyên. Nâng cấp `edu_gvnn`, backup `artifacts/dev105-backups/before-20261209-184632.dump`, log ở `C:\ProgramData\KimAcademySourceCopies\payroll-report-preview-dev105-20261209`.

**09/12 — Dev .105 đã đồng bộ các commit tới `e74363f`.** Nền GitHub `311d49f` cộng 5 commit đã có ở workspace D:. Bổ sung 26 file còn thiếu, ghép bản sửa quyền Thử lại YouTube và test tương ứng với khóa tuần, xếp hàng thủ công của dev. Giữ các chỉnh sửa riêng và giao diện Kanban/lịch giáo viên. Nâng cấp `edu_video,edu_review_shadow`; 1 test quyền retry trên DB thử đạt. Kiểm tra HTTPS login/lịch 200 và cron/video/review/Zalo đều tắt. Backup `artifacts/dev105-backups/before-20261209-183106.dump`, biên nhận và log ở `C:\ProgramData\KimAcademySourceCopies\dev105-code-sync-20261209`.

**09/12 — Dev .105 mở Kanban mặc định cho menu Giáo viên.** Thẻ có ảnh, loại giáo viên, thông tin liên hệ, link phòng học và lối mở hồ sơ. Giữ tùy chọn Danh sách. Đơn giá 1:1, 1:2 và Speaking Test chỉ hiện cho Quản lý. Đã kiểm tra hai vai trò và mở hồ sơ trên Chrome 1366/390 px, đã dọn hai tài khoản thử. Nâng cấp `edu_gvnn`, backup `artifacts/dev105-backups/before-20261209-172234.dump`, log ở `C:\ProgramData\KimAcademySourceCopies\teacher-kanban-dev105-20261209`.

**09/12 — Dev .105 bỏ Strengths và Areas for improvement khỏi Session Review.** Đã thử trên báo cáo có dữ liệu của cả hai mục ở 1366/390 px. Phạm vi là modal trên lịch riêng giáo viên. Nâng cấp `edu_gvnn`, backup `artifacts/dev105-backups/before-20261209-171308.dump`, log ở `C:\ProgramData\KimAcademySourceCopies\teacher-review-compact-dev105-20261209`.

**09/12 — Dev .105 chuyển nút Session Review vào Notes và bỏ cột Actions.** Modal lịch riêng nhấn mạnh thời lượng, điểm, nhận xét tổng quan, ưu điểm và điểm cần cải thiện. Giữ điểm thành phần, dẫn chứng và nguồn video. Đã kiểm tra trên báo cáo dev thật ở 1366/390 px, kiểm tra nút trên link riêng, đóng modal trả focus và lịch công khai. Nâng cấp `edu_gvnn`, backup `artifacts/dev105-backups/before-20261209-170359.dump`, log tại `C:\ProgramData\KimAcademySourceCopies\teacher-review-notes-ui-dev105-20261209`.

**09/12 — Production .128 đã có Score và Teaching time trong Notes trên link lịch riêng giáo viên.** Ghép 6 file vào nền production, nâng cấp `edu_gvnn,edu_session_review`. Bảy kiểm thử trên bản sao production đạt, 22 bảng nghiệp vụ khớp checkpoint và 55 buổi đã được đối chiếu quy tắc chọn số liệu. Link riêng trả số liệu và màu giống Điểm danh, link xem theo tên không lộ hai chỉ số, mã chỉnh sửa sai trả 403. Đã kiểm tra HTTPS, CSS, JS và tunnel. Khôi phục đủ 24 cron cùng cờ worker AI, video và Zalo. Bản sao lưu DB, filestore, Zalo và source tại `C:\KimAcademy\backups\teacher-review-metrics-prod-20261209`, log trong `C:\KimAcademy\incoming\teacher-review-metrics-prod-20261209`. Gói này áp dụng riêng hai badge, giữ cảnh báo hiện có ở production.

**09/12 — Dev .105 hiển thị Score và Teaching time trong Notes trên link lịch riêng của giáo viên.** Dùng cùng số liệu và ngưỡng màu với cột Nhận xét của tab Điểm danh. Link xem theo tên giáo viên giữ cảnh báo cũ, không đưa điểm và thời lượng lên trang công khai. Đã đối chiếu dữ liệu dev, kiểm tra 5 báo cáo lệch nguồn, Chrome 1366/390 px và mô phỏng lưu Drive để kiểm tra badge cũ biến mất. Nâng cấp `edu_gvnn,edu_session_review`. Sao lưu trên .105 tại `artifacts/dev105-backups/before-20261209-151722.dump`, log tại `C:\ProgramData\KimAcademySourceCopies\teacher-review-metrics-dev105-20261209`.

**09/12 — Dev .105 hiển thị badge SITE DEV ở góc dưới bên phải.** Nâng cấp `edu_gvnn`. Badge dùng bố cục Odoo chung và trang lịch giáo viên, chỉ bật khi `database.is_neutralized` có giá trị đúng. Kiểm tra Chrome ở 1366/390 px trên trang chủ, đăng nhập và lịch giáo viên, kiểm tra bố cục quản trị và điều kiện hiển thị trong Odoo Shell. Trang đăng nhập production không có badge. Bản sao lưu DB trên .105 tại `artifacts/dev105-backups/before-20261209-150414.dump`, log tại `C:\ProgramData\KimAcademySourceCopies\site-dev-badge-20261209`.

**09/12 — HTTPS dev .105 bỏ bước OTP Cloudflare.** Route `dev.kimacademy.uk` tắt `Protect with Access` và ứng dụng Access riêng `dev` dùng Bypass/Everyone. Giữ chính sách Allow cũ để có thể bật lại. Kiểm tra ẩn danh `/web/login` và lịch xem theo tên giáo viên trả 200, `/web` chuyển về login Odoo, mã chỉnh sửa sai trả 403. Production `/web/login` trả 200. Xem [DEV_SERVER_105.md](DEV_SERVER_105.md).

**09/12 — Dev .105 đã đồng bộ DB/filestore từ production và cập nhật lịch giáo viên.** Cột Notes giải thích lỗi đọc/tải Google Drive bằng tiếng Anh. Link lịch riêng có thông báo trên web. Khớp dữ liệu trước và sau nâng cấp ở 5 bảng, gồm 586 buổi học, và xác minh 318 cặp tệp/checksum. Trang đăng nhập, lịch riêng và endpoint thông báo trả HTTP 200 tại origin, với một buổi có cảnh báo Drive. Dev đã tắt cron và tích hợp gửi thật, đồng thời cấp lại link lịch riêng cho 7 giáo viên. Đã giữ DB/filestore cũ `kimacademy_before_20261209` và `dev-original.dump` trong `C:\ProgramData\KimAcademySourceCopies\teacher-drive-dev105-20261209`, cùng log `verify.out.log`, `upgrade.err.log` và `business-audit.txt`. Production chỉ được đọc để tạo bản sao tại `C:\KimAcademy\backups\teacher-drive-dev105-20261209`.

**09/12 — Production .128 đã có Nhận xét học sinh từ Kim Worker.** Đối chiếu đủ 9 file gói `edu_review_shadow` 17.0.1.8.0 và 17 file release Buổi học/Kỳ lương. View Quản lý đọc được 1 nhận xét học sinh. 24 cron và cờ AI/YouTube/Zalo khớp biên nhận khôi phục. HTTPS, tunnel và worker .36 đều trả HTTP 200. Hai model tách giọng có mặt, worker cấu hình rõ ngưỡng 1.1. GitHub ở `311d49f`, local ở `826fef9`, bốn commit local đã được đối chiếu với source triển khai. Khác biệt còn lại đã thấy là test local và ngưỡng mặc định trong source worker, trong khi worker production đã đặt ngưỡng 1.1 trong cấu hình. Không triển khai lại. Backup release trước đó tại `C:\KimAcademy\backups\review-feedback-prod-20261209`. Chi tiết sự cố kiểm tra và khôi phục trong [REVIEW_WORKER_SHADOW.md](REVIEW_WORKER_SHADOW.md).

**07/12 — Production .128 đã triển khai ba tab Điểm danh / Video / Nhận xét trong Buổi học, badge màu thời lượng và điểm, cùng video và 50 gợi ý học viên trong chi tiết kỳ lương.** Phát hành 17 file, nâng cấp `edu_gvnn` và `edu_session_review`. Ghép hai file AI để giữ quy tắc chọn báo cáo và chạy lại đang dùng trên production. 16 kiểm thử đúng nền production đạt, đã đối chiếu 20 bảng, quyền theo vai trò và bundle. Khôi phục 24 cron và cờ tích hợp, trang đăng nhập HTTPS và tunnel HTTP 200. Backup `C:\KimAcademy\backups\session-tabs-payroll-prod-20261207`, biên nhận `artifacts/session-tabs-payroll-prod-20261207/result.txt`. Chưa thao tác trên dữ liệu thật qua phiên đăng nhập production.

**07/12 — Dev .105 tăng giới hạn lọc học viên trong Các tiết dạy lên 50 gợi ý.** Kiểm thử ô trống và tìm tên Việt/Anh với 65 học viên mẫu. Bundle thực tế có mốc 50 và qua Node, origin HTTP 200. Backup source và log `C:\ProgramData\KimAcademySourceCopies\payroll-student-limit-dev105-20261207`.

**07/12 — Dev .105 có cột Link Video trong Chi tiết theo giáo viên → Các tiết dạy.** Ô trạng thái Drive/YouTube có dấu tích khi tồn tại link hợp lệ. Nhãn mở link đơn trong tab mới hoặc xổ các phần nếu có nhiều link. Nút chi tiết từng tiết chỉ còn icon. 11 kiểm thử đạt, giao diện và form mở được trong Chrome headless ở 1366/390 px, bundle và origin đã xác minh trên .105. Backup DB `artifacts/dev105-backups/before-20261207-232149.dump`, log `C:\ProgramData\KimAcademySourceCopies\payroll-video-links-dev105-20261207`. Phạm vi triển khai là dev .105.

**07/12 — Dev .105 hiện hai badge Điểm và TG dạy trong cột Nhận xét của tab Điểm danh.** Giữ quy tắc màu và kết quả hiện hành của tab Nhận xét, bấm hai badge mở báo cáo. Trạng thái xử lý, lỗi và kết quả cũ vẫn hiển thị khi thiếu cả hai số liệu. Payload Điểm danh chỉ chứa số liệu, trạng thái và mức màu. Đã thử 1366/390 px, mở form báo cáo, kiểm tra quyền và bundle trên .105. Nâng cấp `edu_session_review`, backup DB `artifacts/dev105-backups/before-20261207-230811.dump`. Log `C:\ProgramData\KimAcademySourceCopies\session-attendance-metrics-dev105-20261207`. Phạm vi triển khai là dev .105.

**07/12 — Dev .105 tô màu thời lượng và điểm độc lập trong tab Nhận xét.** Giờ dạy dùng ngưỡng 20/25 phút cho tiết 30 và 45/50 phút cho tiết 60, các thời lượng lịch khác dùng màu trung tính. Điểm đỏ dưới 6, vàng từ 6 đến dưới 8, xanh từ 8. Đã kiểm thử các mốc trên DB local và Chrome headless 1366/390 px. Khởi động lại web dev để nạp mã Python và assets, bundle/Node và HTTP origin đạt. Backup source và log `C:\ProgramData\KimAcademySourceCopies\session-review-colors-dev105-20261207`. Phạm vi triển khai là dev .105.

**07/12 — Dev .105 có tab Nhận xét trong Lịch học → Buổi học.** Action 321, 10 cột chỉ xem cho Quản lý, gồm thời gian dạy/tổng video, điểm /10 và tất cả cảnh báo AI đã ghi nhận. Dùng chung kết quả với form, hiển thị trạng thái khi báo cáo chưa xong hoặc lệch nguồn. Giữ tuần mở và bộ lọc khi chuyển tab. Chrome headless 1366/390 px đạt, quyền Giáo vụ bị chặn cả khi mở trực tiếp. Trên .105 đã đọc 30 báo cáo mẫu, xác minh bundle và origin HTTP 200. Nâng cấp `edu_session_review`, backup DB `artifacts/dev105-backups/before-20261207-224241.dump`, log `C:\ProgramData\KimAcademySourceCopies\session-ai-review-tab-dev105-20261207`. Phạm vi triển khai là dev .105.

**07/12 — Dev .105 gộp hai tab Buổi học vào thanh thao tác.** Tab đang mở có nền màu chính. Trên màn hình hẹp, hai tab chia đều một hàng. Nút Thiếu YouTube trong tab Video đồng bộ hai chiều với bộ lọc tìm kiếm hiện có. Chrome headless xác minh bố cục 1366/390 px, lưu dòng khi chuyển tab và hai cách bật/tắt bộ lọc. Cập nhật ba file asset, biên dịch bundle trên .105, origin HTTP 200. Backup source và log `C:\ProgramData\KimAcademySourceCopies\session-compact-toolbar-dev105-20261207`. Phạm vi triển khai là dev .105.

**07/12 — Dev .105 gộp Điểm danh và Video vào Lịch học → Buổi học.** Hai tab tái sử dụng cấu hình cột và nút hiện hành. Khi chuyển tab, giữ bộ lọc dùng chung và trạng thái mở tuần, lưu dòng đang sửa và bỏ chọn dòng. Bộ lọc Thiếu YouTube được nhớ riêng ở tab Video. Dashboard mở Video qua action cũ. 13 kiểm thử đạt. Chrome headless trên dữ liệu thử xác minh ở 1366/390 px, gồm lọc học viên và lưu dòng khi đổi tab. Trên .105 xác minh 1 menu, quyền/nút theo view, bundle và origin HTTP 200. Backup DB `artifacts/dev105-backups/before-20261207-221104.dump`. Log trên .105 tại `C:\ProgramData\KimAcademySourceCopies\session-tabs-dev105-20261207`. Phạm vi triển khai là dev .105.

**04/12 — Production .128 có popover Giờ học viên và lý do tùy chọn cho cả hai cột giờ.** Giờ học viên có lý do riêng, bỏ trống khi sửa trong popover giữ ghi chú cũ. Quyền xem tiền và khóa tuần/kỳ lương được giữ. Đã nâng cấp `edu_gvnn`, đối chiếu 20 bảng, xác minh quyền Quản lý/Giáo vụ và bundle JS/CSS/Owl. Không có lý do học viên cũ cần chuyển. Khôi phục 24 cron và cờ AI/YouTube/Zalo theo trạng thái ban đầu. HTTPS và tunnel HTTP 200. Backup `C:\KimAcademy\backups\optional-billing-hours-prod-20261204` và biên nhận `artifacts/optional-billing-hours-prod-20261204/result.txt`. Chưa thao tác chỉnh sửa buổi học thật trên production.

**04/12 — Dev .105 có popover Giờ học viên và lý do tùy chọn cho cả hai cột giờ.** Bỏ trống lý do trong popover giữ ghi chú đã có. Form buổi học hiển thị hai trường lý do riêng. Giữ khóa tuần/kỳ lương và quyền xem tiền. Đã nâng cấp `edu_gvnn`, 23 kiểm thử local đạt, lưu thử cả hai hệ số trên .105 trong giao dịch rollback, bundle và HTTP origin đạt. Log `C:\ProgramData\KimAcademySourceCopies\student-hours-optional-dev105-20261204` và bản sao DB `artifacts/dev105-backups/before-20261204-110539.dump` trên .105. Chưa kiểm tra giao diện bản này qua phiên đăng nhập và chưa lên production.

**02/12 — Production .128 có dropdown Lọc học viên trong Chi tiết theo giáo viên.** Tìm tên Việt/Anh, chọn đúng hồ sơ, tuần và trạng thái có màu riêng, khoảng cách 24 px trước bảng. Hai menu So sánh worker AI và Đoạn dạy nổi bật chỉ hiện cho Quản lý có quyền khi bật debug. Đã nâng cấp `edu_gvnn` và `edu_review_shadow`, đối chiếu 20 bảng, kiểm tra quyền và bundle, khôi phục 24 cron/cờ worker, HTTPS và tunnel 200. Lần đầu gặp xung đột khi dựng CSS và đã rollback, lần hai dựng bundle trước khi mở web. Sao lưu `C:\KimAcademy\backups\payroll-and-menu-prod-20261202-retry` và biên nhận `artifacts/payroll-and-menu-prod-20261202-retry/result.txt`. Chưa kiểm tra trực quan trên trình duyệt.

**02/12 — Dev .105 đã sửa bố cục ô Lọc học viên.** Ô nhập, nút xóa và biểu tượng có cột riêng. Dropdown bám theo viền ô lọc và có cuộn riêng. Có khoảng đệm 24 px giữa bộ lọc và bảng Các tiết dạy. Đã kiểm tra bundle thực tế và HTTP tại origin, chưa kiểm tra trực quan.

**02/12 — Dev .105 đã làm gọn ô Lọc học viên trong tab Các tiết dạy.** Tên Việt và Anh tách dòng trong dropdown, có nút xóa trong ô và số buổi phù hợp. Chỉ cập nhật ba file assets. Đã kiểm tra template Owl, CSS, bundle JS thực tế và HTTP tại origin. Chưa kiểm tra trực quan do Chrome không kết nối.

**02/12 — Dev .105 có dropdown lọc học viên trong Chi tiết theo giáo viên của Kỳ lương.** Gõ tên Việt/Anh, chọn học viên trong kỳ của giáo viên và lọc theo đúng hồ sơ trên toàn bộ các trang. Tab Các tiết dạy có nhãn màu theo tuần và trạng thái. Đã nâng cấp riêng `edu_gvnn` cho bản đầu, sau đó cập nhật assets dropdown. Xác minh template Owl, bundle JS/CSS và HTTP 200 tại origin. Dev có kỳ tháng 10/2026 (ID 1) với sáu giáo viên để kiểm thử. Log nâng cấp `artifacts/payroll-student-filter-dev105-20261202/upgrade.log` trên .105.

**30/11 — Production .128 đã có Status, Notes và hai mức cảnh báo giờ dạy trên lịch giáo viên.** Tiết 30 phút đỏ dưới 20 và vàng từ 20 đến dưới 25. Tiết 60 phút đỏ dưới 45 và vàng từ 45 đến dưới 50. Điểm danh chỉ xem, POST từ tab cũ trả 403. Hỗ trợ link chỉnh sửa cũ, giữ cập nhật Drive ở tuần mở. Nâng cấp `edu_gvnn` và `edu_session_review`, đối chiếu 20 bảng nghiệp vụ, khôi phục 24 cron và cờ worker gốc, web/tunnel HTTP 200. Sao lưu `C:\KimAcademy\backups\teacher-portal-duration-prod-20261130`, biên nhận `artifacts/teacher-portal-duration-prod-20261130/result.txt`.

**30/11 — Dev .105 có hai mức cảnh báo thời lượng giảng dạy.** Tiết 30 phút đỏ dưới 20 và vàng từ 20 đến dưới 25. Tiết 60 phút đỏ dưới 45 và vàng từ 45 đến dưới 50. Dùng kết quả Nhận xét AI còn khớp nguồn. Mức hiển thị thống nhất ở danh sách, form quản lý và Notes của lịch giáo viên. Đã kiểm tra các mốc trên dev và chạy 39 bài kiểm thử local. Log `artifacts/dev105-duration-severity-20261130/upgrade.log` trên .105. Chưa lên production.

**30/11 — Dev .105 đã có Status và Notes trên hai trang lịch giáo viên.** Điểm danh trên link giáo viên là chỉ xem và yêu cầu lưu từ tab cũ trả 403. Form Drive vẫn dùng được ở tuần mở. Đã nâng cấp hai addon, kiểm tra hai trang HTTP 200 tại origin dev. Log `artifacts/dev105-public-schedule-readonly-20261130/upgrade.log` trên .105. Chưa lên production.

**30/11 — Dev .105 sinh link giáo viên qua `https://dev.kimacademy.uk`.** Đã cập nhật base URL trên DB neutralized và script nâng cấp .105. Đối chiếu thành công sáu link xem và sáu link chỉnh sửa. Cloudflare Access vẫn bật. Xem [DEV_SERVER_105.md](DEV_SERVER_105.md).

**25/11 — Production .128 đã thêm đơn giá Wikus từ 01/01/2026.** Giá 1:1, 1:2 và Speaking Test là 240.000đ cho hệ số 1,0. Đã xác minh giá lưu ở ba buổi Chưa dạy. Wikus chưa có dòng lương. Checkpoint `C:\KimAcademy\backups\stephan-rate-correction-20261125\wikus-before.json`.

**25/11 — Production .128 đã sửa đơn giá Stephan từ 01/01/2026.** Giá 1:1, 1:2 và Speaking Test là 240.000đ cho hệ số 1,0. Đã cập nhật 16 buổi của Stephan và dòng lương tháng 10 từ 1.250.000đ xuống 1.200.000đ, kỳ vẫn đã chốt. Đối chiếu DB xác nhận chưa có buổi Speaking Test của Stephan trong kỳ áp dụng. Sao lưu `C:\KimAcademy\backups\stephan-rate-correction-20261125`. Chi tiết tại [TEACHER_PRICING.md](TEACHER_PRICING.md).

**23/11 — Production .128 chạy shadow review worker nội bộ (`edu_review_shadow` 17.0.1.0.0).** Cài mới addon, không upgrade module khác. Buổi đã có báo cáo Gemini **sau 2026-11-23 01:21:49 UTC** được gửi video Drive → worker .36 (tối đa 20 buổi/ngày); kết quả chỉ lưu ở *Xử lý video → So sánh worker AI*, không ghi báo cáo Gemini/buổi/lương. Lời văn + điểm do Gemini text Free Tier (`gemini-3.5-flash`, transcript đã thay tên), thời gian dạy tính trên .36. 18 bảng nghiệp vụ khớp checkpoint, backup `C:\KimAcademy\backups\review-shadow-prod-20261123`, khôi phục cờ AI/video và 23 cron; cron shadow là cron thứ 24, đang bật (tắt cron để dừng). Gói/script: `C:\KimAcademy\incoming\review-shadow-prod-20261123`. Chi tiết: [REVIEW_WORKER_SHADOW.md](REVIEW_WORKER_SHADOW.md). Script pause của release sau lưu cả cron này vì nó active.

**22/11 — Production .128 dùng nút trực tiếp có icon trên chi tiết Buổi học.** Nhóm nút nhỏ dưới tiêu đề hiển thị theo trạng thái. Nút Đánh dấu nghỉ có viền đỏ, giữ xác nhận và khóa. Sao chép buổi vẫn ở dropdown danh sách. Chỉ thay `edu_gvnn/views/session_views.xml` và nâng cấp `edu_gvnn`. Đã kiểm tra view Quản lý/Giáo vụ, 18 bảng nghiệp vụ giữ nguyên, web/tunnel HTTP 200. Phục hồi cờ worker AI/YouTube đang bật trước deploy và 23 cron. Backup `C:\KimAcademy\backups\session-form-icons-prod-20261122`, biên nhận `artifacts/session-form-icons-prod-20261122/result.txt`. Chưa bấm đổi trạng thái buổi thật trên production.

**22/11 — Dev .105 có icon cho bốn nút trên chi tiết Buổi học.** Dùng dấu tick, mũi tên quay lại, dấu cấm và lịch có dấu tick, kèm nhãn chữ. Đã kiểm tra icon hiển thị và thao tác ở desktop/390px trên fixture dev, HTTP 200. Backup/log `C:\ProgramData\KimAcademySourceCopies\session-action-icons-dev-20261122-a11y`. Chưa deploy production.

**22/11 — Dev .105 dùng nút trực tiếp trên chi tiết Buổi học.** Ngay dưới tiêu đề, Chưa dạy có **Xác nhận đã dạy** và **Đánh dấu nghỉ**. Đã dạy có **Chuyển về Chưa dạy** và **Đánh dấu nghỉ**. Buổi nghỉ có **Khôi phục lịch**. Nút nghỉ viền đỏ, nhóm nút gọn tự xuống dòng, áp dụng hộp xác nhận và khóa kỳ/tuần như cũ. Đã gỡ dropdown thử nghiệm và hai asset tương ứng. Trình duyệt 1440px/390px và chuyển trạng thái trên fixture đạt, 5 test khóa tuần đạt, HTTP 200. Backup/log `C:\ProgramData\KimAcademySourceCopies\session-direct-actions-dev-20261122`. Chưa deploy production.

**22/11 — Dev .105 đã gọn nút trên chi tiết Buổi học.** Bỏ nút Sao chép buổi khỏi form, đổi nút nghỉ thành **Đánh dấu buổi nghỉ** màu đỏ. Tác vụ vẫn có ở dropdown Sao chép lịch của danh sách. Đã kiểm tra view đã nạp và web dev HTTP 200, chưa deploy production. Log nâng cấp `C:\ProgramData\KimAcademySourceCopies\session-form-buttons-20261122-upgrade.log`.

**22/11 — Production đã gỡ Gemini API key theo yêu cầu chuyển về Free Tier.** Đã tắt worker Nhận xét AI, chờ checkpoint advisory rồi gỡ key khỏi ứng dụng. Model cấu hình `gemini-3.5-flash`, chế độ trực tiếp và lịch đêm vẫn còn. Báo cáo 144 từng gặp HTTP 402 khi bắt đầu tải video. Chờ key từ project đã xác nhận Free Tier trước khi bật lại. Không đổi Billing ở Google.

**21/11 — Production .128 đã có Sao chép buổi và popover Giờ giáo viên.** Trong danh sách Buổi học, Quản lý chọn một buổi rồi mở **Sao chép lịch → Sao chép buổi** để giữ học viên, lịch và hệ số ban đầu khi chuyển sang tuần sau. Popover giữ lý do bắt buộc khi đổi hệ số và hiển thị tiền dự kiến cho Quản lý. Nâng cấp riêng `edu_gvnn`, giữ 17.0.1.19.1. Bảy file khớp dev, view và quyền hai nhóm đạt, 18 bảng nghiệp vụ giữ nguyên, JS/CSS build đạt, worker và 23 cron phục hồi, web và tunnel HTTP 200. Backup `C:\KimAcademy\backups\session-copy-teacher-popover-prod-20261121`, biên nhận `artifacts/session-copy-teacher-popover-prod-20261121/result.txt`. Chưa lưu thử trên buổi production. Cấu hình Gemini giữ nguyên.

**21/11 — Dev .105 dùng popover để chỉnh Giờ giáo viên.** Giữ luồng lưu hệ số và lý do. Quản lý thấy tiền dự kiến cập nhật khi gõ; buổi Chưa dạy ghi rõ dự kiến khi xác nhận. Giáo vụ không có quyền đọc giá xem trước. 16 bài kiểm thử đạt, bundle JS/CSS đạt, kiểm tra popover và cập nhật tiền ở 1440px/390px, fixture đã dọn. Backup/log `C:\ProgramData\KimAcademySourceCopies\teacher-hours-popover-dev-20261121`. Chưa deploy production.

**21/11 — Dev .105 có sao chép từng buổi sang tuần sau.** Quản lý chọn một dòng rồi mở **Sao chép lịch → Sao chép buổi** hoặc dùng nút trên chi tiết buổi học. Popup gợi ý cùng thứ, cho đổi ngày và có thể tạo tuần liền kề nếu chưa có. Giữ danh sách học viên, giờ học và hệ số ban đầu, tạo ở trạng thái Chưa dạy rồi mở bản sao. Kiểm tra lịch trùng và khóa kỳ đích. 24 test nghiệp vụ sao chép đạt trước khi chuyển vị trí nút. Đã kiểm tra view mới trong DB. Backup nghiệp vụ `C:\ProgramData\KimAcademySourceCopies\copy-session-dev-20261121-retry`. Chưa deploy production.

**20/11 — Production .128 đã có popup chỉnh Giờ giáo viên trên danh sách Buổi học.** Đã nâng cấp riêng `edu_gvnn` giữ phiên bản `17.0.1.19.1`. View của Giáo vụ và Quản lý, bundle web và đối chiếu 18 bảng nghiệp vụ đạt. Worker và 23 cron phục hồi, Zalo bridge giữ tiến trình, HTTPS 200. Backup `C:\KimAcademy\backups\teacher-hours-popup-prod-20261120`, biên nhận `artifacts/teacher-hours-popup-prod-20261120/result.txt`. Lần đầu tự rollback do lỗi script xác minh, lần chạy lại đạt. Chưa thao tác lưu buổi học thật trên production.

**20/11 — Dev .105 truy cập qua [dev.kimacademy.uk](https://dev.kimacademy.uk/web/login).** Cloudflare Access chỉ cấp cho email đã duyệt, có gửi mã một lần và kiểm tra JWT tại connector riêng. HTTPS chưa xác thực chuyển tới Cloudflare Access, connector và Odoo .105 trả 200 tại loopback, production vẫn trả HTTPS 200. Chưa kiểm tra đăng nhập bằng mã người dùng. Vận hành tại [DEV_SERVER_105.md](DEV_SERVER_105.md), biên nhận `artifacts/dev105-domain-20261120/result.txt`.

**20/11 — Dev .105 có popup chỉnh Giờ giáo viên từ list Buổi học.** Ô giáo viên mở dialog nhập giờ và lý do, lưu chung qua quyền hiện tại. Buổi đã khóa chỉ đọc; dòng đang sửa dở nhận cặp giờ/lý do để lưu cùng dòng. Giờ học viên và quyền xem tiền giữ cấu hình cũ. 15 test đạt, kiểm tra trình duyệt 1440/390px, lưu trùng lý do hợp lệ, thiếu lý do, hủy, dòng khóa và đối chiếu cặp đã lưu. Fixture đã gỡ; bundle Node và HTTP 200 đạt. Backup/log `C:\ProgramData\KimAcademySourceCopies\teacher-hours-popup-dev-20261120`, biên nhận `artifacts/teacher-hours-popup-dev-20261120`. Chưa deploy production.

**18/11 — Production .128 đã có trang Tổng quan tài chính mới.** Menu Báo cáo mở trang action 310 với lọc năm/tháng, bốn chỉ số, biểu đồ tháng bấm được, bảng chi tiết và lối vào pivot. Kỳ lịch sử hiển thị Lãi sau lương. Quyền Quản lý giữ nguyên, Giáo vụ không đọc được API. Đối chiếu tháng 11/2026 thu 15.200.000đ và lãi/lỗ 10.519.583,33đ; 18 bảng nghiệp vụ nguyên vẹn. Dev có 10 test đạt và kiểm tra trình duyệt 1440/390px, bộ lọc, chi tiết/pivot; bundle dev qua Node. Nâng cấp riêng edu_gvnn và khởi động web, Zalo không restart, 23 cron phục hồi, HTTPS 200. Không tạo backup production theo yêu cầu. Biên nhận `artifacts/finance-dashboard-prod-20261118`.

**18/11 — Production .128 đã sửa cảnh báo chuỗi 3 tuần.** HV002 có lịch hủy tuần 104 và xác nhận vắng cả lịch tuần 105–106, được xếp Liên hệ ngay với đúng 3 tuần. Tổng tuần 106 có 2 ca Liên hệ ngay; số học phí vẫn 13 hết/7 gần hết, ghi chú, cảnh báo tuần cũ và 18 bảng nghiệp vụ giữ nguyên. 8 test dev đạt. Chỉ thay hai file Python và khởi động lại web sau checkpoint, giữ tiến trình Zalo, cờ worker và 23 cron phục hồi, HTTPS 200. Không tạo backup mới theo yêu cầu. Biên nhận `artifacts/week-alert-streak-prod-20261118`. Chưa kiểm tra trực quan trình duyệt.

**18/11 — Production đã sắp lại menu Tài chính và Báo cáo.** Tài chính gồm Thu học phí, Kỳ lương, Chi phí khác. Báo cáo gồm Cảnh báo học viên, Tổng quan tài chính, Theo dõi học phí (Thống kê / Tổng hợp tháng / Tổng hợp năm) và Lương giáo viên (Thống kê). Áp dụng năm bản ghi menu và `menus.xml`, giữ action và quyền. Đã kiểm tra menu bằng Quản lý/Giáo vụ, signal cache, HTTPS 200 và tiến trình web giữ nguyên. Không tạo backup mới theo yêu cầu. Biên nhận `artifacts/finance-menus-prod-20261118`; chưa kiểm tra bố cục trình duyệt.

**18/11 — Dev .105 đã sắp lại menu Tài chính và Báo cáo.** Tài chính gồm Thu học phí, Kỳ lương, Chi phí khác. Theo dõi học phí sang Báo cáo với ba mục Thống kê, Tổng hợp tháng, Tổng hợp năm. Lương giáo viên trong Báo cáo có Thống kê; hai mục phân tích cũ trùng chức năng đã ẩn. Giữ quyền và action gốc; xác minh cây menu Quản lý/Giáo vụ, 4 test đạt, 9 bảng nguyên vẹn và HTTP 200. Backup/log `C:\ProgramData\KimAcademySourceCopies\finance-menus-dev-20261118`. Chưa triển khai production.

**18/11 — Dev .105 đã sửa chuỗi 3 tuần chưa có giờ học.** Ca HV002 trên production có lịch hủy tuần 104 và hai buổi xác nhận vắng tuần 105–106. Quy tắc mới tính tuần đã kết thúc có lịch hủy/vắng và tuần đang chạy đã xác nhận vắng toàn bộ lịch. Tuần chưa xếp lịch hoặc còn buổi chờ xác nhận/chưa đến lịch không cộng vào chuỗi. Replay chỉ đọc trên production xác nhận đúng một ca có mẫu 3 tuần này. 8 test dev đạt, HTTP 200. Backup/log `C:\ProgramData\KimAcademySourceCopies\week-alert-streak-dev-20261118`. Chưa deploy production.

**18/11 — Production .128 đã sửa Cảnh báo học viên tuần 106.** Danh sách mặc định tuần hiện tại và tự cập nhật khi mở. Phân biệt đã tham gia (kể cả buổi hệ số 0), vắng xác nhận, chờ xác nhận, chưa đến lịch, chưa xếp lịch và lịch đã hủy. Chuỗi vắng chỉ tính các tuần đã kết thúc có điểm danh vắng. Production có 10 đã tham gia, 1 vắng, 8 chờ, 36 chưa đến lịch, 26 chưa xếp lịch, 0 Liên hệ ngay; học phí vẫn 13 hết/7 gần hết. Ghi chú liên hệ, cảnh báo các tuần cũ và 18 bảng nghiệp vụ giữ nguyên. 7 test dev đạt, quyền Quản lý kiểm tra được, worker/23 cron đã phục hồi. Backup/log `C:\KimAcademy\backups\week-alert-fix-prod-20261118`; biên nhận `artifacts/week-alert-fix-prod-20261118`. Chưa kiểm tra bố cục trình duyệt.

**18/11 — Production .128 đã nhập 24 tháng tổng hợp tài chính đến 27/09/2026.** Báo cáo dùng Excel trước 28/09 và nghiệp vụ từ 28/09. Tháng 09 có 23.916.666,67đ tiền đã học, 8.887.500đ lương, 15.029.166,67đ lãi sau lương. Năm 2025 có 541.363.333,34đ tiền đã học, 246.060.000đ lương, 295.303.333,34đ lãi sau lương. Kỳ lịch sử thiếu chi phí khác để trống lãi/lỗ ghi nhận. 43 dòng nghi trùng và 17 dòng thiếu ngày nằm ngoài số đã nhập; 37 dòng thiếu đơn giá và 4 dòng thiếu GV chưa có lương. Bảo toàn phần lẻ của tổng nguồn trong database, vẫn hiển thị theo VND. 18 bảng nghiệp vụ và số tháng 10 trở đi giữ nguyên; chạy lại tạo 0 dòng, Quản lý xem được và Giáo vụ giữ quyền cũ. `edu_gvnn` giữ 17.0.1.19.1. Backup/log `C:\KimAcademy\backups\finance-history-prod-20261118`, biên nhận `artifacts/finance-history-prod-20261118`. Chưa kiểm tra bố cục trình duyệt.

**18/11 — Dev .105 đã nhập 24 tháng tổng hợp tài chính lịch sử, đến 27/09/2026.** Chỉ thêm dữ liệu `edu.finance.month.history`; bảng báo cáo cộng phần trước mốc với nghiệp vụ từ 28/09, không tính trùng. Hiển thị Lãi sau lương khi kỳ lịch sử thiếu chi phí khác. Tháng 09 dev có 23.916.666,67đ tiền đã học, 8.887.500đ lương. Giữ 43 dòng nghi trùng và 17 dòng có tiền chưa rõ ngày ngoài tổng; 37 dòng thiếu đơn giá và 4 dòng thiếu GV chưa ghi nhận chi phí lương tương ứng. 32 test đạt, 12 bảng giữ nguyên, chạy lại tạo 0 dòng, HTTP 200. Backup/log `C:\ProgramData\KimAcademySourceCopies\finance-history-dev-20261118`; payload, ngoại lệ và receipt tại `artifacts/finance-history-dev-20261118`. Chưa lên production và chưa kiểm tra bố cục trực quan.

**18/11 — Báo cáo tài chính đã lên production .128.** Pivot gộp số thu Excel với phiếu thu theo mốc chốt, tách hoàn học phí và hiển thị lãi/lỗ ghi nhận = tiền đã học − lương GV − chi phí khác. Nhãn báo cáo tài chính, học phí và XLSX xuất mới dùng thuật ngữ nghiệp vụ. Quản lý xem được, Giáo vụ giữ quyền cũ. Tháng 10/2026 thu 31.000.000đ, lãi 19.312.250đ; tháng 11 thu 15.200.000đ, lãi 10.519.583,33đ tại mốc deploy. Báo cáo năm 2025 có thu 657.480.000đ và không có kỳ ghi nhận lãi/lỗ. 681 dòng thu lịch sử và 18 bảng nghiệp vụ giữ nguyên, 23 cron và cờ worker đã khôi phục. Nâng cấp riêng `edu_gvnn`, giữ 17.0.1.19.1. Backup/log tại `C:\KimAcademy\backups\finance-report-prod-20261118`, biên nhận ở `artifacts/finance-report-prod-20261118`. Chưa kiểm tra bố cục trình duyệt.

**18/11 — Dev .105 đã bỏ tên nền tảng khỏi nhãn báo cáo tài chính và học phí.** Đổi sang Phiếu thu học phí, Hồ sơ học viên, Tiền đã học và Số dư cuối kỳ. Kiểm tra nhãn, ghi chú, nội dung XLSX xuất mới, 31 bài kiểm thử, HTTP 200 và 8 bảng nghiệp vụ. Backup/log `C:\ProgramData\KimAcademySourceCopies\report-labels-dev-20261118`. Chưa triển khai production.

**18/11 — Dev .105 đã sửa Báo cáo tài chính.** Pivot gộp thu theo tháng từ Excel với phiếu Odoo sau mốc chốt, tách hoàn học phí và hiển thị Lãi/lỗ ghi nhận = tiền đã học − lương GV − chi phí khác. Biểu đồ mặc định theo lãi/lỗ và danh sách chi tiết ghi rõ nguồn. 31 bài kiểm thử đạt, 8 bảng nghiệp vụ giữ nguyên, view/assets và HTTP 200 đạt. Đối chiếu chỉ đọc production: tháng 10 thu 31.000.000đ, lãi ghi nhận 19.312.250đ; tháng 11 thu 15.200.000đ, lãi ghi nhận 10.519.583,33đ. Dữ liệu buổi học hoặc chi phí hiện có bắt đầu 28/09/2026. Backup và log dev tại `C:\ProgramData\KimAcademySourceCopies\finance-report-dev-20261118`; biên nhận `artifacts/finance-report-dev-20261118/result.txt`. Chưa đưa bản sửa Báo cáo tài chính lên production; chưa kiểm tra bố cục trình duyệt.

**18/11 — Production đã gộp thu Excel vào Tổng hợp tháng và Tổng hợp năm.** Ẩn menu Lịch sử thu theo tháng, giữ chi tiết khi bấm số thu và tab hồ sơ. Tháng 11 dùng lịch sử đến 08/11 và cộng phiếu hợp lệ sau mốc. Đối chiếu production năm 2025 là 657.480.000đ và tháng 11/2026 là 15.200.000đ tại lúc triển khai. Quản lý và Giáo vụ mở báo cáo và chi tiết được. 681 dòng lịch sử và 18 bảng giữ nguyên, HTTPS 200, worker và 23 cron đã khôi phục. Nâng cấp 5 file `edu_gvnn`, giữ 17.0.1.19.1. Bản sao lưu và log tại `C:\KimAcademy\backups\tuition-tracker-merge-prod-20261118`, biên nhận tại `artifacts/tuition-tracker-merge-prod-20261118`. Chưa kiểm tra bố cục trên trình duyệt.

**18/11 — Dev .105 đã gộp lịch sử thu Excel vào Tổng hợp tháng/năm.** Tháng 11 dùng Excel đến 08/11 và cộng phiếu Odoo từ 09/11 theo mốc từng học viên. Menu lịch sử riêng đã ẩn trên dev; chi tiết thu theo tháng vẫn xem được từ báo cáo. Đã kiểm thử 26 ca, kiểm tra năm 2025 là 657.480.000đ và tháng 11/2026 là 15.200.000đ trên dev. Bảy bảng nghiệp vụ giữ nguyên; cấu hình video chỉ đổi dấu thời gian cập nhật khi khởi động. Sao lưu và log ở `C:\ProgramData\KimAcademySourceCopies\tuition-tracker-merge-dev-20261118`. Bản sửa này chưa lên production.

**18/11 — Chỉ dev .105: sửa lỗi quyền khi mở báo cáo AI dùng YouTube.** Log
production báo `edu.session.review.part` / `file_id`. Đối chiếu video upload
chỉ đọc mã Drive nội bộ bằng `sudo()`, giữ ACL báo cáo và trường kỹ thuật.
35 test nguồn YouTube/gợi ý học phí đạt, gồm Quản lý xem trạng thái nhưng không
đọc được file_id trực tiếp. 9 bảng giữ nguyên, API/cron dev tắt. Chưa deploy
production. Log và gói: `artifacts/ai-youtube-acl-dev-20261118`.


**18/11 — Production đã có Lịch sử thu theo tháng.** Mở Tài chính → Theo dõi học phí →
Lịch sử thu theo tháng, hoặc tab cùng tên trong hồ sơ học viên. 681 dòng thu của
181/188 học viên Excel, 24 tháng, tổng 1.115.678.333đ. Tháng 11 chốt đến 08/11,
tổng 15.200.000đ. Liên kết 81 hồ sơ Odoo, các dòng còn lại tra theo mã và tên Excel.
Chỉ đọc, tách khỏi phiếu thu và số dư. Nâng cấp edu_gvnn giữ phiên bản, 6 hash
khớp và 17 bảng nghiệp vụ/cấu hình giữ nguyên. Backup database/filestore/Zalo/source
tại C:\KimAcademy\backups\tuition-monthly-release-20261118. Receipt import
`edu_gvnn.tuition_month_history_20261118`; log/gói cùng tên trong incoming,
receipt local `artifacts/tuition-monthly-release-20261118/result.json`.
Chưa kiểm tra trực quan desktop/mobile và chưa commit/push.


**18/11 — Chỉ dev .105: lịch sử thu học phí theo tháng từ Excel.** Mục Tài chính →
Theo dõi học phí → Lịch sử thu theo tháng và tab trong hồ sơ học viên. Lưu 681 dòng
thu của 181/188 học viên nguồn, 24 tháng có dữ liệu, tổng 1.115.678.333đ. Tháng 11
15.200.000đ chốt 08/11. Có 291 dòng trên dev chưa liên kết hồ sơ, vẫn xem được theo
tên/mã Excel. Chỉ đọc cho Giáo vụ/Quản lý; ngoài phiếu thu và phép tính số dư.
Edu_gvnn upgrade trên dev, đối chiếu 24 tổng tháng và 6 bảng nghiệp vụ, HTTP200.
Các view XML hợp lệ; chưa nghiệm thu trực quan và chưa deploy production.
Gói/receipt `artifacts/tuition-monthly-dev-20261118`, dữ liệu chuẩn hóa từ file (2)
tại `artifacts/tuition-review-20261118/monthly-history.json`.


**18/11 — Production đã chuyển số dư học phí hết tuần 104.** Cập nhật 74 hồ sơ,
tạo 7 hồ sơ Excel đánh dấu còn học, Jessica ID 88/HV088 có 300.000đ. Số dư chốt
hết 08/11/2026 lấy từ Excel AG, ngày bắt đầu 09/11; AE/AF lưu ở lịch sử đã thu/đã học.
Tổng đã thu 741.858.333đ, số dư đầu 71.924.999,68đ, học phí phát sinh tại lúc nhập
9.433.333,33đ. Odoo làm tròn VND theo từng hồ sơ cho số dư hiển thị, tổng lúc nhập
62.491.668đ. Không tạo phiếu thu lịch sử hoặc trừ lại trước 09/11. Các hồ sơ Excel
ngưng học chưa khớp (gồm THÀNH TÀI – PETER) nằm ngoài lô. Không deploy code.
Receipt `edu_gvnn.tuition_week104_20261118`, import key
`excel-tonghop-opening-20261109-week104-v1`. Backup đã xác minh tại
`C:\KimAcademy\backups\tuition-week104-20261118`. Receipt local
`artifacts/tuition-review-20261118/production-result.json`.


**18/11 — Chỉ dev .105: giữ báo cáo AI thành công.** Buổi 674 trên production có
138 hoàn tất và 139 tạo sau nhưng đã hủy trước inference. Dev ưu tiên báo cáo
thành công gần nhất, chặn tạo/chạy trùng, vẫn hiển thị dấu dữ liệu nguồn đã đổi.
Tác vụ trùng chưa gửi được hủy bởi worker; tác vụ đã gửi giữ lịch sử và không gọi
lại. Trang giáo viên dùng cùng kết quả. Nâng cấp edu_session_review giữ 17.0.2.3.5,
145 test đạt, 9 bảng đối chiếu khớp, API/cron dev tắt, chưa deploy .128.
Backup/log: `artifacts/ai-completed-dev-20261118` và thư mục staging cùng tên trên .105.


<!-- ai-youtube-release-20261118 -->
**18/11 — ĐÃ DEPLOY ưu tiên YouTube cho nhận xét AI mới.**9file từ dev,
upgrade riêng edu_session_review giữ17.0.2.3.5. Tác vụ mới kiểm tra YouTube công
khai/đã xử lý theo từng phần, dùng URL trực tiếp; không đạt thì chuẩn bị Drive
trước POST. Báo cáo cũ giữ drive_only; không đổi nguồn/gửi lại khi mất phản hồi.
Tab Video nguồn có nguồn/link/ghi chú; tiến độ là Chuẩn bị video.23test nguồn
và4monitor đạt ở lượt cuối;127hồi quy liên quan đạt trước đó.Production16bảng
giữ nguyên (409buổi/606điểm danh/136videojobs/154reviews/158parts), cấu hình và receipt
quyền chạy lại không đổi.103/141 mất phản hồi giữ nguyên.9hash, view Quản lý
thường, assets và HTTP nội bộ/HTTPS/tunnel/Công dân số8079 đạt; AI/video/Zalo
và23cron phục hồi. Modelgemini-3.8-flash, sync/lịch đêm giữ nguyên.
Backup DB/Odoo/Zalo/source validated+checksum: C:\KimAcademy\backups\ai-youtube-release-20261118.
Gói/log incoming cùng tên; receipt local artifacts/ai-youtube-release-20261118.
Không gửi inference thật để nghiệm thu, chưa QA trực quan desktop/390px hoặc
commit/push. Dev vẫn neutralized/API/cron thật tắt; xem http://127.0.0.1:18069.
<!-- /ai-youtube-release-20261118 -->


<!-- review103-recovery-20261118 -->
**18/11 — Đã dùng quyền phân tích lại AI103 đúng một lần:** báo cáo thay thế
**141**, buổi **639** ngày09/11, Gemini3.8-flash/sync, ưu tiên ngay. Video186MB
đã tải/gửi và xử lý nguồn thành công; inference lúc10:13:28VN không trả phản hồi
trong240giây, log10:17:28VN xác nhận ReadTimeout/retry=False.141 failed,
analysis_started=True, không provider_response/result; không tự gửi lại hoặc reset.
Báo cáo103 giữ nguyên. Quyền người dùng cho103 đã tiêu thụ; không coi đây là quyền
chạy tiếp141. Receipt chống tạo lặp: ir.config_parameter
`edu_session_review.authorized_retry_103_20261118` (source103/replacement141).
Không đổi model/lịch chung/Billing, không restart/deploy. Receipt/log local:
`artifacts/review103-recovery-20261118/`; ops .128:
`C:\KimAcademy\incoming\review103-recovery-20261118`. next_attempt của141 có thể
là lịch dọn file; statefailed/analysis_started ngăn inference tự động.
<!-- /review103-recovery-20261118 -->

**18/11 — ĐÃ DEPLOY Phân tích ngay:**9file edu_session_review từ dev127test đạt,
upgrade riêng addon giữ17.0.2.3.5. Nút ở edu.session/tab Nhận xét AI và form báo cáo
mới nhất, mở wizard chọn model riêng (24 lựa chọn). Production preview bằng Quản lý
thường đạt; chỉ mở wizard/fields_get rồi rollback, không xác nhận chạy video.
Hook bỏ khung đêm riêng report được probe trong savepoint/rollback, tác vụ khác
vẫn giữ lịch.16 bảng giữ nguyên qua upgrade,409 buổi/606 điểm danh/123 video jobs/
140 reviews/144 parts; cache24model, model3.8-flash/sync, lịch00:30–05:30 và toàn
bộ cấu hình/credential/pacing giữ nguyên. Không tạo priority request/inference để
nghiệm thu. AI/video=True, Zalo và23cron phục hồi; HTTP nội bộ/HTTPS/tunnel và Công
dân số8079 đạt200, DB/Zalo healthy. Không restart Docker/VM trong release này.
Backup đầy đủ DB/Odoo/Zalo/source validated +checksum:
C:\KimAcademy\backups\ai-immediate-release-20261118. Gói/log trong incoming cùng
tên; volume có ai-immediate-release-20261118-verification.json/ledger.json/
flags.restored.json. Receipt local artifacts/ai-immediate-release-20261118.
Chưa QA trực quan desktop/390px hoặc inference thật; chưa commit/push. Dev vẫn
neutralized/API/cron gửi thật tắt. Nội dung chỉ-dev bên dưới là lịch sử trước deploy.

**18/11 — Phân tích ngay chỉ trên dev .105:**9file edu_session_review, giữ
17.0.2.3.5. Nút trong edu.session/tab Nhận xét AI và form báo cáo hiện hành mở
wizard chọn model riêng. Chỉ Quản lý, kiểm tra write ACL/rule, tuần khóa/buổi hủy,
Drive/config/cron đang bật; DB neutralized không được xác nhận gửi thật. Xếp ưu
tiên cùng worker tuần tự, trigger cron hiện có, không chạy inference trong HTTP.
Ngoại lệ khung đêm riêng báo cáo có hiệu lực2h; không đổi config hay tác vụ khác.
Giữ global quota/cooldown và giãn inference2phút. Lỗi thật kết thúc ngoại lệ,
retry trở về lịch thường; không xóa intent/response hoặc gửi lại yêu cầu mất phản hồi.
Giữ advisory lock global/report, bấm lại không tạo trùng; reuse pending/safe failed,
giữ tiến độ còn hợp lệ, refresh file quá20h. Done tạo lượt mới, giữ kết quả cũ.
Unknown lịch sử cũng bị chặn. Có audit user/model/error trước reset safe failed;
giữ night counters. Scheduler tách hook chọn bản ghi, ưu tiên đúng report và hook
kiểm tra khung giờ ngay trước POST.127test mock mạng đạt gồm19test mới/concurrency,
9 bảng/config giữ digest; wizard/view/assets đạt, dev đã bật lại nhưng API/cron thật
vẫn tắt. Chưa QA trực quan desktop/390px (browser helper lỗi ở phiên trước), chưa
production/commit/push. Source/DB backup, test và receipt ở
artifacts/ai-immediate-dev-20261118; .105 staging cùng tên dưới
C:\ProgramData\KimAcademySourceCopies. Khi deploy cần upgrade riêng addon,
pause/checkpoint/backup đầy đủ và giữ dữ liệu/intent; không dùng video thật để test.

**18/11 lúc09:05VN — ĐÃ DEPLOY dropdown Gemini:** 6file edu_session_review từ
dev đã qua78test; giữ17.0.2.3.5. Đã nạp24model thật bằng GET metadata, model hiện
tại gemini-3.8-flash/sync và lịch00:30–05:30VN giữ nguyên. Dropdown không tự đổi
reports/queue, danh sách không chứng minh Free Tier/quota/video/schema tương thích.
16 bảng giữ nguyên qua upgrade (409 buổi/606 điểm danh/123 video jobs/140 reviews/
144 parts), chỉ thêm cache metadata cấu hình. Không gửi inference để nghiệm thu;
38/104 vẫn analysis_started=True, không tự gửi lại. AI/video=True, Zalo và23cron
khôi phục; Kim Academy nội bộ/HTTPS/tunnel và Công dân số8079 HTTP200, hai DB healthy.
Trong nghiệm thu phát hiện container không ra được Internet (TCP Google/domain
đều timeout, Windows host kết nối được). Dùng quyền restart Docker .128 người dùng
đã cấp: pause worker/checkpoint rồi cycle Desktop/backend/vpnkit và VM sạch trong
phiên Administrator tương tác. CLI -Restart qua SSH không làm runtime cycle;
-Shutdown dừng VM nhưng giữ Desktop/backend cũ, phải dừng đúng process đã xác minh
đường dẫn khi VM Off rồi khởi động Desktop mới. Egress phục hồi, GET catalog24 đạt.
Không đổi VM resources, network config, image/version hoặc volume. Hai task khôi
phục một lần đã gỡ; không có runner/auto-deploy mới. ir.cron._try_lock tự rollback
cursor khi bận: không bọc cron.write trong savepoint; commit cờ worker trước rồi
chờ cron/lock kết thúc, giữ receipt gốc nếu pause chưa hoàn tất.
Full backup DB/filestore/Zalo/source và checksum đã xác minh:
C:\KimAcademy\backups\gemini-models-release-20261118. Incoming cùng tên có
deployment-result.json, catalog-final.json, CompleteEgress.ps1 và log phục hồi.
Receipt volume gemini-models-release-20261118-catalog-final.json, flags.restored.json;
egress pause receipt gemini-models-egress-recovery-20261118-flags.restored.json.
Receipt local artifacts/gemini-models-release-20261118. Chưa QA trực quan do browser
helper lỗi; chưa commit/push. Chưa tích hợp OpenAI/ChatGPT hoặc bật Billing.

**18/11 — Dropdown Gemini chỉ trên dev .105:** 6 file edu_session_review,
giữ version17.0.2.3.5. Form dùng review_model_choice (Selection không lưu) trên
review_model Char cũ, không đổi ID model trong reports/queue. Nút cập nhật gọi
GET /v1beta/models qua header key, phân trang đầy đủ rồi mới lưu cache; chỉ lấy
Gemini generateContent, loại model chuyên ảnh/giọng nói/embedding. Giữ model đang
cấu hình nếu không được API liệt kê; lỗi giữa chừng giữ cache cũ, thay/xóa key
xóa cache. Không gọi mạng lúc mở form/chọn model. Danh sách không chứng minh
Free Tier/quota/video/schema được hỗ trợ; nút Kiểm tra key/model chỉ đọc metadata.
78test mock mạng đạt (catalog8 +core/RetryAll),9 bảng/config giữ digest, view/fields_get
và CSS bundle đạt. Dev neutralized, API/cron gửi thật tắt, cache chưa nạp thật.
Chưa QA trực quan desktop/390px: công cụ browser lỗi timeoutMs hai lần nên dừng;
không dùng đường vòng. Chưa production/commit/push. Backup source/DB/test logs:
artifacts/gemini-models-dev-20261118; .105 staging cùng tên dưới
C:\ProgramData\KimAcademySourceCopies. Chưa thêm OpenAI provider/switch: API có
billing riêng với Plus; SIWC plan usage cần eligibility/registration, hiện không
hỗ trợ input audio/video hoặc transcription. Chỉ khảo sát tài liệu, không cấp key,
đăng ký partner, gửi dữ liệu học sinh hoặc bật API trả phí.

**17/11 lúc22:35VN — ĐÃ PHỤC HỒI VÀ DEPLOY lịch Gemini3.8:** người dùng cho phép
restart Docker dùng chung; restart service không đủ, đã shutdown/start đúng
DockerDesktopVM, giữ nguyên volume/image/config. DB hai hệ thống healthy; Kim
Academy nội bộ/HTTPS/tunnel và Công dân số8079 đều HTTP200. Incident22:23 bên dưới
đã giải quyết, không còn trạng thái chờ duyệt hoặc web dừng.
7 file edu_session_review đã triển khai/upgrade, giữ17.0.2.3.5; dev100 test mock mạng
đạt. `review_model=gemini-3.8-flash`, sync/Free Tier, `review_off_peak_only=True`,
khung00:30–05:30VN áp dụng cả queue mới/RetryAll/phục hồi. Ban ngày chuẩn bị video;
kiểm tra giờ ngay trước POST, chờ lịch không mất lượt, giữ giãn inference2phút.
Safe queue TTL72h; file Gemini cũ được kiểm tra/làm mới trước inference. Không Batch,
không đổi OAuth/key/Billing. 5 báo cáo ready100/103/106/107/108 đã dời tới
00:30 ngày18/11 (17/11 17:30UTC), không reset attempts.38/104 vẫn bảo vệ vì mất phản
hồi;58/138 done giữ nguyên.16 bảng giữ dữ liệu, chỉ đổi next_attempt/wait_reason
đã ghi receipt;409 buổi/606 điểm danh/123 video jobs/140 reviews/144 AI parts.
Worker AI/YouTube=True, Zalo và đúng23cron phục hồi. Nghiệm thu không gửi inference;
chưa có kết quả đêm đầu, không bảo đảm Google hết503. Chưa QA trực quan/commit/push.
Full backup mới đã kiểm tra pg_restore list/tar/checksum tại
`C:\KimAcademy\backups\ai-offpeak-recovery-20261117`; backup dở cũ giữ riêng.
Incoming vẫn `ai-offpeak-release-20261117`, có Continue.ps1, RecoveryFinalStatus.ps1,
runtime-recovery-complete.json và final.out.log. Volume giữ receipt
`ai-offpeak-release-20261117-schedule-migration.json`/flags.restored.json/ledger.
Bước tiếp: theo dõi queue sau00:30VN, phân biệt503 với429/quyền Drive404;
không tự gửi lại38/104. Dev vẫn neutralized/API/cron gửi thật tắt.

**17/11 lúc22:23VN — triển khai lịch Gemini đang dừng vì runtime .128:**
7 file đã hoàn thiện trên dev .105, 100 test mock mạng đạt; ưu tiên3.8-flash,
chỉ gửi inference00:30–05:30VN, giữ retry ledger/pacing và bảo vệ yêu cầu mất phản hồi.
Production CHƯA nhận source/schema mới. Đã pause worker/23cron, đợi checkpoint,
stop riêng web/Zalo Kim Academy và dump DB hợp lệ; Docker containerd sau đó mất
socket `/var/run/desktop-containerd/containerd.sock` (connection refused) trong
bước backup volume. Web Kim Academy đang dừng; Công dân số8079 vẫn HTTP200.
Đã dừng đúng tiến trình Deploy.ps1/client backup của release để tránh tự tiếp tục;
không restart daemon/backend/VM. Đang chờ người dùng duyệt restart Docker dùng chung.
Backup `C:\KimAcademy\backups\ai-offpeak-release-20261117`: database.dump đã
pg_restore --list đạt; odoo-data.tgz CHƯA kiểm chứng, không coi là full backup.
Receipt host `incoming\ai-offpeak-release-20261117\incident.json`; cờ gốc trong
volume `/var/lib/odoo/ai-offpeak-release-20261117-flags.json`, chưa restore.
Sau khi runtime phục hồi: kiểm tra Công dân số/DB, bảo đảm script cũ đã dừng,
khôi phục dịch vụ Kim Academy hoặc tiếp tục bằng backup đầy đủ đã xác minh;
không chạy lại Deploy.ps1 mù/ghi đè receipt, không reset analysis_started38/104.
Source/model production trước sự cố vẫn3.8-flash; không có inference mới được
gửi để thử lịch. Chưa commit/push. Dev receipt: artifacts/ai-offpeak-dev-20261117;
gói triển khai: artifacts/ai-offpeak-release-20261117.

**17/11 lúc21:49VN — chẩn đoán model503:** production3.8-flash, cooldown=False,
worker vẫn chạy; all-states27queued/4analyzing/1processing/78done/28failed/1cancelled.
58 đã done lúc14:18UTC(21:18VN); active100/103/106/107 còn503.104 ReadTimeout tại
inference, analysis_started=True: KHÔNG tự gửi lại, RetryAll phải bỏ qua.105 Drive
metadata404 cần kiểm tra link/quyền, không phải model. Ba probe dùng câu giả, không
video/học sinh:3.8-flash HTTP503/UNAVAILABLE thông báo high demand sau2.02s;
3.5-flash-lite HTTP200 sau8.1s;3.1-flash-lite ReadTimeout25s. Đây là bằng chứng
quá tải inference3.8 ngay cả input nhỏ; text200 chưa chứng minh video3.5 sẽ thành công.
Chưa đổi model/config/key hay retry video trong audit này. Hướng tiếp: thử một ca
bị từ chối503 rõ ràng trên3.5-lite trước khi chuyển rộng/fallback; không dùng timeout
104/38 để thử. Receipt: artifacts/ai-model-audit-20261117/model-probes.jsonl.

**17/11 tối — đã sửa và tiếp tục hàng đợi AI production:** sau Retry All có34 queued
và58 đang analyzing/3 lỗi503; global cooldown tới14:14:13UTC chặn tất cả. Đã triển
khai8file edu_session_review, giữ version17.0.2.3.5; 93test dev đạt (503/429/pacing/
RetryAll/monitor/core). 503 chỉ lùi riêng báo cáo,429 giữ cooldown chung; trong lúc
chờ hạn mức vẫn chuẩn bị Drive, chặn Gemini upload/poll/inference. Mỗi inference
cách tối thiểu2phút qua review_next_inference_at, checkpoint trước request. Scheduler
yield có wait_reason và next_attempt, không reset attempts/error; list/form hiển thị
lý do chờ. Giữ giới hạn ban đêm và chống gửi lại yêu cầu mất phản hồi.
Backup đầy đủ/checksum: C:\KimAcademy\backups\ai-queue-release-20261117; gói/log ở
incoming cùng tên. 16 bảng/139 reports/143 parts/409 buổi giữ nguyên qua upgrade;
Google credential/model3.8 không đổi. Migration có receipt protected
/var/lib/odoo/ai-queue-release-20261117-cooldown-migration.json: chỉ bỏ global503 khi
khớp lịch58 và không có429 đang chờ; next_attempt58 vẫn14:14:13UTC, không resetledger.
Worker AI/YouTube=True và23cron phục hồi, HTTP/hash/assets/role Quản lý đạt. Theo dõi
13:43UTC: report100 processing/drive_download,193MB/526MB đã tải, attempts0/errorFalse;
58 chờ riêng, không còn chặn queue. Chưa xác nhận toàn bộ35ca đã xong; lỗi provider
vẫn có thể xảy ra. Không tạo báo cáo hoặc inference ngoài hàng đợi người dùng đã gửi.
Chưa QA trực quan desktop/mobile, chưa commit/push. Receipt/test/progress trong
artifacts/ai-queue-dev-20261117 và ai-queue-release-20261117; .105 staging cùng tên.

**17/11 — Retry All đã deploy production:** phát hành11file, sau đó sửa quyền3file
để Quản lý thường đọc trạng thái truyền nội bộ qua helper sudo sau kiểm tra quyền
và record rule, không mở quyền đọc URL/token ra client. 7 test dev có mock mạng đạt,
gồm cả xem trước/xếp hàng bằng Quản lý không có base.group_system. Production đã
kiểm tra preview bằng Quản lý thường (NORMAL_MANAGER_PREVIEW_OK), compiled views,
wizard và tài khoản quản trị. 16 bảng nghiệp vụ/config giữ nguyên: 409 buổi/606
điểm danh/123 video jobs/138 reviews/142 AI parts; báo cáo138 done và model mặc định
gemini-3.8-flash giữ nguyên. Worker AI/YouTube=True, Zalo và23cron phục hồi đúng cờ gốc.
Preview thời điểm deploy:24 video có thể retry,60 AI lỗi gồm34 có thể retry/26 bỏ qua.
KHÔNG xác nhận Retry All hoặc gửi tác vụ thật để thử trên production. Hai addon giữ
version edu_video17.0.1.11.0/review17.0.2.3.5. Backup DB (pg_restore list), Odoo/Zalo
volume/source và checksum tại C:\KimAcademy\backups\retry-all-release-20261117
và retry-all-role-release-20261117; incoming cùng tên. HTTP/hash/assets đạt; không
QA trực quan desktop/390px. Chưa commit/push. Receipt D: artifacts cùng tên release;
test sửa quyền trên .105 trong retry-all-release-20261117/role-tests.err.log.
Các ghi chú chỉ-dev bên dưới là lịch sử trước phát hành. Người dùng Ctrl+F5 rồi mở
Retry All để xem số lượng trước khi xác nhận; phạm vi toàn bộ ca lỗi, không theo filter.

**17/11 — Retry All chỉ trên dev .105:** hai list Xử lý YouTube/Nhận xét AI có nút
Retry All luôn hiện cho Quản lý, mở wizard đếm toàn bộ ca lỗi/có thể thử lại/cần kiểm
tra riêng, không theo selection/filter. Xác nhận chỉ xếp hàng, không gọi mạng/bật
worker. YouTube tiếp tục phiên upload cũ, bỏ uncertain/phiên hết hạn cần đối chiếu,
tuần khóa/hủy/nguồn đổi/kênh đổi/đã có video. AI chỉ sync, báo cáo hiện hành/nguồn
khớp/chưa có response/result và analysis_started=False; inference chỉ retry khi có
HTTP từ chối rõ. Giữ night counters/history, ghi lịch sử manual_retry_all trước
reset attempts; manual_retry_at cấp TTL mới24h, tôn trọng cooldown, dùng model
cấu hình hiện tại, làm mới file Gemini cũ. Không tự gửi lại38/ca mất phản hồi, không
tạo báo cáo mới. Advisory locks và kiểm tra lại trạng thái lúc xác nhận chống trùng.
11 file scoped, source baseline đã đối chiếu/backup, helper backup DB và upgrade
edu_video,edu_session_review, giữ version. 6 test nghiệp vụ đạt (mock toàn bộ mạng),
9 bảng nghiệp vụ/config giữ digest trước/sau, compiled view/wizard đạt. Dev đã bật
lại; cron/credential/worker gửi thật vẫn tắt. Chưa QA trực quan desktop/mobile,
chưa deploy production/commit/push. Receipt/log: artifacts/retry-all-dev-20261117;
trên .105: C:\ProgramData\KimAcademySourceCopies\retry-all-dev-20261117.

**17/11 — AI138 đã phân tích thật thành công:** người dùng yêu cầu chạy thử một
buổi và sửa. Báo cáo138 (buổi674) trước thử vẫn HTTP503/inference trên
gemini-3.5-flash-lite, analysis_started=False, không response/result, không lock;
không reset yêu cầu chưa rõ. Đã giữ advisory lock87425 global/report, sao lưu bản ghi
trước từng đổi model tại /var/lib/odoo/ai138-model-recovery-20261117.json và
ai138-model38-recovery-20261117.json. Thử2.5-flash bị từ chối404 rõ ràng: không còn
cho người dùng mới, dù models.get/list200. Model3.8-flash probe giả200, sau đó
video thật HTTP200 trong40.85s; _apply_result/validate_report chuẩn đạt, state=done,
response/result lưu, source_current=True, ai_review_done=True, đủ mọi vùng nhận xét,
2 student_observations. Kết quả 24 phút/28.82 phút, điểm7.1/10. Model mặc định DB
production đã đổi sang gemini-3.8-flash chỉ sau khi báo cáo thật qua validator.
34 báo cáo failed đủ _safe_night_candidate đã đổi model, KHÔNG gửi inference, không
đổi attempts/night counters/lịch/hạn phục hồi; báo cáo chưa rõ phản hồi (38) giữ nguyên.
Receipt /var/lib/odoo/ai-safe-model-update-20261117.json. Các báo cáo superseded và
done không sửa. Không bật Billing/Batch, không đổi API key, không restart/deploy code.
Source default/dev vẫn3.5; DB production config hiện3.8. Chưa commit/push.
Log đã lọc: artifacts/ai138-live-test-20261117; không lưu phản hồi/video thật vào Git.
Các ghi chú AI138 chưa hoàn tất bên dưới là lịch sử trước lần phục hồi này; lỗi503
provider vẫn có thể tái diễn, không tuyên bố model mới bảo đảm không lỗi.

**17/11 — YouTube99 đã khôi phục, AI138 còn 503:** YouTube đã connected, refresh
Drive/YouTube đạt; channels.list HTTP200 khớp channel_id và expected handle, đủ 3
scope upload/readonly/force-ssl. Job99 queued0% do processing_enabled=False; chỉ có
job99 đang active. Đã kiểm tra nguồn/tuần mở/chưa upload/chưa có URL đích, lưu receipt
`/var/lib/odoo/youtube99-resume-20261117.json`, bật processing_enabled=True lúc
09:11UTC. Job99 done100%, 62.621.545 byte, attempts0/error rỗng, đã có URL YouTube
lúc 09:13UTC. Không tạo yêu cầu mới, không reset job lỗi khác.
YouTube videos.list xác nhận HTTP200, uploadStatus=processed, processingStatus=succeeded,
link trên buổi học khớp; optimization_state=done (ảnh bìa/playlist đã xử lý xong).
AI138 analyzing, video142 ready/ACTIVE còn hạn tới 19/11 09:03UTC, 63.539.941 byte,
1729 giây; countTokens HTTP200 khoảng178092 token. Model gemini-3.5-flash-lite,
attempts1/HTTP503/inference, analysis_started=False; next_attempt/cooldown 17/11
09:37:12UTC (16:37VN). Schema đầy đủ chạy với text giả không video HTTP200 trong
2.08s; không coi kiểm tra giả là video thật thành công. Không gửi lại inference138,
không đổi model/key/Billing hoặc reset cooldown/ledger. Báo cáo137 failed sau4 lỗi503,
night_status waiting. Chưa khắc phục/kiểm chứng thành công AI end-to-end; cần theo dõi
retry138 và điều tra khả năng xử lý video của provider nếu 503 tiếp diễn.
Thử tạo clip tổng hợp để chẩn đoán chưa chạy vì container không có ffmpeg; không cài
thêm phần mềm, không gửi clip thực tế khác để thay thử. Audience đã quan sát trên
Chrome là External/In production; Data Access đã lưu giải trình + Drive productivity,
chưa có demo; danh sách scope khai báo còn youtube rộng/upload/drive.readonly, chưa
khớp code readonly/force-ssl, cần chủ tài khoản chỉnh. Chưa submit verification.

**Kiểm tra lỗi AI/YouTube — 16/11 khoảng 18:15 VN:** project OAuth hiện là
838070859850; Drive connected, refresh HTTP200 và metadata 3 video gần nhất HTTP200,
canDownload=True. YouTube disconnected, không có refresh token, processing_enabled=False
sau lần thay JSON; cần chủ tài khoản kết nối lại YouTube (đã yêu cầu trong hội thoại).
Không bật worker upload khi chưa đủ kết nối. Gemini model gemini-3.5-flash-lite GET200;
1 inference dữ liệu giả, không video/học sinh, HTTP200 trong 1.46s. Báo cáo137 đã
đọc/upload video thành công, file ACTIVE còn hạn đến 18/11 10:07UTC; đang analyzing,
analysis_started=False, 2 lỗi HTTP503, chờ 16/11 11:41:44UTC (18:41VN), không chạy ép.
Các lỗi hiện hành: 28 Drive cũ (quyền nay đã sửa), 6 HTTP503 inference và 1 ReadTimeout.
34 ứng viên an toàn đang chờ phục hồi 00:30–05:30VN, 5 báo cáo/đêm, tối đa 3 đêm;
không reset ledger hoặc vượt hạn. ReadTimeout vẫn manual, không tự gửi lại.
Chưa xác nhận thành công end-to-end trên video thật; không sửa code/restart/deploy,
không đổi key/model/Billing, không retry video hoặc inference thật trong lần kiểm tra.
Receipt: artifacts/google-failure-audit-20261116. Bước tiếp: kết nối YouTube, kiểm tra
đúng kênh/quyền trước bật xử lý; theo dõi kết quả137 và phục hồi đêm theo lịch.

**Đã deploy production — Chính sách bảo mật (16/11):** người dùng duyệt và yêu cầu
deploy bản rút gọn. Đã triển khai 4 file edu_landing từ dev .105, upgrade đúng addon,
giữ version 17.0.1.10.0; công bố https://kimacademy.uk/chinh-sach-bao-mat và liên kết
footer, email quandxbp@gmail.com. Các ghi chú chỉ-dev bên dưới là lịch sử trước phát hành.
Backup đầy đủ DB/filestore/Zalo/source và checksums tại
C:\KimAcademy\backups\privacy-policy-release-20261116; pause/chờ checkpoint trước upgrade.
16 bảng nghiệp vụ, digest cấu hình, nội dung CRM/landing và website cũ giữ nguyên;
374 buổi, 555 điểm danh, 123 video jobs, 137 reviews/141 parts. Phục hồi 23 cron,
review_enabled=True, processing_enabled=False đúng trạng thái trước deploy; không
đổi OAuth/Gemini hoặc gửi thử video. Hash 4 file và HTTP nội bộ/HTTPS/tunnel/Công dân số
đạt; toàn văn công khai/email (Cloudflare bảo vệ email), CSS và JS bundle thực tế đạt.
Chưa QA trực quan desktop/390px. Receipt: artifacts/privacy-policy-release-20261116.
Chưa commit/push. Website đã công bố chính sách; Google OAuth chưa được xác nhận
Publish/verification. Bước tiếp theo: Branding project 838070859850 điền URL privacy,
lưu rồi Audience → Publish app. Trang chính sách không giải quyết thay điều kiện Gemini Free.

**Chỉ dev — biên tập chính sách ngắn gọn (16/11):** rút nội dung khoảng 30%
(1244 → 866 từ theo khoảng trắng), bỏ mô tả cấu trúc nội bộ/token/mã tệp/lịch dọn;
giữ các loại dữ liệu, mục đích, phạm vi Drive/YouTube, video công khai, dữ liệu gửi
Gemini và điều kiện Free, quyền xóa/thu hồi, đồng ý của phụ huynh và email đã chọn.
Chỉ sửa privacy.xml; không đổi chính sách công bố, footer, CSS hoặc dữ liệu. Backup/
upgrade edu_landing trên dev .105; 12 bảng/config và trang khác giữ nguyên; HTTP200
đối chiếu toàn văn render với source đạt, các link và 9 mục còn đủ. Assets đạt,
chưa QA trực quan desktop/mobile. Receipt privacy-policy-concise-dev-20261116.
Vẫn là bản nháp dev chờ duyệt, chưa production/commit/push.

**Chỉ dev .105 — bản nháp Chính sách bảo mật (16/11):** edu_landing bổ sung
views/privacy.xml + privacy.scss; manifest và footer có liên kết chỉ khi trang đã
publish. URL /chinh-sach-bao-mat, email công khai được chủ hệ thống xác nhận là
quandxbp@gmail.com. Trang tạo mới mặc định unpublished (noupdate); chỉ trên dev
neutralized đã publish để xem trước qua http://127.0.0.1:18069/chinh-sach-bao-mat.
Chưa triển khai/công bố trên production; cần chủ hệ thống duyệt nội dung trước.
Nội dung 9 mục phản ánh luồng Drive/YouTube/Gemini, video có thể công khai, dữ liệu
gửi AI, lưu trữ/dọn file, thu hồi quyền và yêu cầu xóa; không tự hứa thời hạn xóa
hoặc không dùng dữ liệu huấn luyện. Điều khoản Gemini Free yêu cầu không gửi dữ
liệu cá nhân: đây là điểm còn phải xử lý cho video học viên, không được coi việc
có trang privacy là đã giải quyết điều kiện xử lý của nhà cung cấp. Không tự bật
Paid Tier, đổi API key, dừng worker production hay gửi thử video trong tác vụ này.
Upgrade edu_landing qua helper có backup: 12 bảng nghiệp vụ/liên hệ/cấu hình và
toàn bộ các trang website cũ giữ nguyên; trang mới/email/provider disclosure/footer
đạt, HTTP anonymous200, CSS/assets và JS thực tế đạt. Desktop/390px chưa QA do
công cụ trình duyệt gặp lỗi trước đó; không lặp thao tác mù. Source/receipt/log:
artifacts/privacy-policy-dev-20261116 và cùng tên trên .105. Chưa commit/push.

**Đã deploy production — cấu hình Google một trang (16/11):** 5 file từ dev .105,
upgrade edu_video17.0.1.11.0 và edu_session_review17.0.2.3.5, giữ version. Ba vùng
Drive dùng chung/Đăng YouTube/Nhận xét AI, OAuth và ngắt kết nối ở Thiết lập nâng cao
thu gọn; phục hồi ban đêm nằm trong AI. Không thay model, token/key hay luồng xử lý.
Preflight 5 baseline và ZIP entry đạt; backup đầy đủ DB (pg_restore list), Odoo/Zalo
data/source và checksums.json: C:\KimAcademy\backups\google-config-release-20261116.
Gói/log trong incoming cùng tên, receipt D: artifacts/google-config-release-20261116.
Pause/chờ checkpoint, đối chiếu 16 bảng nguyên vẹn (374 buổi/555 điểm danh/4 phần,
123 video jobs/136 reviews/140 AI parts/1 kỳ lương/6 dòng/6 giá/8 tuần/296 cảnh báo,
74 học viên/6 GV/23 lớp). Digest cấu hình giữ nguyên cả các tùy chọn người dùng;
không reset OAuth/AI hoặc tạo lượt phân tích. View đầy đủ vùng/nút/secret được che,
CSS/JS thực tế từ HTTPS đạt. Worker AI/video và 23 cron phục hồi theo receipt
/var/lib/odoo/google-config-release-20261116-flags.restored.json; source hash và
HTTP nội bộ/HTTPS/tunnel/Công dân số đạt. Chưa QA trực quan desktop/mobile.
Action cấu hình production295: https://kimacademy.uk/web#action=295.
Hướng dẫn thao tác: GOOGLE_VIDEO_CONFIG.md. Cần người dùng cấp lại quyền Drive
đã invalid_grant ở lần kiểm tra trước; triển khai UI không tự cấp quyền Google.
Chưa commit/push. Các ghi chú chỉ-dev về cấu hình bên dưới là lịch sử trước phát hành.

**Chỉ dev .105 — cấu hình Google một trang (16/11, thay bản 4 tab):**
Google Drive là nguồn dùng chung ở đầu; tiếp theo Đăng YouTube và Nhận xét AI.
Tài khoản đọc Drive/đăng YouTube riêng, key/model Gemini dùng chung. Không notebook;
OAuth JSON và ngắt cả hai kết nối nằm trong Thiết lập nâng cao, mặc định thu gọn.
Tùy chọn ảnh bìa/playlist/ngôn ngữ thu gọn, phục hồi ban đêm nằm trong vùng AI.
Giữ nguyên mọi field/action và các xác nhận xóa/ngắt; không sửa model/luồng xử lý.
Chỉ đổi config.xml/config.scss của edu_video và view review_config_form; night view
đã kế thừa review_config_form từ bản dev trước. Upgrade edu_video,edu_session_review
qua helper có backup. View kế thừa/3 vùng/nút/API key được che, assets và JS bundle
thực tế đạt; 12 bảng nghiệp vụ/liên hệ và toàn bộ giá trị cấu hình giữ nguyên.
Cron/API thật vẫn tắt, HTTP dev200. Chưa QA desktop/390px: Computer Use trước đó
dừng do không xác định URL, không lặp lại thao tác mù. Chưa deploy/commit/push.
Receipt: artifacts/google-config-single-dev-20261116 và cùng tên trên .105.
Xem thử: http://127.0.0.1:18069/web#action=295.

**Chỉ dev .105 — trang cấu hình Google Video (16/11):** 4 tab Google Drive,
YouTube, Nhận xét AI, Thiết lập OAuth; nút của từng dịch vụ đặt trong đúng tab,
phục hồi ban đêm nằm trong AI; hướng dẫn dài và thao tác xóa key được thu gọn.
Ngắt cả Drive/YouTube và nhập lại OAuth có xác nhận rõ phạm vi. Chỉ 5 file XML/SCSS/
manifest, không sửa model hoặc chức năng xử lý. Upgrade edu_video,edu_session_review
qua helper có backup; view kế thừa/đủ fields/actions, 12 bảng nghiệp vụ/liên hệ và
cấu hình giữ nguyên, cron/API dev tắt; assets và bundle JS thực tế đạt.
Source/receipt: artifacts/google-config-ui-dev-20261116. Computer Use dừng do
không xác định URL nên desktop/390px chưa QA. Chưa deploy production/commit/push.
Dev trả HTTP200 nhưng tunnel local18069 bị dừng; đã mở lại qua SSH hidden, chỉ
bind127.0.0.1, HTTP login/CSS/JS tải được. URL cấu hình:
http://127.0.0.1:18069/web#action=295. Tunnel PID/log tại artifacts/dev-access-20261116,
không có scheduled task hoặc cơ chế tự bật sau reboot.

**Production — kiểm tra AI 16/11 lúc khoảng 14:28 VN (chỉ đọc):** có 136 báo cáo
(76 done/59 failed/1 cancelled); xét báo cáo hiện hành theo session.ai_review_id:
72 done, 36 failed. Lỗi hiện hành gồm 29 UserError/drive_metadata, 6 HTTP503/inference
(106–111), 1 timeout inference cũ ID38 (manual, không có quyền gửi lại).
Probe refresh OAuth bằng cấu hình hiện có: Drive HTTP400 invalid_grant, Google báo
Token has been expired or revoked; YouTube HTTP200. Không lưu hoặc in token.
Chưa đủ chứng cứ kết luận token hết hạn do Testing; nếu project còn Testing cần
kiểm tra chính sách 7 ngày. Gemini vẫn sync, model gemini-3.5-flash-lite, key có lưu,
cron bật mỗi phút, không có advisory lock khi kiểm tra; không tạo inference.
Night bật 00:30–05:30 VN, 5 báo cáo/đêm, 3 đêm/báo cáo; 35 waiting, 1 manual.
5 báo cáo đã phục hồi 2 đêm nhưng nay dừng ở quyền Drive; phải reconnect Drive
trước, retry ban đêm không tự sửa invalid_grant. Không đổi cấu hình/reset ledger/
analysis_started hoặc tạo báo cáo thay thế trong tác vụ chẩn đoán này.

**Production — khôi phục đăng nhập admin (16/11):** theo yêu cầu chủ hệ thống,
đặt lại mật khẩu tài khoản admin (res.users ID2) bằng ORM. Đã kiểm tra credential
và đăng nhập HTTP thành công, đóng phiên thử; giữ quyền/công ty/trạng thái tài khoản.
Không restart worker, không đổi dữ liệu nghiệp vụ. Không lưu mật khẩu trong source
hay receipt; biên nhận riêng /var/lib/odoo/admin-password-recovery-20261116.json.

**Đã deploy production .128 — toàn bộ chức năng dev hoàn thiện (16/11):**
68 file thuộc edu_gvnn, edu_session_review, vnpt_hrm_dashboard: xác nhận Đã dạy
mới tính học phí, Monetary VND, Theo dõi học phí (Thống kê/tháng/năm), thống kê
lương giáo viên, các chỉnh sửa Dashboard/phím tắt/trạng thái và danh sách cảnh báo.
Dashboard → Kỳ lương mở Thống kê lương, action production 305; Thống kê học phí 306.
Giữ version GVNN17.0.1.19.1, Review17.0.2.3.5, Video17.0.1.11.0 và dashboard17.0.1.1.0.
Không copy DB/phiếu thu/số dư thử từ dev: dữ liệu đối chiếu Excel vẫn chỉ ở dev,
production hiện chưa có phiếu thu và chưa nhập đợt số dư đầu 01/11.

52 test nghiệp vụ mới chạy trên dev đạt, 7 test quick links đạt; không chạy test
tạo dữ liệu hay gửi/upload/inference thật trên production. Preflight 68 baseline
và từng ZIP entry đạt; 19 khác biệt byte website/login chỉ là xuống dòng, nội dung
giống nhau nên không chép lại. Pause worker/23 cron và chờ advisory checkpoint,
backup đủ DB (pg_restore list), Odoo/Zalo data, source, có checksums.json tại
C:\KimAcademy\backups\dashboard-release-20261116. Gói/log tại incoming cùng tên;
bản source/receipt D: artifacts/dashboard-release-20261116.

Đối chiếu toàn bộ cột cũ của 16 bảng qua JSON trước/sau: 368 buổi, 546 điểm danh,
3 phần video, 98 jobs, 111 reviews/114 AI parts, 1 kỳ lương/6 dòng/6 đơn giá/7 tuần,
222 cảnh báo/74 học viên/6 giáo viên/23 lớp và các khoản tiền giữ nguyên chính xác.
Không nhập hoặc xác nhận lại buổi lịch sử. View/API/ACL/assets đạt; bundle HTTPS
thực tế 4.345.683 byte qua Node classic syntax check, có action/template mới.
68 source hash đạt; AI/video True, cờ Zalo gốc và đúng 23 cron đã phục hồi,
receipt /var/lib/odoo/dashboard-release-20261116-flags.restored.json.
Login nội bộ/HTTPS, tunnel ready và Công dân số8079 đều HTTP200; bridge healthy.
Log startup chỉ còn lỗi legacy thiếu source vnpt_hrm_attendance đã ghi nhận trước
và warning nhãn/icon accessibility; không uninstall module cũ để che log.
Chưa QA trực quan production/mobile. Không pull/commit/push; giữ HEAD a75540e.
Các mục Chỉ dev ngay dưới là lịch sử triển khai, đã lên production theo phạm vi này.

**Chỉ dev .105 — Dashboard → Kỳ lương (16/11):** phím tắt giữ nhãn/icon và
điều kiện chỉ Quản lý, đổi đích sang edu_gvnn.action_edu_payroll_dashboard
(trang Thống kê lương giáo viên), thay cho danh sách kỳ lương. Chỉ một giá trị JS,
không sửa dữ liệu hay menu gốc. 7 kiểm tra quick links đạt; receipt
artifacts/home-payroll-shortcut-dev-20261116. Chưa deploy production/commit/push.

**Chỉ dev .105 — danh sách edu.week.alert (16/11):** cột chính Học viên,
Ưu tiên, Lý do / Hướng xử lý, Số dư học phí, Đã liên hệ và Ghi chú liên hệ.
Badge ưu tiên có icon; lý do là nhãn, hướng xử lý bên dưới; bỏ tô đỏ/vàng cả dòng.
Số liệu tuần chuyển optional hide, vẫn có thể bật lại. Bộ lọc chỉ đổi nhãn, domain
và cách tính giữ nguyên; không có giờ học được ghi rõ, không khẳng định vắng.
Giữ chỉnh sửa contacted/contact_note và xác nhận Ngưng học. Thêm 2 widget readonly,
upgrade edu_gvnn qua helper có backup DB; 12 bảng nghiệp vụ/liên hệ full hash giữ
nguyên, tích hợp/cron tắt. Node kiểm tra mapping/reasons đạt; view/assets và bundle
JS thực tế syntax exit 0. Đã sửa lỗi mã hóa nhãn XML khi ghi file qua PowerShell.
Chưa QA trực quan desktop/390px: Chrome không kích hoạt được, screenshot trả về
cửa sổ VS Code nên không dùng làm chứng cứ và không thao tác tiếp trên ảnh đó.
Receipt artifacts/week-alert-ui-dev-20261116;
snapshot before.zip, log/check scripts. Chưa deploy production/commit/push.

**Chỉ dev .105 — Học viên cần xử lý (16/11):** làm gọn khối preview, gộp mức độ
với tên, nhãn lý do + gợi ý xử lý, số dư dễ đọc. Theo đính chính người dùng, nút
Xem danh sách ở đầu khối mở edu.week.alert của tuần dashboard, priority != ok,
không giới hạn theo 8 ID preview; đã bỏ nút chi tiết hồ sơ từng dòng. Liên kết tên
học viên có sẵn giữ như cũ. Danh sách dùng view cảnh báo tuần hiện có, có contacted/
contact_note để theo dõi liên hệ. Cách tính cảnh báo, dữ liệu và phần dashboard khác
không đổi. Chỉ XML/SCSS, không sửa JS/API/model. Node kiểm tra navigation đạt,
XML/CSS/assets/bundle thực tế đạt; dữ liệu hiện có 68 cảnh báo cần xử lý trong tuần.
Chưa QA trực quan bản sửa; Computer Use lần trước dừng do không xác định URL.
Receipt priority-list-dev-20261116; backup giao diện trước đó priority-panel-dev-20261116.
Chưa deploy production/commit/push.

**Chỉ dev .105 — Thống kê lương giáo viên (15/11):** Tài chính → Lương giáo viên
→ Thống kê; Kỳ lương cũ ở cùng nhóm, giữ action/XMLID và shortcut. Chỉ Quản lý.
Chọn tháng/năm, 4 KPI, biểu đồ 6 tháng/theo tuần, bảng giáo viên, tìm/lọc, modal
chi tiết tiết/ngày/tuần và Excel 2 sheet. Tính trực tiếp paid_hours/teacher_amount,
giữ giá từng tiết/khóa/vắng vẫn trả/Speaking Test; loại ngày tương lai. Không Agency,
không tự tính/chốt/tạo kỳ lương. Không có sổ thanh toán nên không gọi chốt là đã trả.
10 test đạt; view/assets và bundle trình duyệt đạt; full hash 12 bảng nghiệp vụ,
finance và liên hệ giữ nguyên. Dev T11: 54 buổi tính lương, 27,5 giờ, 3.117.500 VND,
5 GV có giờ, 6 dòng theo lịch. Chi tiết/xuất file chỉ tạo transient, tiền Monetary VND.
Đã QA desktop trang chính/bảng GV; modal mở đủ 3 tab, đối chiếu số tiền qua AX.
Ảnh modal bị capture nhầm cửa sổ foreground nên không dùng làm chứng cứ layout;
mobile 390px chưa QA. URL http://127.0.0.1:18069/web#action=308.
Receipt payroll-dashboard-dev-20261115; chi tiết PAYROLL_DASHBOARD.md.
Chưa deploy production/commit/push; version giữ nguyên.

**Chỉ dev .105 — cột Trạng thái buổi học (15/11):** native select hiển thị bằng
nhãn màu có icon: planned xanh dương/đồng hồ, done xanh lá/check, cancel cam/dấu trừ.
Giữ nguyên 3 option, onChange, enterEditMode và props.readonly; dòng khóa vẫn không
cho sửa. Tăng min-width cột state 104 → 132px để đủ nhãn Nghỉ buổi học. Dùng chung
Buổi học và Video buổi học; chỉ sửa session_people.xml/scss và session_list.scss.
Không sửa model/view DB, không đổi trạng thái hay dữ liệu buổi học để thử.
XML/stylesheet/assets/bundle JS đạt; đối chiếu template khác giữ nguyên và điều kiện
paid/week_locked trong cả hai view. Đã QA desktop và mở dropdown/đóng Escape, giữ nguyên Đã dạy; 390px chưa QA trực quan.
Receipt session-status-dev-20261115; chưa deploy production/commit/push.

**Chỉ dev .105 — cập nhật Truy cập nhanh (15/11):** Giáo vụ có Lịch tuần này,
Video buổi học, Học viên, Theo dõi học phí; Quản lý thêm Kỳ lương. Bỏ shortcut Thu
học phí/Xuất điểm danh/Cảnh báo học viên/Tài chính; các menu gốc và khối cảnh báo
vẫn giữ nguyên. Lịch/video tìm edu.week chứa ngày hôm nay mỗi lần bấm, truyền
search_default_week_id và nhóm theo ngày. Chưa có tuần thì báo, không tự tạo/mở
nhầm tuần cũ. Học viên dùng bộ lọc Đang học của action gốc; chống bấm trùng.
7 test mock JS đạt; action/search/default/quyền lương, XML/CSS/assets và bundle JS
thực tế hợp lệ. Đã QA desktop: 5 nút cùng hàng; bấm Lịch tuần này mở facet Tuần 105, 6 buổi; khung chào/phần khác giữ nguyên.
390px chưa QA trực quan; CSS chuyển 2 cột ở mobile. Chưa deploy/commit/push.
Test: node --test scripts/gvnn_checks/test_home_quick_links.mjs
Receipt home-shortcuts-dev-20261115; source chỉ 3 file UI và 1 script test.

**Chỉ dev .105 — làm đẹp riêng khung chào (15/11):** nền sáng pha xanh nhẹ,
viền nhấn xanh, tên người dùng nổi bật, ngày/tuần thành nhãn nhỏ, huy hiệu Kim Academy.
Chỉ 2 file hrm_dashboard.xml/scss; template và CSS bên dưới hero đối chiếu giữ nguyên.
XML/assets/CSS và bundle JS thực tế đạt; không đổi API/model, không chạy test nghiệp
vụ không liên quan. Đã QA desktop qua Chrome native; 390px chưa kiểm chứng do viewport chưa áp dụng trên tab đang mở; phím tắt và bố cục
Dashboard cũ vẫn giữ nguyên. Receipt home-greeting-dev-20261115; chưa deploy/commit/push.

**Dev .105 — khôi phục dashboard ban đầu theo yêu cầu (15/11):** Trang chủ đã
trả về đúng snapshot trước đợt sửa đầu tiên, gồm lời chào, phím tắt (cả Thu học phí,
Xuất điểm danh), KPI/cảnh báo/học viên cần xử lý/biểu đồ ban đầu. Khôi phục cả API
edu.dashboard cũ, không giữ layout/tổng hợp mới. 4 file từ snapshot
home-dashboard-dev-20261115/before; 2 file test dành riêng bản mới được lưu backup
và bỏ khỏi addon. Dashboard Theo dõi học phí/menu/Monetary trong edu_gvnn giữ nguyên.
Từ đây chỉ điều chỉnh từng nội dung theo yêu cầu; không tự làm lại toàn bộ Trang chủ.
Receipt home-original-restore-dev-20261115; chưa deploy production/commit/push.
Kiểm tra API gốc trong rollback, assets/CSS và bundle JS thực tế đạt; full hash 12
bảng nghiệp vụ/liên hệ giữ nguyên. Không chạy lại 10 test bản mới đã được bỏ.

**Dev .105 — đã sửa trang trắng Trang chủ (15/11):** JS mới có BOM trước header
@odoo-module nên Odoo không transpile import, bundle classic báo Cannot use import
statement outside a module. Đã bỏ BOM hrm_dashboard.js, clear cache/build assets.
Bundle tải thực tế qua dev (4.362.981 byte) qua node --input-type=commonjs --check
exit 0; bundle cũ exit 1. Không đổi nghiệp vụ/DB, không restart worker/production.
Cần Ctrl+F5 để tải bundle mới. Chưa kiểm chứng trực quan desktop/390px.
Receipt home-blank-fix-dev-20261115; kiểm tra BOM/bundle ghi thêm trong AGENTS.md.

**Chỉ dev .105 — Trang chủ theo bố cục đã thống nhất (15/11):** giữ Cảnh báo tuần
và Học viên cần xử lý ngay dưới KPI lịch; chọn tuần, biểu đồ ngày và bảng giáo viên.
Video chỉ một cảnh báo buổi Đã dạy thiếu YouTube. Học phí tại hôm nay có nút đến
Thống kê học phí; tiền dạy tháng hiện tại chỉ cho Quản lý, phân biệt chốt với trả tiền.
Bỏ shortcut Xuất điểm danh/Thu học phí và biểu đồ thu chi dài hạn. API chỉ đọc,
không _generate snapshot/can thiệp ghi chú liên hệ; planned không bị coi là vắng.
10 test đạt, XML/JS/assets hợp lệ, full hash 12 bảng nghiệp vụ/ledger/liên hệ nguyên.
Dev tuần 105 có 6 buổi đã dạy, 6 thiếu YouTube, 17 học viên cần theo dõi; lịch mới
đến 09/11. Desktop/390px chưa QA do browser connector lỗi tạo tab.
URL http://127.0.0.1:18069/web#action=286. Chưa deploy/commit/push.
Receipt home-dashboard-dev-20261115; chi tiết HOME_DASHBOARD.md.

**Dev .105 — sửa nút Thu tiền (15/11):** action_new_payment trả explicit views
form phiếu thu và VND mặc định. Dashboard gọi action bằng record học viên đã lưu,
không gọi record quan hệ trên report.new() vì self.id có thể là NewId origin và
không hợp lệ cho JSON RPC. Regression kiểm tra JSON serialization/ID int, form đúng
học viên/VND, và không tạo phiếu thu thật. Receipt tuition-payment-fix-dev-20261115.
Chưa deploy production/commit/push.
Kiểm chứng: 24 test đạt, mở form/JSON đúng; full hash 11 bảng nghiệp vụ và ledger
giữ nguyên, assets hợp lệ, dev neutralized. Chưa QA trực tiếp qua trình duyệt.

**Dev .105 — menu học phí (15/11):** Tài chính → Theo dõi học phí là menu cha,
gồm Thống kê (dashboard hôm nay), Tổng hợp tháng và Tổng hợp năm (12 tháng).
Menu cha không còn action riêng; giữ XMLID/liên kết báo cáo tháng cũ.
Receipt tuition-menu-dev-20261115. Chưa deploy production/commit/push.

**Chỉ dev .105 — dashboard học phí hiện tại (15/11):** menu Theo dõi học phí mở
OWL dashboard theo ngày hôm nay: số dư dương, thiếu tiền, hết/gần hết, thu/đã học
trong tháng, phân bố trạng thái và danh sách ưu tiên; Thu tiền/Chi tiết từng học viên.
Loại phát sinh ngày tương lai; tự tải mỗi phút khi đang xem, ngưng khi mở modal.
Bảng tháng/năm giữ riêng. 23 test đạt; assets và full hash 11 bảng giữ nguyên.
Dev 72 học viên: 5 hết, 12 gần hết; ngày buổi xác nhận gần nhất 09/11, không giả định
đã đủ dữ liệu đến hôm nay. Desktop/390px chưa QA do browser connector lỗi mở tab.
Dev: http://127.0.0.1:18069/web#action=306&menu_id=261. Chưa deploy/commit/push.
Receipt tuition-dashboard-dev-20261115; chi tiết TUITION_CONFIRMATION.md.

**Chỉ dev .105 — Theo dõi học phí đã thu gọn:** mặc định xem theo tháng, 7 cột chính,
3 tổng; Thu tiền và Chi tiết từng học viên. Modal có Thu/Hoàn và các buổi đã trừ tiền.
Tổng hợp năm mở bảng 12 tháng riêng. Đầu kỳ tháng mang cả phát sinh tháng trước;
thu/hoàn/đã học chỉ lấy trong tháng chọn. XLSX theo chế độ tháng/năm.
16 test đạt; dev 72 học viên, thu T11 12 triệu; tiền/lịch/lương/ledger giữ nguyên.
Monetary VND, browser connector vẫn lỗi mở tab nên desktop/390px chưa QA trực quan.
Chưa deploy production/commit/push. Receipt tuition-monthly-dev-20261115; bản đầu
tuition-tracker-dev-20261115. Chi tiết [TUITION_CONFIRMATION.md](TUITION_CONFIRMATION.md).

**Chỉ dev .105 — xác nhận đã dạy và import số dư học phí:** buổi mới/copy mặc định
Chưa dạy, xác nhận hàng loạt, sửa điểm danh/hệ số cập nhật tiền; dự kiến tách thực tế.
65 test đạt, đã nhập 74 số dư đầu 01/11 và 8 khoản thu gộp (12 triệu); 114 bạn chưa
đủ dữ liệu giữ riêng. Đồng bộ phần học phí 21 buổi 01–08/11 từ snapshot production;
74 số dư tại hết 08/11 khớp Excel. Dev chỉ có lịch đến 09/11; ngày thu 01/11 của
phiếu gộp là quy ước. Production chưa áp dụng. Chưa commit/push.
Chi tiết/backup/receipt: [TUITION_CONFIRMATION.md](TUITION_CONFIRMATION.md).

**Chỉ dev .105 — cảnh báo học phí:** bỏ cấu hình Ngưỡng hết; cố định balance <= 0.
Balance = 0 luôn là hết; gần hết chỉ áp dụng số dư dương. Upgrade/recompute 74 học viên,
3 test biên đạt; tiền và các ledger nguyên vẹn. Receipt fee-warning-dev-20261115.
Ô ngưỡng gần hết hiển thị monetary/VND; giữ giá trị cấu hình. Receipt fee-currency-dev-20261115.
Mốc bằng 0 đã điều chỉnh theo yêu cầu mới; receipt fee-zero-dev-20261115.

**Chỉ dev .105 — chuẩn tiền tệ:** 42 trường tiền GVNN/AI/cấu hình chuyển sang
fields.Monetary, VND active, tiền tệ công ty/đơn giá/số dư/ledger lịch sử giữ nguyên.
Widget hệ số dùng formatMonetary; xem TUITION_CONFIRMATION.md trước deploy schema.
Receipt monetary-dev-20261115, phải upgrade edu_gvnn và edu_session_review.
50 test nghiệp vụ + 13 test AI/phân quyền đạt; view/assets hợp lệ, dữ liệu tiền và
biên nhận lịch sử không đổi. Quy ước Monetary/VND đã ghi trong AGENTS.md.


**Đã deploy/bật phục hồi AI production .128 — 14/11/2026:** tự thử lại có giới hạn
trong 00:30–05:30 Việt Nam, sync/Free Tier; 5 báo cáo/đêm, 3 đêm/báo cáo.
74 test hồi quy + 3 test tích hợp dev đạt, mock mạng; full hash dữ liệu/biên nhận cũ
giữ nguyên khi upgrade. 10 source checksum đạt, worker/23 cron khôi phục, HTTP 200.
10 báo cáo đang chờ từ 00:30 ngày 15/11; báo cáo 38 giữ manual, không gửi lại.
Backup C:\KimAcademy\backups\night-recovery-release-20261114. Đêm đầu chưa nghiệm thu.
Dev vẫn neutralized/tắt gửi thật. Chưa commit/push.
Chi tiết, giới hạn và receipt: [AI_NIGHT_RECOVERY.md](AI_NIGHT_RECOVERY.md).

**Đã deploy production .128 — 14/11/2026:** cột GG Drive/Youtube rộng 140px, icon
mở/copy ở hàng dưới, popover/dialog sửa link từng phần có Lưu/Hủy. 7 source checksum,
view/template/assets và full hash dữ liệu đạt; worker/23 cron đã phục hồi. Node check
và 16 backend test đạt trên dev trước deploy. QA trực quan còn hạn chế do Computer Use.
Backup: C:\KimAcademy\backups\video-popover-release-20261114. Chưa commit/push.

**Đã deploy production .128 — 13/11/2026:** hệ số ban đầu/thực tế, form cân đối,
ẩn cột lý do trên list và gợi ý tiền từ AI theo ngưỡng 25/50 phút, làm tròn bước 0,1.
367 buổi giữ nguyên học phí/lương/ledger; 73 gợi ý, 14 giảm. Phiên bản giữ nguyên.
Dev và production đã có các thay đổi này; chưa commit/push. Test dev mới nhất: 14 đạt.
Chi tiết nghiệp vụ: [SESSION_BILLING_BASELINE.md](SESSION_BILLING_BASELINE.md).

Đọc mục này trước, rồi tìm tiêu đề và đọc phần chi tiết liên quan; các mục lịch sử bên
dưới là snapshot theo ngày, không thay thế kiểm tra trực tiếp trước thao tác vận hành.

- Dev chính: .105, `C:\inetpub\wwwroot\vn-hrm`, Compose `kimacademydev105`, DB clone
  neutralized. D: là bản đối chiếu; không copy đè .105. Production: .128,
  `C:\KimAcademy\source`, Compose `kimacademy128`, DB `kimacademy`, kimacademy.uk.
- Release production gần nhất: cột video và popover nhập link, 14/11/2026;
  chi tiết trong mục **Đã deploy cột video và popover nhập link** cuối tài liệu.
- Đã deploy: hai ô chỉ số AI trên form; cảnh báo thời lượng
  giảng dạy và badge Nhận xét trên list; nút Chi tiết chỉ icon; link video có trạng thái
  và nút mở/copy riêng; thu gọn cột Thời gian/Drive/YouTube còn 160/152/152px.
- Chỉnh sửa mới nhất: căn trái riêng tiêu đề Thời gian trong `session_list.scss`
  (Odoo coi field float là cột số). Đã áp dụng D: và dev .105; assets build đạt.
  Receipt/backup: `C:\ProgramData\KimAcademySourceCopies\time-header-align-dev-20261112`.
  Kiểm tra trực quan cuối chưa hoàn tất vì công cụ Chrome không xác định được URL;
  không coi HTTP/build thành công là đã kiểm tra giao diện. Đã deploy ngày 13/11.
- Kiểm tra nghiệp vụ gần nhất cho cảnh báo AI: 3 test `TestReviewDurationWarning`
  đạt ngày 12/11; các lần sửa CSS/nhãn sau đó không chạy lại bộ test này.
- AI đã có phục hồi có giới hạn ban đêm; chưa có kết quả đêm đầu. Đọc
  AI_NIGHT_RECOVERY.md và quyền phục hồi trước xử lý; không gửi lại inference mất phản hồi.
- Working tree có nhiều thay đổi chưa commit. Chưa commit/push trong các tác vụ UI vừa qua.
  Chỉ deploy khi được yêu cầu; giữ quy trình pause/checkpoint/backup trong runbook .128.

Cập nhật **10/11/2026 (UTC+7)**. Số liệu migration bên dưới là snapshot lúc nghiệm thu;
phải kiểm tra lại server trước khi thao tác hàng đợi hoặc dữ liệu.
Vận hành/SSH/backup: [KIMACADEMY_SERVER_128.md](KIMACADEMY_SERVER_128.md).
Danh mục tài liệu: [README.md](README.md).

## Đăng nhập Codex trên .105 — 10/11/2026

Theo yêu cầu rõ ràng của người dùng, đã chuyển phiên ChatGPT hiện có từ máy D:
trực tiếp qua SSH đã pin host key sang profile Administrator .105, ngoài repo.
File auth có ACL riêng chỉ Administrator và SYSTEM; không đưa token vào log/Git.
Cả hai bản CLI đi kèm extension trên .105 đều báo Logged in using ChatGPT.
Reload VS Code để extension nạp phiên; chưa gửi tác vụ model hoặc kiểm tra chat UI.
Mục này thay hướng dẫn tự đăng nhập/chưa chuyển auth trong snapshot dựng máy bên dưới.

## SSH deploy .105 → .128 và chuyển workspace chính — 10/11/2026

Người dùng chuyển sang code trực tiếp **.105 / C:\inetpub\wwwroot\vn-hrm**.
Đã tạo key ED25519 riêng tại profile Administrator .105, không copy private key
máy D: hoặc xuất key mới khỏi .105. SSH alias **kimacademy-production** đã pin
host key .128, BatchMode/IdentitiesOnly/StrictHostKeyChecking bật. Public key comment
`kimacademy-dev105-20261110`, fingerprint
`SHA256:J/U6maeaQq/W7jqBRjTkMqJDh70+EJcCg1xP9/njeIc` đã cấp vào Administrator
.128; key quản trị trước đó và ACL được giữ nguyên byte/SDDL. Backup/receipt:
**C:\KimAcademy\backups\dev105-ssh-20261110**. Không restart sshd/app, không deploy.

Đã thử SSH và SCP trực tiếp từ .105, xác nhận đúng WIN-I5S839ADRT0/Administrator,
repo C:\KimAcademy\source, Docker kimacademy128 đọc được và HTTPS 200. Key không
cho agent/port/X11 forwarding, quyền đăng nhập vẫn là Administrator. Chi tiết cách
dùng/thu hồi: [DEV_SERVER_105.md](DEV_SERVER_105.md). Có task VS Code **Dev105: Check
production SSH (read-only)** và helper `scripts/dev105/Test-ProductionSsh.ps1`.
Giữ bản D: để đối chiếu, không copy đè .105 từ D: sau khi người dùng bắt đầu sửa.
Tài liệu trên .105 đã đồng bộ; không tự bật deploy runner, không commit/push.

## Môi trường phát triển VS Code/Codex trên .105 — 10/11/2026

Theo lựa chọn người dùng, dựng môi trường phát triển tại
**C:\inetpub\wwwroot\vn-hrm / SRV105-QLDA**, project Docker **kimacademydev105**,
DB `kimacademy` lấy từ local D: đã neutralized, không lấy từ production. Hướng dẫn
cho phiên mới: [DEV_SERVER_105.md](DEV_SERVER_105.md). Dùng `compose.dev105.yml`
hoặc `scripts/dev105/Dev-105.ps1`, không dùng Compose gốc/volume rollback.

Git metadata khôi phục từ bundle nhánh feature/edu-gvnn, HEAD a75540e, giữ nguyên
source và thay đổi chưa commit; không copy Git credential hoặc tự commit/push.
Đã cài extension openai.chatgpt và openai.codex-audio 26.1021.22027. Người dùng tự
đăng nhập ChatGPT trong VS Code; không chép auth.json/session/key máy D:. Key SSH
riêng từ .105 để deploy .128 đã cấp theo mục mới phía trên. Node/Python Windows host chưa cài;
Odoo/Python chạy trong image giống local, extension không cần npm global.

Runtime riêng `.env.dev105`/`config.dev105/odoo.conf` được tạo trên .105, Git bỏ qua;
port chỉ 127.0.0.1:8069, không publish PostgreSQL, mạng dev internal. Không có
Zalo bridge, cron threads=0, credential Google/Gemini/SMTP/Zalo bị xóa và các cờ
xử lý tắt. VS Code có task Start/Stop/Status; helper Upgrade backup DB trước sửa
schema và neutralize lại trước mở web. Gói/log dựng môi trường và biên nhận:
`C:\ProgramData\KimAcademySourceCopies\dev-setup-20261110`;
local `artifacts/dev105-setup-20261110/`.

Đã dựng và nghiệm thu: HTTP login/lịch giáo viên 200, task Stop/Start đạt, Git
đúng HEAD/branch và source trước đó giữ nguyên. Native Codex CLI đi kèm extension
chạy được (`0.164.0-alpha.11.1`), nhưng chưa thử chat/model bằng tài khoản người
dùng; cần tự đăng nhập trong sidebar. JS clock check chạy PASS bằng Node đi kèm
VS Code, không cần npm/Python host. 320 buổi/476 điểm danh/1 phần bổ sung/55 video
job/59 review/60 review part/7 tuần khớp hash bản local; 27 file attachment kiểm tra
checksum đạt, assets biên dịch đạt, cron 0 và không còn credential gửi thật.

Engine 20.10 không publish cổng trên network internal: đã thêm service `preview`
chỉ relay TCP localhost:8069 tới web, không có config/data của ứng dụng. Web/DB chỉ
ở network internal; thử TCP ra Internet bị chặn. Nạp đủ cả đường dẫn addon MuK
lồng nhau; cảnh báo legacy vnpt_hrm_attendance đã biết vẫn giữ, không uninstall.
Các container dev chính thức: kimacademydev105-db-1/web-1/preview-1, không còn
container kiểm thử tạm. Runtime secret được Git ignore và ACL riêng. GitHub login/
tác giả commit chưa cấu hình; SSH .105→.128 đã cấp riêng, không sao chép danh tính/key máy D:.
Production .128 và hai task Công dân số Gateway .105 vẫn giữ nguyên/chạy bình thường.

## Copy source sang .105 — 10/11/2026

Theo yêu cầu người dùng đã copy toàn bộ working tree source hiện tại (kể cả file
chưa commit) sang **192.168.110.105 / SRV105-QLDA**, tại
**C:\inetpub\wwwroot\vn-hrm**. SSH Administrator/key quản trị sẵn có; fingerprint
ED25519 đã đối chiếu đúng `SHA256:cp2o3MbZU+1FFTf68A4jghfAjcHtG01sft+eTe9/Gyc`.
Trước copy thư mục đích chưa tồn tại: đây là bản source mới, không có source cũ
tại đường dẫn này để ghi đè. Các mô tả rollback .105 bên dưới là snapshot lịch sử,
không coi thư mục mới này là source rollback cũ hoặc Git checkout đã cấu hình.

532 file source (~22,5 MB), checksum từng file đã đối chiếu. Không copy .git,
artifacts, Excel/import_data, DB/filestore, node_modules/cache, config runtime,
.env thật, OAuth JSON hoặc key. Không dựng/chạy/upgrade dịch vụ trên .105; chưa
cấu hình runtime hay đồng bộ DB. Công dân số Gateway trên .105 vẫn chạy, production
.128 không thay đổi. Gói/manifest/biên nhận trên .105:
**C:\ProgramData\KimAcademySourceCopies\source-20261110**; bản local:
`artifacts/source-copy-105-20261110/`. Ghi chú bàn giao này được đồng bộ bổ sung
sau copy; final-manifest/final-receipt ghi checksum cuối. Source hiện cùng phiên
bản GVNN 19.1, Video 1.11.0, Review 2.3.4 như release production dưới đây.

## Đã deploy tổng quan/khóa tuần và toàn bộ thay đổi chờ — 09/11/2026

Production .128/DB `kimacademy` đã lên **GVNN 17.0.1.19.1, Video 17.0.1.11.0,
Review 17.0.2.3.4**, cùng phiên bản local. Bao gồm tổng quan khi mở tuần, khóa/mở
tuần cho nội bộ/link giáo viên, nền hồng chỉ khi thiếu YouTube và bộ lọc Thiếu
Youtube, bỏ cột Vẫn trả lương GV trên hai list (giữ trên form), chỉ giữ nút Đẩy
Youtube ở list Video buổi học. Các mục “chỉ local” bên dưới là lịch sử trước
deploy; hiện mọi thay đổi đó đã triển khai theo mục này.

Trước deploy đã chạy lại **266 test ba addon đạt, 0 lỗi** trên DB thử; log
`artifacts/week-overview-release-tests-20261109.log`. Baseline 143 file server
khớp release trước, bảo toàn working tree; gói mới **148 file** checksum khớp
sau deploy. Chưa commit/push, không pull đè source. Backup có ACL riêng, đủ DB,
toàn volume Odoo, Zalo và source trước thay đổi:
**C:\KimAcademy\backups\week-overview-20261109**, có dump list và checksums.json.

Pause/đợi advisory checkpoint trước dừng riêng web/bridge; nâng cả ba addon.
323 buổi, 479 dòng điểm danh, 3 phần video bổ sung, 79 video job, 81 review,
84 review part giữ nguyên hash qua upgrade. Giờ/hệ số/điểm danh/ngoại lệ trả GV/
đơn giá/tiền/lương/Agency giữ nguyên. Tháng 10 snapshot: 238 buổi, **11.987.750đ,
open**. Xác minh view theo quyền, tổng tuần/theo giáo viên/drilldown, filter khớp
tô hồng và bundle CSS/JS đạt. **Không khóa tuần thật**, mọi tuần ban đầu vẫn mở;
không tạo upload/phân tích/gửi tin để thử.

Đã khôi phục đúng cờ video/AI=True, Zalo theo cờ cũ và 23 cron, auto_upload=False;
receipt **/var/lib/odoo/week-overview-20261109-flags.restored.json**. HTTPS/web/
tunnel/Công dân số 8079 HTTP 200, bridge healthy; không còn container tạm. Gói,
script, baseline và backup manifest local: `artifacts/week-overview-prod-20261109/`.
Browser vẫn lỗi timeoutMs, chưa nghiệm thu trực quan desktop/mobile; kiểm tra
view/asset/ORM không được coi là thao tác UI. Người dùng Ctrl+F5 nhận bundle mới.

## Tổng quan khi mở tuần — chỉ local, 09/11/2026

Local GVNN **17.0.1.19.1**, Video **17.0.1.11.0**, Review **17.0.2.3.4**,
chưa deploy/push. List Tuần học bỏ editable để bấm dòng mở form mới, action có
`tree,form`. List có Tổng buổi/Đã dạy/Nghỉ buổi. Form giữ Khóa/Mở khóa theo quyền,
thêm 8 ô: tổng buổi, đã dạy, nghỉ, số giáo viên, lượt HS có mặt/vắng, thời gian
đã dạy theo lịch và buổi thiếu YouTube. Bảng theo giáo viên có tổng/đã dạy/nghỉ,
buổi có HS vắng, lượt HS vắng và thời gian; footer cộng tuần. Bấm giáo viên hoặc
smart button Buổi học mở danh sách đúng week_id (và teacher_id), nhóm theo ngày.

Thống kê theo session.week_id, compute JSON không lưu, không sinh dòng báo cáo
hoặc sửa tuần đang khóa. Đọc session theo quyền người gọi, không sudo dữ liệu,
không có số tiền. Dùng `_for_xml_id` lấy cấu hình action để Giáo vụ cũng mở được
chi tiết. Nghỉ = state cancel, không suy là giáo viên vắng. Điểm danh chỉ đếm các
buổi done, tính lượt theo roster; không đếm roster của buổi cancel là có mặt/vắng.
Thời gian lấy khoảng start/end (có qua ngày), thiếu cả hai giờ tính 0; không phải
hệ số tính lương, không phải số đo từ AI/video. Thiếu YouTube xét cả các phần video.

Đã chạy **8 test tổng quan + khóa tuần đạt, 0 lỗi**, log
`artifacts/week-overview-tests-rerun-20261109.log`. 263 test ba addon ở mục khóa tuần
là lượt trước tính năng này, không coi là vừa chạy lại. Đã upgrade local, đối
chiếu tổng theo mọi tuần với từng giáo viên và action theo quyền; bundle CSS/JS
đạt, HTTP 200, 320 buổi/55 job giữ nguyên hash, gửi thật tắt/cron 0. Backup/verify:
`artifacts/week-overview-local-20261109/`. CSS 4 cột desktop/2 cột mobile, bảng cuộn
trong khung; chưa kiểm tra trực quan vì browser vẫn lỗi timeoutMs. Lần deploy tiếp
cần cả ba addon với phiên bản trên và mọi thay đổi local đang chờ bên dưới.

## Khóa tuần — chỉ local, 09/11/2026

Local đã upgrade **GVNN 17.0.1.19.0, Video 17.0.1.11.0, Review 17.0.2.3.4**,
chưa deploy/push. Quản lý khóa/mở khóa tại **GVNN → Lịch học → Tuần học**.
Guard backend chặn mọi CRUD/chuyển buổi và dữ liệu con, không bypass bằng sudo
hoặc context lương; link giáo viên readonly, ba endpoint save trả 409 khi tuần
khóa. Mở tuần không mở kỳ lương. Worker bỏ qua queued của tuần khóa; tác vụ đang
chạy phải hoàn tất trước khi khóa, không reset lịch sử/receipt hoặc hủy mạng.

**263 test đạt, 0 lỗi** cho cả ba addon trên DB thử, log
`artifacts/week-lock-all-tests-rerun-20261109.log`. Local 320 buổi/55 job giữ nguyên
hash, mọi tuần ban đầu vẫn mở, bundle/view theo quyền đạt, HTTP 200; cron 0/gửi thật
tắt. Backup/verify `artifacts/week-lock-local-20261109/`. Chưa kiểm tra trực quan
vì browser timeoutMs như trước. Cách dùng/giới hạn/lưu ý chốt lương:
[WEEK_LOCK.md](WEEK_LOCK.md). Lần deploy tiếp cần **cả ba addon** và bao gồm tất cả
thay đổi local đang chờ bên dưới; production vẫn ở release manual-video đã ghi.

## Cảnh báo thiếu video — chỉ local, 09/11/2026

Local `edu_gvnn` **17.0.1.18.18**, Video vẫn **17.0.1.10.1**, chưa deploy/push.
Theo điều chỉnh mới nhất: list **Video buổi học** chỉ tô nền hồng dòng, không có
cột/badge cảnh báo riêng. `video_warning` nạp ẩn (`column_invisible=1`), renderer
thêm class `edu_session_missing_video`, CSS nền hồng trên cell và khi hover;
không đổi màu chữ bằng decoration-warning. Theo yêu cầu mới nhất chỉ tô hồng khi
state=done mà bất kỳ phần nào **thiếu YouTube**, không xét thiếu Drive. Xét cả
phần 1 lẫn recording_part_ids, bỏ qua chuỗi toàn dấu cách. Buổi cancel không cảnh
báo, đủ link YouTube thì tự hết; chỉ kiểm tra
có link, không gọi API xác minh quyền truy cập/video đã bị xóa. Không thêm cột vào
list Buổi học thường. Field compute không lưu, không đổi job, giờ, tiền hoặc khóa.

Search view dùng chung thêm **Bộ lọc → Thiếu Youtube** (`missing_youtube`), không
bật mặc định. Domain `video_warning = youtube` dùng custom search trên field compute
không lưu: xét state done, link null/rỗng/toàn dấu cách, cả phần 1 và phần bổ sung.
SQL chỉ lấy ID rồi trả domain cho ORM áp dụng quyền; không đọc/gọi provider. Tách
separator để kết hợp AND với nhóm lọc cảnh báo khác. Đã chạy **7 test đạt, 0 lỗi**
ở `artifacts/missing-youtube-filter-tests-rerun-20261109.log`, gồm đối chiếu tô hồng
với search, phủ định và cập nhật link phần bổ sung. Đã upgrade local, view/bundle
đạt, kết quả thực tế 55 dòng khớp compute, dữ liệu trước/sau giữ nguyên hash.
Backup/verify: `artifacts/missing-youtube-filter-20261109/`; gửi thật vẫn tắt.

Đã chạy **6 test TestRecordingParts đạt, 0 lỗi** trên DB thử, gồm cập nhật/xóa
phần video, cả hai link và state. Log `artifacts/video-warning-tests-20261109.log`.
Đã chạy lại 6 test đạt cho điều kiện chỉ YouTube, gồm đã có YouTube nhưng không
có Drive không cảnh báo: `artifacts/youtube-only-warning-tests-20261109.log`.
Đã upgrade local, kiểm tra view/bundle/quyền và HTTP 200; 320 buổi cùng 55 job giữ
nguyên hash, gửi thật tắt/cron 0. Backup/snapshot/verify ở
`artifacts/video-warning-20261109/`; bản chỉ tô hồng có backup/verify ở
`artifacts/video-pink-row-20261109/`; bản chỉ xét YouTube ở
`artifacts/youtube-only-warning-20261109/`. Chưa kiểm tra trực quan vì browser timeoutMs
như các mục dưới. Lần deploy sau gồm cả chỉnh thu gọn list dưới đây, cần nâng
**edu_gvnn 18.18 và edu_video 1.10.1**; Review không có thay đổi mới.

## Thu gọn list — chỉ local, sau deploy 09/11/2026

Local đã lên **edu_gvnn 17.0.1.18.14**, **edu_video 17.0.1.10.1**:
bỏ cột `pay_teacher_when_absent` khỏi cả list Buổi học và Video buổi học, vẫn giữ
field trên form và toàn bộ nghiệp vụ/giá trị đã lưu. Nút **Đẩy Youtube** chỉ còn
trên list **Video buổi học** cho Quản lý; form vẫn giữ thao tác upload từng buổi.
Đã upgrade hai addon đúng DB local, xác minh view hợp nhất cho Giáo vụ/Quản lý,
field trên form và bundle CSS; HTTP 200. 320 buổi và 55 job giữ nguyên hash,
cron 0 và gửi thật tắt. Backup/snapshot/verify:
`artifacts/session-list-cleanup-20261109/`. Không chạy lại test nghiệp vụ cho thay
đổi view/CSS; chưa kiểm tra trực quan vì browser lỗi timeoutMs như đã ghi.
**Chưa deploy/push** lần chỉnh này; production vẫn ở các phiên bản mục dưới.

## Đã deploy toàn bộ thay đổi local — 09/11/2026

Theo yêu cầu người dùng, production .128 đã upgrade DB `kimacademy` đủ ba addon:
**edu_gvnn 17.0.1.18.13**, **edu_video 17.0.1.10.0**,
**edu_session_review 17.0.2.3.3**. Bao gồm nhãn/width các cột, nhập giờ 24h độc lập,
và nút **Đẩy Youtube** xếp hàng thủ công trên hai list. Các mục ghi “chỉ local”
bên dưới là lịch sử kiểm tra trước deploy, hiện đã triển khai theo mục này.

Đã đối chiếu source server trước ghi; khác biệt nội dung chỉ thuộc các thay đổi
dự kiến (review có khác CRLF). Gói 143 file khớp checksum sau deploy; không pull
đè working tree, chưa commit/push. Pause video/AI/Zalo và 23 cron, đợi advisory
checkpoint rồi dừng riêng web/bridge. Backup đủ DB, toàn volume Odoo (~1 GB), Zalo
và source ba addon: **C:\KimAcademy\backups\manual-video-20261109**, ACL riêng,
dump kiểm tra được và có `checksums.json`.

323 buổi giữ nguyên giờ/hệ số/điểm danh/ngoại lệ trả GV/giá/tiền và các dòng lương,
Agency; tháng 10 hiện **238 buổi, 11.987.750đ, open**, khớp snapshot ngay trước deploy
(không dùng số của bản backup cũ làm chuẩn). Ledger sau checkpoint: **79 video job,
81 review, 84 review part**, hash giữ nguyên qua upgrade, không tạo lượt thật để thử.
Đã xác minh phiên bản, view theo quyền, width, nút upload và bundle CSS/JS biên dịch.

Sau health check đã phục hồi đúng video/AI=True, Zalo theo cờ cũ và 23 cron; receipt
**/var/lib/odoo/manual-video-20261109-flags.restored.json**. `auto_upload=False` theo
chủ ý mới, không phục hồi cờ cũ. HTTPS/web/tunnel/Công dân số 8079 HTTP 200, bridge
healthy; không còn container kiểm thử/backup tạm. Nguồn/script/checksum nghiệm thu
local: `artifacts/manual-video-prod-20261109/`. Người dùng Ctrl+F5 nhận giao diện mới.
Browser vẫn lỗi timeoutMs, chưa kiểm tra tương tác trực quan desktop/mobile;
Node parser/hook và Odoo test đã chạy ở các mục dưới.

## Cân đối độ rộng cột buổi học — chỉ local, 09/11/2026

Local `edu_gvnn` **17.0.1.18.13** đã upgrade. Hai list thường/Video có width khởi
tạo theo nội dung: tuần 124px, ngày 104px, thứ 64px, giáo viên 136px, thời gian
200px, giờ HV/GV 116px, trả GV khi vắng 112px, lớp 110px, học viên 280px,
trạng thái/cảnh báo 112px, mỗi cột link video 260px. SCSS scope riêng hai list,
đặt min-width phù hợp, tiêu đề dài xuống dòng; hai ô giờ 24h gọn 60px/ô, badge
thời lượng ở dòng dưới. Thay thông số 272px của bản chỉnh cột trước đó; không đổi
form/popup lương. Vẫn dùng resize cột chuẩn Odoo, không ép toàn bộ bảng vừa màn
hình hẹp làm mất nội dung; bảng nhiều cột giữ cuộn ngang trong list.

Đã kiểm tra view hợp nhất, bundle CSS/JS biên dịch đạt, HTTP 200; 320 buổi và
55 job giữ nguyên hash, cron 0, gửi thật tắt. Backup/snapshot/verify:
`artifacts/session-list-widths-20261109/`. Chưa kiểm tra trực quan desktop/mobile
do lỗi browser `timeoutMs` đã ghi; không chạy lại test nghiệp vụ cho thay đổi
width/CSS. Chưa deploy/push. Lần deploy sau gồm **GVNN 18.13 + review 2.3.3 +
video 1.10.0** và các thay đổi local bên dưới.

## Sửa nhập khoảng giờ — chỉ local, 09/11/2026

Local `edu_gvnn` **17.0.1.18.12**: thay input time phân đoạn AM/PM của trình duyệt
bằng ô nhập text giờ 24h `HH:mm` trên cùng widget ở form/hai list. Vẫn nhận chuỗi
`08:00 PM`/`08:30 PM` khi nhập/dán, chuẩn hóa thành **20:00 → 20:30, 30 phút** khi
commit. Không commit khi đang gõ dở. Hai hook Odoo vẫn giữ dirty/Tab/save-before-blur,
không ghi đè đầu giờ còn đang nhập. Sai giờ báo invalid, không lưu thành giờ khác.
Bỏ onchange tự điền `time_end` dựa vào `minutes` để hai đầu giờ độc lập (0 cũng có
thể là nửa đêm). Không chuyển timezone, không đổi giờ/số tiền đã lưu hoặc khóa lương.

Đã chạy Node parser và vòng đời widget/hook Odoo thực tế (mock OWL), kiểm tra
AM/PM, nhập dở, dirty ở ô còn lại, Lưu chưa blur và giờ sai; đều đạt. Hai test Odoo
`TestSessionTimeRange` đạt trên DB thử, gồm Form onchange, giữ giờ kết thúc nửa đêm,
30 phút, qua ngày, giữ tiền và khóa kỳ. Log `artifacts/time-range-fix-tests-rerun.log`.
Đã upgrade đúng DB local, bundle biên dịch đạt và HTTP 200; 320 buổi cùng 55 job
giữ nguyên hash trước/sau, cron 0, gửi thật tắt. Backup/snapshot local ở
`artifacts/time-range-fix-20261109/`. Công cụ mở tab Chrome
vẫn lỗi `timeoutMs`, chưa kiểm tra trực quan desktop/mobile. Chưa deploy/push;
lần deploy sau bao gồm **GVNN 18.12 + review 2.3.3 + video 1.10.0** bên dưới.

## Đẩy YouTube thủ công — chỉ local, 09/11/2026

`edu_video` **17.0.1.10.0**: lưu link Drive của phần 1 hoặc phần bổ sung không còn
tự tạo job, kể cả cấu hình cũ `auto_upload=True`. Migration tắt cờ cũ; không hủy,
reset hoặc xếp lại bất kỳ job đã có. Worker vẫn xử lý các yêu cầu đã xếp hàng khi
`processing_enabled` bật; AI giữ nguyên cơ chế riêng.

Quản lý có nút **Đẩy Youtube** trên cả list buổi học và Video buổi học. Có chọn
dòng thì xử lý các dòng chọn; không chọn thì lấy toàn bộ kết quả theo bộ lọc hiện
tại (không chỉ trang đang xem), có xác nhận trước khi xếp hàng. Chỉ tạo job cho
từng phần có Drive, chưa có YouTube và chưa có lịch sử upload của file đó trong
buổi. Bỏ buổi nghỉ; bỏ job đang chạy/chờ hoặc có lịch sử failed/uncertain/done/
cancelled, không tự retry. Link lỗi của một phần không chặn các phần hợp lệ khác.
Thông báo kết quả có số phần mới/đang xử lý/cần kiểm tra/link lỗi; theo dõi tại
**Xử lý Drive → YouTube**. Dùng khóa buổi và ledger cũ để tránh bấm trùng.

Đã chạy **174 test đạt, 0 lỗi** trên DB thử riêng `gvnn_video_test_20261109`, gồm
GVNN và Video, mock mạng, không upload thật. Log: `artifacts/manual-youtube-tests.log`.
Backup trước upgrade local: `artifacts/manual-youtube-20261109/before.dump`;
snapshot trước/sau trong cùng thư mục. Local tiếp tục neutralized, cron 0 và các
tích hợp gửi thật tắt. Đã upgrade local đúng DB `kimacademy`; 320 buổi và toàn bộ
55 job giữ nguyên hash dữ liệu trước/sau. View hợp nhất có nút trên cả hai list
cho Quản lý, không hiện cho Giáo vụ; bundle CSS/JS biên dịch đạt. Chưa kiểm tra
trực quan desktop/mobile vì lỗi browser đã ghi bên dưới. Chưa deploy/push.
Lần deploy tiếp cần gói và upgrade đủ
**edu_gvnn, edu_session_review, edu_video** (bao gồm chỉnh cột bên dưới). Production
vẫn GVNN **17.0.1.18.10**, review **17.0.2.3.2**, video **17.0.1.9.0**.

## Chỉnh cột list buổi học — chỉ local, 09/11/2026

Local `edu_gvnn` **17.0.1.18.11**, `edu_session_review` **17.0.2.3.3**; production
vẫn GVNN 18.10/review 2.3.2. List buổi học đổi nhãn riêng trên view: Giờ học viên,
Giờ Giáo viên, Nhận xét (không đổi tên field DB hoặc nhãn trên form). Hai biến thể
giờ theo quyền manager/staff đều cập nhật; Nhận xét vẫn chỉ hiện theo quyền cũ.
Cột Thời gian của list thường/Video width và min-width 272px, hai input tối thiểu
96px; thời lượng nằm dòng dưới, không ép hẹp bộ chọn giờ. CSS scope dưới
`.edu_session_list_content`, không đổi form hoặc popup lương.
Đã upgrade **cả edu_gvnn và edu_session_review** trên local, kiểm tra view hợp nhất
theo quyền và bundle CSS không lỗi, 320 buổi không đổi. Không chạy thêm test nghiệp
vụ vì chỉ sửa nhãn/bố cục. Local neutralized/cron 0, gửi thật tắt. Chưa deploy/push.
Lần deploy tiếp cần cả addon video theo mục mới phía trên. Công cụ Chrome
getTab bị timeoutMs ở các lượt trước nên chưa kiểm tra trực quan desktop/mobile.

## Ngoại lệ trả lương khi học viên vắng — đã deploy 09/11/2026

Local và production `edu_gvnn` cùng **17.0.1.18.10**, đã deploy theo yêu cầu. Theo yêu cầu mới,
thêm `edu.session.pay_teacher_when_absent` (**Vẫn trả lương GV**), mặc định False,
copy=False, có tracking. Chọn riêng từng buổi; không bật lại hàng loạt buổi vắng cũ.
Khi bật cho buổi thường, vẫn tính `teacher_hours` dù vắng hết hoặc state=cancel.
Nếu không ai có mặt hoặc buổi nghỉ: chọn giá theo **số học viên trong lịch**, 1 bạn
giá 1:1, 2 bạn giá 1:2 (người dùng đã xác nhận). Nếu vẫn có học viên học, giữ quy
tắc theo số có mặt. Speaking Test dùng giá riêng, không chịu ngoại lệ này.
Phải giữ roster và đánh vắng, không xóa hết học viên; thiếu roster thì báo lỗi.
Học phí vẫn theo điểm danh/state, nên vắng hoặc Nghỉ không thu tiền. Kỳ chốt vẫn khóa.

Ô lựa chọn có trên form và hai list buổi học/Video, Giáo vụ và Quản lý đều được sửa
trước chốt; Giáo vụ vẫn không thấy giá/tiền. Popup lương có cột đối chiếu ngoại lệ.
Sao chép ngày/tuần không mang ngoại lệ sang buổi mới. Đã chạy **104 test đạt**, kiểm
tra view theo quyền, bundle và 320 buổi local giữ nguyên mọi giờ/điểm danh/tiền mặc
định. Tháng 10 vẫn 11.862.750đ, mở/chưa chốt. Backup trước upgrade:
`artifacts/teacher-absence-pay-20261109/` (DB/filestore/snapshot, ACL, Git bỏ qua).
Backup production `C:\KimAcademy\backups\absent-pay-20261109` đủ DB/Odoo data/Zalo/source;
103 file source khớp gói, 104 test trước deploy đạt. 322 buổi production và toàn bộ
giờ/điểm danh/giá/tiền GV/học phí/dòng lương/Agency khớp snapshot trước; mọi ngoại lệ
mới đều tắt. Tháng 10 vẫn 11.862.750đ, mở. Worker và 23 cron đã phục hồi theo receipt;
HTTPS/tunnel/Công dân số 8079 HTTP 200. Không bật buổi thật hoặc gửi/upload/AI để thử.
Người dùng bật trên buổi cần trả, nhập đúng giờ GV (không tự đổi giờ 0), giữ roster
và đánh vắng; bấm Tính lương để cập nhật dòng tổng kỳ mở sau khi sửa.
Chưa commit/push Git bản 18.10, không pull đè working tree server.
Local cron 0, tích hợp gửi thật tắt. Chrome vẫn lỗi
timeoutMs từ các lượt trước, chưa tự kiểm tra trực quan desktop/mobile được.

## Release lương giáo viên — đã deploy, 09/11/2026

Release trước: local và production lên **17.0.1.18.9** theo yêu cầu người dùng. Người dùng sửa quy tắc lương:
mỗi GV có giá 1:1/1:2, dành cho số nhập **1,0**, hiệu lực **01/01/2026**. Chọn giá
theo số học viên **có mặt**, lớp hai bạn vắng một dùng giá 1:1. Speaking Test dùng
**giá riêng**, ban đầu bằng giá 1:2 (thay yêu cầu giá 1:1 trước đó), nhân giờ GV nhập.
`rate_testing` chỉnh độc lập, không tự đổi theo giá 1:2 về sau. Học phí giữ nguyên
×200.000đ, kỳ chốt không đổi.
Bảng giá, migration, kiểm tra và lưu ý deploy: [TEACHER_PRICING.md](TEACHER_PRICING.md).
Đã chạy 99 test đạt; backup local ở `artifacts/teacher-pricing-20261109/` và
`artifacts/speaking-test-pricing-20261109/` trước từng lần upgrade. Chuỗi migration
18.7 → 18.9 đã chạy thử thành công trên clone neutralized riêng.
320 buổi giữ nguyên giờ/điểm danh/tiền học viên, tháng 10 mở và tính lại **11.862.750đ**
trên dữ liệu local. Production lúc deploy có **322 buổi**: giờ/điểm danh/học phí,
giá và tiền kỳ chốt cùng số nhập Agency được đối chiếu giữ nguyên; buổi và kỳ mở
được tính lại theo bảng giá. Tháng 10 production **11.862.750đ**, kỳ vẫn mở/chưa chốt.
Backup `C:\KimAcademy\backups\teacher-pricing-20261109` đủ DB/Odoo data/Zalo/source;
đối chiếu 103 file source khớp gói. 99 test chạy lại trước deploy đạt, bundle và
phân quyền kiểm tra thành công; không thực thi tác vụ gửi/upload/AI thật để thử.
Worker/23 cron khôi phục theo receipt; HTTPS/tunnel/Công dân số 8079 trả HTTP 200.
Chưa commit/push Git; giữ working tree server khi pull. Những thay đổi tiếp theo
vẫn local trước. Local cron 0, tích hợp gửi thật vẫn tắt.

## Release 09/11/2026 — sao chép lịch ngày và dropdown chức năng

Release trước: local và production `edu_gvnn` lên **17.0.1.18.7** theo yêu cầu người dùng.
Backup `C:\KimAcademy\backups\session-actions-20261109`, đủ DB/filestore/Zalo/source;
đối chiếu source với gói 18.6 trước cập nhật. Đã chạy lại 91 test, 0 lỗi.
Production giữ nguyên 314 buổi, mọi giờ/điểm danh/hệ số/tiền và tổng lương/Agency;
tháng 10 vẫn 237 buổi, 19.270.000đ, kỳ mở. Kiểm tra popup lương 6 giáo viên, view theo
quyền và bundle JS/CSS thành công; không thực thi sao chép/gửi/upload/AI thật để thử.
Worker pause đến checkpoint trước restart, khôi phục theo receipt sau health check.
Đối chiếu đủ 98 file source sau deploy; HTTPS/tunnel/Công dân số 8079 trả 200,
Zalo bridge healthy, 23 cron và hai cờ worker AI/video trở lại trạng thái ban đầu.
Danh sách buổi học
có nút **Sao chép ngày** dành cho Quản lý, cạnh Tạo tuần mới. Dùng chung wizard
`edu.clone.week.wizard`, thêm `copy_scope=day`, tuần/ngày nguồn và tuần/ngày đích.
Tuần đích phải đã có; tự gợi ý tuần kế tiếp và ngày cùng thứ, cho phép đổi ngày đích.
Ngày phải thuộc tuần chọn và khác ngày nguồn. Không tạo tuần khi sao chép ngày.
Lấy đúng ngày nguồn, tùy chọn gồm buổi nghỉ; bỏ qua trùng theo ngày/giờ/GV/loại/lớp/
roster. Không ghi đè lịch cũ, không chép video/AI/ghi chú/điểm số/trạng thái chốt.
Buổi mới Đã dạy, học viên Có mặt, giữ hai hệ số; tính tiền theo quy tắc hiện hành.
Chặn đích thuộc kỳ chốt. Khóa dòng wizard và tuần đích chống lặp; day mode không
chiếm advisory lock kênh video 87422. Chức năng tạo cả tuần giữ nguyên hành vi cũ.

Đã nâng cấp đúng DB local, toàn bộ 91 test đạt; sau điều chỉnh khóa chạy lại 22
test sao chép ngày/tuần đạt. Preview rollback trên local khớp thứ Hai tuần 103
26/10 → tuần 104 02/11, 6 buổi nguồn; không bấm sao chép dữ liệu thật để kiểm thử.
Local lúc 09:47 có **367 buổi**, vì đã có tuần 105/53 buổi tạo lúc 09:40 trước lượt
sửa này; giữ nguyên dữ liệu đó, không lấy số 314 từ snapshot clone làm số hiện tại.
Cron local vẫn 0, AI/video/Zalo tắt. Source bản 18.7 chưa commit/push Git; không pull
đè source server đang có thay đổi working tree. Thay đổi tiếp theo vẫn local trước.

Thanh nút list `edu.session` (18.7) đã gom thành dropdown **Sao chép lịch**
(Tạo tuần mới, Sao chép ngày) và **Nhập / Xuất** (Nhập lịch sử, Xuất điểm danh).
Phân nhóm bằng class `edu_session_action_copy/file` trên header button, dựa trên
arch đã lọc quyền/invisible; nhóm rỗng không hiện. Nút kế thừa khác vẫn để riêng.
Dùng Dropdown Odoo và subclass MultiRecordViewButton chỉ đóng menu sau chọn,
giữ nguyên pipeline lưu/context/active_ids/active_domain của nút chuẩn.
Đã upgrade local, kiểm tra manager thấy 2+2 mục, staff chỉ thấy xuất, JS/CSS không lỗi;
không chạy nghiệp vụ thật để thử. Local lúc 10:02 có 320 buổi (người dùng đang chỉnh
lịch; không đồng bộ đè theo số snapshot cũ). Chrome getTab vẫn lỗi timeoutMs,
chưa kiểm tra trực quan desktop/mobile được. Production đã nhận dropdown này.

## Clone production xuống local 09/11/2026

Theo yêu cầu người dùng, local DB `kimacademy` và filestore đã thay bằng snapshot
production .128 lúc khoảng 08:32–08:38 UTC+7: **314 buổi, 74 học viên, 6 giáo viên**,
136 attachment lưu file đã đối chiếu đủ file và SHA1 (kể cả avatar/logo `res_field`).
Tháng 10: 237 buổi, 19.270.000đ, kỳ mở/chưa chốt; 6 popup giáo viên kiểm tra đúng.
Local và production vẫn cùng addon 17.0.1.18.6, không upgrade source trong lượt clone.

Export online bằng pg_dump vào DB tạm riêng trên server; neutralize bằng lệnh Odoo,
sau đó vô hiệu hóa toàn bộ cron và bỏ key Gemini, OAuth secret/access/refresh token,
SMTP password, bridge token, URL upload còn hiệu lực khỏi bản sao trước khi tải.
Token sửa lịch giáo viên của local được tạo mới, base URL đổi localhost:8069.
Không thay dữ liệu/key/token/worker/cron trên production; các container production
không restart và HTTPS vẫn 200. DB export tạm đã dọn sau thành công.

Backup/export riêng có ACL và được Git bỏ qua:
- Local: `artifacts/local-clone-20261109-0832/`, dump/filestore local cũ trong `local-before/`.
- DB local cũ giữ tên `kimacademy_before_clone_20261109_0832`; filestore cũ cũng giữ
  cùng tên trong `/var/lib/odoo/.local/share/Odoo/filestore/` của volume local.
- Server: `C:\KimAcademy\backups\local-clone-20261109-0832`; raw dump chỉ giữ trên
  server, local nhận `database-neutralized.dump` và `filestore.tgz` đã khớp SHA256.

Local chạy lại HTTP 200, `database.is_neutralized=True`, cron 0, video/auto-upload/
AI/Zalo auto đều tắt, tích hợp Google/Zalo hiển thị ngắt kết nối. Không reconnect
credential production trên bản local để thử gửi. Lệnh start vẫn dùng override
`artifacts/session-form-local-20261108/compose.local-ui.yml` với max-cron-threads=0.
Đăng nhập lại nếu phiên local cũ không còn hợp lệ do database UUID/secret đã đổi.

## Release mới nhất 08/11/2026

**Release bảng lương đã deploy theo yêu cầu 08/11:** local và production `edu_gvnn`
cùng **17.0.1.18.6**. Backup `C:\KimAcademy\backups\payroll-ui-20261108` có DB dump
đã kiểm tra, Odoo data/filestore, phiên Zalo và source trước nâng cấp. Đối chiếu 97
file source khớp gói release; toàn bộ 84 test chạy lại trước deploy, 0 lỗi.
Trong kỳ lương, bấm dòng giáo viên mở form thống kê
các buổi theo đúng giáo viên và ngày của kỳ: danh sách chỉ đọc, tổng ngày, tổng tuần
trung tâm (chỉ phần ngày trong tháng) và tổng tháng. Dùng `paid_hours/teacher_amount`
như công thức tính lương; buổi nghỉ/vắng vẫn hiện, không cộng vào phần được trả.
Không thay thuật toán chốt lương hoặc Agency. Bảng dòng giáo viên chuyển sang chỉ
đọc để click mở chi tiết; các cột đối soát cũ mặc định ẩn và không nhập inline ở đây.
Đã chạy toàn bộ 84 test (0 lỗi), upgrade DB local và kiểm tra view/bundle.
Trước đợt clone 09/11, local tạo kỳ 10/2026 id 1 để xem thử: 6 giáo viên/41 buổi,
chưa chốt; snapshot cũ này đã được giữ ở backup. Công cụ Chrome vẫn lỗi `timeoutMs`, chưa tự kiểm tra trực quan bằng
browser. Bản 18.6 đã được người dùng yêu cầu deploy; các thay đổi tiếp theo vẫn làm
local trước cho đến khi có yêu cầu mới. Container chạy thử đều dùng `--rm`.

**UI chi tiết lương 18.6 (đã triển khai):** popup rộng tối đa 1480px,
cách mép màn hình 24px, mobile dùng toàn chiều rộng. CSS chỉ áp dụng dialog chứa
`.edu_payroll_detail_form`, không đổi các popup khác. Tổng tháng thành 4 thẻ số liệu;
header giáo viên/kỳ gọn, ghi chú một dòng, bảng ngày/tuần căn số bên phải.
Cột giờ GV nhập mặc định ẩn, vẫn bật lại được. Không đổi cách lọc/cộng số liệu.
Chạy lại 3 test thống kê sau đổi markup; phần kiểm thử 84 bài bên trên là lượt trước.

Hai cột riêng trong tab Các tiết dạy của popup đã đổi sang widget chỉ đọc
`edu_payroll_week` và `edu_payroll_attendance` (file `payroll_session_cells.js/xml`).
Tuần có badge một màu + khoảng ngày; mỗi học viên có tên Anh/Việt và nhãn Có mặt/Nghỉ.
Dùng trực tiếp `student_badge_data` sẵn có, không thay điểm danh hay widget của các
list khác. Đã upgrade local/kiểm tra view, cú pháp JS và bundle JS/CSS không lỗi;
không chạy lại test nghiệp vụ vì lượt này chỉ đổi cách trình bày.

Form `edu.payroll.period` cũng đã làm lại và triển khai: header và ba khối kỳ tính lương,
tổng giờ/tổng tiền; thông tin người/thời điểm chốt chỉ hiện khi locked; bảng giáo viên
có badge trạng thái và nút **Chi tiết** ở cuối mỗi dòng. Nút gọi
`edu.payroll.line.action_view_teaching_details`, kiểm tra quyền đọc, mở đúng line/form
trong popup chỉ đọc, dùng lại bố cục rộng hiện có. Không đổi chốt/mở khóa hoặc tổng lương.
Đã chạy lại 3 test thống kê có kiểm tra action; không lưu container kiểm thử (`--rm`).

Kiểm tra sau deploy: 1 kỳ/6 giáo viên mở đúng dữ liệu, mọi dòng lương/Agency và trạng
thái kỳ giữ nguyên; giờ/điểm danh/hệ số/tiền của 314 buổi không đổi. Tháng 10 vẫn
237 buổi, 19.270.000đ, mở và chưa chốt. Bundle JS/CSS không lỗi, dd/mm/yyyy và logo
sidebar giữ nguyên. Worker AI/video và 23 cron khôi phục theo receipt; HTTPS/tunnel/
Công dân số 8079 trả HTTP 200. Không dùng gửi/upload/phân tích thật để kiểm thử.
Git vẫn working tree chưa commit/push; không pull đè source server.

**Người dùng đã yêu cầu “deploy toàn bộ lên production” ngày 08/11.**
Ở lượt deploy trước, local và production `edu_gvnn` lên **17.0.1.18.5** để thiết kế lại form Thông tin buổi học
và hiển thị tiền dưới hai cột Giờ tính cho học viên/giáo viên trên list chỉ với Quản lý;
Giáo vụ chỉ thấy/sửa số. Nhóm quyền đổi tên thành **Giáo viên nước ngoài**, giữ
nguyên XML ID, các role Giáo vụ/Quản lý và người dùng đã phân quyền.
Logo sidebar công ty 1 dùng `vnpt_base/static/src/img/backend-logo.png` qua
`res.company.appbar_image`, không đổi logo báo cáo/login. Backup trước deploy:
`C:\KimAcademy\backups\session-ui-20261108`. Đã chạy lại 81 test, 0 lỗi;
đối chiếu 314 buổi giữ nguyên giờ/điểm danh/tiền, tháng 10 vẫn 19.270.000đ và mở.
Logo sidebar dùng `res.company.appbar_image`, không đổi `company.logo`. Xem [quy tắc giờ thực tế](SESSION_BILLING_BASELINE.md).
Các thay đổi tiếp theo vẫn làm local trước, chỉ deploy khi được yêu cầu.
Web local đang chạy với `--max-cron-threads=0`,
DB neutralized, các cờ gửi thật tắt.

## 1. Production và local

| Mục | Hiện trạng |
| --- | --- |
| Website / database | https://kimacademy.uk / **kimacademy** |
| Server / SSH | **10.77.160.128**, tài khoản Administrator |
| Git checkout | `C:\KimAcademy\source` |
| Compose thực tế | **`C:\KimAcademy\compose.production.yml`**, project **kimacademy128** |
| Nhánh / remote | `feature/edu-gvnn`; `https://github.com/quandxbp/vn-hrm.git` |
| Code ứng dụng | Nền `b30fe06`; GVNN 17.0.1.18.10 và logo đã deploy từ working tree, chưa commit/push; bảo toàn thay đổi server trước pull |
| Local | `D:\Software\vn-hrm`, DB `kimacademy` neutralized, worker gửi thật tắt |
| Máy .105 cũ | GVNN đã dừng; giữ volume/backup để rollback |

Không chạy Compose trong checkout trên production: cấu hình đó dành cho local,
khác cổng và volume. Công dân số trên .128 và gateway Công dân số trên .105 là hệ
thống riêng; không dừng chúng khi vận hành GVNN.

| Addon | Phiên bản đã triển khai |
| --- | --- |
| `edu_gvnn` | `17.0.1.18.10` |
| `edu_video` | `17.0.1.9.0` |
| `edu_session_review` | `17.0.2.3.2` |
| `edu_landing` | `17.0.1.10.0` |
| `edu_zalo` | `17.0.1.4.0` |
| `vnpt_hrm_dashboard` | `17.0.1.1.0` |
| `vnpt_base` | `17.0.1.0` |

Migration giữ phiên bản/domain/tài khoản và cấu hình tích hợp. Đã kiểm tra HTTP,
checksum/filestore, Zalo probe và startup task bằng SYSTEM; chưa reboot toàn máy.

**08/11:** giáo vụ nhập **Giờ tính cho học viên / Giờ tính cho giáo viên**, tiền bằng
**số nhập × 200.000đ**, cố định cho cả hai; không chọn đơn giá riêng hoặc tính theo
thời lượng. Đã import `Oct.xlsx` theo xác nhận người dùng: thêm 209 buổi
28/09–25/10, giữ nguyên 105 buổi cũ. Tháng 10 hiện 237 buổi, tổng **19.270.000đ**,
kỳ vẫn mở, chưa chốt. Có receipt chống lặp, backup và 15 lượt vắng được khôi phục;
xem [OCTOBER_2026_IMPORT.md](OCTOBER_2026_IMPORT.md) trước mọi lần import lại.
Backup ngày 08/11 tại `C:\KimAcademy\backups\factors-20261108` và
`C:\KimAcademy\backups\fixed-rule-20261108`. Công thức lương cố định trong đợt này
đã được thay bằng [đơn giá riêng theo giáo viên](TEACHER_PRICING.md).

**Định dạng ngày 08/11:** ngôn ngữ đang bật `en_US` đã đổi `res.lang.date_format`
thành `%d/%m/%Y` (dd/mm/yyyy), giữ nguyên time format và dữ liệu ISO trong DB/API.
Lịch công khai cũng dùng ngày dạng số trong dòng hoàn tất nhận xét AI; JS cache key
`17.0.1.18.0-dateformat1`. Cấu hình/view/file cũ lưu ở
`C:\KimAcademy\backups\date-format-20261108`; thay qua ORM và signal cache, không
restart worker. Reload trình duyệt để nhận locale mới. Source thay đổi chưa commit.

**Khoảng giờ 18.2:** form và hai list buổi học dùng bộ chọn **bắt đầu → kết thúc**
cùng dòng, có thời lượng tham khảo; khóa khi đã chốt, độc lập giờ tính tiền.
Đã qua 79 bài và biên dịch bundle, giữ nguyên giờ/tiền của 314 buổi. Chưa kiểm tra
trực quan do công cụ Chrome lỗi. Xem [SESSION_TIME_RANGE.md](SESSION_TIME_RANGE.md).

## 2. Kiến trúc và nghiệp vụ cần giữ

Odoo 17 Community + PostgreSQL 15. Repo tên vn-hrm nhưng ứng dụng là GVNN; không
phục hồi addon HRM cũ chỉ vì tên repo.

- `edu_gvnn`: giáo viên, học viên, lớp, tuần, buổi học/điểm danh, học phí/lương,
  thu/chi, import/export; dashboard ở `vnpt_hrm_dashboard`.
- `edu_landing`: website/login và hồ sơ biên tập, tách khỏi hồ sơ vận hành có avatar.
- `edu_video`: Drive → YouTube, ảnh bìa/playlist; `edu_session_review`: Gemini.
  Hai hàng đợi độc lập; lỗi AI không được chặn upload hay làm mất link YouTube.
- `edu_zalo` + `services/zalo-bridge`: lịch gửi và sổ chống gửi trùng.
- `vnpt_base` + `muk_theme`: nền/theme, notebook, menu và giao diện backend.

Các quyết định đã chốt:

- Giữ khóa buổi/điểm danh và đơn giá sau chốt lương; không bỏ khóa để sửa UI.
- List Video buổi học cho sửa trạng thái/học viên theo quyền, có nút Chi tiết.
  **Đã có nhận xét** tự check khi có ít nhất một báo cáo AI done trong lịch sử.
- Nút copy link chỉ icon, riêng từng phần. Phần 1 nằm trên session; phần sau dùng
  `edu.session.recording.part`, không ghi đè phần 1 bằng phần 2.
- Giáo vụ/Quản lý chỉ thấy Trang chủ và GVNN ở sidebar; quản trị hệ thống giữ đầy đủ menu.
- Lịch công khai cần query teacher. Link edit chứa token bí mật; giữ quyền/CSRF và
  kiểm tra phiên bản dữ liệu khi lưu, không đưa token thật vào Git/log.
- Tuần 103 đã nhập 52 buổi / 79 lượt tham dự; tuần 104 đã nhập 53 buổi / 79 lượt.
  **MOSHOOD chính là SMITH**. Không tạo giáo viên trùng hoặc import đè lịch đã chỉnh.
- Tuần 99–102 đã nhập 08/11 từ Oct.xlsx (209 buổi duy nhất); ghi chú có tên học viên
  có thể biểu thị người vắng đã bị xóa khỏi cột Student. Phải khôi phục roster và
  đánh vắng đúng người; không hiểu thành học thay hoặc bỏ mất bạn đó.

Nghiệp vụ tài chính/import: [GVNN_PLAN.md](GVNN_PLAN.md).
Các tính năng khác xem [danh mục tài liệu](README.md).

## 3. Tích hợp đang vận hành

**YouTube:** public, ảnh bìa và playlist tự động. Bìa JPEG 3840×2160 dưới 2 MB có
tên giáo viên/học sinh, chỉ áp dụng **video mới**, không backfill video cũ.
Upload/thumbnail/playlist retry riêng; không upload lại vì playlist thất bại.

**Zalo:** nhóm KIMACADEMY - TRẢI NGHIỆM NÓI ONLINE đã xác nhận; gửi 09:00 theo
Asia/Ho_Chi_Minh, gửi bù 6 giờ trong cùng ngày. Bridge dùng TLS 1.2, vẫn xác minh
chứng chỉ. Giữ credentials/nhóm/ledger trong volume production. Kết quả gửi không
rõ là uncertain, không tự gửi lại; chỉ dùng API đọc để probe.

**AI:** người dùng chọn **Free Tier, trực tiếp tuần tự**, `review_execution=sync`,
model `gemini-3.5-flash-lite`. Worker AI/video bật; khôi phục 23 cron lúc migration.
Không đổi sang Batch hoặc bật Billing. Default code còn Batch; cấu hình DB hiện tại
mới là quyết định vận hành. Google connected trong DB không chứng minh mọi API luôn
sẵn sàng. Không gửi tin/upload/phân tích thật chỉ để kiểm thử khi chưa được yêu cầu.

## 4. Hàng đợi và quyền phục hồi

Snapshot migration: 105 buổi, 74 học viên, 6 giáo viên, 157 lượt tham dự, 55 video
jobs, 59 AI reports, 16 log Zalo. 192 attachments, trong đó 25 lưu file, không thiếu file.
Video: 50 done / 5 failed. AI: 41 done / 18 failed. Đây là trạng thái cũ được bảo toàn;
không tự retry toàn bộ failed hoặc coi lỗi lịch sử là lỗi mới do migration.

- Có phản hồi/JSON: ưu tiên xác thực hoặc khôi phục offline từ
  `provider_response` / `result_json`, không sửa JSON gốc.
- Inference đã gửi nhưng mất phản hồi: không reset `analysis_started` hoặc tự tạo
  lượt mới. HTTP từ chối rõ ràng khác timeout chưa xác nhận.
- Báo cáo 10 được cho phép đúng một bản thay thế **46**, đã done. Báo cáo 32 được
  cho phép đúng một bản thay thế **47**. Không tạo thêm vì bản cũ vẫn lỗi.
- **38** mất phản hồi chưa có quyền phân tích mới; **40** đã khôi phục offline.
- 39 và 47 đã chuyển Batch → sync trên cùng bản ghi trước migration; đọc trạng thái
  hiện tại thay vì thực hiện lại bước chuyển.
- Receipt chống lặp: `edu_session_review.protocol_recovery_20261102`,
  `edu_session_review.batch_recovery_20261103`,
  `edu_session_review.free_tier_sequential_20261103`.
- Yêu cầu cũ sửa metadata/playlist video `bO-2Y3EaW5E` chưa được cấp quyền;
  không chạy lại script one-off cũ trong artifacts.

Audit chỉ đọc trên .128:

```powershell
Get-Content -Raw -Encoding UTF8 C:\KimAcademy\source\scripts\ops\inspect_ai_reviews.py |
    docker compose -p kimacademy128 -f C:\KimAcademy\compose.production.yml `
        exec -T web odoo shell -d kimacademy --no-http --max-cron-threads=0
```

Script rollback, không gọi Google/tạo/retry báo cáo hoặc in key/URL/tên học sinh.
Kiểm tra stage, loại lỗi và tiến độ trước khi chọn cách xử lý.

## 5. Triển khai và việc còn lưu ý

Runbook production: [KIMACADEMY_SERVER_128.md](KIMACADEMY_SERVER_128.md).
Trước release: chốt commit/diff, backup DB + filestore + Zalo, lưu cờ worker/cron và
chờ checkpoint. Lock: 87425 AI, 87421/87422 video/channel; luồng Zalo cũng phải kết
thúc trước khi dừng. Khôi phục đúng cờ ban đầu sau kiểm tra HTTP/view/schema.

Không dùng down -v, restore local đè production hoặc bật lại .105 song song.
Bộ `deploy/windows/Deploy.ps1` chưa áp dụng cấu hình .128 và chưa bao gồm đủ
pause/checkpoint/backup Zalo; không tự bật runner hoặc KIM_DEPLOY_ENABLED.

- Giữ backup/volume cũ; đối chiếu dữ liệu mới trên .128 trước rollback. Đường dẫn
  backup chốt ở runbook, không phụ thuộc file TEMP.
- Chưa cấp deploy key GitHub riêng cho .128; dùng Git bundle commit đã duyệt hoặc
  deploy key read-only được chủ repo cấp, không sao chép key cá nhân.
- Chưa nghiệm thu reboot; không đổi VM/Docker dùng chung khi Công dân số hoạt động.
- DB có `vnpt_hrm_attendance` installed nhưng thiếu source; không uninstall/xóa dữ
  liệu chỉ để làm sạch log.
- Kiểm thử trên clone neutralized, mock mạng; xem tests của addon và
  [scripts/gvnn_checks/README.md](../scripts/gvnn_checks/README.md).
  Quy tắc code/Git: [CLAUDE.md](../CLAUDE.md).

Các handoff theo ngày và hướng dẫn server cũ đã dọn khỏi docs. Khi cần truy nguyên
một lần triển khai trước đây, xem Git thay vì chạy lại tác vụ trong snapshot cũ.

## Production: sửa giờ kết thúc — 11/11/2026

Đã deploy bản sửa widget thời gian trên production .128: hook Odoo 17 bỏ qua
fieldName và ghi props.name, vì vậy cần component riêng cho mỗi đầu giờ.
Kiểm tra offline bằng hook thực tế đạt: 08:00 → 08:30, AM/PM, nhập dở, dirty
sibling, Save trước blur và giờ sai. Assets backend/web biên dịch đạt, HTTP 200.
Giữ phiên bản GVNN 17.0.1.19.1; không upgrade schema, chỉ thay 2 file JS/XML.
Backup: C:\KimAcademy\backups\time-range-fix-20261111-r2 (DB, Odoo, Zalo, source).
Receipt cờ đã khôi phục: /var/lib/odoo/time-range-fix-20261111-flags.restored.json.
Checkpoint giữ nguyên 366 sessions, 543 attendees, 3 recording parts, 94 video
jobs, 96 AI reviews, 99 review parts; 23 cron/cờ worker được khôi phục đúng cũ.
Không tự sửa giờ cũ hoặc tạo upload/inference để thử. Chưa kiểm tra browser UI.
Đã đọc .105: SessionTimeInput và nhãn Từ/Đến có sẵn là bản sửa tương đương;
GIỮ NGUYÊN source .105, không copy đè từ D:. Production dùng SessionTimeRangeInput
và giao diện trước đó; khi đồng bộ/merge cần bảo toàn thay đổi mới trên .105.
Source chưa commit/push trong phiên này.
## Đã deploy chỉnh giờ dọc và nhập tắt — 11/11/2026

Production .128 đã nhận phần thời gian được duyệt trên dev: hiển thị ngang,
bỏ Từ/Đến, popover chỉnh dọc desktop/dialog mobile, Hủy/Áp dụng cập nhật hai giờ
cùng lần; nhận HHmm (2030 → 20:30, 830 → 08:30), chặn giờ sai. Hai list có cột
Thời gian 190px. Giữ phiên bản GVNN 17.0.1.19.1, không đổi schema.

Gói chỉ 6 file: 4 file widget lấy từ source .105, session_list.scss và session_views.xml
lấy từ production rồi chỉ sửa độ rộng time_start để giữ thay đổi khác trên server.
Views DB được cập nhật đúng width bằng ORM, assets backend/web biên dịch và restart.
Backup DB/Odoo/Zalo/source: C:\KimAcademy\backups\time-editor-20261111.
Release: C:\KimAcademy\incoming\time-editor-20261111.
Receipt: /var/lib/odoo/time-editor-20261111-flags.restored.json.

Đã chạy parser/hook/editor tests đạt; so checksum 6 file đạt; HTTPS/web/tunnel/
Công dân số HTTP 200, bridge healthy, khôi phục worker đúng cờ và 23 cron.
Snapshot trước/sau khớp 366 buổi/543 điểm danh/3 recording parts/94 video jobs/
96 AI reviews/99 review parts, cả kỳ lương/dòng lương/đơn giá/tuần giữ nguyên.
Chưa xác minh thao tác browser desktop/mobile; không suy từ test hook thành UI test.
Các mục chỉ-local về thời gian trước mục này đã được deploy theo phạm vi trên.
Chưa commit/push trong phiên deploy này. Không ghi đè source .105 từ D:.
## Chỉ mở tuần mới nhất mặc định — dev .105, 11/11/2026

Đã thêm SessionListModel vào view edu_session_list. _webReadGroup đặt __fold
trước khi Odoo tải records từng nhóm: chỉ mở tuần có date_from mới nhất trong
các nhóm tuần đang hiển thị/khớp bộ lọc, còn nhóm cũ và nhóm chưa có tuần thu gọn.
Tra edu.week theo date_from desc, number desc, id desc; không suy từ ID/display_name.
Config nhóm đã tồn tại của Odoo giữ ưu tiên nên không reset thao tác mở/đóng của
người dùng hoặc state khi quay lại màn hình. Không thay nhóm theo giáo viên/ngày.
Không tải tất cả records rồi mới thu gọn; expand=1 vẫn giữ để nhóm khác hoạt động cũ.

Test scripts/gvnn_checks/test_session_week_expansion.mjs đạt; assets backend/web
biên dịch đạt, DB neutralized/cron 0 và 320 sessions/476 attendees/55 jobs/59 reviews
không đổi. Backup JS và log: C:\ProgramData\KimAcademySourceCopies\latest-week-dev-20261111.
Chỉ cập nhật dev .105, chưa deploy production, chưa commit/push. Cần mở lại action/
reload trang để nhận default mới thay vì phục hồi state cũ đã mở tất cả nhóm.
## Đã deploy mặc định chỉ mở tuần mới nhất — 11/11/2026

Production .128 đã nhận SessionListModel với __fold trước khi tải records nhóm;
chỉ mở tuần có date_from mới nhất trong nhóm đang hiển thị/khớp bộ lọc. Snapshot:
tuần 105 có 51 buổi; các nhóm khác mặc định đóng, vẫn mở thủ công được. Giữ state
mở/đóng do người dùng chọn và giữ cách nhóm giáo viên/ngày. Reload trang để bỏ
model state cũ đang mở tất cả tuần. Không tuyên bố đã đo FPS/độ mượt thực tế.

Gói chỉ 1 file session_list.js: ghép logic đã kiểm tra từ .105 vào bản production
hiện tại, bảo toàn các code khác. Giữ GVNN 17.0.1.19.1. Tests mặc định nhóm đạt,
assets backend/web đạt, source checksum/HTTPS/tunnel/Công dân số đạt, bridge healthy.
Đối chiếu checkpoint: 366 buổi, 543 điểm danh, 94 video jobs, 96 reviews, 99 parts
AI, 3 recording parts và kỳ lương/dòng lương/đơn giá/tuần không đổi. Worker và
23 cron đã khôi phục đúng receipt /var/lib/odoo/latest-week-20261111-flags.restored.json.
Backup DB/Odoo/Zalo/source: C:\KimAcademy\backups\latest-week-20261111.
Release: C:\KimAcademy\incoming\latest-week-20261111.
Mục dev-only về mặc định tuần ngay trước đã được deploy theo phạm vi này.
Không copy đè workspace .105, chưa commit/push trong phiên deploy.
## Menu Xử lý Drive → Nhận xét — chỉ dev .105, 11/11/2026

Đã nâng edu_session_review lên 17.0.2.3.5 trên dev, chưa deploy production.
Menu dưới Lịch học, ngay sau Xử lý Drive → YouTube; chỉ Quản lý theo ACL review
hiện hữu. Mỗi dòng là một lần phân tích, không phải kết luận video hiện tại lỗi
nếu báo cáo cũ đã được thay thế bởi báo cáo done. List readonly 40 dòng/trang,
ngày/tuần/GV, số video, trạng thái, bước xử lý, % byte Gemini đã nhận, thời gian
thử lại và lỗi. 100% tải video không đồng nghĩa đã có nhận xét. Bước lỗi lấy
last_error_stage khi failed để không bị cleanup che; next_attempt chỉ hiện cho
lượt đang chờ retry, không hiện lịch cleanup như một lịch phân tích lại.
Nút Cập nhật tiến độ chỉ reload, không gọi Google/tạo/retry lượt phân tích.
Bộ lọc xử lý/lỗi/done/hủy/chờ thử lại, tìm theo GV/tuần/buổi/ngày/nội dung lỗi.
Mở dòng/Chi tiết dùng form nhận xét có sẵn, có từng video nguồn và tiến độ phần.

Source mới models/review_monitor.py, views/review_monitor.xml và 3 test mới.
3 tests đạt (0 lỗi) trên gvnn_video_test_20261109, dùng mock không gửi mạng.
Đã upgrade đúng addon bằng Dev-105.ps1, backup DB trước upgrade, neutralize lại;
menu/action/views/read 40 bản ghi đạt, 59 reviews/320 buổi giữ nguyên, cron 0,
Google/Gemini gửi thật tắt, HTTP 200. Action dev 304, menu 258.
Gói/backup source/log: C:\ProgramData\KimAcademySourceCopies\review-monitor-dev-20261111.
Chưa commit/push. Production hiện vẫn review 17.0.2.3.4.

Audit AI production trước yêu cầu menu: 74 done/22 failed lịch sử/1 processing;
xét mới nhất mỗi buổi: 71 done/10 failed/1 processing. R97 đang upload, bị
ConnectionError nhưng chưa inference; không reset. R94 canDownload=false được
Google xác nhận GET metadata, cần chủ file cấp quyền tải; không né quyền. R89
HTTP503 đã hết retry; R60 có JSON lưu nhưng evidence học sinh start=end=7 giây
bị validator từ chối; chưa sửa JSON hoặc validator. R59/57/56/53 OAuth lỗi cũ,
metadata hiện đọc/tải được, chưa requeue. R58 tương tự nhưng tuần khóa; R38 mất
phản hồi và tuần khóa, R76 chưa xác nhận inference: không tự chạy lại. Chưa có
thay đổi code/config/ledger production trong audit, không tạo inference mới.
Việc sửa lỗi AI triệt để trước yêu cầu menu vẫn chưa hoàn tất; không coi menu
quan sát là bản sửa nguyên nhân lỗi. Audit/log an toàn tại incoming\ai-audit-20261111
và artifacts/ai-audit-20261111 ở máy D:, không có key/URL video/phản hồi AI thô.

## Gom nhóm menu Lịch học — chỉ dev .105, 11/11/2026

Lịch học → Buổi học (menu_edu_session_root) chứa Buổi học và Video buổi học.
Lịch học → Xử lý video (edu_video.menu_video_processing_root) chứa hai màn hình
Drive → YouTube và Drive → Nhận xét. Tuần học vẫn trực tiếp dưới Lịch học.
Giữ nguyên action/menu XMLID cũ và quyền: nhóm xử lý chỉ Quản lý. Chỉ thay parent
và thêm 2 nhóm; không chuyển các menu khác. Giữ phiên bản module hiện có.
Đã upgrade 3 addon edu_gvnn,edu_video,edu_session_review bằng helper dev, backup DB
trước upgrade, xác minh cây menu/action/quyền đạt, 320 buổi/59 reviews, cron 0,
gửi thật tắt, HTTP 200. Gói/backup/log: C:\ProgramData\KimAcademySourceCopies\schedule-menus-dev-20261111.
Test review_monitor đã cập nhật parent mong đợi. Chưa deploy production hoặc push Git.


11/11/2026 — Đổi tên menu trên dev .105: Buổi học → Lịch và điểm danh / Video và nhận xét;
Theo dõi xử lý → Đăng YouTube / Nhận xét AI. Tuần học giữ nguyên. Chỉ đổi 5 tên
trong source XML và ORM, giữ parent/action/ACL, signal cache, HTTP 200. Backup:
C:\ProgramData\KimAcademySourceCopies\schedule-menu-names-dev-20261111 và
/var/lib/odoo/schedule-menu-names-20261111-before.json. Chưa deploy production.


11/11/2026 — Người dùng đã chốt tên ngắn, thay bộ tên dài trước đó trên dev .105:
Lịch học → Buổi học → Điểm danh / Video; Lịch học → Tuần học;
Lịch học → Xử lý → YouTube / Nhận xét AI. Chỉ đổi tên, giữ parent/action/ACL.
Backup: C:\ProgramData\KimAcademySourceCopies\menu-short-names-dev-20261111.
Đã cập nhật XML và ORM/signal cache, HTTP 200. Chưa deploy production.


## Icon menu Lịch học — chỉ dev .105, 11/11/2026

Đã thêm Font Awesome sẵn có: calendar (Lịch học), book (Buổi học),
check-square-o (Điểm danh), video-camera (Video), calendar-o (Tuần học),
cogs (Xử lý), youtube-play (YouTube), comment-o (Nhận xét AI). Giữ tên/ACL/action.
2 asset schedule_menu_icons.xml/scss trong edu_gvnn kế thừa template navbar
và BurgerSection của web, map theo XMLID cố định, icon aria-hidden=true, màu
chủ đạo và cùng bề rộng 18px. Menu khác không gắn icon. Không thêm CDN/JS listener.
Đã upgrade edu_gvnn đúng dev; kiểm tra specs XPath bằng cơ chế kế thừa Odoo cho
desktop/mobile và biên dịch backend/web assets đạt; cron 0/gửi thật tắt, HTTP 200.
Chưa nghiệm thu trực quan browser 390px. Gói/backup manifest/log:
C:\ProgramData\KimAcademySourceCopies\schedule-menu-icons-dev-20261111.
Chưa deploy production, chưa commit/push. Lần deploy sau cần bao gồm cả menu
nhận xét AI (review 2.3.5), cây menu/tên ngắn và assets icon đang chờ trên dev.


11/11/2026 — Đã mở rộng Font Awesome cho toàn bộ menu con GVNN trên dev .105:
28 menu đang active dưới GVNN đều có map icon, gồm Danh mục/Tài chính/Báo cáo/
Cấu hình và các mục con, Google Drive/YouTube, Zalo. Giữ tên/order/action/ACL.
Bổ sung nhánh top-level không có con và More dropdown; mobile dùng BurgerSection
đã có. Các lớp font được kiểm tra có sẵn trong web/static/src/libs/fontawesome/
css/font-awesome.css. Specs kế thừa desktop/mobile và assets backend/web đạt;
cron 0/gửi thật tắt. Backup/log: C:\ProgramData\KimAcademySourceCopies\gvnn-menu-icons-dev-20261111.
Chỉ sửa schedule_menu_icons.xml, chưa deploy production/commit/push.

## Đã deploy menu GVNN, icon và màn hình theo dõi AI — 11/11/2026

Production .128 đã nhận đúng 11 file từ dev .105 sau đối chiếu baseline:
GVNN giữ 17.0.1.19.1, Video giữ 17.0.1.11.0, Review lên 17.0.2.3.5.
Cây cuối: Lịch học → Buổi học → Điểm danh / Video; Tuần học giữ trực tiếp;
Lịch học → Xử lý → YouTube / Nhận xét AI. Toàn bộ 28 menu con active của GVNN
có Font Awesome sẵn có, giữ tên ngắn/action/thứ tự/quyền đã duyệt.
Màn hình Nhận xét AI readonly, action 304, có bước xử lý/% byte upload/thử lại/lỗi,
search/filter và Chi tiết. Chỉ Quản lý được xem như quyền review hiện hữu.

Đã chạy lại 3 test TestReviewMonitor đạt (0 failed/0 errors) trên DB thử;
production đã upgrade cả 3 addon, kiểm tra cây menu/quyền/view/read 40 báo cáo,
kế thừa template desktop/mobile và bundle backend/web đạt. So hash đủ 11 file;
HTTPS/web/tunnel/Công dân số HTTP 200, bridge healthy. Chưa có kiểm tra trực quan
browser 390px; không suy test template thành UI/performance test.

Backup DB/Odoo/Zalo/source và checksums:
C:\KimAcademy\backups\gvnn-menus-monitor-20261111.
Gói/script/log: C:\KimAcademy\incoming\gvnn-menus-monitor-20261111.
Receipt đã khôi phục: /var/lib/odoo/gvnn-menus-monitor-20261111-flags.restored.json.
Đã pause/đợi checkpoint, giữ nguyên hash 366 buổi/543 điểm danh/3 recording parts/
94 video jobs/97 reviews/100 AI parts và kỳ lương/6 dòng lương/6 đơn giá/7 tuần.
Khôi phục đúng worker video/AI=True và 23 cron. Không tạo hoặc retry inference,
không reset ledger hay bật Batch/Billing. Màn hình quan sát không sửa các lỗi
AI đã audit trước đó; việc khắc phục nguyên nhân AI vẫn cần tiếp tục riêng.

Các mục dev-only về màn hình theo dõi/cây menu/tên/icon phía trước đã được deploy
theo mục này. Source .105 được giữ nguyên; chưa commit/push trong đợt deploy.
## Bộ lọc Học viên trên danh sách buổi học — chỉ dev .105, 12/11/2026

Thay tìm chuỗi trên attendee_ids bằng student_ids Many2many compute không lưu,
search qua attendee_ids.student_id. Search view dùng chung cho Điểm danh và Video,
chọn đúng hồ sơ tên Việt–Anh; nhiều học viên dùng in (OR), bao gồm học viên vắng.
Context active_test=False cho phép tra lịch sử học viên đã archive. Giữ các bộ lọc
hiện tại, quyền truy cập và khóa tuần/lương; không thay dữ liệu buổi học.

Đã patch chọn lọc source .105, không copy đè toàn workspace từ D:. Upgrade edu_gvnn
bằng helper dev, backup DB tại artifacts/dev105-backups. TestSessionStudentSearch:
1 test nghiệp vụ đạt, 0 failed/0 errors (trùng tên Lily, vắng, nhiều lựa chọn,
kết hợp trạng thái, archive, search model và dùng chung view hai action).
Dev vẫn 320 buổi/476 điểm danh/55 jobs/59 reviews, cron 0, DB neutralized=True,
processing/review tắt; HTTP 200. Giữ phiên bản GVNN 17.0.1.19.1.
Browser create tab vẫn lỗi timeoutMs, chưa kiểm tra trực quan desktop/mobile.

Source thay đổi: models/edu_session.py, views/session_views.xml, tests/__init__.py,
tests/test_session_student_search.py. Backup source/script/log:
C:\ProgramData\KimAcademySourceCopies\student-search-dev-20261112;
bản đối chiếu D: artifacts/student-search-dev-20261112. Chưa deploy production,
chưa commit/push. Link dev từ máy D: http://127.0.0.1:18069/web (SSH tunnel).
## Sửa tìm học viên và bổ sung bảng chọn — chỉ dev .105, 12/11/2026

Thay cách dùng ở mục Bộ lọc Học viên trước đó: search bar chuẩn Odoo 17 không mở
name_search cho Many2many; giá trị nhập là chuỗi nhưng filter_domain cũ dùng in,
nên không có kết quả. Đã bỏ filter_domain để dùng ilike qua _search_student_ids.
Test bổ sung tìm chữ tên Việt/Anh, ngoài kiểm tra theo ID đã có.

Thêm nút Lọc học viên trên toolbar Điểm danh và Video, mở SelectCreateDialog chuẩn
Odoo: tìm tên/mã, chọn một hoặc nhiều hồ sơ. View chọn riêng chỉ có mã, tên Việt-Anh,
lớp, tình trạng; không hiện học phí. Không cho tạo/sửa trong hộp chọn. Domain in
qua attendee_ids.student_id, gồm học viên vắng/archived; bộ lọc hiển thị tên chọn.
Chọn lại thay riêng facet tạo từ nút này, giữ các bộ lọc tuần/giáo viên/trạng thái.
Xóa facet trên thanh tìm kiếm để bỏ lọc. Không đổi model hay dữ liệu buổi học.

Backend TestSessionStudentSearch chạy lại đạt 1 test, 0 failed/0 errors. JS test
scripts/gvnn_checks/test_session_student_picker.mjs và test_session_week_expansion.mjs
đạt. Upgrade dev bằng helper có backup DB. Source backup/log tại
C:\ProgramData\KimAcademySourceCopies\student-picker-dev-20261112;
bản đối chiếu D: artifacts/student-picker-dev-20261112. Chưa deploy/push.
Computer Use không cho tiếp tục do không xác định được URL Chrome đủ tin cậy;
chưa nghiệm thu trực quan desktop/mobile. Không coi test logic là kiểm tra UI.

12/11/2026 — Dev .105: đưa nút Lọc học viên xuống cuối toolbar, class ms-auto căn mép phải. Chỉ đổi session_list.xml và làm mới assets; chưa deploy production. Backup/log: C:\ProgramData\KimAcademySourceCopies\student-filter-right-dev-20261112.

## Đã deploy bộ lọc học viên — 12/11/2026

Production .128 đã nhận 7 file chọn lọc từ dev .105: model student_ids compute/search
không lưu, search view dùng chung Điểm danh/Video, view chọn học viên gọn, nút Lọc
học viên nằm mép phải toolbar (ms-auto), JS tạo/thay facet chọn nhiều học viên và
bài test. Giữ GVNN 17.0.1.19.1, Video 17.0.1.11.0, Review 17.0.2.3.5.
Tìm chữ dùng ilike; nút mở bảng chọn hồ sơ Việt-Anh, gồm buổi học viên vắng,
archived tra bằng bảng chọn. Chọn nhiều dùng in (OR), giữ các bộ lọc khác.
Người dùng đã xác nhận tính năng trên dev, chốt đưa nút sang phải trước deploy.

Upgrade riêng edu_gvnn sau pause và advisory checkpoint; backup DB, Odoo data,
Zalo data, source tại C:\KimAcademy\backups\student-filter-20261112, có dump list
và checksums.json. Release C:\KimAcademy\incoming\student-filter-20261112.
Receipt /var/lib/odoo/student-filter-20261112-flags.restored.json.
So hash trước/sau upgrade nguyên vẹn: 366 sessions, 543 attendees, 3 recording
parts, 98 video jobs, 102 reviews, 105 AI parts, 1 payroll period, 6 payroll lines,
6 rates, 7 weeks. Không tạo job/inference/gửi tin để thử. Worker AI/video True,
23 cron và cờ Zalo gốc đã phục hồi. Source hash đủ 7 file đạt; search theo ID/chữ,
view theo quyền, XML inheritance và bundle assets đạt; HTTP web/HTTPS/tunnel/
Công dân số 8079 đều 200, bridge healthy. Chưa thao tác trực quan production.
JS picker/week-expansion test chạy lại đạt; backend 1 test đã đạt trên dev ở
lượt trước, không chạy test tạo dữ liệu trên production. Chưa commit/push.
Các ghi chú chỉ-dev về bộ lọc/nút ở trên đã được deploy theo phạm vi mục này.
## Hai ô chỉ số AI trên form buổi học — chỉ dev .105, 12/11/2026

Thêm widget edu_review_highlights ngay trước notebook của edu.session, chỉ Quản lý
và chỉ khi lần nhận xét mới nhất done + source_current. Hai ô dùng chung field
ai_review_time/ai_review_score với tab AI, thêm related không lưu teaching_percent
và sufficient_data. Thanh tỷ lệ chỉ hiện khi đủ dữ liệu; không tự phân loại Tốt/Khá.
Bấm ô dùng nav-link[name=ai_review] của Notebook chuẩn Odoo để mở tab AI, không
save, gọi API hoặc tạo phân tích. Tab AI giữ nguyên. Desktop hai cột, <=575px một
cột, màu theme, focus bàn phím và progressbar có nhãn. Không đổi worker/report.

Đã upgrade riêng edu_session_review bằng helper dev (giữ 17.0.2.3.5), backup DB
trong artifacts/dev105-backups; source/log gói tại
C:\ProgramData\KimAcademySourceCopies\review-highlights-dev-20261112.
D: artifacts/review-highlights-dev-20261112. Sáu file: __manifest__.py,
models/session.py, views/review.xml, static/src/fields/review_highlights.js/xml/scss.

Đã đối chiếu 38 kết quả done còn khớp: thời gian/điểm bằng tab AI, tỷ lệ theo độ
chính xác một chữ số thập phân của report; view không mở rộng quyền Giáo vụ, bundle
CSS/JS đạt. Toàn bộ hash nghiệp vụ trước/sau giữ nguyên: 320 sessions/476 attendees/
55 jobs/59 reviews/60 parts AI và kỳ lương/tuần. Cron 0, worker thật tắt, HTTP 200.
Đã kiểm tra trực quan Chrome desktop và giả lập Responsive 390px, không tràn ngang
ở hai ô; bấm ô mở tab AI đúng. Ví dụ dev session 42: 29:10 / 30:06, 96.9%, 8.5/10.
Browser API vẫn lỗi timeoutMs, kiểm tra bằng native CUA. Chưa deploy production,
chưa commit/push; không gửi thêm inference/video để thử. Link ví dụ:
http://127.0.0.1:18069/web#id=42&model=edu.session&view_type=form
## Cảnh báo thiếu thời gian giảng dạy — chỉ dev .105, 12/11/2026

Theo ngưỡng đã yêu cầu: tiết theo lịch 30 phút, thực dạy <25 phút; tiết 60 phút,
thực dạy <50 phút. Bằng 25/50 không cảnh báo; chưa áp dụng ngưỡng khác. Mốc tiết
lấy giờ bắt đầu/kết thúc, không dùng cột minutes chỉnh tay, hệ số tiền hay độ dài
video. Hiển thị thực dạy mm:ss và số phút tiết để tránh nhầm 100% video là đủ tiết.
So sánh ở độ chính xác giây giống số hiển thị report. Chỉ dùng report mới nhất
done, source_current, sufficient_data. Kết quả thiếu dữ liệu/cũ/đang chạy không báo
thiếu giờ. Không đổi điểm AI, raw JSON, prompt, worker hoặc phát sinh inference.

Model mới models/duration_warning.py bổ sung compute không lưu trên review;
session related ai_review_duration_warning. Hiện nền vàng/nội dung ở ô thời gian,
alert trong tab AI và form chi tiết báo cáo. Giữ quyền manager hiện có.
Đã upgrade riêng edu_session_review, giữ version 17.0.2.3.5, backup DB bằng helper.
TestReviewDurationWarning: 2 tests đạt, 0 failed/0 errors, gồm 24:59/25:00,
49:59/50:00, lịch 30 phút/video60, thiếu dữ liệu, stale, processing và tiết45.
Mock không gọi API. Trên clone dev có 5 cảnh báo, ví dụ session20 lịch30 phút,
thực dạy21:32/video21:32. Dữ liệu/hash nghiệp vụ vẫn 320 buổi/476 điểm danh/55 jobs/
59 reviews/60 AI parts và kỳ lương/tuần; cron0, gửi thật tắt, assets/HTTP200 đạt.
Đã mở Chrome desktop xác nhận nền vàng và cảnh báo trong tab AI.
Backup/script/log: C:\ProgramData\KimAcademySourceCopies\review-duration-dev-20261112;
D: artifacts/review-duration-dev-20261112. Chưa deploy production/commit/push.
## Badge cảnh báo AI trên list — chỉ dev .105, 12/11/2026

Tận dụng cột Nhận xét (ai_review_done, optional và manager như cũ), không thêm cột.
Widget edu_review_list_status dùng JSON compute không lưu ai_review_list_status:
- done/current bình thường: tích xanh Đã có;
- done/current thiếu thời gian: vàng, mm:ss < 25′/50′, dòng nhỏ Cần kiểm tra;
- done/stale: Kết quả cũ; queued/processing/analyzing: Đang xử lý;
- failed: Lỗi phân tích; cancelled: Đã hủy; chưa có: dấu gạch.
Tooltip đủ lời cảnh báo. Bấm badge gọi action_open_ai_review hiện có để mở báo cáo,
không gọi Gemini/tạo retry. Lưu chỉnh sửa dòng nếu có trước khi chuyển trang.
Không dùng màu nền cả dòng: giữ nền hồng thiếu YouTube độc lập. Cột tối thiểu136px.
Áp dụng cả Điểm danh và Video. Ngưỡng vẫn theo tiết theo lịch30/60,25/50 như mục trước.

Upgrade riêng edu_session_review, giữ17.0.2.3.5. Backup DB bằng helper dev.
TestReviewDurationWarning chạy lại3 tests đạt,0 failed/0 errors, gồm ngưỡng và trạng
thái warning/success/stale/failed. Mock không gửi mạng. View hai list, assets,
action mở đúng review và5 badge cảnh báo thực tế đã xác minh. Hash mọi bảng nghiệp
vụ/ledger trước/sau nguyên vẹn:320 sessions,476 attendees,55 jobs,59 reviews,60parts
AI và kỳ lương/tuần; cron0,worker thật tắt,HTTP200. Đã mở Chrome desktop xem badge
21:32 <25′/Cần kiểm tra, bấm mở đúng review44 của session20; không phát sinh phân tích.
Gói8file,backup/log tại C:\ProgramData\KimAcademySourceCopies\review-list-dev-20261112;
D:artifacts/review-list-dev-20261112. Chưa deploy production/commit/push.

12/11/2026 — Chỉ dev .105: hai nút get_formview_action trên Điểm danh/Video bỏ string Chi tiết, giữ icon fa-external-link và help Xem chi tiết buổi học. Patch chọn lọc session_views.xml, upgrade edu_gvnn bằng helper có backup DB. Hai view hợp nhất và HTTP200 đạt, cron0. Backup/log C:\ProgramData\KimAcademySourceCopies\session-detail-icon-dev-20261112. Chưa deploy/push.

## Link video gọn và nút copy cố định — chỉ dev .105, 12/11/2026

Danh sách Video: hai cột link chỉ hiện nhãn Phần1/Phần2... (tên cột đã phân biệt
Drive/YouTube). Rê nhãn thấy URL đầy đủ, bấm vẫn dùng UrlField chuẩn mở link.
CopyButton chuẩn được subclass template cục bộ để có tooltip/aria Sao chép link,
icon không chữ; grid dành riêng30px cho nút, minmax(0,1fr) cho nhãn để URL không
đẩy nút ra ngoài. Copy nhận nguyên chuỗi URL của session/phần bổ sung, không rút
ngắn dữ liệu. Khi edit, dòng trên là số phần+copy, dòng dưới input URL đầy đủ;
link trống hiện PhầnN·—, tooltip Chưa có link. Cột width khởi tạo200px, vẫn resize.
Không thay business logic, auto-queue, tuần/lương khóa hoặc dữ liệu URL.

Bốn file: session_video_links.js/xml/scss và views/session_views.xml trong edu_gvnn.
Patch chọn lọc trên .105, upgrade riêng addon bằng helper có backup DB, giữ17.0.1.19.1.
Nguồn/log/gói: C:\ProgramData\KimAcademySourceCopies\video-links-compact-dev-20261112;
D: artifacts/video-links-compact-dev-20261112. XPath inheritance CopyButton, binding
URL gốc2nhánh, props edit/readonly, viewwidth và bundle CSS/JS đạt. Hash bảng nghiệp
vụ/ledger giữ nguyên320buổi/476điểm danh/55jobs/59reviews/60AIparts và lương/tuần.
Cron0,worker thật tắt,HTTP200. Đã mở Chrome desktop thấy copy riêng luôn hiện,
không dùng upload hay inference để thử. Chưa deploy production/commit/push.
12/11/2026 — QA bổ sung link gọn: đã kiểm tra nhãn Phần 1 trên cột hẹp, xác minh clipboard chứa nguyên URL YouTube qua UI (không truy cập link); mở chế độ sửa thấy đủ hai ô URL, không sửa/lưu dữ liệu.

## Tách sửa / mở / copy link video — chỉ dev .105, 12/11/2026

Theo phản hồi người dùng, bỏ nhãn Phần1 dạng hyperlink trong vùng nội dung.
Widget hiện rõ Đã có link (tích xanh) / Chưa có link, bên dưới là PhầnN · bút Sửa
khi chưa khóa tuần/lương. Bấm vùng nội dung bubble lên ListRenderer để vào inline
edit, không điều hướng. Chỉ icon ↗ riêng mới dùng UrlField readonly mở tab mới;
icon copy dùng nguyên CopyButton/URL như trước. Khi edit, UrlField readonly=False
hiện ô URL thật. Mỗi phần giữ riêng trạng thái và nút thao tác. Flex-wrap cho phép
hai nút xuống dòng trong cột hẹp, không bị mất do tràn nội dung. Giữ cờ khóa cũ.

Chỉ static assets, không đổi model/view DB: source backup ba file
session_video_links.js/xml/scss tại
C:\ProgramData\KimAcademySourceCopies\video-links-edit-dev-20261112;
D: artifacts/video-links-edit-dev-20261112. Đã kiểm tra template phân tách input
và open action, binding copy2nhánh, CSS/JS build đạt, business/ledger hash nguyên
vẹn, cron0. Native Chrome: bấm Đã có link của session20 hiện2 ô URL trong dòng và
vẫn ở danh sách dev; không đổi/lưu URL, không gửi API/upload/phân tích. Chưa deploy
production, chưa commit/push. Mục này thay cách click nhãn PhầnN mở link ở mục trước.

12/11/2026 — Chỉ dev .105: thu gọn cột Thời gian190→160px ở cả hai list, GG Drive/YouTube200→152px. Đồng bộ min-width CSS của link152px, picker thời gian136px, flex-basis nhãn link72px để icon mở/copy còn đủ chỗ. Patch chọn lọc3file, upgrade edu_gvnn bằng helper có backup DB, giữ version. View160/152/152, assets và HTTP200 đạt, cron0. Backup/log C:\ProgramData\KimAcademySourceCopies\session-column-widths-dev-20261112. Chưa deploy production/push.

## Đã deploy UI buổi học và cảnh báo AI — 13/11/2026

Mục này thay trạng thái chỉ-dev của các thay đổi UI ngày 12/11 bên trên.
Production .128/kimacademy đã nhận đúng 18 file khác biệt từ dev .105: hai ô AI
trên form, cảnh báo thực dạy dưới 25/50 phút cho lịch 30/60 phút và badge Nhận xét;
Chi tiết chỉ icon; trạng thái link video với sửa/mở/copy riêng; cột 160/152/152px
và căn trái tiêu đề Thời gian. Upgrade edu_gvnn và edu_session_review, giữ phiên bản
17.0.1.19.1 và 17.0.2.3.5; edu_video vẫn 17.0.1.11.0. Không đổi cơ chế AI/upload.

Pause cờ worker/Zalo và 23 cron, đợi advisory checkpoint trước dừng web/bridge.
Backup đủ DB (pg_restore --list đạt), Odoo data, Zalo và source, có checksums.json:
C:\KimAcademy\backups\ui-release-20261113. Script/gói/checksum:
C:\KimAcademy\incoming\ui-release-20261113; D: artifacts/ui-release-20261113.
18 source hash sau deploy khớp. View theo quyền, computed badge và CSS/JS build đạt;
14 buổi có cảnh báo thời lượng. Hash toàn bảng trước/sau nguyên vẹn: 366 buổi,
543 điểm danh, 3 phần video bổ sung, 98 jobs, 102 reviews, 105 AI parts, 1 kỳ lương,
6 dòng lương, 6 đơn giá, 7 tuần. Không dùng gửi tin/upload/inference để kiểm thử.

Đã khôi phục đúng cờ gốc: AI/video bật, Zalo giữ nguyên, 23 cron hoạt động;
receipt /var/lib/odoo/ui-release-20261113-flags.restored.json. Login local/HTTPS,
tunnel ready và Công dân số 8079 đều HTTP200; DB/bridge healthy. Không tác động
container Công dân số. Kiểm tra trực quan sau deploy chưa thực hiện; kiểm tra UI
trên dev và hạn chế Chrome được ghi tại các mục trước. Chưa commit/push.

Preflight lần đầu dừng trước pause vì Path trong manifest serialize thành object;
đã sửa thành chuỗi và dry-run kiểm chứng độc lập mọi baseline/ZIP hash trước deploy.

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

## Cột video và popover nhập link — chỉ dev .105, 14/11/2026

Đổi Link GG Drive/Link YouTube thành GG Drive/Youtube, width/min-width 140px. Mỗi
phần có trạng thái + số phần phía trên; icon mở/copy nằm hàng riêng phía dưới.
Bấm nội dung mở popover (mobile dùng dialog) sửa riêng loại link của cột, mỗi phần
một ô, Lưu/Hủy. Bản nháp dùng state riêng, Hủy trước lưu không cập nhật record.
GG Drive có thể thêm phần mới; Youtube sửa các phần sẵn có. Không xóa phần đã lưu
qua popover, không mở URL khi bấm nội dung. Khóa tuần/lương vẫn chặn cả UI/backend.

Lưu dùng record.update với save:true và một lệnh web_save cho parent + x2many;
chỉ gửi URL của cột đang sửa, trim và kiểm tra URL trước khi cập nhật. Tuân thủ
ràng buộc cũ về thay Drive đã có YouTube/lịch sử upload; không tự xóa link kia.
Khi lỗi/mất kết nối không tự retry, giữ thông báo yêu cầu kiểm tra/tải lại.

Thay 5 file widget/view/SCSS và thêm test Python/test import. Node check mới:
scripts/gvnn_checks/test_video_link_editor.mjs (draft/cancel, atomic commands,
validation, độc lập cột, locks, thêm phần, thất bại lưu) đạt. 16 test backend
TestVideoLinkEditor/TestRecordingParts/TestWeekLock đạt, 0 lỗi; không gọi API thật.
Backup DB bằng helper dev, source trước sửa và log tại
C:\ProgramData\KimAcademySourceCopies\video-link-popover-dev-20261114;
D: artifacts/video-link-popover-dev-20261114. Giữ edu_gvnn 17.0.1.19.1.
Chưa deploy production/commit/push. Kiểm tra trực quan đang chờ.
Nghiệm thu kỹ thuật: view GG Drive/Youtube 140px và assets backend/web build đạt;
hash dữ liệu nghiệp vụ/AI ledger trước/sau giữ nguyên, cron/tích hợp thật tắt.

14/11/2026 — QA trực quan popover chưa thực hiện: Computer Use gặp lỗi kích hoạt cửa sổ, sau đó hai lần phát hiện user input trong Chrome; đã dừng tương tác để không can thiệp thao tác người dùng. Node check + 16 backend tests + view/assets/hash đã đạt; chưa deploy production.

## Đã deploy cột video và popover nhập link — 14/11/2026

Production .128/kimacademy nhận đúng 7 file khác biệt từ dev .105: widget JS/XML/SCSS,
SCSS list, view buổi học và test Python/import. Hai cột đổi thành GG Drive/Youtube,
width/min-width 140px. Mỗi phần hiển thị trạng thái/số phần trên, icon mở/copy dưới.
Bấm nội dung mở popover sửa riêng loại URL của cột; mobile dùng dialog, có Lưu/Hủy.
Bản nháp không ghi trước khi Lưu. Hỗ trợ cập nhật nhiều phần cùng web_save, thêm
phần GG Drive, giữ link ở cột còn lại và mọi khóa/ràng buộc lịch sử video hiện có.
Không sửa cơ chế upload/AI, không gửi/upload/phân tích thật để kiểm thử.

Chỉ upgrade edu_gvnn, giữ 17.0.1.19.1; edu_video 17.0.1.11.0 và review17.0.2.3.5
không đổi. Kiểm tra trước deploy: Node script test_video_link_editor.mjs đạt;
16 test backend trên dev đạt, gồm atomic web_save và locks. Không coi là vừa chạy
lại test trên production. QA trực quan riêng popover chưa làm được vì Computer Use
phát hiện user input/không kích hoạt được Chrome; người dùng đã yêu cầu deploy.

Preflight độc lập xác minh 7 baseline và từng file ZIP. Backup đủ DB (pg_restore
--list), Odoo data, Zalo và source, có checksums.json tại
C:\KimAcademy\backups\video-popover-release-20261114. Script/gói/log:
C:\KimAcademy\incoming\video-popover-release-20261114;
D: artifacts/video-popover-release-20261114. Source Git HEAD vẫn a75540e6ab4b57b74bd63a7eff173695306a75b7;
không pull/commit/push. Giữ mọi working tree khác ngoài gói.
Nghiệm thu production: full hash giữ nguyên cho 367 buổi, 544 điểm danh, 3 phần video,
98 jobs, 110 reviews, 113 AI parts, 1 kỳ lương/6 dòng lương/6 đơn giá/7 tuần.
View theo quyền, template CopyButton, assets backend/web và 7 source checksum đạt.
Đã phục hồi chính xác cờ AI/video/Zalo và 23 cron; receipt
/var/lib/odoo/video-popover-release-20261114-flags.restored.json. HTTP login nội bộ/HTTPS,
tunnel ready và Công dân số8079 đều200; DB/Zalo bridge healthy. Chưa QA trực quan sau deploy.


Dev .105 (15/11): icon Theo dõi học phí = fa-folder-open-o; Thống kê = fa-area-chart; Tổng hợp tháng = fa-calendar; Tổng hợp năm = fa-archive. Receipt tuition-icons-dev-20261115. Chưa deploy production.
