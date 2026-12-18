{
    'name': 'GVNN - Nhận xét AI chạy song song (worker nội bộ)',
    'version': '17.0.1.14.0',
    'license': 'LGPL-3',
    'summary': 'Kim Worker (review worker nội bộ): báo cáo AI chính cho buổi chưa có nhận xét, Gemini dự phòng; so sánh với Gemini.',
    'depends': ['edu_gvnn', 'edu_session_review', 'edu_video'],
    'external_dependencies': {'python': ['requests']},
    'data': ['security/ir.model.access.csv', 'views/shadow.xml', 'views/session.xml', 'views/highlight.xml', 'views/highlight_video.xml', 'views/student_check.xml', 'views/student_feedback.xml', 'views/test_split.xml', 'data/cron.xml', 'data/clip_cron.xml',
             'data/split_cron.xml', 'data/test_video_cron.xml'],
    'assets': {'web.assets_backend': ['edu_review_shadow/static/src/highlight_video/*',
                                     'edu_review_shadow/static/src/test_split/*']},
    'installable': True,
}
