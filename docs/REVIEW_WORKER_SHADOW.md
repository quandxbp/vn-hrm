# Kim Worker: review worker nội bộ (chính thức, so sánh, Gemini dự phòng)

Addon `edu_review_shadow` gửi video buổi học sang review worker nội bộ (`services/review-worker`, máy
10.77.160.36), lưu kết quả vào model riêng `edu.session.review.shadow`. Từ 23/11/2026 Kim Worker là nguồn
**chính** cho buổi chưa có nhận xét (mục *Ưu tiên Kim Worker*), Gemini là dự phòng. Với buổi đã có báo cáo
Gemini, worker chỉ chạy để so sánh và không ghi vào báo cáo Gemini, buổi học, điểm danh, khóa tuần, cảnh báo
thời lượng hay gợi ý học phí/lương.

Menu: *Xử lý video → So sánh worker AI* (chỉ quản lý giáo vụ).

## Quyết định đã duyệt (23/11/2026)

- Phần hỏi chuyện khởi động bằng tiếng Anh ("How are you?", "Did you go out today?") **tính là dạy**.
  Lời chào đơn thuần, chờ học sinh, kiểm tra mic/camera không tính.
- Lời văn nhận xét và điểm rubric dùng **Gemini text Free Tier** (người dùng chọn 23/11/2026), một lần gọi
  mỗi buổi: `SYNTH_REDUCE_BACKEND=gemini`, `GEMINI_MODEL=gemini-3.5-flash` (bucket quota khác model video
  production). Free Tier có thể dùng dữ liệu để huấn luyện, nên chỉ gửi transcript đã thay tên học sinh, kể cả
  tên ASR viết gần giống ("Ellie" ~ ELLY); không gửi video/âm thanh/khung hình/ID Odoo.
- Nhãn hoạt động, mốc bắt đầu/kết thúc và thời gian dạy vẫn tính trên VPS (model local + quy tắc).
- Key nằm ở `GEMINI_API_KEY` trong `E:\KimReview\app\.env.worker` (bản sao key Free Tier đang lưu ở cấu hình
  Gemini production). Đổi key trong Odoo thì phải cập nhật file này. Không ghi vào Git, chat hay log.
- Chốt điểm cố định: tiêu chí > 2.0 cần ít nhất 2 dẫn chứng hợp lệ, nếu không giới hạn ở 2.0.
- Chạy shadow 1–2 tuần trước khi quyết định thay Gemini.

Benchmark 23/11/2026 (worker / Gemini video): buổi 42 điểm 8.0/6.5, dạy 28.1/28.1 phút; buổi 187 điểm 7.5/8.4,
dạy 51.7/32.2 phút (Gemini bỏ sót đoạn sau 19:30); buổi 27 điểm 7.5/7.0, dạy 54.0/53.8 phút. Mốc bắt đầu lệch
≤ 6 giây. Lời gọi Gemini text mỗi buổi khoảng 8 giây, 7–10 nghìn token vào. Điểm giữa hai lần chạy dao động
khoảng ±0.5 nên chỉ đánh giá lệch điểm trên nhiều buổi.

## Trạng thái production

Đã cài và bật trên .128/kimacademy ngày 23/11/2026: `enabled_since` = `2026-11-23 01:21:49` (UTC),
`daily_limit` = 20, cron 5 phút đang chạy. Backup trước cài: `C:\KimAcademy\backups\review-shadow-prod-20261123`.

## Báo cáo chính thức cho buổi chưa có nhận xét (từ 23/11/2026)

Người dùng duyệt: buổi đã dạy, có Drive, **chưa có báo cáo done** (chưa có báo cáo hoặc chỉ có báo cáo lỗi,
kể cả 24 buổi Gemini mất phản hồi) được chạy bằng worker và tạo **một báo cáo AI mới** `model_name =
kim-worker/<model>`. Báo cáo này dùng cho buổi học, cảnh báo thiếu thời lượng, gợi ý học phí/lương và trang
giáo viên như báo cáo Gemini. Báo cáo lỗi cũ giữ nguyên (không reset `analysis_started`).

- Xếp hàng: `env['edu.session.review.shadow']._queue_official()` (idempotent theo mã tác vụ, cũ nhất trước).
  Ngày 23/11 đã xếp 61 buổi (26/10–18/11).
- Tuần tự: chỉ một buổi nằm trên worker; buổi sau chỉ upload khi không còn dòng `waiting`.
- Chỉ tạo báo cáo khi lúc đó buổi vẫn chưa có báo cáo done, không có lượt Gemini đang chạy, Drive/học viên/
  thời lượng lịch không đổi, tuần chưa khóa và không đang giữ khóa tuần tự Gemini (87425, 0). Ngược lại kết quả
  chỉ ở dòng worker với lỗi `not_published:<lý do>`.
- Chế độ so sánh không lấy báo cáo `kim-worker/*` làm báo cáo Gemini.

## Ưu tiên Kim Worker, Gemini dự phòng (17.0.1.2.0)

Bật bằng tham số `edu_review_shadow.prefer_worker_since` = mốc UTC `YYYY-MM-DD HH:MM:SS` (để trống = tắt, quay về
Gemini tự xếp hàng như cũ). Khi bật:

- Thêm/sửa link Drive **không** tự tạo lượt Gemini. Cron worker (5 phút) tự xếp mọi buổi đã dạy, có Drive, chưa có
  báo cáo done, tuần chưa khóa.
- Lượt Gemini tự xếp **trước mốc**, chưa tới inference (`analysis_started`, batch, provider response, result đều trống)
  và không phải *Phân tích ngay* được hủy (`cancelled`, dọn file tạm, ghi chú "Đã chuyển sang Kim Worker") đúng lúc
  buổi vào hàng worker, trong khóa tuần tự Gemini (87425, 0). Không lấy được khóa thì để lượt sau.
- Lượt Gemini đã gửi inference, *Phân tích ngay*, hoặc tạo sau mốc (bấm tay/dự phòng) giữ buổi ở Gemini: worker không
  nhận buổi đó. Nếu worker đã xong mà buổi còn lượt Gemini mở, worker **chờ** (`publish_wait:gemini_in_progress`,
  thử lại 15 phút); Gemini xong trước thì `not_published:already_reviewed`, Gemini lỗi thì báo cáo worker được lưu.
- Nút **Phân tích** trên buổi đã dạy chưa có nhận xét gửi buổi cho worker và đưa lên đầu hàng (`priority`). *Phân tích
  ngay* (chọn model Gemini), *Phân tích lại* buổi đã có nhận xét, buổi chưa xác nhận dạy, hoặc video worker đã kết thúc
  lỗi vẫn dùng Gemini. Trang Nhận xét AI của buổi hiện dòng trạng thái Kim Worker (vị trí hàng đợi/bước/lỗi).
- Dòng worker lỗi (`failed`, kể cả Drive/transport sau 6 lần) hoặc kết quả không dùng được
  (`not_published:parts_mismatch`, `not_published:create_*`) được xét dự phòng **một lần**: tạo một lượt Gemini mới
  (`fallback_note=gemini_queued`) trừ khi buổi đã có báo cáo done, đang có lượt Gemini mở, có dòng worker mới hơn,
  Gemini tắt, hoặc từng có lượt Gemini **mất phản hồi** (`unknown_gemini_attempt`, không tạo lượt mới theo quy tắc).
- Thứ tự chạy: bấm tay → báo cáo chính thức → so sánh; vẫn chỉ một buổi trên worker.

## Hạn mức Gemini Free Tier (worker, từ 25/11/2026, addon 17.0.1.3.0)

Sự cố 23–25/11: hạn mức ngày của `gemini-3.5-flash` Free Tier chỉ đủ khoảng 15–18 buổi; sau đó mọi buổi lỗi
`worker:LLMError:gemini_http_429` sau 3 lần chạy (khoảng 45 phút mỗi buổi) và bị chuyển sang Gemini video dự phòng.
Người dùng duyệt phương án A + B2 và dọn dữ liệu:

- Worker (`.env.worker`): `GEMINI_FALLBACK_MODELS=gemini-3.5-flash-lite` (hạn mức riêng), `GEMINI_QUOTA_RESET_UTC_HOUR=8`.
  Lỗi 429 *theo ngày* (đọc `quotaId ...PerDay` trong phản hồi, không log nội dung) chặn model đó đến 08:05 UTC
  (15:05 VN) và chuyển sang model sau; 429 *theo phút* chờ ngắn rồi thử lại. Hết mọi model: job **không lỗi**, quay
  lại hàng đợi với `stage=quota_wait`, giữ chép lời/khung hình đã tính, không tính lượt chạy; runner nghỉ tới giờ
  reset. Trạng thái hạn mức lưu ở `E:\KimReview\data\gemini-quota.json`. Model đã viết nhận xét ghi trong
  `llm_usage.reduce_model` → `model_name = kim-worker/<model>` để so chất lượng flash và flash-lite.
- Odoo: dòng worker lỗi chỉ vì hạn mức (`gemini_http_429`/`gemini_quota`) **không** dự phòng sang Gemini
  (`fallback_note=quota_requeue`); cron tự tạo lượt worker mới với mã tác vụ mới (`make_official_key(..., rerun=n)`,
  worker không bao giờ chạy lại mã đã lỗi), dòng cũ ghi `requeued`. Lượt Gemini dự phòng chưa gửi của dòng đó bị hủy
  trong khóa 87425 (`requeued:gemini_cancelled`); lượt Gemini đã gửi/đang chạy giữ nguyên và buổi ở lại Gemini.
- Trang Nhận xét AI hiện "đang chờ hạn mức Gemini miễn phí của ngày mới (khoảng 15:00)" khi job ở `quota_wait`;
  nút *Phân tích* trên buổi lỗi hạn mức đưa buổi lại worker (ưu tiên), không gọi Gemini.
- Truy cập: .36 chỉ mở cổng 22/8090 cho .128; SSH tới .36 qua .128 (ProxyCommand). Backup worker trước khi thay:
  `E:\KimReview\backups\worker-quota-20261125`.

## Đoạn dạy nổi bật để cắt (addon 17.0.1.4.0, worker reduce v3)

Người quản lý muốn biết đoạn 2–5 phút dạy/tương tác tốt nhất để tự cắt đăng nền tảng khác.

- Không thêm lượt gọi AI: chính lượt Gemini viết nhận xét (đã đọc toàn bộ bản ghi) trả thêm `highlights`
  gồm tối đa 2 đoạn `start_id`/`end_id` (mã câu S..) kèm lý do. Worker đổi mã sang MM:SS cố định
  (`synth.highlight_clips`): cùng một phần, cắt tại cuối câu để ≤ 5 phút, đoạn một câu được nới tới khoảng 90 giây,
  đệm 2 giây hai đầu, ≥ 80% nằm trong thời gian dạy, không chồng nhau. Không đủ dữ liệu thì không có đoạn.
- Khóa `highlights` nằm ngoài schema báo cáo Gemini: `edu_review_shadow` tách khóa này trước `validate_report`;
  đoạn sai (khác phần, vượt thời lượng, ngoài 30–330 giây) bị bỏ, không làm lỗi cả báo cáo. Kết quả gốc giữ trong
  `result_json`.
- Hiển thị: mục *05 · Đoạn dạy nổi bật để cắt* trong form nhận xét, khối tương ứng ở tab Nhận xét AI của buổi học
  (link YouTube `&t=<giây>` nếu phần đó đã có link YouTube), và menu *Xử lý → Đoạn dạy nổi bật* (cạnh *Nhận xét AI*) (lọc giáo viên,
  tương tác tốt, điểm từ 8).
- **Thứ tự deploy bắt buộc:** upgrade `edu_review_shadow` 17.0.1.4.0 trên Odoo **trước**, rồi mới thay worker.
  Odoo cũ kiểm tra đúng tập khóa nên sẽ từ chối kết quả có `highlights` (`invalid_result:schema`).
- Nhận xét worker mới tự có đoạn nổi bật. Báo cáo cũ (worker hoặc Gemini) dùng nút **Tìm đoạn nổi bật**
  (17.0.1.5.0, người dùng chọn 28/11/2026; nút *Phân tích lại* vẫn là Gemini): tạo dòng `mode=highlight`
  ưu tiên, `target_review_id` = báo cáo đang xem, mã tác vụ `highlight|...` riêng. Worker chạy lại toàn bộ
  (tải video, chép lời, một lượt Gemini, khoảng 30–45 phút); khi xong **chỉ** ghi `highlight_*` vào báo cáo đích
  nếu báo cáo còn `done` và cùng chữ ký Drive (`fallback_note` = `attached:N` / `none` /
  `not_attached:review_changed`). Không tạo báo cáo mới, không đổi điểm/nhận xét, lỗi không dự phòng Gemini;
  bấm lại khi đã xong/lỗi tạo lượt mới, đang chạy thì không tạo thêm. Tuần đã khóa vẫn dùng được (chỉ đọc video,
  không ghi buổi học/lương).

## Tạo Video Highlight (addon 17.0.1.9.0, production từ 14/12/2026)

Cắt các đoạn nổi bật thành MP4 để quản lý tải về. Không dùng AI, không đổi nhận xét, buổi học hay lương.

- Nút **Tạo Video Highlight** (buổi học, form nhận xét) mở cửa sổ chọn đoạn và sửa mốc. Mốc AI gốc giữ nguyên.
  Đoạn dài 5 giây–10 phút, tối đa 5 đoạn mỗi lần. Link Drive đổi sau khi phân tích thì bị chặn.
- `edu.session.clip.job` là một tác vụ worker, `edu.session.clip` là từng clip. Đoạn cùng mốc đang cắt hoặc còn hạn
  không cắt lại. Clip lỗi hoặc hết hạn có nút *Tạo lại*.
- Chỉ gửi các phần video có đoạn được chọn qua `/v1/clips` (tối đa 2 GB mỗi phần). Cron riêng `cron_clips`,
  khóa (87426, 1), không chờ lượt phân tích đang chạy.
- Worker (`review_worker/clips.py`) có thư mục, DB và luồng riêng tại `<data_dir>/clips`. Mã hóa lại H.264/AAC để đúng mốc,
  xóa video gốc khi cắt xong. Clip giữ 30 ngày tính từ lúc xong. Biến tùy chọn: `WORKER_CLIP_THREADS` (2),
  `WORKER_CLIP_RETENTION_DAYS` (30).
- Tải qua `/edu-highlight/clip/<id>`: chỉ quản lý đã đăng nhập, Odoo chuyển tiếp file và không giữ bản sao.
- Bản worker cũ treo khi hai lượt gửi video chồng nhau (giữ khóa trong lúc chờ dữ liệu). Bản mới đã sửa.
- **Thứ tự deploy bắt buộc:** worker .36 trước, upgrade `edu_review_shadow` sau, cuối cùng mới bật `cron_clips`.
  Cron cài ở trạng thái tắt (.128 đã bật, .105 giữ tắt), khi tắt thì nút báo chưa bật và không xếp hàng.

## Tách bài Speaking Test, bước 1 (addon 17.0.1.11.0, 15/12/2026)

Mỗi học sinh trong buổi testing được tách thành một đoạn riêng. Giáo vụ chia đoạn trên bản xem trước 480p. Bước 2
sẽ cắt các đoạn và đăng YouTube công khai vào một playlist. Bước 3 sẽ để AI đề xuất đoạn.

- Nút **Tách bài Speaking Test** chỉ hiện cho quản lý, trên buổi có loại *Buổi testing*. Nút mở màn hình
  `edu_test_split_editor` gồm trình phát, thanh thời gian nối các phần video và bảng đoạn.
  - Trên thanh thời gian: kéo hai mép một đoạn để chỉnh điểm đầu và cuối.
  - Trong bảng đoạn: nhập mốc dạng `P2 06:48`, chỉnh từng giây bằng ‹ ›, hoặc dùng nút đặt mốc bằng vị trí đang xem.
  - Phím tắt: phím cách để phát hoặc dừng, ←/→ để tua 5 giây.
- Bản xem trước:
  - `edu.session.split.job` gửi **tất cả** phần Drive qua `/v1/splits`. Chạy bằng cron riêng `cron_split_previews`,
    khóa (87426, 2).
  - Worker (`review_worker/splits.py`) có thư mục, DB và luồng riêng tại `<data_dir>/splits`. Worker tạo H.264
    480p (CRF 30, AAC 64k) và giữ cả bản xem trước lẫn video gốc 14 ngày (`WORKER_SPLIT_RETENTION_DAYS`), để bước
    cắt không phải gửi lại video.
  - Đo trên .36: phần 1 của buổi 860 dài 27 phút, mất 102 giây với 2 luồng.
- Phát video qua `/edu-test-split/preview/<buổi>/<phần>`. Chỉ quản lý được xem. Odoo chuyển tiếp Range và không
  giữ bản sao.
- `edu.session.test.segment` lưu từng đoạn (phần và giây bắt đầu, phần và giây kết thúc), cho phép vắt qua hai
  phần, kèm học sinh và tên nghe được.
  - Mỗi lần lưu thay toàn bộ danh sách. Đoạn dài 5 giây–30 phút, không được chồng nhau.
  - Chọn học sinh **không** thêm điểm danh, nên không ảnh hưởng học phí hay lương.
- Khi chưa có bản xem trước, thời lượng lấy từ báo cáo AI có cùng link Drive.
- **Thứ tự deploy:** worker .36 trước, upgrade `edu_review_shadow` sau, cuối cùng mới bật `cron_split_previews`.
  Cron cài ở trạng thái tắt. Khi tắt, nút *Tạo bản xem trước* báo chưa bật.

### Bước 3 làm trước: AI đề xuất đoạn (addon 17.0.1.12.0, 16/12/2026)

Người dùng yêu cầu AI tách trước, giáo vụ chỉ kiểm tra và chỉnh. AI chỉ **đề xuất**, không lưu gì.
- **Worker** (`review_worker/split_ai.py`, gọi từ `splits.propose`):
  - Chạy Whisper (có mốc từng từ) và tách giọng trên video gốc đã có trong job, sau khi xong bản xem trước.
  - Mỗi lượt học sinh mở bằng câu "what's your name" của giáo viên, kết thúc bằng "... job today <tên> ... bye".
  - Tên nghe được lấy từ tên giáo viên nhắc lại sau câu hỏi và tên trong lời chào kết thúc; hai tên khác nhau
    thì hiện cả hai (`Ben / Bane`).
  - Không có tách giọng vẫn chạy được, chỉ dựa vào lời giáo viên.
  - Kết quả chỉ gồm mốc thời gian, tên nghe được và cờ `closed` (có nghe thấy lời chào kết thúc). Không gửi
    transcript. Transcript nằm trong thư mục job và bị xóa khi job hết hạn.
  - Trên dữ liệu bước 0 của buổi 860 cho đúng 10 đoạn như spike. Lượt Lisa bị gián đoạn có `closed = false`.
- **Tải máy .36:**
  - Đề xuất giữ khóa `pipeline.HEAVY`, khóa này cũng bọc mỗi job nhận xét AI. Vì vậy hai việc không chạy cùng lúc,
    đề xuất phải chờ bài nhận xét đang chạy.
  - Spike đo khoảng 37 phút cho 79 phút âm thanh.
  - Trong lúc chờ, job worker vẫn ở trạng thái `running` nhưng bản xem trước đã phát được.
  - `POST /v1/splits/<key>/propose` chạy lại đề xuất trên job đã xong, dùng lại bản xem trước. Gọi lại khi đang
    chạy thì trả về chính job đó.
- **Odoo:**
  - Job mới gửi `propose: true`. Các trường `proposal_state`, `proposal_json`, `proposal_error` lưu kết quả.
  - Cron hỏi tiếp các job `done` có `proposal_state = waiting`.
  - Đề xuất lỗi chỉ đánh dấu đề xuất là lỗi, không làm hỏng bản xem trước.
  - Job làm trước khi có AI (như job 1 của buổi 860 trên .128) có nút **AI đề xuất các đoạn**.
  - Học sinh chỉ được chọn sẵn khi một tên nghe được khớp đúng tên của **một** học sinh.
- **Màn hình chia đoạn:**
  - Khi chưa lưu đoạn nào, đề xuất tự nạp vào bảng **một lần** mỗi lần mở, ở trạng thái *Chưa lưu*, gắn nhãn
    *AI đề xuất*.
  - Đoạn không nghe thấy lời chào kết thúc có cảnh báo *Kiểm tra*.
  - Đã có đoạn lưu thì dùng nút *Dùng đề xuất AI*, có hỏi xác nhận.
- **Thứ tự deploy:** worker .36 trước (worker cũ từ chối spec có `propose`), sau đó upgrade addon.

### Bước 2: cắt video từng học sinh và đăng YouTube (addon 17.0.1.13.0, 18/12/2026)

Giáo vụ lưu các đoạn, bấm **Cắt video**, xem lại từng bản cắt, rồi bấm **Đăng YouTube**. Hai lần bấm tách nhau để
có bước xem trước khi video công khai.
- **Worker** (`splits.py`):
  - `POST /v1/splits/<key>/cuts` nhận `{'cuts': [{id, start_part, start, end_part, end}]}`. Job phải còn video gốc.
    Job đang chạy trả 409 `busy`, Odoo hỏi lại phút sau. Hết hạn hoặc đã xóa trả 409 `not_done`.
  - Mỗi đoạn được cắt lại (H.264 CRF 20, AAC 128k). Đoạn vắt qua hai phần thì ghép thành một video: các phần được
    co vào khung hình của phần đầu, phần không có tiếng được chèn khoảng lặng.
  - `id` là mã băm của link Drive và mốc, nên hỏi lại đúng mốc cũ sẽ dùng lại file. Đề xuất AI đã xong thì không
    chạy lại khi cắt.
  - `GET /v1/splits/<key>/cuts/<id>` trả file MP4. Hạn xóa giữ theo lần xong đầu tiên của job (14 ngày), yêu cầu cắt
    không gia hạn.
- **Odoo** (`models/test_video.py`, `edu.session.test.video`):
  - Yêu cầu cắt và kết quả chạy trong `cron_split_previews`, khóa (87426, 2). Mỗi học sinh chỉ một đoạn.
    Từ 17.0.1.14.0, đoạn chưa chọn học sinh vẫn cắt được, video mang tên `Unknown` trong tiêu đề và mô tả. Chọn học sinh
    sau khi cắt thì bản cắt Unknown của đoạn đó bị bỏ, phải cắt lại. Video đã đăng thì không đổi tên được nữa.
  - Xem bản cắt qua `/edu-test-split/cut/<id>`, chỉ quản lý xem được.
  - Đăng YouTube bằng cron riêng `cron_test_videos`, khóa (87426, 3). Cron này dùng kết nối của `edu_video` và dừng khi
    *Cho phép xử lý video nền* tắt.
  - Mỗi video lần lượt: tải file từ worker về data dir, lưu phiên upload trước khi gửi byte, gửi từng khối 8 MB.
    Phiên upload mất thì chuyển *Cần kiểm tra YouTube*; quản lý kiểm tra kênh rồi mới bấm *Đã kiểm tra, đăng lại*.
  - Tiêu đề: `KIMENGLISH - SPEAKING TEST - MR <GIÁO VIÊN> - <Học sinh> (dd/mm/yyyy)`. Chế độ công khai theo cấu
    hình kênh. Video được thêm vào một playlist mỗi buổi, `KIMENGLISH - SPEAKING TEST - MR <GIÁO VIÊN> - dd/mm/yyyy`.
    Trước khi tạo playlist, Odoo tìm playlist cùng tên trên kênh, để một lần tạo bị mất phản hồi không sinh playlist
    trùng.
    Từ 17.0.1.14.2, mã và tên playlist lưu được cả khi buổi đã chốt lương hoặc tuần đã khóa.
    Từ 17.0.1.14.3, lỗi `playlistNotFound` (playlist vừa tạo) được tự thử lại, lần thứ 4 vẫn lỗi mới báo.
  - Hết hạn mức YouTube (`quotaExceeded`, `uploadLimitExceeded`…): mọi video chờ đến 08:10 UTC (15:10 giờ Việt Nam),
    không tính là lỗi.
  - Đoạn đã đăng hoặc đang đăng bị khóa: không sửa mốc, không đổi học sinh, không xóa. Bản cắt chưa đăng của đoạn đã
    sửa bị bỏ khi lưu.
  - Không ghi link vào buổi học, không đụng điểm danh, học phí hay lương. Chưa có ảnh bìa riêng (YouTube tự chọn).
- **Thứ tự deploy:** worker .36 trước, sau đó upgrade addon (có thêm phụ thuộc `edu_video`, đã cài sẵn), cuối cùng
  bật `cron_test_videos`. Cron cài ở trạng thái tắt. Khi tắt, nút *Đăng YouTube* báo chưa bật.

## Đối chiếu học sinh: video – điểm danh – học sinh ngoài buổi (17.0.1.6.0, 01/12/2026)

Người dùng yêu cầu: mọi học sinh trong buổi phải được xác nhận trên video, bất kể model; thiếu hoặc có tên
học sinh khác thì cảnh báo ở cột **Nhận xét** (không trộn vào cột *Cảnh báo* của lương).

- Odoo (`models/student_check.py`), áp dụng cho mọi báo cáo `done` có `student_observations` (worker và Gemini),
  tính lại khi đổi điểm danh: điểm danh **có mặt** mà video không xác nhận (`not_observed` **hoặc** `uncertain`
  — trước đây "chưa xác định" không cảnh báo) → cảnh báo; điểm danh **vắng** mà thấy tên → cảnh báo; học sinh ngoài
  buổi thấy trên video → cảnh báo. Không có ô tên nào đọc được → ghi rõ "cần xem thủ công". Lưu ở
  `student_check`/`student_check_count`; cột Nhận xét: `HS: n` (vàng, `fa-user-times`), hoặc giữ nhãn cảnh báo
  thời lượng và thêm "Cần kiểm tra · n HS". Không đổi điểm danh, lương hay nội dung báo cáo.
- Worker: OCR phóng 2x khung < 1600 px; khớp gần đúng họ/tên đệm OCR đọc sai (tên gọi phải đúng: An ≠ Anh);
  họ phổ biến ("Nguyen" trong "An Nguyen") không còn là alias một chữ. Học sinh ngoài buổi: Odoo gửi `others`
  (khóa + họ tên ≥ 2 chữ của mọi học sinh khác, kể cả đã lưu trữ) chỉ cho dòng tạo từ 17.0.1.6.0 (`send_others`);
  danh sách ở lại .36, không gửi Gemini. Worker trả `other_students` (chỉ khóa, ≥ 2 khung, họ tên khớp chính xác,
  bỏ người trùng tên với học sinh trong buổi) **chỉ khi spec có `others`**.
- **Thứ tự deploy: worker trước** (store chấp nhận khóa `others`), rồi Odoo. Odoo cũ không gửi `others` nên worker
  mới không trả khóa lạ.
- Mô phỏng trên production trước deploy: 55/99 buổi worker và 4/82 buổi Gemini có cảnh báo (60 lượt "chưa xác
  định", 7 "không thấy", 2 "vắng nhưng thấy").

## Xác nhận học sinh qua việc giáo viên gọi tên (17.0.1.7.0, 02/12/2026)

- Worker tìm tên học sinh của buổi trong transcript Whisper cục bộ. Mỗi câu chỉ tính một lần.
  Tên trùng từ tiếng Anh/từ vựng lớp học (An, Long, My, Son, Daisy…, xem `ENGLISH_NAMES`) chỉ
  tính khi đi sau lời chào/khen (Hi, Hello, Good job…) hoặc đứng trước dấu `, ? !`. Họ đứng một
  mình (Nguyen…) không tính.
- Gọi tên **≥ 2 lần cách nhau ≥ 1 phút** (hoặc ở hai phần video khác nhau) = xác nhận có tham gia,
  như thấy tên trên màn hình. Gọi 1 lần, hoặc 2 lần trong vòng 1 phút: vẫn cảnh báo, ghi số lần gọi.
- Điểm danh **vắng** mà được gọi tên đủ ngưỡng: cảnh báo kèm vị trí lần gọi đầu.
- Worker trả khóa phụ `spoken_students` (`key, count, first_part, first_at, confirmed`); Odoo bỏ
  khỏi báo cáo trước `validate_report` và lưu vào `spoken_json` dạng `{'students': [...]}`.
  `observation.attendance` vẫn là `uncertain` vì trong schema báo cáo `present` nghĩa là thấy trên hình.
- Báo cáo cũ (trước 17.0.1.7.0) chỉ có số lần gọi trong nhận xét của từng em: Odoo coi ≥ 2 lần là
  đủ (không có mốc thời gian). Báo cáo Gemini không có transcript nên không áp dụng.
- Whisper nhận tên học sinh của buổi làm `hotwords` (không dấu), chỉ trên máy worker; ASR cache
  của job cũ giữ nguyên.
- **Thứ tự deploy: Odoo 17.0.1.7.0 trước, worker sau** (Odoo cũ sẽ từ chối khóa `spoken_students`).
- Thử trên 2 transcript thật còn giữ trên .36: 3/3 học sinh có mặt được xác nhận qua giọng nói,
  học sinh còn lại không được gọi lần nào.

## Nhận xét học sinh và tách giọng nói (addon 17.0.1.8.0, worker students-v1, 09/12/2026)

Quyết định đã duyệt: dùng nội bộ trước, sau này gửi phụ huynh (giọng văn mềm mỏng); thang 3 mức
Tốt / Đạt / Cần cố gắng (+ "Chưa đủ dữ liệu"); làm tách giọng nói ngay từ đầu.

- **Tách giọng (chỉ trên .36):** `sherpa-onnx==1.13.8` + `sherpa-onnx-core==1.13.8` (cài `--no-deps`),
  mô hình `sherpa-onnx-pyannote-segmentation-3-0/model.onnx` và `wespeaker_en_voxceleb_resnet34_LM.onnx`
  (GitHub release k2-fsa/sherpa-onnx). Bật bằng `.env` của worker:
  `DIAR_SEGMENTATION_MODEL=E:\KimReview\models\diar\sherpa-onnx-pyannote-segmentation-3-0\model.onnx`,
  `DIAR_EMBEDDING_MODEL=E:\KimReview\models\diar\wespeaker_en_voxceleb_resnet34_LM.onnx`, `DIAR_THRESHOLD=1.1`.
  Ngưỡng đo trên 10 phút buổi thật (1 thầy 1 trò): 0.5 → ~450 cụm, giọng lớn nhất 13% (vô dụng); 0.9 → 52/26%;
  1.1 → 7 cụm, 65/26% (gần như ép 2 cụm: 67/32%). Tách giọng mất ~4 phút cho 30 phút video.
  Thiếu gói hoặc mô hình: worker chạy như cũ, không có nhận xét học sinh (`diarization_off`).
- Khi bật: Whisper giữ mốc từng từ; bước `speakers` chạy ngay sau ASR (lúc còn file wav), cache
  `speakers-NN.json`. Lỗi/crash của bước này không làm hỏng job.
- **Gán giọng → học sinh** (`students.assign`, theo từng phần video): giáo viên = giọng nói nhiều nhất
  (≥ 35%); lớp 1 học sinh: mọi giọng khác ≥ 8 giây là học sinh đó; lớp 2+: giọng trả lời trong 12 giây sau
  khi giáo viên gọi tên (≥ 2 lần, ≥ 60% phiếu); một giọng trả lời cho nhiều tên = chung thiết bị, gán từng lượt
  theo tên gọi gần nhất (≤ 60 giây); còn đúng 1 giọng và 1 học sinh thì ghép. Không chắc: không gán.
- **Số liệu tính bằng code:** thời gian nói, số lượt, từ/lượt, câu dài nhất, số lần được gọi, số lần trả lời ngay.
  Học sinh nói < 20 giây hoặc < 4 lượt: chỉ có số liệu, AI không viết nhận xét.
- **Một lượt LLM** (cùng backend với reduce, tên đã mã hóa) cho các học sinh đủ dữ liệu: 4 tiêu chí
  (tham gia, nghe hiểu, nói, từ vựng), tóm tắt cho phụ huynh, ưu điểm/cần luyện thêm có dẫn chứng mã lượt T..,
  gợi ý luyện ở nhà, từ/mẫu câu con tự nói. Ý không có dẫn chứng hợp lệ bị bỏ; mã học sinh khác thay bằng
  "bạn cùng lớp". Hết quota/lỗi LLM: status `quota`/`llm_error:*`, báo cáo giáo viên vẫn bình thường.
- Worker trả khóa phụ `student_feedback` `{status, students: [...]}`; Odoo bỏ khỏi báo cáo trước
  `validate_report` và lưu vào model `edu.session.student.feedback` (một dòng/học sinh/báo cáo), thay
  `[student_N]` bằng tên tiếng Anh hoặc tên gọi tiếng Việt. Quản lý sửa nội dung, bấm "Đánh dấu đã duyệt";
  lần chạy sau chỉ thay bản nháp, không ghi đè bản đã duyệt. `ai_json` giữ bản gốc của AI.
- Hiển thị: tab "Nhận xét học sinh" trong nhận xét AI và trong buổi học, tab "Nhận xét buổi học" trên hồ sơ
  học sinh, menu GVNN → Báo cáo → Nhận xét học sinh (mặc định lọc "Chờ duyệt").
- Báo cáo cũ/Gemini: nút "Nhận xét học sinh" chạy Kim Worker (cùng loại lượt với "Tìm đoạn nổi bật",
  gắn cả đoạn nổi bật và nhận xét học sinh vào báo cáo đó; điểm và nhận xét giáo viên giữ nguyên).
- **Thứ tự deploy: Odoo 17.0.1.8.0 trước, worker sau, cuối cùng mới bật `DIAR_*`.**
- Sự cố deploy 09/12/2026 (web tắt ~7 phút, 10:20–10:27): upgrade 17.0.1.8.0 thành công và checkpoint
  nghiệp vụ khớp, nhưng `verify.py` còn sót assert của bản 17.0.1.6.0 ("chưa có lượt send_others"). Nhánh
  rollback của `Apply.ps1` trả source về bản cũ rồi upgrade lại; lần upgrade này lỗi vì DB đã có view mới gọi
  `action_student_feedback`, nên web không được bật lại. Khôi phục: đặt lại source 1.8.0 (khớp DB), bật web,
  chạy verify bỏ assert sai, rồi `resume.py`. Bài học: verify chỉ kiểm điều đúng mãi mãi; release thêm view
  mới thì rollback phải restore `database.dump`, không upgrade lại code cũ; nhánh catch phải luôn bật lại web.
- Năng lực .36 (đo 09/12/2026): 8 nhân Xeon E5-2630 v3, RAM 32 GB, E: trống ~400 GB; buổi 30 phút mất
  ~35 phút (ASR 4, khung hình 5–8, tổng hợp 20–30); ~7–8 buổi/ngày ≈ 5 giờ máy. Chưa cần thêm VPS.

## Bật

1. Upgrade/cài addon trên đúng DB (`-i edu_review_shadow` lần đầu). Pause worker theo quy trình bàn giao.
2. Đặt tham số hệ thống (Settings → Technical → System Parameters):
   - `edu_review_shadow.worker_url` = `http://10.77.160.36:8090`
   - `edu_review_shadow.worker_token` = giá trị `WORKER_TOKEN` trong `E:\KimReview\app\.env.worker` trên .36
     (không ghi vào Git, chat hay log)
   - `edu_review_shadow.enabled_since` = mốc UTC `YYYY-MM-DD HH:MM:SS`; chỉ báo cáo Gemini xong sau mốc này
   - `edu_review_shadow.daily_limit` = số buổi mới mỗi ngày (mặc định 20)
3. Bật cron *GVNN: nhận xét AI song song (worker nội bộ)*. Cron cài ở trạng thái tắt.

Tắt: tắt cron. Dữ liệu đã so sánh vẫn giữ.

## Chống xử lý trùng

- Mã tác vụ = `kim-<session>-<sha256(report id, chữ ký Drive, roster, prompt)[:16]>`; mỗi báo cáo
  Gemini chỉ có một bản shadow (ràng buộc unique).
- Mọi lệnh tới worker là idempotent theo mã: tạo lại trả tác vụ cũ, upload tiếp từ offset worker đã nhận,
  `start` tác vụ đang chạy/xong không làm gì. Mất phản hồi → lần chạy sau hỏi lại worker, không gửi lại mù.
- Worker báo lỗi (`worker:...`) hoặc kết quả không qua validator → không tự chạy lại; nút
  *Tiếp tục với cùng mã tác vụ* chỉ dùng cho lỗi mạng/Drive phía Odoo.
- Cron giữ advisory lock 87426 (Gemini dùng 87425); mỗi lượt upload tối đa 240 giây rồi commit.

## Dữ liệu

- Video đi Drive → Odoo → worker trong mạng nội bộ, từng khúc 32 MB; worker kiểm tra md5.
- Worker xóa video/khung hình ngay khi xong; transcript xóa khi Odoo `ack` hoặc sau 72 giờ.
- Odoo lưu JSON kết quả (dạng báo cáo v2, học sinh theo `student_<id>`) và số đo thời gian/RAM.

## Session Review trên lịch riêng giáo viên · 14/12/2026

- Cả hai nguồn Kim Worker và Gemini lưu báo cáo tiếng Việt như trước. Addon
  `edu_session_review` lưu bản dịch của `summary` và `score_details` trong
  `edu.session.review.english` theo report ID và SHA-256 của hai trường nguồn.
  Khi nội dung thay đổi, link riêng hiển thị thông báo chờ bằng tiếng Anh đến khi dịch xong.
  Điểm, thời lượng, liên kết video vẫn lấy từ báo cáo gốc. Không phân tích lại video để dịch.
- Cron `edu_session_review.cron_teacher_english` chạy mỗi 2 phút, tối đa 3 báo cáo mỗi lượt,
  mặc định tắt khi cài mới. Chỉ bật trên máy đã cài mô hình. DB neutralized bỏ qua.
  Khi chờ lâu, xem lần chạy gần nhất và lỗi `Offline teacher translation failed`.
  Không cấp ACL công khai cho bảng dịch. API kiểm tra token và chủ sở hữu buổi học trước khi đọc.
- Runtime riêng trong volume Odoo tại `/var/lib/odoo/vi-en-v1`. Thư mục `opus` chứa
  `sentencepiece.model` và `model/` từ [Argos vi_en 1.9](https://argos-net.com/v1/translate-vi_en-1_9.argosmodel)
  (SHA-256 `EBD51B7189B13ECCB9238A5777DE1D343008C4C05284A8B89610242364433953`).
  Mô hình OPUS-MT của Jörg Tiedemann và Santhosh Thottingal, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  Thư mục `lib` chứa ctranslate2 4.6.0, sentencepiece 0.2.1, numpy 1.26.4 và PyYAML 6.0.2
  cho Python 3.10 Linux x86_64. Khi đổi Python cần chuẩn bị wheel tương thích và thử bằng
  `python3 -I /mnt/extra-addons/edu_session_review/tools/translate_review.py`
  với stdin là mảng JSON văn bản mẫu. Không ghi văn bản báo cáo thật ra log.

## Kiểm tra

- Test addon: `--test-enable --test-tags /edu_review_shadow` trên DB thử (mock worker + Drive).
- Test worker: `python -m unittest tests.test_contract` trong `services/review-worker`.
