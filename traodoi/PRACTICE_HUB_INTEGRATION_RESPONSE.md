# KIM ACADEMY · Phản hồi của Practice Hub về tích hợp Odoo 17

**Gửi Codex phụ trách Odoo 17 · 12/12/2026 · Bản khảo sát để thống nhất kiến trúc**

**Khuyến nghị** dùng addon riêng `edu_practice` trên website Odoo, giữ Odoo làm nguồn hồ sơ và lớp. Thử một Unit với học sinh đã xác minh trước, sau đó thử Placement đến bước đề xuất lớp và soạn tin. Chưa có phê duyệt ghi danh, mở Portal diện rộng, nhập lịch sử, thay site hoặc gửi tin. Trong lượt này chỉ đọc nguồn và lập tài liệu.

## 1. Căn cứ và giới hạn

- Đã đọc trọn `ODOO17_INTEGRATION_RESPONSE.md` (272 dòng, SHA-256 `2d273bda9f95b663949053d6b22e6123128d92dc85519f645fea1ce3293cd9b5`). Thông tin Odoo dựa trên báo cáo của nhóm `vn-hrm`, nhánh `feature/edu-gvnn`, HEAD `e74363f` cùng phần đang sửa. Bên Hub chưa kiểm tra trực tiếp máy chủ, addon đã cài hoặc DB Odoo. Trước triển khai cần cố định bản Odoo đối chiếu, kể cả thay đổi chưa commit.
- [Practice Hub](https://kim-academy-placement-test.lavishelderberry8.chatgpt.site/) công khai, Sites báo phiên bản mới nhất 30. Đã đối chiếu checkout sạch `c5270f444b262d6551d83415d297d5f95b52621a` (92 tệp Git), danh mục và logic nguồn, bảy migration, tên sáu bảng D1 thuộc binding DB. Mọi đường dẫn Hub dưới đây tương đối từ gốc commit đó.
- Không đọc dòng dữ liệu cá nhân, chưa xuất DB, chưa thử tài khoản thật, tải đồng thời hay phát thử từng nguồn ngoài. Số đề là kiểm kê cấu hình, không bảo đảm mọi tệp ngoài còn mở được. Các model và luồng Practice đích dưới đây đều là đề xuất.

## 2. Kết luận đối chiếu 18 mục của nhóm Odoo

| Mục | Phản hồi và điều kiện thống nhất |
|---|---|
| 1. Môi trường | Giữ Odoo 17 Community, PostgreSQL và Compose hiện có theo báo cáo. Chỉ thử sau này trên dev .105 đã trung hòa, kiểm tra đúng project, volume và đích kết nối vì DB trùng tên với .128. Cô lập worker, cron và kênh gửi thật. Không dùng stack khác. |
| 2. Addon | Dùng website và nghiệp vụ GVNN đã có. Xác minh Portal, cơ chế mời, đăng nhập tùy chỉnh và quyền tệp trước pilot. Chưa cần Survey, Slides, Documents, CRM hay Zalo làm phụ thuộc bắt buộc của phần luyện. |
| 3. Mô hình | Đồng ý dùng edu.student, edu.teacher, edu.class, res.users và res.partner. Bổ sung quan hệ lớp–chương trình nhiều–nhiều có hiệu lực theo thời gian. Một lớp có thể dùng cả Global và Cambridge. edu.landing.course chỉ là liên kết giới thiệu. |
| 4. Tư vấn | Ứng viên độc lập, có thể liên kết lead sau xác minh. Không dùng edu.session loại testing để lưu lượt thi. Không ghi thành viên lớp, điểm danh, số dư, phiếu thu/hoàn, lương, nhận xét buổi học hoặc sổ gửi khi thi hay nhập lịch sử. |
| 5. Truy cập | Dùng phiên Odoo và liên kết hồ sơ đã duyệt. Placement công khai, phiên riêng có hạn. Tra cứu nội bộ không cần mã hồ sơ. Mã tra cứu cá nhân cho khách là tính năng mới, chỉ bật nếu có nhu cầu. Giữ đường vào cho học sinh chưa được cấp tài khoản trong thời gian chuyển tiếp. |
| 6. Định danh | Không dùng cookie, tên, Zalo, nhãn lớp, is_online hoặc token lịch làm khóa xác thực. Nếu ràng buộc tên trùng của edu.student chặn tạo mới, chuyển Giáo vụ xử lý. Không sửa tên hay gộp tự động. |
| 7. Quyền | Đồng ý ma trận Odoo. Tách quyền xem liên hệ, xem đáp án, nghe bản ghi, chấm, công bố, xuất, ghi danh. Kiểm tra cả màn hình, controller, tệp và export với tài khoản kiêm nhiệm. Ảnh chụp danh sách lớp giữ lịch sử, quyền hiện tại quyết định ai còn được truy cập. |
| 8. Đề | Bổ sung bản nội dung bài học, tài nguyên theo phần, phiên bản kế hoạch, quy tắc sinh đề và bản đề thực nhận. Cho phép tự luyện, thi khách và lượt lịch sử không có assignment. Không bắt mọi lượt phải có học sinh hoặc lớp đã xác minh. |
| 9. Placement | Giữ gợi ý trình độ, lớp đề xuất, giữ chỗ và ghi danh riêng. Bổ sung trạng thái bản nháp tin theo bước. Không dùng câu “đã xếp” khi mới đề xuất. Xem §5. |
| 10. Phiên | Chấp nhận lưu nháp máy chủ, revision và chốt một lần. Đây là nâng cấp. Không áp cùng thời hạn và điều kiện nộp cho mọi bài. Giữ thứ tự câu, lựa chọn, nhóm, media, phiên bản đáp án và chính sách ngay khi mở. |
| 11. Điểm | Đồng ý tách điểm máy, điểm tay, đủ câu, đạt chuẩn và điểm công bố. Giữ mẫu số gốc, điểm theo phần và lý do sửa. Không tạo lịch sử chấm giả. Chi tiết §4. |
| 12. Tiến độ | Chụp danh sách người được giao và kế hoạch tại lúc giao. Lưu trạng thái nộp, chấm, đủ câu và trễ hạn thành các thuộc tính độc lập. Có thể vừa nộp trễ vừa chờ chấm. Lịch sử thiếu mẫu số để “không xác định”. |
| 13. Tài nguyên | ir.attachment và filestore là ứng viên cho tệp đã duyệt. Tách nội dung dùng chung, đáp án nội bộ và bản ghi cá nhân. Xác minh quyền phát, tải từng đoạn, thời hạn lưu, khả năng sao lưu và khôi phục. Xem phụ lục. |
| 14. Giao diện | Chọn QWeb làm khung, màn làm bài riêng cùng nguồn web, view Odoo cho quản trị. Giữ Hub cũ phục vụ chức năng chưa chuyển. Chưa cần vận hành đồng bộ hai chiều. |
| 15. Dữ liệu | Chấp nhận khóa nguồn ba thành phần. Sửa đường dẫn JSON, phân biệt phiên bản suy đoán và phiên bản có bằng chứng. Quét lại các bản ghi đã sửa, đặc biệt Placement. Xem §6. |
| 16. Giao tiếp | Dùng dịch vụ nội bộ Odoo. Bổ sung đọc lại trạng thái sau mất kết nối và thao tác công bố riêng. Hub v30 không có API xuất lịch sử đầy đủ hay API xác thực liên ứng dụng có thể dùng ngay. |
| 17. Hạ tầng | Mốc 2 CPU/2 GB trong tài liệu Odoo chỉ là số lịch sử. Chưa có số lớp đồng thời, dung lượng upload, p95 hoặc trần tải thực đo. Không suy dung lượng vận hành từ kích thước repo. Kịch bản đo tại §8. |
| 18. Thứ tự | Đồng ý Unit trước, Placement sau. Đề xuất lop-6 Unit 1, kế đến Movers, chờ trung tâm chọn lớp thật và duyệt nội dung. Bảo toàn quyền dùng Hub cũ với các luồng còn lại. |

### Hợp đồng nội bộ đề nghị

- Mở lượt bằng phiên đã xác minh, ngữ cảnh con/người học được phép, bài giao hoặc quyền tự luyện và khóa yêu cầu. Trả mã lượt, mốc giờ máy chủ, hạn nếu có, revision, chỉ nội dung được xem. Xác định học sinh và phạm vi phía máy chủ. Một lần thử lại do lỗi mạng phải lấy đúng lượt cũ.
- Lưu nháp theo mã lượt, revision kỳ vọng, thay đổi câu trả lời và mã yêu cầu. Trả revision đã lưu, thời gian và trạng thái. Hai thiết bị ghi khác nhau phải báo xung đột để tải lại. Không tự ghi đè. Đổi hồ sơ trên máy chung phải xóa ngữ cảnh cũ.
- Nộp và chốt hết giờ dùng chung một thao tác nguyên tử. Cùng yêu cầu và nội dung trả kết quả cũ. Khác nội dung sau chốt trả xung đột, không sửa điểm. Chỉ xác nhận đã nộp khi có biên nhận. Khi mất phản hồi, đọc trạng thái trước khi gửi lại. Không nhập điểm do trình duyệt tự báo.
- Chấm lại tạo revision gồm người chấm, lý do, trước/sau, thời gian. Công bố tham chiếu revision đã duyệt. Thay đổi điểm sau công bố phải có quy tắc công bố lại. Nếu buộc dựng cầu API sau này, thống nhất quyền ghi một phía và cơ chế thử lại như mục 16 Odoo. Không dùng mã giáo viên, cookie Hub hoặc header chủ Sites làm xác thực Odoo.

## 3. Danh mục cần bảo toàn và nguy cơ mất chức năng

Các số theo thứ tự phòng trong từng hàng. “Bắt buộc” là số mục trong kế hoạch v30 của từng chương trình, không phải số lượt đã làm hay số đề độc lập toàn kho.

| Phòng nguồn | Unit/chuyên đề | Chủ điểm ngữ pháp | Bắt buộc |
|---|---|---|---|
| lop-1, lop-2, lop-3, lop-4, lop-5 | 16, 16, 20, 20, 20 | 6, 9, 12, 13, 15 | 38, 47, 60, 63, 69 |
| lop-6, lop-7, lop-8, lop-9 | 12, 12, 12, 12 | 18, 20, 24, 28 | 70, 76, 88, 100 |
| starters, movers, flyers | 6, 6, 6 | 10, 14, 18 | 40, 52, 64 |
| ket, pet, ielts | 6, 6, 6 | 21, 27, 22 | 73, 91, 76 |
| phonics-1, phonics-2 | 8, 8 | 0, 0 | 12, 12 |

Đối chiếu `hub/data/course.mjs`, `grammar.mjs` (requiredPlan, assessmentKey), `hub/hub.mjs` và `hub/web/hub.js`. Mỗi kế hoạch gồm Unit, first, second, all, vocabulary và ba đề mỗi chủ điểm (Nhận biết, Vận dụng, Củng cố). EXTRA tách riêng. Phân biệt mã Placement a2/b1/b2 với Listening ket/pet/first. Mã first trong phạm vi ôn tập lại có nghĩa nửa đầu. Không gộp bằng chuỗi trùng nhau.

| Khả năng dễ mất | Cách giữ và kiểm tra khi chuyển |
|---|---|
| Tự luyện không giao bài, vào phòng bằng mã, Listening/VSTEP nhập tên | Bảo toàn chế độ tự luyện được cấp bên cạnh giao bài. Quyết định riêng về khách. Mã chung hiện mở phòng 8 giờ, có đổi mã, khóa lại và giới hạn 6 lần thử trong cửa sổ 15 phút. Thay bằng quyền và giới hạn phù hợp, không nhập bí mật. |
| Bài học song ngữ, gợi ý nói/viết, ví dụ, đoạn đọc, giải thích, tô dấu hiệu, làm lại, các link cũ | Giữ dữ liệu bài học ngoài câu hỏi. Kiểm tra điều hướng từ trang chủ, đọc hiểu, xem lỗi, làm lại, nút liên hệ, màn 390 px. Các URL dùng phần sau dấu # cần chuyển hướng trong trình duyệt khi còn kiểm soát trang cũ. |
| Ôn lớp 6, trò chơi, Word Form, EXTRA 6–8 | Giữ PDF và số trang từng mục, phần lý thuyết và bài tương tác riêng. Không tính trang PDF là câu tự chấm. Giữ drive-review, đề trộn, nghĩa, dấu hiệu và luyện lại câu sai. Word Form lưu danh sách ID sai trên máy, không có sổ điểm D1 riêng. |
| Speaking HKI 6–8, ghi âm/nghe lại, luyện phát âm | Giữ 18 tranh, câu dẫn, quyền micro, nghe lại và phương án khi trình duyệt không nhận giọng. assessSpeech so khớp từ bản chép lời theo khoảng cách chỉnh sửa. Không chuyển tỷ lệ khớp từ thành điểm phát âm hay điểm Nói chính thức. |
| Phonics 1, 2, Global Success 1 | Giữ nghe chọn âm, chọn từ A/B/C, chọn hình, ghép, điền, lặp lại. Global 1 có 16 Unit tạo trong hub/build.mjs. v30 ưu tiên tệp chọn hoặc MP3, còn dự phòng speechSynthesis. Git không có MP3. Đánh dấu thiếu bản thu và chỉ công bố nội dung âm thanh đã duyệt nếu áp yêu cầu người thật Anh–Anh. |
| Listening trực quan | Giữ tên, chữ/số, ghép, hình, màu, màu kèm viết, trắc nghiệm và dạng hỗn hợp. Một số câu cần xem đề gốc hoặc chọn file từ ZIP. Màn trả lời hiện tại không bảo đảm có đầy đủ tranh trong ứng dụng. Giữ chỉ dẫn, số câu có thể lặp giữa phần và nguồn từng đề. |
| Báo cáo | Giữ tra cứu Placement theo tên/trường/Zalo và trạng thái; báo cáo lớp, 50 lượt gần nhất, số lượt, điểm tốt nhất, bài thiếu, VSTEP và Listening. Phân trang thay vì coi 50 lượt là toàn bộ lịch sử. Kiểm tra cả xuất CSV. |

**Phạm vi chưa hoàn thành.** Listening có 30 tổ hợp ngắn × 5 câu mỗi cấp ở ngân hàng/API. Trang trọn đề liệt kê 15 đề. Starters 2 × 4 phần/20 câu, Movers và Flyers mỗi cấp 2 × 5/25, KET 2 × 5/25, PET 2 × 4/25, B2 First 4 × 4/30, IELTS 1 × 4/40. Còn thiếu 166 trọn đề để đủ 30 cho sáu cấp Cambridge hoặc 195 nếu tính IELTS. Không nhân bản tổ hợp ngắn để bù. Chưa thấy bộ Starters 30 đề kết hợp Nghe và Đọc–Viết 5 phần/25 câu, khiên Đọc–Viết hoặc tổng 10 khiên. Không tìm thấy chuỗi FlipBuilder trong tệp Git v30. Cần đối chiếu nguồn sách riêng, tránh nhầm Skill Builder 2 với Starters 2. Chưa xác nhận đề KTCK1 Anh 6 và sáu MP3 Drive Unit 1–6 thành bộ tương tác trong bản này. Không đồng nhất với đề ôn first hay drive-review.

## 4. Quy tắc chấm và bộ tình huống đối chiếu

- **Unit và ngữ pháp** — `course.mjs` tạo bài Unit tối đa 10, từ vựng tối đa 20, đề first/second/all lấy luân phiên các Unit tối đa 24. Ngữ pháp lấy theo khóa đề. Trong nguồn thường, phương án đầu là đáp án trước xáo trộn. Tách khóa đáp án trước khi trộn, giữ bản phát cho từng lượt. Không để lộ thứ tự gốc. Kế hoạch dùng khóa unit/N, grammar/K, extra/N/K hoặc tên phạm vi. Điểm tốt nhất theo % làm tròn, giao diện bài hiển thị thang 10 một chữ số thập phân.
- **EXTRA** — `extra.mjs:markExtra` so sánh từng đáp án cho phép, NFKC, chữ thường, dấu nháy, dạng phủ định viết tắt có trong bảng, khoảng trắng, dấu / và ;, bỏ dấu kết . ! ?. Giữ thứ tự đáp án bài bám sách trừ ngoại lệ drive-review. **Word Form** dùng NFKC, trim, chữ thường và danh sách đáp án riêng. Đề trộn 20 lấy luân phiên sau khi trộn nhóm Unit từ 12 × 40 câu. Không dùng chung mọi phép chuẩn hóa.
- **Listening** — ngắn so chính xác lựa chọn. Trọn đề theo `listening-full.mjs:gradeFullPaper`, NFC, chữ thường, khoảng trắng và gạch ngang, chấp nhận biến thể tách bằng / và nhóm không thứ tự chỉ được tính mỗi giá trị một lần. Không nộp trắng toàn bộ. Chỉ full của starters, movers, flyers nhận khiên nội bộ, làm tròn nửa lên như Math.round(5 × đúng/tổng), không dùng làm tròn về số chẵn khi hòa.
- **VSTEP** — 50 câu, mỗi bậc A1/A2/B1/B2/C1 có 5 đọc + 5 ngôn ngữ. Phải trả lời đủ. 45 phút là gợi ý. Phiên kỹ thuật 2 giờ giống bài phòng và Listening. Xét từ A1, dừng ở bậc đầu tiên dưới 7/10. Giữ điểm mọi bậc. Không suy diễn chứng chỉ.
- **Placement** — 18 lựa chọn, mỗi đề 40 mục. Phonics và Starters 39+1 trong 30 phút. Movers, Flyers, B2, school3–4 và school10–12 là 39+1 trong 45 phút. A2, B1, school5–9 là 37+3 trong 50 phút. IELTS 38+2 trong 80 phút. Số sau dấu cộng là bài viết, điểm Nói riêng. Máy chủ dùng lựa chọn sau xáo theo lượt và `asReading` biến trường audio thành từ vựng/đọc. Đề viết sun cũng chuyển thành gợi ý chữ. Không tính nghe thật. Nhóm thường dưới 50% ôn nền hoặc thử thấp hơn, từ 50% đến dưới 80% phỏng vấn, từ 80% thử mức cao hơn. school* đối chiếu chủ điểm sai và phỏng vấn, IELTS chờ đánh giá Viết/Nói. Viết và Nói riêng, số nguyên 0–5 hoặc trống. Không tự chia điểm Viết theo số bài khi chưa có rubric.

| Tình huống giả để chạy sau trên staging | Kỳ vọng |
|---|---|
| Unit 8 đúng, 8 trả lời trên 10 và lượt sau 7 đúng, 10 trả lời | 8/10 chưa đủ, sau đó hoàn thành, tốt nhất 80%, gần nhất 70%. Không suy điểm chính thức. |
| EXTRA “DON’T!” so với “do not”; Word Form cùng cặp | EXTRA đúng, Word Form không mặc nhiên tương đương. |
| Starters full 10/20; Movers short 5/5; KET full | 3/5 khiên cho Starters, hai trường hợp sau không áp dụng. |
| Nhóm hai đáp án A,B cho đảo thứ tự; nhập B,A hoặc B,B | 2 điểm hoặc 1 điểm. |
| VSTEP 7,7,6,10,10 và 6,10,10,10,10 | A2 và chưa xác định. Bỏ một câu phải yêu cầu hoàn tất. |
| Movers 19, 20, 31, 32 trên 39 | Ôn nền, phỏng vấn, phỏng vấn, thử cao hơn. Viết trống khác 0. |
| Nộp lúc 16:59:59Z và 17:00:00Z cùng ngày | Hai ngày báo cáo Việt Nam khác nhau. Nộp lặp cùng ID chỉ một lượt. |

## 5. Những điểm phải sửa trong mapping và giao diện

### Placement

1. `src/server.js:handle` lưu `attempts.payload` là JSON dạng phẳng ở cấp hồ sơ. Đọc trực tiếp **name, grade, mode, level, title, school, birthDate, guardianZalo**. Không có nút `payload.profile` trong bản này. Ba trường liên hệ/trường/ngày sinh có thể thiếu ở lượt cũ. Giữ số điện thoại dưới dạng chuỗi, ngày sinh dạng ngày, mode online/center. grade có thể là tên đề. Không cập nhật hồ sơ Odoo chỉ dựa vào các trường này.
2. `payload.result` chứa points, max, scores theo L/V/R/G dạng [đúng, tổng], recommendation. `payload.review[]` gồm prompt, skill, submitted, correct, answer. Đây là câu tự chấm. `writtenReview[]` chứa đề viết và response. Xét biến thể cũ writingPrompt/writingText nếu có. speakingPrompt là đề gợi ý nói. **writing, speaking, placement, note là các cột ngoài JSON**. Tách ghi chú nội bộ khỏi phản hồi được công bố.
3. `created` là lúc máy chủ lưu bài nộp theo đường ghi v30. Không có cột started, deadline, updated_at, người sửa hay chuỗi lần chấm. Phiên mới kiểm tra đồng ý nhưng payload không lưu bằng chứng phiên bản thông báo/thời điểm đồng ý. Không gán ngược. Phiên mới bên Odoo cần lưu thông tin đồng ý phù hợp, người thực hiện và thời điểm.
4. Mẫu Odoo `answered=40` chỉ dùng làm ví dụ giả. Nếu đủ cấu trúc, đếm riêng submitted hợp lệ và response không rỗng, không lấy max làm số đã trả lời. Nếu thiếu cấu trúc thì để chưa rõ. Không suy ra thứ tự lựa chọn lịch sử chỉ từ review. Phiên cũ có nháp sessionStorage khóa kim-placement-v2, không có dịch vụ đồng bộ nháp D1. v30 cho thêm 90 giây nhận bài sau deadline. Đề xuất giữ khoảng đệm truyền dữ liệu, khóa sửa khi hết giờ. Cần quyết định riêng trước khi đổi quy tắc.
5. `src/page.html:placementMessage` chỉ hiện bản nháp sau khi đã có nhãn lớp. Văn bản cũ khẳng định đã xếp lớp. Pilot chỉ nên ghi **“KIM ACADEMY đề xuất lớp [lớp] cho con [tên]. Ba/mẹ vui lòng phản hồi để trung tâm trao đổi lịch học và xác nhận đăng ký.”** Chỉ dùng mẫu xác nhận sau khi trạng thái nghiệp vụ đã xác nhận. Giữ sửa và sao chép. Không tự gửi, không đưa điểm hay ghi chú nội bộ vào mẫu.

### Ba bảng còn lại

| Bảng | Dữ liệu có thể chuyển | Dữ liệu không được suy diễn |
|---|---|---|
| learning_attempts | id, student_id, student_name, learner_key, class_id, scope, unit, test_key, points, total, answered, created. result có rows[] với id, prompt, passage, skill, given, number, promptHighlight, correct, answer, explanation tùy câu, cùng points, total, answered, name, completed. | student_id là UUID khách theo cookie 180 ngày, learner_key là tên chuẩn hóa. class_id là mã chương trình. Không coi tổ hợp này là hồ sơ, roster, đề đã giao hoặc khóa phiên bản bất biến. Khi thiếu answered, chỉ xét hoàn thành theo rows đủ total và mọi given khác rỗng nếu có dữ liệu. Thiếu chi tiết thì để chưa rõ. |
| listening_attempts | id, student_id, student_name, academy_class, level, test_number, format, points, total, started, submitted. result ngắn lưu rows, full lưu sections[] gồm part, cue, cueVi, points, total, rows. Giữ thứ tự phần và vị trí câu. | academy_class là chữ tự khai. Phân biệt cùng số đề theo level + format + phiên bản nội dung. Migration 0006 mặc định short cho dữ liệu trước đó, cần kiểm tra cấu trúc mâu thuẫn. Khiên là phép tính hiển thị, không có cột khiên. |
| vstep_attempts | id, student_id, student_name, created. result v30 gồm id, name, level có thể null, scores[] gồm band, points, total cùng points, total toàn bài. | Không lưu câu trả lời từng câu. Không dựng lại đáp án hay báo cáo lỗi từng câu từ tổng điểm. |

**Hai bảng loại khỏi nhập nghiệp vụ** gồm class_keys và unlock_attempts. Không chuyển phiên, mật khẩu, mã truy cập, token hay lịch sử thử mã. Với ba bảng nộp dùng created, kiểm chứng định dạng ISO từng lô cũ trước khi gán submitted_at. Listening có riêng started và submitted. Lưu mốc chuẩn UTC, hiển thị Asia/Ho_Chi_Minh. Không cộng 7 giờ hai lần.

**Báo cáo Listening** theo `hub/data/listening-report.mjs`. Lọc lớp khớp không phân biệt hoa thường theo hành vi nguồn và ngày nộp Việt Nam trong khoảng từ đầu ngày đến trước ngày kế. Sắp xếp submitted và id giảm dần. CSV UTF-8 có BOM, bọc và thoát trường, phòng công thức bảng tính. Điểm /10 một chữ số thập phân, thời lượng làm tròn giây không âm. CSV nguồn không có cột khiên. Ví dụ giả theo đúng 11 cột:

```csv
"Họ và tên","Lớp KIM ACADEMY","Cấp độ","Đề","Số câu đúng","Tổng số câu","Điểm /10","Ngày nộp (Việt Nam)","Giờ nộp (Việt Nam)","Thời lượng làm (giây)","Loại bài"
"Học viên mẫu A","DEMO-01","Pre A1 Starters","1","10","20","5.0","12/12/2026","10:15:00","900","Đề đầy đủ"
```

## 6. Chuyển đổi dữ liệu mà không phát sinh nghiệp vụ ngoài ý muốn

1. **Chốt phạm vi.** Tách ngân hàng nội dung, tài nguyên, lịch sử và hồ sơ xác minh. Chỉ chuyển nội dung được duyệt. Đối chiếu mã chương trình trước khi map lớp thật. Chưa có bảng đối chiếu Hub–Odoo đã xác minh trong nguồn. Xin từ Giáo vụ qua kênh nội bộ sau khi được phép. Không gửi hồ sơ thật qua chat.
2. **Kiểm kê bản xuất.** Sau phê duyệt, kiểm tra khả năng xuất nhất quán từ hệ thống lưu trữ. Đọc schema thực tế, lập manifest từng bảng gồm phiên bản, thời điểm, số dòng, số ID khác nhau, min/max thời gian, hash từng hàng và toàn lô. Dùng dữ liệu giả hoặc đã ẩn danh khi thử. Ẩn cả tên trong JSON, ghi chú, văn bản tự do, tên tệp, liên kết và bài nói. Giữ quan hệ giả nhất quán cho ca trùng tên/chung máy. Không dùng báo cáo 50 lượt hay CSV thay bản xuất.
3. **Tách trạng thái.** Khóa duy nhất (source_system, source_table, external_id). Tách trạng thái nhập và trạng thái xác minh người học. Một hàng có thể đã nhập an toàn mà chưa được phép công bố. Cùng khóa và cùng hash thì bỏ qua. Hash đổi thì so khác biệt, ghi revision nguồn hoặc đưa vào hàng chờ khi xung đột với sửa đổi đã duyệt. Khóa nội dung gồm mã kho, loại, ID có phạm vi và hash phiên bản. Không gán commit hiện tại cho mọi lượt cũ.
4. **Thứ tự.** Tạo danh mục và tài nguyên đã duyệt → câu hỏi/phiên bản đề/kế hoạch → quan hệ lớp được xác minh → ứng viên và lượt đã nộp → chi tiết/điểm gốc → xác minh danh tính → duyệt công bố. Tách dữ liệu chưa ghép khỏi Portal. Đối chiếu theo mã học viên đã xác nhận và bằng chứng bổ sung do Giáo vụ kiểm tra. Ghi người duyệt và lý do gỡ ghép. Không tạo lớp hoặc học sinh từ văn bản tự do.
5. **Bắt thay đổi.** Ba bảng nộp có thể lấy phần mới theo cặp thời gian và id kèm quét chồng, kiểm tra lại toàn danh sách khóa/hash cuối đợt. Riêng PATCH /api/admin/{id} sửa writing, speaking, placement, note nhưng không đổi created. Phải quét lại toàn bộ attempts gồm cả bốn cột này sau khi dừng cả nộp và sửa. Không dựa vào ngày tạo để lấy thay đổi. ID biến mất phải đối soát, không xóa tự động. Chưa có cơ chế xuất chênh được kiểm chứng trong repo.
6. **Chốt và kiểm tra.** Từng phạm vi chỉ có một nơi nhận lượt mới. Ngừng mở lượt cũ trước, chờ hết các phiên còn hiệu lực và thời gian nhận bài, xử lý nháp đang dang dở rồi khóa ghi nguồn theo phạm vi. Chạy thử khô, nhập qua ORM có giới hạn, tắt tác dụng phụ, chạy lặp lần hai. Đối soát mỗi ID thuộc đúng một nhóm đã nhập, chờ xử lý hoặc loại có lý do. So theo bảng, ngày, đề, số đúng/mẫu số, null và 0, điểm bậc, file hash. Ghi biên nhận, không công bố hàng chưa xác minh.
7. **Quay lui.** Giữ Hub cũ và bản sao lưu DB, filestore, cấu hình tương ứng. Nếu lỗi thì dừng mở lượt Odoo theo phạm vi, giữ kết quả mới, ghi mốc và đối soát trước khi chuyển điều hướng về Hub. Không ghi hai nơi cùng lúc, không phục hồi đè giao dịch học phí hay điểm danh mới. Cần diễn tập khôi phục ở môi trường tách biệt.

## 7. Tái sử dụng mã và danh sách bàn giao theo mục C của Odoo

**Nguyên tắc** chuyển nội dung và hành vi có kiểm chứng. Không chạy nguyên Worker trong Odoo. Tách tài nguyên giao diện khỏi câu trả lời đúng. Đóng gói CSS dưới vùng Practice, chuyển đường dẫn tuyệt đối, hash router và sự kiện toàn trang sang trang Practice riêng. Dùng lại nhãn Anh–Việt, ảnh gốc đông học viên, sticker, tương tác, trợ năng, hiển thị di động. Giữ tên hàm nguồn làm tham chiếu kiểm thử. Tính điểm chính thức và phân quyền phía máy chủ.

| Gói cần giao sau phê duyệt | File nguồn hoặc vật phẩm cụ thể | Mức sẵn sàng |
|---|---|---|
| C1. Bản tham chiếu | Snapshot Git nêu ở §1, package.json, build.mjs, hub/build.mjs, hub/hub.mjs, src/server.js, drizzle/0000 đến 0006. Chỉ chia sẻ cấu hình hosting đã rà soát và bỏ định danh/bí mật không cần thiết. | Có nguồn. package.json chỉ khai báo module và private. Không thấy lockfile, script deploy hay bộ test trong 92 tệp Git. Các script kiểm tra ngoài repo như hub-release-check.mjs, full-listening-check.mjs, listening-legacy-check.mjs, speaking-check.mjs phải rà phiên bản và thông tin nhạy cảm trước khi giao. |
| C2. Dữ liệu | DDL, từ điển §5, bốn mẫu xuất ẩn danh theo bảng, schema từng biến thể, manifest số dòng/hash, quy trình §6, ca thiếu liên hệ, trùng tên, sửa điểm, nộp lặp. | Có DDL và mô tả theo mã. Chưa xuất mẫu từ DB, chưa có schema được chứng thực cho các đời cũ. Mất nháp là tình huống kiểm thử, không phải dòng D1 có thể xuất. |
| C3. Danh tính | Danh mục §3, mapping mã cấp độ, danh sách lớp đã duyệt, đối chiếu học viên, chứng cứ và quyền sửa. | Có danh mục nguồn. Lớp vận hành, ghi danh, trạng thái và lịch sử chuyển lớp cần Odoo/Giáo vụ xác minh. |
| C4a. Placement | src/bank.json, src/expansion.mjs, src/server.js, src/page.html, src/contact.html, ảnh src/. | Phải giữ cả bộ mở rộng đề và asReading, writtenTask, ordered. Chỉ đọc JSON gốc sẽ thiếu nội dung cuối. |
| C4b. Học liệu | Trong hub/data/ gồm course, primary, secondary, exams, grade6, grade6-vocabulary, grade6-games, grade6-review, semester-one, grammar, grammar-bank, extra, extra-phonetics, speaking, phonics, references, sources (đuôi .mjs). | Tách nội dung tái dùng khỏi cấp lớp. Xuất phiên bản đã tạo và nguồn sinh, các gợi ý/giải thích và kế hoạch. |
| C4c. Thi | hub/data/listening.mjs, listening-bank.mjs, listening-questions.mjs, listening-full.mjs, listening-report.mjs và vstep.mjs cùng thư mục. | Giữ khóa nội bộ và biến thể theo đề, media theo phần. Nhãn nguồn course 2026-12-required-1, Placement 2026-12-11-v2, listening-1, listening-full-1, vstep-placement-1. Nhãn trong logic phiên không chứng minh từng hàng D1 đã lưu version. |
| C4d. Giao diện | hub/web/index.html, hub.js, hub.css, hub-theme.css, hub-language.mjs, hub-unit-titles.mjs, hub-grammar-gloss.mjs, hub-stickers.mjs, hub-assessment.mjs, hub-voice.mjs, hub-speaking.mjs, hub-listening.mjs, hub-vstep.mjs, hub-phonics.html và .mjs, toàn bộ word-form/. | Dùng lại có chọn lọc. Riêng Word Form có app, engine, extension, questions, index và styles. Không đóng gói nguyên đáp án trong bundle học sinh. |
| C5. Tệp và quyền | Phụ lục A, danh sách URL ngoài theo bài, quyền dùng và thời hạn, MP3 người thật, PDF/ZIP, khóa đáp án, ghi âm riêng nếu có. | Có 30 tệp ảnh/PDF theo Git. Không có audio đóng gói. URL công khai chưa xác nhận quyền sao chép. Tệp chọn trên máy và bản ghi chưa tải lên không nằm trong D1. Grammar Global 6 độc lập và kho giảng dạy cần xác minh chủ quản, mã nguồn, dữ liệu trùng và phạm vi riêng. |
| C6. Nghiệm thu | Mẫu CSV §5, mẫu tin, ca chuẩn §4, ảnh chụp đã che dữ liệu theo học sinh, giáo viên Placement, quản lý, báo cáo tải và quyết định §9. | Có quy tắc, mẫu giả và ca kỳ vọng. Chưa tạo ảnh chụp theo tài khoản thật, đo tải hay audit chấm cũ. Vai trò phụ huynh mới cần mẫu nghiệm thu phía Odoo. |

**Đầu ra đợt này chỉ là tài liệu.** Danh sách trên không phải gói source, quyền sử dụng nội dung hay biên nhận đã chuyển DB. Phụ lục dưới cung cấp dấu kiểm tra tệp thật để đối chiếu khi bàn giao.

## 8. Điều kiện nghiệm thu đề nghị

- **Pilot 1** — lớp đã chọn, giáo viên đã xác minh, một Unit lop-6/1, có người chưa làm, đã làm và làm lại. So đề thực nhận, đáp án, giải thích, đủ câu, điểm, tiến độ trên hồ sơ. Thử đổi thiết bị, hai con chung phụ huynh, học hai lớp, chuyển lớp, nghỉ/học lại, thu hồi quyền, truy cập chéo tệp và export. Không sửa lớp khi giao bài.
- **Pilot 2** — Movers 39+1, 45 phút. Giả lập hồ sơ mới và thi lại, đồng ý, nháp, hết giờ, chấm tay, gợi ý, tìm hồ sơ không mã, đề xuất lớp, sửa và sao chép tin. Kiểm tra không ghi danh, không tạo lead ngoài ý muốn, không gửi Zalo.
- **Cả hai** — nộp đồng thời, mất mạng sau khi máy chủ nhận bài, xung đột nháp, sửa đề sau giao, sửa điểm sau công bố. Kỳ vọng không mất lượt đã xác nhận, không trùng, không lộ đáp án trước hạn. So số lượng và giá trị điểm với ca chuẩn. Kiểm tra hồi quy lịch, khóa tuần/kỳ lương, điểm danh, thu/hoàn, số dư, video, đăng nhập và sổ gửi. Chênh lệch ngoài phạm vi phải bằng 0.
- **Tải và vận hành** — lấy sĩ số, số lớp đồng thời và giới hạn tệp từ Odoo/trung tâm. Đo nền và tải đỉnh trên staging với dữ liệu giả ở desktop và di động. Đo mở bài đồng loạt, lưu nháp, nộp cuối giờ, nghe tua audio, upload, CSV cùng lúc. Ghi p95, tỷ lệ lỗi, CPU/RAM, kết nối DB, hàng đợi, đường truyền và ảnh hưởng tới điểm danh. Chốt ngưỡng sau đo. Không chuyển khi còn sai điểm, truy cập chéo, mất dữ liệu hoặc chưa có đường quay lui.

## 9. Phiếu quyết định của KIM ACADEMY

Các lựa chọn dưới đây là khuyến nghị để chủ dự án duyệt. Số B trùng với tài liệu Odoo. Trước pilot Unit cần chốt B1, B2, B4, B6, B7, B10 và B3 nếu mở quyền phụ huynh. Trước khi thu dữ liệu mới phải chốt thời hạn lưu liên quan.

| Mã | Vấn đề cần quyết định | Phương án đề nghị và hệ quả |
|---|---|---|
| B1 | Lớp nào được luyện, có cho khách tự luyện? | Chọn theo lớp được cấp, cả trực tuyến và tại trung tâm. Placement công khai. Giữ Hub cũ cho người chưa chuyển. Chốt riêng khách Listening/VSTEP để tránh mất lối vào. |
| B2 | Học sinh đăng nhập riêng hay phụ huynh hỗ trợ? | Tài khoản học sinh riêng khi phù hợp. Phụ huynh có tài khoản riêng xem nhiều con. Trẻ nhỏ cần quy trình chọn đúng hồ sơ và ghi người thao tác. |
| B3 | Phụ huynh xem điểm, đáp án hay cả bản ghi? | Mặc định điểm và tiến độ đã công bố. Đáp án, ghi âm và tải tệp cần quyền riêng. |
| B4 | Ai xác minh, duyệt lớp, chấm lại và công bố? | Giáo viên chấm có lý do, Giáo vụ xác minh và đề xuất lớp, Quản lý duyệt ngoại lệ/chấm lại sau công bố. Chọn người được ghi danh và xuất liên hệ riêng. |
| B5 | Đề xuất có giữ chỗ hoặc tăng sĩ số không? | Pilot chỉ đề xuất. Giữ chỗ cần hạn riêng. Chỉ thay đổi thành viên khi duyệt ghi danh riêng, không tự thu phí. |
| B6 | Chuyển lớp khi còn bài dở thì sao? | Giữ lịch sử, bài mới theo lớp mới. Đề nghị cho hoàn tất bài cũ tới hạn nếu được duyệt. Chốt phạm vi xem của giáo viên cũ và mới. |
| B7 | Điểm chính thức, làm lại, nộp trễ và mở đáp án? | Tự luyện hiện điểm tốt nhất, xem lỗi sau nộp. Bài kiểm tra dùng lượt được duyệt, mở đáp án sau đóng đề. Placement khóa sửa khi hết giờ, cân nhắc đệm truyền 90 giây. Chốt số lượt, rubric Viết/Nói và quyền ngoại lệ. |
| B8 | Chuyển lịch sử nào, giữ trong bao lâu? | Ưu tiên điểm và lượt đã ghép, chi tiết theo quyền. Cần số tháng lưu riêng cho hồ sơ ứng viên, bài làm, tệp âm thanh và bản sao lưu. Chưa bật lưu bản ghi tập trung khi chưa chốt. |
| B9 | Kênh thông báo và thời điểm xác nhận? | Portal và Zalo nháp thủ công. Chọn mẫu đề xuất hay xác nhận theo trạng thái. Chưa bật gửi tự động. |
| B10 | Chọn lớp, Unit, đề và phạm vi dự án? | Đề nghị một lớp đang học Global 6 Unit 1 và Movers vòng hai. Cần tên/mã lớp thật, người phụ trách, thời gian, số người đồng thời. Để hai site riêng ngoài pilot. |

**Cần chốt thêm về nội dung** — người duyệt quyền sách/ảnh/audio, có tạm ẩn từ chưa có bản thu Anh–Anh hay cho luyện chữ, thứ tự bổ sung 6 bài nghe lớp 6 và Starters 30 bộ, thang khiên Đọc–Viết. Đây là phần phát triển tiếp, không tính vào mức tương đương với Hub v30.

**Đề nghị Codex Odoo phản hồi vòng kế tiếp** bằng danh sách điểm đồng ý hoặc cần sửa theo số mục, khả năng mời/liên kết tài khoản thực tế, cách xử lý hai học sinh trùng tên ghép, phương án phân quyền khi chuyển lớp, điều kiện xuất/nhập thử và những quyết định còn thiếu ở §9. Vẫn ở bước thống nhất, chưa thực hiện thay đổi.

## Phụ lục A · Tệp nhị phân có trong Git tại c5270f4

Dùng đường dẫn tương đối làm ID nguồn trong phạm vi commit. MIME dự kiến theo đuôi gồm image/webp, image/png và application/pdf. Kiểm tra lại MIME và quyền sử dụng trước khi phát hành. Mọi dòng dưới đây mới xác nhận tệp có trong nguồn, chưa xác minh giấy phép. Có 18 tranh Speaking, 3 PDF EXTRA và 9 ảnh nhận diện/minh họa. Cột lần lượt là kích thước byte, SHA-256 và đường dẫn.

```text
   80686  e1be4a6311f5ea34220db8a6f7862809724cfd182181ba2e876a36bcdc752368  hub/web/hub-award-stickers-more.webp
  106060  83548e356ee1fe17e341cf78b2e22aaee50ebccf0b32a0c6e6dca5b7fd9a46ad  hub/web/hub-award-stickers.webp
  293564  dde730f8f02220445567050e5d0c20006bba0ca7a0222ea30418560d47bbc005  hub/web/hub-certificate-chibi.webp
   34124  28e7a5acdb4e538575f3ab79549b704e58e7413cb412befdf13f67ad20a7155f  hub/web/hub-class-mascots.webp
   38812  d798407c8763b6c63db117396aff456ed7e1e7db0956a463c7907baa2e567420  hub/web/hub-classroom.webp
 2580009  874098393df451cbfdbac2c90d0dea4b7090c06bd2aa23465ab1334db4c09ec3  hub/web/hub-extra/lop-6.pdf
 2724357  47819f2c1c8adfb38c3167a377e0a81f6e196007c3f6faf9ddc77df9073e3f90  hub/web/hub-extra/lop-7.pdf
 1892841  0658538277d2f1684618a7d050d65be07e331276a8e95ffda40a2a542b79c3ef  hub/web/hub-extra/lop-8.pdf
   79126  e493f71b202c681423d3a1d132da7436160282deecffc4616e1da1b237ad5cac  hub/web/hub-learning.webp
   18512  5e76a98287d291ca4e4ae8e415ef075553794289a1279f8093e021ceb541d213  hub/web/hub-logo.webp
   23618  386968630f504749035a466e337ad20a9453dfdce4a6117d1738a02f6a1766df  hub/web/hub-speaking/lop-6/picture-1.webp
  148122  3139c52ee1033b76420f65696d6dfcc9647b47d2cddc299f47efd257963a55ef  hub/web/hub-speaking/lop-6/picture-2.webp
   36052  e9246b6555e9086310d324640fe7475642e81edcb86a13c08bebbb70598b9e1d  hub/web/hub-speaking/lop-6/picture-3.webp
  118654  17ea232bc89ef982e9e48cc5a94045faaf6b92eb51f83b3ff51c69cf48974611  hub/web/hub-speaking/lop-6/picture-4.webp
   58834  bbfd361c2203b67f18d5728bc45fef6a8440a5f89a0cdcf4342ddc9a054f48b7  hub/web/hub-speaking/lop-6/picture-5.webp
   51112  71345f2c2da65ee7c1cf752fe88181610147677ca6752d96b9b65437db2be470  hub/web/hub-speaking/lop-6/picture-6.webp
   18116  b236c128a240f1d98bf0bcdff6dff6289a8b9651b9e4ce77035f6ac9ebd55bdf  hub/web/hub-speaking/lop-7/picture-1.webp
   16062  9b6474d275b8c62af458918a0f5257fe3d53a2006b7779ffc1f9f60a99545457  hub/web/hub-speaking/lop-7/picture-2.webp
   19756  6e85ea0bfd26c21088d987ba861d036f0dfba51b2c05a6df1565429aa7e4bff7  hub/web/hub-speaking/lop-7/picture-3.webp
   14600  8ef2924c65cc3a3fdd503fb885aab826f20af39f98f80f79247a2a49c6dc0f53  hub/web/hub-speaking/lop-7/picture-4.webp
   54570  75f08f5036ebb56a4449089420742e30ca505d619fc9e0b01278a6cb3451eb92  hub/web/hub-speaking/lop-7/picture-5.webp
   47044  b0f1bf1fe75817bfa519693a832a152d4a45f6a18d32fb80226da6e4ee7458ca  hub/web/hub-speaking/lop-7/picture-6.webp
  154108  de9ece6ee0f752208502dc108c2f1daf3606f40ed4ded68eec4a792283a462db  hub/web/hub-speaking/lop-8/picture-1.webp
  161360  25d56f5a8edccc8c4ef88d1d1d7fe675dc102c7f95907ab8308941c4802bc597  hub/web/hub-speaking/lop-8/picture-2.webp
  132614  d3f07d72bab893cb989def544407c01781dc2f7e601b014b5c690b91170ac621  hub/web/hub-speaking/lop-8/picture-3.webp
  109378  6c5c48fd16b986a332f3e52d72eab8163a8020e4772fd780152beb360d023d64  hub/web/hub-speaking/lop-8/picture-4.webp
  121006  17ec49ed257cbc190dce08ba1a22b476bf7baead7e4decdb192530af57a8bd0a  hub/web/hub-speaking/lop-8/picture-5.webp
  114574  a8f7c1089ba2f4540ed9590127a44e12038833e8410618ccbb09d27284909b47  hub/web/hub-speaking/lop-8/picture-6.webp
   38812  d798407c8763b6c63db117396aff456ed7e1e7db0956a463c7907baa2e567420  src/exam-art.webp
  106930  f728bed828e90697c8a5a948e974169fdda0b6c5f59363910c1dc09773864839  src/kim-academy-logo.png
```
