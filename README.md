# Kim Academy / vn-hrm

Ứng dụng Odoo 17 Community cho trung tâm tiếng Anh: quản lý giáo viên nước ngoài,
học viên, lịch học, điểm danh, học phí, lương; website Kim Academy; gửi lịch Zalo;
chuyển video Google Drive lên YouTube và nhận xét buổi học bằng Kim Worker/Gemini.
Practice Hub là ứng dụng riêng, kết nối qua addon cầu nối đang thử trên máy 1.

## Bắt đầu phiên làm việc mới

**Bàn giao cho Claude Code** — [CLAUDE.md](CLAUDE.md) tổng hợp tính năng, môi trường và việc còn mở.
Ngày 14/12/2026, phần dịch nhận xét giáo viên đã lên .128, chưa đồng bộ về .105.
Trước khi ghép code, xem [danh sách tệp cần đối chiếu](docs/DEPLOY_CLAUDE_CODE.md#session-review-song-ngữ).

1. Đọc [bàn giao ngắn và việc tiếp theo](docs/PROJECT_HANDOFF.md) và [quy tắc dự án](AGENTS.md).
2. Chọn [đúng tài liệu](docs/README.md) cho [dev .105](docs/DEV_SERVER_105.md), [production .128](docs/KIMACADEMY_SERVER_128.md) hoặc [Practice Hub](docs/PRACTICE_HUB.md).
3. Kiểm tra Git, đúng database và các worker trước khi sửa hoặc deploy. Không dựa vào
   số liệu trong các bản bàn giao cũ để quyết định gửi lại video/tin nhắn.

| Môi trường | Địa chỉ / vị trí | Database |
| --- | --- | --- |
| Production | https://kimacademy.uk; Windows `10.77.160.128`; `C:\KimAcademy\source` | `kimacademy` |
| Dev chính .105 | https://dev.kimacademy.uk · `C:\inetpub\wwwroot\vn-hrm` | `kimacademy` neutralized · `kimacademydev105` |
| Practice P1 trên máy 1 | Odoo 18071, Hub 13071 · `D:\Software\kim-academy-integration` | `practice_lab` và `practice_lab_hub` · dữ liệu giả |
| Dev D: để đối chiếu | http://localhost:8069; `D:\Software\vn-hrm` | `kimacademy`, bản sao **neutralized** |
| Git | `https://github.com/quandxbp/vn-hrm.git`, nhánh `feature/edu-gvnn` | Source, không chứa DB/filestore |

**07/11/2026:** đã migrate production từ `.105` sang `.128`, giữ domain và phiên bản
ứng dụng. Xem [vận hành trên .128](docs/KIMACADEMY_SERVER_128.md). Compose chạy thật là
`C:\KimAcademy\compose.production.yml`, project `kimacademy128`; không chạy Compose
gốc trong thư mục source. Trên .105 chỉ dùng môi trường dev riêng, giữ nguyên volume rollback.

Đọc [Kim Worker](docs/REVIEW_WORKER_SHADOW.md) trước khi xử lý nhận xét AI.
Giữ nguyên cấu hình và sổ yêu cầu đã gửi. Không tự phân tích lại hàng loạt.
Push Git và deploy Odoo là hai bước riêng.

## Bản đồ code

| Thư mục | Vai trò |
| --- | --- |
| `custom-addons/edu_gvnn` | Nghiệp vụ học viên, giáo viên, lớp, tuần, buổi học, điểm danh, học phí, lương, import/export; lịch giáo viên `/weekly-schedule` |
| `custom-addons/edu_video` | OAuth Drive/YouTube, tải/upload từng phần, ảnh bìa, playlist, worker và cache |
| `custom-addons/edu_session_review` | Hàng đợi Gemini, báo cáo và cảnh báo, dịch offline nhận xét cho lịch riêng giáo viên |
| `custom-addons/edu_review_shadow`, `services/review-worker` | Kim Worker, nhận xét học viên và đoạn dạy nổi bật |
| `custom-addons/edu_practice_bridge` | Cấp phòng, xác nhận danh sách lớp và ghi kết quả tự luyện P1 |
| `custom-addons/edu_zalo` | Cấu hình nhóm nhận, lịch gửi, biên nhận và cảnh báo vận hành Zalo |
| `services/zalo-bridge` | Dịch vụ Node/Zalo; volume riêng giữ phiên đăng nhập và sổ chống gửi trùng |
| `custom-addons/edu_landing` | Trang chủ, nội dung website, form tư vấn CRM, giao diện `/web/login` |
| `custom-addons/vnpt_hrm_dashboard` | Dashboard GVNN bằng OWL |
| `custom-addons/vnpt_base`, `custom-addons/muk_theme` | Nền dùng chung và theme backend |
| `config`, `docker-compose.yml` | Odoo, PostgreSQL 15, mount/volume; cấu hình phải kiểm tra theo môi trường |
| `deploy/windows`, `.github/workflows/deploy-windows.yml` | Bộ công cụ cũ, chưa áp dụng production .128; không tự bật auto-deploy |
| `scripts/gvnn_checks`, `scripts/ops` | Kiểm tra nghiệp vụ và công cụ đọc trạng thái vận hành |

Các thư mục `artifacts/`, `import_data/`, DB dump, OAuth JSON, `.env.zalo` và volume
là dữ liệu vận hành riêng, không đưa lên Git. Không chia sẻ token giáo viên, key Gemini
hay refresh token trong log/tài liệu.

## Chạy bản đối chiếu D: tại cổng 8069

Chỉ dùng lệnh dưới cho bản đối chiếu sau khi kiểm tra cấu hình và cô lập gửi thật. Với P1 dùng [Compose riêng của Integration](docs/PRACTICE_HUB.md).

```powershell
Set-Location 'D:\Software\vn-hrm'
docker compose up -d web db
docker compose ps
```

Mở `http://localhost:8069/web/login?db=kimacademy`. Nếu máy mới chưa có DB,
source không tự khôi phục dữ liệu: cần restore DB **và filestore** từ backup được cấp,
hoặc tạo một DB thử nghiệm riêng. Không dùng DB trống thay cho DB vận hành.
Giữ local neutralized và tắt gửi Zalo/upload/AI; kiểm tra trước khi khởi động bản sao.
Không mang credential production sang local để thử chức năng.

Compose hiện khởi động web với `-u vnpt_base`; restart web không tự upgrade tất cả addon
đã sửa. Thay model/view cần nâng cấp đúng module trên đúng DB; xem quy trình bàn giao.

## Tài liệu theo chức năng

- [Hiện trạng và việc tiếp theo](docs/PROJECT_HANDOFF.md)
- [SSH, Docker và deploy an toàn trên .128](docs/KIMACADEMY_SERVER_128.md)
- [Học phí](docs/TUITION_CONFIRMATION.md) · [Lương giáo viên](docs/TEACHER_PRICING.md)
- [Website và nội dung](docs/WEBSITE_HANDOFF.md), [nội dung trang chủ](docs/KIM_ACADEMY_NOI_DUNG_TRANG_CHU.md)
- [OAuth Google và video/YouTube](docs/VIDEO_AUTOMATION.md)
- [Nhận xét AI và lỗi đã xử lý](docs/SESSION_AI_REVIEW.md)
- [Lịch Zalo](docs/ZALO_SCHEDULE.md), [TLS và cơ chế phục hồi](docs/ZALO_TLS_COMPATIBILITY.md)
- [Danh mục và phạm vi tài liệu](docs/README.md)

Tra cứu biên nhận cũ trong [nhật ký](docs/PROJECT_HISTORY.md) khi cần đối soát.
