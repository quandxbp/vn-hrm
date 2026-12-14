# Kim Academy / vn-hrm — Bàn giao cho Claude Code, 14/12/2026

Kim Academy dùng Odoo 17 Community để quản lý trung tâm tiếng Anh. Luồng chính đi từ
hồ sơ học viên, giáo viên và lớp đến lịch tuần, điểm danh, thu học phí, trả lương,
video và nhận xét buổi học. Hệ thống cũng phục vụ website công khai, lịch riêng của
giáo viên và gửi lịch qua Zalo. Practice Hub là ứng dụng luyện tập riêng.

**Điểm cần biết trước khi lấy code** — Dev chính là .105. Riêng bản dịch Session Review
đã có trên production .128 và máy D:, chưa đồng bộ về .105. Bản D: cũng có các thay đổi
khác chưa commit. Không lấy nguyên một thư mục từ máy này ghi đè máy kia.
Git HEAD tại D: lúc bàn giao là `e74363f`, không đại diện đầy đủ cho bản đang chạy.

## Dự án đang ở đâu?

| Phần | Đã làm | Cần lưu ý |
|---|---|---|
| Học viên và lớp | Kanban học viên, giáo viên, lọc học phí và cờ Online. Đợt 11/12 đã đối chiếu 381 học viên offline thuộc 31 lớp, giữ 78 cờ Online. | Đây là số liệu đợt nhập. Học viên có thể học nhiều lớp. Bản thẻ gọn, mặc định Đang học + Online và nhóm nhiều lớp đã làm trên .105, chưa xác nhận trên .128. |
| Buổi học | Ba tab Điểm danh, Video, Nhận xét. Sửa giờ trực tiếp, sao chép lịch, khóa tuần, cảnh báo thời lượng. | Khóa tuần áp dụng cả link riêng giáo viên. Giáo viên không tự sửa điểm danh học sinh trên link này. |
| Tài chính | Thu và theo dõi học phí theo tháng, năm, tính và chốt lương, đối soát Agency/trực tiếp, tổng quan tài chính. | Xem quy tắc tính bên dưới trước khi sửa báo cáo hoặc nhập lại dữ liệu. |
| Video và AI | Nhập Drive để lưu nguồn, quản lý bấm Đẩy Youtube ở tab Video để xếp hàng. Kim Worker .36 là nguồn chính cho buổi chưa có kết quả, Gemini dự phòng theo cấu hình. | Kiểm tra trạng thái thật trước khi xử lý hàng đợi. Không gửi lại yêu cầu đã thành công hay chưa rõ kết quả. |
| Lịch giáo viên | Ngày 14/12, .128 đã đưa Session Review vào Notes, bỏ Actions, thêm lỗi Drive và bản tiếng Anh. | Link riêng cần token. Lịch công khai không có nhận xét riêng. URL trần `/weekly-schedule/edit` không phải ca kiểm thử hợp lệ. |
| Website | Ngày 13/12, .128 đã cập nhật trang chủ, Speaking, footer, sự kiện Cambridge với 602 ảnh và 3 video. | Không nhập lại sự kiện. Lần kiểm tra gần nhất còn lỗi font SVN-BebasNeuePro và chưa phát thử video. |
| Practice Hub | P1 thử một Unit với dữ liệu giả trên máy 1. Repo Practice và Integration tách riêng, đã push bản bàn giao. | Chưa đưa P1 lên .105/.128. Chưa có xác nhận máy 2 nhận quyền GitHub hay hoàn thành HUB-001. |

## Ưu tiên khi tiếp tục

1. Xác định đang ở D:, .105 hay .128. Kiểm tra nhánh, SHA, `git status -sb`,
   `git diff`, phần đã stage và file chưa theo dõi trong phạm vi công việc. Bảo toàn
   thay đổi của người khác. Nếu chỉ được yêu cầu khảo sát, dừng ở báo cáo chênh lệch.
2. Trước lần phát hành kế tiếp có đụng `edu_session_review`, đối chiếu năm file và
   bài kiểm thử trong [hướng dẫn triển khai](docs/DEPLOY_CLAUDE_CODE.md#session-review-song-ngữ).
   Khi được giao đồng bộ, ghép vào .105 theo từng thay đổi, giữ cron dev tắt.
3. Chỉ deploy, push, nhập dữ liệu hoặc gọi tích hợp thật khi người dùng yêu cầu đúng phạm vi.
   Ghi lại việc đã làm, kiểm tra, giới hạn và nơi lưu biên nhận trong
   [Hiện trạng nhanh](docs/PROJECT_HANDOFF.md).

### Session Review song ngữ

- Quản lý đọc bản gốc tiếng Việt. Giáo viên đọc bản dịch tiếng Anh của
  `summary` và `score_details` qua `/weekly-schedule/session-review` sau khi kiểm tra
  token và buổi học. Điểm, thời lượng và nguồn video lấy từ báo cáo gốc.
- .128 đã lưu 307/307 bản dịch vào `edu.session.review.english`. Một báo cáo thiếu
  căn cứ chấm điểm từ nguồn. Đã đối chiếu điểm và mốc dẫn chứng, kiểm tra giao diện
  1366/390px. Chưa duyệt thủ công toàn bộ lời dịch.
- Tác vụ `edu_session_review.cron_teacher_english` chạy mỗi 2 phút, tối đa 3 báo cáo
  mỗi lượt. Dịch offline bằng OPUS-MT, độc lập với phân tích video. Khi bản dịch
  thiếu hoặc nội dung gốc đã đổi, giao diện hiển thị thông báo chờ bằng tiếng Anh.
  Kiểm tra cron, chữ ký nội dung và runtime trên volume Odoo trước khi xử lý lỗi.
  [Chi tiết vận hành](docs/REVIEW_WORKER_SHADOW.md#session-review-trên-lịch-riêng-giáo-viên--14122026).

## Tài liệu đọc tiếp trong repo

Đọc [README.md](README.md), [docs/PROJECT_HANDOFF.md](docs/PROJECT_HANDOFF.md) và [AGENTS.md](AGENTS.md)
trước khi sửa code hoặc vận hành. Danh mục hiện hành: [docs/README.md](docs/README.md).
Production đã chuyển sang .128 ngày 07/11/2026; biên nhận cũ ở [nhật ký](docs/PROJECT_HISTORY.md).

## Môi trường

- Odoo 17 Community, PostgreSQL 15, Docker Compose; nhánh `feature/edu-gvnn`.
- Production: `https://kimacademy.uk`, DB **kimacademy**, repo
  `C:\KimAcademy\source`, SSH `Administrator@10.77.160.128`.
  Compose: `C:\KimAcademy\compose.production.yml`, project `kimacademy128`.
  Kết nối/fingerprint: [docs/KIMACADEMY_SERVER_128.md](docs/KIMACADEMY_SERVER_128.md).
  Công dân số là hệ thống riêng. Dev chính .105 dùng C:\inetpub\wwwroot\vn-hrm, project kimacademydev105, DB kimacademy neutralized. Đọc [runbook dev](docs/DEV_SERVER_105.md). Không dùng volume rollback hoặc bật gửi thật.
- Local: `D:\Software\vn-hrm`, `http://localhost:8069`, DB **kimacademy** neutralized.
  Giữ tác vụ gửi thật tắt; source Git không chứa DB/filestore/credential.
- Không coi push Git là deploy. Khi thay model/view phải upgrade đúng addon trên đúng DB.
  Không tự bật runner/auto-deploy; đọc quy trình pause/checkpoint trong bàn giao mới.

## Phạm vi code

- edu_practice_bridge: P1 chỉ local với DB giả, đọc [Practice Hub](docs/PRACTICE_HUB.md) trước khi xử lý. Hub và Integration ở repo riêng.
- edu_review_shadow + services/review-worker: Kim Worker, xem [luồng nhận xét](docs/REVIEW_WORKER_SHADOW.md).

- `edu_gvnn`: học viên, giáo viên, lịch/điểm danh, học phí/lương, import/export.
- `edu_video`: Drive → YouTube, upload nhiều phần, thumbnail/playlist.
- `edu_session_review`: AI nội dung/chất lượng buổi học, thang 10 và cảnh báo học sinh.
- `edu_zalo` + `services/zalo-bridge`: gửi lịch, phiên Zalo và sổ chống gửi trùng.
- `edu_landing`: trang chủ/login, website và form tư vấn CRM.
- `vnpt_hrm_dashboard`: dashboard GVNN OWL; `vnpt_base` + `muk_theme`: nền/theme.
- Không còn vận hành bộ HRM cũ. `required-addons/` vẫn được mount vào `/mnt/enterprise`;
  không thêm dependency Enterprise không cần thiết.

## Quy tắc nghiệp vụ/vận hành cần giữ

- Học phí chỉ trừ khi buổi được xác nhận đã dạy và học viên có mặt. Excel đã chốt
  hết 08/11/2026, phát sinh từ 09/11. Xem [quy tắc học phí](docs/TUITION_CONFIRMATION.md).
- Giờ học viên và giờ giáo viên là hệ số. Giữ giá trị ban đầu khi chỉnh hệ số thực tế.
  Tiền dùng `fields.Monetary` với VND. Giá GV theo ngày hiệu lực và số học viên có mặt,
  riêng Speaking Test có đơn giá riêng. Khi vắng hết nhưng vẫn trả GV, chọn giá theo
  danh sách đã xếp. Xem [bảng giá và ngoại lệ](docs/TEACHER_PRICING.md).

- MOSHOOD trong Excel là **SMITH**, người dùng đã xác nhận; không tạo giáo viên trùng.
- Giữ khóa buổi/điểm danh và đơn giá sau chốt lương. Không bỏ khóa chỉ để sửa UI.
- Phần video 1 dùng field trên session; các phần sau dùng `edu.session.recording.part`.
- Tên học sinh trên ảnh bìa chỉ áp dụng **video mới**; không backfill video cũ.
- Không dùng gửi tin Zalo/upload YouTube thật để kiểm thử khi chưa được yêu cầu.
- Inference đã gửi nhưng mất phản hồi: không tự reset `analysis_started` hoặc tạo lượt mới.
  Quyền phân tích lại báo cáo 10 chỉ cho **một lần**, bản thay thế là 46. Báo cáo 32
  đã có đúng một bản thay thế 47, còn 38 chưa có quyền chạy lại. Giữ nguyên cờ Kim Worker và Gemini. Đọc receipt
  trong bàn giao trước khi tạo yêu cầu; không hỏi lặp quyền đã cấp.
- Trước restart/deploy, pause worker và đợi advisory lock/network checkpoint; không kill
  yêu cầu AI/video đang chạy. Giữ nguyên retry ledger, volume, backup và lịch sử lỗi.
- Không uninstall module thiếu source để che log, không restore local đè production.

## Kỹ thuật

- Thay đổi module có view kế thừa phải khai báo dependency tương ứng trong `depends`.
- Odoo compute stored có `default` có thể không recompute lúc create: đặt mặc định trong
  hàm compute nếu cần. Compute không lưu liên quan kỳ lương cần invalidate cache đúng chỗ.
- Odoo lưu JSON list rỗng thành False; so roster bằng `(roster_snapshot or [])`.
- `edu.student` chuẩn hóa tên uppercase. Console Windows lỗi Unicode không phải dữ liệu DB hỏng.
- XML view cập nhật bằng ORM cần signal registry/cache để process web thấy thay đổi.
- Theme/SCSS dùng biến Odoo (`$o-brand-primary`, `$o-gray-*`, `$o-view-background-color`).
  `min()`/`max()` trộn đơn vị cần bọc `unquote(...)`; tránh `@import url(...)` Google Fonts
  trong SCSS. Kiểm tra bundle không có `css_error_message`.
- Chart.js: dùng `loadBundle('web.chartjs_lib')` có sẵn, không tải CDN.
- Màn hình cấu hình nội dung website mới đặt dưới `edu_landing.menu_kim_website` (Kim Website).
- Kiểm tra UI ở desktop và mobile 390px; kiểm tra tràn ngang, ảnh/tab và console. Dùng
  browser tools được cung cấp, đọc hướng dẫn công cụ trước khi thao tác.
- PowerShell là shell local; SSH server mặc định CMD, dùng PowerShell EncodedCommand cho
  script phức tạp. Git Bash cần `MSYS_NO_PATHCONV=1` với đường dẫn Linux trong Docker.

## Kiểm tra và Git

- Script đọc trạng thái, không gửi API: `scripts/ops/inspect_ai_reviews.py`;
  tìm “Audit chỉ đọc trên .128” trong `docs/PROJECT_HISTORY.md`.
- Test nghiệp vụ: `scripts/gvnn_checks/README.md`; test addon trong thư mục `tests`.
  Dùng DB thử/clone neutralized và mock mạng. Không coi số test lịch sử là vừa chạy lại.
- Không stage toàn repo bằng `git add .`; chọn file đúng phạm vi và xem staged diff.
- Không commit DB/filestore, Excel, `artifacts/`, `.env.zalo`, OAuth JSON, API key,
  private key hoặc URL chứa token giáo viên. Không log toàn bộ provider response.
- Không force push hoặc push thẳng `master`. Bảo toàn thay đổi local/server chưa commit.
- Với dubious ownership dùng `git -c safe.directory=D:/Software/vn-hrm ...` theo repo;
  không cấu hình wildcard `safe.directory=*`.
