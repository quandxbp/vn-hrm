# Đơn giá giáo viên từ 01/01/2026

Đơn giá dưới đây dành cho **số nhập 1,0**. Bảng đã cập nhật mức của Stephan theo xác nhận ngày 25/11/2026.
Lương buổi = **giờ tính cho giáo viên × đơn giá theo số học viên có mặt**.
0,5 là nửa đơn giá; không nhân đôi mức giá trong bảng.

| Giáo viên | Giá 1:1 / 1,0 | Giá 1:2 / 1,0 | Speaking Test / 1,0 |
| --- | ---: | ---: | ---: |
| SMITH | 115.000đ | 135.000đ | 135.000đ |
| STEPHAN | 240.000đ | 240.000đ | 240.000đ |
| WIKUS | 240.000đ | 240.000đ | 240.000đ |
| HASIN | 210.000đ | 220.000đ | 220.000đ |
| BENARD | 100.000đ | 100.000đ | 100.000đ |
| HOPE | 100.000đ | 100.000đ | 100.000đ |
| ZAHRA | 100.000đ | 100.000đ | 100.000đ |

- Hai học viên có mặt dùng giá 1:2; chỉ một người có mặt dùng giá 1:1, kể cả lớp
  đăng ký ban đầu có hai người. Buổi nghỉ hoặc buổi thường không ai học: tiền 0.
- **Ngoại lệ từ 18.10, đã deploy:** bật `Vẫn trả lương GV` trên riêng buổi
  để trả theo giờ GV nhập dù vắng hết hoặc Nghỉ. Lúc đó giá theo roster: 1 học viên
  trong lịch → 1:1, 2 học viên → 1:2. Nếu vẫn có người học, giá vẫn theo số có mặt.
  Giữ học viên trong danh sách và đánh vắng; không được xóa hết roster. Học phí
  vắng/Nghỉ vẫn 0. Mặc định tắt, không copy theo ngày/tuần, không sửa được sau chốt.
- **Speaking Test dùng đơn giá riêng × giờ GV nhập**. Yêu cầu mới nhất thay giá 1:1
  đã xác nhận trước đó: giá test ban đầu bằng giá 1:2, sau đó chỉnh độc lập. Đổi giá
  1:2 về sau không tự đổi giá Speaking Test.
- Giờ GV nhập giữ nguyên dữ liệu cũ, không tính lại theo phút/video/giờ bắt đầu-kết thúc.
- Học phí vẫn `student_hours × 200000` cho mỗi bạn có mặt; không dùng đơn giá GV.
- `paid_hours` bằng 0 khi chưa dạy. Với buổi đã xử lý, áp dụng điều kiện có mặt, Speaking Test và ngoại lệ trả khi vắng ở trên. `teacher_amount = paid_hours × teacher_rate`. Xem [điều kiện tính lương](../custom-addons/edu_gvnn/models/edu_session.py#L284).
- Đơn giá nằm ở hồ sơ giáo viên → **Đơn giá giảng dạy**, có ngày hiệu lực, giá 1:1 và 1:2.
  `rate` là giá 1:1, `rate_pair` là giá 1:2, `rate_testing` là Speaking Test; người quản lý được cấu hình. Giáo vụ chỉ
  thấy số giờ, không thấy đơn giá/số tiền trên session. Không tự gán 200.000đ cho GV
  chưa có bảng giá từ 2026: hiện cảnh báo, không cho chốt khi còn buổi thiếu giá.
- Khi thêm/xóa/đổi điểm danh hoặc sửa GV/ngày/loại buổi, đơn giá buổi mở cập nhật lại.
  Sửa lịch sử giá cũng cập nhật các buổi chưa chốt có liên quan. Sau khi sửa lịch,
  bấm **Tính lương** để cập nhật các dòng tổng kỳ lương (popup đọc buổi học hiện tại).
- Kỳ đã chốt giữ nguyên snapshot `teacher_rate/teacher_amount`; không mở khóa để
  áp giá mới. Chỉ Admin mở khóa theo quy trình cũ, khi đó tính lại theo giá hiện hành.

## Hiệu chỉnh Stephan trên production — 25/11/2026

Áp dụng giá 1:1, 1:2 và Speaking Test là 240.000đ từ 01/01/2026. Đã sửa 16 buổi
hiện có và dòng Stephan trong kỳ lương tháng 10/2026. Khi cập nhật đơn giá
Speaking Test, production chưa có buổi Speaking Test nào của Stephan thuộc kỳ áp dụng.
Tháng 10 có 10 buổi, tổng hệ số 5,0, số tiền giảm từ 1.250.000đ xuống 1.200.000đ.
Kỳ lương vẫn đã chốt. Sáu buổi tháng 11 hiện có tổng tiền 240.000đ.
Sao lưu trước khi chỉnh tại `C:\KimAcademy\backups\stephan-rate-correction-20261125`.

## Triển khai và migration

**Local và production hiện 17.0.1.18.10**; bảng giá riêng đã deploy từ 18.9 theo yêu cầu ngày 09/11/2026.
Quy tắc này thay cách tính lương GV cố định 200.000đ của bản 18.1.
Production có 322 buổi; sau nâng cấp tháng 10 là **11.862.750đ**, vẫn mở/chưa chốt.
Backup trên server: `C:\KimAcademy\backups\teacher-pricing-20261109`; đủ DB/filestore/
phiên Zalo/source và receipt worker. Đã đối chiếu từng buổi với kỳ vọng tính độc lập
từ snapshot production trước upgrade, giữ học phí/giờ/điểm danh/khóa và số nhập Agency.
Đối chiếu 103 file source, 99 test trước deploy đạt; worker/23 cron phục hồi theo receipt.
Source vẫn working tree chưa commit/push, không pull ghi đè thay đổi server.

Release 18.10 bổ sung ngoại lệ trả lương khi vắng/Nghỉ, mặc định tắt; không tự bật
cho buổi cũ. Production 322 buổi giữ nguyên toàn bộ tiền sau nâng cấp; đã chạy lại
104 test đạt. Backup `C:\KimAcademy\backups\absent-pay-20261109` có DB/filestore/Zalo/source.
Khi chọn ngoại lệ cần nhập đúng giờ GV cần trả, giữ roster/đánh vắng; sau đó Tính lương
lại kỳ mở để cập nhật dòng tổng. Kỳ đã chốt vẫn không sửa được.

- Pre-migration 18.8 thêm `rate_pair`, giữ giá cũ cho cả hai quy mô đối với dòng cũ.
- Pre-migration 18.9 thêm `rate_testing`, điền bằng `rate_pair` cho dòng chưa có giá test;
  post-migration cập nhật lại riêng các buổi testing đang mở rồi tính lại kỳ mở.
  Đã kiểm tra chuỗi upgrade 18.7 → 18.9 trên DB thử neutralized. Post-migration 18.8
  được cập nhật để seed đủ ba giá, tránh NULL khi nâng thẳng production qua hai bản.
- Post-migration thêm giá 01/01/2026 cho đúng 6 tên đã xác nhận, không tạo GV mới.
  Nếu cùng ngày đã có giá khác thì dừng để đối chiếu, không ghi đè. Các dòng hiệu lực
  về sau vẫn ưu tiên theo ngày; kiểm tra lịch sử thật trước triển khai nếu có thêm dòng.
- Seed định nghĩa giá bằng SQL có kiểm soát để vẫn khai báo được ngày hiệu lực cũ
  khi tháng đó đã chốt; các guard ORM cho chỉnh giá bình thường không bị bỏ.
  Chỉ tính lại buổi chưa paid và không thuộc kỳ locked; chỉ tính lại kỳ đang mở.
- Backup local: `artifacts/teacher-pricing-20261109/`: `database-before.dump`,
  `filestore-before.tgz`, `before.json`; có ACL, Git bỏ qua. Không commit dữ liệu này.
  Backup tiếp theo trước thêm giá Speaking Test: `artifacts/speaking-test-pricing-20261109/`.
- Toàn bộ **99 test: 0 failed, 0 errors**; gồm điểm danh 1↔2↔0, testing, ngày hiệu lực,
  sửa giá, thiếu giá/chốt lương, mở khóa, migration chạy lặp và bảo toàn kỳ chốt.
- Local sau nâng cấp vẫn **320 buổi**; giờ/điểm danh/tiền học viên khớp snapshot trước.
  Tháng 10 vẫn mở, tổng mới **11.862.750đ**, tăng 35.000đ so với bản testing dùng giá 1:1:

| Giáo viên | Lương tháng 10 trên dữ liệu local |
| --- | ---: |
| BENARD | 1.300.000đ |
| HASIN | 1.735.000đ |
| HOPE | 1.250.000đ |
| SMITH | 3.102.750đ |
| STEPHAN | 1.125.000đ |
| ZAHRA | 3.350.000đ |

Phải đối chiếu theo dữ liệu production mới nhất khi deploy, không dùng tổng local
làm mục tiêu cố định nếu người dùng đã sửa lịch/điểm danh. Không dùng nguyên script
verify các release trước để đòi lương buổi mở hoặc tổng tháng vẫn 19.270.000đ.
Vẫn phải giữ nguyên học phí, giờ nhập, điểm danh, khóa và tiền kỳ đã chốt.
Local neutralized, cron 0 và Zalo/Google/AI tắt; chưa kiểm tra trực quan được do
công cụ Chrome lỗi timeoutMs. Đã kiểm tra view hợp nhất theo quyền và bundle không lỗi.
