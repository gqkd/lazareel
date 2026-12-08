"""Windows toast notifications from WSL. Never raises: a missing toast must not fail a step."""

from __future__ import annotations

import base64
import logging
import shutil
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

log = logging.getLogger(__name__)

POWERSHELL_FALLBACK = "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"

SCRIPT = """
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] > $null
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml('{xml}')
$toast = New-Object Windows.UI.Notifications.ToastNotification $xml
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{app_id}').Show($toast)
"""


def _powershell() -> str | None:
    found = shutil.which("powershell.exe")
    if found:
        return found
    return POWERSHELL_FALLBACK if Path(POWERSHELL_FALLBACK).exists() else None


def toast(title: str, message: str, enabled: bool = True) -> bool:
    if not enabled:
        return False
    exe = _powershell()
    if not exe:
        log.debug("notify: powershell.exe not available")
        return False
    xml = (
        '<toast><visual><binding template="ToastGeneric">'
        f"<text>{escape(title)}</text><text>{escape(message)}</text>"
        "</binding></visual></toast>"
    ).replace("'", "''")
    script = SCRIPT.format(xml=xml, app_id=APP_ID)
    encoded = base64.b64encode(script.encode("utf-16-le")).decode()
    cwd = "/mnt/c" if Path("/mnt/c").is_dir() else None  # avoid UNC cwd warnings
    try:
        proc = subprocess.run(
            [exe, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
            capture_output=True, timeout=20, cwd=cwd,
        )
        if proc.returncode != 0:
            log.debug("notify: powershell exit %s", proc.returncode)
            return False
        return True
    except Exception as exc:  # noqa: BLE001
        log.debug("notify: %s", exc)
        return False
