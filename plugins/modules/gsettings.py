#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Andrei Apostu (andrei@aapostu.com)
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r"""
---
module: gsettings
short_description: Read and write GSettings values
description:
  - Reads the value of a GSettings key, or sets it when O(value) is given.
  - Works with keys of any type defined by the schema, such as strings, booleans, numbers, arrays,
    and tuples.
  - The new value is validated against the schema before it is written.
    The module fails if the key does not exist, is not writable, or if the value is of the wrong type
    or outside the range or choices allowed by the schema.
  - Values are compared as typed values, not as text. Two spellings of the same value,
    for example V([('xkb','es')]) and V([('xkb', 'es')]), are considered equal and do not cause a change.
  - Only schemas with a fixed path are supported. Relocatable schemas, which need a path to be specified, are not.
version_added: "1.0.0"
author:
  - Andrei Apostu (@andreiapostu)
options:
  schema:
    description:
      - ID of the GSettings schema that contains the key.
      - For example, V(org.gnome.desktop.interface).
      - The installed schemas are listed by C(gsettings list-schemas).
    type: str
    required: true
  key:
    description:
      - Name of the key within the schema.
      - For example, V(color-scheme).
      - The keys of a schema are listed by C(gsettings list-keys SCHEMA).
    type: str
    required: true
  value:
    description:
      - Desired value of the key.
      - When omitted, the module only reads the key, and never reports a change.
      - It must always be passed as a string, and its format depends on the type of the key.
      - For keys of type C(s) (string), the value is used literally, without any additional quoting.
        For example, V(prefer-dark).
      - For keys of any other type, the value must be written in GVariant text format, which is the
        format printed by C(gsettings get).
        For example, V("true"), V("42"), V("1.25"), V("['a.desktop', 'b.desktop']"), or V("[('xkb', 'es')]").
      - Quote values that YAML would otherwise turn into a non-string type, such as V("true") or V("42").
        An unquoted YAML boolean is not converted to valid GVariant text.
      - The type of the key is defined by its schema. C(gsettings range SCHEMA KEY) shows it, for example V(type a(ss)).
    type: str
extends_documentation_fragment:
  - ansible.builtin.action_common_attributes
attributes:
  check_mode:
    support: full
    details:
      - In check mode, no value is written. The module only reports whether a change would be made.
      - The value is still parsed and validated against the schema, so invalid values are reported in check mode too.
  diff_mode:
    support: none
  platform:
    platforms: posix
requirements:
  - python >= 3.8
  - PyGObject, that is the C(gi) Python module with the GLib/GIO introspection data
    (C(python3-gi) on Debian and Ubuntu, C(python3-gobject) on Fedora, C(python-gobject) on Arch Linux).
  - The dconf GSettings backend
    (C(dconf-gsettings-backend) on Debian and Ubuntu, C(dconf) on Fedora and Arch Linux),
    and a running D-Bus session bus for the target user.
  - The schema that contains the key has to be installed on the managed host.
notes:
  - The module acts on the GSettings of the user that runs it.
    Use C(become_user) to manage the settings of another user.
    That user needs a running user session, for example by being logged in.
    When E(DBUS_SESSION_BUS_ADDRESS) is not set, the module falls back to C(/run/user/UID/bus).
  - The module fails if GSettings would use its in-memory backend, because changes written to it
    would be lost when the module exits.
  - The Python interpreter used on the managed host must be able to import C(gi).
    If Ansible runs from a virtual environment, set C(ansible_python_interpreter) to the system interpreter,
    for example V(/usr/bin/python3), or create the environment with system site packages.
  - A key that was never set reads as the default value defined by its schema.
    Setting a key to its default value is therefore not reported as a change,
    and the key is not stored explicitly in the user's settings.
  - The module cannot reset a key to its default value.
  - For keys of type C(s), the RV(text) return value contains the value in GVariant text format, which includes quotes.
    Do not pass it back as O(value) for such keys, use RV(value) instead.
    For all other types, RV(text) can be passed back unchanged as O(value).
seealso:
  - module: community.general.dconf
    description: Generic module to modify dconf settings.
  - module: andreiapostu.gnome_desktop.shell_extension
    description: Manage GNOME Shell extensions.
"""

EXAMPLES = r"""
- name: Use the dark color scheme
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.desktop.interface
    key: color-scheme
    value: prefer-dark

- name: Show seconds in the clock (boolean, quoted so that YAML keeps it a string)
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.desktop.interface
    key: clock-show-seconds
    value: "true"

- name: Scale the text by 25 percent (double)
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.desktop.interface
    key: text-scaling-factor
    value: "1.25"

- name: Set the pinned applications (array of strings)
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.shell
    key: favorite-apps
    value: "['org.gnome.Nautilus.desktop', 'firefox.desktop']"

- name: Use the Spanish keyboard layout (array of pairs of strings)
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.desktop.input-sources
    key: sources
    value: "[('xkb', 'es')]"

- name: Retrieve the desktop input sources
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.desktop.input-sources
    key: sources
  register: result

- name: Print out the input sources
  ansible.builtin.debug:
    msg: "The current input sources are {{ result.value }}"

- name: Check whether the dark color scheme would be applied, without applying it
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.desktop.interface
    key: color-scheme
    value: prefer-dark
  check_mode: true
  register: result

- name: Change the settings of another user from a play running as root
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.desktop.interface
    key: color-scheme
    value: prefer-dark
  become: true
  become_user: andrei

- name: Use the system Python so that PyGObject can be imported
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.desktop.interface
    key: color-scheme
    value: prefer-dark
  vars:
    ansible_python_interpreter: /usr/bin/python3
"""

RETURN = r"""
type:
  description:
    - The GVariant type of the key, as defined by its schema.
    - For example, V(s) for a string, V(b) for a boolean, V(as) for an array of strings,
      and V(a(ss\)) for an array of pairs of strings.
  returned: always
  type: str
  sample: a(ss)
value:
  description:
    - The current value of the key, converted to native types.
    - Tuples are returned as lists, and dictionaries as mappings.
    - When the module only reads the key, this is its value.
    - After a change, this is the value read back after writing it.
    - In check mode, this is still the current value, since nothing is written.
      The value that would be applied is in RV(desired_value).
  returned: always
  type: raw
  sample:
    - ["xkb", "es"]
text:
  description:
    - The current value of the key in GVariant text format, which is the format printed by C(gsettings get).
    - It follows the same rules as RV(value) about check mode.
    - For keys of type C(s), it includes the surrounding quotes.
  returned: always
  type: str
  sample: "[('xkb', 'es')]"
desired_value:
  description:
    - The value requested through O(value), after being parsed and converted to native types.
    - It is the value the key has after the module ran, except in check mode, where it is the value
      that the key would have if the change were applied.
  returned: when O(value) is provided
  type: raw
  sample: prefer-dark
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
            "key": {"type": "str", "required": True, "no_log": False},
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
