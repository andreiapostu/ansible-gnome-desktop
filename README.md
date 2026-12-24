# Ansible Collection - andreiapostu.gnome_desktop

Ansible modules to manage the GNOME desktop.

## Included content

| Name | Type | Description |
|---|---|---|
| `andreiapostu.gnome_desktop.gsettings` | module | Read and write GSettings values |
| `andreiapostu.gnome_desktop.shell_extension` | module | Install, remove, enable, and disable GNOME Shell extensions |

Full option documentation is available with:

```sh
ansible-doc andreiapostu.gnome_desktop.gsettings
ansible-doc andreiapostu.gnome_desktop.shell_extension
```

## Requirements

- ansible-core 2.18 or newer
- On the managed host, for all modules: Python 3.8 or newer, PyGObject, the dconf GSettings backend,
  and a running D-Bus session bus for the target user.
- On the managed host, for `shell_extension`: GNOME Shell, including the `gnome-extensions` tool.
- On the managed host, for `gsettings`: the schema that contains the key you want to manage.

| Distribution | Packages |
|---|---|
| Arch Linux | `gnome-shell`, `python-gobject`, `dconf` |
| Fedora | `gnome-shell`, `python3-gobject`, `dconf` |
| Debian / Ubuntu | `gnome-shell`, `python3-gi`, `dconf-gsettings-backend` |

`gnome-shell` is only needed by `shell_extension`, although most GNOME desktops already have it installed.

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

### gsettings

Set a key by giving its schema, its name, and the desired value:

```yaml
- name: Use the dark color scheme
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.desktop.interface
    key: color-scheme
    value: prefer-dark
```

Omit `value` to read a key without changing it:

```yaml
- name: Retrieve the desktop input sources
  andreiapostu.gnome_desktop.gsettings:
    schema: org.gnome.desktop.input-sources
    key: sources
  register: result

- name: Print out the input sources
  ansible.builtin.debug:
    msg: "The current input sources are {{ result.value }}"
```

The module returns the `type` of the key, its current `value` as native types, and its `text` in GVariant text format.
When `value` is given, it also returns `desired_value`.

The format of `value` depends on the type of the key, which is defined by its schema:

- For keys of type `s` (string), the value is used literally: `prefer-dark`.
- For all other types, the value is written in GVariant text format, as printed by `gsettings get`.
  Always quote it in YAML, for example `"true"`, `"42"`, or `"[('xkb', 'es')]"`.

You can find the type of a key with `gsettings range SCHEMA KEY`.

The module validates the value against the schema before writing it, and compares typed values rather than text.
Two spellings of the same value are therefore not reported as a change.

### shell_extension

```yaml
- name: Install and enable Dash to Dock
  andreiapostu.gnome_desktop.shell_extension:
    uuid: dash-to-dock@micxgx.gmail.com
    state: enabled
```

`state` can be `present`, `enabled` (default), `disabled`, or `absent`.

### Managing another user

Both modules act on the session of the user that runs them. To manage another user, use `become_user`:

```yaml
- name: Enable an extension for another user
  andreiapostu.gnome_desktop.shell_extension:
    uuid: clipboard-indicator@tudmotu.com
  become: true
  become_user: andrei
```

That user needs a running user session, for example by being logged in.

## Good to know

- Both modules support check mode.
- Check mode in `gsettings` validates the value against the schema, but does not write anything.
  In check mode, the returned `value` and `text` are the current ones, and `desired_value` holds the proposed value.
- `gsettings` cannot reset a key to its default value.
  A key that was never set reads as its default, so setting it to that value is not reported as a change.
- `gsettings` only supports schemas with a fixed path. Relocatable schemas are not supported.
- `gsettings` fails when GSettings would use its in-memory backend, because changes would be lost.
- Ansible may convert a templated GVariant text such as `"{{ result.text }}"` into a list before the module receives it.
  To pass the returned `text` back, prefix it with its type: `"@{{ result.type }} {{ result.text }}"`.
  This does not work for keys of type `s`, which take their value literally. Use `value` for those.
- A newly installed Shell extension is not seen by the running GNOME Shell until the session is restarted.
  `shell_extension` enables it in GSettings immediately and warns that a restart may be required.
- Shell extensions installed system-wide, for example by a distribution package, are never modified or removed.
  Only their enablement can be managed.
- Check mode in `shell_extension` does not contact extensions.gnome.org.

## License

GPL-3.0-or-later. See [COPYING](https://github.com/andreiapostu/ansible-gnome-desktop/blob/main/COPYING).
