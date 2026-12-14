\set ON_ERROR_STOP on
BEGIN;
DO $$ BEGIN
    IF current_database() <> 'kimacademy' THEN
        RAISE EXCEPTION 'Only the development kimacademy database may be neutralized';
    END IF;
END $$;
UPDATE ir_cron SET active=false;
UPDATE ir_mail_server SET active=false, smtp_pass=NULL;
UPDATE edu_video_config SET auto_upload=false, processing_enabled=false,
    review_enabled=false, review_auto=false, review_api_key=NULL,
    client_secret=NULL, credential_json=NULL, credential_filename=NULL,
    refresh_token=NULL, access_token=NULL, expires_at=0,
    youtube_refresh_token=NULL, youtube_access_token=NULL, youtube_expires_at=0,
    state='disconnected', drive_state='disconnected',
    redirect_uri='http://localhost:8069/edu-video/google/callback';
UPDATE edu_zalo_config SET auto_send=false, state='disconnected', qr=NULL;
DELETE FROM ir_config_parameter WHERE key='edu_zalo.bridge_token';
INSERT INTO ir_config_parameter(key,value) VALUES
    ('web.base.url','https://dev.kimacademy.uk'), ('web.base.url.freeze','True'),
    ('edu_zalo.bridge_url','http://127.0.0.1:9'), ('database.is_neutralized','True')
ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value;
COMMIT;
