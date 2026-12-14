# Xác nhận buổi học và chuyển số dư học phí

**18/11 — Production .128 đã có trang Tổng quan tài chính mới.** Menu Báo cáo mở trang action 310 với lọc năm/tháng, bốn chỉ số, biểu đồ tháng bấm được, bảng chi tiết và lối vào pivot. Kỳ lịch sử hiển thị Lãi sau lương. Quyền Quản lý giữ nguyên, Giáo vụ không đọc được API. Đối chiếu tháng 11/2026 thu 15.200.000đ và lãi/lỗ 10.519.583,33đ; 18 bảng nghiệp vụ nguyên vẹn. Dev có 10 test đạt và kiểm tra trình duyệt 1440/390px, bộ lọc, chi tiết/pivot; bundle dev qua Node. Nâng cấp riêng edu_gvnn và khởi động web, Zalo không restart, 23 cron phục hồi, HTTPS 200. Không tạo backup production theo yêu cầu. Biên nhận `artifacts/finance-dashboard-prod-20261118`.

**18/11 — Production .128 đã sửa cảnh báo chuỗi 3 tuần.** HV002 có lịch hủy tuần 104 và xác nhận vắng cả lịch tuần 105–106, được xếp Liên hệ ngay với đúng 3 tuần. Tổng tuần 106 có 2 ca Liên hệ ngay; số học phí vẫn 13 hết/7 gần hết, ghi chú, cảnh báo tuần cũ và 18 bảng nghiệp vụ giữ nguyên. 8 test dev đạt. Chỉ thay hai file Python và khởi động lại web sau checkpoint, giữ tiến trình Zalo, cờ worker và 23 cron phục hồi, HTTPS 200. Không tạo backup mới theo yêu cầu. Biên nhận `artifacts/week-alert-streak-prod-20261118`. Chưa kiểm tra trực quan trình duyệt.

**18/11 — Production đã sắp lại menu Tài chính và Báo cáo.** Tài chính gồm Thu học phí, Kỳ lương, Chi phí khác. Báo cáo gồm Cảnh báo học viên, Tổng quan tài chính, Theo dõi học phí (Thống kê / Tổng hợp tháng / Tổng hợp năm) và Lương giáo viên (Thống kê). Áp dụng năm bản ghi menu và `menus.xml`, giữ action và quyền. Đã kiểm tra menu bằng Quản lý/Giáo vụ, signal cache, HTTPS 200 và tiến trình web giữ nguyên. Không tạo backup mới theo yêu cầu. Biên nhận `artifacts/finance-menus-prod-20261118`; chưa kiểm tra bố cục trình duyệt.

**18/11 — Production .128 đã sửa Cảnh báo học viên tuần 106.** Danh sách mặc định tuần hiện tại và tự cập nhật khi mở. Phân biệt đã tham gia (kể cả buổi hệ số 0), vắng xác nhận, chờ xác nhận, chưa đến lịch, chưa xếp lịch và lịch đã hủy. Chuỗi vắng chỉ tính các tuần đã kết thúc có điểm danh vắng. Production có 10 đã tham gia, 1 vắng, 8 chờ, 36 chưa đến lịch, 26 chưa xếp lịch, 0 Liên hệ ngay; học phí vẫn 13 hết/7 gần hết. Ghi chú liên hệ, cảnh báo các tuần cũ và 18 bảng nghiệp vụ giữ nguyên. 7 test dev đạt, quyền Quản lý kiểm tra được, worker/23 cron đã phục hồi. Backup/log `C:\KimAcademy\backups\week-alert-fix-prod-20261118`; biên nhận `artifacts/week-alert-fix-prod-20261118`. Chưa kiểm tra bố cục trình duyệt.

**18/11 — Production .128 đã nhập 24 tháng tổng hợp tài chính đến 27/09/2026.** Báo cáo dùng Excel trước 28/09 và nghiệp vụ từ 28/09. Tháng 09 có 23.916.666,67đ tiền đã học, 8.887.500đ lương, 15.029.166,67đ lãi sau lương. Năm 2025 có 541.363.333,34đ tiền đã học, 246.060.000đ lương, 295.303.333,34đ lãi sau lương. Kỳ lịch sử thiếu chi phí khác để trống lãi/lỗ ghi nhận. 43 dòng nghi trùng và 17 dòng thiếu ngày nằm ngoài số đã nhập; 37 dòng thiếu đơn giá và 4 dòng thiếu GV chưa có lương. Bảo toàn phần lẻ của tổng nguồn trong database, vẫn hiển thị theo VND. 18 bảng nghiệp vụ và số tháng 10 trở đi giữ nguyên; chạy lại tạo 0 dòng, Quản lý xem được và Giáo vụ giữ quyền cũ. `edu_gvnn` giữ 17.0.1.19.1. Backup/log `C:\KimAcademy\backups\finance-history-prod-20261118`, biên nhận `artifacts/finance-history-prod-20261118`. Chưa kiểm tra bố cục trình duyệt.

**18/11 — Báo cáo tài chính đã lên production .128.** Pivot gộp số thu Excel với phiếu thu theo mốc chốt, tách hoàn học phí và hiển thị lãi/lỗ ghi nhận = tiền đã học − lương GV − chi phí khác. Nhãn báo cáo tài chính, học phí và XLSX xuất mới dùng thuật ngữ nghiệp vụ. Quản lý xem được, Giáo vụ giữ quyền cũ. Tháng 10/2026 thu 31.000.000đ, lãi 19.312.250đ; tháng 11 thu 15.200.000đ, lãi 10.519.583,33đ tại mốc deploy. Báo cáo năm 2025 có thu 657.480.000đ và không có kỳ ghi nhận lãi/lỗ. 681 dòng thu lịch sử và 18 bảng nghiệp vụ giữ nguyên, 23 cron và cờ worker đã khôi phục. Nâng cấp riêng `edu_gvnn`, giữ 17.0.1.19.1. Backup/log tại `C:\KimAcademy\backups\finance-report-prod-20261118`, biên nhận ở `artifacts/finance-report-prod-20261118`. Chưa kiểm tra bố cục trình duyệt.

**18/11 — Production đã gộp thu Excel vào Tổng hợp tháng và Tổng hợp năm.** Ẩn menu Lịch sử thu theo tháng, giữ chi tiết khi bấm số thu và tab hồ sơ. Tháng 11 dùng lịch sử đến 08/11 và cộng phiếu hợp lệ sau mốc. Đối chiếu production năm 2025 là 657.480.000đ và tháng 11/2026 là 15.200.000đ tại lúc triển khai. Quản lý và Giáo vụ mở báo cáo và chi tiết được. 681 dòng lịch sử và 18 bảng giữ nguyên, HTTPS 200, worker và 23 cron đã khôi phục. Nâng cấp 5 file `edu_gvnn`, giữ 17.0.1.19.1. Bản sao lưu và log tại `C:\KimAcademy\backups\tuition-tracker-merge-prod-20261118`, biên nhận tại `artifacts/tuition-tracker-merge-prod-20261118`. Chưa kiểm tra bố cục trên trình duyệt.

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


Chức năng đã deploy production .128 ngày 16/11/2026; chưa commit/push.
**Dữ liệu đối chiếu Excel, số dư đầu kỳ và phiếu thu thử bên dưới vẫn chỉ ở dev**,
chưa nhập lên production. Receipt dashboard-release-20261116 trong PROJECT_HANDOFF.md.

Buổi mới, duplicate và sao chép lịch mặc định `planned` (Chưa dạy). Chỉ `done`
(Đã dạy), buổi thường và học viên có mặt mới phát sinh học phí theo student_hours
× 200.000đ. Chọn nhiều dòng rồi Xác nhận đã dạy; buổi Nghỉ giữ nguyên, xác nhận
lặp không trừ trùng. Bỏ xác nhận hoặc sửa điểm danh/hệ số cập nhật số dư tự động.
Khóa tuần/kỳ lương vẫn chặn sửa; xác nhận lô có buổi chờ bị khóa phải dừng cả lô.
Chưa dạy chưa phát sinh lương kể cả lựa chọn trả GV khi vắng. Sau xác nhận giữ các
quy tắc giá GV/điểm danh/trả khi vắng hiện hành.

Không tự chuyển trạng thái của dữ liệu lịch sử. Import lịch sử vẫn cung cấp done/
cancel rõ ràng. Khôi phục buổi nghỉ đưa về Chưa dạy; cần xác nhận mới tính tiền.
Widget trạng thái đổi thành lựa chọn 3 trạng thái. Tổng quan tuần/export phân biệt
Chưa dạy. Hồ sơ học viên có Học phí dự kiến và Số dư dự kiến; cảnh báo dựa trên
số dư thực tế. Các buổi trước opening_date đã nằm trong số dư đầu kỳ, không trừ lại.

## Dữ liệu thử đã nhập

Nguồn: import_data/TỔNG HỢP_GVNN.xlsx, sheet 4. THU HỌC PHÍ GVNN. Người dùng xác
nhận Excel trừ đến hết 08/11/2026 (tuần 104), không phải 22/11. Số dư đầu 01/11
= AG − AC + học phí thực tế trên hệ thống từ 01–08/11, gồm ngày 01/11 tuần 103.
Không lấy tuần 105. Mã HV Excel khác mã hệ thống: khớp tên Việt–Anh duy nhất,
giữ mã hệ thống; không nhập theo ID/mã Excel một cách mù quáng.

- Nhập 74 học viên khớp tên (72 còn học), tổng đầu kỳ **59.443.333,35đ** sau làm tròn
  từng số dư đến 2 số thập phân. Chênh 0,02đ với làm tròn tổng cuối từ nguồn Excel.
- 8 phiếu thu gộp tháng 11, tổng 12.000.000đ, method other; **01/11 là ngày quy ước
  chuyển dữ liệu, chưa có ngày thu thực tế**. Note trên từng phiếu nêu rõ; không dùng
  ngày này làm bằng chứng ngày thu tiền. Cần đối chiếu ngày thu nếu sử dụng báo cáo ngày.
- Giữ tổng đã thu/đã học trước 01/11 trong trường đối chiếu, không cộng trừ lần nữa.
- 114 học viên chưa có hồ sơ production chưa nhập, gồm 7 bạn Excel đang học:
  PHÚC LÂM–WIN, ĐỨC THUẬN–SIMON, PHI LONG–JIMMY, KỲ ANH–DAVID, TÚ QUỲNH–ANILA,
  ĐỨC THẮNG–DANNY, ANH THƯ–JESSICA. Không mặc định phí tháng 11 bằng 0 cho nhóm này.
- Dev cũ hơn production: kiểm tra 65 buổi 01–08/11 và cập nhật trạng thái/hệ số học
  viên/điểm danh của 21 buổi theo snapshot production, qua ORM, không bỏ khóa.
  Giữ giờ học dev đã chỉnh. Sau đồng bộ, số dư tại hết 08/11 của đủ 74 bạn khớp Excel
  trong sai số làm tròn < 0,01đ. Không dùng Excel hiện tại để so trực tiếp số dư sau 08/11.
- Dev vẫn chỉ có lịch đến 09/11 (71 buổi tháng 11), chưa clone phần 10–15/11. Số dư
  hiện tại trên dev phản ánh dữ liệu dev, không đại diện toàn bộ production hiện tại.

Import có key `excel-tonghop-opening-20261101-dev-v1` trên học viên và từng phiếu,
chặn chạy trùng, lưu trước/sau. Không thay DB production hay bật API/cron thật.

## Kiểm tra và receipt

65 test xác nhận, hệ số, giá GV, baseline, copy ngày/tuần đạt. Full hash các bảng cũ
giữ nguyên sau upgrade trước import. Sau cập nhật 21 buổi, kỳ lương/đơn giá/khóa
tuần/video/AI ledger vẫn nguyên. View/assets build đạt; desktop/mobile chưa nghiệm
thu trực quan vì Computer Use dừng do không xác định URL Chrome.

Receipt/backup nguồn dev: C:\ProgramData\KimAcademySourceCopies\tuition-confirmation-dev-20261115.
Có before.zip, before-tuition-import.dump, import.out.log và import-receipt.json;
volume Odoo có tuition-confirmation-dev-20261115-import.json và -lesson-sync.json.
Backup upgrade riêng trong artifacts/dev105-backups trên .105. PC có artifacts/
tuition-confirmation-dev-20261115 và tuition-sheet-20261115. Không đưa vào Git.

## Cảnh báo hết học phí — điều chỉnh tiếp theo

Người dùng chốt lại **balance <= 0** là hết học phí, bỏ trường cấu hình ngưỡng
hết. Balance = 0 luôn là hết, kể cả khi tắt ngưỡng gần hết. Giữ ngưỡng
gần hết có thể cấu hình. Học viên ngưng học không cảnh báo như trước. Param cũ nếu
còn trong DB không tham gia tính. Phải recompute fee_warning cho học viên hiện có
sau upgrade, không chỉnh tiền. Đã upgrade/recompute 74 học viên trên dev; 3 test
biên âm/0/ngưỡng gần hết, param cũ không ảnh hưởng và ngưng học đạt. Full hash tiền,
số dư/import, lịch/điểm danh/lương và ledger AI/video giữ nguyên. Settings view hợp
lệ, field ngưỡng hết đã bỏ. Receipt: fee-warning-dev-20261115. Production chưa đổi.
Lần sửa mốc bằng 0 dùng receipt fee-zero-dev-20261115; không đổi số dư tiền.

Ô Ngưỡng gần hết dùng `fields.Monetary` và `base.VND` trên dev. Tiền học phí cố định
VND; không đổi tiền tệ công ty. Receipt định dạng ban đầu: fee-currency-dev-20261115.

## Chuẩn Monetary — chỉ dev, 15/11/2026

Theo yêu cầu người dùng, tất cả trường tiền GVNN dùng `fields.Monetary`, không dùng
Float rồi gắn đơn vị vào nhãn. Đã chuyển 42 trường gồm học phí, số dư, thu/hoàn, chi
phí khác, giá/lương GV, báo cáo tài chính, tiền gợi ý AI và hai cấu hình tiền. Hệ số,
giờ, số buổi vẫn là Float. Giữ nguyên quyền Quản lý/Giáo vụ.

Mixin `edu.currency.mixin` cung cấp currency_id VND; form/tree có currency dependency,
widget số tiền dưới hệ số dùng formatMonetary. Đã bật VND vì trước đó inactive, cần
cho metadata tiền tệ của web; không đổi tiền tệ công ty, rounding hay tỷ giá. Giá trị
Monetary mới tuân theo làm tròn VND. Các số tiền lịch sử có phần lẻ được giữ nguyên
trong DB; hiển thị theo định dạng tiền tệ. Không tự tính lại/chốt lương hoặc sửa số dư.

Odoo 17 không hỗ trợ config_parameter trực tiếp trên Monetary: hai field cấu hình
dùng get_values/set_values để đọc/ghi đúng các key cũ, đã kiểm tra lưu/đọc lại.
SQL view edu_report_finance phụ thuộc các cột tiền: mixin chỉ drop view khi còn cột
double precision cần chuyển numeric; model init tạo lại view. Khi deploy phải dùng
backup/checkpoint và script đối chiếu tiền/ledger trước-sau, không chỉ copy/restart.

Receipt dev: C:\ProgramData\KimAcademySourceCopies\monetary-dev-20261115. Snapshot
source before.zip, checkpoint /var/lib/odoo/monetary-dev-20261115-checkpoint.json;
backup DB qua helper trong artifacts/dev105-backups. 50 test tiền/hệ số/lương/cấu
hình/xác nhận và 13 test AI/phân quyền đều đạt. View/assets build đạt; 28 source
checksum được đối chiếu. Dữ liệu tiền/ledger gốc không đổi, không cần khôi phục số lẻ.
Hai addon phải upgrade: edu_gvnn và edu_session_review, phiên bản giữ nguyên.
Chưa deploy production/commit/push. UI trực quan desktop/mobile chưa nghiệm thu.

## Theo dõi học phí — chỉ dev, 15/11/2026

Thiết kế theo năm bên dưới là bản đầu; giao diện mặc định đã chuyển sang tháng ở mục tiếp theo.

Menu **GVNN → Tài chính → Theo dõi học phí**, dành cho Giáo vụ/Quản lý. Chọn năm,
đến hết tháng, trạng thái, cảnh báo hoặc một/nhiều học viên, rồi Xem báo cáo.
Bảng là báo cáo tạm của người mở, không phải sổ tiền nhập lại; đọc phiếu thu và
charge_amount của các lượt có mặt/buổi thường/Đã dạy, tôn trọng opening_date.

- Một dòng/học viên: mã/tên, Thu học phí, ngày/số dư đầu kỳ, thu T1–T12, tổng thu,
  hoàn tiền, tiền đã học, số dư cuối kỳ, cảnh báo và ghi chú. Tất cả tiền là Monetary VND.
- Tháng là **tiền thu**, hoàn tiền tách riêng; số dư = đầu kỳ + thu − hoàn − đã học.
  Mốc đầu kỳ là max(01/01 của năm xem, ngày dữ liệu bắt đầu), không giả định số dư
  chuyển tháng 11 là số dư tháng 1. Kỳ sau lấy các phát sinh trước năm vào số dư đầu.
- Ô trống là ngoài kỳ hoặc chưa có dữ liệu; 0 là có dữ liệu nhưng không thu.
  Chưa có opening_date nhưng có số dư đầu khác 0 thì yêu cầu bổ sung ngày đầu kỳ.
  Thu gộp Excel có ghi chú ngày quy ước; không tự tạo phiếu thu hoặc sửa số dư.
- Bấm tiền tháng mở danh sách phiếu thu đúng học viên/tháng; Thu học phí mở form
  chọn sẵn học viên, ngày thu theo mặc định thực tế của phiếu, không gán về tháng
  đang xem. Đóng popup sẽ làm mới báo cáo, giữ bộ lọc. Sửa bộ lọc phải Xem lại trước
  khi mở chi tiết/xuất để tránh dùng số liệu của kỳ cũ.
- Có xuất XLSX: số tiền typed numeric/VND, trống giữ trống, freeze dòng đầu/mã/tên,
  tổng có công thức và cached value; số lẻ lịch sử làm tròn hiển thị VND, chênh làm
  tròn có cột riêng (mặc định ẩn trên UI), không sửa sổ tiền thật.

12 test nghiệp vụ đạt: thu nhiều lần/hoàn/xác nhận/vắng, cutoff, chuyển năm, thiếu
dữ liệu, cảnh báo, điều hướng, xuất, số lẻ, không ghi dữ liệu nguồn và quyền thao tác.
Thử dữ liệu dev: 72 học viên đang học đều có dữ liệu, thu tháng 11 là 12 triệu;
view/assets và xuất XLSX đạt. Hash toàn bộ bảng tiền, lịch, lương, AI/video giữ nguyên.
Kiểm tra trực quan desktop/390px chưa hoàn tất: browser connector lỗi khi tạo/chọn
tab (timeoutMs undefined), không coi build/test backend là QA trực quan.

Receipt: C:\ProgramData\KimAcademySourceCopies\tuition-tracker-dev-20261115,
before.zip, logs upgrade/tests/after, checkpoint /var/lib/odoo/tuition-tracker-dev-20261115-checkpoint.json.
DB backup bằng helper artifacts/dev105-backups trước upgrade; chỉ upgrade edu_gvnn.
Phiên bản giữ nguyên; không deploy production/commit/push. Dev giữ neutralized/API/cron tắt.

## Giao diện tháng gọn — thay thế màn hình mặc định

Người dùng duyệt 15/11: mặc định tháng hiện tại, 7 cột Học viên / Dư đầu kỳ / Đã đóng /
Đã học / Còn lại / Cảnh báo / Thao tác. Chọn tháng, năm, học viên, trạng thái và cảnh
báo ở thanh gọn; chỉ 3 tổng Đã thu–Đã học–Còn lại. Nút Cập nhật áp dụng bộ lọc.

`display_mode=month`: đầu kỳ = dư chuyển dữ liệu + phát sinh trước **ngày đầu tháng**;
thu/hoàn/đã học chỉ lấy trong tháng. Không dùng tổng từ tháng 1 cho màn hình tháng.
`Tổng hợp năm` mở báo cáo riêng mode year, 12 tháng, giữ học viên/bộ lọc; nút Theo
dõi tháng trở lại báo cáo tháng. Hai báo cáo dùng record riêng, không ghi đè kỳ cũ.

Chi tiết trên từng dòng mở modal có số dư đầu/cuối, thu, hoàn, tiền đã học, chênh
làm tròn và hai tab: phiếu Thu/Hoàn, các lượt có mặt/buổi Đã dạy đã tính tiền trong
đúng kỳ. `payment_ids`/`attendance_ids` chỉ là liên kết đọc, không sao chép sổ thật.
Đóng modal sẽ tính lại bảng và tải bản ghi qua Record.load(), giữ tháng/năm đang xem.
Xuất Excel theo đúng chế độ tháng/năm; tháng không xuất lưới 12 tháng.

16 test đạt (12 cũ + 4 tình huống tháng/năm/chi tiết/xuất), view/SCSS/JS build đạt.
Default dev: tháng 11/2026, 72 học viên, thu 12 triệu; hash tiền/lịch/lương/AI/video
không đổi. Kiểm tra trực quan desktop/390px vẫn bị chặn bởi lỗi browser connector
khi mở tab, chưa coi là QA hiển thị đạt. Source đối chiếu D: và dev .105 đã cập nhật.
Receipt C:\ProgramData\KimAcademySourceCopies\tuition-monthly-dev-20261115; before.zip,
checkpoint /var/lib/odoo/tuition-monthly-dev-20261115-checkpoint.json, tests/after logs.
Backup DB trong artifacts/dev105-backups bằng helper trước upgrade edu_gvnn.
Production chưa đổi, phiên bản giữ nguyên, chưa commit/push.
## Dashboard học phí hiện tại — dev 15/11/2026

Menu Tài chính → Theo dõi học phí mở dashboard OWL, không còn mặc định mở bảng tháng.
Ngày chốt là hôm nay theo múi giờ người dùng, tự tải lại mỗi phút khi trang đang hiện;
không chạy cron, không gửi API. Dừng tải nền khi modal Thu tiền/Chi tiết đang mở.

- Tổng học phí còn lại chỉ cộng các số dư dương; không bù trừ số tiền còn thiếu.
- Cảnh báo hết học phí khi số dư <= 0; gần hết khi 0 < số dư < ngưỡng tiền cấu hình.
- Mặc định chỉ học viên đang học; học viên ngưng học không có cảnh báo thu tiền.
- Thu, hoàn và tiền đã học trong tháng chỉ lấy từ đầu tháng đến hôm nay. Ngày tương
  lai bị loại, kể cả buổi đã đánh dấu Đã dạy. Tiền đã học chỉ tính học viên có mặt,
  buổi lesson và trạng thái done. Số dư đầu kỳ mang các phát sinh trước tháng vào.
- Không đủ mốc số dư đầu kỳ hiển thị “Chưa đủ dữ liệu”, không giả làm số dư 0.
- Danh sách mặc định Cần thu tiền; tìm tên/mã bỏ dấu, lọc trạng thái, phân trang 20.
- Thu tiền dùng form phiếu thu hiện có; đóng modal tải lại số liệu. Chi tiết mở bảng
  thu/hoàn/buổi đã học đến hôm nay. Bảng tháng/năm vẫn là báo cáo kỳ lịch riêng.
- Hiển thị ngày buổi đã xác nhận gần nhất để tránh hiểu nhầm đã nhập đủ dữ liệu.
  Bản dev hiện chỉ có lịch đến 09/11; phiếu thu gộp Excel ngày 01/11 là ngày quy ước.

Source: edu_gvnn/static/src/tuition_dashboard/; API nằm ở wizard/edu_tuition_tracker.py.
Field as_of_date chỉ dùng để giới hạn các dòng chi tiết của dashboard, không đổi
công thức sổ học phí hay ghi lên student/session/payment. Cần upgrade edu_gvnn và
build lại assets. Menu dùng action_edu_tuition_dashboard; action_edu_tuition_tracker
cũ vẫn giữ cho liên kết báo cáo tháng.

Receipt/backup: artifacts/tuition-dashboard-dev-20261115 và
C:\ProgramData\KimAcademySourceCopies\tuition-dashboard-dev-20261115 trên .105.
Chỉ áp dụng dev; chưa deploy production, chưa commit/push. Kết quả nghiệm thu được
bổ sung sau khi chạy kiểm tra xong.

Nghiệm thu dashboard: 23 test đạt (7 mới, 16 hồi quy); Python/XML/Node check đạt,
assets backend/web build không có css_error_message; full hash 11 bảng nghiệp vụ,
finance và AI/video giữ nguyên. Dev vẫn neutralized, cron/API gửi thật tắt.
Số liệu ngày 15/11: 72 đang học; 5 hết, 12 gần hết, 55 còn học phí; số dư dương
65.373.335, tiền thiếu 2.430.000, thu tháng 12.000.000, đã học 8.680.000 VND.
Ngày buổi xác nhận gần nhất 09/11. Action 306, menu 261.
Desktop/mobile 390px chưa kiểm chứng trực quan: browser connector lỗi mở tab;
không dùng dữ liệu production để nghiệm thu số liệu dev.

**Dev .105 — menu học phí (15/11):** Tài chính → Theo dõi học phí là menu cha,
gồm Thống kê (dashboard hôm nay), Tổng hợp tháng và Tổng hợp năm (12 tháng).
Menu cha không còn action riêng; giữ XMLID/liên kết báo cáo tháng cũ.
Receipt tuition-menu-dev-20261115. Chưa deploy production/commit/push.

**Dev .105 — sửa nút Thu tiền (15/11):** action_new_payment trả explicit views
form phiếu thu và VND mặc định. Dashboard gọi action bằng record học viên đã lưu,
không gọi record quan hệ trên report.new() vì self.id có thể là NewId origin và
không hợp lệ cho JSON RPC. Regression kiểm tra JSON serialization/ID int, form đúng
học viên/VND, và không tạo phiếu thu thật. Receipt tuition-payment-fix-dev-20261115.
Chưa deploy production/commit/push.
Kiểm chứng: 24 test đạt, mở form/JSON đúng; full hash 11 bảng nghiệp vụ và ledger
giữ nguyên, assets hợp lệ, dev neutralized. Chưa QA trực tiếp qua trình duyệt.



Dev .105 (15/11): icon Theo dõi học phí = fa-folder-open-o; Thống kê = fa-area-chart; Tổng hợp tháng = fa-calendar; Tổng hợp năm = fa-archive. Receipt tuition-icons-dev-20261115. Chưa deploy production.
