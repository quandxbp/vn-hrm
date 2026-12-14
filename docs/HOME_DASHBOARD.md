# Trang chủ GVNN — tổng quan tuần học

Bản đã triển khai giữ khung chào, phím tắt theo quyền, lịch và cảnh báo tuần, danh sách học viên cần xử lý. Nút Kỳ lương mở thống kê. Đã bỏ hai phím tắt Thu học phí và Xuất điểm danh. Xem phần nghiệm thu cuối tài liệu.

## Lịch sử thử nghiệm và khôi phục 15/11/2026

Bố cục tổng hợp đầu tiên đã được hoàn nguyên (receipt home-original-restore-dev-20261115). Phần sau ghi lại diễn biến từng bản.

## Phạm vi dev 15/11/2026

Chỉ dev .105, addon vnpt_hrm_dashboard; không deploy production, không đổi phiên bản.
Giữ Cảnh báo tuần và Học viên cần xử lý làm phần chính, sau bốn KPI lịch tuần.
Bỏ các shortcut Xuất điểm danh, Thu học phí và biểu đồ thu/chi theo tháng/năm.

- Chọn tuần, mặc định tuần chứa hôm nay hoặc tuần gần nhất đã bắt đầu. KPI Tổng /
  Đã dạy / Chưa dạy / Nghỉ; Chưa dạy ghi thêm số buổi đã qua giờ kết thúc.
- Cảnh báo: ưu tiên liên hệ, học viên vắng, nghỉ nhiều tuần, hết/gần hết học phí,
  đề xuất ngưng học, buổi đã qua giờ chờ xác nhận; video chỉ có một mục thiếu YouTube.
- Học viên cần xử lý: tối đa 8 dòng, mức độ/lý do/số dư/hướng xử lý, giữ đọc được
  contacted/contact_note từ edu.week.alert hiện có. Xem tất cả mở danh sách học viên
  theo đúng ID của bộ lọc; tên học viên mở hồ sơ. Không ghi đè ghi chú liên hệ.
- Biểu đồ lịch theo ngày và bảng theo giáo viên: số buổi từng trạng thái và lượt
  học viên vắng (chỉ từ buổi done). Không đưa tiền giáo viên vào báo cáo tuần cho Giáo vụ.
- Học phí: dùng get_dashboard_data của edu.tuition.tracker, tính đến hôm nay kể cả
  đang xem tuần cũ. Số dư dương/thu tháng/hoàn/hết/gần hết; dẫn sang dashboard học phí.
- Giáo viên (chỉ Quản lý): tổng và bảng phát sinh từ đầu tháng hiện tại đến hôm nay,
  paid_hours/teacher_amount theo business hiện có, cả speaking test và buổi vẫn trả
  lương dù học viên vắng. Không gồm Agency. Không gọi action_compute/chốt/tạo kỳ lương.
  paid trên session đang là khóa/chốt lương, KHÔNG phải sổ tiền thực tế đã trả.
  Vì chưa có sổ thanh toán riêng nên chỉ hiển thị phát sinh và trạng thái chốt.

## Quy tắc cảnh báo

API get_data(week_id=False) chỉ cho Giáo vụ/Quản lý, dùng quyền ORM của người gọi,
không sudo các bảng nghiệp vụ. Bỏ việc _generate cảnh báo mỗi lần mở trang: API mới
chỉ đọc, tổng hợp trực tiếp, không sửa snapshot edu.week.alert hoặc ghi chú liên hệ.
Menu Cảnh báo tuần cũ vẫn có cơ chế tạo báo cáo riêng; không đổi workflow đó.

Vắng trong tuần là học viên được điểm danh vắng ở ít nhất một buổi lesson done
đến hôm nay. Buổi planned không phải vắng; buổi cancel được đếm buổi nghỉ riêng.
Chuỗi nghỉ chỉ tính các tuần đã kết thúc trước hôm nay, liên tiếp theo số tuần,
có điểm danh done vắng và không có buổi present/planned. Tuần chưa có lịch/xác nhận
hoặc đứt số tuần sẽ ngắt chuỗi, không suy diễn dữ liệu còn thiếu thành vắng.
Ngưỡng absent_weeks/stop_suggest_weeks dùng cấu hình sẵn có.

Hết/gần hết học phí và số dư trong bảng ưu tiên luôn là tại hôm nay, có ghi mốc rõ.
Các nhóm cảnh báo có thể trùng học viên nên không dùng biểu đồ tròn loại cảnh báo.
Thiếu YouTube dùng video_warning có sẵn, bao gồm các phần video bổ sung; đếm theo
buổi, không đếm từng file. Không tạo job/gửi YouTube hay Gemini từ dashboard.

## Source và vận hành

- models/edu_dashboard.py: API chỉ đọc, tổng hợp lịch/cảnh báo/học phí/lương.
- static/src/components/hrm_dashboard.{js,xml,scss}: bố cục, chọn tuần, mở danh sách.
- tests/test_home_dashboard.py: kiểm tra nghiệp vụ, phân quyền, JSON, dữ liệu liên hệ.

Cần upgrade vnpt_hrm_dashboard trên đúng DB bằng Dev-105.ps1 và build assets.
Không thay model/view edu_gvnn, không bỏ khóa tuần/lương, không đổi đơn giá hay ledger.
Receipt/backup: artifacts/home-dashboard-dev-20261115 và
C:\ProgramData\KimAcademySourceCopies\home-dashboard-dev-20261115 trên .105.
Desktop/390px chưa QA trực quan: browser connector lỗi tạo tab; không dùng công cụ
khác để vượt giới hạn đó. Kết quả test và đối chiếu dữ liệu ghi trong receipt.


**Dev .105 — đã sửa trang trắng Trang chủ (15/11):** JS mới có BOM trước header
@odoo-module nên Odoo không transpile import, bundle classic báo Cannot use import
statement outside a module. Đã bỏ BOM hrm_dashboard.js, clear cache/build assets.
Bundle tải thực tế qua dev (4.362.981 byte) qua node --input-type=commonjs --check
exit 0; bundle cũ exit 1. Không đổi nghiệp vụ/DB, không restart worker/production.
Cần Ctrl+F5 để tải bundle mới. Chưa kiểm chứng trực quan desktop/390px.
Receipt home-blank-fix-dev-20261115; kiểm tra BOM/bundle ghi thêm trong AGENTS.md.


**Chỉ dev .105 — làm đẹp riêng khung chào (15/11):** nền sáng pha xanh nhẹ,
viền nhấn xanh, tên người dùng nổi bật, ngày/tuần thành nhãn nhỏ, huy hiệu Kim Academy.
Chỉ 2 file hrm_dashboard.xml/scss; template và CSS bên dưới hero đối chiếu giữ nguyên.
XML/assets/CSS và bundle JS thực tế đạt; không đổi API/model, không chạy test nghiệp
vụ không liên quan. Đã QA desktop qua Chrome native; 390px chưa kiểm chứng do viewport chưa áp dụng trên tab đang mở; phím tắt và bố cục
Dashboard cũ vẫn giữ nguyên. Receipt home-greeting-dev-20261115; chưa deploy/commit/push.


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

### Dashboard → Kỳ lương — 16/11/2026, chỉ dev
Phím tắt Kỳ lương mở `edu_gvnn.action_edu_payroll_dashboard` (Thống kê lương giáo viên).
Giữ nhãn/icon và điều kiện chỉ Quản lý; danh sách kỳ lương vẫn truy cập qua menu gốc.
7 kiểm tra quick links đạt; không thay bố cục hoặc tính lương.
Receipt: artifacts/home-payroll-shortcut-dev-20261116. Chưa deploy production.
### Đã triển khai production — 16/11/2026
Toàn bộ các chỉnh sửa Dashboard đã hoàn thiện trên dev đã lên production .128:
khung chào, Truy cập nhanh, Học viên cần xử lý và nút mở danh sách cảnh báo.
Phím tắt Kỳ lương mở Thống kê lương giáo viên (action production 305).
Giữ bố cục dashboard cũ, không đưa bản thiết kế đã bị từ chối lên production.
Receipt/backup: dashboard-release-20261116; chi tiết trong PROJECT_HANDOFF.md.
Chưa QA trực quan production, chưa commit/push.