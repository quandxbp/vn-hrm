# Triển khai Kim Academy với Claude Code

Dùng file này khi làm việc trong repo `vn-hrm`. Nhánh dự án là `feature/edu-gvnn`, ứng dụng chạy Odoo 17 Community và PostgreSQL 15. Trước khi thao tác, đọc [AGENTS.md](../AGENTS.md) và mục liên quan trong [PROJECT_HANDOFF.md](PROJECT_HANDOFF.md).

## Chọn đúng môi trường

| | Dev .105 | Production .128 |
|---|---|---|
| Máy | `SRV105-QLDA`, `192.168.110.105` | `WIN-I5S839ADRT0`, `10.77.160.128` |
| Source | `C:\inetpub\wwwroot\vn-hrm` | `C:\KimAcademy\source` |
| Docker Compose | `compose.dev105.yml`, project `kimacademydev105` | `C:\KimAcademy\compose.production.yml`, project `kimacademy128` |
| Database | `kimacademy`, bản sao đã neutralize | `kimacademy`, dữ liệu thật |
| HTTPS | [dev.kimacademy.uk](https://dev.kimacademy.uk/web/login) | [kimacademy.uk](https://kimacademy.uk/web/login) |

- Đối chiếu hostname, thư mục, Docker project và DB trước mỗi thao tác. Cả hai DB cùng tên `kimacademy`. Công dân số là hệ thống riêng trên máy chủ.
- Từ .105, dùng alias SSH `kimacademy-production` để tới .128. Host key đã pin và private key nằm trong profile Administrator ngoài repo. Xem [hướng dẫn SSH .105](DEV_SERVER_105.md) và [fingerprint .128](KIMACADEMY_SERVER_128.md).
- Lấy `git status`, nhánh và SHA trên máy đích. Chọn đúng file tính năng đã duyệt và addon cần nâng cấp. Kiểm tra khác biệt trước khi đưa file sang, vì source đang chạy có thể chứa thay đổi ngoài HEAD. Giữ các thay đổi đang có trên máy đích.
- Đồng bộ commit qua Git hoặc bundle đã kiểm tra. Với bản vá chưa commit, dùng gói chỉ chứa các file liên quan, ghi SHA-256 của file trước và sau. Push Git và triển khai ứng dụng là hai thao tác riêng. `D:\Software\vn-hrm` là bản dùng để đối chiếu.
- Chỉ triển khai production khi người dùng yêu cầu rõ. Dùng đúng Compose của từng môi trường. Giữ DB, filestore, Zalo ledger và các secret ngoài Git.

## Session Review song ngữ

**Biên nhận 14/12/2026** — .128 chạy bản dịch tiếng Anh. D: có mã tương ứng, chưa push.
.105 có giao diện Notes nhưng chưa nhận phần dịch. Khi chuẩn bị bản phát hành từ .105,
đối chiếu các file dưới `custom-addons/edu_session_review/` với gói
`C:\KimAcademy\incoming\teacher-english-20261214\files.json` trên .128. So cả thay đổi sau ngày này.

| Tệp trong gói production | Vai trò |
|---|---|
| `models/__init__.py` | Nạp model bản dịch, giữ các import khác |
| `models/teacher_english.py` | Chữ ký nội dung, lưu bản dịch và tác vụ chạy nền |
| `models/public_schedule.py` | Kiểm tra quyền, chọn bản dịch và định dạng tiếng Anh |
| `data/cron.xml` | Khai báo tác vụ dịch, tắt mặc định khi cài |
| `tools/translate_review.py` | Dịch văn bản nội bộ, giữ nhãn, điểm và mốc dẫn chứng |

- Ở D: còn có `tests/test_public_review.py` để ghép cùng mã nguồn khi đồng bộ dev.
  File test không nằm trong gói production. Không chép nguyên addon hoặc dùng phiên bản
  manifest làm bằng chứng hai máy có mã giống nhau.
- Khi được giao đồng bộ .105, sao lưu rồi nâng cấp `edu_session_review` theo mục dev.
  Trên DB thử neutralized, dùng dữ liệu giả cho báo cáo có bản dịch, báo cáo mới hoặc
  vừa đổi nội dung, token sai và lịch công khai. Giữ cron tắt. Nếu cần thử mô hình,
  dùng câu mẫu theo [hướng dẫn runtime](REVIEW_WORKER_SHADOW.md#session-review-trên-lịch-riêng-giáo-viên--14122026).
- Trên .128, mô hình và thư viện nằm trong volume tại `/var/lib/odoo/vi-en-v1`.
  Bản sao Git không chứa runtime. Giữ cả bảng `edu_session_review_english` khi đối chiếu
  dữ liệu. Sau đợt phát hành có 24 cron cũ và 1 cron dịch. Luôn phục hồi theo danh sách
  thực tế trước từng đợt, không đặt cứng tổng số. Tệp JSON tạm đã xóa sau khi nhập thành công.
  Không chạy lại script nhập ban đầu hoặc gửi lại video để sửa bản dịch.

## Deploy dev .105

Chạy trên chính máy .105 hoặc qua phiên SSH đã xác minh. Đọc thêm [DEV_SERVER_105.md](DEV_SERVER_105.md) khi cần xử lý Docker hoặc tunnel.

```powershell
Set-Location -LiteralPath 'C:\inetpub\wwwroot\vn-hrm'
hostname
git -c safe.directory=C:/inetpub/wwwroot/vn-hrm status --short --branch
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\dev105\Dev-105.ps1 -Action Status
```

1. Đưa gói thay đổi đã đối chiếu vào source .105. Giữ bản gốc của các file sẽ thay để có thể quay lui.
2. Nếu thay model, view, quyền, dữ liệu module hoặc khai báo assets, nâng cấp đúng addon. Ví dụ thay riêng phần Kỳ lương trong `edu_gvnn`:

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\dev105\Dev-105.ps1 -Action Upgrade -Modules edu_gvnn
   ```

   Với nhiều addon, truyền danh sách phân cách bằng dấu phẩy, ví dụ `-Modules 'edu_gvnn,edu_session_review'`. Helper dừng web dev, sao lưu DB vào `artifacts\dev105-backups`, nâng cấp, áp lại cấu hình neutralize rồi bật web. Nếu helper lỗi, đọc log liên quan và xác nhận trạng thái trước khi thử lại.
3. Kiểm tra loopback và HTTPS. Kiểm tra đúng luồng vừa thay đổi, gồm vai trò có quyền và vai trò bị giới hạn nếu có sửa quyền. Với giao diện, thử desktop và 390 px. Với JavaScript, kiểm tra cú pháp **bundle thực tế** bằng `node --input-type=commonjs --check` qua stdin. Với báo cáo, mở xem trước và thử xuất PDF.

   ```powershell
   (Invoke-WebRequest 'http://127.0.0.1:8069/web/login' -UseBasicParsing -TimeoutSec 10).StatusCode
   (Invoke-WebRequest 'https://dev.kimacademy.uk/web/login' -UseBasicParsing -TimeoutSec 15).StatusCode
   ```

4. Xác nhận `database.is_neutralized=True`, cron và tích hợp gửi thật đang tắt. Dùng link giáo viên của dev và giữ mã link ngoài log. Đồng bộ DB từ production là công việc riêng, gồm cả filestore và neutralize trước khi mở web.

## Deploy production .128

Đọc [runbook .128](KIMACADEMY_SERVER_128.md) trước khi thay đổi. Từ .105, xác minh kết nối mà chưa sửa hệ thống:

```powershell
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes kimacademy-production hostname
```

SSH mặc định vào CMD. Dùng PowerShell `-EncodedCommand` cho lệnh ngắn, hoặc chuyển script `.ps1` vào thư mục staging rồi chạy `powershell.exe -NoProfile -NonInteractive -File` với đường dẫn đầy đủ. Dùng `Start-Process -WindowStyle Hidden -Wait -PassThru` và ghi stdout/stderr riêng cho lệnh Docker dài. Kiểm tra exit code sau mỗi bước.

### Chuẩn bị và sao lưu

1. Trên .128, tạo thư mục riêng cho lần phát hành trong `C:\KimAcademy\incoming\<release>` và `C:\KimAcademy\backups\<release>`. Giới hạn ACL cho Administrators và SYSTEM. Ghi SHA nền, phạm vi file, checksum và addon. Kiểm tra Docker, dung lượng trống và gói đã qua dev.
2. Ghi lại cờ AI, YouTube, Zalo và chính xác danh sách cron đang bật. Tạm ngưng nhận việc mới, rồi đợi các cron và tác vụ đang chạy tới checkpoint. Đối chiếu advisory locks trong DB `kimacademy`:

   ```sql
   SELECT classid, objid, count(*)
   FROM pg_locks
   WHERE locktype = 'advisory' AND granted
     AND (classid IN (87421, 87422, 87425, 87426) OR objid = 77318201)
   GROUP BY classid, objid;
   ```

   Chỉ tiếp tục khi các lock liên quan đã nhả và không còn yêu cầu mạng đang dở cần chờ. Giữ mã tác vụ, upload session, retry ledger và trạng thái `analysis_started`. Nếu lock chưa nhả, chẩn đoán và chờ an toàn.
3. Dừng riêng web `kimacademy128`. Sao lưu DB bằng `pg_dump -Fc`, filestore/volume Odoo, volume Zalo và các file source sẽ thay. Kiểm tra `pg_restore --list`, kiểm tra danh sách tệp trong archive và lưu checksum. Chụp checkpoint dữ liệu nghiệp vụ phù hợp với release, đặc biệt kỳ lương, điểm danh và hàng đợi khi có liên quan.

### Nâng cấp và nghiệm thu

4. Chỉ chép file trong gói đã duyệt vào `C:\KimAcademy\source\custom-addons`. So SHA-256 với bản gốc vừa kiểm tra trước khi chép và với gói sau khi chép.

   ```powershell
   Set-Location -LiteralPath 'C:\KimAcademy'
   $compose = @('compose', '-p', 'kimacademy128', '-f', 'C:\KimAcademy\compose.production.yml')
   docker @compose ps
   # Sau khi đã pause, chờ checkpoint và xác minh backup
   docker @compose run --rm --no-deps -T web odoo -d kimacademy -u edu_gvnn --stop-after-init --no-http --max-cron-threads=0
   ```

   Thay `edu_gvnn` bằng đúng addon trong release. Nếu gói cài một addon mới đã được duyệt, dùng `-i` cho addon đó. Kiểm tra log registry, view, dữ liệu và quyền trước khi bật lại web.
5. Khởi động riêng web, kiểm tra trang đăng nhập và luồng vừa deploy. Nếu đạt, phục hồi đúng cờ worker và danh sách cron đã lưu. Đối chiếu trạng thái khôi phục với biên nhận.

   ```powershell
   docker @compose up -d --no-deps web
   (Invoke-WebRequest 'http://127.0.0.1:8069/web/login' -UseBasicParsing -TimeoutSec 10).StatusCode
   (Invoke-WebRequest 'https://kimacademy.uk/web/login' -UseBasicParsing -TimeoutSec 20).StatusCode
   (Invoke-WebRequest 'http://127.0.0.1:18128/ready' -UseBasicParsing -TimeoutSec 5).StatusCode
   ```

6. Kết thúc khi có bằng chứng tính năng chạy đúng, dữ liệu nghiệp vụ khớp và worker đã phục hồi. Dùng test đọc hoặc mock cho Google, Gemini, YouTube và Zalo. Ghi biên nhận gồm môi trường, SHA, addon, kiểm tra đạt, giới hạn kiểm tra và đường dẫn backup/log.

### Khi deploy lỗi

- Nếu chưa thay source/DB, khởi động web hiện hành nếu đã dừng và khôi phục cờ/cron từ biên nhận.
- Nếu đã nâng cấp schema hoặc tạo view mới và web chưa nhận ghi mới, ưu tiên gói source và DB cùng checkpoint. Restore dump vào DB ứng viên, kiểm tra trước khi đổi tên DB, giữ DB lỗi để đối chiếu. Khôi phục filestore tương ứng nếu release đã thay dữ liệu tệp.
- Nếu production đã nhận ghi mới, xác định phần phát sinh và cách bảo toàn trước khi rollback. Không restore bản dev hoặc dump cũ đè production. Xem mục **Backup và rollback** trong [KIMACADEMY_SERVER_128.md](KIMACADEMY_SERVER_128.md).
