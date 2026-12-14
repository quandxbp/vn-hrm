# Prompt gửi Codex phụ trách Odoo 17 của KIM ACADEMY

Bạn đang làm việc trong dự án Odoo 17 đã có chức năng quản lý học sinh của KIM ACADEMY. Hãy khảo sát chính dự án bạn đang mở để thống nhất cách tích hợp English Practice Hub. Trả lời bằng tiếng Việt để tôi gửi nguyên văn cho nhóm phụ trách Hub. Mục tiêu là học sinh làm bài, giáo viên theo dõi và quản lý xếp lớp trên nền tảng sẵn có, không nhập lại danh sách học sinh.

## 1. Phạm vi lượt này

- Chỉ khảo sát, phân tích và đặt câu hỏi. Đọc hướng dẫn dự án, manifest, mã nguồn, cấu hình mẫu, phân quyền, views, controllers, tests và tài liệu triển khai được phép truy cập. Không sửa file, cài module, ghi dữ liệu, chạy migration, gửi tin hay deploy.
- Phân biệt rõ “đã xác minh trong mã”, “đã xác minh đang cài”, “đề xuất” và “chưa biết”. Ghi bằng chứng dạng đường dẫn tương đối, model.field, phương thức, XML ID hoặc route. Nếu chỉ có mã nguồn, đừng kết luận module đã cài. Nếu thiếu quyền, nêu đúng phần thiếu và tiếp tục các phần còn lại.
- Không in mật khẩu, token, nội dung tệp bí mật, thông tin cá nhân hay bản ghi học sinh thật. Ví dụ dùng dữ liệu giả. Không giả định tên model, phiên bản Enterprise/Community, Docker hay ứng dụng đang có. Không mặc định tạo hệ thống, tài khoản, hồ sơ hoặc lớp học thứ hai.

## 2. Hiện trạng nguồn để đối chiếu

Hub công khai https://kim-academy-placement-test.lavishelderberry8.chatgpt.site/ — bản 30, mã nguồn c5270f4, kiểm kê ngày 12/12/2026. Đây là thông tin do bên Hub cung cấp, không yêu cầu bạn có quyền truy cập kho mã Hub. Chưa có kết nối Odoo được xác nhận. Không thử đăng nhập, nộp bài hay đọc dữ liệu thật trên Hub.

### Truy cập và phòng học

- Giao diện song ngữ Anh–Việt, logo, chibi, ảnh tập thể, liên hệ trung tâm. Trang chủ có chọn lớp, Placement và VSTEP. Học viên không cần tài khoản ChatGPT. Phòng học dùng mã chung có thể đổi. Chủ Hub quản lý tại /#manage bằng danh tính chủ site. Khu giáo viên Placement dùng mã riêng.
- 17 phòng là chương trình học. Lớp 1–2 mỗi lớp 16 Unit, lớp 3–5 mỗi lớp 20, lớp 6–9 mỗi lớp 12. Starters, Movers, Flyers, KET, PET và IELTS mỗi chương trình 6 chuyên đề. Phonics 1 và 2 mỗi chương trình 8 Unit. Một phòng có thể phục vụ nhiều lớp thực tế. B2 First xuất hiện ở Placement và Listening.
- Học viên mở phòng, nhập tên, học ghi nhớ, từ vựng Anh–Việt, ví dụ, gợi ý viết/nói, làm bài theo Unit (thường 10 câu), nửa đầu, nửa sau, tổng hợp (tối đa 24 câu), từ vựng (tối đa 20), ngữ pháp theo chủ điểm và EXTRA tùy lớp. Có trộn câu/lựa chọn, đọc đoạn văn, chọn và nhập đáp án. Máy chủ kiểm tra phiên, chấm, lưu từng lượt và trả chi tiết.
- Kế hoạch bắt buộc gồm Unit, 3 đề tổng hợp theo phạm vi, từ vựng và các đề ngữ pháp. Trả lời đủ câu được tính hoàn thành, không đồng nghĩa đạt điểm chuẩn. Có điểm tốt nhất, số lượt, bài còn thiếu. Quản lý xem 50 lượt gần nhất mỗi phòng và báo cáo tiến độ phân trang theo người đã phát sinh bài. Chưa thể suy ra danh sách toàn lớp chưa làm từ dữ liệu này.
- Lớp 6 có Word Form 12 Unit × 40 câu, đề trộn 20, lưu cục bộ một phần trên trình duyệt. Có ôn tập, trò chơi và tài liệu liên kết. Lớp 6–8 có EXTRA và Speaking học kỳ I. Luyện nói có chức năng ghi âm trên thiết bị. Cần kiểm kê riêng phần nào thực sự đồng bộ được.
- Phonics 1, 2 và Global Success lớp 1 có nghe từng từ, chọn âm, chọn từ A/B/C, chọn hình, ghép cặp, điền chữ, nghe và lặp lại. Có thể chọn file cục bộ, dùng bản thu có sẵn hoặc dự phòng bằng giọng tổng hợp trình duyệt. Mong muốn của trung tâm là bản thu người thật Anh–Anh, không dùng AI/Google Dịch. Không coi mọi từ đã có bản thu đạt yêu cầu.

### Đầu vào, xếp lớp và thông báo

- Placement /placement/ có 18 lựa chọn gồm Kids Phonics, Starters, Movers, Flyers, A2 Key, B1 Preliminary, B2 First, ngữ pháp lớp 3–12 và IELTS Academic. Hỗ trợ online hoặc tại trung tâm. Họ tên, trường, ngày sinh, Zalo ba/mẹ, đồng ý lưu thông tin, chọn đề. Trường grade hiện có thể là tiêu đề đề đã chọn. Không suy diễn thành lớp đang học.
- 40 mục mỗi đề. Kids Phonics và Starters 30 phút. Movers, Flyers, B2 và lớp 3–4, 10–12 có 45 phút. Các nhóm này có 39 câu tự chấm + 1 bài viết. KET, PET và lớp 5–9 có 37 + 3 trong 50 phút. IELTS có 38 + 2 trong 80 phút. Có đồng hồ, đảo lựa chọn, kiểm tra hạn nộp và chống ghi trùng. Câu có trường audio trong Placement hiện chuyển thành đọc hoặc từ vựng. Không tính đây là thi nghe thực.
- Kết quả tự động gồm số đúng, mẫu số phần tự chấm, phân kỹ năng, bài làm và gợi ý. Với nhóm thông thường, từ 80% gợi ý thử mức cao hơn, từ 50% đến dưới 80% phỏng vấn thêm, thấp hơn thì ôn nền hoặc thử mức dưới. Đề trường học và IELTS có khuyến nghị riêng. Giáo viên chấm Viết và Nói riêng 0–5, có thể để trống khi chưa chấm.
- Quản lý tìm theo tên, trường, Zalo, lọc chờ/đã xếp lớp, xem đáp án, ghi chú và nhập tên lớp dạng văn bản. Sau khi lưu lớp có mẫu Zalo chỉnh sửa, sao chép gửi thủ công. Chưa xác nhận ghi danh thực tế hay gửi tự động. Không cần mã hồ sơ để tra cứu.
- VSTEP là bài sàng lọc riêng. Nhập tên, 50 câu A1–C1, mỗi bậc 5 đọc + 5 ngôn ngữ, thời gian gợi ý 45 phút. Cần đạt liên tiếp từ A1, mỗi bậc ít nhất 7/10, dừng xét khi trượt. Có báo cáo riêng. Nếu trượt A1 thì chưa xác định bậc.

### Listening và nội dung còn thiếu

- Nhập tên và lớp KIM ACADEMY dạng chữ, chọn level/đề, nghe hoặc mở tài liệu, trả lời, nộp, xem điểm. Tùy đề dùng audio, PDF, ZIP hoặc chọn file trên máy. Chấm theo phần, có nhiều đáp án hợp lệ và nhóm không yêu cầu thứ tự. Admin lọc lớp/ngày Việt Nam, xuất CSV.
- Dữ liệu có 30 bộ ngắn 5 câu mỗi cấp tạo từ tổ hợp câu hỏi, có thể dùng lại nguồn. Giao diện trọn đề có 15 đề, gồm Starters 2 (4 phần/20 câu), Movers 2 và Flyers 2 (5/25), KET 2 (5/25), PET 2 (4/25), B2 First 4 (4/30), IELTS 1 (4/40). Không cộng đề ngắn thành trọn đề.
- Starters, Movers, Flyers trọn đề có khiên Nghe nội bộ tính bằng Math.round(5 × số đúng / tổng câu). Chưa có đủ 30 bộ mỗi cấp, chưa có hệ thống khiên Đọc–Viết tương ứng. Mục tiêu Starters gồm Nghe 4 phần/20 câu, Đọc–Viết 5 phần/25 câu, mỗi kỹ năng 5 khiên, tổng 10. Không áp thang này cho mọi kỳ thi. Danh mục sách hoặc đường dẫn ngoài chưa phải bài thi tương tác. Đề cương Anh 6 HKI và 6 audio Unit 1–6 cần kiểm chứng trước khi coi là đã tích hợp.

### Dữ liệu nguồn

Hub là HTML/CSS/JS, build bằng node build.mjs, Cloudflare Worker và D1. Nội dung đề nằm trong mã, JSON, tài nguyên web và nguồn ngoài. Chỉ chuyển D1 sẽ thiếu ngân hàng câu hỏi. Bảng D1 đã xác nhận gồm:

| Bảng | Dữ liệu và lưu ý |
|---|---|
| attempts | id, created, payload JSON gồm hồ sơ, đề, kết quả, review, bài viết, gợi ý nói, writing, speaking, placement, note ở cột riêng. Bản cũ có thể thiếu thông tin liên hệ. |
| learning_attempts | id, student_id, student_name, learner_key, class_id, scope, unit, test_key, points, total, answered, result JSON, created |
| listening_attempts | id, student_id, student_name, academy_class, level, test_number, format short/full, points, total, started, submitted, result JSON |
| vstep_attempts | id, student_id, student_name, result JSON, created |
| class_keys, unlock_attempts | Phiên bản mã phòng và giới hạn thử mã. Không chuyển thành tài khoản hoặc mật khẩu Odoo. |

Cảnh báo quan trọng. student_id là định danh khách dựa trên cookie trình duyệt, learner_key dựa vào tên chuẩn hóa, class_id là chương trình, academy_class và placement là văn bản. Một người có thể dùng nhiều máy, nhiều em có thể dùng chung thiết bị hoặc số Zalo. Không tự ghép chỉ theo tên, điện thoại hoặc cookie. Chưa kiểm kê số dòng thật. Các site riêng như Grammar Global 6 và kho giảng dạy cần xác nhận phạm vi độc lập.

## 3. Câu hỏi yêu cầu bạn trả lời từ dự án Odoo

### A. Nền tảng và những gì dùng lại được

1. Phiên bản, edition, nhánh, cấu trúc addons, quy ước phát triển, môi trường thử nghiệm và cách triển khai hiện tại là gì? Dự án dùng Docker thế nào nếu có? Thành phần nào không được thay đổi?
2. Liệt kê module chuẩn và tùy chỉnh thực sự liên quan đến tuyển sinh, học sinh, phụ huynh, lớp, lịch, đăng ký học, giáo viên, điểm, portal, website, eLearning, Survey, tài liệu và Zalo. Mỗi module đã xử lý được gì? Phần nào chỉ tồn tại trong mã?
3. Cho biết chính xác model, field, kiểu quan hệ, khóa duy nhất, trạng thái và phương thức nghiệp vụ cho từng đối tượng. Học sinh liên kết người dùng, phụ huynh, cơ sở, chương trình, lớp, khóa và lịch sử chuyển lớp ra sao? Ai là nguồn dữ liệu gốc của từng đối tượng?
4. Luồng đang dùng từ tư vấn đến học thử, xếp lớp, ghi danh, thu phí và kích hoạt học viên là gì? Thao tác nào tạo hóa đơn, gửi tin hoặc thay đổi sĩ số? Phải gọi phương thức nào để tránh bỏ qua quy trình?

### B. Danh tính và quyền

5. Học sinh hiện đăng nhập bằng gì? Phụ huynh có thể quản lý nhiều con không? Có thể dùng phiên đăng nhập hiện tại cho Hub không? Học sinh chưa có tài khoản làm Placement bằng cách nào?
6. Một em học nhiều lớp đồng thời, hai em trùng tên, anh chị em chung Zalo, đổi lớp giữa kỳ, nghỉ học rồi quay lại hoặc dùng chung máy sẽ được xử lý thế nào?
7. Nêu các nhóm quyền, ACL, record rules và kiểm tra tại controller đang có. Ai được xem điểm, xem Zalo, nghe bản ghi, chấm lại, xếp lớp, xuất file? Cách giới hạn theo giáo viên, lớp, chi nhánh, công ty và phụ huynh? Làm sao ngăn truy cập chéo qua URL, tệp và API?

### C. Nghiệp vụ học và thi

8. Nên tận dụng module nào cho chương trình → Unit → kỹ năng → ngân hàng câu hỏi → phiên bản đề → giao bài → lượt thi → đáp án → chấm tay → báo cáo? Chỉ ra thiếu hụt thực tế cho từng bước. Có thể dùng chung bộ chấm cho những loại bài nào?
9. Cách mở Placement công khai, lưu người dự tuyển, đối chiếu hồ sơ, xử lý người thi lại, duyệt kết quả và chọn lớp thật? Làm sao phân biệt gợi ý lớp, giữ chỗ và ghi danh? Có thể tạo bản nháp Zalo sau khi duyệt mà không tự gửi không?
10. Có thể hỗ trợ chọn hình, ghép cặp, điền từ, nhiều đáp án, viết lại câu, audio theo phần, ghi âm, đếm ngược, tự nộp, khôi phục sau rớt mạng, chống nộp trùng và giữ nguyên đề cũ sau chỉnh sửa bằng cách nào? Phần nào cần giao diện riêng? Không gửi đáp án đúng trước khi nộp.
11. Điểm số lần đầu, lần gần nhất, tốt nhất, điểm chính thức, đủ câu, đạt chuẩn, khiên, VSTEP và điểm chấm tay chưa có sẽ được lưu và hiển thị thế nào? Có sổ điểm sẵn không? Có thể giữ lịch sử sửa điểm và lý do không?
12. Có thể dùng danh sách ghi danh để báo cáo chưa làm, đang làm, đã nộp, chờ chấm, hoàn thành, quá hạn theo lớp, Unit và học sinh không? Trạng thái nào thiếu dữ liệu với bài cũ? Các báo cáo nào có thể dùng lại?
13. Tài nguyên hình, PDF, audio và bản ghi học sinh đang lưu ở đâu? Cách phát audio trên điện thoại, bảo vệ tệp riêng, quản lý dung lượng, thời hạn lưu, sao lưu, phục hồi và quyền sử dụng nội dung? Những nguồn nào cần Hub bàn giao riêng?

### D. Phương án tích hợp và chuyển dữ liệu

14. Dựa trên mã thực tế, so sánh phương án dùng giao diện Odoo hiện có, giao diện làm bài riêng trong addon Odoo và giữ Hub kết nối qua API. Chọn một phương án ưu tiên, giải thích chi phí bảo trì, khả năng dùng lại, trải nghiệm di động, đăng nhập và tải đồng thời. Nếu không cần API ngoài thì nêu rõ.
15. Với mỗi bảng nguồn và ngân hàng nội dung, lập mapping trường nguồn → model.field đích → chuyển đổi → khóa chống trùng → xử lý thiếu dữ liệu. Phân biệt nhập lịch sử một lần với đồng bộ liên tục. Nêu cách lưu mã nguồn ngoài theo hệ thống + bảng + id, hàng đợi đối soát thủ công, thời gian UTC và ngày Việt Nam. Làm thế nào để chạy lại mà không nhân đôi điểm hay kích hoạt thông báo?
16. Nếu cần giao tiếp giữa hai hệ thống, đề xuất hợp đồng dữ liệu mẫu ẩn danh, chiều đồng bộ, xác thực, xử lý lỗi, thử lại, xung đột và đối soát. Nếu tích hợp nội bộ, chỉ ra service/method thay thế. Không ghi trực tiếp vào bảng Odoo.
17. Hạ tầng hiện tại có giới hạn gì khi cả lớp nộp cùng lúc, phát audio, tải bản ghi, xuất báo cáo? Chỉ rõ thông số đã biết, thông số cần đo, cách kiểm thử tải trên staging, sao lưu và quay lui mà vẫn giữ hệ thống cũ hoạt động.
18. Đề xuất một luồng thí điểm nhỏ nhất chạy xuyên suốt trên staging. Đánh giá hai lựa chọn gồm Placement → duyệt → xếp lớp → bản nháp Zalo và học sinh có sẵn → làm một bài Unit → xem điểm trên hồ sơ. Chọn thứ tự theo khả năng dùng lại của Odoo. Nêu việc nào phải chờ quyết định của trung tâm.

## 4. Định dạng phản hồi bắt buộc

1. Tóm tắt hiện trạng Odoo và đề xuất tích hợp trong tối đa 10 dòng.
2. Bảng “Nghiệp vụ Hub | Module/model.field Odoo thực tế | Bằng chứng | Dùng lại/mở rộng/tạo mới/chưa rõ | Rủi ro”.
3. Sơ đồ quan hệ dữ liệu và hai luồng thí điểm, đánh dấu bước có tác động đến ghi danh, học phí hoặc gửi tin.
4. Ma trận quyền theo vai trò và phạm vi dữ liệu. Tách quyền hiện có với quyền đề xuất.
5. Bảng mapping chuyển dữ liệu, danh sách tài nguyên thiếu và ví dụ dữ liệu giả cho một Placement và một lượt học.
6. Kế hoạch theo giai đoạn, phụ thuộc, độ phức tạp, cách kiểm thử, tiêu chí nghiệm thu và quay lui. Kiểm thử tối thiểu phải gồm trùng tên, chung số phụ huynh, chuyển lớp, nộp hai lần, mất mạng, chấm lại, truy cập chéo, nhập lại lịch sử và không phát sinh học phí/tin nhắn ngoài ý muốn.
7. Tách ba danh sách cuối cùng. (A) Các quyết định kỹ thuật bạn tự chốt được từ mã nguồn. (B) Tối đa 10 câu hỏi nghiệp vụ cần KIM ACADEMY trả lời, ưu tiên câu chặn triển khai, mỗi câu có lựa chọn, khuyến nghị và hệ quả. (C) Các tệp, schema hoặc mẫu dữ liệu đã ẩn danh cần bên Hub cung cấp. Đừng hỏi người dùng điều bạn có thể tự kiểm tra trong kho Odoo.
8. Kết thúc bằng đề xuất phạm vi phiên bản đầu tiên và các mục chưa đưa vào. Dừng ở báo cáo, chờ thống nhất trước khi viết mã.
