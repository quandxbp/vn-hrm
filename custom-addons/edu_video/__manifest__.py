{
    'name': 'GVNN - Google Video',
    'version': '17.0.1.11.0',
    'license': 'LGPL-3',
    'depends': ['edu_gvnn'],
    'external_dependencies': {'python': ['requests', 'PIL']},
    'data': ['security/ir.model.access.csv', 'views/config.xml', 'views/retry_all.xml', 'views/video.xml', 'data/cron.xml'],
    'installable': True,
    'assets': {'web.assets_backend': ['edu_video/static/src/scss/config.scss']},
}
