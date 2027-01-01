# Camera Credential Protection

RTSP URLs containing credentials are encrypted with Fernet/HMAC before persisting to SQLite and masked (`***:***`) on API output and logs.
