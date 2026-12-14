# Hướng dẫn làm việc với vn-hrm / Kim Academy

Đọc [README.md](README.md), rồi [docs/PROJECT_HANDOFF.md](docs/PROJECT_HANDOFF.md)
trước khi sửa code hoặc vận hành. Danh mục hiện hành: [docs/README.md](docs/README.md).
Production đã chuyển sang .128 ngày 07/11/2026; biên nhận cũ ở [nhật ký](docs/PROJECT_HISTORY.md).

## Quy trình làm việc gọn — 09/12/2026

- Ưu tiên kiểm tra bằng code/test/log/assets; được dùng Computer Use khi cần kiểm tra
  bố cục thực tế (người dùng cho phép lại ngày 13/11/2026). Ghi rõ phần chưa kiểm chứng.
- Đầu phiên đọc phần bắt đầu trong README và tìm mục liên quan ở **Hiện trạng nhanh**
  của PROJECT_HANDOFF. Dùng lại kết quả đã xác minh trong cùng phiên nếu code, dữ liệu
  và môi trường vẫn khớp. Khi vận hành, đọc đầy đủ runbook của môi trường liên quan.
- Chốt phạm vi theo yêu cầu mới nhất và trạng thái dev/production. Giữ thay đổi đang có;
  tìm file bằng `rg`, chỉ đọc đoạn cần dùng. Dùng UTF-8 khi đọc/ghi tiếng Việt trên Windows.
- Gom truy vấn độc lập. Giới hạn mỗi kết quả ở các dòng cần quyết định, thường không quá
  30 dòng. Với trạng thái Git dài, chỉ liệt kê file trong phạm vi. Với log, lọc lỗi và
  mốc kiểm tra trước khi xuất. Lưu log đầy đủ trong artifacts khi cần tra cứu.
- UI: quan sát đúng vùng cần kiểm tra; chỉ chụp lại khi trạng thái đã đổi hoặc cần chứng cứ.
  Nếu công cụ gặp cùng một lỗi hai lần, kiểm tra nguyên nhân/chọn cách kiểm chứng khác;
  không lặp thao tác mù. Tuân thủ yêu cầu dừng của công cụ, báo rõ phần chưa kiểm tra.
- Chọn ca kiểm tra theo thay đổi. CSS/template nhỏ kiểm tra bundle và vùng UI bị ảnh
  hưởng ở desktop/390px. Model/view DB nâng cấp đúng addon. Nghiệp vụ kiểm tra luồng
  vừa sửa. Ghép các kiểm tra dùng chung dữ liệu và phiên đăng nhập. Lần chạy lại tập
  trung vào ca lỗi sau khi đã xác định nguyên nhân.
- Với deploy, dùng quy trình đã kiểm chứng cho môi trường đích. Sau khi khởi chạy,
  chờ tiến trình và chỉ đọc checkpoint khi cần chẩn đoán hoặc xác nhận bước mới.
  Nêu trạng thái ngắn gọn khi có kết quả, thay đổi hướng hoặc phát hiện vướng mắc.
- Khi kiểm tra đạt, dừng mở rộng phạm vi. Giữ backup/checkpoint và các kiểm tra bắt buộc
  trước deploy; không lấy mục tiêu tiết kiệm token làm lý do bỏ kiểm tra dữ liệu/khóa/worker.
- Bàn giao ghi ngắn: thay đổi, môi trường áp dụng, kiểm tra vừa chạy, hạn chế, bước tiếp theo
  và đường dẫn receipt/log. Cập nhật phần Hiện trạng nhanh khi trạng thái thay đổi; không
  chép lại toàn bộ hướng dẫn. Tác vụ lớn mới có thể bắt đầu chat mới từ phần tóm tắt này.

## Môi trường

- Odoo 17 Community, PostgreSQL 15, Docker Compose; nhánh `feature/edu-gvnn`.
- Production: `https://kimacademy.uk`, DB **kimacademy**, repo
  `C:\KimAcademy\source`, SSH `Administrator@10.77.160.128`.
  Compose: `C:\KimAcademy\compose.production.yml`, project `kimacademy128`.
  Kết nối/fingerprint: [docs/KIMACADEMY_SERVER_128.md](docs/KIMACADEMY_SERVER_128.md).
  Công dân số trên hai máy là hệ thống riêng, không thao tác nhầm.
- Dev chính từ 10/11/2026: `C:\inetpub\wwwroot\vn-hrm` trên **SRV105-QLDA (.105)**,
  `http://localhost:8069`, project Docker **kimacademydev105**, DB **kimacademy**
  là clone local neutralized. Đọc [docs/DEV_SERVER_105.md](docs/DEV_SERVER_105.md).
  Chỉ dùng `compose.dev105.yml` / `scripts/dev105/Dev-105.ps1`; không chạy Compose
  mặc định hoặc các volume rollback. Không bật cron/API/gửi thật trên bản dev.
- Deploy từ .105 dùng SSH alias **kimacademy-production** (Administrator@10.77.160.128),
  key riêng nằm ngoài repo trong profile Administrator .105, host fingerprint đã pin.
  Xem `docs/DEV_SERVER_105.md`. Không copy private key, không tự deploy khi chưa được yêu cầu.
- Bản dev D: `D:\Software\vn-hrm`, `http://localhost:8069`, DB **kimacademy** neutralized.
  Từ khi chuyển sang .105, giữ D: để đối chiếu; không copy đè code .105 từ D: tự động.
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

- Các trường tiền (học phí, chi phí, số dư, đơn giá, lương, tiền gợi ý) dùng
  `fields.Monetary` và VND, không dùng Float rồi thêm "đ" vào nhãn. Hệ số/giờ/số buổi
  vẫn là số thường. Migration phải bảo toàn số tiền lịch sử và khóa hiện có; không
  đổi tiền tệ công ty để sửa hiển thị. Đọc docs/TUITION_CONFIRMATION.md trước triển khai.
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
- JavaScript có `@odoo-module` phải ghi UTF-8 **không BOM**. Sau đổi JS, kiểm tra
  bundle web thực tế bằng `node --input-type=commonjs --check` qua stdin; build assets
  hoặc `node --check` file nguồn riêng lẻ chưa phát hiện được import chưa transpile.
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
- Với dubious ownership dùng `git -c safe.directory=<đường-dẫn-repo-hiện-tại> ...`
  (D:/Software/vn-hrm hoặc C:/inetpub/wwwroot/vn-hrm) đúng máy;
  không cấu hình wildcard `safe.directory=*`.
