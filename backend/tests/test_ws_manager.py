"""Unit tests for ConnectionManager channel counting."""

from app.notifications.ws_manager import ConnectionManager


def test_manager_initial_counts_zero():
    mgr = ConnectionManager()
    assert mgr.active_count("alerts") == 0
    assert mgr.active_count("incidents") == 0
    assert mgr.active_count("monitoring") == 0
