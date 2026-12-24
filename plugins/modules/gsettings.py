#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Andrei Apostu (andrei@aapostu.com)
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r"""
"""

EXAMPLES = r"""
"""

RETURN = r"""
"""

import os
import traceback

from ansible.module_utils.basic import AnsibleModule, missing_required_lib

GI_IMPORT_ERROR = None
try:
    import gi

    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib
except (ImportError, ValueError):
    Gio = None
    GI_IMPORT_ERROR = traceback.format_exc()


# --------------------------------------------------------------------------- #
# Errors
# --------------------------------------------------------------------------- #

class GSettingsError(Exception):
    """Raised by any component; converted to fail_json() exactly once, in main()."""

    def __init__(self, msg: str, **details):
        super().__init__(msg)
        self.msg = msg
        self.details = details


# --------------------------------------------------------------------------- #
# Environment
# --------------------------------------------------------------------------- #

def ensure_session_bus_env() -> None:
    """Point GLib at the user's session bus when the
    environment does not already (typical under become_user or SSH)."""
    if os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        return
    runtime_dir = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    bus = os.path.join(runtime_dir, "bus")
    if os.path.exists(bus):
        os.environ.setdefault("XDG_RUNTIME_DIR", runtime_dir)
        os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus}"


# --------------------------------------------------------------------------- #
# GSettings
# --------------------------------------------------------------------------- #

class GSettings:
    """Interact with GSettings, via Gio.Settings."""

    def __init__(self, schema: str):
        source = Gio.SettingsSchemaSource.get_default()
        schema_obj = source.lookup(schema, True) if source is not None else None
        if schema_obj is None:
            raise GSettingsError(f"GSettings schema {schema} is not installed.")
        if schema_obj.get_path() is None:
            raise GSettingsError(
                f"GSettings schema {schema} is relocatable and requires a path, "
                "which this module does not support."
            )

        self._check_backend()
        self._schema_id = schema
        self._schema = schema_obj
        self._settings = Gio.Settings.new(schema)

    @staticmethod
    def _check_backend() -> None:
        get_default = getattr(Gio.SettingsBackend, "get_default", None)
        if get_default is None:
            return
        backend_type = get_default().__gtype__.name
        if backend_type == "GMemorySettingsBackend":
            raise GSettingsError(
                "GSettings is using the in-memory backend, so changes would not persist. "
                "Make sure the dconf GIO module is installed and the user's D-Bus session "
                "bus is reachable (DBUS_SESSION_BUS_ADDRESS or XDG_RUNTIME_DIR)."
            )

    def _schema_key(self, key: str) -> Gio.SettingsSchemaKey:
        if not self._schema.has_key(key):
            raise GSettingsError(
                f"GSettings key {self._schema_id} {key} does not exist."
            )
        return self._schema.get_key(key)

    def read(self, key: str) -> GLib.Variant:
        """Return the current value of `key` as a GLib.Variant."""
        self._schema_key(key)
        return self._settings.get_value(key)

    def parse(self, key: str, text: str) -> GLib.Variant:
        """Convert user-supplied text into a GLib.Variant of the key's type.

        Keys of type `s` take the text literally; every other type is parsed
        as GVariant text, e.g. "[('xkb', 'es')]" or "true".
        """
        schema_key = self._schema_key(key)
        value_type = schema_key.get_value_type()

        if value_type.dup_string() == "s":
            desired = GLib.Variant.new_string(text)
        else:
            try:
                desired = GLib.Variant.parse(value_type, text, None, None)
            except GLib.Error as exc:
                raise GSettingsError(
                    f"Cannot parse {text!r} as type {value_type.dup_string()} "
                    f"for {self._schema_id} {key}: {exc.message}"
                ) from exc

        if not schema_key.range_check(desired):
            raise GSettingsError(
                f"Value {desired.print_(False)} is not allowed for "
                f"{self._schema_id} {key}"
            )
        return desired

    def write(self, key: str, value: GLib.Variant) -> None:
        """Write a GLib.Variant (typically from `parse`) to `key`."""
        self._schema_key(key)
        if not self._settings.is_writable(key):
            raise GSettingsError(
                f"GSettings key {self._schema_id} {key} is not writable"
            )
        if not self._settings.set_value(key, value):
            raise GSettingsError(
                f"Could not update GSettings key {self._schema_id} {key}"
            )
        Gio.Settings.sync()


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #


# -- entry point ------------------------------------------------------- #

def run(check_mode: bool, schema: str, key: str, value: str = None) -> dict:
    gsettings = GSettings(schema)
    current = gsettings.read(key)

    desired = gsettings.parse(key, value) if value is not None else None
    changed = desired is not None and not current.equal(desired)

    if changed and not check_mode:
        gsettings.write(key, desired)
        current = gsettings.read(key)

    result = {
        "changed": changed,
        "type": current.get_type_string(),
        "value": current.unpack(),
        "text": current.print_(False),
    }
    if desired is not None:
        result["desired_value"] = desired.unpack()
    return result

def main():
    module = AnsibleModule(
        argument_spec={
            "schema": {"type": "str", "required": True},
            "key": {"type": "str", "required": True},
            "value": {"type": "str"},
        },
        supports_check_mode=True,
    )

    if Gio is None:
        module.fail_json(
            msg=missing_required_lib("gi (PyGObject)", reason="to read and write GSettings"),
            exception=GI_IMPORT_ERROR,
        )

    try:
        ensure_session_bus_env()

        result = run(
            module.check_mode,
            module.params["schema"],
            module.params["key"],
            module.params["value"],
        )
    except GSettingsError as exc:
        module.fail_json(msg=exc.msg, **exc.details)

    module.exit_json(**result)


if __name__ == "__main__":
    main()
