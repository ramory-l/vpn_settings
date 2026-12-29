# RU-direct rule-sets for sing-box

Shared **match lists**, not a VPN profile. Clients decide which apps use these
rules. For a split policy, evaluate `override-proxy` **before** direct rules;
proxy anything unmatched. Proxy-only apps should skip the direct rules entirely.

| Binary | Matches | Suggested route |
| --- | --- | --- |
| `override-proxy.srs` | Forced proxy exceptions | Proxy |
| `ru-direct.srs` | Selected Russian domains, `.ru` and `.su` | Direct |
| `bulk-cdn.srs` | Binary download CDNs | Direct |
| `ru.srs` | Russian IPv4 and IPv6 prefixes | Direct |

## Using the sets

Use the base URL
`https://raw.githubusercontent.com/ramory-l/vpn_settings/main/dist/sing-box/`.
Each file has a `.sha256` sidecar. Example `route.rule_set` entry:

```json
{
  "type": "remote",
  "tag": "ru-direct",
  "format": "binary",
  "url": "https://raw.githubusercontent.com/ramory-l/vpn_settings/main/dist/sing-box/ru-direct.srs"
}
```

Configure a bootstrap HTTP client and caching in the consuming profile. A TUN
client needs a domain source (e.g. HTTP/TLS sniffing) for domain rules. Private
networks, DNS and app exclusions are **not** bundled with these sets.

## Maintaining the lists

- Edit `sources/ru-direct.categories` and `sources/ru-direct.extra` for direct
  domains. Categories come from v2fly/domain-list-community, except
  `ru-available-only-inside` from runetfreedom/russia-domains-list.
- Keep `sources/bulk-cdn` for download hosts, not service/account endpoints.
  Put a problematic domain in `sources/override-proxy` to force the proxy.
- Bare names and `domain:` are suffixes. `full:`, `regexp:` and `keyword:`
  become exact, regular expression and substring matchers. Empty optional
  lists use `none.invalid`, never an unrestricted rule.
- IP prefixes come from [v2fly's RU text list](https://raw.githubusercontent.com/v2fly/geoip/release/text/ru.txt).

The [workflow](.github/workflows/build.yml) rebuilds the sets daily and on
source changes, and commits only changed outputs. Clients pick up changes on
their next rule-set refresh. `dist/sing-box/` is generated; do not edit it.

## Local checks

Use Python 3.11 and sing-box 1.14.12 (the workflow verifies the compiler's
SHA-256). Tests need pytest; the build uses Python's standard library and
the sing-box CLI. Run from the repository root:

```sh
python3 -m pytest -q
python3 tools/build_srs.py  # or --sing-box /path/to/sing-box
sing-box rule-set match -f binary dist/sing-box/ru-direct.srs example.ru
sing-box rule-set match -f binary dist/sing-box/bulk-cdn.srs dl.google.com
```

## Legacy Keenetic files

Keep `dist/geoip.dat`, `dist/geosite.dat` and their `.sha256` files at their
existing URLs until Keenetic moves to sing-box. These are frozen snapshots,
not rebuilt by the SRS workflow. Source edits and upstream changes update
only `dist/sing-box/`. Remove the four legacy files after migration.
