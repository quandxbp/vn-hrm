# Import lịch Oct.xlsx — 08/11/2026

Đã import lên production .128, DB `kimacademy`. Không sửa file gốc; không đổi code
trong lần nhập này. Kỳ lương tháng 10 vẫn **open**, không tự chốt.

## Phạm vi và quy tắc người dùng xác nhận

- File `import_data/Oct.xlsx`, Sheet1 không tiêu đề, 210 dòng, tuần 99–102.
  SHA256 `BFA04AF0679CE04ECD42D468645FF55096BE13EAC2110E17E2564E157D4EDEDC`.
- Nhập cả 12 dòng 28–30/09 và dữ liệu 01–25/10/2026. Chuẩn hóa 83 ô Excel đảo
  tháng/ngày bằng cách đối chiếu cột tháng, thứ và tuần; không đoán theo locale.
- Student 1/2 có thể chỉ ghi người có mặt: nếu tên bị xóa khỏi Student nhưng xuất
  hiện trong ghi chú vắng hoặc ghi chú chỉ có tên, khôi phục vào roster và đánh vắng.
  Tên tiếng Anh trùng phải đối chiếu tên Việt/lớp/cặp lịch, hỏi khi chưa rõ.
- Trống cả hệ số HV/GV nghĩa là buổi nghỉ: state cancel, hệ số và tiền bằng 0.
  Giữ nguyên mọi hệ số lẻ đã nhập; không quy đổi lại theo phút.
- Hai dòng 163/164 trùng 19/10 21:30–22:00: người dùng xác nhận nghỉ, chỉ tạo một
  buổi cancel (không giữ dòng 163 như một buổi được trả tiền).
- Ba dòng có ghi chú tên học viên khác (26/79/186): roster gồm cả hai học viên,
  người ghi trong ghi chú là vắng; không hiểu là học thay.
- Dòng 90/196: Kevin vắng thuộc BIG 1; dòng 174: người dùng xác nhận THẢO LINH - LILY;
  dòng 206: Tom vắng khớp cặp lịch hiện có. Tổng cộng khôi phục 15 lượt vắng.
- Ba speaking test là buổi testing theo lớp, không tạo học viên giả và không thu HV.
- Chỉ lưu YouTube, không import Drive. 158 link chính vào `youtube_url`; hai link
  phần 2 ở dòng 29/132 lưu cả ghi chú và `recording_url` Excel cũ (để export giữ được).
  Chưa tạo `recording.part` cho hai link này vì model hiện bắt buộc Drive; không
  dùng Drive giả hoặc nới validation trong đợt nhập lịch/lương này.

## Kết quả đã kiểm tra sau commit

- Tạo **209 buổi duy nhất**: 12 cuối tháng 9, 197 tháng 10; 48 cancel, 3 testing.
- Tạo tuần 99–102 và lớp BIG 15/BIG 16; không tạo học viên/giáo viên mới.
- 310 dòng điểm danh, gồm 15 lượt vắng trong buổi đã dạy. 160 link YouTube được giữ.
- Giữ nguyên 105 buổi cũ và tài chính/điểm danh của chúng. Tổng hệ thống 314 buổi.
- Tháng 10 hiện **237 buổi**, tổng lương **19.270.000đ**, mọi dòng lương không có cảnh báo.
  HASIN 1.600.000đ; HOPE 2.500.000đ; SMITH 4.970.000đ; STEPHAN 900.000đ;
  BENARD 2.600.000đ; ZAHRA 6.700.000đ. Kỳ vẫn mở, không có buổi bị chốt.
- 12 buổi cuối tháng 9 có tiền công 1.000.000đ; đây không phải lương đầy đủ tháng 9.
- Dry run rollback trước khi ghi thật; sau commit kiểm tra lại từng dòng từ process
  khác. Không tạo video job/AI report/tin Zalo; cờ xử lý nền giữ đúng trạng thái trước.
  HTTP login trả 200. Không restart dịch vụ.

## Receipt, backup và chạy lại

- Receipt chống lặp: `ir.config_parameter` key **edu_gvnn.import_oct_20261108**,
  có source hash, mapping dòng nguồn → session/import key và kết quả đối chiếu.
- Import key `oct2026-v1-<sha256>`; không chạy lại mù quáng theo STT hoặc bấm wizard
  lịch sử cho file này. Wizard hiện yêu cầu sheet 2.ĐIỂM DANH, bỏ hai dòng đầu và
  không hiểu đầy đủ quy ước ghi chú của file không tiêu đề này.
- Backup DB trước import, checksum/pg_restore list, plan, quyết định và log import/
  verify đều ở **C:\KimAcademy\backups\oct-import-20261108**, chỉ lưu trên server.
  DB dump 3.946.211 byte. Không copy backup xuống local hoặc Git.
- Công cụ và audit local: `artifacts/oct-audit-20261108/` (ignored); server staging:
  `C:\KimAcademy\incoming\oct-import-20261108`. Các script có guard receipt.
- Không reset receipt/sequence, không restore đè DB production nếu chưa đối chiếu
  dữ liệu mới sau import. Nếu cần sửa buổi, dùng đúng ID trong receipt và giữ lịch sử.
