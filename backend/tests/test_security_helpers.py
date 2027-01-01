"""Unit tests for RTSP masking and encryption round-trip."""

from app.core.security import decrypt_stream_url, encrypt_stream_url, mask_rtsp_credentials


def test_rtsp_encrypt_decrypt_roundtrip():
    url = "rtsp://camuser:s3cr3t@10.0.0.5:554/ch1"
    enc = encrypt_stream_url(url)
    assert "s3cr3t" not in enc
    assert decrypt_stream_url(enc) == url
    assert "s3cr3t" not in mask_rtsp_credentials(url)
