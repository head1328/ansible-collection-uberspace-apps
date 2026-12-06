<img src="https://dashboard.uberspace.de/static/img/logos/uberspace-logo-red_grey.svg" alt="Uberspace" width="300">

# uberspace-app-playbooks

[![CI](https://ci.codeberg.org/api/badges/18532/status.svg?branch=main)](https://ci.codeberg.org/repos/18532)
[![License](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](./LICENSE)
[![Renovate](https://img.shields.io/badge/renovate-enabled-brightgreen?logo=renovatebot)](https://codeberg.org/head1328/renovate-config)

Playbooks for apps on Uberspace 8 asteroids, to be used together with the
[head1328.uberspace](https://codeberg.org/head1328/ansible-collection-uberspace) collection.

The playbooks only install and configure the app. Domains, backends and services are declared in the inventory
(`web_domains`, `service_units`), because the collection treats those lists as the complete state.

Run from the inventory directory:

```sh
ansible-playbook ../uberspace-app-playbooks/webhook.yml --check --diff
```

## webhook

Installs [webhook](https://github.com/adnanh/webhook) and writes its `hooks.json`. Each hook checks an HMAC-SHA512
signature in `X-Signature`, passes `package.name` and `package.environment` as arguments and the base64 decoded
`package` as a file in `ENV_DEPLOY_PACKAGE`.

```yaml
service_units:
  - name: webhook
    command: "%h/webhook/webhook -hooks hooks.json -port 9000 -hotreload"
    workdir: "%h/webhook"

web_domains:
  - name: webhook.example.com
    backends:
      - path: /
        destination: PORT
        port: 9000

webhook_hooks:
  - id: deploy-example
    script: "{{ inventory_dir }}/../files/deploy-example.sh"
    secret: "{{ vault_webhook_secrets['deploy-example'] }}"
    workdir: "/var/www/virtual/{{ ansible_user }}"
```

## Development

The Nix devShell provides Ansible, ansible-lint and pre-commit. Install the hooks once:

```sh
pre-commit install
```

## Contributing

Bug reports and patches are welcome at
<https://codeberg.org/head1328/uberspace-app-playbooks/issues>.

## Funding

Donation links are behind the Sponsor button on Codeberg and GitHub.
If money isn't your thing: a star on
[Codeberg](https://codeberg.org/head1328/uberspace-app-playbooks),
or a quick word to someone whose asteroid could use it, helps just as
much.

## Authors

This project is maintained by the Uberspace App Playbooks contributors.
See the [AUTHORS](./AUTHORS) file for details.

## License

This project is licensed under the GNU General Public License v3.0 or later.
See the [LICENSE](./LICENSE) file for details.
