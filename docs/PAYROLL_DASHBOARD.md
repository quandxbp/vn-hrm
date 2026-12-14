# Thống kê lương giáo viên

## Phạm vi

Đã deploy production .128 ngày 16/11/2026; Dashboard → Kỳ lương mở thẳng trang
Thống kê (action production 305). Receipt dashboard-release-20261116 trong bàn giao.
Các ghi chú Chỉ dev bên dưới là lịch sử xây dựng/kiểm tra trước phát hành.

Addon edu_gvnn, có trên dev .105 và production .128. Menu Tài chính → Lương giáo viên → Thống kê;
Kỳ lương được giữ bên dưới cùng nhóm, giữ XMLID/action cũ và shortcut Kỳ lương.
Chỉ Quản lý được xem, kể cả gọi API trực tiếp hoặc đọc các model chi tiết/xuất file.
Không thay công thức tiền, đơn giá, hệ số, khóa tuần/kỳ lương, trạng thái buổi học.
Không commit/push trong đợt triển khai này.

## Dữ liệu

- Chọn tháng/năm; mặc định tháng hiện tại. Tháng trước lấy hết tháng; tháng hiện
  tại chỉ đến hôm nay theo timezone người dùng. Tháng tương lai không có phát sinh.
- Lương = tổng teacher_amount của các session có paid_hours > 0. Giờ = paid_hours,
  không lấy phút video hay teacher_hours khi chưa đủ điều kiện được trả lương.
- Giữ nguyên giá 1:1/1:2/Speaking Test đã lưu trên từng tiết; không lấy giá hiện tại
  để nhân lại tổng giờ. Buổi vẫn trả khi học viên nghỉ tính theo business hiện có.
- Buổi planned không cộng lương. Buổi cancel chỉ được trả khi pay_teacher_when_absent
  theo business. Nguồn là session, không tự action_compute hoặc tạo kỳ lương/line.
- Chỉ lương nội bộ; không cộng agency_amount/agency_hours từ đối soát.
- paid trên session là đánh dấu chốt/khóa, KHÔNG là bằng chứng đã thanh toán tiền.
  Trang này có trạng thái kỳ lương Đã chốt/Đang mở/Chưa lập, không tự suy ra đã trả/nợ.

Các KPI và biểu đồ luôn tính toàn tháng đến cutoff; tìm giáo viên/bộ lọc trên bảng
chỉ lọc dòng hiển thị, không đổi tổng quan. Cảnh báo thiếu đơn giá khi paid_hours > 0
và teacher_rate <= 0; mở danh sách buổi tương ứng, không tự sửa giá.
Biểu đồ 6 tháng kết thúc ở tháng đang chọn, bấm cột để chuyển tháng. Biểu đồ tuần
chỉ cộng các ngày nằm trong tháng đang xem, cắt ở đầu/cuối tháng và hôm nay.

## Chi tiết và xuất Excel

Chi tiết giáo viên dùng edu.payroll.stats.detail / bucket (TransientModel), không tạo
edu.payroll.period hoặc edu.payroll.line kể cả khi chưa lập kỳ lương. Có các tiết dạy,
tổng ngày, tổng tuần và tổng tháng; Monetary VND, chỉ xem. Đóng modal tải lại dashboard.

Excel có hai sheet Theo giáo viên/Các tiết dạy, số tiền là số và định dạng VND,
ngày dd/mm/yyyy; tắt strings_to_formulas/urls. Binary nằm trên transient, theo quyền
người tạo và nhóm Quản lý; không ghi file lên kỳ lương hay dữ liệu thật.

## Source và kiểm tra

- models/payroll_dashboard.py: API mở rộng edu.payroll.period, hai transient chi tiết.
- static/src/payroll_dashboard/: OWL và biểu đồ CSS, dùng formatMonetary VND chuẩn.
- views/payroll_dashboard_views.xml, menus.xml, ACL: menu, form và phân quyền.
- tests/test_payroll_dashboard.py: giá theo tiết, vắng vẫn trả, test, cutoff, khóa,
  thiếu giá, chi tiết ngày/tuần, Excel, không ghi dữ liệu và chặn Giáo vụ.

Cần upgrade edu_gvnn đúng DB dev .105 bằng scripts/dev105/Dev-105.ps1, giữ gửi thật
và cron tắt. Receipt/backup: artifacts/payroll-dashboard-dev-20261115 và
C:\ProgramData\KimAcademySourceCopies\payroll-dashboard-dev-20261115 trên .105.
Kết quả nghiệm thu và phần chưa kiểm chứng ghi trong PROJECT_HANDOFF/receipt sau kiểm tra.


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
