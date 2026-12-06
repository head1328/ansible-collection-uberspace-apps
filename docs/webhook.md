# webhook

Installs [webhook](https://github.com/adnanh/webhook) and writes its `hooks.json`. Each hook checks an HMAC-SHA512
signature in `X-Signature`, passes `package.name` and `package.environment` as arguments and the base64 decoded
`package` as a file in `ENV_DEPLOY_PACKAGE`.

```sh
ansible-playbook head1328.uberspace_apps.webhook --check --diff
```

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
