from __future__ import annotations

import sys
from pathlib import Path


APP_NAME = "YierBubuMori"
MAC_LABEL = "local.yierbubumori"


def launch_command() -> list[str]:
    script = Path(__file__).resolve().parent.parent / "run.py"
    entry = str(script if script.exists() else Path(sys.argv[0]).resolve())
    executable = Path(sys.executable)
    if sys.platform == "win32" and executable.name.lower() == "python.exe":
        pythonw = executable.with_name("pythonw.exe")
        if pythonw.exists():
            executable = pythonw
    return [str(executable), entry]


class AutostartManager:
    def is_enabled(self) -> bool:
        if sys.platform == "win32":
            return self._windows_enabled()
        if sys.platform == "darwin":
            return self._mac_plist().exists()
        return self._linux_desktop().exists()

    def set_enabled(self, enabled: bool) -> None:
        if enabled:
            self.enable()
        else:
            self.disable()

    def enable(self) -> None:
        if sys.platform == "win32":
            self._windows_enable()
        elif sys.platform == "darwin":
            self._mac_enable()
        else:
            self._linux_enable()

    def disable(self) -> None:
        if sys.platform == "win32":
            self._windows_disable()
        elif sys.platform == "darwin":
            self._mac_plist().unlink(missing_ok=True)
        else:
            self._linux_desktop().unlink(missing_ok=True)

    def _windows_key(self):
        import winreg

        return winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE | winreg.KEY_READ,
        )

    def _windows_enabled(self) -> bool:
        try:
            import winreg

            key = self._windows_key()
            try:
                winreg.QueryValueEx(key, APP_NAME)
                return True
            except FileNotFoundError:
                return False
            finally:
                winreg.CloseKey(key)
        except OSError:
            return False

    def _windows_enable(self) -> None:
        import winreg

        command = subprocess_quote(launch_command())
        key = self._windows_key()
        try:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, command)
        finally:
            winreg.CloseKey(key)

    def _windows_disable(self) -> None:
        try:
            import winreg

            key = self._windows_key()
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                return
            finally:
                winreg.CloseKey(key)
        except OSError:
            return

    def _mac_plist(self) -> Path:
        return Path.home() / "Library" / "LaunchAgents" / f"{MAC_LABEL}.plist"

    def _mac_enable(self) -> None:
        parts = "".join(f"    <string>{_xml(part)}</string>\n" for part in launch_command())
        body = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>{MAC_LABEL}</string>
  <key>ProgramArguments</key>
  <array>
{parts}  </array>
  <key>RunAtLoad</key><true/>
</dict></plist>
"""
        path = self._mac_plist()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")

    def _linux_desktop(self) -> Path:
        config = Path(os_environ_config())
        return config / "autostart" / "yierbubumori.desktop"

    def _linux_enable(self) -> None:
        command = " ".join(launch_command())
        body = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=一二布布\n"
            f"Exec={command}\n"
            "X-GNOME-Autostart-enabled=true\n"
        )
        path = self._linux_desktop()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")


def os_environ_config() -> Path:
    import os

    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))


def subprocess_quote(parts: list[str]) -> str:
    return " ".join(f'"{part}"' for part in parts)


def _xml(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
