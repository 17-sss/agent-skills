#!/usr/bin/env python3
"""Validate a sanitized gh response without echoing untrusted error data."""

import json
import re
import sys

PULL = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/pull/([1-9][0-9]*)")


def target(pr):
    match = PULL.fullmatch(pr["url"])
    if (not match or type(pr["number"]) is not int or str(pr["number"]) != match[2]
            or any(part in (".", "..") for part in match[1].split("/"))):
        raise ValueError
    for sha in (pr["headRefOid"], pr["baseRefOid"]):
        if not re.fullmatch("[a-f0-9]{40}", sha):
            raise ValueError
    base = pr["baseRefName"]
    if not re.fullmatch(r"[^\s\x00-\x1f\x7f\[\\]+", base):
        raise ValueError
    print(match[1], match[2], pr["headRefOid"], pr["baseRefOid"], base, sep="\t")


def receipt(review, url, account, state, commit):
    review_id = review["id"]
    link = f"{url}#pullrequestreview-{review_id}"
    if (type(review_id) is not int or review_id < 1 or review["state"] != state
            or review["user"]["login"] != account or review["commit_id"] != commit
            or review["html_url"] != link):
        raise ValueError
    print(link)


if __name__ == "__main__":
    try:
        data = json.load(sys.stdin)
        if len(sys.argv) == 1:
            target(data)
        else:
            receipt(data, *sys.argv[1:])
    except (KeyError, TypeError, ValueError, RecursionError):
        sys.exit("error: incomplete or inconsistent GitHub review data")
