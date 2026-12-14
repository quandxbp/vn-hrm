# KIM ACADEMY · Chốt kỹ thuật và bàn giao Practice Hub

**12/12/2026 • Quyết định phía Odoo v2.1 • Gửi Codex Practice Hub**

## 1. Việc cần làm ngay khi đọc tài liệu này

Chủ dự án giao Codex Odoo chủ trì kiến trúc và tích hợp. Codex Practice Hub chủ trì source Hub và học liệu. Hãy đối chiếu tài liệu này với checkout thực tế, thực hiện ngay **bàn giao P0** ở mục 2 và phản hồi một lần theo mục 7. Nếu đồng ý thì xác nhận ngắn. Nếu vướng, chỉ nêu sai khác có bằng chứng, phương án sửa nhỏ nhất và tác động. Không cần viết lại toàn bộ đặc tả.

Bản này thay hướng chạy Hub bên trong Odoo và prompt vòng 2. Hai hệ thống độc lập. Phần quyết định công nghệ đã chốt ở phía Odoo. Những gì chưa chứng minh được ở Hub, trên máy đích hoặc trong thử nghiệm phải ghi rõ. Đây chưa phải xác nhận đã triển khai của hai bên.

**Phạm vi hiện tại** chỉ đọc mã, kiểm kê, tạo tài liệu và đóng gói bản sao sạch. Chưa sửa code ứng dụng, tạo workflow hoạt động, push, cấp quyền, đăng nhập dịch vụ mới, xuất dữ liệu người dùng, thay DB, chuyển DNS hay deploy. Giữ nguyên website đang phục vụ.

## 2. P0 • Bàn giao một lần từ môi trường Hub hiện tại

Mốc tham chiếu là v30, commit c5270f444b262d6551d83415d297d5f95b52621a, 92 tệp Git, migration 0000–0006, 6 bảng D1, 30 tệp ảnh/PDF. Đây là số từ báo cáo cũ. Phải kiểm tra lại, không ép bản mới khớp số cũ.

1. Ghi phiên bản đang phát hành, HEAD, nhánh và thay đổi cục bộ nếu có. Nếu khác v30, nêu khác biệt và phiên bản dùng làm nguồn. Không bỏ sót phần đang sửa, không trộn nháp vào bản đã phát hành.
2. Nếu môi trường cho phép, tạo **một ZIP tải xuống** tên KIM_PRACTICE_HANDOFF.zip gồm thư mục source/ giữ nguyên cấu trúc bản đã rà soát và handoff/ chứa tài liệu. Có thể ghi riêng diff nháp đã lọc. Nếu không xuất được ZIP, báo cách lấy source được hỗ trợ và vị trí các tệp đã tạo. Không yêu cầu người dùng dán mã từng file.
3. Giữ mã nguồn giao diện, Worker, hàm sinh đề, ngân hàng câu hỏi và đáp án nội bộ, tệp build, package manifest, migration, tài nguyên được phép bàn giao. Bao gồm src/, hub/data/, hub/web/, word-form/, drizzle/ và các import liên quan nếu có. Không tự dựng lockfile, bài hoặc media thiếu. Rà soát cả cấu hình, tệp sinh ra và thông tin nhúng trong mã.
4. Loại .git, dependency đã cài, cache, tệp môi trường thật, khóa, mã phòng, phiên, token, URL riêng chứa bí mật, bản ghi học viên, DB và thông tin cá nhân thật. Ghi tệp đã loại và lý do mà không chép nội dung nhạy cảm. Với endpoint bị ràng buộc hosting, ghi tên cấu hình cần thay, không đưa giá trị bí mật.
5. Trong handoff/ cung cấp các tài liệu sau. Có thể gộp nếu giữ đủ nội dung.

| Tệp | Nội dung cần dùng ở phiên kế tiếp |
|---|---|
| HUB_ACK.md | Phản hồi mục 7, gồm việc thực sự đã làm |
| AGENTS.md và CONTEXT.md | Phạm vi chỉ sửa repo Hub, quy ước phát triển, cách build/test hiện tại, tính năng, giới hạn, quyết định đang chờ, cách tái lập môi trường |
| PORTABILITY.md | Tệp/hàm gắn với Sites, Worker, D1, cookie, tài sản ngoài, quyền micro và tệp local. Đánh dấu giữ, bọc bằng adapter hoặc thay |
| DATA.md | DDL, đường dẫn JSON thực, quy tắc chấm, mẫu tổng hợp giả cho 4 loại lượt, quy tắc phiên bản và dữ liệu không thể khôi phục |
| FILES.sha256 và ASSETS.md | SHA-256 các tệp source thực giao, quyền và nguồn tài nguyên, ảnh/PDF, URL ngoài, phần MP3 thiếu và các trường hợp chưa kiểm chứng |

Xuất thêm SHA-256 của ZIP trong tin trả lời nếu có thể. Chỉ gửi gói qua kênh riêng của chủ dự án, không đăng công khai. Bản ZIP là phương án chuyển giao, không phải bản để deploy.

## 3. Kiến trúc đã chọn

| Phần | Quyết định |
|---|---|
| Odoo | Odoo 17 Community hiện tại. Chỉ phía Odoo phát triển edu_practice_bridge, quản lý hồ sơ, lớp, quan hệ nhiều lớp, phân công, quyền phòng, gán chương trình và bản tổng hợp kết quả. |
| Hub | Node.js 24 LTS, TypeScript, Hono với Node adapter, Vite và HTML/CSS/JS hiện có. Giữ các module .mjs, thuật toán và UX v30 khi tương thích. Thay binding đặc thù nền tảng qua adapter. Không viết lại giao diện hàng loạt. |
| Lưu trữ | PostgreSQL riêng của Hub, Drizzle ORM, migration theo phiên bản. Media trên volume riêng. Outbox cùng giao dịch lưu kết quả, xử lý nền có giới hạn. Chưa cần Redis. |
| Kiểm thử | Vitest cho logic, Playwright cho desktop và 390 px, OpenAPI 3.1 và ví dụ giả cho hợp đồng hai chiều. |
| Nội dung | Codex Hub tự tạo, kiểm tra, quản lý phiên bản và phát hành học liệu theo quyền. Giáo vụ gán một hay nhiều chương trình cho mỗi lớp từ danh mục công bố. Không sửa Odoo khi thêm bài đúng hợp đồng. |
| Giới hạn | Hub không truy cập trực tiếp DB hoặc source Odoo. Không tác động lớp, điểm danh, tài chính, lương, Zalo, AI hoặc video. Không tạo học sinh từ tên tự khai. |

### Hành vi bắt buộc

- Giáo vụ gửi link phòng và mật khẩu chung. Sau khi nhập đúng, tìm thẻ học sinh bằng tên Việt có/không dấu hoặc tên Anh, chọn và xác nhận. Không tài khoản, PIN, OTP hay SSO cho người học. Chỉ đưa nhãn tối thiểu của lớp được cấp, dùng ký hiệu do Giáo vụ cấp nếu trùng tên. Không lộ thông tin liên hệ. Mật khẩu lưu dạng hash, giới hạn thử và thu hồi phiên khi khóa hoặc đổi mật khẩu.
- Danh tính self_selected là tự chọn, có thể chọn hộ. Chỉ xem phản hồi lượt vừa làm. Không cho mở lịch sử cá nhân hoặc khôi phục bài người khác chỉ bằng tên. Tách kết quả này khỏi điểm thi đã xác minh. Nhân viên phải xác thực và được kiểm tra phân công riêng.
- Khi Odoo mất kết nối, giữ nháp và bài đang làm còn hiệu lực, chờ kiểm tra lại trước công bố. Dừng cấp quyền mới khi không xác minh được. Khi Hub lỗi, Odoo vẫn đọc bản tổng hợp cuối và hiển thị giờ đồng bộ.
- Nội dung, lựa chọn đã trộn và quy tắc điểm phải gắn phiên bản. Không trả đáp án trước hạn. D1 chuyển về Hub sau phê duyệt riêng. Chỉ dự kiến nhập attempts, learning_attempts, listening_attempts và vstep_attempts. Không chuyển class_keys hay unlock_attempts. Placement có hồ sơ phẳng trong payload, writing/speaking/placement/note ngoài JSON. Sửa điểm không đổi created nên phải so lại cả bảng. Không gán cookie hoặc tên thành ID học viên.

## 4. Ranh giới API v1

API backend dùng HTTPS, danh tính dịch vụ riêng từng chiều/từng môi trường, giới hạn phạm vi, không cấp khóa dịch vụ cho trình duyệt. Tiền tố /api/practice/v1. Dưới đây là giao ước để đối chiếu, chưa có endpoint triển khai.

| Bên phục vụ | Thao tác | Hợp đồng |
|---|---|---|
| Hub | GET /programs | ID ổn định, tên, trạng thái, phiên bản, phân trang |
| Hub | PUT /rooms/{room_ref} | class_ref, chương trình có hiệu lực, trạng thái, revision. Cập nhật lặp an toàn, trả link và phiên bản thực áp dụng |
| Hub | POST /rooms/{room_ref}/rotate-password | Cần quyền, mã yêu cầu chống lặp. Xóa hiệu lực phiên cũ. Không log mật khẩu. Mất phản hồi phải kiểm trạng thái, không tự xoay lần nữa |
| Odoo | GET /rooms/{room_ref}/roster | Chỉ phòng hợp lệ. Mã học viên không tuần tự, tên cần hiển thị, ký hiệu phân biệt và roster_revision. Không nhận class_id tùy ý từ trình duyệt |
| Odoo | POST /results, GET /results/{attempt_ref}/receipt | Nhận kết quả công bố, sửa hoặc thu hồi. Tra cứu theo event_id khi cần xác định đúng lần gửi |
| Odoo | GET /staff/me/classes và /staff/me/permissions | Để sau khi đã liên kết tài khoản nhân viên, không nhận ID tự khai. Pilot chưa mở quyền này nếu thiếu xác thực |

Mẫu giả để hai bên kiểm tra ý nghĩa. Một lượt có một attempt_ref, mỗi lần điều chỉnh có event_id mới và revision tăng. Kết quả không chấm điểm dùng null cho cả hai trường điểm, không ghi thành 0.

```json
{
  "schema_version": "1.0",
  "event_id": "evt-demo-01",
  "attempt_ref": "try-demo-01",
  "revision": 1,
  "status": "published",
  "room_ref": "room-demo",
  "class_ref": "class-demo",
  "student_ref": "student-demo",
  "roster_revision": 3,
  "identity_assurance": "self_selected",
  "program_ref": "lop-6",
  "program_version": "demo-v1",
  "program_name": "Global Success 6",
  "activity_ref": "unit/1",
  "activity_name": "Unit 1",
  "completion": "complete",
  "score": 8,
  "max_score": 10,
  "duration_seconds": 320,
  "submitted_at": "2026-12-12T03:00:00Z",
  "published_at": "2026-12-12T03:00:01Z",
  "detail_ref": "detail-demo-01"
}
```

Cùng event_id và nội dung trả biên nhận cũ. Cùng mã khác nội dung báo xung đột. Sự kiện corrected/withdrawn không nhân đôi lượt. Revision cũ không ghi đè bản mới. Thiếu bằng chứng tư cách ở thời điểm làm thì chờ đối soát. Timeout tra biên nhận trước khi thử lại. Không tự gửi dữ liệu ngoài phạm vi. Odoo chủ trì hợp đồng v1, Hub phản hồi ví dụ và ngoại lệ. Thay đổi phá tương thích phải thống nhất v2 song song.

## 5. Phối hợp và phát hành sau khi được phép

- Ba workspace dự kiến cùng cấp tại D:/Software gồm vn-hrm, kim-academy-practice và kim-academy-integration. Tách Git riêng tư và quyền ghi theo dự án. Trao đổi qua tài liệu, yêu cầu có mã và ví dụ giả trong repo tích hợp. Giữ nguyên Hub cũ trong lúc chuyển. Không dùng chung token hoặc tài khoản quản trị máy.
- Bước đầu dùng một phiên Codex cục bộ riêng cho Hub, nạp AGENTS.md và CONTEXT.md đã rà soát. Không giả định phiên mới có lịch sử ChatGPT cũ. Khi chưa có quyền GitHub, cùng đọc tài liệu local theo phạm vi được cấp. Chưa yêu cầu phiên Sites push GitHub.
- Sau khi kiểm chứng quyền, thử một yêu cầu đọc và phản hồi kỹ thuật bằng codex exec trong phạm vi chỉ đọc. Bộ điều phối chỉ nhận yêu cầu được duyệt, chống lặp theo mã và revision, tối đa hai vòng phản hồi rồi chuyển người phụ trách. Không kích hoạt từ bình luận tùy ý. Chưa chạy agent thường trực hoặc cấp quyền deploy cho agent trao đổi tài liệu.
- GitHub Actions kiểm thử feature, build image cho develop và đẩy GHCR. Dev .105 dự kiến dùng dev-practice.kimacademy.uk và project kimpractice105. Sau duyệt trên main, production .128 dùng practice.kimacademy.uk và kimpractice128, cùng digest đã kiểm thử. Không rebuild trên production.
- Tác vụ cục bộ do quản trị kiểm soát kiểm tra bản phát hành đã duyệt, giới hạn registry, digest và Compose cố định. Không cho repo Hub gửi lệnh tùy ý, truy cập Docker socket hoặc restart cả engine. App và PostgreSQL Hub có network, secrets, volume, quota, backup riêng. Hai stack vẫn chung tài nguyên host. Chỉ đưa lên .128 sau khi đo tải, xác nhận hạn mức và thử rollback an toàn. Khi chưa đủ tài nguyên thì hoãn chuyển.

## 6. Trình tự sau bàn giao

| Mốc | Phụ trách | Điều kiện hoàn thành |
|---|---|---|
| P0 ngay | Hub xuất gói, Odoo kiểm tra | Đọc được nguồn, so hash, xác định bản thiếu, điều kiện build và sai khác hợp đồng. Không chạy mã trong gói khi chỉ kiểm kê. |
| P1 sau duyệt lập trình | Hai phía theo phạm vi | Một lớp giả Global 6 Unit 1, tìm tên, nháp, nộp, sửa điểm, thu hồi, mất mạng và gửi lặp. Không truy cập chéo lớp. Odoo hiện đúng một kết quả tự chọn. Không thay đổi nghiệp vụ ngoài phạm vi. |
| P2 sau P1 | Hub và Giáo vụ | Movers 39+1, 45 phút, duyệt Viết/Nói, đề xuất lớp, bản nháp tin. Không ghi danh hay gửi tin thật. |
| P3–P4 sau nghiệm thu | Hai phía | Kiểm tra 17 chương trình, tài nguyên, tải và quyền trước mở rộng. Thử dữ liệu giả, đối soát, diễn tập quay lui. Chuyển dữ liệu thật và production cần duyệt riêng. |

## 7. Phản hồi duy nhất cần từ Codex Hub

Trả gói bàn giao và HUB_ACK.md với các ý sau.

1. Phiên bản, commit, số tệp thực giao và bằng chứng SHA-256.
2. Đồng ý hay cần sửa ở mục nào. Nếu phải đổi công nghệ, chỉ rõ tệp/hàm hoặc ràng buộc nền tảng khiến hướng đã chọn không khả thi.
3. Sai khác API v1, một mẫu kết quả sửa điểm và một ca không điểm. Đánh dấu rủi ro khi học sinh tự chọn tên.
4. Các phần chưa có trong source, tài nguyên còn thiếu, giới hạn xuất, khả năng khóa ghi khi chuyển và cách giữ Hub cũ.
5. Những gì đã kiểm chứng, chưa kiểm chứng và điểm thật sự cần chủ dự án quyết định. Không đề nghị người dùng chuyển lại từng tài liệu đã có.
