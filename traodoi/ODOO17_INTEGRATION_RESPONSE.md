# Phản hồi tích hợp KIM ACADEMY English Practice Hub vào Odoo 17

## Tóm tắt

- Odoo 17 Community đang quản lý học viên, giáo viên, lớp, lịch, điểm danh, học phí và lương. Hub bản 30, commit `c5270f4`, hiện hoạt động độc lập theo [tài liệu bàn giao](docs/KIM_ACADEMY_Odoo17_Prompt.md#2-hiện-trạng-nguồn-để-đối-chiếu).
- Odoo tiếp tục sở hữu hồ sơ và tài khoản. Một addon `edu_practice` đề xuất sẽ quản lý nội dung, giao bài, lượt làm, chấm và tiến độ, với giao diện làm bài riêng trong website Odoo.
- Phòng Hub là chương trình học. `edu.class` là lớp thực tế. Kết quả đề đầu vào có thể dẫn đến một đề xuất xếp lớp, sau đó mới đến thao tác ghi danh có người duyệt.
- Dùng chung hồ sơ và phiên Odoo khi đã xác minh liên kết. Bổ sung quan hệ phụ huynh và tài khoản người học vì metadata liên hệ và token lịch hiện chưa đáp ứng quyền truy cập Practice.
- Thí điểm trước với học viên có sẵn → một Unit → điểm trong hồ sơ. Thí điểm Placement tiếp theo, dừng ở duyệt và bản nháp Zalo trước khi bật ghi danh thật.
- Tài liệu này trả lời theo source Odoo và hiện trạng Hub do bên Hub cung cấp. Chưa đọc repo Hub, chưa truy vấn DB trong đợt này. Không cài đặt, chạy migration, gửi tin hay triển khai.

**Phạm vi bằng chứng.** Workspace `vn-hrm`, nhánh `feature/edu-gvnn`, HEAD `e74363f` cùng source đang làm việc, khảo sát ngày 12/12/2026. **Có trong mã** là có định nghĩa hoặc đường gọi trong repo. **Có biên nhận triển khai** là [PROJECT_HANDOFF.md](docs/PROJECT_HANDOFF.md) ghi kết quả ở môi trường và ngày cụ thể. **Chưa xác minh đang cài** áp dụng cho addon chuẩn hoặc môi trường chưa có biên nhận tương ứng. Các model, method, route bắt đầu bằng `edu.practice` hoặc `/practice` dưới đây là **đề xuất**. Nội dung và số liệu Hub lấy từ tài liệu nguồn, chưa được kiểm thử trực tiếp.

## 18 câu trả lời theo tài liệu gốc

### A. Nền tảng và những gì dùng lại được

#### 1. Nền tảng, quy ước, môi trường và triển khai

- Odoo 17 Community, PostgreSQL 15, Docker Compose. Addon nghiệp vụ ở `custom-addons/`, theme MuK nằm trong thư mục con, `required-addons/` được mount vào `/mnt/enterprise`. Thư mục mount không chứng minh có module Enterprise đang cài. [README](README.md), [Compose phát triển](docker-compose.yml).
- Dev chính .105 dùng `compose.dev105.yml`, project `kimacademydev105` và DB `kimacademy` neutralized. Production .128 dùng `C:\KimAcademy\compose.production.yml`, project `kimacademy128` với DB cùng tên nhưng volume riêng. Source production ở `C:\KimAcademy\source`. [Runbook dev](docs/DEV_SERVER_105.md), [runbook production](docs/KIMACADEMY_SERVER_128.md).
- Thay đổi model/view phải nâng cấp đúng addon. Trước production phải sao lưu DB, filestore và cấu hình liên quan, dừng worker ở checkpoint, kiểm tra dữ liệu rồi khôi phục cron. Không sử dụng stack Công dân số trên hai máy cho bài kiểm thử. Các thay đổi Practice cần bảo toàn khóa tuần/kỳ lương, điểm danh, học phí, cấu hình đăng nhập, video và số lần gửi Zalo. Kiểm tra desktop/390 px, bundle và quyền khi triển khai sau này. [AGENTS](AGENTS.md), [kiểm tra GVNN](scripts/gvnn_checks/README.md).

#### 2. Module chuẩn, tùy chỉnh và mức xác minh

| Module | Phạm vi có bằng chứng | Mức xác minh |
| --- | --- | --- |
| `base`, `web`, `mail`, `vnpt_base`, MuK | Tài khoản `res.users`, liên hệ `res.partner`, login Odoo, backend và chatter. `vnpt_base` tùy biến `/web/login`. | Có trong mã và được dùng bởi luồng GVNN. Chưa kiểm kê từng addon MuK đang cài. [Manifest GVNN](custom-addons/edu_gvnn/__manifest__.py), [manifest nền](custom-addons/vnpt_base/__manifest__.py), [MuK](custom-addons/muk_theme). |
| `website`, `website_crm`, `crm`, `edu_landing` | Website, form tư vấn vào `crm.lead`, trang công khai về khóa học và nội dung giới thiệu. | Source khai báo `website/website_crm` và mở rộng `crm.lead`. Bàn giao có biên nhận phát hành `edu_landing`. [Manifest Landing](custom-addons/edu_landing/__manifest__.py), [form](custom-addons/edu_landing/controllers/forms.py), [bàn giao website](docs/WEBSITE_HANDOFF.md). |
| `edu_gvnn`, `vnpt_hrm_dashboard` | Hồ sơ, danh sách lớp, lịch, điểm danh, thu/hoàn, xuất dữ liệu và tổng quan nội bộ. Chưa thấy đối tượng đơn ghi danh học thuật, lịch sử ghi danh theo kỳ hoặc sổ điểm bài luyện. | Có trong mã và biên nhận production. [Addon GVNN](custom-addons/edu_gvnn), [dashboard](custom-addons/vnpt_hrm_dashboard/models/edu_dashboard.py), [bàn giao](docs/PROJECT_HANDOFF.md). |
| `edu_video`, `edu_session_review`, `edu_review_shadow` | Google Video, nhận xét buổi dạy, nhận xét học viên, hàng đợi và worker. Các dữ liệu này gắn với buổi dạy. | Có trong mã và biên nhận production. [Video](docs/VIDEO_AUTOMATION.md), [nhận xét](docs/SESSION_AI_REVIEW.md), [worker](docs/REVIEW_WORKER_SHADOW.md). |
| `edu_zalo`, `services/zalo-bridge` | Gửi lịch học, cấu hình nhóm, sổ gửi/chống gửi trùng. Chưa thấy luồng gửi kết quả Placement. | Có trong mã và biên nhận vận hành. [Zalo](docs/ZALO_SCHEDULE.md), [mã nghiệp vụ](custom-addons/edu_zalo/models/zalo.py). |
| `portal`, `auth_signup`, `auth_oauth`, `contacts` | Portal/tạo mời tài khoản và danh bạ là ứng viên khảo sát. Source có rule nội dung website cho `base.group_portal`, template signup có trong repo và bị comment ở manifest nền. OAuth trong `edu_video` phục vụ Google Video. | Chưa xác minh các addon đang cài hoặc Portal học viên hoạt động. `res.partner` đã dùng từ nền Odoo; không cần giả định ứng dụng Contacts đang cài. [Rule website](custom-addons/edu_landing/security/course_security.xml), [manifest nền](custom-addons/vnpt_base/__manifest__.py), [callback Google Video](custom-addons/edu_video/controllers/oauth.py). |
| eLearning `website_slides`, `survey`, `website_slides_survey`, `documents`, `account` | Ứng viên so sánh. Tệp dùng `ir.attachment`; phiếu thu GVNN dùng model riêng. Chưa thấy dependency custom cho các addon này để thực hiện Practice, sổ điểm, hóa đơn hoặc thư viện tài liệu. | Chưa xác minh đang cài hoặc đủ chức năng trên đích. Không lấy chúng làm điều kiện triển khai mặc định. [Manifest GVNN](custom-addons/edu_gvnn/__manifest__.py), [mở rộng attachment](custom-addons/vnpt_base/models/ir_attachment.py), [phiếu thu](custom-addons/edu_gvnn/models/edu_tuition_payment.py). |

#### 3. Đối tượng, trường, khóa, trạng thái và nguồn gốc

| Đối tượng | Định nghĩa trong Odoo và cách dùng |
| --- | --- |
| Học viên | `edu.student.code` Char, mặc định cấp qua sequence, SQL unique. `name_vi` bắt buộc, `name_en` tùy chọn, `name` tính và lưu, SQL unique trên tên ghép. `create/write` chuẩn hóa tên. `state` gồm `studying/stopped`, `active` là cờ lưu trữ riêng; `is_online` là cờ học GVNN. Dùng ID Odoo và mã xác minh để đối chiếu. Khóa tên hiện có có thể chặn hai em mang chính xác cùng tên ghép; đưa ca đó cho Giáo vụ duyệt, không gộp hoặc đổi tên tự động. [Model](custom-addons/edu_gvnn/models/edu_student.py). |
| Người giám hộ và tài khoản | `parent_name`, `phone`, `zalo_group` trên học viên là Char. Không thấy `user_id/partner_id` cho học viên hoặc quan hệ người giám hộ có quyền. `res.users` và `res.partner` tiếp tục là nguồn tài khoản/liên hệ. Đề xuất liên kết học viên–tài khoản đã xác minh và bảng người giám hộ nhiều-nhiều với vai trò/trạng thái duyệt, sử dụng partner hiện có nếu đủ bằng chứng. [Học viên](custom-addons/edu_gvnn/models/edu_student.py#L18), [liên hệ nền](custom-addons/vnpt_base/models/res_partner.py). |
| Lớp thực tế | `edu.class.name` SQL unique; `active`; `student_ids` M2M ngược `edu.student.class_ids` qua `edu_student_class_rel`; `teacher_ids` M2M với `edu.teacher`. `_compute_student_count` dựa trên thành viên hiện tại, chưa có ngày vào/ra hoặc kỳ trên quan hệ. Odoo sở hữu lớp và thành viên. [Lớp](custom-addons/edu_gvnn/models/edu_class.py). |
| Giáo viên | `edu.teacher` có tên SQL unique, loại giáo viên và `active`; `schedule_edit_token` SQL unique, đổi/cấp token có nghiệp vụ riêng theo model. Chưa thấy liên kết sẵn với `res.users` dùng cho Practice. Nối tài khoản đã xác minh vào hồ sơ, dùng `edu.class.teacher_ids` làm điểm xuất phát để quyết định phạm vi. [Giáo viên](custom-addons/edu_gvnn/models/edu_teacher.py). |
| Cơ sở, chương trình, khóa, lịch sử | Chưa thấy field nối học viên với cơ sở, công ty, chương trình hoặc khóa học thuật trong model GVNN. `edu.landing.course` có `slug` và trường `program_value` phục vụ website, không có cây Unit/kỹ năng. Chưa thấy quan hệ lịch sử chuyển lớp. Đề xuất Odoo sở hữu danh mục học thuật sau khi nhập nội dung Hub đã duyệt; chỉ thêm cơ sở/công ty khi nghiệp vụ xác nhận. [Khóa công khai](custom-addons/edu_landing/models/course.py). |
| Lịch và điểm danh | `edu.session.teacher_id` M2O, `week_id` M2O, `attendee_ids` O2M; `session_type` là `lesson/testing`, `state` là `planned/done/cancel`. `class_ids` là dữ liệu lịch sử chỉ đọc. `edu.session.attendee` nối buổi và học viên bằng M2O, SQL unique (`session_id`, `student_id`), `present` và `charge_amount`. Lịch Odoo là nguồn chuẩn cho buổi dạy, không làm danh sách ghi danh Practice. [Buổi học](custom-addons/edu_gvnn/models/edu_session.py), [điểm danh](custom-addons/edu_gvnn/models/edu_session_attendee.py). |

#### 4. Tư vấn, học thử, xếp lớp, ghi danh và học phí

Form công khai `/website/form/` nhận đăng ký tư vấn. `LandingWebsiteForm.insert_record` gắn `edu_website_registration` và `edu_program_interest` vào `crm.lead`. Chưa thấy cầu nối tự động từ lead sang bài Placement, học thử, hồ sơ học viên, ghi danh, hóa đơn hoặc Zalo. `session_type=testing` là loại buổi của GVNN, với kiểm tra riêng `_check_session_type`; không dùng để ghi một lượt thi Hub. [Form đăng ký](custom-addons/edu_landing/views/registration.xml), [controller](custom-addons/edu_landing/controllers/forms.py#L12), [buổi học](custom-addons/edu_gvnn/models/edu_session.py#L355).

Ghi danh hiện tại là thao tác người có quyền chỉnh thành viên bằng ORM `edu.student.class_ids` hoặc `edu.class.student_ids`. Thay đổi này làm thay đổi `student_count` khi tính lại, không thấy gọi tạo phiếu thu/hóa đơn trong hai model. `edu.student.state/active` được quản lý riêng. Thu/hoàn qua `edu.tuition.payment.create/write` với kiểm tra quyền hoàn, loại và số tiền. `edu.session.action_confirm_taught`, các chốt `_check_week_unlocked`, `_check_period_open`, `_check_not_locked` và `edu.session.attendee._compute_charge` là nghiệp vụ buổi dạy, không gọi từ Practice. `edu.zalo.config.action_send/action_send_today` và cron là hành động gửi thật; đề xuất Placement chỉ sinh bản nháp độc lập. [Lớp](custom-addons/edu_gvnn/models/edu_class.py), [phiếu thu](custom-addons/edu_gvnn/models/edu_tuition_payment.py), [Zalo](custom-addons/edu_zalo/models/zalo.py#L284).

### B. Danh tính và quyền

#### 5. Đăng nhập và thí sinh ngoài trung tâm

`/web/login` gọi `request.session.authenticate` cho tài khoản Odoo. Chưa thấy đăng nhập riêng được nối với `edu.student` hay liên kết một phụ huynh–nhiều con. Đề xuất dùng phiên Odoo cùng origin, mời tài khoản Portal hoặc liên kết tài khoản đã xác minh. Portal chọn hồ sơ con theo quyền được cấp. Giáo viên ngoài có thể dùng tài khoản Portal giới hạn nếu cần, độc lập với token lịch. Mã phòng, mã giáo viên và danh tính chủ site Hub được thay bằng vai trò, không nhập thành tài khoản. Với Placement công khai, phát phiên thi giới hạn thời hạn/phạm vi và mã tra cứu riêng; ứng viên chỉ liên kết hồ sơ Odoo khi Giáo vụ xác minh. Không cần tài khoản ChatGPT. [Controller login](custom-addons/vnpt_base/controllers/main.py#L19), [lịch có token](custom-addons/edu_gvnn/controllers/public_schedule.py).

#### 6. Ngoại lệ khi định danh và chuyển lớp

| Trường hợp | Cách xử lý |
| --- | --- |
| Học nhiều lớp, đổi lớp giữa kỳ | Dùng quan hệ M2M hiện có. Chụp roster theo bài giao và thời điểm. Chuyển lớp áp dụng cho bài mới; quyền xem bài lịch sử theo quyết định của trung tâm. Lượt làm luôn thuộc đúng học viên và phiên bản bài. |
| Trùng tên, chung Zalo, chung máy | Dùng ID tài khoản + hồ sơ được liên kết, không gom theo tên/điện thoại/cookie. Mỗi hồ sơ anh chị em có ngữ cảnh riêng. Máy dùng chung có đổi hồ sơ/đăng xuất rõ ràng. Lịch sử Hub không khớp chắc chắn nằm trong hàng đợi đối soát. |
| Nghỉ rồi quay lại | Giữ một ID và lịch sử, kiểm tra `state`/`active` cùng quyền Practice. Thu hồi truy cập theo chính sách, cấp lại trên hồ sơ cũ. |
| Cùng chương trình học ở nhiều lớp | Một `edu.practice.program` có thể gắn nhiều `edu.class`. Không tạo lớp từ tên phòng Hub hoặc nhãn `academy_class`. |

#### 7. Phân quyền thực tế và kiểm tra chéo

**Hiện có.** `edu_gvnn.group_edu_staff` (Giáo vụ) hàm ý `base.group_user`; `group_edu_manager` (Quản lý) kế thừa Giáo vụ; `base.group_system` kế thừa Quản lý. ACL Giáo vụ đọc giáo viên, đọc/ghi/tạo học viên và lớp; Quản lý có quyền rộng hơn. Các quyền này là theo model, chưa thấy record rule Practice hoặc phân vùng GVNN theo lớp, phụ huynh, cơ sở/công ty. Có rules website theo trạng thái công bố; đây là quy tắc nội dung website. Route giáo viên dùng token, kiểm tra giáo viên sở hữu buổi, phiên bản bản ghi và khóa; route nhận xét buổi có kiểm tra của riêng nó. ACL nhận xét AI và nhận xét học sinh dành cho Quản lý. Quyền xuất điểm Placement/Listening, chấm lại, duyệt xếp lớp theo vai trò chưa có trong Odoo. [Nhóm GVNN](custom-addons/edu_gvnn/security/security.xml), [ACL](custom-addons/edu_gvnn/security/ir.model.access.csv), [lịch](custom-addons/edu_gvnn/models/public_schedule.py), [nhận xét](custom-addons/edu_session_review/controllers/public_schedule.py), [ACL nhận xét](custom-addons/edu_review_shadow/security/ir.model.access.csv).

**Đề xuất.** ACL theo vai trò và record rule theo hồ sơ/lớp được phép. Kèm kiểm tra ở endpoint nhạy cảm và cấp ID tệp từ bài làm đã xác thực. Nếu buộc dùng quyền nâng cao cho route công khai, chỉ dùng cho phiên hoặc bản ghi đã ràng buộc sau kiểm tra danh tính, thời hạn và deny-by-default. Phân biệt audio học chung và bản ghi cá nhân. Bật phân vùng cơ sở/công ty sau khi chốt mô hình và có kiểm thử người dùng kiêm vai trò, sửa liên kết và thu hồi quyền. Xem [ma trận quyền](#ma-trận-quyền-practice-đề-xuất).

### C. Nghiệp vụ học và thi

#### 8. Kiến trúc từ chương trình tới báo cáo và bộ chấm

Đề xuất chuỗi `edu.practice.program → edu.practice.unit → edu.practice.question / question.version → test.version → assignment / assignment.member → attempt / answer → assessment.revision → report`. Mỗi bài thi có cấu hình kỹ năng/phần, kiểu điểm, thời gian, phạm vi và phiên bản. Dùng lại lớp, học viên, giáo viên và định danh Odoo; dùng pattern báo cáo nội bộ từ `edu.dashboard`. Dùng chung bộ chấm xác định cho trắc nghiệm, nhập đáp án chuẩn hóa, ghép cặp/nhóm không thứ tự và nhiều đáp án hợp lệ. Placement/VSTEP/quy đổi khiên là policy tính kết quả riêng. Viết và Nói chấm tay ở bản đầu nếu đưa vào pilot Placement; cần rubric và trạng thái chờ chấm. Bài giới thiệu trên website và nhận xét buổi dạy cung cấp điểm tích hợp hiển thị, không cung cấp engine làm bài. eLearning/Survey chỉ cân nhắc nếu kiểm thử được đủ rubric, phiên bản, lịch sử điểm và tương thích toàn bộ dạng bài. [Khóa công khai](custom-addons/edu_landing/models/course.py), [dashboard](custom-addons/vnpt_hrm_dashboard/models/edu_dashboard.py), [nhận xét học sinh](custom-addons/edu_review_shadow/models/student_feedback.py).

#### 9. Placement, duyệt và xếp lớp

Mở route Placement công khai cùng domain, thu tối thiểu các trường đã được đồng ý. Tạo hồ sơ dự tuyển và lượt thi riêng, liên kết `crm.lead` nếu được duyệt, liên kết `edu.student` khi có bằng chứng. Mỗi lần thi có đề phiên bản, phiên giới hạn, thời gian và kết quả riêng. Tra cứu nội bộ theo chỉ mục người có quyền, còn ứng viên dùng mã hợp lệ và hạn truy cập. Tách **gợi ý chương trình** (điểm và policy), **lớp đề xuất** (M2O tùy chọn), **giữ chỗ** (thời hạn/sĩ số dự kiến nếu trung tâm cần), **ghi danh** (Giáo vụ duyệt rồi cập nhật quan hệ lớp). Nhãn `grade/placement` từ Hub lưu làm dữ liệu gốc; không suy diễn cấp lớp hiện tại. Bản nháp Zalo sinh từ kết quả duyệt để xem/sửa/sao chép. Không gọi dịch vụ gửi trong luồng này.

#### 10. Dạng bài, đồng hồ, phục hồi và tính toàn vẹn

Renderer riêng cho văn bản/hình/ghép cặp/điền từ/viết lại câu/đọc hiểu/ghi âm, tệp media theo câu hoặc theo phần. Lượt thi giữ `test_version`, thứ tự câu/lựa chọn, bộ tham số chấm và `deadline_at` cố định của server. Client lưu câu trả lời nháp theo phiên, gửi tăng dần theo revision và hiển thị trạng thái đồng bộ. Khi mất mạng, tải lại nháp đã được server nhận và khôi phục phiên còn hạn; áp dụng chính sách nộp trễ đã duyệt. Đồng hồ UI dựa trên mốc server, auto-submit ở client chỉ là tiện ích. Server quyết định chốt nháp khi hết giờ. Khóa duy nhất theo attempt/idempotency key và cập nhật giao dịch bảo đảm gửi hai lần chỉ chốt một kết quả. Phiên bản đã giao bất biến; lần chỉnh đề tạo version mới. Payload trước nộp chỉ có câu hỏi/media/lựa chọn, đáp án và rubric chấm giữ phía server. Kiểm tra microphone, nghe lại, giới hạn upload và khôi phục trên mobile.

#### 11. Điểm, khiên, VSTEP và sửa điểm

Không thấy sổ điểm bài luyện trong custom addon; `edu.session.student.feedback` là nhận xét buổi học. Lưu số đúng, mẫu số **phần tự chấm**, số đã trả lời/tổng đề, theo kỹ năng/phần, điểm tay riêng nullable và phiên bản policy. Tính lần đầu/gần nhất/tốt nhất từ lượt hợp lệ. Điểm chính thức tham chiếu phiên bản đã được chọn/duyệt, không tự lấy điểm tốt nhất. **Đủ câu** và **đạt chuẩn** là hai trạng thái độc lập. Với Placement giữ gợi ý theo mốc 50/80% cho nhóm thông thường, policy riêng cho đề trường/IELTS; Writing/Speaking 0–5 để trống khi chưa chấm. VSTEP dùng ngưỡng 7/10 liên tiếp từ A1, trượt A1 là chưa xác định bậc. Listening trọn đề Starters/Movers/Flyers mới có khiên Nghe nội bộ, quy đổi theo đúng `Math.round(5 × đúng/tổng)`. Giữ lịch sử chấm/sửa qua revision có người, thời điểm, lý do và giá trị trước/sau. [Model nhận xét](custom-addons/edu_review_shadow/models/student_feedback.py#L131), [số liệu Hub](docs/KIM_ACADEMY_Odoo17_Prompt.md#2-hiện-trạng-nguồn-để-đối-chiếu).

#### 12. Tiến độ theo lớp, Unit và học viên

Dùng roster đã chụp tại ngày giao bài làm mẫu số và left join với attempt theo học viên. Hiển thị **chưa làm**, **đang làm**, **đã nộp**, **chờ chấm**, **hoàn thành**, **quá hạn** theo lớp, Unit, học viên. Hoàn thành tiến độ theo đủ câu của kế hoạch, độc lập với điểm đạt và trạng thái chấm. Có thể dùng mẫu tìm kiếm/phân trang/xuất từ báo cáo Odoo; query và dữ liệu tổng hợp Practice phải xây mới. Lịch sử Hub chỉ có người đã phát sinh lượt: thiếu roster giao bài, nháp hoặc mốc hạn thì không suy ra chưa làm/đang làm/quá hạn; lưu `unknown` và thống kê riêng theo độ phủ đối soát. Khi tính % tiến độ lịch sử phải biết kế hoạch bắt buộc phiên bản nào, không kéo mẫu số từ lớp hiện tại. [Dashboard](custom-addons/vnpt_hrm_dashboard/models/edu_dashboard.py), [thành viên lớp](custom-addons/edu_gvnn/models/edu_class.py#L14).

#### 13. Media, quyền phát, dung lượng và sao lưu

Odoo quản lý metadata `ir.attachment` và filestore; video buổi học có Drive/YouTube riêng. Chưa có bằng chứng vị trí lưu và quyền sử dụng từng ảnh/PDF/audio bên Hub ngoài kiểm kê nguồn. Tách tài nguyên đề được duyệt công bố với bản ghi học sinh riêng, gắn kiểm tra vào đối tượng sở hữu tệp trước khi phát/ tải. Dùng bộ định dạng được kiểm thử trên điện thoại, hỗ trợ phát theo đoạn và giới hạn tải lên, retention, backup đúng DB + filestore hoặc kho đối tượng và khôi phục thử cùng checkpoint. Với Phonics, chỉ coi tài nguyên hoàn thành khi có bản thu người thật Anh–Anh đã được duyệt; ghi rõ từ còn thiếu. Bàn giao riêng audio gốc và manifest, PDF/ZIP, metadata từng đề, ảnh/logo/chibi, nguồn ngoài và chứng cứ quyền sử dụng. Tệp chọn trên thiết bị chỉ nhập nếu đã được upload hoặc được cấp quyền cung cấp. [Attachment](custom-addons/vnpt_base/models/ir_attachment.py), [backup production](docs/KIMACADEMY_SERVER_128.md#backup-và-rollback).

### D. Phương án tích hợp và chuyển dữ liệu

#### 14. Ba phương án giao diện và lựa chọn ưu tiên

| Phương án | Dùng lại, bảo trì và tải |
| --- | --- |
| Backend và view Odoo hiện có | Nhanh cho quản trị nội dung, danh sách và duyệt điểm. Nhiều dạng tương tác, microphone và đồng hồ cần UI riêng cho học viên. Dùng trực tiếp backend còn phải cấp vai trò nội bộ phù hợp. |
| **Giao diện làm bài riêng trong addon Odoo** | Ưu tiên. Website/Portal cùng origin dùng phiên Odoo; QWeb làm khung, chuyển dần HTML/CSS/JS Hub tương thích vào bundle riêng. ORM, quyền, QA và phát hành cùng hệ thống. Cô lập xử lý nặng, giới hạn tải media và đo tải đồng thời. |
| Giữ Hub và kết nối API | Tái sử dụng giao diện nhiều nhất, có thể phù hợp làm cầu chuyển nếu port tốn công. Tốn chi phí vận hành hai stack, quản lý SSO/token, phiên hết hạn, CORS, lỗi mạng, chủ sở hữu từng dữ liệu và đối soát. Để đường dẫn import và hợp đồng ổn định nếu cần giai đoạn này; bản đầu đề xuất không mở API ngoài. |

#### 15. Mapping và chuyển dữ liệu

Xem [bảng mapping chi tiết](#mapping-chuyển-dữ-liệu). Dùng namespace `(source_system, source_table, external_id)` duy nhất để kiểm soát retry; lưu checksum, source version, trạng thái đối soát và ID đích. Chạy thử khô, cách ly hàng thiếu, tải lặp có idempotency, và nạp bằng ORM/import service đã khóa các kênh gửi. Các timestamp được parse với timezone nguồn có bằng chứng, lưu UTC, báo cáo ngày theo `Asia/Ho_Chi_Minh`. Không ghi đè nội dung hoặc điểm lịch sử đã xác nhận chỉ vì import lại có giá trị khác. Chốt một lần toàn lượng và một lần phần chênh sau mốc dừng ghi. Đồng bộ liên tục chỉ thêm nếu chọn phương án API với một bên ghi chính cho mỗi đối tượng.

#### 16. Hợp đồng nội bộ và phương án API dự phòng

Bản đầu dùng controller cùng origin gọi các phương thức dự kiến `edu.practice.attempt.start/save_draft/submit`, `edu.practice.assessment.revise` và `edu.practice.import.batch.apply`. Principal xác định từ phiên Odoo hoặc phiên Placement đã cấp, không nhận `student_id` tùy ý từ trình duyệt để cấp quyền. Các mẫu payload bên dưới dùng ID giả. Kết quả sửa điểm và lựa chọn ghi danh cần thao tác tách, log audit và xác nhận của vai trò có quyền.

Nếu phải vận hành Hub tạm thời: Odoo → Hub chỉ trả định danh đã xác minh, phạm vi và nội dung cần cho phiên; Hub → Odoo gửi version, answers, submitted_at và external_id. Dùng xác thực máy–máy có phạm vi/secret luân chuyển và chống replay, user grant ngắn hạn nếu thao tác thay người dùng. `401/403` dừng, `409` đọc trạng thái chính thức và đối soát, `422` đưa hàng chờ, `429/5xx` thử lại hữu hạn cùng idempotency key. Không coi timeout là thất bại chắc chắn; tra trạng thái trước khi ghi lại. So sánh theo watermark/ID/checksum và lưu receipt theo lô, không ghi SQL trực tiếp vào bảng Odoo.

#### 17. Hạ tầng, kiểm thử tải và quay lui

Runbook production ghi VM ở mốc chuyển đổi **2 CPU/2 GB RAM**, Odoo, DB và các tích hợp liên quan chạy cùng môi trường. Đây là thông số lịch sử, chưa xác minh tài nguyên/cấu hình worker hiện tại. Cần đo CPU/RAM, số worker/connection, I/O filestore, tốc độ tunnel, dung lượng/giới hạn upload, số học viên và số lớp vào đồng thời. Đo baseline và tải theo roster thực tế trên staging neutralized bằng media giả. Tách kịch bản lớp mở đề, nộp gần hết giờ, nghe audio, tải bản ghi và giáo vụ xuất CSV; theo dõi p95, lỗi, pool DB, queue lag và tác động lên lịch/điểm danh. Chốt ngưỡng nghiệm thu với trung tâm sau baseline. Hạn chế tệp lớn, báo cáo phân trang, cấu hình phát media riêng nếu cần; staging không gọi provider thật. Sao lưu DB + filestore, giữ gói phát hành cũ, diễn tập phục hồi và so sánh receipt. Khi quay lui, ngừng nhận lượt Practice mới, bảo toàn dữ liệu đã nộp, khôi phục điều hướng hoặc mở Hub cũ theo kế hoạch và đối soát các lượt sau mốc chuyển. Không khôi phục đè DB nghiệp vụ đang có giao dịch mới. [Runbook production](docs/KIMACADEMY_SERVER_128.md#container-image-và-volume), [runbook dev](docs/DEV_SERVER_105.md).

#### 18. Hai luồng thí điểm và thứ tự

Ưu tiên **một lớp có học viên sẵn → một Unit → xem điểm**. Dùng lại hồ sơ, lớp, tài khoản Odoo và ít rủi ro ghi danh/thu phí. Chọn một Unit có nội dung đủ quyền, có dạng tự chấm đại diện. Sau khi chứng minh phân quyền, phiên bản và chống nộp trùng, mở **Placement → duyệt → lớp đề xuất → bản nháp Zalo** cho một đề có viết tay. Ghi danh thật là bước riêng, chỉ sau khi chốt người duyệt, thời điểm cập nhật sĩ số, xử lý trùng hồ sơ và chính sách giữ chỗ. Đính kèm ghi âm, rubric Nói, nhắc hạn và nhập lịch sử quy mô lớn chờ quyết định và tài nguyên. [Kế hoạch và nghiệm thu](#giai-đoạn-kiểm-thử-và-quay-lui).

## Đối chiếu chức năng Hub

| Nghiệp vụ Hub | Module/model.field Odoo thực tế | Bằng chứng | Dùng lại/mở rộng/tạo mới/chưa rõ | Rủi ro |
| --- | --- | --- | --- | --- |
| Trang song ngữ, logo, chibi, ảnh, liên hệ, chọn lớp/Placement/VSTEP | `edu_landing`, `website`, `vnpt_base` | [Manifest website](custom-addons/edu_landing/__manifest__.py) | Dùng lại website và nhận diện được phép; tạo trang Practice và quản lý dịch nội dung | Kiểm kê quyền ảnh và nhãn song ngữ. |
| Mã phòng, mã giáo viên, `/#manage`, học không cần ChatGPT | `/web/login`, `res.users`, nhóm GVNN, `schedule_edit_token` | [Login](custom-addons/vnpt_base/controllers/main.py), [quyền](custom-addons/edu_gvnn/security/security.xml) | Dùng lại phiên Odoo; tạo đăng nhập/mời và quyền Practice; thay cơ chế mã chia sẻ | Mã chung và link lịch không phải danh tính. |
| 17 phòng giáo trình, khối 1–9, Cambridge, IELTS, Phonics; B2 First ở Placement/Listening | `edu.class`, `edu.landing.course` | [Lớp](custom-addons/edu_gvnn/models/edu_class.py), [trang khóa](custom-addons/edu_landing/models/course.py) | Dùng lại lớp thực tế; mới chương trình/Unit/chuyên đề, ánh xạ n lớp đến chương trình | Kiểm kê số Unit theo từng phòng, không thêm phòng B2 giả định. |
| Ghi nhớ, từ vựng song ngữ, ví dụ, gợi ý Viết/Nói, đọc hiểu, câu chọn/nhập và trộn | Website, chưa thấy ngân hàng câu hỏi trong addon | [Website](custom-addons/edu_landing/__manifest__.py), [nguồn Hub](docs/KIM_ACADEMY_Odoo17_Prompt.md) | Tạo mới nội dung có version, renderer và bộ chấm | Thiếu nguồn code/JSON thì D1 không đủ để tái dựng đề. |
| Unit, nửa đầu/nửa sau/tổng hợp, từ vựng, ngữ pháp, EXTRA, kế hoạch và 50 lượt gần nhất | `edu.student.class_ids`, mẫu báo cáo GVNN | [Học viên](custom-addons/edu_gvnn/models/edu_student.py), [dashboard](custom-addons/vnpt_hrm_dashboard/models/edu_dashboard.py) | Tạo mới scope, giao bài, tiến độ, danh sách lượt có phân trang | Đủ câu ≠ đạt chuẩn; lịch sử thiếu roster. |
| Word Form lớp 6 (12×40, đề trộn 20), trò chơi, luyện nói HKI/EXTRA 6–8 | Chưa thấy engine tương ứng trong Odoo; có `ir.attachment` | [Tệp](custom-addons/vnpt_base/models/ir_attachment.py), [nguồn Hub](docs/KIM_ACADEMY_Odoo17_Prompt.md) | Tạo renderer/import và ghi âm nếu xác minh đủ nguồn | Nháp/local storage, bản ghi trên thiết bị, link ngoài cần kiểm kê; chưa xác nhận đề cương Anh 6 HKI và 6 audio Unit. |
| Phonics 1/2 và Global Success 1, nghe/chọn âm/từ/hình, ghép, điền, nghe lặp lại | Website và attachment | [Tệp](custom-addons/vnpt_base/models/ir_attachment.py) | Dùng nền; mới renderer/audio map và nguồn thu người thật Anh–Anh | File local hoặc dự phòng giọng tổng hợp không đạt mục tiêu nội dung. |
| Placement 18 đề, 40 mục, online/tại trung tâm, đồng ý, đồng hồ/chống trùng | `crm.lead`, `edu_website_registration`; `edu.session.session_type` là nghiệp vụ khác | [CRM](custom-addons/edu_landing/models/crm_lead.py), [buổi học](custom-addons/edu_gvnn/models/edu_session.py#L24) | Dùng lại lead tùy chọn; mới ứng viên/phiên/đề, giữ các mốc 30/45/50/80 phút theo đề | `grade` có thể là tên đề; mục Placement có audio đang chuyển thành đọc/từ vựng nên chưa phải bài nghe thực. |
| Điểm Placement theo kỹ năng, gợi ý, Viết/Nói 0–5, tìm/lọc quản lý | `edu.student`, `edu.session.student.feedback` có nháp/duyệt riêng cho buổi học | [Feedback](custom-addons/edu_review_shadow/models/student_feedback.py#L131) | Tạo điểm theo policy, chấm tay, tra cứu đã phân quyền | Không đổi điểm trống thành 0; không áp policy thường cho IELTS/đề trường. |
| Chọn lớp, trạng thái chờ/đã xếp, mẫu Zalo sửa/sao chép | `edu.class.student_ids`, `edu_zalo` | [Lớp](custom-addons/edu_gvnn/models/edu_class.py), [Zalo](docs/ZALO_SCHEDULE.md) | Mới nghiệp vụ duyệt/đề xuất/nháp Zalo; ghi danh qua quan hệ lớp sau khi có quyết định | Text lớp Hub không chứng minh đã ghi danh; tránh phát sinh thông báo và phí. |
| VSTEP 50 câu A1–C1, 45 phút gợi ý, báo cáo riêng | Chưa thấy sổ điểm hoặc policy VSTEP | [Khảo sát addon GVNN](custom-addons/edu_gvnn) | Mới thang xét 7/10 liên tiếp và báo cáo; dùng chung bộ chấm xác định | Không suy ra bậc khi trượt A1, không biến thời gian gợi ý thành hạn cứng. |
| Listening đề ngắn, 15 trọn đề, media PDF/ZIP/audio, nhiều đáp án/nhóm không thứ tự, CSV | Attachment, mẫu báo cáo/xuất GVNN | [Tệp](custom-addons/vnpt_base/models/ir_attachment.py), [wizard](custom-addons/edu_gvnn/wizard) | Dùng nền; mới renderer theo phần, tên lớp và báo cáo theo ngày VN; giữ short/full | 30 bộ ngắn/cấp có thể dùng chung câu nguồn. Không suy ra 30 trọn đề mỗi cấp. |
| Khiên Nghe trẻ em, Starters Đọc–Viết và kho nội dung ngoài | Không thấy policy khiên trong GVNN | [Nguồn Hub](docs/KIM_ACADEMY_Odoo17_Prompt.md#2-hiện-trạng-nguồn-để-đối-chiếu) | Tạo policy riêng cho đúng nhóm. Chưa đủ bộ Đọc–Viết 5 phần/25 câu và hệ thống khiên 10 tổng | Cần chốt phạm vi Grammar Global 6, kho giảng dạy và quyền nguồn ngoài; link/sách chưa phải bài thi. |

## Sơ đồ dữ liệu và luồng

Trong sơ đồ, các đối tượng có tiền tố `Practice` là đề xuất.

```mermaid
flowchart LR
    U["res.users / res.partner"] --> V["Practice liên kết tài khoản đã duyệt"]
    V --> S["edu.student"]
    V --> T["edu.teacher"]
    S <-->|"nhiều lớp"| C["edu.class"]
    T <-->|"giáo viên phụ trách"| C
    C --> P["Practice chương trình"]
    P --> Q["Unit / câu hỏi phiên bản / đề phiên bản"]
    C --> A["Practice bài giao + roster"]
    Q --> A
    A --> L["Practice lượt làm / đáp án / tệp riêng"]
    S --> L
    L --> R["Practice điểm và lịch sử sửa"]
    H["Practice ứng viên / Placement"] --> R
    H -. "sau xác minh, có thể nối" .-> S
    H -. "lead tùy chọn" .-> CRM["crm.lead"]
```

```mermaid
flowchart TD
    S["Pilot 1 · Học viên có sẵn đăng nhập"] --> A["Giáo viên giao 1 Unit cho roster"]
    A --> B["Làm, lưu nháp, nộp và chấm"]
    B --> C["Xem điểm trên hồ sơ và tiến độ lớp"]
    P["Pilot 2 · Ứng viên làm Placement"] --> Q["Tự chấm + giáo viên duyệt Viết/Nói"]
    Q --> R["Đề xuất lớp thực tế"]
    R --> Z["Sinh bản nháp Zalo · không gửi"]
    R -. "ngoài pilot, cần phê duyệt" .-> E["GHI DANH · đổi thành viên và sĩ số"]
    Z -. "ngoài pilot, thao tác riêng" .-> M["GỬI TIN · người có quyền xác nhận"]
    E -. "quy trình GVNN độc lập" .-> F["HỌC PHÍ · chỉ theo nghiệp vụ thu/hoàn và buổi học hiện tại"]
```

## Ma trận quyền Practice đề xuất

Ma trận này áp dụng cho addon mới; các ACL GVNN đang có được mô tả ở câu 7. Đọc dữ liệu cá nhân, chấm lại và xuất file là quyền riêng. Quyền ở nhiều vai trò không tự cấp phạm vi ngoài lớp/hồ sơ được giao.

| Vai trò | Phạm vi và điểm/bản ghi | Zalo, duyệt, ghi danh, xuất |
| --- | --- | --- |
| Khách Placement | Phiên/lượt của chính mình và kết quả đã cho phép. Không tra theo tên hoặc Zalo qua route công khai | Không xuất danh sách, không ghi danh, không xem người khác. |
| Học viên | Bài được giao hoặc tự luyện được cấp; nháp, điểm công bố và audio của mình | Không mở API quản trị; không xem roster. |
| Phụ huynh | Các con có liên kết đã duyệt; mặc định xem điểm/tiến độ công bố. Nghe bản ghi và xem từng đáp án theo lựa chọn của trung tâm | Chưa cấp xuất danh sách hay chấm. |
| Giáo viên | Lớp được giao; xem câu trả lời, điểm và bản ghi cần để chấm; sửa điểm theo revision trong phạm vi | Giao bài, chấm lại có lý do; không tự ghi danh, gửi Zalo hoặc xuất thông tin liên hệ. |
| Giáo vụ/tuyển sinh | Ứng viên và lớp được phân công; xem liên hệ cần để xác minh; xử lý hồ sơ trùng | Duyệt ứng viên, đề xuất/ghi danh khi có quyền riêng; dựng bản nháp Zalo; xuất theo phạm vi nếu được cấp. |
| Quản lý Practice | Phạm vi trung tâm/cơ sở được phân công; duyệt nội dung, rubric và ngoại lệ | Duyệt chấm lại, phân quyền, kiểm soát export và quyết định mở kênh gửi. |
| Worker/import | Tài khoản dịch vụ giới hạn loại bản ghi, tiến trình và tác vụ cụ thể | Không gửi Zalo, thu học phí hoặc cấp quyền người dùng trong khi import. |

## Mapping chuyển dữ liệu

`edu.practice.source.map` đề xuất giữ khóa duy nhất `source_system + source_table + external_id`, hash payload/nguồn, model + ID đích và trạng thái `matched/pending/conflict/imported`. Mọi ghi nhận tên nguồn, email, Zalo và cookie dùng dữ liệu tối thiểu, ẩn khỏi report phổ thông. Dùng mã Odoo đã xác nhận hoặc ánh xạ đã duyệt để gắn `student_id`; nếu không có, giữ lượt lịch sử chưa liên kết trong vùng hạn chế. Mỗi hàng bên dưới dùng khóa gồm namespace đó và ID được chỉ định.

| Nguồn | Trường → đích đề xuất | Chuyển đổi, khóa, thiếu dữ liệu |
| --- | --- | --- |
| D1 `attempts` | `id → external_id`, `created → submitted_at` nếu đúng ngữ nghĩa, `payload.profile → applicant`, `payload đề/kết quả/bài viết/gợi ý nói → attempt/answer/assessment`, `review/writing/speaking → assessment.revision`, `placement/note → placement.source_label/note` | Khóa `attempts/id`. Parse JSON theo schema/version, giữ đề gốc và điểm tay nullable. Thiếu liên hệ thì gắn ứng viên lịch sử chưa xác minh; placement văn bản không thành `class_id` thật. Thiếu timeline ghi nhận đúng trường nguồn. |
| D1 `learning_attempts` | `id → external_id`, `student_id/learner_key/student_name → source_identity`, `class_id → program_id`, `scope/unit/test_key → test_version`, `points/total/answered/result/created → score/attempt/answers/submitted_at` | Khóa `learning_attempts/id`. Chuẩn hóa scope/Unit theo phòng và revision đã xuất. Giữ điểm nguồn nếu thiếu đề hoặc câu trả lời. Không ghép cookie/tên, không giả lập roster quá khứ. |
| D1 `listening_attempts` | `id → external_id`, `student_id/student_name → source_identity`, `academy_class → source_label`, `level/test_number/format → test_version`, `points/total/result → assessment/answers`, `started/submitted → started_at/submitted_at` | Khóa `listening_attempts/id`, giữ `short/full`, tách mã đề và media. Lớp text chỉ map khi đã duyệt. Giữ timezone và timestamp gốc nếu nhập không chắc. |
| D1 `vstep_attempts` | `id → external_id`, `student_id/student_name → source_identity`, `result → assessment.raw_result + điểm từng bậc`, `created → submitted_at` khi hợp lệ | Khóa `vstep_attempts/id`. Giữ kết quả nguồn, chỉ tính lại nếu có đủ số đúng theo bậc và policy đã biết. |
| D1 `class_keys`, `unlock_attempts` | Không chuyển mã phiên/giới hạn thử mã thành hồ sơ, tài khoản hay mật khẩu | Chỉ tham chiếu hành vi bảo vệ để thiết kế rate limit mới; không cần dump giá trị bí mật. |
| Code, JSON, Unit, EXTRA, Word Form, Phonics, Placement, Listening và VSTEP | `room → program`, `unit/topic → unit`, `item/options/keys/rubric → question.version`, `test order/scope/timer → test.version`, kế hoạch → template giao bài | Khóa kho + đường dẫn hoặc ID ổn định + commit/content hash. Tách đáp án khỏi payload học viên. Kiểm kê câu tái dùng, version, dữ liệu ngoài repo và nội dung chỉ ở trình duyệt. |
| Audio, ảnh, PDF/ZIP, tệp ghi âm | `asset ID/path → asset/ir.attachment`, owner, MIME, kích thước, SHA-256, quyền và thời hạn | Khóa nguồn + ID; hash để kiểm tra và chống lưu trùng trong cùng phạm vi quyền. Không hợp nhất tệp riêng của hai học viên chỉ vì cùng hash. Thiếu file thì ghi trạng thái và báo cáo. |

### Mẫu dữ liệu giả

Placement – phiên bản đề và mẫu số phần tự chấm tách riêng; đề xuất xếp lớp chưa phải ghi danh.

```json
{"source_system":"practice_hub","source_table":"attempts","external_id":"PL-DEMO-1","applicant_ref":"APPLICANT-DEMO-1","test_version":"MOVERS:v1","submitted_at":"2026-12-12T03:10:00Z","objective_correct":31,"objective_total":39,"answered":40,"total_items":40,"writing_score":null,"speaking_score":null,"placement_state":"pending_manual_review"}
```

Lượt học – định danh đích là hồ sơ đã đối soát, scope và phiên bản đề có thể truy vết.

```json
{"source_system":"practice_hub","source_table":"learning_attempts","external_id":"LEARN-DEMO-1","verified_student_code":"STUDENT-DEMO-1","program_key":"GLOBAL-6","unit_key":"U01","test_version":"U01-CORE:v1","scope":"unit","points":8,"total":10,"answered":10,"submitted_at":"2026-12-12T04:30:00Z"}
```

## Giai đoạn, kiểm thử và quay lui

| Giai đoạn và độ phức tạp | Phụ thuộc, nghiệm thu, quay lui |
| --- | --- |
| 0 · Khảo sát/đối soát – vừa | Nhận repo, schema, fixture và danh mục media. Chốt sở hữu dữ liệu, quyền, tiêu chí điểm và phạm vi. So số câu/bài/chương trình/tệp theo nguồn; chưa thay đổi vận hành. |
| 1 · Pilot Unit – vừa | Một nhóm tài khoản đã xác minh, một lớp, một Unit. Nghiệm thu lọc theo lớp, lưu nháp, điểm, phiên bản, hồ sơ và desktop/390 px. Nếu không đạt, tắt route/menu Practice trên staging, giữ dữ liệu pilot để đối chiếu. |
| 2 · Pilot Placement – vừa/cao | Chốt chính sách danh tính, đồng ý, quy tắc chấm tay và duyệt. Một đề, báo cáo, lớp đề xuất, bản nháp Zalo; không ghi danh thật. Nếu không đạt, dừng route Placement mới; kết quả đã nhận vẫn lưu để đối chiếu. |
| 3 · Phần luyện còn lại và chuyển lịch sử – cao | Cần ngân hàng, media, quyền sử dụng, snapshot/watermark và match roster. Kiểm tra fixture parity cho từng loại, điểm và thống kê đối soát, kiểm thử tải. Giữ Hub hoạt động đến lúc chốt và có mốc quay lui đã diễn tập. |
| 4 · Mở rộng production – cao | Chỉ khi nghiệm thu dev, perf, quyền, backup/restore và chốt thời điểm. Chuyển theo từng nhóm, không ghi hai đầu cùng lúc. Nếu có lỗi, giới hạn route/addon Practice, chuyển điều hướng về Hub theo kế hoạch và đối soát lượt đã nộp. |

**Bộ kiểm thử bắt buộc.** Tạo fixture hai học viên trùng tên, hai anh chị em dùng chung số phụ huynh, một người học hai lớp và đổi lớp giữa kỳ, nghỉ/học lại và tài khoản bị thu hồi. Thử gửi nộp đồng thời hai lần, mất mạng rồi tiếp tục, deadline, chỉnh version sau giao bài, chấm lại có audit, đo lớp chưa làm từ roster và kiểm tra quyền chéo qua URL, API và attachment. Chạy import lịch sử hai lần và so số lượt, điểm, cảnh báo đối soát và hash media. So trước/sau về thành viên lớp khi chưa ghi danh, tuần/kỳ lương đã khóa, phiếu thu/hoàn, số dư và sổ gửi Zalo. Mock kênh gửi, không phát sinh học phí hoặc thông báo. Đối chiếu số đúng/mẫu số, 0–5 nullable, ngưỡng VSTEP, phạm vi khiên và ngày Việt Nam với fixtures Hub. Dùng [test điểm danh/học phí](custom-addons/edu_gvnn/tests/test_tuition_confirmation.py), [test khóa tuần](custom-addons/edu_gvnn/tests/test_week_lock.py), [test nhập lịch sử](custom-addons/edu_gvnn/tests/test_import_history.py) làm bộ kiểm tra hồi quy khi triển khai sau này. Đợt khảo sát này chỉ đọc các test, chưa chạy.

## A. Quyết định kỹ thuật có thể thống nhất từ mã nguồn

1. Dùng ID hồ sơ Odoo làm đích ánh xạ và duy trì một nguồn hồ sơ. Phòng là chương trình, lớp vận hành là `edu.class` và điểm tự luyện là đối tượng mới.
2. Bổ sung Practice như addon riêng; vận hành cùng website/phiên Odoo, giao diện luyện riêng. Quyền người học/phụ huynh/giáo viên ngoài đặt theo quan hệ đã xác minh.
3. Có phiên bản đề, roster lần giao, lượt làm, audit chấm, khóa chống trùng và routing riêng. Vùng lịch sử chưa match không có quyền công bố kết quả.
4. Tách đề xuất xếp lớp, giữ chỗ, ghi danh, thu phí và gửi tin. Bản đầu không tự gọi API ngoài hoặc provider, không chuyển mật khẩu/token của Hub.
5. Dùng source Hub bản cụ thể cho dữ liệu chương trình và điểm; kiểm kê cả D1, code, JSON và media trước khi cam kết chuyển toàn bộ.

## B. Câu hỏi nghiệp vụ chặn triển khai

| Câu hỏi | Lựa chọn và khuyến nghị | Hệ quả |
| --- | --- | --- |
| 1. Ai được luyện? | Online, toàn bộ học viên đang học, hoặc chọn theo lớp. **Khuyến nghị** chọn theo lớp thí điểm, áp dụng cho cả hình thức đã duyệt. | Quyết định phạm vi và mẫu số báo cáo. |
| 2. Học viên dùng tài khoản riêng, phụ huynh thao tác thay hay cả hai? | **Khuyến nghị** tài khoản riêng cho em đủ điều kiện, phụ huynh dùng tài khoản riêng để xem nhiều con đã xác minh. | Cần quy trình mời, xác minh và thu hồi. |
| 3. Phụ huynh xem gì? | Chỉ điểm/tiến độ, có đáp án, hoặc cả bản ghi. **Khuyến nghị** điểm/tiến độ công bố, cấp thêm theo quyết định riêng. | Chi phối ma trận quyền, thông báo và retention. |
| 4. Ai duyệt liên kết hồ sơ, chấm lại và ghi danh? | Giáo viên, Giáo vụ/Quản lý, hoặc duyệt hai bước. **Khuyến nghị** GV chấm, Giáo vụ xác minh/xếp lớp, Quản lý duyệt ngoại lệ. | Quy định quyền audit và trách nhiệm khi sửa. |
| 5. Xếp lớp có giữ chỗ và cập nhật sĩ số ngay không? | Chỉ gợi ý, giữ chỗ có hạn, hoặc ghi danh ngay sau duyệt. **Khuyến nghị** chỉ gợi ý ở pilot; ghi danh có xác nhận riêng sau đó. | Xác định thời điểm thay đổi roster và xử lý chỗ trống. |
| 6. Chuyển lớp xử lý bài cũ thế nào? | Giữ lịch sử, tiếp tục bài cũ tới hạn, hoặc đóng ngay. **Khuyến nghị** giữ lịch sử, mặc định giao bài mới theo lớp mới; chốt bài đang mở theo trường hợp. | Ảnh hưởng quyền xem, tiến độ và mẫu số. |
| 7. Chọn điểm chính thức, hạn nộp và thời điểm xem đáp án? | Lần đầu/gần nhất/tốt nhất/duyệt; cứng hoặc có ngoại lệ. **Khuyến nghị** hiện nhiều chỉ số, điểm chính thức do policy chọn; giữ rubric, khóa xem đáp án đến khi được phép. | Cần policy rõ theo Unit, Placement, VSTEP và Listening. |
| 8. Chuyển lịch sử nào và giữ bản ghi bao lâu? | Chỉ điểm đã chốt hoặc cả câu trả lời/media. **Khuyến nghị** chuyển điểm/lượt xác minh trước, mở thêm media sau kiểm tra quyền và retention. | Thay đổi dung lượng, chi phí và phạm vi đối soát. |
| 9. Thông báo Placement/Practice qua kênh nào? | Portal, bản nháp Zalo, hoặc gửi tự động. **Khuyến nghị** Portal và bản nháp ở pilot. | Thêm gửi tự động cần duyệt người nhận, nội dung và chống trùng riêng. |
| 10. Pilot ở lớp/Unit nào và các site riêng có vào phạm vi không? | Một Unit đầy đủ tài nguyên, thêm một Placement ở vòng sau; Grammar Global 6/kho tài liệu xét riêng. **Khuyến nghị** chọn lớp có đại diện giáo viên và phụ huynh để nghiệm thu. | Chốt thời gian, bộ fixture, các tài nguyên bắt buộc và tiêu chí mở rộng. |

## C. Bên Hub cần bàn giao

- Repo và commit `c5270f4`, source HTML/CSS/JS, `build.mjs`, lockfile, Worker/routes, auth/session/rate limit, D1 DDL/migration/index, kịch bản triển khai và test. Nếu giao mã khác commit, kèm diff so với bản 30.
- Export D1 ẩn danh đại diện cả bốn bảng lượt làm, dictionary từng trường và JSON schema theo version, khóa ổn định, timezone, số dòng/checksum và cơ chế export delta. Có fixture thiếu liên hệ, trùng tên/chung Zalo/chung máy, mất nháp, thử lại, note và placement text. Không cung cấp mã phòng thật, cookie, token hoặc mật khẩu.
- Bảng ánh xạ ID Hub sang mã học viên đã xác minh nếu đã có, thẩm quyền sửa và nguồn xác minh. Kèm danh sách nhãn lớp/level/chương trình và trạng thái ghi danh nếu có dữ liệu. Không gửi danh sách cá nhân thật cho khảo sát.
- Ngân hàng lấy từ **code, JSON, asset và nguồn ngoài**, đủ 17 phòng, Placement, VSTEP, Listening, Word Form, Phonics, EXTRA và nội dung hiển thị; cấu trúc Unit/phần, phiên bản, nguồn câu hỏi tái dùng, tham số trộn, renderer, rubric, công thức chấm và bộ golden fixtures.
- Manifest asset gồm ID, đường dẫn, MIME, quyền sử dụng, checksum, license và bản thu gốc Anh–Anh. Đánh dấu thiếu audio/đáp án, tài liệu dùng link ngoài, tệp local, recording chưa tải và trạng thái đề cương Anh 6. Liệt kê site độc lập cùng owner và phạm vi.
- Mẫu CSV và ảnh màn hình theo vai trò đã ẩn danh, quy tắc lọc ngày VN, tiêu chí đủ câu/đạt chuẩn, mẫu Zalo thủ công, quy trình chấm lại và quyết định xem đáp án. Kèm số lớp/lượt đồng thời và kích cỡ tệp dự kiến nếu đo được.

## Phạm vi phiên bản đầu tiên

**Đề xuất đưa vào** – Odoo làm nguồn hồ sơ, một lớp và một Unit có bộ đề phiên bản, phiên đăng nhập, giao bài có roster, nháp, nộp một lần, chấm xác định, và xem điểm theo học viên/lớp. Pilot Placement tiếp theo dùng một đề có chấm tay, lưu ứng viên, duyệt, đề xuất lớp và sinh nháp Zalo.

**Để sau nghiệm thu** – Ghi danh thật qua Placement, giữ chỗ thu phí, phát tin, import toàn bộ lịch sử, toàn bộ bộ đề/asset còn thiếu, Word Form cục bộ, Speaking ghi âm/chấm AI, kho liên kết ngoài và đồng bộ hai hệ thống qua API. Mục tiêu tích hợp toàn bộ giữ nguyên; mỗi hạng mục chỉ đưa vào sau khi đã có tài nguyên, quyền và tiêu chí nghiệm thu. Giai đoạn hiện tại kết thúc ở tài liệu để hai bên thống nhất.
