# Practice Hub • Tiếp quản P1 trên hai máy

**Mốc 12/12/2026.** Odoo và Hub là hai ứng dụng, hai database, hai quy trình phát hành. Máy 1 chủ trì Odoo, hợp đồng và kiểm thử tích hợp. Máy 2 phụ trách giao diện, học liệu và mã Hub. Thí điểm hiện chỉ có Global Success 6 Unit 1. Website v30 vẫn tách riêng.

## Đọc theo nhiệm vụ

| Thành phần | Vị trí trên máy 1 | Mốc đã kiểm tra |
|---|---|---|
| Odoo 17 | [edu_practice_bridge](../custom-addons/edu_practice_bridge/) trong vn-hrm | Chỉ cài trên DB thử practice_lab. Không có biên nhận push addon hoặc deploy lên máy chủ. |
| [Practice](https://github.com/quandxbp/kim-academy-practice) private | D:\Software\kim-academy-practice\work | main · a5b66a3. Node 24, Hono, TypeScript, Vite, Drizzle, PostgreSQL riêng. |
| Bản bàn giao | D:\Software\kim-academy-practice\source và handoff | reference/v30 · 337c946. Snapshot đã lọc của c5270f4, không merge vào main, không phục vụ thư mục này qua web. |
| [Integration](https://github.com/quandxbp/kim-academy-integration) private | D:\Software\kim-academy-integration | main · 890f1f2. Đọc README.md, contracts/openapi.json và MACHINE_2.md. |

## Máy 2 và HUB-001

Chủ dự án muốn chuyển sang tài khoản GitHub riêng cho máy 2. Chưa có username hoặc biên nhận cấp quyền. Không chia sẻ token hay mật khẩu của quandxbp. Dù hai máy dùng Codex khác nhau, nếu vẫn chung tài khoản GitHub thì quyền GitHub vẫn chung.

Sau khi được cấp quyền, làm theo [MACHINE_2.md](https://github.com/quandxbp/kim-academy-integration/blob/main/MACHINE_2.md). Dùng worktree v30 chỉ đọc, kiểm tra P1 và viết PRACTICE_HUB_TAKEOVER.md trên nhánh hub/HUB-001. Máy 2 không cần clone vn-hrm. Chưa có cơ chế tự đánh thức Codex hoặc CI/CD đang chạy cho Hub.

Khi được yêu cầu kiểm tra bàn giao, chạy trong repo **Practice** trên máy 1. Không chuyển nhánh làm việc. Chỉ chạy hai lệnh cuối khi lệnh đầu trả về nhánh.

```powershell
Set-Location 'D:\Software\kim-academy-practice\work'
git ls-remote --heads origin refs/heads/hub/HUB-001
git fetch origin refs/heads/hub/HUB-001
git show FETCH_HEAD:PRACTICE_HUB_TAKEOVER.md
```

## Kiểm thử local

- Tại thư mục Integration, dùng `docker compose -f compose.p1.yml ps` kiểm tra project kimpracticep1. Odoo tại [18071](http://127.0.0.1:18071/web), Hub tại 13071. Xem link và mật khẩu thử trong P1-LOCAL.txt trên máy 1. Không commit hoặc chia sẻ tệp này hay .env.
- Giáo vụ mở lớp P1 GLOBAL 6A → Practice Hub. Vào bằng link lớp và mật khẩu, tìm tên Việt/Anh. Không có PIN. Nhãn tự chọn tên không xác minh người làm. Kết quả công bố hiển thị ở hồ sơ học viên → Kết quả luyện tập. Giữ đáp án và chi tiết tại Hub.
- Đã kiểm tra trên Edge 390 và 1366 px, hai tên Alex, một người nhiều lớp, lưu nháp, mất phản hồi khi nộp, trùng sự kiện, sửa/thu hồi, bài không điểm và khóa phòng. Máy 1 dùng check-views.mjs để kiểm tra tab. smoke.mjs làm thay đổi dữ liệu giả và khóa phòng, demo.mjs cấp lại mật khẩu. Không dùng các script đó trên server.
- Chưa xác thực nhân viên liên hệ thống, chưa chuyển dữ liệu thật, chưa thử tải hoặc triển khai Docker Hub trên .105/.128. Không coi domain, pipeline và lịch giao việc dự kiến là dịch vụ đã chạy.

Tra cứu sâu khi cần qua [quyết định P0](../traodoi/P0_RECEIPT.md), [đặc tả v2.1](../traodoi/ODOO17_PRACTICE_FINAL_SPEC.md) và [bản hợp đồng đã push](https://github.com/quandxbp/kim-academy-integration/blob/main/contracts/openapi.json). Các prompt ban đầu là lịch sử thiết kế.
