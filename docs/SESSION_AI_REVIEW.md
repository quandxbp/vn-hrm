# Nhận xét AI buổi học

**Từ 14/12/2026 trên .128** — Cả báo cáo Kim Worker và Gemini giữ nguyên bản gốc tiếng Việt.
Lịch riêng giáo viên dùng [bản dịch tiếng Anh chạy nội bộ](REVIEW_WORKER_SHADOW.md#session-review-trên-lịch-riêng-giáo-viên--14122026).
Nếu giáo viên thấy thông báo chờ bản dịch, kiểm tra tác vụ dịch và chữ ký nội dung trước.
Không yêu cầu phân tích lại video vì thiếu bản dịch.

**Bảo mật khi đổi bộ phân tích.** Xác định dữ liệu học viên gửi ra ngoài, thời hạn lưu và quyền truy cập. Giảm thông tin định danh trong yêu cầu khi có thể. Dùng dữ liệu giả để kiểm thử. Không đưa khóa, token, URL video riêng tư hoặc phản hồi thô vào log thường, Git hay tài liệu.

> Phạm vi Gemini. Từ 23/11, đọc [Kim Worker](REVIEW_WORKER_SHADOW.md) trước để xác định nguồn xử lý. Các mốc cấu hình và thử nghiệm bên dưới chỉ phản ánh thời điểm ghi nhận.


<!-- ai-youtube-release-20261118 -->
**Production 18/11 — nguồn YouTube/Drive đã triển khai, giữ17.0.2.3.5:**

- Chỉ báo cáo tạo mới từ lịch học dùng source_policy=youtube_first. Báo cáo
  đã tồn tại giữ drive_only; upgrade không đổi nguồn, backfill hoặc gửi lại.
- Chọn riêng từng phần có Drive (phần1 trên session, phần2+ recording.part).
  Kiểm tra public/uploadStatus=processed/thời lượng và đối chiếu job upload
  để tránh dùng YouTube của link Drive cũ. Đọc metadata bằng OAuth YouTube
  sẵn có; không đổi privacy, scope hoặc Billing.
- YouTube phù hợp: gửi watch URL trực tiếp trong fileData, không tải/gửi lại
  file video lên Files API. Không đủ điều kiện/metadata lỗi: chuẩn bị Drive.
  Kiểm tra lại link/quyền/thời lượng trước POST; giữ số phần và mốc thời gian.
- Không đổi nguồn hoặc tự tạo lượt khác sau khi đã gửi inference hay lưu
  response/result.503/429 theo retry/quota/lịch đêm cũ; mất phản hồi giữ cờ
  analysis_started.103→141 đã tiêu thụ quyền một lần, không tự gửi tiếp.
- Tab Video nguồn có nguồn/link YouTube/ghi chú. Chuẩn bị video100% chưa có
  nghĩa đã nhận xét xong. Nguồn YouTube không giả số byte upload.
- Metadata không bảo đảm model sẽ không503/timeout. Theo tài liệu hiện tại,
  API YouTube URL chỉ hỗ trợ public, Free Tier giới hạn8giờ video/ngày và
  còn chịu quota model/project: https://ai.google.dev/gemini-api/docs/video-understanding
- Dev23test nguồn+4monitor đạt lượt cuối;127hồi quy liên quan đạt trước đó.
  Production16bảng và cấu hình/quyền retry giữ nguyên,9hash/views/assets/HTTP
  đạt, worker/các cron phục hồi. Chưa inference thật hoặc QA desktop/390px;
  chưa commit/push. Backup/receipt/log: ai-youtube-release-20261118.
<!-- /ai-youtube-release-20261118 -->


**Production18/11 — Phân tích ngay đã có:** vào Buổi học → Nhận xét AI →
Phân tích ngay → chọn model → xác nhận. Nút cũng có trong form báo cáo mới nhất.
Riêng buổi được xác nhận có quyền ưu tiên ngoài giờ2h, worker xử lý khi rảnh;
giữ quota/cooldown và giãn2phút. Lỗi kết thúc ngoại lệ, retry theo lịch thường.
Không mở lịch ban ngày cho các buổi khác, không gửi lại unknown inference.
127test dev đạt, preview wizard bằng Quản lý thường/24 lựa chọn và dữ liệu/config
production giữ nguyên; không xác nhận phân tích thật trong nghiệm thu. Full backup
và receipt: ai-immediate-release-20261118. Giữ version17.0.2.3.5, chưa commit/push.

**Dev18/11 — Phân tích ngay:** vào Buổi học → Nhận xét AI → Phân tích ngay,
chọn model rồi xác nhận. Form báo cáo mới nhất cũng có nút này. Ưu tiên riêng buổi
được chọn bằng worker hiện có; không đổi model mặc định hoặc lịch các buổi khác.
Quyền ưu tiên ngoài giờ tồn tại2h, vẫn tôn trọng quota/cooldown và khoảng cách2phút.
Không ngắt tác vụ đang chạy; nếu worker đang xử lý chính buổi đó, chờ bước hiện tại
kết thúc. Lỗi làm kết thúc ngoại lệ, thử lại theo lịch thường. Không gửi lại unknown
inference/response đã lưu; yêu cầu đối chiếu trước. Done có thể tạo lượt mới có
xác nhận, giữ kết quả cũ; bấm hai lần không tạo trùng. Chỉ Quản lý/tuần chưa khóa/
buổi chưa hủy/có Drive, config và cron bật. Dev neutralized chỉ xem UI, không gửi.
127test mock mạng đạt, chưa QA trực quan; chưa deploy production/commit/push.

**Production18/11/2026:** dropdown Gemini đã triển khai/upgrade17.0.2.3.5 và nạp
24model thật. Vào vùng Nhận xét AI trong cấu hình Google, chọn Model Gemini rồi
lưu; nút Cập nhật danh sách model chỉ đọc metadata Google. Model hiện tại3.8-flash
và lịch00:30–05:30VN giữ nguyên; không sửa model các yêu cầu đã gửi. Danh sách không
xác nhận hạn mức Free Tier, quyền inference hoặc tương thích video/schema.
Đã phục hồi egress Docker trong nghiệm thu; hai website HTTP200,23cron/worker
phục hồi. Không gửi video để test.78test dev đạt, chưa QA trực quan/commit/push.
Full backup/receipt: gemini-models-release-20261118; xem PROJECT_HANDOFF.md.

**Dev18/11/2026 — lựa chọn model:** form cấu hình có dropdown Gemini và nút
**Cập nhật danh sách model**. Nút này chỉ GET model metadata bằng key đã lưu,
không gửi video; danh sách được cache, hỗ trợ phân trang, giữ lựa chọn hiện tại
khi API lỗi hoặc bỏ model. Thay/xóa key làm mất cache. Model chuyên ảnh/giọng nói
và embedding không được liệt kê cho báo cáo video-to-text. Danh sách không xác
nhận quyền inference, Free Tier, quota hoặc tương thích video/schema; cần thử
báo cáo riêng sau khi chọn. review_model vẫn Char để bảo toàn lịch sử, chỉ UI dùng
Selection. Bản neutralized không gọi API thật; kiểm tra dev dùng mock. Chưa deploy.

**OpenAI dự phòng:** chưa triển khai. ChatGPT Plus không bao gồm API thông thường;
API có key/billing riêng. Sign in with ChatGPT plan usage là cơ chế riêng cho app
đủ điều kiện/đăng ký; preview không nhận audio/video/Files upload/transcription,
nên cần xử lý audio và khung hình riêng, không thay trực tiếp Gemini video.
Nguồn chính thức đã đối chiếu18/11: [Plus](https://help.openai.com/en/articles/6950777-what-is-chatgpt-plus),
[SIWC](https://developers.openai.com/siwc/quickstart),
[giới hạn input](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations).

**Hiện hành17/11/2026:** production17.0.2.3.5, Gemini3.8-flash, sync/Free Tier;
chỉ gửi inference00:30–05:30VN, tối thiểu2phút giữa các lượt. Ban ngày vẫn chuẩn bị
Drive.503 chờ riêng báo cáo;429 tôn trọng cooldown/quota chung. Không tự gửi lại
yêu cầu mất phản hồi38/104. Xem [lịch phân tích](AI_NIGHT_RECOVERY.md) và phần
Hiện trạng nhanh trong PROJECT_HANDOFF; các model/version/Batch bên dưới là lịch sử.

Addon: `edu_session_review`, phụ thuộc `edu_video`. Chỉ quản lý GVNN xem/tạo/hủy báo cáo.
Không chấm điểm hay tự quyết định đánh giá nhân sự.

Production [.128](KIMACADEMY_SERVER_128.md) đã chạy `17.0.2.3.2`, worker bật, chế độ
sync/Free Tier. Cột **Đã có nhận xét** ở list Buổi học và Video buổi học tự check nếu
có ít nhất một báo cáo done trong lịch sử; vẫn check khi lần phân tích lại chưa xong.
Các mục Batch bên dưới mô tả khả năng code/hướng xử lý cũ, không phải chế độ đang dùng.

## Cấu hình

### Lựa chọn hiện tại: Free Tier, tuần tự (03/11/2026 10:17 UTC+7)

Production dùng `review_execution=sync`, `review_enabled=True`, model
`gemini-3.5-flash-lite` qua Standard generateContent bằng key hiện có. Không dùng Batch
hoặc bật Billing. Global advisory lock bảo đảm một báo cáo AI chạy tại một thời điểm.
Các báo cáo 39 và 47 chưa gửi inference đã chuyển sang sync trên cùng bản ghi.
Giới hạn Free Tier vẫn áp dụng; HTTP429 thử lại có giới hạn. Mất phản hồi sau POST
không tự gửi lại. Phần Batch bên dưới là khả năng đã triển khai và lịch sử, không phải
chế độ production đang dùng. Khi tạo môi trường mới chọn trực tiếp vì default code còn Batch.

### Xử lý nền Batch (03/11/2026)

Từ `17.0.2.3.0`, cấu hình **Cách phân tích** mặc định là Batch theo lựa chọn của
người dùng. Giữ nguyên model và tiêu chí; mỗi báo cáo chụp lại chế độ lúc xếp hàng.
Batch có thể cần khoảng 24 giờ. Cron chỉ gửi một yêu cầu tạo, lưu UUID trước POST và
lưu mã `batches/...` ngay khi nhận; sau đó chỉ GET lấy kết quả. Mất phản hồi tạo tác vụ
thì dò lại UUID trong danh sách, không tự POST thêm. Không tìm thấy ngay không có nghĩa
yêu cầu chưa tới Google. Thời hạn bảo vệ là 36 giờ kể từ lúc gửi, không tính từ lúc xếp hàng.

Lỗi lấy kết quả có retry giới hạn; nút **Lấy lại kết quả tác vụ cũ** tiếp tục GET/dò mã,
không tạo phân tích mới. Không tự đổi một yêu cầu đồng bộ đã mất kết quả thành Batch:
việc đó cần quyền tạo lượt mới. Dọn nguồn chỉ sau khi hoàn tất hoặc xác nhận hủy tác vụ;
lỗi retrieval giữ nguồn để có thể lấy lại kết quả. Phản hồi Batch được giữ riêng nội bộ.

Hai cờ `join_confirmed` và `already_present_at_start` cùng True được hạ thành chưa
xác định thời điểm vào lớp, có ghi chú cần đối chiếu. Không suy ra đi trễ hoặc có mặt từ
đầu, vẫn giữ dẫn chứng tham gia và báo cáo giáo viên. JSON gốc không bị sửa.

Người dùng đã cho phép phân tích lại **đúng một lần báo cáo 32** bằng Batch; receipt
`edu_session_review.batch_recovery_20261103` chống tạo lặp. Không dùng quyền này để
phân tích lại báo cáo 38. Bản thay thế của báo cáo 10 là 46 và đã hoàn tất.

Từ `17.0.2.3.1`, lỗi tạo Batch lưu lại `status` có cấu trúc của Google. Với
`FAILED_PRECONDITION`, giao diện nói rõ project API key phải thuộc Paid Tier và đã bật
Billing. Báo cáo/file đã upload được giữ tạm; nút **Gửi lại tác vụ nền** tiếp tục chính
báo cáo đó sau khi sửa cấu hình, không tạo bản ghi mới. Batch không khả dụng ở Free Tier.

### Xử lý lỗi kết nối (02/11/2026)

Từ `17.0.2.2.1`, lỗi ghi rõ bước Drive/upload/chờ phân tích/kiểm tra kết quả và
loại lỗi kỹ thuật, không ghi khóa, URL phiên upload hay nội dung exception mạng.
Upload Gemini đọc `X-Goog-Upload-Chunk-Granularity` của phiên, tiếp tục từ offset máy chủ xác nhận, chờ tối đa 90 giây
mỗi request tải chunk. Inference chờ tối đa 180 giây; Odoo dành 300 giây cho cron,
giữ nguyên giới hạn HTTP. Không dùng timeout cron ngắn hơn request inference.

Lỗi trước inference tiếp tục theo cơ chế thử lại giới hạn. Mất phản hồi sau khi
đã gọi inference giữ cờ chưa xác nhận, không tự lặp yêu cầu có thể tính phí.
Phản hồi inference đã nhận được giữ riêng để kiểm tra nếu JSON kết quả không hợp lệ.
Không tự chạy lại các bản ghi cũ đang lỗi chỉ vì nâng cấp module.

Từ `17.0.2.2.2`, nhận định không thấy học sinh thiếu dẫn chứng từng phần sẽ được
hạ thành chưa xác định/cần đối chiếu; không công bố là vắng. Cờ có mặt từ đầu video
mâu thuẫn với mốc xuất hiện sẽ không được dùng để suy ra giờ vào lớp. Những trường
hợp này không làm mất phần đánh giá giáo viên đã có dẫn chứng hợp lệ. Vẫn từ chối
sai danh tính, mốc vượt video và cảnh báo trễ/tập trung không có căn cứ. JSON gốc
được giữ nguyên; có thể kiểm tra lại kết quả đã lưu mà không gọi Gemini thêm lần nữa.

Từ `17.0.2.2.3`, kích thước phần tải căn theo header do Gemini trả về (production:
8 MiB), không được tùy ý giảm thành 4 MiB. Header được lưu từ lúc tạo phiên và đọc
lại khi query tiến độ. Phần cuối có thể nhỏ hơn; chỉ finalize rỗng nếu server đã
nhận đủ dữ liệu. Sai căn offset hoặc header không hợp lệ phải dừng trước khi gửi.
Đã xác nhận trên phiên thật: 8 MiB được nhận, trong khi lỗi hàng loạt ở bản trước
là HTTP 400 do dùng 4 MiB trái với giới hạn phiên. Có kiểm thử hồi quy riêng cho
trường hợp hạ mục tiêu chunk xuống 4 MiB nhưng header vẫn yêu cầu 8 MiB.

Từ `17.0.2.2.4`, hiển thị tiến độ tải theo byte Gemini xác nhận. Nếu một phản hồi
bị mất nhưng query tiếp theo xác nhận đã nhận thêm byte, ngân sách thử lại được
đặt lại vì upload vẫn tiến triển; nếu offset đứng yên thì vẫn giữ giới hạn thử lại.
Không áp dụng quy tắc này cho inference chưa xác nhận. Không chấp nhận offset
lùi và không đổi offset do client đoán. Lỗi tạm chờ retry hiển thị cảnh báo, phân
biệt với tác vụ đã dừng lỗi.

1. Cài addon, vào **Cấu hình → Kết nối dịch vụ → Google Drive / YouTube**.
2. Nhập API key Gemini bằng ô mật khẩu và lưu. Ô này không đọc lại giá trị key đã lưu.
   Không đưa key vào Git, file cấu hình trong repo hay log. API key riêng với OAuth Google.
3. Chọn model có video + JSON structured output; mặc định `gemini-3.5-flash-lite`.
   Bấm **Kiểm tra kết nối Gemini** để kiểm tra key/model; nút này chỉ đọc metadata model,
   không khẳng định hạn mức hoặc khả năng phục vụ inference tại mọi thời điểm.
4. Kết nối Drive, bật **Cho phép phân tích Gemini**. Bật tùy chọn tự động nếu muốn xử lý
   khi gắn/thay link. Việc bật gửi video đến Google Gemini; thống nhất phạm vi sử dụng dữ liệu
   và điều khoản dự án Google trước khi bật. Không cần công khai video.
5. Mặc định tối đa 10 phần, tổng 1024 MB và 120 phút. Cron chạy mỗi phút.

## Sử dụng

Mở buổi học → **Nhận xét AI** → **Phân tích / phân tích lại**. Mở **Xem nhận xét** để đọc:
thời lượng video, thời gian dạy/học ước lượng, mức tương tác, nhận xét chung,
điểm mạnh và điểm cần cải thiện có dẫn chứng `Phần N mm:ss–mm:ss`.

Từ tiêu chí **2.0**, báo cáo gồm bốn phần chính:

1. Thời gian giảng dạy / tổng video theo `phút:giây`, tỷ lệ và mốc giáo viên thực sự bắt đầu dạy.
   Loại chờ học sinh, kiểm tra thiết bị, chuẩn bị và gián đoạn ngoài bài; học sinh luyện tập
   và suy nghĩ có chủ đích vẫn thuộc hoạt động giảng dạy. Nhiều video được cộng các khoảng hợp lệ.
2. Nội dung thực tế đã dạy: chủ đề, từ/cấu trúc nghe rõ, kỹ năng và hoạt động, có mốc dẫn chứng.
3. Nhận xét chất lượng, ưu điểm và góp ý kèm hành động cải thiện cụ thể.
4. Điểm /10 do server cộng từ bốn tiêu chí /2,5: nội dung, hướng dẫn/sửa lỗi, tương tác,
   tổ chức/thời gian. Từng điểm có lý do và dẫn chứng; thiếu dữ liệu thì để chưa chấm, không gán 0.

Schema gửi Gemini bỏ các ràng buộc độ dài mảng lồng nhau để tránh lỗi `INVALID_ARGUMENT`
ở bộ tạo structured output. Giới hạn nội dung/ưu điểm/góp ý/dẫn chứng vẫn được kiểm tra
tại server trước khi công bố báo cáo; không bỏ kiểm tra dữ liệu.

Báo cáo cũ được giữ nguyên và ghi rõ chưa có tiêu chí mới. Bấm **Phân tích lại** để tạo
phiên bản mới; không tự chấm thêm điểm cho nhận xét cũ hoặc tự chạy lại toàn bộ video.

## Xem trên lịch tuần của giáo viên

### Cảnh báo học sinh — tiêu chí 2.1 (02/11/2026)

- Mỗi lần yêu cầu chụp danh sách học sinh và thời lượng theo lịch. AI nhận các tên
  hiển thị để đối chiếu lời gọi/tên trong phòng học; không nhận dạng khuôn mặt.
  Học sinh không ghép được danh tính phải được ghi là chưa xác định, không bịa kết quả.
- Báo cáo có từng học sinh, mốc xuất hiện/join `Phần N · MM:SS`, dẫn chứng tham gia,
  dấu hiệu gián đoạn tập trung/tham gia và số học sinh có cảnh báo. Không coi tắt
  camera, nhìn sang chỗ khác hoặc im lặng suy nghĩ là mất tập trung.
- Chỉ tính trễ khi có sự kiện vào lớp rõ ràng và trong cùng phần với mốc bắt đầu
  dạy đã xác định. Server tính độ trễ, trình bày cả phút:giây/phút, thời lượng theo
  lịch, thời lượng thực dạy và tổng video. Không lấy lần đầu phát biểu làm giờ vào.
  Không cộng các đoạn rời để suy ra trễ; không giả định video bắt đầu đúng giờ học.
  Mốc bắt đầu video là 00:00 của từng phần; chưa biết giờ quay thực tế trên đồng hồ.
- Không thấy học sinh trong toàn bộ bản ghi là cảnh báo cần xác nhận vắng,
  không phải kết luận điểm danh. Phải có dẫn chứng cho từng phần; thiếu đoạn hoặc
  không rõ danh tính thì dùng chưa xác định. Không tự cập nhật điểm danh, học phí,
  lương hay chấm điểm học sinh từ báo cáo này.
- Đổi danh sách/tên học sinh hoặc thời lượng sau khi yêu cầu sẽ làm báo cáo cũ
  được đánh dấu cần đối chiếu lại. Không tự chạy lại video khi sửa điểm danh.
- Nội dung hiện trong form nhận xét, tab Nhận xét AI của buổi học và modal riêng
  của giáo viên. Không xuất cảnh báo học sinh lên mô tả/bình luận YouTube hay lịch
  công khai. Báo cáo cũ giữ nguyên; muốn có tiêu chí mới phải Phân tích lại.

- Lịch tuần có cột **YouTube**, liệt kê link hợp lệ của tất cả phần video theo số phần.
- Cột **Actions** có nút icon **Session Review**. Trên link cập nhật riêng của giáo viên,
  nút mở modal đọc nhận xét mới nhất: tổng kết, nội dung đã dạy, thời gian, ưu điểm/góp ý,
  điểm từng tiêu chí, căn cứ chấm điểm, tương tác, chất lượng bản ghi và nguồn video.
- Link công khai chỉ hiện link YouTube; nút đọc nhận xét bị vô hiệu hóa. Nội dung AI
  không được nhúng vào HTML lịch, chỉ tải khi mở modal bằng token đúng giáo viên/buổi học.
- Endpoint POST `/weekly-schedule/session-review` kiểm tra CSRF, token giáo viên đang hoạt động
  và quyền sở hữu buổi học. Phản hồi không cache, không trả lỗi nội bộ hay JSON thô của AI.
- Mở modal chỉ đọc kết quả đã lưu, không chạy lại AI hoặc sửa điểm danh/link video.

Hoạt động dạy/học tính cả học sinh luyện tập, sửa lỗi và thời gian suy nghĩ có mục đích;
không đồng nhất với thời gian giáo viên nói. Thời lượng video lấy từ metadata Gemini,
tổng hoạt động được tính từ các khoảng hợp lệ, không chồng lặp. Thiếu dữ liệu thì ẩn tỷ lệ,
không ép điểm hoặc tự suy đoán. Quản lý cần kiểm tra dẫn chứng trước khi dùng nhận xét.

Tự động chỉ xếp hàng link mới/thay đổi, không quét video cũ. Tác vụ không phụ thuộc việc
đã có YouTube và không cản upload. Nhiều phần được phân tích chung. Thay link đánh dấu
báo cáo cũ không còn khớp; phân tích lại tạo phiên bản mới. File Drive bị sửa nhưng giữ nguyên
URL cần bấm phân tích lại thủ công. Không tự phát hiện chỉnh sửa trên Drive.

## Vận hành

- File tải từ Drive được xác minh MD5, tải/upload từng khối, nối lại bằng offset phía Gemini.
  Cache riêng `data_dir/edu_session_review/<database hash>/<part id>.video`, không dùng hay xóa
  cache YouTube/filestore. File local được xóa sau khi Gemini nhận file.
- Khi xong/lỗi/hủy, dọn file trên Gemini; nếu lỗi thì ghi `cleanup_pending` để cron thử lại.
  Tác vụ trực tiếp quá 24 giờ bị dừng; Batch có 36 giờ từ lúc gửi để nhận kết quả.
  Chờ xác nhận hủy trước khi xóa nguồn của Batch. Không xóa Drive/YouTube.
- Production gọi generateContent tuần tự; code cũng còn hỗ trợ Batch nếu được chọn riêng,
  không giữ cuộc hội thoại Interactions.
  Việc xử lý dữ liệu phía nhà cung cấp vẫn theo điều khoản và cấu hình dự án Google.
- HTTP quá tải/hạn mức được thử lại tối đa 3 lần. Yêu cầu phân tích mất phản hồi không
  được gửi lại tự động vì có thể phát sinh chi phí trùng; tạo lần phân tích mới sau khi kiểm tra.
- Mỗi báo cáo lưu người yêu cầu, model, phiên bản prompt, link nguồn và kết quả đã xác thực.
  Từ prompt 1.1, AI trả mốc `MM:SS`; server quy đổi sang giây và kiểm tra giới hạn video,
  tránh nhầm `29:46` thành 2946 giây. Kết quả JSON bị từ chối cũng được lưu nội bộ để chẩn đoán,
  không hiển thị thành báo cáo hợp lệ và không tự gửi lại yêu cầu phân tích.
- Database neutralized không chạy gửi video. Môi trường local sao chép production vẫn cần
  kết nối Drive riêng; không tự sao chép OAuth/token production vào local.
- Các bài test dùng mock mạng và thư mục tạm; không dùng video học sinh hoặc key thật.

## Menu Xử lý Drive → Nhận xét — chỉ dev .105, 11/11/2026

Đã nâng edu_session_review lên 17.0.2.3.5 trên dev, chưa deploy production.
Menu dưới Lịch học, ngay sau Xử lý Drive → YouTube; chỉ Quản lý theo ACL review
hiện hữu. Mỗi dòng là một lần phân tích, không phải kết luận video hiện tại lỗi
nếu báo cáo cũ đã được thay thế bởi báo cáo done. List readonly 40 dòng/trang,
ngày/tuần/GV, số video, trạng thái, bước xử lý, % byte Gemini đã nhận, thời gian
thử lại và lỗi. 100% tải video không đồng nghĩa đã có nhận xét. Bước lỗi lấy
last_error_stage khi failed để không bị cleanup che; next_attempt chỉ hiện cho
lượt đang chờ retry, không hiện lịch cleanup như một lịch phân tích lại.
Nút Cập nhật tiến độ chỉ reload, không gọi Google/tạo/retry lượt phân tích.
Bộ lọc xử lý/lỗi/done/hủy/chờ thử lại, tìm theo GV/tuần/buổi/ngày/nội dung lỗi.
Mở dòng/Chi tiết dùng form nhận xét có sẵn, có từng video nguồn và tiến độ phần.

Source mới models/review_monitor.py, views/review_monitor.xml và 3 test mới.
3 tests đạt (0 lỗi) trên gvnn_video_test_20261109, dùng mock không gửi mạng.
Đã upgrade đúng addon bằng Dev-105.ps1, backup DB trước upgrade, neutralize lại;
menu/action/views/read 40 bản ghi đạt, 59 reviews/320 buổi giữ nguyên, cron 0,
Google/Gemini gửi thật tắt, HTTP 200. Action dev 304, menu 258.
Gói/backup source/log: C:\ProgramData\KimAcademySourceCopies\review-monitor-dev-20261111.
Chưa commit/push. Production hiện vẫn review 17.0.2.3.4.

Audit AI production trước yêu cầu menu: 74 done/22 failed lịch sử/1 processing;
xét mới nhất mỗi buổi: 71 done/10 failed/1 processing. R97 đang upload, bị
ConnectionError nhưng chưa inference; không reset. R94 canDownload=false được
Google xác nhận GET metadata, cần chủ file cấp quyền tải; không né quyền. R89
HTTP503 đã hết retry; R60 có JSON lưu nhưng evidence học sinh start=end=7 giây
bị validator từ chối; chưa sửa JSON hoặc validator. R59/57/56/53 OAuth lỗi cũ,
metadata hiện đọc/tải được, chưa requeue. R58 tương tự nhưng tuần khóa; R38 mất
phản hồi và tuần khóa, R76 chưa xác nhận inference: không tự chạy lại. Chưa có
thay đổi code/config/ledger production trong audit, không tạo inference mới.
Việc sửa lỗi AI triệt để trước yêu cầu menu vẫn chưa hoàn tất; không coi menu
quan sát là bản sửa nguyên nhân lỗi. Audit/log an toàn tại incoming\ai-audit-20261111
và artifacts/ai-audit-20261111 ở máy D:, không có key/URL video/phản hồi AI thô.
## Đã deploy menu GVNN, icon và màn hình theo dõi AI — 11/11/2026

Production .128 đã nhận đúng 11 file từ dev .105 sau đối chiếu baseline:
GVNN giữ 17.0.1.19.1, Video giữ 17.0.1.11.0, Review lên 17.0.2.3.5.
Cây cuối: Lịch học → Buổi học → Điểm danh / Video; Tuần học giữ trực tiếp;
Lịch học → Xử lý → YouTube / Nhận xét AI. Toàn bộ 28 menu con active của GVNN
có Font Awesome sẵn có, giữ tên ngắn/action/thứ tự/quyền đã duyệt.
Màn hình Nhận xét AI readonly, action 304, có bước xử lý/% byte upload/thử lại/lỗi,
search/filter và Chi tiết. Chỉ Quản lý được xem như quyền review hiện hữu.

Đã chạy lại 3 test TestReviewMonitor đạt (0 failed/0 errors) trên DB thử;
production đã upgrade cả 3 addon, kiểm tra cây menu/quyền/view/read 40 báo cáo,
kế thừa template desktop/mobile và bundle backend/web đạt. So hash đủ 11 file;
HTTPS/web/tunnel/Công dân số HTTP 200, bridge healthy. Chưa có kiểm tra trực quan
browser 390px; không suy test template thành UI/performance test.

Backup DB/Odoo/Zalo/source và checksums:
C:\KimAcademy\backups\gvnn-menus-monitor-20261111.
Gói/script/log: C:\KimAcademy\incoming\gvnn-menus-monitor-20261111.
Receipt đã khôi phục: /var/lib/odoo/gvnn-menus-monitor-20261111-flags.restored.json.
Đã pause/đợi checkpoint, giữ nguyên hash 366 buổi/543 điểm danh/3 recording parts/
94 video jobs/97 reviews/100 AI parts và kỳ lương/6 dòng lương/6 đơn giá/7 tuần.
Khôi phục đúng worker video/AI=True và 23 cron. Không tạo hoặc retry inference,
không reset ledger hay bật Batch/Billing. Màn hình quan sát không sửa các lỗi
AI đã audit trước đó; việc khắc phục nguyên nhân AI vẫn cần tiếp tục riêng.

Các mục dev-only về màn hình theo dõi/cây menu/tên/icon phía trước đã được deploy
theo mục này. Source .105 được giữ nguyên; chưa commit/push trong đợt deploy.
