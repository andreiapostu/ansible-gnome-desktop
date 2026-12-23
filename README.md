# Ansible Collection - andreiapostu.gnome_desktop

Ansible modules to manage the GNOME desktop.

## Included content

| Name | Type | Description |
|---|---|---|
| `andreiapostu.gnome_desktop.shell_extension` | module | Install, remove, enable, and disable GNOME Shell extensions |

Full option documentation is available with:

```sh
ansible-doc andreiapostu.gnome_desktop.shell_extension
```

## Requirements

- ansible-core 2.18 or newer
- On the managed host: GNOME Shell (with the `gnome-extensions` tool), PyGObject, and the dconf GSettings backend.

| Distribution | Packages |
|---|---|
| Arch Linux | `gnome-shell`, `python-gobject`, `dconf` |
| Fedora | `gnome-shell`, `python3-gobject`, `dconf` |
| Debian / Ubuntu | `gnome-shell`, `python3-gi`, `dconf-gsettings-backend` |

The Python interpreter Ansible uses on the managed host must be able to import `gi`.
If you run Ansible from a virtual environment or `pipx`, set `ansible_python_interpreter: /usr/bin/python3`.

## Installation

```sh
ansible-galaxy collection install andreiapostu.gnome_desktop
```

Or in a `requirements.yml`:

```yaml
collections:
  - name: andreiapostu.gnome_desktop
```

## Usage

```yaml
- name: Install and enable Dash to Dock
  andreiapostu.gnome_desktop.shell_extension:
    uuid: dash-to-dock@micxgx.gmail.com
    state: enabled
```

`state` can be `present`, `enabled` (default), `disabled`, or `absent`.

The module manages the extensions of the user that runs it. To manage another user's extensions, use `become_user`:

```yaml
- name: Enable an extension for another user
  andreiapostu.gnome_desktop.shell_extension:
    uuid: clipboard-indicator@tudmotu.com
  become: true
  become_user: andrei
```

## Good to know

- A newly installed extension is not seen by the running GNOME Shell until the session is restarted.
  The module enables it in GSettings immediately and warns that a restart may be required.
- Extensions installed system-wide, for example by a distribution package, are never modified or removed.
  Only their enablement can be managed.
- Check mode does not contact extensions.gnome.org.

## License

GPL-3.0-or-later. See [COPYING](https://github.com/andreiapostu/ansible-gnome-desktop/blob/main/COPYING).
