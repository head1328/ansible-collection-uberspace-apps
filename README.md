<img src="https://dashboard.uberspace.de/static/img/logos/uberspace-logo-red_grey.svg" alt="Uberspace" width="300">

# head1328.uberspace_apps

[![CI](https://ci.codeberg.org/api/badges/18532/status.svg?branch=main)](https://ci.codeberg.org/repos/18532)
[![License](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](./LICENSE)
[![Renovate](https://img.shields.io/badge/renovate-enabled-brightgreen?logo=renovatebot)](https://codeberg.org/head1328/renovate-config)

Ansible collection with playbooks for apps on Uberspace 8 asteroids, to be used together with the
[head1328.uberspace](https://codeberg.org/head1328/ansible-collection-uberspace) collection.

The playbooks only install and configure the app. Domains, backends and services are declared in the inventory
(`web_domains`, `service_units`), because `head1328.uberspace` treats those lists as the complete state.

## Usage

`requirements.yml`:

```yaml
collections:
  - name: head1328.uberspace
  - name: https://codeberg.org/head1328/ansible-collection-uberspace-apps.git
    type: git
    version: main
```

```sh
ansible-galaxy collection install -r requirements.yml
```

```sh
ansible-playbook head1328.uberspace_apps.webhook --check --diff
```

## Apps

- [webhook](./docs/webhook.md)

## Development

The Nix devShell provides Ansible, ansible-lint and pre-commit. Install the hooks once:

```sh
pre-commit install
```

## Contributing

Bug reports and patches are welcome at
<https://codeberg.org/head1328/ansible-collection-uberspace-apps/issues>.

## Funding

Donation links are behind the Sponsor button on Codeberg and GitHub.
If money isn't your thing: a star on
[Codeberg](https://codeberg.org/head1328/ansible-collection-uberspace-apps),
or a quick word to someone whose asteroid could use it, helps just as
much.

## Authors

This project is maintained by the Ansible Uberspace Apps Collection contributors.
See the [AUTHORS](./AUTHORS) file for details.

## License

This project is licensed under the GNU General Public License v3.0 or later.
See the [LICENSE](./LICENSE) file for details.
