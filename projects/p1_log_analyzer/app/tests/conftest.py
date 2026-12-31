"""
Shared pytest fixtures for log analyzer tests.
All fixtures use synthetic data only — no real device logs.
"""
import sys
from pathlib import Path

import pytest

# Add src to path so tests can import the package
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


# ══════════════════════════════════════════════════════════════════
# SYNTHETIC LOG FIXTURES
# ══════════════════════════════════════════════════════════════════

@pytest.fixture
def clean_log():
    """A log with no failure events."""
    return "\n".join([
        "2024-01-15 10:00:00.001  I  bt_hci  : HCI connection established",
        "2024-01-15 10:00:00.100  I  bt_a2dp : A2DP sink connected, codec=AAC",
        "2024-01-15 10:00:01.000  I  audio   : Audio routing: phone -> earbuds",
        "2024-01-15 10:00:02.000  D  bt_hci  : RSSI=-62dBm, link quality=excellent",
    ])


@pytest.fixture
def bt_disconnect_log():
    """Log with BT disconnection events."""
    return "\n".join([
        "2024-01-15 10:23:43.001  E  bt_hci  : HCI ACL disconnect event, reason=0x08",
        "2024-01-15 10:23:44.001  E  bt_hci  : HCI ACL disconnect event, reason=0x08",
        "2024-01-15 10:23:45.001  E  bt_hci  : HCI ACL disconnect event, reason=0x22",
    ])


@pytest.fixture
def sco_fail_log():
    """Log with SCO failures."""
    return "\n".join([
        "2024-01-15 11:00:01.200  E  bt_sco  : SCO setup rejected by remote, reason=0x1F",
        "2024-01-15 11:00:01.400  E  bt_sco  : SCO connection failed — CVSD also rejected",
        "2024-01-15 11:00:01.500  E  bt_sco  : eSCO negotiation failed after 2 attempts",
    ])


@pytest.fixture
def panic_log():
    """Log with PANIC and COREDUMP."""
    return "\n".join([
        "2024-01-15 11:00:01.800  E  bt_stack : ASSERTION FAILED: sco_handle != NULL",
        "2024-01-15 11:00:01.900  E  firmware : PANIC: null pointer in hfp_audio_route",
        "2024-01-15 11:00:01.950  E  firmware : COREDUMP: writing 48KB to flash sector 7",
    ])


@pytest.fixture
def mixed_failures_log():
    """Log with multiple failure types — used for integration tests."""
    return "\n".join([
        "2024-01-15 10:23:41.112  E  bt_hci   : HCI ACL disconnect, reason=0x08",
        "2024-01-15 10:23:41.890  E  bt_hci   : HCI ACL disconnect, reason=0x08",
        "2024-01-15 10:23:43.001  E  bt_sco   : SCO setup rejected by remote device",
        "2024-01-15 10:23:43.512  E  bt_sco   : SCO connection failed, air_mode incompatible",
        "2024-01-15 10:23:44.001  E  audio_hal: A2DP audio routing failure — sink not ready",
        "2024-01-15 10:23:47.001  E  firmware : PANIC: null pointer in bt_reconnect_handler",
        "2024-01-15 10:23:47.002  E  firmware : COREDUMP: memory state captured",
    ])


@pytest.fixture
def no_timestamp_log():
    """Log lines without timestamps — tests parser fallback."""
    return "\n".join([
        "ERROR: BT disconnect, no timestamp available",
        "ERROR: SCO connection failed",
        "PANIC: firmware assertion failure",
        "INFO: system starting up",
    ])


@pytest.fixture
def python_pytest_log():
    """Simulated pytest output log."""
    return "\n".join([
        "FAILED tests/test_bt.py::test_connect_reconnect - AssertionError: device not connected",
        "FAILED tests/test_audio.py::test_sco_call - AssertionError: SCO handle is None",
        "E  AssertionError: Expected BT_STATE.CONNECTED, got BT_STATE.DISCONNECTED",
        "2024-01-15 10:00:01.000 - test_runner - ERROR - Test case failed after 3 retries",
    ])
