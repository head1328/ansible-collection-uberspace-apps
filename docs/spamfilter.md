# spamfilter

Uberspace 8 delivers mail without a spam score, and Sieve cannot call external programs. This app filters after
delivery instead:

- `spamfilter` waits for new mail in INBOX with IMAP IDLE, scores it with rspamd and moves mail at or above
  `spamfilter_threshold` into `spamfilter_folder`, tagged with the keywords `Junk` and `$SpamfilterMoved`. The
  sender IP, HELO and envelope are taken from the `Received` header of the Uberspace MX, so SPF and RBLs work.
  Mail that arrived before the first start is not scored.
- `spamfilter-learn` runs on a timer. It learns mail in the spam folder as spam, mail in `spamfilter_ham_folders`
  older than `spamfilter_ham_min_age_days` as ham, and mail taken out of the spam folder again as ham. Learned mail
  gets the keyword `$LearnedSpam` or `$LearnedHam`. Bayes takes part after 200 spam and 200 ham mails.
- With `spamfilter_autolearn`, rspamd also learns each scored mail at or above `spamfilter_autolearn_spam` (12) as
  spam and at or below `spamfilter_autolearn_ham` (-1) as ham, so Bayes gets enough mail without ham folders.
- `spamfilter-rspamd` uses the rules shipped in `/etc/rspamd`, but not the host's own `local.d` and `override.d`.
  It listens on Unix sockets only.
- `spamfilter-valkey` stores the Bayes data on a Unix socket, with append-only persistence.

The mailbox password is a credential of `head1328.uberspace.service`, encrypted on the host for the account.

```sh
ansible-playbook head1328.uberspace_apps.spamfilter --check --diff
```

```yaml
service_units:
  - name: spamfilter-valkey
    command: valkey-server %h/spamfilter/valkey/valkey.conf
  - name: spamfilter-rspamd
    command: "%h/spamfilter/rspamd.sh"
  - name: spamfilter
    command: python3 %h/spamfilter/spamfilter.py watch
    credentials:
      imap-password: "{{ vault_mail_passwords['info@example.com'] }}"
  - name: spamfilter-learn
    command: python3 %h/spamfilter/spamfilter.py learn
    schedule: hourly
    credentials:
      imap-password: "{{ vault_mail_passwords['info@example.com'] }}"

spamfilter_imap_user: info@example.com
```

Logs: `journalctl --user -u spamfilter -u spamfilter-learn -u spamfilter-rspamd`.
