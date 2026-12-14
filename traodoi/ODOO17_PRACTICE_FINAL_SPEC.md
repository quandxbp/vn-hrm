# KIM ACADEMY • Đặc tả tích hợp Odoo 17 và English Practice Hub

**12/12/2026 · Bản 2.1 · Chốt kỹ thuật phía Odoo, chờ xác nhận khả năng chuyển nguồn Hub · Chưa cho phép triển khai**

**Đầu mối thực hiện P0** là [KIM_PRACTICE_P0.md](KIM_PRACTICE_P0.md). Tài liệu này thay prompt vòng 2 và ưu tiên khi có khác biệt về bàn giao, công nghệ, API hay quy trình phát hành. Stack ở mục 2.2 được chọn làm chuẩn thử nghiệm. Hai bên chỉ mở lại quyết định khi có trở ngại cụ thể. Bước đầu bàn giao source qua một gói đã rà soát để phiên Hub cục bộ có thể tiếp quản.

## 1. Quyết định và phạm vi

**Chủ dự án đã chọn** hai ứng dụng, hai repository, hai database và quy trình phát hành riêng. Dùng Docker trên máy dev .105 và production .128 hiện có. Học viên hoặc phụ huynh mở link lớp, nhập mật khẩu chung, tìm và chọn tên con. Không tài khoản học viên, không PIN, không OTP, không yêu cầu SSO. Codex Practice Hub chủ động tạo chương trình, học liệu, loại bài và giao diện, có thể phát hành độc lập trong phạm vi Hub sau khi thiết lập quyền vận hành.

**Thay đổi so với bản 1.0.** Bỏ phương án chạy toàn bộ Hub trong addon `edu_practice`, giao diện QWeb tại /practice và mời Portal cho người học. Odoo chỉ thêm cầu nối `edu_practice_bridge`. Phiên lớp chứng minh quyền vào phòng, không xác minh cá nhân. Việc chọn tên không tạo quan hệ phụ huynh. Hai Codex cần xác nhận lại kiến trúc mới, framework, API và điều kiện triển khai. Thống nhất cũ về chủ hồ sơ, chương trình khác lớp, quy tắc bài thi, bảo toàn dữ liệu và thứ tự thí điểm vẫn áp dụng.

Căn cứ [phản hồi Odoo](ODOO17_INTEGRATION_RESPONSE.md), [phản hồi Hub v30 và phụ lục A](PRACTICE_HUB_INTEGRATION_RESPONSE.md), [hiện trạng dự án](../docs/PROJECT_HANDOFF.md). Odoo D: HEAD e74363f kèm thay đổi cục bộ. Hub báo đã kiểm tra c5270f444b262d6551d83415d297d5f95b52621a, 92 tệp, 7 migration, 6 bảng D1. Phía Odoo chưa trực tiếp xác nhận checkout Hub, dữ liệu thật, cấu hình đang chạy hoặc tài nguyên còn dư. Các domain, project, endpoint và công nghệ sau đây là đề xuất.

| Mục phản hồi Hub | Kết luận vòng này |
|---|---|
| 1–2 | Giữ Odoo Community và Compose hiện tại. Hub có stack riêng. Không cần cài Portal, Survey hoặc Slides cho luồng lớp. |
| 3–4 | Odoo sở hữu lớp và hồ sơ. Ứng viên Placement ở Hub, không tự tạo lead, hồ sơ hoặc buổi testing. |
| 5–7 | Thay xác thực người học bằng phiên phòng và tên tự chọn. Quản trị vẫn phải xác thực riêng. Quyền xem theo phân công hiện tại. |
| 8–12 | Hub sở hữu phiên bản đề, nháp, chấm, công bố, kế hoạch và tiến độ. Tách điểm luyện tập tự chọn khỏi điểm đã xác minh. |
| 13–14 | Tệp và frontend nằm tại Hub. Giữ UX v30, không chuyển vào filestore Odoo. |
| 15–16 | Chuyển D1 vào kho Hub. API máy chủ hai chiều theo từng nghiệp vụ, mỗi loại dữ liệu chỉ có một bên ghi chính. |
| 17–18 | Đo tải hai máy trước khi cấp hạn mức. Một Unit trước, Movers sau. Giữ Hub cũ cho phần chưa chuyển. |

## 2. Kiến trúc và quyền sở hữu

```mermaid
flowchart LR
    P[Học viên và phụ huynh] --> H[Practice Hub]
    G[Giáo vụ] --> O[Odoo và edu_practice_bridge]
    C[Codex Hub và người duyệt nội dung] --> H
    H -->|Đọc lớp và quyền theo phạm vi| O
    O -->|Đọc danh mục và điều khiển phòng| H
    H -->|Gửi kết quả qua hàng đợi| O
    H --> D[(PostgreSQL Hub và kho media riêng)]
    O --> R[(PostgreSQL Odoo)]
```

| Thành phần | Chủ quản và giới hạn |
|---|---|
| Odoo • vn-hrm | [Học viên](../custom-addons/edu_gvnn/models/edu_student.py#L15), [giáo viên](../custom-addons/edu_gvnn/models/edu_teacher.py#L20), [lớp](../custom-addons/edu_gvnn/models/edu_class.py#L14), trạng thái, phân công, quyền cấp phòng, gán chương trình theo thời gian, tab Kết quả luyện tập. Không chuyển quyền sửa mã Odoo cho Codex Hub. |
| Hub • repository riêng | Chương trình, 17 phòng nội dung v30, Unit, đề, câu hỏi, bài giao, tự luyện, Placement, tài nguyên, mật khẩu và phiên phòng, điểm chi tiết, báo cáo, giao diện và phát hành. Không truy cập DB, filestore, SSH quản trị hay repository Odoo. |
| Cầu nối Odoo | Phụ thuộc edu_gvnn, khai báo thêm đúng addon nếu kế thừa view. Cấp ID tích hợp ổn định, kiểm tra quyền, giữ danh mục tham chiếu và bản tóm tắt kết quả. Không truy vấn Hub khi mở hồ sơ học viên thông thường. |
| Bất biến | Không dùng tên, mã phòng, cookie, Zalo hoặc is_online làm khóa cá nhân. Không sửa thành viên lớp, lịch, điểm danh, thu hoàn, lương, video, nhận xét buổi học hoặc sổ gửi khi luyện tập. Mỗi học viên có thể ở nhiều lớp. |

### 2.1. Nội dung do Practice Hub phát triển

Codex Hub tạo nội dung từ yêu cầu, tài liệu được phép sử dụng hoặc mã sinh đề. Mỗi chương trình có ID ổn định, tên, mô tả, cấp độ, trạng thái và phiên bản. Soạn nháp → xem thử → kiểm tra đáp án, quyền tài nguyên và giao diện → duyệt theo chính sách → công bố hoặc ngừng giao mới. Phiên bản đã giao bất biến. Giữ phiên bản cũ cho các lượt đã mở.

Giáo vụ trên edu.class chọn nhiều chương trình đã công bố, có ngày hiệu lực và ngày kết thúc tùy chọn. Một chương trình dùng cho nhiều lớp. Chặn trùng khoảng cùng lớp và chương trình. Thêm bài, Flashcard, trò chơi hoặc dạng điểm mới không buộc sửa Odoo nếu giữ hợp đồng kết quả chung. Bài không có điểm chỉ báo tiến độ. Không tự gán chương trình mới cho tất cả lớp. Chương trình đã thu hồi vẫn giữ lịch sử.

### 2.2. Công nghệ đề xuất cho Hub

| Lớp | Chọn cho pilot | Lý do |
|---|---|---|
| Máy chủ | [Node.js 24 LTS](https://nodejs.org/en/about/previous-releases) + TypeScript + [Hono với Node adapter](https://hono.dev/docs/getting-started/nodejs) | Gần mô hình Request/Response của Worker. Giữ module .mjs dùng được. Thay điểm gắn D1, binding, lưu trữ và xác thực Sites bằng adapter riêng. |
| Trình duyệt | Vite, HTML/CSS và JavaScript hiện có, TypeScript cho phần mới | Giữ giao diện, hash router, tương tác âm thanh và bộ câu hỏi đã kiểm chứng. Chưa cần viết lại toàn bộ bằng React hoặc Next.js. Build tĩnh, phục vụ qua Hub. Tách mã đáp án khỏi bundle người học. |
| Dữ liệu | PostgreSQL riêng + Drizzle ORM và migration có phiên bản | Dùng giao dịch cho nộp bài, lịch sử điểm và hàng đợi. Kiểm tra lại kiểu ngày, JSON, null, ID và index khi chuyển D1. Không chạy thẳng SQL SQLite trên PostgreSQL. |
| Tác vụ và tệp | Bảng outbox trong DB Hub, vòng xử lý giới hạn đồng thời, volume media riêng | Không cần Redis ở pilot. Giữ tệp riêng tư sau kiểm tra quyền, hỗ trợ nghe tua. Mở rộng kho tương thích S3 khi có số đo. |
| Kiểm thử | Vitest, Playwright, OpenAPI 3.1 và mẫu JSON chung | So logic v30, giao diện mobile và tương thích giữa hai bản phát hành. |

### 2.3. Hợp đồng API v1 đề nghị

Chỉ backend gọi backend qua HTTPS. Mỗi chiều và mỗi môi trường có danh tính dịch vụ riêng, quyền tối thiểu theo thao tác và phạm vi, xoay vòng bí mật ngoài Git. Không đưa khóa dịch vụ, cookie Odoo hay token lịch ra trình duyệt. Ràng buộc lớp với phòng đã được cấp, kiểm tra quyền từng yêu cầu. Dùng mã theo dõi, giới hạn tốc độ, timeout, phân trang, log loại dữ liệu cá nhân. Đường dẫn dưới đây tương đối với `/api/practice/v1` tại bên phục vụ.

| Bên phục vụ | Phương thức và đường dẫn | Tác dụng |
|---|---|---|
| Hub | GET /programs | Odoo đọc danh mục công bố theo phiên bản, lưu bản gần nhất và giờ đồng bộ. |
| Hub | PUT /rooms/{room_ref} | Odoo gửi cấu hình mong muốn, class_ref, mã chương trình, khoảng hiệu lực, trạng thái và revision. Trả link, trạng thái áp dụng. Từ chối revision cũ. |
| Hub | POST /rooms/{room_ref}/rotate-password | Chỉ nhận thao tác Giáo vụ có quyền, trả mật khẩu mới một lần qua kênh bảo vệ, vô hiệu phiên cũ. Không ghi mật khẩu vào Odoo, chatter, URL hoặc log. |
| Odoo | GET /rooms/{room_ref}/roster | Chỉ trả thành viên hợp lệ của đúng phòng đã mở, mã tham chiếu bất kỳ không tuần tự, nhãn cần hiển thị, mã phân biệt và revision. Không xuất toàn bộ trường. |
| Odoo | GET /staff/me/classes và GET /staff/me/permissions | Chỉ khi có danh tính nhân viên đã liên kết và chứng thực. Xác định từ phiên cấp quyền giới hạn, không tin ID giáo viên tự khai. Chưa có liên kết thì từ chối. |
| Hub | GET /session/current | Nội bộ trình duyệt Hub. Trả phòng và lựa chọn hiện tại với nhãn self_selected. Không có API “học sinh đã đăng nhập” bên Odoo. |
| Odoo | POST /results và GET /results/{attempt_ref}/receipt | Nhận kết quả công bố hoặc điều chỉnh, đối chiếu biên nhận sau mất phản hồi. Không cho Hub ghi trực tiếp model học viên. |

**Hợp đồng tối thiểu.** Sự kiện gồm schema_version, event_id, attempt_ref, revision, trạng thái published/corrected/withdrawn, room_ref, class_ref, student_ref, roster_revision, identity_assurance, program_ref, program_version, tên chương trình, activity_ref, tên bài, completion, score và max_score có thể null, duration_seconds, submitted_at UTC, published_at và detail_ref. Không đưa đáp án, ghi âm, ghi chú hoặc mật khẩu vào sự kiện. Odoo dựng link chi tiết từ miền Hub cho phép và detail_ref. Hub phải xác thực lại nhân viên và kiểm tra quyền, không dùng link làm bằng chứng quyền.

**Đồng bộ.** Hub lưu kết quả cùng sự kiện gửi trong một giao dịch. Odoo kiểm tra phạm vi, mã đã cấp và tư cách ở phiên bản danh sách lúc làm. Chưa đủ chứng cứ thì chờ đối soát, không tự ghép. Khóa duy nhất nguồn + event_id, bản tổng hợp theo nguồn + attempt_ref. Lặp đúng nội dung trả biên nhận cũ, cùng mã khác nội dung báo xung đột. Revision cũ không ghi đè bản mới. Điểm sửa hoặc thu hồi giữ lịch sử. Tách tự luyện và lượt chính thức, không cộng các thang điểm khác nhau. Hiện lần đồng bộ gần nhất.

Timeout thì tra biên nhận trước khi gửi lại. 429/5xx thử lại có giãn cách và giới hạn, hết lượt đưa vào hàng chờ hỗ trợ. 401/403 dừng và cảnh báo, 409 đối soát, 422 cách ly. Khi Hub lỗi Odoo vẫn đọc bản tổng hợp. Khi Odoo lỗi Hub giữ nháp, nhận bài đang làm còn hiệu lực và chờ gửi, không mở mới nếu không xác nhận được quyền. Cấu hình chờ Hub xác nhận phải hiện “Đang đồng bộ”, không báo đã khóa khi chưa có biên nhận.

## 3. Phòng học, trải nghiệm và quyền

1. Giáo vụ bật phòng tại lớp, chọn chương trình, sao chép link dạng `/class/{room_ref}` và gửi thông tin vào nhóm lớp. Có nút khóa phòng, đổi mật khẩu và xem trạng thái. Không tự gửi Zalo. Khi không còn mật khẩu ban đầu, cấp lại thay vì đọc ngược.
2. Chưa nhập đúng mật khẩu thì không trả danh sách. Hub lưu hash theo [hướng dẫn OWASP về mật khẩu](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), đề xuất Argon2id. Giới hạn thử theo phòng và nguồn, phiên cookie riêng host có Secure, HttpOnly và SameSite, bảo vệ thao tác ghi. Không nhúng mật khẩu trong link.
3. Sau khi vào phòng, tìm tên Việt có dấu/không dấu, tên Anh, không phân biệt hoa thường. Thẻ tên Anh lớn, tên Việt dưới, avatar minh họa. Gợi ý theo từ khóa, giới hạn kết quả và không tải cả trường. Tên trùng dùng ký hiệu phân biệt do Giáo vụ cấp, không dùng số điện thoại/ngày sinh. Chọn và xác nhận một lần, không PIN.
4. Mã học viên do máy chủ tra trong danh sách của phòng. Đổi tên đang chọn phải xóa ngữ cảnh cũ. Không cho mở nháp cũ chỉ bằng chọn lại tên. Chỉ phục hồi nháp bằng đúng phiên được phép. Hiển thị phản hồi lượt vừa làm theo chính sách. Chặn xem lịch sử, liên hệ, bản ghi và điểm của người khác. Mật khẩu chung vẫn có rủi ro lộ tên trong lớp và chọn hộ. Gắn nhãn **Tự chọn tên** trên Odoo, không dùng làm điểm kiểm tra chính thức.
5. [Ràng buộc mã và tên ghép](../custom-addons/edu_gvnn/models/edu_student.py#L55) vẫn giữ. Hàng lịch sử trùng tên chưa ghép để Giáo vụ duyệt. Chuyển lớp, nghỉ hoặc thu hồi làm mất quyền mở bài ở lớp cũ, giữ lớp khác và lịch sử. Kiểm tra lại khi chọn, mở và nộp. Nếu quyền bị thu hồi giữa lượt thì giữ bài để đối soát, không tự công bố. Khóa phòng hoặc đổi mật khẩu phải vô hiệu phiên phòng sau khi Hub nhận thay đổi.
6. Nhân viên dùng đăng nhập riêng. Pilot có thể quản trị quyền lớp tại Odoo, quản trị nội dung bằng tài khoản Hub riêng. [Login Odoo](../custom-addons/vnpt_base/controllers/main.py#L19) và [quyền GVNN](../custom-addons/edu_gvnn/security/ir.model.access.csv) không tự tạo phiên Hub. Trước khi mở báo cáo liên hệ thống cần thống nhất chứng thực nhân viên, liên kết được duyệt với giáo viên và quyền theo lớp hiện tại. Không dùng chung tài khoản triển khai cho nghiệp vụ.

## 4. Hợp đồng xử lý bài làm

Các thao tác sau là hợp đồng nghiệp vụ nội bộ của Hub, chưa ấn định URL API. Dùng phiên cùng miền, kiểm tra yêu cầu thay đổi dữ liệu, giới hạn tần suất và kích thước. Phiên khách tách riêng, có hạn và ràng buộc lượt. Máy chủ kiểm tra phiên và lựa chọn trong lớp, giờ, đề, quyền và điểm.

| Thao tác | Điều kiện và kết quả |
|---|---|
| Mở lượt | Nhận ngữ cảnh bài và khóa yêu cầu. Kiểm tra số lần được làm, cố định đề và chính sách. Trả mã lượt, giờ máy chủ, hạn nếu có, revision và nội dung được xem. Gửi lại cùng yêu cầu nhận đúng lượt. Làm lại có chủ đích cần lượt mới. |
| Lưu nháp | Gửi thay đổi, revision kỳ vọng và mã yêu cầu. Trả revision, thời gian và trạng thái đã lưu. Hai máy ghi khác nhau phải tải lại khi xung đột. Hiển thị rõ phần chưa đồng bộ. |
| Nộp hoặc hết giờ | Một giao dịch khóa theo lượt, kiểm tra điều kiện từng bài, ghi kết quả và một biên nhận duy nhất. Cùng nội dung đã chốt trả biên nhận cũ, nội dung khác báo xung đột. Không nhận điểm do trình duyệt gửi. |
| Đọc trạng thái | Nếu mất phản hồi, truy vấn lượt/khóa yêu cầu trước khi thử lại. Trả trạng thái, revision, hạn, biên nhận và điểm được phép. Không có biên nhận thì chưa báo nộp thành công. |
| Chấm và công bố | Tách điểm máy và tay. Chấm lại lưu trước/sau, người, giờ và lý do. Công bố riêng theo revision. Sửa sau công bố phải duyệt và công bố lại, giữ bản cũ để đối chiếu. |

**Hạn giờ.** Tách thời hạn phiên kỹ thuật, thời lượng gợi ý và hạn nộp. Với Placement, đề xuất khóa sửa khi hết giờ, chỉ dùng đệm 90 giây để hoàn tất giao nhận dữ liệu đã được máy chủ ghi nhận trước hạn. Không tin đồng hồ máy khách. Nếu cần nhận thay đổi đến muộn như v30 phải duyệt rõ B7 vì hành vi có thể khác. Không áp dụng đệm chung. Nháp `kim-placement-v2` trong sessionStorage của Hub không chuyển được qua bản xuất D1.

**Tiến độ.** Tách đã nộp, chờ chấm, đủ câu, đạt chuẩn, trễ hạn, công bố. Một lượt có thể vừa trễ vừa chờ chấm. Báo cáo bài giao bắt đầu từ toàn bộ người được giao, kể cả người chưa làm. Báo cáo chương trình đếm mục bắt buộc đã hoàn tất duy nhất trên tổng mục của phiên bản kế hoạch. Không cộng EXTRA vào mẫu số mặc định. Tách điểm tốt nhất, gần nhất và chính thức. Thiếu kế hoạch, danh sách hoặc hạn lịch sử thì hiển thị chưa xác định.

**Placement.** Lưu phiên bản thông báo đồng ý, người và thời điểm cho lượt mới. Cho phép tìm nội bộ theo tên, trường, Zalo và trạng thái theo quyền. Không tự sinh lead. Sau chấm và duyệt chỉ tạo đề xuất, cho sửa/sao chép bản nháp “KIM ACADEMY đề xuất lớp [lớp] cho con [tên]. Ba/mẹ vui lòng phản hồi để trung tâm trao đổi lịch học và xác nhận đăng ký.” Không đưa điểm hay ghi chú nội bộ vào tin. Chỉ dùng mẫu xác nhận sau ghi danh thật.

## 5. Tiêu chuẩn tương đương v30

Giữ danh mục 17 phòng và số mục bắt buộc từng phòng theo §3 phản hồi Hub. Định danh gồm họ bài, chương trình, phạm vi, mã và phiên bản. Không gộp `first` nửa đầu với B2 First hoặc đồng nhất mã Placement với Listening. Giữ bài song ngữ, giải thích, dấu hiệu, làm lại, trò chơi, đường dẫn và khả năng tự luyện có quyền bên cạnh bài giao.

| Họ bài | Hành vi cần bảo toàn và ca đối chiếu |
|---|---|
| Unit / Grammar | Unit tối đa 10, từ vựng 20, first/second/all 24 lấy luân phiên. Ba đề mỗi chủ điểm ngữ pháp. Tách đáp án trước trộn. Hiện /10 một số lẻ, tốt nhất theo % làm tròn. Đúng 8 trên 10 chỉ trả lời 8 rồi đúng 7 trả lời đủ 10 → hoàn thành, tốt nhất 80%, gần nhất 70%. |
| EXTRA / Word Form | EXTRA chuẩn hóa NFKC, dấu nháy, phủ định, khoảng trắng và dấu theo markExtra. Word Form có tập đáp án riêng, NFKC, trim, chữ thường. “DON’T!” và “do not” tương đương ở EXTRA, không mặc định ở Word Form. Giữ 12 × 40 câu, trộn 20, luyện câu sai cục bộ, PDF theo trang và ngoại lệ drive-review. |
| Listening | Short so lựa chọn. Full theo gradeFullPaper, NFC, gạch ngang, khoảng trắng, biến thể và nhóm không thứ tự. A,B nhận B,A được 2 và B,B được 1. Không nộp trắng full. Chỉ full Starters/Movers/Flyers đổi khiên bằng làm tròn nửa lên 5 × đúng/tổng. 10/20 → 3 khiên. Giữ hình, màu, chữ, ghép, chỉ dẫn và câu lặp giữa các phần. |
| VSTEP | 50 câu đủ năm bậc A1–C1, mỗi bậc 5 đọc + 5 ngôn ngữ. Phải đủ câu. 45 phút gợi ý, phiên kỹ thuật v30 2 giờ. Dừng ở bậc đầu dưới 7/10. 7,7,6,10,10 → A2. 6 ngay bậc đầu → chưa xác định. Giữ mọi điểm bậc. |
| Placement | 18 lựa chọn, mỗi đề 40 mục. Phonics/Starters 39+1 trong 30 phút. Movers/Flyers/B2/school3–4 và 10–12 là 39+1 trong 45 phút. A2/B1/school5–9 là 37+3 trong 50 phút. IELTS 38+2 trong 80 phút. Giữ asReading, không gọi câu chuyển chữ là nghe thật. Viết và Nói riêng 0–5 nguyên hoặc trống. Không tự chia điểm Viết. |
| Gợi ý trình độ | Nhóm thường dưới 50% ôn nền, từ 50% đến dưới 80% phỏng vấn, còn lại thử cao hơn. Movers 19/20/31/32 trên 39 lần lượt ôn/phỏng vấn/phỏng vấn/thử cao. school* theo chủ điểm sai và phỏng vấn, IELTS đợi Viết/Nói. |
| Speaking / Phonics | Giữ 18 tranh, ghi âm/nghe lại, phương án khi thiếu micro hoặc nhận giọng. Độ khớp bản chép lời không phải điểm phát âm. Giữ bài nghe, ghép, chọn hình, điền, lặp lại và 16 Unit Global 1 sinh lúc build. Chưa mở lưu bản ghi tập trung. |

**Báo cáo.** Giữ điểm, số lượt, bài thiếu, 50 lượt gần nhất kèm phân trang, VSTEP, Placement và Listening. CSV Listening giữ nguyên 11 cột và thứ tự theo §5 Hub, UTF-8 BOM, thoát trường và ngăn công thức, không thêm khiên. Lọc lớp không phân biệt hoa thường, ngày Việt Nam từ đầu ngày đến trước ngày kế, sắp submitted rồi id giảm dần. Điểm /10 một số lẻ, giây làm tròn không âm. Hai lượt 16:59:59Z và 17:00:00Z cùng ngày UTC thuộc hai ngày Việt Nam.

**Giới hạn kho.** 30 tổ hợp ngắn × 5 câu mỗi cấp khác 15 trọn đề hiện liệt kê. Không nhân bản để bù 166 đề Cambridge hoặc 195 nếu tính IELTS. Starters 30 bộ kết hợp, khiên Đọc–Viết, FlipBuilder, KTCK1 Anh 6 và sáu MP3 Drive chưa đủ bằng chứng. Grammar Global 6 độc lập và kho giảng dạy ngoài pilot. Không coi các mục thiếu là lỗi di chuyển hoặc cam kết đã có.

## 6. Chuyển lịch sử D1 sang PostgreSQL riêng của Hub

Đích nhập là Hub mới. Odoo chỉ nhận kết quả tóm tắt thuộc phạm vi được duyệt qua API. Không nhập bảng D1 vào DB Odoo.

Chỉ nhận bốn bảng lượt. Loại `class_keys`, `unlock_attempts`, mã phòng, token, phiên và mật khẩu. Khóa duy nhất từng dòng là `(source_system, source_table, external_id)`. Mã nguồn v30 là mốc đối chiếu, không tự gán thành phiên bản đề quá khứ.

| Bảng D1 | Mapping được chấp nhận | Điều cấm suy diễn |
|---|---|---|
| attempts | Đọc **trực tiếp** name, grade, mode, level, title, school, birthDate, guardianZalo trong payload. Zalo giữ chuỗi. payload.result có points, max, scores L/V/R/G và recommendation. payload.review[] là câu máy, writtenReview[] là bài viết, xét writingPrompt/writingText cũ, speakingPrompt là đề nói. **writing, speaking, placement, note là cột ngoài JSON.** | Bỏ payload.profile. Không gán answered=40. Đếm submitted hợp lệ và response không trống riêng khi đủ cấu trúc. Thiếu thì chưa rõ. Không dựng lịch sử chấm, đồng ý, giờ bắt đầu, thứ tự hoặc lớp từ nhãn. Note nội bộ. |
| learning_attempts | class_id → chương trình. scope, unit, test_key → khóa tra phiên bản. Giữ points, total, answered và result.rows[] kèm giải thích nếu có. | student_id là UUID cookie, learner_key là tên chuẩn hóa. Không ghép danh tính. Thiếu answered chỉ xét đủ khi rows đủ total và mọi given có dữ liệu. |
| listening_attempts | Lưu academy_class tự khai, level, format, test_number, started, submitted. Short lấy rows, full lấy sections[] và vị trí rows trong phần. | Kiểm tra mặc định short từ migration 0006 với cấu trúc thực. Cách ly mâu thuẫn. Khiên là số tính hiển thị. |
| vstep_attempts | Giữ result.level có thể null, scores[] theo band và tổng points/total. | Không có câu trả lời chi tiết, không dựng câu sai. |

**Quy trình nhập thử và chuyển chính thức sau phê duyệt**

1. Nhận DDL và mẫu giả/ẩn danh nhất quán, kể cả JSON, văn bản tự do, tệp và URL. Chứng minh xuất nhất quán trước khi nhận bản thật qua kênh hạn chế. Ghi schema, thời điểm, số dòng/ID riêng, min/max giờ, hash hàng và lô. Không dùng CSV hay 50 lượt làm bản sao DB.
2. Kiểm tra ISO và múi giờ từng đời. Ba bảng ngoài Listening dùng created cho lúc nộp khi đủ bằng chứng. Lưu UTC, báo cáo Asia/Ho_Chi_Minh. Phân biệt null với 0. Phiên bản xác định, suy đoán và thiếu phải được phân loại riêng.
3. Chạy mô phỏng, sau đó thử trên bản cách ly qua bộ nhập Hub. Nhập danh mục/tệp → đề/kế hoạch → liên kết lớp đã duyệt → ứng viên/lượt → chi tiết và điểm → xác minh → công bố riêng. Tách ba trạng thái nhập, ghép danh tính và công bố. Hàng đã nhập chưa ghép vẫn bị ẩn.
4. Cùng khóa và hash thì bỏ qua. Hash thay đổi tạo bản nguồn mới để so, chặn ghi đè điểm đã duyệt. ID mất phải đối soát. Chạy lần hai không tăng số lượt. Mỗi ID thuộc đúng một nhóm đã nhập, chờ hoặc loại có lý do.
5. Chuyển theo phạm vi lớp/chương trình/đề đã xác định. Với Hub chưa phân biệt được lớp thật, chỉ chuyển trọn phạm vi định tuyến được hoặc dùng bài pilot riêng. Dừng mở lượt và sửa nguồn, chờ phiên đang làm cùng đệm nhận bài, giải quyết nháp rồi khóa toàn bộ ghi phạm vi đó. Nếu chưa khóa được thì chưa chuyển.
6. Ba bảng còn lại lấy phần tăng theo thời gian + ID có quét chồng và đối chiếu toàn bộ khóa/hash cuối. **Quét lại toàn bộ attempts** sau khóa, gồm bốn cột ngoài JSON vì PATCH không đổi created. Đối chiếu điểm, mẫu số, null, bậc, ngày và tệp. Chỉ mở ghi đích sau biên nhận đạt.
7. Quay lui bằng cách ngừng nhận lượt mới ở đích, giữ và đối soát các lượt phát sinh, xác nhận phạm vi ghi rồi mới mở lại Hub. Giữ bản sao DB, filestore và cấu hình đồng bộ. Diễn tập phục hồi cách ly, không khôi phục đè giao dịch quản lý phát sinh.

## 7. Bàn giao theo giai đoạn

Danh sách này là kiểm kê phía Hub tự quản lý. Phía Odoo chỉ cần hợp đồng API, dữ liệu mẫu và chứng cứ đối soát, không cần nhận toàn bộ source hoặc nội dung. Đường dẫn tính từ gốc Hub. Có thể giao một snapshot đã rà soát, sau đó chỉ bổ sung phần thiếu hoặc thay đổi kèm diff và SHA-256. Mỗi đợt cần danh mục phiên bản, nguồn sinh, đầu ra mẫu, quyền dùng và ca đối chiếu. Không gửi bí mật hay dữ liệu cá nhân qua chat.

| Đợt | Practice Hub cần giao | Điều kiện qua bước |
|---|---|---|
| P0 • Cố định nguồn (C1–C3) | Snapshot c5270f4, package.json, build.mjs, hub/build.mjs, hub/hub.mjs, src/server.js, drizzle/0000–0006, hướng dẫn build, DDL, danh mục mã và bốn mẫu giả. Cấu hình loại bí mật. | Odoo chốt mã dev gồm thay đổi chưa commit, kiểm tra module, tài khoản, lớp giả. Không yêu cầu lockfile, script deploy hoặc test chưa có trong Git. |
| P1 • Global 6 Unit 1 (C4b,d, C5–6) | Trong hub/data/ lấy course, secondary, grade6, grade6-vocabulary, grammar, grammar-bank, references, sources và các import liên quan (.mjs). Unit đã sinh, requiredPlan, assessmentKey, khóa chấm riêng, đề trước/sau trộn. Trong hub/web/ lấy index.html, hub.js, hub.css, hub-theme.css, hub-language.mjs, hub-unit-titles.mjs, hub-grammar-gloss.mjs, hub-stickers.mjs, hub-assessment.mjs, ảnh và ca điểm. | Một lớp, một giáo viên, các em chưa làm, làm thiếu và làm lại. Từ mật khẩu lớp và chọn tên đến điểm trên hồ sơ và báo cáo phải khớp. |
| P2 • Movers (C4a, C5–6) | src/bank.json, src/expansion.mjs, src/server.js, src/page.html, src/contact.html, ảnh src/, đầu ra ordered, asReading và writtenTask, mẫu ứng viên giả, điểm và tin. | 39+1 trong 45 phút, hết giờ, thi lại, thiếu liên hệ, tìm nội bộ, chấm tay, đề xuất và sao chép tin. Không ghi danh, tạo lead hay gửi thật. |
| P3a • Các phòng và đề còn lại | Bổ sung hub/data/primary, exams, grade6-games, grade6-review, semester-one, extra, extra-phonetics, speaking, phonics (.mjs), toàn bộ word-form/, hub/web/hub-voice.mjs, hub-speaking.mjs, hub-phonics.html và .mjs. PDF, tranh và bộ sinh. | So từng kế hoạch với §3 Hub, kiểm tra quyền micro, chế độ thiếu âm thanh, tự luyện và đường dẫn cũ. |
| P3b • Listening và VSTEP (C4c) | hub/data/listening.mjs, listening-bank.mjs, listening-questions.mjs, listening-full.mjs, listening-report.mjs, vstep.mjs, hub/web/hub-listening.mjs, hub-vstep.mjs, đề gốc, ZIP, tranh, MP3, biến thể khóa và CSV. | So §5, khả năng nghe/tua, quyền nguồn ngoài, khách, xuất báo cáo và ngưỡng tải đã duyệt. |
| P4 • Lịch sử và chuyển từng phạm vi | Schema các đời và mẫu ẩn danh trước, sau duyệt mới xuất thật, manifest, quy trình khóa ghi, bản chênh và quét cuối, bảng ánh xạ có bằng chứng nếu có. | Giáo vụ duyệt ghép mã. Hai bên đối soát từng lô theo §6, thử quay lui, chốt hướng truy cập cho người chưa chuyển. |

**C5 dùng chung.** Đối chiếu 30 đường dẫn, số byte và SHA-256 trong phụ lục A Hub khi nhận tệp, gồm 18 tranh, 3 PDF, 9 ảnh khác. hub/web/hub-learning.webp và src/exam-art.webp cùng hash, giữ cả hai tham chiếu. Yêu cầu danh sách URL ngoài, MIME thật, chủ sở hữu, giấy phép và thời hạn theo bài. Git chưa có MP3. File người dùng tự chọn và ghi âm chưa tải không có trong D1. Rà phiên bản và lọc thông tin nhạy cảm trước khi nhận hub-release-check.mjs, full-listening-check.mjs, listening-legacy-check.mjs, speaking-check.mjs nếu có.

## 8. Phiếu quyết định của chủ dự án

B2 đã chốt. Các lựa chọn khác cần duyệt trong giới hạn §1–3. Có thể phản hồi theo mã. Chấp nhận khuyến nghị vẫn cần điền lớp, thời hạn, người chịu trách nhiệm và các con số còn trống.

| Mã | Quyết định | Khuyến nghị và phần cần điền | Hạn chốt |
|---|---|---|---|
| B1 | Ai được luyện? | Theo lớp được cấp, cả offline và online. Duyệt riêng Placement công khai, khách Listening/VSTEP. | P1 và trước mỗi luồng khách |
| B2 | Cách vào lớp | **Đã chốt** link lớp + mật khẩu chung + chọn tên. Không tài khoản, PIN, OTP. | Đã chốt |
| B3 | Xem kết quả | Chỉ xem lượt vừa làm. Chốt thời hạn phiên và cách phân biệt trùng tên. Lịch sử cá nhân cần cơ chế xác minh riêng nếu mở sau này. | P1 |
| B4 | Ai duyệt? | Giáo viên chấm, Giáo vụ xác minh và đề xuất, Quản lý duyệt ngoại lệ. Chỉ định người công bố, xuất liên hệ, xử lý trùng tên và ghi danh. | P1–P2 |
| B5 | Có giữ chỗ? | P2 chỉ đề xuất. Giữ chỗ cần thời hạn. Ghi danh xác nhận riêng, không thu tự động. | P2 |
| B6 | Chuyển lớp hoặc nghỉ? | Theo §3. Chốt ngoại lệ hoàn tất đến hạn và quyền chấm của giáo viên cũ. | P1 |
| B7 | Điểm, số lượt và hạn? | Báo cáo nội bộ hiện tốt nhất, xem lỗi sau nộp. Kiểm tra dùng lượt duyệt, mở đáp án sau đóng. Điền số lượt, hạn, xử lý thiếu câu, rubric Viết/Nói, đệm 90 giây. | P1 theo Unit, P2 theo đề |
| B8 | Chuyển và lưu dữ liệu nào? | Ưu tiên điểm/lượt đã xác minh. Điền khoảng lịch sử, số tháng lưu ứng viên, nháp, bài, ghi âm, backup và người xử lý xóa. | Trước thu dữ liệu tương ứng và P4 |
| B9 | Kênh thông báo? | Giao diện Hub và Zalo nháp thủ công theo trạng thái. Chưa gửi tự động. | P2 |
| B10 | Phạm vi và quy mô? | Điền mã lớp Global 6, người phụ trách, lịch, sĩ số và số lớp đồng thời. Duyệt Movers vòng hai. Hai site độc lập ngoài pilot. | P0–P1 |
| B11 | Nội dung thiếu? | Chỉ định người duyệt sách/ảnh/audio. Chọn ẩn phần thiếu giọng Anh–Anh hay luyện chữ, ưu tiên sáu bài nghe, Starters 30 bộ và khiên Đọc–Viết. | Trước phát hành học liệu |

## 9. Điều kiện nghiệm thu và dừng

- **Trước Unit** cần chốt B1, B3, B4, B6, B7, B10, B8 và B11 theo dữ liệu dùng. Chỉ thử trên dev .105 đã kiểm tra đúng project, volume, neutralization, cron và gửi thật tắt. Dùng dữ liệu giả.
- **Đúng nghiệp vụ** khi toàn bộ ca chuẩn §5 trong phạm vi khớp, nộp đồng thời và hết giờ chỉ chốt một lần, mất mạng đọc lại đúng biên nhận, hai máy không ghi đè nháp, sửa đề không đổi bài đã giao, sửa điểm không làm lộ bản chưa duyệt.
- **Đúng quyền** khi thử hai con chung phụ huynh, hai lớp, trùng tên, chung máy, chuyển lớp, nghỉ/học lại và thu hồi. Không đọc chéo qua API, file, export hoặc cache. Kiểm tra desktop và 390 px, mật khẩu, đổi tên đang chọn, khóa lớp và liên kết cũ.
- **Không ảnh hưởng hệ thống** khi chênh lệch ngoài phạm vi bằng 0 ở lớp, lịch, khóa tuần/kỳ lương, điểm danh, thu/hoàn, số dư, video và sổ gửi. Giữ bằng chứng trước/sau từng đợt.
- **Đủ tải** khi đo nền và đỉnh mở/lưu/nộp tập trung, nghe tua, upload và CSV đồng thời với điểm danh. Ghi p95, lỗi, CPU/RAM, kết nối DB, hàng đợi và băng thông. Chốt ngưỡng bằng số sau đo và trước mở thật. Chưa có số đo để bảo đảm công suất.
- **Dừng chuyển** nếu còn sai điểm, mất/trùng lượt, lộ dữ liệu, tệp chưa có quyền, luồng chưa khóa được nguồn, thiếu đối soát hoặc chưa thử phục hồi. Giữ Hub phục vụ phần chưa chuyển. Không tắt toàn site sau một pilot.

## 10. Docker và phát hành độc lập trên máy hiện có

| Môi trường | Hub dự kiến | Hệ thống phải giữ nguyên |
|---|---|---|
| [Dev .105](../docs/DEV_SERVER_105.md) | dev-practice.kimacademy.uk • project kimpractice105 • DB practice_dev | kimacademydev105, dev.kimacademy.uk, dữ liệu trung hòa, không gửi thật |
| [Production .128](../docs/KIMACADEMY_SERVER_128.md) | practice.kimacademy.uk • project kimpractice128 • DB practice_prod | kimacademy128, kimacademy.uk, tiến trình video/AI, Zalo và hệ thống khác trên máy |

Các domain chưa xác minh. Đề nghị mỗi môi trường có thư mục, Compose, network, DB container, tài khoản DB, secrets, volume, backup và hostname/tunnel riêng. Hai container chính là app và postgres. Chỉ mở cổng web trên loopback đã kiểm tra trống cho tunnel, không publish DB. Không nối network Odoo, không mount source hoặc ổ dữ liệu Odoo. Dev chỉ gọi API dev với dữ liệu giả. Không đổi Compose, tunnel hay task hiện có trong đợt khảo sát.

**Quyền triển khai.** Hai repository có quy trình riêng. Codex Hub có thể tạo bản phát hành và kích hoạt pipeline dev/production của Hub trong phạm vi chủ dự án cấp, không cần Codex Odoo thao tác mỗi lần. Quản trị hạ tầng thiết lập trước một tác vụ phát hành giới hạn ở máy đích, cố định Compose do quản trị kiểm soát, chỉ nhận môi trường, image digest đã kiểm chứng từ registry cho phép và phiên bản. Không nhận câu lệnh, file Compose tùy ý hay đường dẫn mount từ repo Hub. Không cấp tài khoản Administrator, Docker socket hoặc quyền daemon toàn máy cho Codex Hub. Tách bí mật dev/prod và quyền trigger. [Docker mô tả phạm vi quyền daemon](https://docs.docker.com/engine/security/).

**Trình tự.** Build ở CI, kiểm tra hợp đồng v1 và bộ điểm, đưa image bất biến lên dev. Sau nghiệm thu, dùng cùng digest cho production. Trước migration sao lưu DB và media Hub, chỉ chạy migration Hub tương thích bản trước. Kiểm tra sức khỏe, mở phòng mẫu, nháp, biên nhận, hàng chờ và tình trạng Odoo. Lỗi thì dừng rollout, quay lại image đã đạt nếu schema tương thích, giữ lượt mới và outbox. Không restore đè dữ liệu mới. Thay đổi API phá tương thích cần v2 song song và hai bên cùng duyệt. Chỉ cập nhật nội dung trong hợp đồng hiện tại không cần nâng cấp addon.

**Giới hạn cách ly.** Tên project khác nhau vẫn dùng chung Docker Engine, CPU, RAM và đĩa. Sự cố engine có thể làm cả hai dừng. Runbook .128 từng ghi VM Linux 2 CPU/2 GB RAM, chưa xác nhận hiện tại. Đo tài nguyên VM Docker, dung lượng, I/O, tải Odoo và worker giờ cao điểm, xác định phần dự phòng trước khi cấp hạn mức app và DB. Áp [giới hạn tài nguyên Docker](https://docs.docker.com/engine/containers/resource_constraints/), giới hạn pool DB, ghi log có xoay vòng, kiểm tra giới hạn thực sự có hiệu lực. Không build trên .128, không restart Docker toàn máy, không dọn volume chung. Nếu không đủ dư địa hoặc chưa giới hạn được quyền, giữ Hub hiện tại và hoãn chuyển .128. Tách runtime/VPS là phương án dự phòng.

## 11. Đầu ra cần từ Codex Hub

Phản hồi bằng HUB_ACK.md trong KIM_PRACTICE_HANDOFF.zip theo mục 2 và 7 của tài liệu P0. Nếu không tạo được ZIP, báo phương án xuất khả dụng. Bàn giao nguồn một lần cho workspace Hub riêng của chủ dự án. Odoo chỉ cần đối chiếu mã liên quan và hợp đồng, không nhập source Hub vào vn-hrm. Không giao bí mật hoặc dữ liệu cá nhân thật. Chưa viết code, chạy migration hay triển khai.
