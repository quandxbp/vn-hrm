# Kim Academy • Bàn giao đầu phiên

## Hiện trạng nhanh — 20/12/2026

**Cắt video từng học sinh Speaking Test · worker .36 và production .128 ngày 18/12** — Commit `8830230`, `edu_review_shadow` 17.0.1.13.0.
- **Worker .36:** chỉ thay `app.py` và `splits.py`. Lúc cài worker rảnh. Trước khi cài đã chạy test trong bản sao tạm với ffmpeg thật: 39 test đạt, có test ghép hai phần video. 4 test API bỏ qua vì venv .36 không có httpx; các test này đã đạt trên D:. Backup `E:\KimReview\backups\split-cut-20261218`.
- **Addon .128:**
  - **Lần 1 `split-cut-20261218` tự hoàn tác.** Bước so checkpoint tính cả hai cột mới của `edu_session` nên báo lệch. Đã xác nhận bỏ hai cột thì khớp. Source và DB đã trả về bản cũ. DB đã nâng cấp từng giữ tên `kimacademy_split_cut_failed_20261218`, đã xóa ngày 18/12 theo yêu cầu. Cùng ngày xóa luôn DB giữ lại từ đợt nhập danh sách 11/12 `kimacademy_roster_failed_20261211`; backup `offline-roster-prod-20261211` và `-r2` vẫn còn.
  - **Lần 2 `split-cut-20261218b` xong.** Phát hành 9 file chạy thật, không gửi file test. 27 bảng khớp, bỏ qua cột mới. Phục hồi 27 cron và bật `cron_test_videos` (tổng 28). Bundle có nút Cắt/Đăng. Web và Zalo bridge 200. Backup `C:\KimAcademy\backups\split-cut-20261218b`.
- **Breadcrumb và nút Quay lại (commit `94befa9`):** chép riêng `editor.js/.xml/.scss` lên .128, không nâng cấp addon. Đã kiểm tra hash trước khi chép và xóa cache assets. Bundle có nút mới, CSS không lỗi. Bản cũ ở `C:\KimAcademy\backups\split-back-20261218`. Chưa mở bằng trình duyệt.
- **Đoạn chưa chọn học sinh cắt thành Unknown (commit `ef4224d`, 17.0.1.14.0):** bỏ ràng buộc bắt buộc học sinh của `edu.session.test.video`, tiêu đề và mô tả dùng `Unknown`, vẫn chặn một học sinh hai đoạn. Odoo 528/528 trên DB thử .105 (đã xóa). Phát hành `split-unknown-20261218` gồm 3 file: 27 bảng khớp, phục hồi 28 cron, web và Zalo 200. Backup `C:\KimAcademy\backups\split-unknown-20261218`.
- **Lỗi chọn nhầm học sinh, đã sửa trên .128 ngày 19/12 (commit `474dd28`):** `AutoComplete` của Odoo ghi đè `option.id` bằng bộ đếm riêng nên học sinh chọn tay bị lưu sai hoặc báo không tồn tại. `editor.js` nay dùng `value`. Chép riêng file, xóa cache assets, đã tải đúng bundle có số phiên bản từ web để xác nhận. Backup `C:\KimAcademy\backups\split-student-20261219`.
- **SSH .128:** khóa `claude-kimreview128` giới hạn theo IP nguồn. IP máy D: đổi từ `10.77.18.57` sang `.58` nên bị từ chối; chủ máy đã cập nhật ngày 19/12.
- **Playlist của buổi đã chốt lương, đã sửa trên .128 ngày 20/12 (commit `2ff7cdd`, 17.0.1.14.1):** khóa lương chặn lưu mã playlist vào buổi học nên video đã đăng mà báo "chưa vào playlist". Nay chỉ hai field `test_playlist_id/title` được lưu qua khóa lương, các field khác vẫn khóa. Odoo 529/529 trên DB thử .105 (đã xóa). Phát hành `split-playlist-20261220` gồm 2 file: 28 bảng khớp, phục hồi 28 cron, web và Zalo 200. Backup `C:\KimAcademy\backups\split-playlist-20261220`.
- **Playlist của tuần đã khóa, lên .128 ngày 20/12 (17.0.1.14.2):** theo yêu cầu, hai field trên cũng lưu được khi tuần đã khóa. Dùng ORM gốc ngay trong `_save_playlist`, không mở qua context hay RPC; mọi cách ghi khác vẫn bị chặn. Odoo 530/530 trên hai DB thử .105 (đã xóa). Phát hành `split-playlist-week-20261220` gồm 2 file: 28 bảng khớp, phục hồi 28 cron, web và Zalo 200. Backup `C:\KimAcademy\backups\split-playlist-week-20261220`.
- **Tự thử lại khi playlist vừa tạo, lên .128 ngày 20/12 (17.0.1.14.3):** video đầu của buổi 986 báo `playlistNotFound` ngay sau khi tạo playlist. Nay lỗi này được thử lại, lần thứ 4 vẫn lỗi mới báo. Odoo 531/531 trên hai DB thử .105 (đã xóa). Phát hành `split-playlist-retry-20261220` gồm 2 file: 28 bảng khớp, phục hồi 28 cron, web và Zalo 200. Backup `C:\KimAcademy\backups\split-playlist-retry-20261220`.
- **Link playlist trong tab Video buổi học, lên .128 ngày 20/12 (17.0.1.14.4):** nhóm *Bài Speaking Test* ở đầu tab, chỉ hiện khi buổi đã có playlist. Odoo 532/532 trên hai DB thử .105 (đã xóa). Phát hành `split-playlist-link-20261220` gồm 3 file: 28 bảng khớp, phục hồi 28 cron, web và Zalo 200, form và link buổi 860/986 đã kiểm tra trên DB. Chưa mở bằng trình duyệt. Backup `C:\KimAcademy\backups\split-playlist-link-20261220`.
- **Sắp xếp lại tab Video buổi học, lên .128 ngày 20/12 (`edu_review_shadow` 17.0.1.14.5):** tab gồm ba khung Playlist Speaking Test, Link video, Upload YouTube. Giáo vụ cũng thấy link playlist; lịch sử upload vẫn chỉ quản lý thấy. Sửa view của `edu_gvnn`, `edu_video`, `edu_review_shadow` và `session_form.scss`; số phiên bản `edu_gvnn`, `edu_video` giữ nguyên vì manifest .128 khác nhánh ở nhãn SITE DEV. Odoo 532/532 trên hai DB thử .105 (đã xóa). Phát hành `session-video-tab-20261220` gồm 6 file, nâng cấp `edu_gvnn` kèm module phụ thuộc: 28 bảng, tham số và lịch cron khớp, phục hồi 28 cron, web và Zalo 200. Đã xem ảnh mẫu 1366/390px bằng CSS thật, chưa mở Odoo bằng trình duyệt. Backup `C:\KimAcademy\backups\session-video-tab-20261220`.
- **Bảng "Phần 2 trở đi" tràn khỏi khung, đã sửa trên .128 ngày 20/12:** Odoo đặt lề âm cho bảng đầu tiên trong tab nên bảng che tiêu đề và viền khung. Chỉ thay `session_form.scss`, xóa cache assets, không khởi động lại web. Đã kiểm tra bằng web client thật (JS/CSS/form production, dữ liệu chỉ đọc) chạy trên D: ở 1366 và 390px, gồm cả tuần khóa và thêm dòng. Backup `C:\KimAcademy\backups\video-tab-css-20261220`.
- **Đồng bộ học phí với Excel trên .128 ngày 22/12:** người dùng chốt số hiện tại của Excel (sheet 4) là chuẩn. Thêm 18 phiếu thu (39.305.000đ, trong đó 2 phiếu tách từ số dư đầu kỳ), sửa 15 số dư đầu kỳ, xóa 1 phiếu 2.200.000đ không có thật. 83 học viên có tổng số dư 67.118.667đ, từng bạn khớp Excel; thu theo tháng từ 10/2024 đến 12/2026 và giờ dạy tuần 105–110 cũng khớp. Buổi học, điểm danh, lương và lịch sử thu không đổi (so hash). Không deploy code. Khóa nhập `excel-sync-20261222-v1`; backup `C:\KimAcademy\backups\tuition-excel-sync-20261222\before.dump`; biên nhận `artifacts/tuition-excel-sync-20261222`. Không chạy lại, không nhập lại các phiếu này. Người dùng xác nhận trạng thái Ngưng học trên .128 là đúng; Excel cần đổi 5 bạn sang ngưng học.
- **Đồng bộ lên dev .105 ngày 20/12:** 18 file của `edu_gvnn`, `edu_video`, `edu_review_shadow`; ba module nay trùng commit `e45ba24` (so sau khi bỏ khác biệt xuống dòng). Trước khi chép, mọi file khác biệt đều là bản Git cũ, không có sửa riêng. Nâng cấp bằng `Dev-105.ps1`, DB vẫn neutralized, 0 cron bật, CSS và form đã kiểm tra, login 200; chưa mở form bằng trình duyệt, chưa chạy lại test. Chưa chép `edu_practice_bridge` và tài liệu; Git của .105 vẫn ở HEAD cũ, thay đổi chưa commit. Backup file `C:\ProgramData\KimAcademySourceCopies\video-tab-105-20261220`, DB `artifacts\dev105-backups\before-20261220-211412.dump`.
- **Buổi 986 đã xong ngày 20/12.** 14 video công khai, đủ 14 trong playlist (đã đối chiếu trên YouTube).
- **Bình luận YouTube:** video đăng trước 00:24 ngày 19/12 tắt bình luận, sau đó mở (thử 34/497 video qua API). Kênh không đặt dành cho trẻ em. Bật cho video cũ phải làm trong YouTube Studio.
- **Buổi 860 đã xong ngày 20/12.** Giáo vụ gán lại học sinh, cắt và đăng 9 video công khai. Sau bản sửa, chạy lại riêng bước playlist, không tải lại video: 9/9 đã vào playlist, đã đối chiếu trên trang YouTube công khai. Người dùng đã tự mở khóa kỳ lương 11/2026 trước đó; lúc kiểm tra kỳ này đang mở.

**AI đề xuất đoạn Speaking Test · worker .36 và production .128 ngày 16/12** — Commit `e107404` và `86ba08c`, `edu_review_shadow` 17.0.1.12.0.
- **Worker .36:** cập nhật `app.py`, `splits.py`, `pipeline.py` và thêm `split_ai.py`. Lúc cài worker rảnh. Sau đó thay riêng `split_ai.py` bằng bản sửa `86ba08c`. Backup `E:\KimReview\backups\split-ai-20261216`.
- **Addon .128:** nâng cấp riêng `edu_review_shadow` bằng 4 file. 25 bảng khớp, phục hồi 27 cron, bundle có nút AI. Backup `C:\KimAcademy\backups\split-ai-20261216`, log `C:\KimAcademy\incoming\split-ai-20261216\result.log`.
- **Chạy buổi 860 (job 1):**
  - Lần đầu mất khoảng 22 phút, chỉ ra 8 đoạn, thiếu Lily và Ken.
    - Lily: Whisper tách "what's" và "your name" cách nhau 10 giây.
    - Ken: "what's" dính vào câu chào tạm biệt bạn trước.
  - Bản sửa tìm câu hỏi trên chuỗi từ. Chạy lại bằng transcript đã lưu (dưới 1 phút) ra đủ 10 đoạn, khớp bước 0.
  - Đoạn 1 (lượt Lisa bị gián đoạn) có cảnh báo Kiểm tra. Hai tên cần giáo vụ sửa: Denzi (là Daisy), Hand (không rõ tên).
  - Chưa chọn sẵn học sinh nào vì không tên nào khớp đúng một học sinh. Chưa lưu đoạn nào, giáo vụ kiểm tra rồi lưu.
- **Kiểm tra:** worker 77 test đạt. Odoo 519/519 trên DB thử .105 (DB đã xóa). Chưa mở giao diện bằng trình duyệt.
- **Lưu ý:** transcript buổi 860 nằm trong thư mục job trên .36 và trong scratchpad D: (không commit), hết hạn cùng job ngày 30/12.

**Tách bài Speaking Test, bước 1 · production .128 ngày 16/12** — Nâng cấp riêng `edu_review_shadow` 17.0.1.11.0 bằng 11 file của `f3a07ef`. Bốn file sửa trên .128 trùng đúng bản trước commit, không gửi file test. Worker .36 cài từ 15/12.
- **Kết quả:** 25 bảng khớp, phục hồi 26 cron và cờ video/Zalo, bật thêm `cron_split_previews` (27 cron). Bundle có `edu_test_split_editor`, CSS không lỗi, Zalo không khởi động lại. Log nâng cấp chỉ có cảnh báo cũ.
- **Lần chạy đầu hỏng trước khi dừng web:** chạy `Apply.ps1` qua `-Command ... *>&1` làm stderr của docker thành lỗi. Source/DB không đổi nhưng cron và cờ bị tạm dừng khoảng 3 phút cho tới khi chạy `resume.py` tay. Tệp lần đầu đổi tên `-attempt1`. Lần hai chạy `powershell -File` (như các lần trước) thì đạt. Không chạy script phát hành bằng `-Command ... *>&1`.
- **Thử thật buổi 860:** tạo bản xem trước bằng tài khoản admin (job 1). Gửi 123 MB, xong sau khoảng 5 phút. Ba phần 43/46/31 MB, thời lượng khớp nhận xét AI. Đọc Range qua Odoo trả 206, truy cập ẩn danh bị chuyển về đăng nhập. Hết hạn 30/12/2026. Buổi 860 trên .128 chưa có đoạn nào, giáo vụ tự chia.
- **Chưa làm:** chưa mở giao diện bằng trình duyệt. Bước 2 (cắt video từng học sinh, YouTube) và bước 3 (AI đề xuất) chưa duyệt.
- **Lưu trữ:** backup `C:\KimAcademy\backups\test-split-20261216`, log `C:\KimAcademy\incoming\test-split-20261216\result.log`, bản sao gói D: `artifacts/test-split-prod-20261216`.

## Hiện trạng 15/12/2026

**Tách bài Speaking Test, bước 1 · dev .105 ngày 15/12** — `edu_review_shadow` 17.0.1.11.0 cùng worker `splits.py`.
- **Đã làm:** quản lý mở màn hình chia đoạn từ buổi testing, lưu một đoạn cho mỗi học sinh, đoạn được vắt qua hai phần video. Chọn học sinh không thêm điểm danh. Bản xem trước 480p do Kim Worker tạo qua `/v1/splits`.
- **Kiểm tra trên DB trống .105:** đạt 514/514 test.
- **Kiểm tra worker trên .36 (thư mục tạm, chưa cài vào dịch vụ):** 15 test đạt, 3 test API bị bỏ qua vì venv thiếu httpx. Bản xem trước phần 1 của buổi 860 (27 phút) mất 102 giây.
- **Sau khi nâng cấp riêng `edu_review_shadow` trên dev:** 5 bảng nghiệp vụ giữ nguyên hash, cron vẫn tắt hết, bundle JS/CSS không lỗi.
- **Dữ liệu dev:** đã nạp 9 đoạn bước 0 vào buổi 860 trên .105, bỏ lượt Lisa bị gián đoạn, lượt 9 chưa có tên.
- **Chưa làm:**
  - Chưa thử bằng trình duyệt.
- **Worker .36, cài cùng ngày:** cài `splits.py`, `app.py`, `clips.py`; `config.py` chỉ vá thêm `split_retention_days`. Lúc cài không có việc nào đang chạy. Ba nhóm API trả lời đúng. Backup `E:\KimReview\backups\test-split-20261215`.
- **Thử trọn luồng trên .36 với 3 video buổi 860 (không qua Odoo):** xong sau 272 giây, ba bản xem trước dài đúng như video gốc (41/44/30 MB), tua bằng Range trả về 206. Tác vụ thử `split-860-spiketest0001` tự xóa sau 14 ngày.
- **Không thử được trên .105:** .105 không kết nối được .36:8090, và DB dev không có quyền Drive (script dev chặn token Drive và cron bật). Chưa đổi cấu hình .105.
- **Lưu trữ:** backup .105 `artifacts/dev105-backups/before-20261215-135723.dump`, tệp gốc `artifacts/test-split-dev-20261215`. Video mẫu bước 0 vẫn ở `E:\KimReview\samples\spike860-20261215`.

**Video highlight dễ tải hơn · dev .105 và production .128 ngày 15/12** — Commit `16b7fc4`, `edu_review_shadow` 17.0.1.10.0. Khi còn clip đang cắt, form buổi học và nhận xét AI hiện dòng nhắc và tự tải lại mỗi 15 giây (tối đa 15 phút, bỏ qua khi form đang sửa dở). Có thêm menu Lịch học › Xử lý › Video highlight, mặc định lọc clip còn tải được. Cửa sổ chọn đoạn không còn hiện link "YouTube" rỗng dẫn về Odoo khi phần video chưa lên YouTube. DB trống .105 đạt 506/506 test, bundle dev và prod có widget. .128: 25 bảng khớp, phục hồi 26 cron. Chưa thử widget bằng trình duyệt vì không tạo tài khoản/clip giả trên dev. Backup `C:\KimAcademy\backups\highlight-ux-20261215`, log `C:\KimAcademy\incoming\highlight-ux-20261215\result.log`. Backup .105 `artifacts/dev105-backups/before-20261215-094253.dump`, tệp gốc `artifacts/highlight-ux-dev-20261215`.

**Sửa tiền hoàn trên trang chủ · production .128 ngày 15/12** — Vá đúng hai chỗ của `a3780f8` vào `edu_dashboard.py` và `hrm_dashboard.js` trên .128, giữ nguyên các thay đổi chưa commit ở SCSS/XML của dashboard. Nâng cấp riêng `vnpt_hrm_dashboard`: 25 bảng khớp, phục hồi 26 cron và cờ video/Zalo, Zalo không khởi động lại. Ô "Dòng tiền sau chi" bằng `SUM(cash_flow)` của báo cáo năm 2026 (182.545.874,67 đ). Production chưa có phiếu hoàn nào nên số không đổi. Bundle backend đã có danh sách nguồn mới. Chưa mở giao diện bằng trình duyệt. Backup `C:\KimAcademy\backups\dashboard-refund-20261215`, log `C:\KimAcademy\incoming\dashboard-refund-20261215\result.log`.

**Tạo Video Highlight · production .128, worker .36 và dev .105 ngày 14/12** — Quản lý chọn đoạn nổi bật, Kim Worker cắt MP4, giữ 30 ngày. Nâng cấp riêng `edu_review_shadow` 17.0.1.9.0, 25 bảng khớp, phục hồi 25 cron và bật thêm `cron_clips`. Odoo 505/505 test trên DB trống .105. Đã thử thật buổi 888: hai đoạn ở hai phần video, xong sau khoảng 2 phút, dài đúng 224 và 184 giây, có tiếng, tải qua Odoo khớp dung lượng. Chưa xem giao diện trên trình duyệt. Dev giữ cron tắt, chưa cấu hình worker. Đọc [thiết kế](REVIEW_WORKER_SHADOW.md).

Backup .128 `C:\KimAcademy\backups\highlight-video-20261214`, log `C:\KimAcademy\incoming\highlight-video-20261214\result.log`. Backup .36 `E:\KimReview\backups\highlight-clips-20261214`. Backup .105 `artifacts/dev105-backups/before-20261214-232110.dump`. Bản `shadow.py` trên .128 chỉ ghép phần cắt video, vẫn chưa có `14f5eb9`. Bản `config.py` trên .36 có mặc định `DIAR_THRESHOLD` 0.5 khác repo (1.1), `.env.worker` đang đặt 1.1. Không chép đè nguyên hai file này. Commit `c998394`, `ef51298` ở `D:`, chưa push.

**Tiền hoàn và báo cáo AI hiện hành · dev .105 ngày 14/12** — Ô "Dòng tiền sau chi" trên trang chủ lấy đúng `cash_flow` của báo cáo tài chính nên đã trừ tiền hoàn, màn chi tiết của ô này có đủ phiếu hoàn và số liệu Excel. `edu.session.ai_review_id` có hàm tìm kiếm, hết log "Non-stored field". Sửa hai test còn giả định buổi mới là Đã dạy. DB trống đạt 496/496 test. Nâng cấp `edu_session_review,vnpt_hrm_dashboard`, dữ liệu giữ nguyên hash. DB dev chưa có phiếu hoàn nên số trên trang chủ không đổi. Chưa bấm thử giao diện bằng trình duyệt. Backup `artifacts/dev105-backups/before-20261214-223153.dump`, tệp gốc và log `artifacts/finance-review-fix-dev-20261214` trên .105. Còn lại: màn chi tiết của ô Tiền thu và Tổng chi chưa gồm số liệu Excel lịch sử mà ô đã cộng.

**Session Review tiếng Anh · dev .105 ngày 14/12** — Đã đồng bộ 5 tệp dịch và 5 tệp kiểm tra từ `D:` (commit `9956ee7` và các commit liên quan, chưa push), nâng cấp riêng `edu_session_review`. Cron dịch tắt, chưa cài mô hình nên link riêng hiện thông báo chờ bằng tiếng Anh. Trên DB trống 491/493 test đạt, 2 ca lỗi có sẵn đã sửa ở đợt trên. Buổi học, điểm danh, báo cáo AI, phiếu thu và dòng lương giữ nguyên hash. Backup `artifacts/dev105-backups/before-20261214-182707.dump`, tệp gốc và log `artifacts/teacher-english-dev-20261214` trên .105.

**Chưa có trên .128** — Chặn phân tích lại buổi đã có nhận xét (`cca4056`), phân biệt lỗi quyền tải Drive (`14f5eb9`), thẻ học viên gọn. Phát hành `cca4056` phải kèm bản sửa tìm kiếm `ai_review_id` ở trên.

**Session Review tiếng Anh · production .128 ngày 14/12** — Đã nâng cấp riêng `edu_session_review`, bao gồm định dạng tiếng Anh và bản dịch cho lịch riêng giáo viên. Kho riêng lưu 307/307 bản dịch nội bộ, khớp điểm và mốc dẫn chứng, một bản gốc thiếu căn cứ chấm điểm. Giữ tiếng Việt cho quản lý. 25 bảng gốc khớp, phục hồi 24 cron và worker, thêm cron dịch 2 phút/lần đã chạy. Đã thử link riêng và công khai 1366/390px, chưa kiểm duyệt thủ công toàn bộ lời dịch. Xem [runtime và khôi phục](REVIEW_WORKER_SHADOW.md#session-review-trên-lịch-riêng-giáo-viên--14122026). Đã đồng bộ mã về .105 cùng ngày, chưa push.

Backup .128 tại `C:\KimAcademy\backups\teacher-english-20261214`, log `C:\KimAcademy\incoming\teacher-english-20261214\result.log`, kết quả UI D: `artifacts/teacher-english-20261214/ui.log`. Đã xóa bản JSON tạm sau đối chiếu.

**Lịch giáo viên · production .128 ngày 14/12** — Đồng bộ 10 tệp lịch từ .105, nâng cấp riêng `edu_gvnn`, nạp lại Python của edu_video, edu_session_review và edu_review_shadow. Session Review nằm trong Notes, bỏ Actions, rút gọn hộp nhận xét và bổ sung cảnh báo Drive. Kiểm tra HTTPS với link riêng và lịch công khai ở 1366/390px đạt, 25 bảng khớp, khôi phục worker và 24 cron. Chưa mô phỏng lỗi Drive hay gửi thông báo thật. Backup và log trong C:\KimAcademy\backups\teacher-review-notes-prod-20261214 và C:\KimAcademy\incoming\teacher-review-notes-prod-20261214\result.log, kết quả UI ở artifacts/teacher-review-notes-prod-20261214/ui.log. Đợt dịch tiếng Anh ở trên triển khai tiếp sau đợt giao diện này.

**Kim Website · production .128 đã triển khai 13/12** — 14 tệp từ .105, nâng cấp riêng `edu_landing` 17.0.1.11.0. Đã đưa lên toàn bộ thay đổi trang chủ, Speaking, footer và [sự kiện Cambridge](https://kimacademy.uk/su-kien/le-trao-chung-chi-cambridge-2026) ID 3, kiểm tra checksum 602 ảnh, đủ thumbnail, 3 video YouTube, giữ 6 Highlight. Không nhập lại theo slug. 25 bảng đối chiếu khớp, worker/24 cron đã phục hồi. Đã kiểm tra HTTPS, desktop/390px, tải thêm 20 → 40, ảnh cuối, mở ảnh lớn, 3 ID video, CSS `2995d5f` và JS `9ee6232`/`c5252bb`. Chưa phát thử YouTube trên production. Font SVN-BebasNeuePro vẫn 404. Chưa commit/push.

Backup và checksum .128 tại `C:\KimAcademy\backups\web-cambridge-20261213`, gói, result.log và publish13.out.log tại `C:\KimAcademy\incoming\web-cambridge-20261213`. Log UI D: `artifacts/cambridge26/live13.log`.

<details><summary>Các mốc dev trước khi phát hành website lên .128 (đã hoàn tất)</summary>

**Trang chủ · dev .105** — CSS `6834522` trong home.scss nối nền sáng, giảm khoảng cách và bo cong phần đăng ký. Đã kiểm tra 1366/390px, màu chữ, tab và tràn ngang. Log D: `artifacts/cambridge26/flowfinal.log`, backup .105 `artifacts/cambridge26/flow13.dump` và `flowtext13.dump`. Chưa deploy .128.

**Tải ảnh sự kiện · dev .105** — CSS `8fa46a6`, JS lazy `2e4cac9`. Vệt sáng chờ ảnh và vòng xoay khi xem ảnh lớn. Đã kiểm tra bundle, tải chậm/lỗi, đổi ảnh, 20 → 40 ảnh, desktop/390px. Log D: `artifacts/cambridge26/imgload13.log`, backup .105 `artifacts/cambridge26/imgload13.dump`. Chưa deploy .128.

**Trang chi tiết sự kiện · dev .105** — Khôi phục banner xanh đậm, giới hạn nền mờ trong nội dung sự kiện. Đã nâng cấp edu_landing, CSS `864887a`, so sánh footer khi bật/tắt nền ở 1366 và 390px trùng khớp. Font SVN-BebasNeuePro vẫn 404. Chưa deploy .128.
Log D: `artifacts/cambridge26/clip13.log`, backup .105 `artifacts/dev105-backups/before-20261213-231123.dump`.

**Video sự kiện · dev .105** — CSS `6d26839` đặt video chính lớn bên trái, hai video khách mời bên phải trên desktop,
1 trên 2 dưới ở tablet và 1 cột trên điện thoại. Kiểm tra 320–1366px và kích thước khung khi phát.
Log D: `artifacts/cambridge26/video-main.log`, backup .105 `artifacts/cambridge26/mainvideo13.dump`.
Chưa deploy .128.

**Album Cambridge · dev .105** — Đã bổ sung 552 ảnh vào sự kiện 3, hiện đủ 602 ảnh,
giữ thứ tự 50 ảnh đầu, 6 Highlight và 3 ảnh đại diện video. Hiện trước 20 ảnh, mỗi lần bấm thêm 20, tải tối đa
4 ảnh thu nhỏ cùng lúc. Đã kiểm tra desktop/390px, JS `cef87e4`, tải và mở link ảnh cuối.
Log `artifacts/cambridge26/verify20.log` trên D:, `artifacts/cambridge26/append602.log` và backup `artifacts/cambridge26/events20.dump` trên .105.
Đã thay nguồn phát bằng 3 video YouTube do người dùng đăng, ghép theo tiêu đề.
Log D: `artifacts/cambridge26/youtube-check.log`. Chưa triển khai .128.

**Footer dev .105** — Đã gộp liên kết bảo mật vào hàng bản quyền, giữ điều kiện xuất bản.
CSS `369c823`, kiểm tra 320–1366px và mở trang chính sách đạt. Log D: `artifacts/cambridge26/footer.log`,
backup .105 `artifacts/dev105-backups/before-20261213-215757.dump`. Chưa deploy .128.

**Dev .105 · 13/12** — Banner sự kiện trang chủ rộng khoảng 96%, lề 12px ở 390px.
Nền nối tiếp phần giới thiệu, mobile hiện chữ trước ảnh. Đã kiểm tra 7 kích thước 320–1920px,
bundle CSS `96ff720`, menu sau cuộn, liên kết vào sự kiện và 50 ảnh.
Log D: `artifacts/cambridge26/{newJoin,menuJoin}.log`, backup .105 `artifacts/cambridge26/join13.dump`.
Sau đó nâng cấp riêng `edu_landing` trên dev, bỏ liên kết mở Drive, rút nhãn thành “Xem ảnh”
và đồng bộ tiêu đề sự kiện với Be Vietnam Pro. CSS mới `f128a4f`, kiểm tra 1366/390px,
album 50 ảnh và 3 khung video. Log D: `artifacts/cambridge26/fonts-after.log`, backup .105
`artifacts/dev105-backups/before-20261213-215132.dump`. Chưa triển khai .128.

**Kim Website · dev .105** — Đã nâng cấp `edu_landing` 17.0.1.11.0, sửa footer và tab Speaking,
thêm [sự kiện Cambridge 2026](https://dev.kimacademy.uk/su-kien/le-trao-chung-chi-cambridge-2026)
với 602 ảnh và 3 video YouTube. Chưa deploy .128. Xem [bàn giao website](WEBSITE_HANDOFF.md)
và `artifacts/cambridge26/` trên D: và .105. Dữ liệu sự kiện không tự chuyển theo code.

</details>

**Đọc trang này trước, sau đó chỉ mở tài liệu đúng việc trong [danh mục](README.md).** Trạng thái bên dưới dựa trên source và biên nhận gần nhất. Các mốc kiểm tra gắn với ngày triển khai, cần xác nhận lại trước khi vận hành. [Nhật ký cũ](PROJECT_HISTORY.md) giữ đường dẫn backup, log và kết quả kiểm thử từng đợt. Dùng tìm kiếm theo ngày hoặc tên gói khi cần.

| Đích | Cách nhận diện | Việc đã xác nhận gần nhất |
|---|---|---|
| [Production .128](KIMACADEMY_SERVER_128.md) | kimacademy.uk · C:\KimAcademy\source · kimacademy128 · kimacademy | 11/12 đã đối soát danh sách offline 381 học viên thuộc 31 lớp, giữ 78 cờ Online. Có Kanban giáo viên/học viên, lọc học phí, Buổi Testing và xác nhận trả lương khi nghỉ. Đây là số liệu đợt nhập, không dùng làm tổng hiện tại. |
| [Dev chính .105](DEV_SERVER_105.md) | dev.kimacademy.uk · C:\inetpub\wwwroot\vn-hrm · kimacademydev105 · kimacademy neutralized | 11/12 đã thu gọn thẻ học viên, mặc định Đang học + Online, nhóm theo nhiều lớp. Chưa có biên nhận riêng cho thay đổi cuối này trên .128. Tắt cron và tích hợp thật. |
| Máy 1 D: | D:\Software\vn-hrm · feature/edu-gvnn | Bản Odoo đối chiếu có thay đổi chưa commit. Kiểm tra Git và diff theo phạm vi. Không chép đè .105 hoặc lấy HEAD làm bằng chứng đã deploy. |
| [Practice P1 local](PRACTICE_HUB.md) | kimpracticep1 · Odoo 127.0.0.1:18071 · Hub 127.0.0.1:13071 | Dữ liệu giả, riêng với Odoo dev 8069. Đã thử một Unit. Hai repo private đã push. Chưa deploy .105/.128. |

## Việc tiếp theo

**Trước khi phát hành từ .105** — [Đối chiếu 5 file dịch nhận xét và bài kiểm thử](DEPLOY_CLAUDE_CODE.md#session-review-song-ngữ). Bản .128 đã bật dịch offline, .105 đã nhận mã ngày 14/12 và giữ cron tắt. Xem [tổng quan dành cho Claude](../CLAUDE.md) nếu cần chuyển giao toàn dự án.

1. **Bàn giao máy 2** đang chờ username GitHub riêng. Chưa có xác nhận mời hoặc nhận quyền. Khi có username, chỉ cấp quyền hai repo Practice và Integration theo yêu cầu, không cấp vn-hrm. Kiểm tra nhánh hub/HUB-001 trước khi kết luận đã có báo cáo. Xem [quy trình máy 2](PRACTICE_HUB.md).
2. **Nếu tiếp tục Odoo**, kiểm tra nhánh, diff chưa commit và môi trường đích. Không tự đưa bản P1, các thay đổi dev hoặc source trên máy 2 lên production. Push Git, nâng cấp addon và deploy là ba việc riêng.
3. **Nếu vận hành**, đọc đầy đủ runbook đúng máy. Kiểm tra DB, project, volume, trạng thái cron/worker và checkpoint trước khi dừng. Bảo toàn backup, khóa tuần, kỳ lương, sổ gửi và các thay đổi trên máy đích. Không chạy lại import hoặc retry cũ theo nhật ký.

## Quy tắc dễ nhầm

- [Buổi học](WEEK_LOCK.md) có ba tab Điểm danh, Video, Nhận xét. Một học viên có thể thuộc nhiều lớp. Cờ Online chỉ việc học GVNN. Tuần khóa chặn sửa nội bộ và link giáo viên.
- [Học phí](TUITION_CONFIRMATION.md) tính khi xác nhận dạy và học viên có mặt. Đợt chuyển Excel chốt hết 08/11/2026, tính phát sinh từ 09/11. Không trừ lại phần cũ. [Giờ tính tiền](SESSION_BILLING_BASELINE.md) là hệ số, lý do điều chỉnh tùy chọn. [Lương](TEACHER_PRICING.md) theo bảng giá từng giáo viên, số có mặt, giá Speaking Test và ngoại lệ trả khi vắng.
- [Video](VIDEO_AUTOMATION.md) nhập Drive chỉ lưu nguồn. Quản lý xếp hàng thủ công ở tab Video. [Kim Worker](REVIEW_WORKER_SHADOW.md) ưu tiên cho buổi chưa có nhận xét, [Gemini](SESSION_AI_REVIEW.md) dự phòng theo cấu hình. Kiểm tra cờ thực tế. Không tạo lại lượt đã thành công, chưa rõ kết quả hoặc tự bật gửi thật.
- Tra cứu log bằng `rg -n -i "từ khóa" docs/PROJECT_HISTORY.md`. Khi audit Gemini, xem mục “Audit chỉ đọc trên .128” trong nhật ký và [runbook production](KIMACADEMY_SERVER_128.md). Đọc [AGENTS.md](../AGENTS.md) để biết quyền retry đã dùng.

**Cách cập nhật** — Thay trạng thái tương ứng khi có biên nhận mới. Ghi ngày, môi trường, kiểm tra và phần chưa xong. Đưa nhật ký dài, đường dẫn backup và log vào tài liệu chuyên đề hoặc lịch sử. Không dán token, thông tin đăng nhập hay URL giáo viên.
