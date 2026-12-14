# Kim Academy production trên .128

Đọc [hiện trạng](PROJECT_HANDOFF.md) và toàn bộ quy trình bên dưới trước khi thao tác. Biên nhận tài chính và cảnh báo 18/11 nằm trong [nhật ký](PROJECT_HISTORY.md). Sự cố Docker và AI tháng 11 nằm ở phụ lục cuối trang.

Cập nhật 07/11/2026 (UTC+7). Đã di chuyển GVNN từ `.105` sang `.128`, giữ nguyên
database, domain, tài khoản, source và phiên bản module. Đọc tài liệu này trước các
hướng dẫn `.105` cũ. Không áp dụng quy trình Công dân số để thay nhầm project.

## Vị trí và kết nối

**17/11 tối — điều phối hàng đợi AI:** edu_session_review8file/93test, giữ version.
503 chờ riêng,429 cooldown chung nhưng vẫn tải Drive; giãn inference2phút và hiển thị
lý do chờ. Đã bỏ legacyglobal503 theo receipt, giữ lịch/bộ đếm58 và tất cả request
intent.16 bảng/configcredential/model nguyên vẹn; worker/crons phục hồi. Queue100
đã tải193MB/526MB lúc13:43UTC. Backup/checksum `C:\KimAcademy\backups\ai-queue-release-20261117`,
incoming/log cùng tên. Chưa coi toàn bộ hàng đợi đã xong; xem PROJECT_HANDOFF.md.

**17/11/2026 — Retry All:** đã triển khai cho hai list Xử lý YouTube/Nhận xét AI,
giữ version. 7 test dev đạt và preview production bằng Quản lý thường đạt. Không
bấm xác nhận bulk retry trên production. 16 bảng/config giữ nguyên, model3.8-flash,
worker AI/YouTube và23cron đã khôi phục đúng cờ gốc. Full backup/checksum ở
`C:\KimAcademy\backups\retry-all-release-20261117` (trước tính năng) và
`C:\KimAcademy\backups\retry-all-role-release-20261117` (trước sửa quyền3file).
Incoming/log cùng tên; chi tiết PROJECT_HANDOFF.md. Chưa commit/push.

**Phát hành 16/11/2026 — Chính sách bảo mật:** đã deploy/upgrade riêng edu_landing,
giữ version 17.0.1.10.0, công bố https://kimacademy.uk/chinh-sach-bao-mat và footer.
Email công khai: quandxbp@gmail.com. Backup đầy đủ và checksum:
`C:\KimAcademy\backups\privacy-policy-release-20261116`; gói/log trong incoming cùng tên.
16 bảng nghiệp vụ/config/nội dung website cũ giữ nguyên; 23 cron và worker khôi phục
theo trạng thái trước deploy (AI bật, processing YouTube tắt). HTTP/hash/assets đạt;
chưa QA trực quan desktop/390px, chưa commit/push. Google Branding project 838070859850
cần lưu URL privacy rồi Publish app; không coi việc công bố trang là Google đã xác minh.

| Thành phần | Giá trị |
| --- | --- |
| Server / tài khoản SSH | `10.77.160.128` / `Administrator` |
| Hostname đã kiểm chứng | `WIN-I5S839ADRT0` |
| Website / database | https://kimacademy.uk / `kimacademy` |
| Thư mục vận hành | `C:\KimAcademy` |
| Git checkout | `C:\KimAcademy\source`, nhánh `feature/edu-gvnn` |
| Git remote | `https://github.com/quandxbp/vn-hrm.git` |
| Compose chạy thật | `C:\KimAcademy\compose.production.yml` |
| Compose project | `kimacademy128` |
| Config runtime | `C:\KimAcademy\config\odoo.conf` |
| Zalo secret runtime | `C:\KimAcademy\.env.zalo` — không in/copy vào Git |
| Tunnel | Task SYSTEM `KimAcademyTunnel`, thư mục `C:\KimAcademy\cloudflared` |
| Stack startup | Task SYSTEM `KimAcademyStack`, script `operations\start-stack.ps1` |

SSH ED25519 đã xác minh với chủ máy:
`SHA256:cp2o3MbZU+1FFTf68A4jghfAjcHtG01sft+eTe9/Gyc`.
Key đăng nhập local vẫn là key quản trị sẵn có; không copy private key lên server.
Từ **10/11/2026**, máy dev chính .105 đã có key riêng và alias
**kimacademy-production** cho tài khoản Administrator trên .128. Key comment
`kimacademy-dev105-20261110` (fingerprint
`SHA256:J/U6maeaQq/W7jqBRjTkMqJDh70+EJcCg1xP9/njeIc`), private key chỉ ở .105;
backup authorized_keys trước cấp: `C:\KimAcademy\backups\dev105-ssh-20261110`.
Đã thử SSH/SCP và đọc Docker/HTTPS; không restart/deploy trong lần cấp quyền.
Cách dùng và thu hồi đúng key: [DEV_SERVER_105.md](DEV_SERVER_105.md).
File known_hosts tạm từng dùng: `$env:TEMP\vn-hrm-srv128-known-hosts`; có thể mất
sau khi dọn TEMP, cần dựng lại từ host key và đối chiếu fingerprint trước khi dùng.
Shell SSH mặc định là CMD; dùng PowerShell `-EncodedCommand` cho lệnh phức tạp.

Public key quản trị nằm trong `C:\ProgramData\ssh\administrators_authorized_keys`
trên server, chỉ cấp quyền SYSTEM/Administrators. Nếu kết nối báo Permission denied,
kiểm tra đúng tài khoản/key và ACL, không tạo lại hoặc chuyển private key để né lỗi.
Không tắt StrictHostKeyChecking khi host key chưa được biết.

Với PowerShell 5.1, native stderr có thể bị biểu diễn như lỗi dù chương trình thành
công. Tác vụ Docker dài nên chạy bằng `Start-Process -WindowStyle Hidden -Wait -PassThru`,
redirect stdout/stderr vào hai file riêng và kiểm tra ExitCode. JSON trong script từ
xa nên dùng `ensure_ascii=True` nếu console lỗi Unicode; không sửa tên trong DB theo
log lỗi font. Không in config, QR hay nội dung phiên để chẩn đoán.

Máy .128 đồng thời chạy Công dân số trên cổng 8079. Không stop/recreate container,
volume, image tag hay thay cấu hình Docker/VM của Công dân số trong thao tác GVNN.

## Container, image và volume

| Service | Container | Image đã giữ từ .105 |
| --- | --- | --- |
| web | `kimacademy128-web-1` | `kimacademy-odoo:migrate-b30fe06` |
| db | `kimacademy128-db-1` | `kimacademy-postgres:migrate-b30fe06` |
| zalo-bridge | `kimacademy128-zalo-bridge-1` | `kimacademy-zalo:migrate-b30fe06` |

Volume production có tên cố định, khai báo **external** trong Compose:

- `kimacademy128_postgres-production-data`
- `kimacademy128_odoo-production-data`
- `kimacademy128_zalo-production-data`

Không xóa volume hoặc dùng `down -v`. Các volume không có chữ `production` là bản
thử seed, đã neutralize; không nhầm chúng với dữ liệu đang phục vụ.
`C:\KimAcademy\compose.yml` cũng là cấu hình thử, không dùng để vận hành production.

Odoo chỉ bind `127.0.0.1:8069`. DB không publish cổng host. Config runtime dùng
`proxy_mode=True`, `list_db=False`, `dbfilter=^kimacademy$`; base URL đã đặt
`https://kimacademy.uk` và freeze. Không ghi đè runtime config bằng config Git cũ.

Docker Desktop/Engine trên .128 đã có trước lần migration: Engine 20.10.11,
Compose 2.2.1, Linux VM 2 CPU/2 GB RAM. Không nâng engine hoặc đổi tag `odoo:17.0`,
`postgres:15` chung để chuyển GVNN; đã dùng tag riêng để bảo toàn Công dân số.

## Domain và tự khởi động

Giữ nguyên named tunnel và DNS Kim Academy. Ingress đã kiểm tra chỉ có
`kimacademy.uk -> http://127.0.0.1:8069` và fallback 404.
Connector .105 đã dừng/Disabled trước khi connector .128 được bật.

Task `KimAcademyTunnel` chạy SYSTEM AtStartup, HTTP2, metrics loopback
`127.0.0.1:18128`. Token nằm trong `cloudflared\tunnel.token`, thư mục có ACL riêng
SYSTEM/Administrators. Không in token, nội dung config đầy đủ hoặc log tunnel thô.
Task tự retry khi lỗi; runtime giữ cloudflared 2026.10.0 như nguồn.

Task `KimAcademyStack` chạy SYSTEM sau startup một phút, đợi daemon Docker rồi
`up -d` đúng project. Ba container có restart policy `unless-stopped`.
Chưa reboot toàn máy để nghiệm thu trong lần chuyển này; tác vụ chờ Docker không
thay thế việc Docker Desktop/VM cần sẵn sàng. Cấu hình boot của Docker/VM dùng chung
được giữ nguyên. Không tự reboot máy để thử khi còn Công dân số đang hoạt động.

## Lệnh vận hành đúng project

Chạy PowerShell trên .128:

```powershell
Set-Location C:\KimAcademy
docker compose -p kimacademy128 -f compose.production.yml --profile zalo ps
Get-ScheduledTask -TaskName KimAcademyTunnel,KimAcademyStack |
    Select-Object TaskName,State
Invoke-WebRequest http://127.0.0.1:18128/ready -UseBasicParsing -TimeoutSec 5
Invoke-WebRequest https://kimacademy.uk/web/login -UseBasicParsing -TimeoutSec 20 |
    Select-Object StatusCode
```

Lịch giáo viên cần query `teacher` hoặc đường dẫn edit có token; GET trần
`/weekly-schedule` trả 404 theo thiết kế, không tự kết luận lỗi migration.

Khi phải restart web: lưu cờ AI/video/Zalo/cron; tạm dừng worker và chờ advisory lock
87421/87422/87425 cùng lock gửi Zalo kết thúc. Giữ tiến độ upload và trạng thái yêu cầu
đã gửi; không reset `analysis_started` để bỏ qua timeout. Khôi phục cờ gốc sau health check.

Compose 2.2.1 có thể không tự phát hiện thay đổi tên volume. Nếu đổi image/mount,
kiểm tra `docker inspect ... .Mounts` và cân nhắc `--force-recreate --renew-anon-volumes`
đúng service; named volume dữ liệu phải được giữ nguyên. Không chạy lệnh tái tạo toàn
Docker hoặc project Công dân số để sửa GVNN.

## Source và phát hành tiếp theo

**Release cấu hình Google 16/11/2026:** giao diện một trang 3 vùng, nâng cấp đúng
edu_video và edu_session_review, giữ nguyên version. Backup đủ DB/Odoo/Zalo/source
và checksums.json tại C:\KimAcademy\backups\google-config-release-20261116;
gói/log ở incoming cùng tên. 5 source hash, view/assets/bundle HTTPS đạt; 16 bảng
nghiệp vụ và digest cấu hình giữ nguyên. Worker và 23 cron phục hồi, các health
HTTP200. Action cấu hình295; hướng dẫn GOOGLE_VIDEO_CONFIG.md. Chưa QA trực quan,
chưa commit/push. OAuth Drive cần người dùng cấp lại quyền nếu vẫn invalid_grant.

**Release mới nhất 16/11/2026:** 68 file, upgrade edu_gvnn,
edu_session_review và vnpt_hrm_dashboard, giữ nguyên version. Đưa lên xác nhận
Đã dạy mới tính học phí, Monetary VND, Theo dõi học phí, thống kê lương, Dashboard
và cảnh báo học viên mới. Không chuyển số dư/phiếu thu thử từ dev lên production.
Backup đủ DB/Odoo/Zalo/source: C:\KimAcademy\backups\dashboard-release-20261116;
gói/log trong incoming cùng tên, checksums.json và pg_restore list đạt.
16 bảng, toàn bộ giá trị cột cũ giữ nguyên; 368 buổi/546 điểm danh/98 video jobs/
111 reviews/114 AI parts; không tự đổi trạng thái buổi lịch sử. 68 source hash và
bundle HTTPS thực tế đạt; phục hồi worker/Zalo và đúng 23 cron theo receipt
/var/lib/odoo/dashboard-release-20261116-flags.restored.json. Các health HTTP200,
Công dân số giữ nguyên. Chưa QA trực quan production, chưa commit/push.
Chi tiết và dữ liệu chưa nhập: PROJECT_HANDOFF.md, mục Hiện trạng nhanh.

**Release mới nhất 09/11/2026:** GVNN **17.0.1.19.1**, Video **17.0.1.11.0**,
Review **17.0.2.3.4**. Form tổng quan tuần, khóa/mở tuần cho cả nội bộ và link giáo
viên; filter/nền hồng thiếu YouTube, nút bulk upload chỉ tại Video buổi học, bỏ
cột trả GV khi vắng khỏi list. 266 test đạt; 148 file source checksum khớp.
Backup đầy đủ **C:\KimAcademy\backups\week-overview-20261109**; 323 buổi và toàn bộ
dòng điểm danh/video/receipt/tiền giữ nguyên hash. Không khóa tuần nào tự động.
Video/AI/Zalo và 23 cron đã phục hồi, receipt
`/var/lib/odoo/week-overview-20261109-flags.restored.json`; auto_upload=False,
HTTPS/tunnel/Công dân số 8079 HTTP 200. Chưa commit/push, không pull đè working tree.

Release manual-video trước đó: GVNN **17.0.1.18.13**, Video **17.0.1.10.0**,
Review **17.0.2.3.3**. Đẩy YouTube thủ công (lưu Drive không tự xếp hàng), nhập giờ
24h, nhãn/độ rộng các cột list. Backup `C:\KimAcademy\backups\manual-video-20261109`
đủ DB/Odoo data/Zalo/source, checksum 143 file source đạt. 323 buổi và tiền/lương
giữ nguyên trước/sau; tháng 10 snapshot mới 238 buổi, 11.987.750đ, open. Ledger
video/AI nguyên vẹn; worker và 23 cron phục hồi, tự xếp hàng Drive tắt có chủ ý.
Receipt `/var/lib/odoo/manual-video-20261109-flags.restored.json`, HTTPS/tunnel/
Công dân số HTTP 200. Chưa commit/push; không pull đè working tree.

Release 18.10 trước đó: `edu_gvnn`, lựa chọn Vẫn trả lương GV
khi vắng hết/Nghỉ theo từng buổi. Giá theo số HV trong lịch, nhân giờ GV nhập;
học phí vắng/Nghỉ vẫn 0. Mặc định tắt, không copy, khóa khi chốt.
Backup `C:\KimAcademy\backups\absent-pay-20261109`, đủ DB/Odoo data/Zalo/source;
104 test đạt, 103 file source khớp gói. 322 buổi và mọi khoản tiền/giá/giờ/điểm danh/
Agency không đổi sau upgrade; tháng 10 vẫn 11.862.750đ, mở. Worker/23 cron đã khôi phục.
Chi tiết thao tác và hiện trạng: [PROJECT_HANDOFF.md](PROJECT_HANDOFF.md).

Release 18.9 trước đó có đơn giá GV riêng 1:1/1:2
và Speaking Test từ 01/01/2026, nhân số giờ nhập. Tháng 10 tính lại **11.862.750đ**,
kỳ vẫn mở. 322 buổi giữ nguyên giờ/điểm danh/học phí, snapshot kỳ chốt và Agency;
giá/tiền buổi mở được kiểm tra theo kỳ vọng từ dữ liệu production trước nâng cấp.
Backup `C:\KimAcademy\backups\teacher-pricing-20261109`, đủ DB/Odoo data/Zalo/source;
103 file source khớp gói, 99 test đạt. Worker/23 cron khôi phục theo receipt.
Chi tiết: [TEACHER_PRICING.md](TEACHER_PRICING.md). Không pull đè working tree chưa commit.

Release 18.7 trước đó thêm sao chép lịch ngày
trong tuần đích đã có và dropdown Sao chép lịch / Nhập-Xuất trên list buổi học.
Backup `C:\KimAcademy\backups\session-actions-20261109`, gồm DB/Odoo data/Zalo/source;
91 test đạt, kiểm tra view phân quyền và bundle. Không sao chép lịch thật để thử.
Giữ nguyên giờ/điểm danh/tiền của 314 buổi và tổng lương/Agency, tháng 10 vẫn
19.270.000đ/chưa chốt. Worker/cron khôi phục theo receipt sau health check.
Thay đổi chưa commit/push, không pull đè working tree.

**Release 08/11/2026:** `edu_gvnn` lên **17.0.1.18.6**, form kỳ lương mới,
nút Chi tiết trên từng dòng giáo viên và popup thống kê buổi dạy/ngày/tuần/tháng.
Backup `C:\KimAcademy\backups\payroll-ui-20261108`; kiểm tra 97 file source,
84 test đạt, 6 popup giáo viên đúng dữ liệu, bundle không lỗi. Giữ nguyên dữ liệu
314 buổi và toàn bộ tổng lương/Agency; tháng 10 237 buổi, 19.270.000đ, kỳ vẫn mở.
Worker/23 cron khôi phục theo receipt; không gửi/upload/phân tích thật để kiểm thử.
Xem [PROJECT_HANDOFF.md](PROJECT_HANDOFF.md) để biết phạm vi và hạn chế kiểm tra UI.

Biên nhận giao diện và hệ số ngày 08/11 ở [nhật ký](PROJECT_HISTORY.md).
Đối chiếu [giờ tính tiền](SESSION_BILLING_BASELINE.md) và [đơn giá GV](TEACHER_PRICING.md)
trước khi kiểm tra lương. Không pull đè thay đổi trên server. Các phiên bản bên dưới
là mốc migration 07/11.

Release 18.1 đã backup ở `C:\KimAcademy\backups\fixed-rule-20261108` và khôi phục
đúng worker/cron. Toàn bộ 314 buổi giữ nguyên số nhập và tiền, receipt import Oct
và định dạng dd/mm/yyyy không thay đổi.

Release 18.2: backup `C:\KimAcademy\backups\time-range-20261108`, khôi phục đúng
worker/cron, giữ nguyên giờ và tiền của 314 buổi. Chi tiết bộ chọn giờ và kiểm thử:
[SESSION_TIME_RANGE.md](SESSION_TIME_RANGE.md).

Release 18.5: backup `C:\KimAcademy\backups\session-ui-20261108`, đủ DB/filestore/Zalo/source;
81 test passed, view phân quyền và bundle production đã kiểm tra. Giữ nguyên giờ,
điểm danh và tiền của 314 buổi; khôi phục worker/23 cron theo receipt gốc.
Logo cấu hình qua `res.company.appbar_image` công ty 1, không đổi logo báo cáo/login.

Ứng dụng giữ commit `b30fe06b48df6a417903b4f739cd1ddcf7fda3fd`:
GVNN 17.0.1.17.4, AI 17.0.2.3.2; nút Copy chỉ icon và menu theo role vẫn giữ.
Checkout được chuyển bằng **Git bundle đầy đủ lịch sử**, sau đó đặt lại origin chuẩn.
Không chuyển SSH key quản trị/GitHub cá nhân sang máy mới; chưa cấp deploy key GitHub
mới cho .128. Nếu Git pull cần xác thực, dùng deploy key chỉ đọc được chủ repo cấp hoặc
chuyển Git bundle chứa commit đã duyệt bằng SSH; không đưa token cá nhân vào script.

Source mount read-only vào container. Chạy Odoo upgrade từ **Compose production ở
C:\KimAcademy**, không chạy `docker-compose.yml` trong checkout vì cổng/volume khác.
Trước release phải backup DB + filestore + Zalo volume và ghi full SHA; chỉ upgrade
module đã thay đổi. Migration này không nâng version hoặc tự phân tích lại video.

## Dữ liệu và tích hợp đã đối chiếu

Hai phía khớp sau lần backup cuối: 105 buổi, 74 học viên, 6 giáo viên, 21 lớp,
2 tuần, 157 lượt tham dự, 55 video jobs, 59 AI reports, 16 log Zalo, 192 attachments.
25 attachment lưu file đều có file vật lý, không thiếu file.

Video: 50 done / 5 failed. AI: 41 done / 18 failed. Đây là trạng thái cũ được bảo toàn,
không phải lỗi mới sinh ra khi chuyển; không tự retry yêu cầu mất phản hồi.
AI vẫn `sync`, không bật Batch/Paid Tier. Worker AI/video đã khôi phục True và 23 cron
đã bật lại. OAuth Drive/YouTube và API key giữ nguyên; DB ghi connected, không tạo
video/AI mới chỉ để kiểm thử. Zalo phục hồi credentials + nhóm nhận + ledger, probe
nhóm thực tế thành công; không gửi tin test. Giữ giờ gửi 09:00 UTC+7.

Đã kiểm tra domain HTTPS, trang chủ, đăng nhập, lịch giáo viên, CSS/JS, tunnel ready,
Zalo healthy. Công dân số .128 và gateway Công dân số .105 vẫn trả health/HTTP 200.

## Backup và rollback

Backup nguồn có ACL riêng:
`C:\ProgramData\KimAcademyMigration\to128-20261107` trên .105.
Backup chốt ở thư mục con `final`: `database-final.dump`, `odoo-final.tgz`,
`zalo-final.tgz`, worker flags, source audit và checksum. Đã kiểm tra pg_restore list,
checksum chuyển trực tiếp hai server và đối chiếu dữ liệu sau restore.

Trên .128: `C:\KimAcademy\incoming`, `backups`, `migration-success.json`.
Các file này có DB/credentials/token, không đưa vào repository hoặc máy trung gian.
Đã gỡ key SFTP tạm trên .128 và xóa private key tạm trên .105; key quản trị giữ nguyên.

Nguồn cũ .105 vẫn có repo `C:\inetpub\wwwroot\vn-hrm` và ba volume `vn-hrm_*` nguyên vẹn.
Ba container web/db/Zalo đã stop, restart policy `no`; dịch vụ `Cloudflared` dành Kim
Academy đã stop và Disabled để không chạy song song sau reboot. **Không dừng task
CongDanSoGatewayBootstrap/CongDanSoGatewayTunnel** trên .105.

Rollback phải tạm dừng ghi mới trên .128 và đối chiếu dữ liệu phát sinh sau cutover
trước. Bật lại DB/worker flags/cron của nguồn cũ từ receipt chỉ khi dữ liệu đã đồng bộ;
sau đó chuyển connector, đảm bảo một bên gửi Zalo/AI/YouTube. Không đơn giản bật bản
.105 cũ khi .128 đã nhận dữ liệu mới. Không xóa bản cũ/backup trong phiên migration này.

## Phụ lục lịch sử Docker và AI, 17–18/11/2026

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


**18/11 — Phân tích ngay đã deploy:**9file edu_session_review, giữ17.0.2.3.5,
127test dev đạt. Nút/wizard riêng từng buổi, model riêng, dùng worker tuần tự và
ngoại lệ khung đêm2h; quota/pacing/locks/unknown guards giữ nguyên. Preview bằng
Quản lý thường/24model và probe rollback hook đạt, không gửi inference/tạo priority
request.16 bảng/config/catalog24/model3.8/sync/lịch00:30–05:30 nguyên vẹn qua upgrade.
Worker AI/video/Zalo và23cron phục hồi; Kim Academy/HTTPS/tunnel/Công dân số200,
DB healthy. Không cycle Docker/VM. Full backup validated/checksum:
C:\KimAcademy\backups\ai-immediate-release-20261118; incoming cùng tên, receipt
volume ai-immediate-release-20261118-verification.json và flags.restored.json.
Chưa QA trực quan/inference thật/commit/push; chi tiết PROJECT_HANDOFF.md.

**18/11/2026 09:05VN — dropdown Gemini và phục hồi egress:** 6file/upgrade riêng
edu_session_review giữ17.0.2.3.5;78test dev đạt,16 bảng giữ nguyên, catalog24model
thật đã nạp. Model3.8-flash/sync/lịch00:30–05:30 giữ nguyên, không inference test.
Kim Academy/HTTPS/tunnel/Công dân số8079 HTTP200; hai DB healthy, AI/video/Zalo và
23cron phục hồi.38/104 mất phản hồi vẫn bảo vệ. Backup validated/checksum tại
C:\KimAcademy\backups\gemini-models-release-20261118; incoming cùng tên có
deployment-result.json/catalog-final.json. Không OpenAI provider/Billing mới.
Egress container từng timeout cả Google và domain dù Windows host443 mở. Đã phục
hồi bằng full Desktop/backend/vpnkit cycle + VM shutdown sạch theo quyền restart
người dùng đã cấp, không đổi volume/image/VM resources/network config. CLI -Restart
qua SSH không có tác dụng; -Shutdown có thể chỉ dừng engine, giữ backend cũ.
Chỉ dừng backend/process Docker đã xác minh khi VM Off rồi khởi động Desktop trong
đúng phiên Administrator. Hai scheduled task khôi phục tạm đã gỡ. Xem bàn giao/log;
không dùng Start/Restart SSH chưa kiểm chứng làm bằng chứng runtime đã phục hồi.
Khi cron bận, commit cờ worker trước và đợi, không kill request hoặc dùng nested
savepoint quanh ir.cron.write (_try_lock có thể rollback cả cursor).

**17/11/2026 22:35VN — runtime đã phục hồi, lịch Gemini đã triển khai:** người dùng
duyệt restart Docker dùng chung. Restart service chưa đủ, shutdown/start đúng
DockerDesktopVM đã phục hồi containerd; không đổi volume/image/VM config. Kim
Academy nội bộ/HTTPS/tunnel và Công dân số8079 HTTP200, hai DB healthy.
7file edu_session_review khớp hash/upgrade giữ17.0.2.3.5,100test dev đạt,16 bảng
nghiệp vụ giữ nguyên ngoài lịch chờ có receipt. Gemini3.8-flash/sync/Free Tier,
review_off_peak_only=True,00:30–05:30VN;5ready reports tới00:30 ngày18/11.
AI/video/Zalo và23cron phục hồi;38/104 mất phản hồi không được gửi lại.
Full backup validated/checksum: C:\KimAcademy\backups\ai-offpeak-recovery-20261117;
incoming ai-offpeak-release-20261117 có runtime-recovery-complete.json và nghiệm thu.
Incident cũ đã giải quyết; không dùng archive cũ chưa kiểm chứng để restore.
Chưa nghiệm thu inference đêm đầu, chưa QA trực quan/commit/push. Xem PROJECT_HANDOFF.
