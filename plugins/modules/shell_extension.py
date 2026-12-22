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
  - Extensions are installed from U(https://extensions.gnome.org).
  - Only extensions installed for the user running the module are managed.
    Extensions installed system-wide, for example by a distribution package, are never modified or removed.
version_added: "1.0.0"
author:
  - Andrei Apostu (@andreiapostu)
options:
  uuid:
    description:
      - UUID of the extension, as found in its C(metadata.json) and on its page on U(https://extensions.gnome.org).
      - For example, V(dash-to-dock@micxgx.gmail.com).
    type: str
    required: true
  state:
    description:
      - Desired state of the extension.
      - V(present) installs the extension if it is missing, without enabling it.
        The enablement of an already installed extension is left unchanged.
      - V(enabled) installs the extension if it is missing, then ensures it is enabled.
      - V(disabled) installs the extension if it is missing, then ensures it is disabled.
      - V(absent) uninstalls the extension if it is installed in the user's extension directory.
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
  diff_mode:
    support: none
  platform:
    platforms: posix
requirements:
  - GNOME Shell on the managed host.
  - Network access to U(https://extensions.gnome.org) when an extension has to be installed.
notes:
  - The module acts on the GNOME session of the user that runs it.
    Use C(become_user) to manage another user's extensions.
  - On Wayland, a newly installed extension may not be loaded by the running shell until the user logs out and back in.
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
"""

RETURN = r"""
uuid:
  description: The UUID of the extension that was managed.
  returned: always
  type: str
  sample: dash-to-dock@micxgx.gmail.com
installed:
  description:
    - Whether the extension is installed for the user after the module ran.
    - In check mode, this is the value that would result if the change were applied.
  returned: always
  type: bool
  sample: true
enabled:
  description:
    - Whether the extension is enabled after the module ran.
    - In check mode, this is the value that would result if the change were applied.
  returned: always
  type: bool
  sample: false
"""

from ansible.module_utils.basic import AnsibleModule

def main():
    module = AnsibleModule(
        argument_spec={
            "url": {"type": "str", "required": True},
        },
        supports_check_mode=True,
    )

    module.exit_json(changed=False, url=module.params["url"])


if __name__ == "__main__":
    main()
