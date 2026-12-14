# Làm việc trực tiếp trên .105 bằng VS Code và Codex

Môi trường phát triển mới ngày **10/11/2026**, tách khỏi production .128 và
Công dân số Gateway trên .105. Source được chép cả thay đổi chưa commit từ máy D:.
Đọc thêm [PROJECT_HANDOFF.md](PROJECT_HANDOFF.md) và [AGENTS.md](../AGENTS.md).

| Thành phần | Trên .105 |
| --- | --- |
| Máy / tài khoản | `192.168.110.105`, `SRV105-QLDA\Administrator` |
| Workspace VS Code | `C:\inetpub\wwwroot\vn-hrm` |
| Nhánh Git | `feature/edu-gvnn`, nền HEAD `e74363f810b3e0aff89ea7b0e385bad4087b4f41` ngày 09/12/2026 |
| Odoo dev / DB | `http://localhost:8069`, `kimacademy` neutralized |
| Compose / project | `compose.dev105.yml` / `kimacademydev105` |
| Volume | `kimacademydev105_db-data`, `kimacademydev105_web-data` |
| Cổng xem thử | Service `preview`, chỉ chuyển TCP localhost:8069 tới web; không chứa credential/data |
| Images | `kimacademy-dev105-odoo:20261110`, `kimacademy-dev105-postgres:20261110` |
| Runtime riêng, Git bỏ qua | `.env.dev105`, `config.dev105\odoo.conf` |
| Gói dựng môi trường / log | `C:\ProgramData\KimAcademySourceCopies\dev-setup-20261110` |

## Truy cập dev qua HTTPS

[dev.kimacademy.uk](https://dev.kimacademy.uk/web/login) trỏ qua Cloudflare Tunnel
`kimacademy-dev105` tới `http://127.0.0.1:8069` trên .105. Từ 09/12/2026, ứng dụng
Access `dev` có chính sách `Kim Academy Dev 105 - Public access` (Bypass, Include
Everyone) và route đã tắt `Protect with Access`. Trang công khai mở qua HTTPS không
cần OTP. Trang quản trị dùng đăng nhập Odoo. Link chỉnh sửa của giáo viên vẫn cần mã
riêng.

Task Windows `KimAcademyDev105Tunnel` chạy lúc máy khởi động. Token connector nằm trong
`C:\ProgramData\KimAcademyDev105Tunnel\tunnel.token`, chỉ SYSTEM và Administrators
có quyền. Cổng kiểm tra connector là `http://127.0.0.1:48105/ready`. Thao tác
Start/Stop Odoo dev vẫn dùng `scripts\dev105\Dev-105.ps1` như trước.

Kiểm tra ngày 09/12/2026 qua HTTPS ẩn danh: `/web/login` và lịch xem theo tên giáo
viên trả HTTP 200, `/web` về trang login Odoo và link chỉnh sửa sai trả 403. Muốn
bật lại OTP, gỡ Bypass khỏi ứng dụng `dev`, khôi phục `Protect with Access` cho route
với team và AUD của ứng dụng. Chính sách Allow `Kim Academy Dev 105` vẫn còn.

Ngày 20/11/2026 đã kiểm tra connector và Odoo dev trả 200 tại loopback. Yêu cầu
HTTPS chưa xác thực đến `/`, `/web/login` và `/weekly-schedule` đều chuyển đến
Cloudflare Access. Trang Access có nút gửi mã email. Chưa kiểm tra đăng nhập bằng
mã của người dùng. Biên nhận ở `artifacts/dev105-domain-20261120/result.txt`.

Ngày 30/11/2026 đã đặt `web.base.url` thành `https://dev.kimacademy.uk` và giữ
`web.base.url.freeze=True`. Cả link lịch công khai và link chỉnh sửa của giáo viên
dùng domain dev. Script `scripts/dev105/neutralize.sql` giữ cấu hình này khi nâng cấp.
Tại thời điểm đó, Cloudflare Access trả HTTP 302 cho yêu cầu chưa xác thực.

Cùng ngày, web dev đã nhận cả mã chỉnh sửa hiện tại (43 ký tự URL-safe) và mã
cũ (64 ký tự hex) của bản sao DB. Đã kiểm tra cả sáu link cũ trả HTTP 200 tại
origin dev và link có mã sai trả HTTP 403. Giữ mã đã cấp trong DB.

## Bắt đầu phiên mới

Đã nghiệm thu: 320 buổi và mọi bảng nghiệp vụ khớp local, 27 attachment đạt checksum,
web login/lịch giáo viên trả 200, task Stop/Start đạt, JS check PASS. Extension
Codex **26.1021.22027**, CLI đi kèm **0.164.0-alpha.11.1** chạy được trên .105.
Ngày 10/11/2026, theo yêu cầu người dùng, đã chuyển phiên ChatGPT từ máy D: qua SSH đã xác minh; Codex login status trên .105 báo Logged in using ChatGPT. Chưa gửi tác vụ model hoặc xác minh chat trong UI.

1. Mở VS Code bằng tài khoản Administrator và **Open Folder** đúng workspace trên.
2. Mở biểu tượng Codex, đăng nhập tài khoản ChatGPT của bạn. Không copy auth.json,
   token, cookie hoặc private key từ máy D:. Extension đã được cài riêng trên .105.
3. Trong chat mới gửi:

   > Đọc AGENTS.md, README.md, docs/PROJECT_HANDOFF.md và docs/DEV_SERVER_105.md.
   > Tôi đang làm trên .105, workspace C:\inetpub\wwwroot\vn-hrm. Đây là bản dev
   > kimacademydev105, DB neutralized. Kiểm tra Git và Docker trước khi sửa, giữ
   > tích hợp gửi thật tắt. Chỉ deploy production khi tôi yêu cầu.

Codex đọc hướng dẫn trong repo để tiếp nối hiện trạng; không giả định lịch sử chat,
plugin, đăng nhập và quyền trên máy D: tự chuyển sang đây. Giữ chế độ quyền mặc
định/phạm vi workspace, xử lý yêu cầu thiết lập Windows sandbox trong UI nếu có;
không tắt sandbox hoặc đặt quyền toàn máy chỉ để bỏ qua lỗi môi trường.

Tài liệu chính thức: [Codex trong IDE](https://learn.chatgpt.com/docs/codex/ide),
[Windows sandbox](https://learn.chatgpt.com/docs/windows/windows-sandbox).

## Chạy và chỉnh code

Trong VS Code dùng **Terminal → Run Task**:

Nếu Docker Desktop chưa chạy sau khi đăng nhập Windows, mở Docker Desktop trước.
Không tạo Scheduled Task tự bật bản dev hoặc thay cơ chế startup của Gateway.

- **Dev105: Start Odoo**: kiểm tra DB neutralized rồi chạy web, cron threads=0.
- **Dev105: Stop Odoo**: dừng riêng web/db của project dev.
- **Dev105: Status**: trạng thái đúng project.

Hoặc terminal PowerShell tại workspace:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\dev105\Dev-105.ps1 -Action Start
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\dev105\Dev-105.ps1 -Action Status
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\dev105\Dev-105.ps1 -Action Upgrade -Modules edu_gvnn,edu_video,edu_session_review
```

Sửa model/view phải upgrade đúng addon; helper backup DB trong
`artifacts\dev105-backups` trước upgrade và tắt lại tích hợp trước chạy web.
Không cần cài Python/Odoo trực tiếp vào Windows: Python chạy trong container.
Node/npm host là tùy chọn, chưa phải điều kiện để dùng extension Codex hoặc Odoo.
Chạy kiểm tra JS đơn giản bằng Node có sẵn trong VS Code nếu chưa cài Node host:
`powershell -NoProfile -ExecutionPolicy Bypass -File scripts\dev105\Run-JsCheck.ps1`.
Config Odoo phải nạp cả `/mnt/extra-addons/muk_theme` vì các addon MuK nằm trong
thư mục con; không uninstall module để che log thiếu đường dẫn source.

Không dùng `docker compose up` mặc định trong repo: file gốc có cấu hình và volume
khác. Không dùng `down -v`, không chạm project Công dân số hay dữ liệu rollback.
Web và DB ở mạng dev internal. Do Engine 20.10 không publish cổng của mạng này,
service preview làm relay TCP cố định tới Odoo và chỉ publish loopback; không có
app config/data trên relay, không phải HTTP proxy cho địa chỉ tùy ý. Không có Zalo bridge. Google,
Gemini, SMTP/Zalo credential bị xóa, cron tắt. Không đăng nhập lại Google/Zalo,
nhập API key hoặc bật worker gửi thật trên DB dev để thử giao diện.

DB và filestore dev lấy từ bản sao production .128 ngày 09/12/2026. Bản sao đã tắt
tích hợp gửi thật và tạo lại link lịch riêng cho 7 giáo viên trên domain dev.
Tài khoản Odoo lấy từ bản sao DB. Đăng nhập Odoo khác đăng nhập ChatGPT/Codex.
Xem đường dẫn bản sao lưu và biên nhận trong [bàn giao project](PROJECT_HANDOFF.md).
Chưa xác minh chat/model trong UI; login status đã nhận ChatGPT. File auth chỉ ở profile Administrator ngoài repo, ACL chỉ Administrator và SYSTEM. Không sao chép hoặc chia sẻ credential nếu không được người dùng yêu cầu.

## Git và production

Lịch sử Git đã khôi phục từ bundle local, giữ nguyên source đã copy và các thay đổi
chưa commit. Git origin là `https://github.com/quandxbp/vn-hrm.git`; không tự merge,
commit hoặc push khi dựng máy. Git có thể báo `config/odoo.conf`/`.DS_Store` bị xóa
vì các file runtime/cache này không nằm trong bản copy source. Không stage toàn repo.

Trước commit, kiểm tra Git identity của chính bạn; nếu chưa có hãy cấu hình
`git config user.name` và `git config user.email` trong repo. Trước push bạn cần
đăng nhập GitHub trên máy này. Không sao chép danh tính tác giả hoặc credential
của máy khác. Kiểm tra remote/branch, giữ file chứa dữ liệu/secret ngoài Git.

Production vẫn là `Administrator@10.77.160.128`, repo `C:\KimAcademy\source`,
Compose project `kimacademy128`. **Đã cấp SSH từ .105 sang .128 ngày 10/11/2026**
theo yêu cầu người dùng. Từ nay .105 là workspace phát triển chính; bản D: giữ để
đối chiếu, không đồng bộ đè .105 khi người dùng đang sửa trên đó.

Trong terminal .105:

```powershell
ssh kimacademy-production hostname
ssh kimacademy-production whoami
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\dev105\Test-ProductionSsh.ps1
```

Hoặc VS Code **Terminal → Run Task → Dev105: Check production SSH (read-only)**.
Alias nằm trong `C:\Users\Administrator\.ssh\config`, trỏ tới
Administrator@10.77.160.128; key riêng `id_ed25519_kimacademy128` chỉ ở .105,
không passphrase để dùng BatchMode, ACL chỉ tài khoản sở hữu và SYSTEM. Known hosts
riêng `known_hosts_kimacademy128`, StrictHostKeyChecking=yes; không ForwardAgent.
Fingerprint server: `SHA256:cp2o3MbZU+1FFTf68A4jghfAjcHtG01sft+eTe9/Gyc`.

Public key có comment `kimacademy-dev105-20261110`, fingerprint
`SHA256:J/U6maeaQq/W7jqBRjTkMqJDh70+EJcCg1xP9/njeIc`, đã thêm vào
`C:\ProgramData\ssh\administrators_authorized_keys` trên .128, giữ nguyên key cũ
và ACL. Key tắt agent/port/X11 forwarding nhưng cho phép lệnh SSH và SCP/SFTP.
Đây là quyền tài khoản Windows **Administrator**, không phải tài khoản giới hạn
riêng một addon. Đã thử SSH/SCP .105→.128, đọc được repo/Docker, HTTPS 200;
không deploy/restart/upgrade ứng dụng trong lần cấp key.

Backup trước cấp key và receipt: `C:\KimAcademy\backups\dev105-ssh-20261110`.
Muốn thu hồi chỉ xóa đúng dòng public key có comment/fingerprint trên sau backup,
không thay cả file hoặc gỡ key quản trị khác. Không đưa key private/auth vào Git.
Chỉ deploy khi người dùng yêu cầu và theo quy trình backup/pause/checkpoint trong
[KIMACADEMY_SERVER_128.md](KIMACADEMY_SERVER_128.md); SSH hoạt động không có nghĩa là
được bỏ qua kiểm tra working tree, tác vụ đang chạy hoặc phục hồi cờ sau deploy.
