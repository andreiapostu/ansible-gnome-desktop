#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Andrei Apostu (andrei@aapostu.com)
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r"""
---
module: shell_extension
short_description: Manage GNOME Shell extensions
description:
  - Installs, removes, enables, and disables GNOME Shell extensions identified by their UUID.
  - Extensions are downloaded from U(https://extensions.gnome.org), using the release that matches
    the GNOME Shell version of the managed host.
  - Installation and removal only ever touch the extension directory of the user running the module,
    by default C(~/.local/share/gnome-shell/extensions).
    Extensions installed system-wide, for example by a distribution package, are never modified or removed.
  - Enablement is managed through the C(enabled-extensions) and C(disabled-extensions) keys of the
    C(org.gnome.shell) GSettings schema. This applies to user and system-wide extensions alike.
version_added: "1.0.0"
author:
  - Andrei Apostu (@andreiapostu)
options:
  uuid:
    description:
      - UUID of the extension, as found in its C(metadata.json) and on its page on U(https://extensions.gnome.org).
      - For example, V(dash-to-dock@micxgx.gmail.com).
      - It may only contain letters, digits, and the characters C(-), C(_), C(.), and C(@).
    type: str
    required: true
  state:
    description:
      - Desired state of the extension.
      - An extension counts as installed when it exists in the user's extension directory or system-wide.
      - V(present) installs the extension if it is missing, without enabling it.
        The enablement of an already installed extension is left unchanged.
      - V(enabled) installs the extension if it is missing, then ensures it is enabled.
      - V(disabled) installs the extension if it is missing, then ensures it is disabled.
      - V(absent) uninstalls the extension if it is installed in the user's extension directory.
        A system-wide copy is left in place and a warning is issued.
        The GSettings entries of the extension are not modified.
    type: str
    choices: [present, absent, enabled, disabled]
    default: enabled
extends_documentation_fragment:
  - ansible.builtin.action_common_attributes
attributes:
  check_mode:
    support: full
    details:
      - In check mode, no extension is installed, removed, enabled, or disabled.
        The module only reports whether a change would be made.
      - In check mode, U(https://extensions.gnome.org) is not contacted, so the availability of an extension
        for the GNOME Shell version of the host is not verified.
  diff_mode:
    support: none
  platform:
    platforms: posix
requirements:
  - python >= 3.8
  - PyGObject, that is the C(gi) Python module with the GLib/GIO introspection data
    (C(python3-gi) on Debian and Ubuntu, C(python3-gobject) on Fedora, C(python-gobject) on Arch Linux).
  - GNOME Shell, including the C(gnome-extensions) command line tool and the C(org.gnome.shell) GSettings schema
    (C(gnome-shell) on Arch Linux, Fedora, Debian, and Ubuntu).
  - The dconf GSettings backend
    (C(dconf-gsettings-backend) on Debian and Ubuntu, C(dconf) on Fedora and Arch Linux),
    and a running D-Bus session bus for the target user.
  - Network access to U(https://extensions.gnome.org) when an extension has to be installed.
notes:
  - The module acts on the GNOME session of the user that runs it.
    Use C(become_user) to manage another user's extensions.
    That user needs a running user session, for example by being logged in.
    When E(DBUS_SESSION_BUS_ADDRESS) is not set, the module falls back to C(/run/user/UID/bus).
  - The Python interpreter used on the managed host must be able to import C(gi).
    If Ansible runs from a virtual environment, set C(ansible_python_interpreter) to the system interpreter,
    for example V(/usr/bin/python3), or create the environment with system site packages.
  - Whether an extension is installed is determined from the extension directories on disk,
    and whether it is enabled from GSettings. The state reported by the running GNOME Shell is not trusted,
    because the shell does not see a newly installed extension until the session is restarted.
    This keeps the module idempotent between installing an extension and restarting the session.
  - After installing an extension, the module warns that a session restart may be required.
    The extension is enabled in GSettings immediately and is loaded at the next session start.
  - The module also warns when the C(disable-user-extensions) GSettings key is true, because the shell then
    ignores every user extension, and when the running shell cannot be queried, in which case only the
    extension directories are inspected.
  - The standard proxy environment variables are honored when downloading extensions.
seealso:
  - module: community.general.dconf
    description: Generic module to modify dconf settings.
  - module: andreiapostu.gnome_desktop.gsettings
    description: Read and write any GSettings key, such as the keys of the C(org.gnome.shell) schema.
"""

EXAMPLES = r"""
- name: Install Dash to Dock and enable it
  andreiapostu.gnome_desktop.shell_extension:
    uuid: dash-to-dock@micxgx.gmail.com

- name: Install Dash to Dock without enabling it
  andreiapostu.gnome_desktop.shell_extension:
    uuid: dash-to-dock@micxgx.gmail.com
    state: present

- name: Make sure Dash to Dock is installed but disabled
  andreiapostu.gnome_desktop.shell_extension:
    uuid: dash-to-dock@micxgx.gmail.com
    state: disabled

- name: Remove Dash to Dock
  andreiapostu.gnome_desktop.shell_extension:
    uuid: dash-to-dock@micxgx.gmail.com
    state: absent

- name: Manage the extensions of another user from a play running as root
  andreiapostu.gnome_desktop.shell_extension:
    uuid: clipboard-indicator@tudmotu.com
  become: true
  become_user: andrei

- name: Use the system Python so that PyGObject can be imported
  andreiapostu.gnome_desktop.shell_extension:
    uuid: clipboard-indicator@tudmotu.com
  vars:
    ansible_python_interpreter: /usr/bin/python3
"""

RETURN = r"""
uuid:
  description: The UUID of the extension that was managed.
  returned: always
  type: str
  sample: dash-to-dock@micxgx.gmail.com
installed:
  description:
    - Whether the extension is installed after the module ran, either in the user's extension directory
      or system-wide.
    - It is still V(true) after O(state=absent) when a system-wide copy remains.
    - In check mode, this is the value that would result if the change were applied.
  returned: always
  type: bool
  sample: true
enabled:
  description:
    - Whether the extension is enabled in the GSettings of the user after the module ran.
    - This reflects the configuration, not whether the running GNOME Shell has already loaded the extension.
    - In check mode, this is the value that would result if the change were applied.
  returned: always
  type: bool
  sample: false
"""

import json
import os
import pwd
import re
import shutil
import tempfile
import traceback
import zipfile
from dataclasses import dataclass, replace
from enum import Enum
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote

from ansible.module_utils.basic import AnsibleModule, missing_required_lib
from ansible.module_utils.common.text.converters import to_text
from ansible.module_utils.urls import fetch_url

GI_IMPORT_ERROR = None
try:
    import gi

    gi.require_version("Gio", "2.0")
    from gi.repository import Gio
except (ImportError, ValueError):
    Gio = None
    GI_IMPORT_ERROR = traceback.format_exc()


EGO_BASE_URL = "https://extensions.gnome.org"
HTTP_TIMEOUT = 30

SHELL_SCHEMA = "org.gnome.shell"
ENABLED_KEY = "enabled-extensions"
DISABLED_KEY = "disabled-extensions"
DISABLE_USER_KEY = "disable-user-extensions"

SESSION_RESTART_WARNING = (
    "Extension {uuid} was installed, but the running GNOME Shell will not load it "
    "until the session is restarted (log out and back in)."
)


# --------------------------------------------------------------------------- #
# Errors
# --------------------------------------------------------------------------- #

class ShellExtensionError(Exception):
    """Raised by any component; converted to fail_json() exactly once, in main()."""

    def __init__(self, msg: str, **details):
        super().__init__(msg)
        self.msg = msg
        self.details = details


# --------------------------------------------------------------------------- #
# Environment
# --------------------------------------------------------------------------- #

def ensure_session_bus_env() -> None:
    """Point GLib and gnome-extensions at the user's session bus when the
    environment does not already (typical under become_user or SSH)."""
    if os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        return
    runtime_dir = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    bus = os.path.join(runtime_dir, "bus")
    if os.path.exists(bus):
        os.environ.setdefault("XDG_RUNTIME_DIR", runtime_dir)
        os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus}"


class ExtensionDirectories:
    """Resolves where GNOME Shell looks for extensions, following the XDG spec."""

    def __init__(self, environ=None):
        environ = os.environ if environ is None else environ
        home = pwd.getpwuid(os.getuid()).pw_dir
        data_home = environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
        data_dirs = environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
        self.user_dir = os.path.join(data_home, "gnome-shell", "extensions")
        self.system_dirs = [
            os.path.join(d, "gnome-shell", "extensions") for d in data_dirs.split(":") if d
        ]

    @staticmethod
    def is_extension_dir(path: str) -> bool:
        return os.path.isfile(os.path.join(path, "metadata.json"))

    def user_path(self, uuid: str) -> str:
        return os.path.join(self.user_dir, uuid)

    def system_path(self, uuid: str) -> Optional[str]:
        for base in self.system_dirs:
            candidate = os.path.join(base, uuid)
            if self.is_extension_dir(candidate):
                return candidate
        return None

    def is_user_path(self, path: str) -> bool:
        """True only if `path` is strictly inside the user extension directory."""
        root = os.path.realpath(self.user_dir)
        target = os.path.realpath(path)
        return target.startswith(root + os.sep)


# --------------------------------------------------------------------------- #
# gnome-extensions CLI
# --------------------------------------------------------------------------- #

class GnomeExtensionsCli:
    """Thin wrapper over the gnome-extensions command line tool."""

    def __init__(self, module: AnsibleModule):
        self._module = module
        self._bin = module.get_bin_path("gnome-extensions", required=True)

    def _run(self, *args: str, check: bool = True) -> Tuple[int, str, str]:
        cmd = [self._bin, *args]
        rc, out, err = self._module.run_command(cmd, environ_update={"LC_ALL": "C"})
        if check and rc != 0:
            raise ShellExtensionError(
                f"'gnome-extensions {args[0]}' failed: {err.strip() or out.strip()}",
                cmd=cmd, rc=rc, stdout=out, stderr=err,
            )
        return rc, out, err

    def version(self) -> str:
        _rc, out, _err = self._run("version")
        version = out.strip()
        if not version:
            raise ShellExtensionError("'gnome-extensions version' returned no output")
        return version

    def show(self, uuid: str) -> Optional[Dict[str, str]]:
        """Return the key/value details the shell reports, or None if the
        shell does not know the extension. Raises if the shell is unreachable."""
        rc, out, err = self._run("show", uuid, check=False)
        if rc == 0:
            return self._parse_show(out)
        if "doesn't exist" in err:
            return None
        raise ShellExtensionError(
            f"Could not query GNOME Shell about {uuid}: {err.strip()}",
            rc=rc, stdout=out, stderr=err,
        )

    @staticmethod
    def _parse_show(stdout: str) -> Dict[str, str]:
        details: Dict[str, str] = {}
        for line in stdout.splitlines()[1:]:  # first line is the UUID itself
            if ":" in line:
                key, value = line.strip().split(":", 1)
                details[key.strip()] = value.strip()
        return details

    def install(self, bundle_path: str) -> None:
        self._run("install", "--force", bundle_path)

    def try_uninstall(self, uuid: str) -> bool:
        """Ask the running shell to uninstall. Best effort: the caller verifies
        the on-disk result."""
        rc, _out, _err = self._run("uninstall", uuid, check=False)
        return rc == 0


# --------------------------------------------------------------------------- #
# GSettings
# --------------------------------------------------------------------------- #

class ExtensionSettings:
    """Enablement state in org.gnome.shell, via Gio.Settings."""

    def __init__(self):
        source = Gio.SettingsSchemaSource.get_default()
        if source is None or source.lookup(SHELL_SCHEMA, True) is None:
            raise ShellExtensionError(
                f"GSettings schema {SHELL_SCHEMA} is not installed. Is GNOME Shell installed?"
            )
        self._check_backend()
        self._settings = Gio.Settings.new(SHELL_SCHEMA)

    @staticmethod
    def _check_backend() -> None:
        get_default = getattr(Gio.SettingsBackend, "get_default", None)
        if get_default is None:
            return
        backend_type = get_default().__gtype__.name
        if backend_type == "GMemorySettingsBackend":
            raise ShellExtensionError(
                "GSettings is using the in-memory backend, so changes would not persist. "
                "Make sure the dconf GIO module is installed and the user's D-Bus session "
                "bus is reachable (DBUS_SESSION_BUS_ADDRESS or XDG_RUNTIME_DIR)."
            )

    @property
    def user_extensions_disabled(self) -> bool:
        return self._settings.get_boolean(DISABLE_USER_KEY)

    def _lists(self) -> Tuple[List[str], List[str]]:
        return (
            list(self._settings.get_strv(ENABLED_KEY)),
            list(self._settings.get_strv(DISABLED_KEY)),
        )

    def is_enabled(self, uuid: str) -> bool:
        enabled, disabled = self._lists()
        return uuid in enabled and uuid not in disabled

    def enable(self, uuid: str) -> None:
        enabled, disabled = self._lists()
        if uuid in disabled:
            self._write(DISABLED_KEY, [item for item in disabled if item != uuid])
        if uuid not in enabled:
            self._write(ENABLED_KEY, enabled + [uuid])
        Gio.Settings.sync()

    def disable(self, uuid: str) -> None:
        enabled, _disabled = self._lists()
        if uuid in enabled:
            self._write(ENABLED_KEY, [item for item in enabled if item != uuid])
        Gio.Settings.sync()

    def _write(self, key: str, value: List[str]) -> None:
        if not self._settings.is_writable(key):
            raise ShellExtensionError(
                f"GSettings key {SHELL_SCHEMA} {key} is not writable (locked down by policy?)"
            )
        if not self._settings.set_strv(key, value):
            raise ShellExtensionError(f"Could not update GSettings key {SHELL_SCHEMA} {key}")


# --------------------------------------------------------------------------- #
# extensions.gnome.org
# --------------------------------------------------------------------------- #

class ExtensionsWebsite:
    """Client for the small public API of extensions.gnome.org."""

    def __init__(self, module: AnsibleModule, base_url: str = EGO_BASE_URL, timeout: int = HTTP_TIMEOUT):
        self._module = module
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    def _get(self, url: str, what: str) -> bytes:
        response, info = fetch_url(self._module, url, timeout=self._timeout)
        status = info.get("status", -1)
        if response is None or status != 200:
            raise ShellExtensionError(
                f"Failed to fetch {what} from {url}: {info.get('msg', 'unknown error')}",
                url=url, status=status,
            )
        return response.read()

    def info(self, uuid: str) -> dict:
        url = f"{self._base_url}/extension-info/?uuid={quote(uuid, safe='')}"
        try:
            body = self._get(url, "extension info")
        except ShellExtensionError as exc:
            if exc.details.get("status") == 404:
                raise ShellExtensionError(
                    f"Extension {uuid} is not available on extensions.gnome.org", url=url
                )
            raise
        try:
            data = json.loads(to_text(body))
        except ValueError as exc:
            raise ShellExtensionError(f"Invalid JSON from {url}: {exc}", url=url)
        if not isinstance(data, dict) or data.get("uuid") != uuid:
            raise ShellExtensionError(
                f"extensions.gnome.org returned info for a different extension than {uuid}",
                url=url, returned_uuid=data.get("uuid") if isinstance(data, dict) else None,
            )
        return data

    @staticmethod
    def select_version_tag(info: dict, shell_version: str) -> int:
        """Pick the release matching the shell: try '49.6', then '49' (or
        '3.38.4', '3.38', '3'). Returns (version_tag, extension_version)."""
        version_map = info.get("shell_version_map") or {}
        for candidate in ExtensionsWebsite._version_candidates(shell_version):
            entry = version_map.get(candidate)
            if isinstance(entry, dict) and "pk" in entry:
                return int(entry["pk"])
        available = sorted(version_map, key=ExtensionsWebsite._version_sort_key)
        raise ShellExtensionError(
            f"Extension {info.get('uuid')} has no release for GNOME Shell {shell_version}",
            shell_version=shell_version, supported_shell_versions=available,
        )

    @staticmethod
    def _version_candidates(shell_version: str) -> List[str]:
        parts = shell_version.strip().split(".")
        return [".".join(parts[:i]) for i in range(len(parts), 0, -1)]

    @staticmethod
    def _version_sort_key(version: str):
        try:
            return tuple(int(p) for p in version.split("."))
        except ValueError:
            return (float("inf"),)

    def download(self, uuid: str, version_tag: int, dest_dir: str) -> str:
        url = (
            f"{self._base_url}/download-extension/{quote(uuid, safe='')}.shell-extension.zip"
            f"?version_tag={version_tag}"
        )
        body = self._get(url, "extension bundle")
        fd, path = tempfile.mkstemp(prefix="ansible-", suffix=".shell-extension.zip", dir=dest_dir)
        with os.fdopen(fd, "wb") as handle:
            handle.write(body)
        self._validate_bundle(path, uuid)
        return path

    @staticmethod
    def _validate_bundle(path: str, uuid: str) -> None:
        if not zipfile.is_zipfile(path):
            raise ShellExtensionError(f"Downloaded bundle for {uuid} is not a valid zip file")
        with zipfile.ZipFile(path) as bundle:
            try:
                raw = bundle.read("metadata.json")
            except KeyError:
                raise ShellExtensionError(f"Downloaded bundle for {uuid} has no metadata.json")
        try:
            metadata = json.loads(to_text(raw))
        except ValueError as exc:
            raise ShellExtensionError(f"Downloaded bundle for {uuid} has invalid metadata.json: {exc}")
        if metadata.get("uuid") != uuid:
            raise ShellExtensionError(
                f"Downloaded bundle declares UUID {metadata.get('uuid')!r}, expected {uuid!r}"
            )


# --------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------- #

class Action(Enum):
    INSTALL = "install"
    UNINSTALL = "uninstall"
    ENABLE = "enable"
    DISABLE = "disable"


@dataclass
class ExtensionState:
    user_path: Optional[str]
    system_path: Optional[str]
    enabled: bool

    @property
    def user_installed(self) -> bool:
        return self.user_path is not None

    @property
    def installed(self) -> bool:
        return self.user_path is not None or self.system_path is not None


class ShellExtensionManager:
    """Observe -> plan -> apply. Only apply() mutates anything."""

    def __init__(self, module, cli, settings, website, directories):
        self._module = module
        self._cli = cli
        self._settings = settings
        self._website = website
        self._dirs = directories

    # -- observe ----------------------------------------------------------- #

    def current_state(self, uuid: str) -> ExtensionState:
        user_path = self._dirs.user_path(uuid)
        if not self._dirs.is_extension_dir(user_path):
            user_path = None

        system_path = self._dirs.system_path(uuid)

        details = self._shell_view(uuid)
        if details and system_path is None:
            shell_path = details.get("Path")
            if (
                shell_path
                and not self._dirs.is_user_path(shell_path)
                and self._dirs.is_extension_dir(shell_path)
            ):
                system_path = shell_path

        return ExtensionState(
            user_path=user_path,
            system_path=system_path,
            enabled=self._settings.is_enabled(uuid),
        )

    def _shell_view(self, uuid: str) -> Optional[Dict[str, str]]:
        try:
            return self._cli.show(uuid)
        except ShellExtensionError as exc:
            self._module.warn(f"{exc.msg}. Falling back to filesystem detection.")
            return None

    # -- plan -------------------------------------------------------------- #

    def plan(self, uuid: str, current: ExtensionState, state: str) -> Tuple[List[Action], ExtensionState]:
        actions: List[Action] = []
        desired = replace(current)

        if state == "absent":
            if current.user_installed:
                actions.append(Action.UNINSTALL)
                desired.user_path = None
            elif current.system_path:
                self._module.warn(
                    f"Extension {uuid} is installed system-wide at {current.system_path} "
                    "and is left untouched."
                )
            return actions, desired

        if not current.installed:
            actions.append(Action.INSTALL)
            desired.user_path = self._dirs.user_path(uuid)

        if state == "enabled":
            if not current.enabled:
                actions.append(Action.ENABLE)
                desired.enabled = True
            if self._settings.user_extensions_disabled:
                self._module.warn(
                    f"{SHELL_SCHEMA} {DISABLE_USER_KEY} is true: GNOME Shell ignores all "
                    f"user extensions, so {uuid} will not actually run."
                )
        elif state == "disabled" and current.enabled:
            actions.append(Action.DISABLE)
            desired.enabled = False

        return actions, desired

    # -- apply ------------------------------------------------------------- #

    def apply(self, uuid: str, actions: List[Action]) -> None:
        handlers = {
            Action.INSTALL: self._install,
            Action.UNINSTALL: self._uninstall,
            Action.ENABLE: self._settings.enable,
            Action.DISABLE: self._settings.disable,
        }
        for action in actions:
            handlers[action](uuid)

    def _install(self, uuid: str) -> None:
        shell_version = self._cli.version()
        info = self._website.info(uuid)
        version_tag = self._website.select_version_tag(info, shell_version)

        bundle = self._website.download(uuid, version_tag, self._module.tmpdir)
        self._module.add_cleanup_file(bundle)
        self._cli.install(bundle)

        if not self._dirs.is_extension_dir(self._dirs.user_path(uuid)):
            raise ShellExtensionError(
                f"'gnome-extensions install' succeeded but {self._dirs.user_path(uuid)} "
                "does not contain a valid extension"
            )
        self._module.warn(SESSION_RESTART_WARNING.format(uuid=uuid))

    def _uninstall(self, uuid: str) -> None:
        path = self._dirs.user_path(uuid)
        if not self._dirs.is_user_path(path):
            raise ShellExtensionError(f"Refusing to remove {path}: outside {self._dirs.user_dir}")

        self._cli.try_uninstall(uuid)
        if os.path.islink(path):
            os.unlink(path)
        elif os.path.isdir(path):
            shutil.rmtree(path)

        if os.path.lexists(path):
            raise ShellExtensionError(f"Could not remove {path}")

    # -- entry point ------------------------------------------------------- #

    def run(self) -> dict:
        uuid = self._module.params["uuid"]
        state = self._module.params["state"]

        current = self.current_state(uuid)
        actions, desired = self.plan(uuid, current, state)

        if actions and not self._module.check_mode:
            self.apply(uuid, actions)

        return {
            "changed": bool(actions),
            "uuid": uuid,
            "installed": desired.installed,
            "enabled": desired.enabled,
        }


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #

UUID_PATTERN = re.compile(r"^[-a-zA-Z0-9@._]+$")


def validate_uuid(uuid: str) -> None:
    if not UUID_PATTERN.match(uuid) or uuid in (".", ".."):
        raise ShellExtensionError(
            f"Invalid extension UUID {uuid!r}: only letters, digits, '-', '_', '.' and '@' are allowed"
        )


def main():
    module = AnsibleModule(
        argument_spec={
            "uuid": {"type": "str", "required": True},
            "state": {
                "type": "str",
                "choices": ["present", "absent", "enabled", "disabled"],
                "default": "enabled",
            },
        },
        supports_check_mode=True,
    )

    if Gio is None:
        module.fail_json(
            msg=missing_required_lib("gi (PyGObject)", reason="to read and write GSettings"),
            exception=GI_IMPORT_ERROR,
        )

    try:
        validate_uuid(module.params["uuid"])
        ensure_session_bus_env()

        manager = ShellExtensionManager(
            module=module,
            cli=GnomeExtensionsCli(module),
            settings=ExtensionSettings(),
            website=ExtensionsWebsite(module),
            directories=ExtensionDirectories(),
        )
        result = manager.run()
    except ShellExtensionError as exc:
        module.fail_json(msg=exc.msg, **exc.details)

    module.exit_json(**result)


if __name__ == "__main__":
    main()
