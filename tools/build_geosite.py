"""Translate the shared domain lists into sing-box headless rules."""
from pathlib import Path
import urllib.request

V2FLY_DATA = "https://raw.githubusercontent.com/v2fly/domain-list-community/master/data/"
RUNETFREEDOM = "https://raw.githubusercontent.com/runetfreedom/russia-domains-list/main/"
SOURCES = Path(__file__).resolve().parents[1] / "sources"
PREFIXES = (("domain:", "domain_suffix"), ("full:", "domain"),
            ("regexp:", "domain_regex"), ("keyword:", "domain_keyword"))


def parse_list(text, fetch, seen=None):
    """Parse one v2fly list file into [(match_type, value), ...]."""
    if seen is None:
        seen = set()
    out = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        line = line.split()[0].split("@", 1)[0]
        if not line:
            continue
        if line.startswith("include:"):
            name = line[len("include:"):]
            if name in seen:
                continue
            seen.add(name)
            out.extend(parse_list(fetch(name), fetch, seen))
            continue
        for prefix, dtype in PREFIXES:
            if line.startswith(prefix):
                out.append((dtype, line[len(prefix):]))
                break
        else:
            out.append(("domain_suffix", line))
    return out


def domain_rule(pairs):
    # Never emit an empty rule: it could match everything, including for
    # an intentionally empty proxy override list.
    if not pairs:
        return {"domain_suffix": ["none.invalid"]}
    rule = {}
    for key, value in dict.fromkeys(pairs):
        if not value:
            raise ValueError("empty domain matcher: " + key)
        rule.setdefault(key, []).append(value)
    return rule


def build(fetch, local):
    seen = set()
    upstream = []
    for line in local["ru-direct.categories"].splitlines():
        name = line.split("#", 1)[0].strip()
        if not name or name in seen:
            continue
        seen.add(name)
        upstream.extend(parse_list(fetch(name), fetch, seen))

    # Guard the upstream portion rather than the merged list. ru-direct.extra
    # contributes entries unconditionally, so a check on the merge would never
    # fire and a total upstream failure would publish silently.
    if not upstream:
        raise ValueError("RU-DIRECT has no upstream entries — refusing to publish")

    ru_direct = upstream + parse_list(local["ru-direct.extra"], fetch)

    return {
        "ru-direct": domain_rule(ru_direct),
        "bulk-cdn": domain_rule(parse_list(local["bulk-cdn"], fetch)),
        "override-proxy": domain_rule(parse_list(local["override-proxy"], fetch)),
    }


def _fetch(name):
    base = RUNETFREEDOM if name == "ru-available-only-inside" else V2FLY_DATA
    with urllib.request.urlopen(base + name, timeout=60) as response:
        return response.read().decode("utf-8")


def load_domains():
    local = {n: (SOURCES / n).read_text(encoding="utf-8")
             for n in ("ru-direct.categories", "ru-direct.extra",
                       "bulk-cdn", "override-proxy")}
    return build(_fetch, local)
