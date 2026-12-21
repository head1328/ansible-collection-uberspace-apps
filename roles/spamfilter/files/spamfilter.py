#!/usr/bin/env python3
"""Moves spam out of INBOX and trains rspamd from the mail folders.

watch: waits for new mail in INBOX with IDLE, scores it and moves spam.
learn: learns the spam folder as spam and the ham folders as ham.
"""

import argparse
import datetime
import email.parser
import email.policy
import http.client
import imaplib
import json
import logging
import os
import pathlib
import re
import socket
import ssl
import sys
import time

MOVED = "$SpamfilterMoved"
LEARNED_SPAM = "$LearnedSpam"
LEARNED_HAM = "$LearnedHam"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
RECEIVED = re.compile(r"from\s+(\S+)\s+\((\S+)\s+\[(?:IPv6:)?([0-9A-Fa-f:.]+)\]\)\s+by\s+(\S+)")

log = logging.getLogger("spamfilter")


class RspamdError(Exception):
    pass


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, socket_path, timeout=120):
        super().__init__("localhost", timeout=timeout)
        self.socket_path = socket_path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.socket_path)


def rspamd(socket_path, endpoint, message, headers):
    conn = UnixHTTPConnection(socket_path)
    try:
        conn.request("POST", endpoint, body=message, headers=headers)
        response = conn.getresponse()
        body = response.read()
    except OSError as e:
        raise RspamdError(f"rspamd {endpoint}: {e}") from e
    finally:
        conn.close()
    try:
        return response.status, json.loads(body or b"{}")
    except ValueError:
        return response.status, {}


def envelope(cfg, message):
    """Rebuilds the SMTP envelope, so that rspamd can check SPF and RBLs."""
    header = email.parser.BytesHeaderParser(policy=email.policy.compat32).parsebytes(message)
    headers = {}
    for received in header.get_all("Received", []):
        match = RECEIVED.search(" ".join(str(received).split()))
        if match and re.fullmatch(cfg["mx_pattern"], match.group(4)):
            headers["Helo"] = match.group(1)
            if match.group(2) != "unknown":
                headers["Hostname"] = match.group(2)
            headers["IP"] = match.group(3)
            break
    return_path = str(header.get("Return-Path", "")).strip().strip("<>")
    if return_path:
        headers["From"] = return_path
    delivered_to = str(header.get("Delivered-To", "")).strip()
    if delivered_to:
        headers["Rcpt"] = delivered_to
    return headers


def quote(mailbox):
    return '"' + mailbox.replace("\\", "\\\\").replace('"', '\\"') + '"'


def connect(cfg):
    credentials = pathlib.Path(os.environ["CREDENTIALS_DIRECTORY"])
    password = (credentials / "imap-password").read_text().rstrip("\n")
    imap = imaplib.IMAP4_SSL(cfg["host"], ssl_context=ssl.create_default_context(), timeout=120)
    imap.login(cfg["user"], password)
    return imap


def check(result, what):
    typ, data = result
    if typ != "OK":
        raise imaplib.IMAP4.error(f"{what}: {data}")
    return data


def fetch(imap, uid):
    data = check(imap.uid("FETCH", uid, "(BODY.PEEK[])"), f"FETCH {uid}")
    for part in data:
        if isinstance(part, tuple):
            return part[1]
    return None


def search(imap, criteria):
    data = check(imap.uid("SEARCH", None, criteria), f"SEARCH {criteria}")
    return [int(uid) for uid in data[0].split()]


def flags(imap, uid, add=(), remove=()):
    if add:
        check(imap.uid("STORE", str(uid), "+FLAGS", "(" + " ".join(add) + ")"), f"STORE {uid}")
    if remove:
        check(imap.uid("STORE", str(uid), "-FLAGS", "(" + " ".join(remove) + ")"), f"STORE {uid}")


def load_state(path):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    tmp = pathlib.Path(path).with_suffix(".tmp")
    tmp.write_text(json.dumps(state))
    tmp.replace(path)


def scan(imap, cfg, state):
    for uid in sorted(u for u in search(imap, f"UID {state['last_uid'] + 1}:*") if u > state["last_uid"]):
        message = fetch(imap, str(uid))
        if message is not None:
            status, result = rspamd(cfg["rspamd_normal"], "/checkv2", message, envelope(cfg, message))
            if status != 200:
                raise RspamdError(f"rspamd /checkv2: HTTP {status} {result}")
            score = float(result.get("score", 0))
            if score >= cfg["threshold"]:
                flags(imap, uid, add=[MOVED, "Junk"])
                check(imap.uid("MOVE", str(uid), quote(cfg["spam_folder"])), f"MOVE {uid}")
                log.info("uid %s score %.2f: moved", uid, score)
            else:
                log.info("uid %s score %.2f: kept", uid, score)
        state["last_uid"] = uid
        save_state(cfg["state"], state)


def watch(cfg):
    while True:
        imap = None
        try:
            imap = connect(cfg)
            data = check(imap.status("INBOX", "(UIDNEXT UIDVALIDITY)"), "STATUS INBOX")
            status = dict(re.findall(r"(UIDNEXT|UIDVALIDITY) (\d+)", data[0].decode()))
            check(imap.select("INBOX"), "SELECT INBOX")
            state = load_state(cfg["state"])
            # Mail that arrived before the first start is left alone.
            if state.get("uidvalidity") != status["UIDVALIDITY"]:
                state = {"uidvalidity": status["UIDVALIDITY"], "last_uid": int(status["UIDNEXT"]) - 1}
                save_state(cfg["state"], state)
            while True:
                scan(imap, cfg, state)
                with imap.idle(duration=cfg["idle_seconds"]) as idler:
                    for typ, _ in idler:
                        if typ == "EXISTS":
                            break
        except (OSError, imaplib.IMAP4.error, RspamdError) as e:
            log.warning("%s, retrying in 60 s", e)
            if imap is not None:
                try:
                    imap.logout()
                except (OSError, imaplib.IMAP4.error):
                    pass
            time.sleep(60)


def learn_folder(imap, cfg, folder, criteria, endpoint, add, remove, limit=None):
    typ, data = imap.select(quote(folder))
    if typ != "OK":
        log.warning("cannot select %s: %s", folder, data)
        return
    uids = search(imap, criteria)
    if limit is not None:
        uids = uids[:limit]
    learned = 0
    for uid in uids:
        message = fetch(imap, str(uid))
        if message is None:
            continue
        status, result = rspamd(cfg["rspamd_controller"], endpoint, message, envelope(cfg, message))
        # Rejected messages (e.g. too short) are marked anyway, so they are not retried on every run.
        # 208: already learned in the same class.
        if status in (200, 208):
            learned += 1
        else:
            log.info("%s uid %s: HTTP %s %s", folder, uid, status, result.get("error", ""))
        flags(imap, uid, add=add, remove=remove)
    log.info("%s: %s of %s learned via %s", folder, learned, len(uids), endpoint)


def imap_date(day):
    return f"{day.day}-{MONTHS[day.month - 1]}-{day.year}"


def learn(cfg):
    imap = connect(cfg)
    try:
        learn_folder(imap, cfg, cfg["spam_folder"], f"UNKEYWORD {LEARNED_SPAM}", "/learnspam",
                     add=[LEARNED_SPAM], remove=[LEARNED_HAM])
        before = imap_date(datetime.date.today() - datetime.timedelta(days=cfg["ham_min_age_days"]))
        for folder in cfg["ham_folders"]:
            # A spam keyword in a ham folder means the user took the mail out of the spam folder.
            learn_folder(imap, cfg, folder, f"OR KEYWORD {MOVED} KEYWORD {LEARNED_SPAM}", "/learnham",
                         add=[LEARNED_HAM], remove=[MOVED, LEARNED_SPAM, "Junk"])
            learn_folder(imap, cfg, folder, f"BEFORE {before} UNKEYWORD {LEARNED_HAM}", "/learnham",
                         add=[LEARNED_HAM], remove=[], limit=cfg["ham_batch"])
    finally:
        imap.logout()


def main():
    parser = argparse.ArgumentParser(description="Moves spam out of INBOX and trains rspamd.")
    parser.add_argument("mode", choices=["watch", "learn"])
    parser.add_argument("--config", default=str(pathlib.Path(__file__).with_name("spamfilter.json")))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    cfg = json.loads(pathlib.Path(args.config).read_text())
    if args.mode == "watch":
        watch(cfg)
    else:
        learn(cfg)


if __name__ == "__main__":
    main()
