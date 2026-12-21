# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-21

### Added

- `spamfilter` playbook: runs its own rspamd with Valkey, moves spam out of
  INBOX over IMAP and learns from the mail folders. The IMAP password is
  passed as a service credential, which needs `head1328.uberspace` 0.4.0.

### Changed

- The release pipeline fails if the tag differs from the version in
  `galaxy.yml`.

## [0.1.1] - 2026-12-11

### Fixed

- `webhook` restarts the service when `hooks.json` is newer than the running process. `-hotreload`
  missed new hooks, because Ansible replaces the file atomically.

## [0.1.0] - 2026-12-07

### Added

- `webhook` playbook: installs [webhook](https://github.com/adnanh/webhook)
  and writes `hooks.json` from `webhook_hooks`, with HMAC-SHA512
  signature check. The service restarts after an update.

[0.2.0]: https://codeberg.org/head1328/ansible-collection-uberspace-apps/releases/tag/0.2.0
[0.1.1]: https://codeberg.org/head1328/ansible-collection-uberspace-apps/releases/tag/0.1.1
[0.1.0]: https://codeberg.org/head1328/ansible-collection-uberspace-apps/releases/tag/0.1.0
