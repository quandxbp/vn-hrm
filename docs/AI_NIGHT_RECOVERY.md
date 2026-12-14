# Phục hồi nhận xét AI ban đêm

> Phạm vi Gemini. Từ 23/11, đọc [Kim Worker](REVIEW_WORKER_SHADOW.md) trước để xác định nguồn xử lý. Các mốc cấu hình và thử nghiệm bên dưới chỉ phản ánh thời điểm ghi nhận.


**Production18/11 — đã có ngoại lệ Phân tích ngay:** Quản lý chọn một buổi/model
qua wizard; report đó được ưu tiên2h bằng worker tuần tự. Chỉ bỏ kiểm tra khung đêm
cho report được xác nhận, không đổi lịch/config chung. Quota, pacing, khóa và chống
gửi lại unknown giữ nguyên; lỗi kết thúc ngoại lệ và dùng retry thường.127test dev
đạt, preview/probe production rollback đạt và16 bảng/config giữ nguyên. Không tạo
request ưu tiên hoặc inference để test. Backup/receipt ai-immediate-release-20261118;
xem PROJECT_HANDOFF.md. Ghi chú chỉ-dev bên dưới là lịch sử trước phát hành.

**Dev18/11 — ngoại lệ thủ công từng buổi (chưa production):** nút Phân tích ngay
mở wizard chọn model; dùng cùng hàng chờ/worker, ưu tiên report được xác nhận trong
2h. Chỉ bỏ điều kiện khung đêm cho report đó, kiểm tra lại ngay trước inference;
global quota/cooldown/pacing, lock, neutralization và chống gửi lại unknown giữ nguyên.
Nếu lỗi, ngoại lệ kết thúc và retry theo lịch thường. Bấm lại không reset request
đang chạy; safe failed được lưu lịch sử trước xếp lại, night counters giữ nguyên.
127test mock mạng đạt,9 bảng/config dev không đổi. Xem PROJECT_HANDOFF.md và
artifacts/ai-immediate-dev-20261118; không tự deploy/bật cron/API trên dev.

## Điều chỉnh 17/11/2026 — đã triển khai production

Theo yêu cầu người dùng, giữ **gemini-3.8-flash**, sync/Free Tier và thêm
**Chỉ phân tích trong khung giờ ban đêm**, dùng chung khung00:30–05:30VN.
Áp dụng cho yêu cầu mới, Retry All và phục hồi; ban ngày có thể chuẩn bị video.
Kiểm tra lại giờ ngay trước gửi inference; chờ lịch không tiêu hao lần thử.
Mỗi inference vẫn cách tối thiểu2phút. Hàng đợi an toàn có tối đa72giờ chờ;
file Gemini hết hạn được kiểm tra/làm mới trước gửi, không gửi lại inference
mất phản hồi. 100 test mock mạng trên dev .105 đạt, dữ liệu nghiệp vụ giữ nguyên.

Triển khai từng tạm dừng vì containerd connection refused; người dùng đã duyệt
restart Docker dùng chung. Shutdown/start DockerDesktopVM phục hồi runtime,
giữ volume/image/config. Kim Academy/Công dân số HTTP200; hai DB healthy.
Đã bật `review_off_peak_only=True`; năm báo cáo ready100/103/106/107/108 được dời
tới00:30 ngày18/11/2026VN, giữ attempts/intent/history.38/104 mất phản hồi không
được gửi lại;58/138 done giữ nguyên.16 bảng đã đối chiếu qua upgrade; chỉ thay
lịch chờ có receipt. AI/video/Zalo và23cron phục hồi. Không gửi inference để thử;
đêm đầu chưa diễn ra, cần theo dõi thực tế. Chưa QA trực quan/commit/push.
Full backup mới validated/checksum: `C:\KimAcademy\backups\ai-offpeak-recovery-20261117`;
gói/receipt: `ai-offpeak-release-20261117`, xem [hiện trạng bàn giao](PROJECT_HANDOFF.md).

Các mục dưới đây là nghiệm thu cơ chế phục hồi cũ ngày14/11; chính sách503 đã đổi
ngày17/11 thành chờ riêng báo cáo, chỉ429 giữ cooldown chung.

Cập nhật 14/11/2026. **Đã deploy và bật trên production .128 theo yêu cầu người dùng.**
Người dùng xác nhận khung **00:30–05:30 giờ Việt Nam**. Giữ sync/Free Tier,
không chuyển Batch hoặc tự bật Billing. Google vẫn có thể trả lỗi; cơ chế này giảm
gửi dồn và phục hồi có giới hạn, không cam kết dịch vụ bên ngoài luôn thành công.

## Kết quả kiểm tra production

Snapshot đọc lúc sáng 14/11: 110 báo cáo gồm 76 hoàn tất, 28 lỗi và 6 đang chờ/xử lý.
Khi chỉ xét báo cáo mới nhất của từng buổi, còn 5 lỗi cần quan tâm:

- 104, 103, 100: HTTP 503 khi inference; có phản hồi lỗi rõ ràng và chưa có kết quả.
- 58: lỗi thiết lập Drive cũ ở bước metadata, chưa tải/upload; chỉ được thử lại bước
  kiểm tra quyền/MIME/kích thước trước khi có thể gửi video cho AI.
- 38: timeout sau khi đã gửi inference, chưa có kết quả lưu. **Không tự gửi lại.**

Ba báo cáo processing đang gián đoạn ở upload chunk, giữ offset để tiếp tục.
Không coi 28 lỗi lịch sử là 28 video cần phân tích mới; báo cáo đã được thay thế bị loại.
Các số trên là snapshot, phải đọc trạng thái thật trước vận hành.

## Cách hoạt động

Trong cấu hình video, bật **Tự phục hồi AI ban đêm** sau khi deploy được phê duyệt.
Mặc định tính năng tắt. Khung giờ mặc định 00:30–05:30 theo Asia/Ho_Chi_Minh;
tối đa 5 báo cáo mỗi đêm, 3 đêm cho mỗi báo cáo, 2 lần gửi inference mỗi báo cáo/đêm.
Worker dùng cron hiện có và advisory lock tuần tự, không tạo cron/worker song song.

Chỉ tiếp tục cùng báo cáo mới nhất, nguồn còn đúng, tuần mở và buổi không hủy.
Chỉ tự phục hồi lỗi HTTP 429/500/502/503/504 rõ ràng hoặc lỗi mạng trước inference.
Không reset `analysis_started`, không gửi lại khi có phản hồi/kết quả đã lưu hoặc
inference mất phản hồi. Các trường hợp đó hiện **Cần kiểm tra**.

HTTP tạm thời làm nghỉ chung hàng đợi Gemini 30/60/120 phút và tôn trọng Retry-After
hoặc RetryInfo nếu dài hơn. Quota ngày được phân biệt bằng metadata Google; chờ
qua mốc reset Pacific, không giả định reset lúc nửa đêm Việt Nam. Upload hiện tại
được tiếp tục; file Gemini/resumable session quá cũ được làm mới sau khi lưu lịch sử.
Timeout inference 240 giây; upload chunk 120 giây. Giữ nguyên kích thước chunk.

Menu theo dõi Nhận xét có trạng thái phục hồi, thời điểm dự kiến và số đêm/lượt gửi.
Lịch sử lỗi và tiến độ trước khi phục hồi được giữ trong `night_history`.
Hết giới hạn sẽ dừng để kiểm tra quyền Drive, nội dung/file, OAuth hoặc dịch vụ Google.
Không tự thay model, tăng quota hoặc áp dụng kết quả vào tiền học/lương.

## Kiểm tra và triển khai

- Dev .105: 74 test hồi quy đạt, thêm 3 test tích hợp đạt (worker tuần tự,
  neutralized/cooldown và cleanup báo cáo cũ vừa phục hồi). Tất cả mock mạng.
- Upgrade đúng `edu_session_review`; view cấu hình/monitor hợp lệ. Phiên bản giữ
  17.0.2.3.5. Chưa kiểm tra trực quan màn hình cấu hình bằng trình duyệt.
- Full hash dữ liệu nghiệp vụ và các cột AI cũ trước/sau không đổi; chỉ loại 10 cột
  mới của cơ chế phục hồi khi so schema. Dev vẫn neutralized, cron và API thật tắt.
- Trước deploy đọc runbook .128, pause worker/cron/Zalo, đợi checkpoint/lock,
  backup DB/filestore/source và giữ receipt; không kill yêu cầu mạng đang chạy.
- Sau upgrade kiểm tra dữ liệu/receipt trước khi bật tính năng; phục hồi đúng các
  flag/cron cũ. Không thử gửi Gemini thật để nghiệm thu. Theo dõi đêm đầu và giới hạn.
- Muốn dừng: tắt tính năng; muốn dừng toàn bộ AI, tắt review worker theo runbook.
  Không xóa ledger, reset inference hoặc mở khóa tuần để ép phục hồi.

## Nghiệm thu production 14/11/2026

10 file source khớp checksum; upgrade riêng edu_session_review, giữ phiên bản.
Full hash của 367 buổi/544 điểm danh/98 video job/110 báo cáo/113 phần AI và dữ liệu
lương/đơn giá/tuần giữ nguyên trước-sau upgrade, ngoại trừ cột mới. Worker video/AI,
Zalo và đúng 23 cron khôi phục theo receipt. Web nội bộ, HTTPS, tunnel và Công dân số
8079 đều HTTP 200; DB/Zalo healthy. Không gửi inference thật để kiểm thử.

Đã bật khung 00:30–05:30, 5 báo cáo/đêm, 3 đêm/báo cáo. Cron đã lên lịch từ
**00:30 ngày 15/11/2026 Việt Nam** cho 10 báo cáo đủ điều kiện: 58,100,103–110.
Chỉ nhận tối đa 5 trong mỗi đêm, không đồng nghĩa cả 10 sẽ xử lý đêm đầu.
Báo cáo 38 là manual, analysis_started giữ nguyên True, số đêm phục hồi 0.
Đêm đầu chưa diễn ra khi nghiệm thu; cần theo dõi kết quả, không tuyên bố AI đã chạy đạt.

Backup đầy đủ: `C:\KimAcademy\backups\night-recovery-release-20261114`
(database.dump, odoo-data.tgz, zalo-data.tgz, source-before.zip và checksums.json).
Script/receipt host: `C:\KimAcademy\incoming\night-recovery-release-20261114`,
`status.out.log` ghi lịch thực tế; volume có receipt flags.restored/ledger/enabled.
Chưa commit/push. Dev vẫn tắt tính năng và neutralized.

Receipt PC: `artifacts/night-recovery-release-20261114/` và `artifacts/night-recovery-20261114/`.
Dev: `C:\ProgramData\KimAcademySourceCopies\night-recovery-dev-20261114`;
`tests74.err.log` giữ 74 test, `tests.err.log` giữ 3 test bổ sung,
`after.out.log` xác nhận dữ liệu không đổi. Chưa commit/push.

Tham khảo: [quota Gemini](https://ai.google.dev/gemini-api/docs/rate-limits),
[hướng dẫn xử lý 429/503 của Google](https://discuss.ai.google.dev/t/handling-429-503-errors-from-the-gemini-api/124640).
