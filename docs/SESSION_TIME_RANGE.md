# Khoảng giờ buổi học — 08/11/2026

## Định dạng ngày

Giao diện và lịch giáo viên hiển thị **dd/mm/yyyy** theo giờ Việt Nam. Giữ định dạng ISO trong DB/API. Khi bật ngôn ngữ mới, kiểm tra `res.lang.date_format` là `%d/%m/%Y` và tải lại trang để nhận locale. Tra biên nhận `date-format-20261108` trong [nhật ký](PROJECT_HISTORY.md).

## Sửa sai trường giờ kết thúc — 11/11/2026

Hook `useInputField` thực tế trên production Odoo 17 bỏ qua `fieldName` và luôn
ghi `component.props.name`. Hai hook trong widget gắn vào `time_start` vì vậy đều
ghi giờ bắt đầu, làm ô kết thúc nhảy lại. Đã tái hiện lỗi bằng đúng hook lấy từ
container production; đổi mỗi đầu giờ thành một component con có `props.name`
riêng. Vẫn dùng hook chuẩn để giữ dirty state, validation và lưu khi chưa blur.

Kiểm tra parser và lifecycle đạt, gồm `08:00 → 08:30`, AM/PM, dữ liệu gõ dở,
giữ ô còn đang sửa, lưu cả hai ô và giờ không hợp lệ. Không đổi model/version
`17.0.1.19.1`, không sửa giờ hoặc tiền của dữ liệu cũ. Production chỉ nhận hai
file JS/XML widget; bản sửa tương đương và nhãn Từ/Đến đang có trên .105 được
giữ nguyên, không ghi đè source workspace chính từ D:.

Release: `C:\KimAcademy\incoming\time-range-fix-20261111`;
backup: `C:\KimAcademy\backups\time-range-fix-20261111-r2`.
Lần đầu lỗi BOM trước khi pause chạy, không thay đổi cờ/dữ liệu; log giữ tại
`backups\time-range-fix-20261111`. Bản chạy lại dùng script Python không BOM.
Chưa kiểm tra thao tác trên trình duyệt; test hook không thay thế kiểm tra UI.

## Bản sửa 09/11/2026 — đã deploy

Production đã nhận bản sửa này trong **17.0.1.18.13**, cùng cân đối độ rộng cột
ở hai list. Backup và receipt xem [PROJECT_HANDOFF.md](PROJECT_HANDOFF.md).

`edu_gvnn` **17.0.1.18.12** đổi hai input từ `type=time` sang text **HH:mm (24h)**
để tránh change theo từng phần AM/PM rồi render lại trong lúc sửa. Có placeholder,
nhãn/title 24h; nhận cả chuỗi AM/PM khi nhập/dán. `08:00 PM → 08:30 PM` lưu thành
`20 → 20.5`, hiển thị **20:00 → 20:30, 30 phút**. Hook chuẩn Odoo giữ giá trị gõ
dở qua render, commit khi change/Tab/Lưu; giờ sai không ghi vào record. Bỏ onchange
tự suy giờ kết thúc từ `minutes` (trường tính từ chính hai đầu giờ). Nhập hai đầu
độc lập; giờ kết thúc 00:00 không bị tự đổi. Không sửa dữ liệu cũ hoặc tiền.

Kiểm tra parser: `node scripts/gvnn_checks/test_time_range.mjs`.
Kiểm tra lifecycle: copy `web/static/src/views/fields/input_field_hook.js` từ Odoo 17
đang chạy ra artifacts, rồi chạy `node scripts/gvnn_checks/test_time_range_input.mjs
<đường-dẫn-hook>`. Script dùng hook/widget thực tế với OWL mock, không phải test UI.
Hai test Odoo `TestSessionTimeRange` đã chạy đạt trên DB thử; chưa kiểm tra trực quan
do công cụ browser lỗi `timeoutMs`. Trạng thái local/production hiện hành xem
[PROJECT_HANDOFF.md](PROJECT_HANDOFF.md). Phần dưới là lịch sử triển khai cũ.

## Lịch sử triển khai 08/11/2026

Đã triển khai `edu_gvnn` **17.0.1.18.2** trên production .128 và upgrade local.
Form buổi học, list buổi học và list Video buổi học dùng widget
**edu_session_time_range**: hai bộ chọn giờ trên cùng một dòng, ví dụ
**20:30 → 21:00**, kèm thời lượng **30 phút**. Trên màn hình hẹp badge thời lượng
có thể xuống dòng; hai đầu giờ vẫn cùng một hàng.

## Dữ liệu và lưu

- Gắn widget vào `time_start`; `time_end` vẫn được nạp trong view dưới dạng ẩn và
  khai báo field dependency. Không gộp DB thành chuỗi, không đổi kiểu hai cột Float.
- Hai input time dùng hook chuẩn `useInputField` với fieldName/ref riêng; tham gia
  dirty state, kiểm tra nhập liệu, Tab/Enter và lưu khi chưa blur, không autosave riêng.
- Hiển thị readonly khi field readonly hoặc buổi đã chốt (`paid`); backend giữ khóa cũ.
- Dùng giờ tường của lịch hiện có, không chuyển UTC/timezone. Qua nửa đêm tính
  thời lượng modulo 24h và có nhãn `+1 ngày`. Cả hai giá trị 0 hiển thị chưa đặt giờ.
- Thời lượng chỉ tham khảo, không cập nhật `student_hours`/`teacher_hours`; giữ
  công thức tiền do giáo vụ nhập × 200.000đ. Không sửa dữ liệu các buổi khi deploy.

## Kiểm tra và vận hành

- Node: `node scripts/gvnn_checks/test_time_range.mjs`, kiểm tra parse/format giờ,
  input sai, nửa đêm, qua ngày và làm tròn float. Đã chạy PASS.
- Odoo: **79 bài, 0 lỗi**, DB thử `gvnn_factor_test_20261108`; test bổ sung kiểm tra
  widget trên cả 3 view, đổi khoảng giờ vẫn giữ tiền và không sửa được buổi đã chốt.
- Bundle backend JS/SCSS/XML đã biên dịch trên DB thử và production, không có
  `css_error_message`; đã xác nhận widget/template/helper nằm trong bundle.
- Chưa kiểm tra tương tác trực quan desktop/mobile 390px hoặc console: công cụ
  Chrome không bind được tab (lỗi timeoutMs). Không coi kiểm tra bundle là kiểm tra UI.
- Backup DB, filestore, Zalo, source trước sửa tại
  **C:\KimAcademy\backups\time-range-20261108**. Kiểm tra checksum so gói 18.1
  trước ghi để bảo toàn thay đổi server chưa commit; pause/checkpoint rồi mới restart.
- Đã xác minh trước/sau **314 buổi giữ nguyên giờ, số nhập và số tiền**; tháng 10
  vẫn **19.270.000đ**, kỳ open. Khôi phục đúng AI/video/Zalo và 23 cron đã lưu.
- Source vẫn working tree, chưa commit/push. Tải lại trình duyệt (Ctrl+F5) để nhận
  view và bundle mới. Không dùng các script deploy cũ để ghi đè phiên bản hiện tại.

## Chỉnh giờ dọc trên list — local .105, 11/11/2026

Chưa deploy production. Trong dòng đang chỉnh sửa ở hai list edu.session, bấm
khoảng giờ để mở popover dọc (desktop) hoặc dialog (mobile). Hai ô HH:mm dùng
bản nháp riêng; Hủy/đóng không cập nhật record, Áp dụng update time_start/time_end
cùng một lần. Đây là cập nhật dòng đang edit, vẫn theo cơ chế lưu list Odoo.
Form giữ hai đầu giờ hiện có. Giữ khóa tuần/chốt lương và không đổi dữ liệu cũ.

Source được lấy theo bản .105 để giữ SessionTimeInput/nhãn Từ/Đến, sau đó chỉ sửa
3 file session_time_range.js/xml/scss; backup trước sửa và log assets nằm tại
C:\ProgramData\KimAcademySourceCopies\time-range-vertical-20261111.
Kiểm tra parser, hook production và test_time_range_editor.mjs đạt; assets backend/
web biên dịch đạt; DB dev 320 sessions/476 attendees/55 jobs/59 reviews giữ nguyên,
neutralized, cron 0. Chưa xác minh trực quan desktop/mobile bằng browser.

11/11/2026 — Theo phản hồi người dùng, đã trả hiển thị cột Thời gian về
dạng ngang HH:mm → HH:mm với badge thời lượng. Chỉ phục hồi CSS trong
session_list.scss theo bản .105 hiện hành; giữ nguyên popover/modal chỉnh dọc
và Hủy/Áp dụng. Đã biên dịch assets dev đạt, dữ liệu giữ nguyên, cron 0.
Backup: C:\ProgramData\KimAcademySourceCopies\time-range-display-20261111.
Chưa deploy production.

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
