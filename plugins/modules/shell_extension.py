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
