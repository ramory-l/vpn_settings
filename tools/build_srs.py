"""Build native sing-box rule-sets from domain lists and v2fly's text CIDRs."""
import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import subprocess
import tempfile
import urllib.request

from build_geosite import load_domains

OUT = Path(__file__).resolve().parents[1] / 'dist' / 'sing-box'
RU_TEXT = 'https://raw.githubusercontent.com/v2fly/geoip/release/text/ru.txt'


def ru_networks(text):
    cidrs = []
    for line in text.splitlines():
        value = line.partition('#')[0].strip()
        if not value:
            continue
        network = ipaddress.ip_network(value)
        if not network.prefixlen:
            raise ValueError('refusing a default route in the direct list')
        cidrs.append(str(network))
    if not cidrs:
        raise ValueError('empty RU network list')
    return cidrs


def compile_sets(rules, binary, out):
    out.mkdir(parents=True, exist_ok=True)
    # Do not replace working files if even one category fails to compile.
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        for tag, rule in rules.items():
            path = Path(tmp) / (tag + '.srs')
            source = json.dumps({'version': 3, 'rules': [rule]}).encode()
            subprocess.run([binary, 'rule-set', 'compile', '-o', path, 'stdin'],
                           input=source, check=True)
            blob = path.read_bytes()
            if not blob.startswith(b'SRS'):
                raise ValueError('invalid binary rule-set: ' + tag)
            path.with_suffix('.srs.sha256').write_text(hashlib.sha256(blob).hexdigest() + '\n')
            print('%s: %d bytes' % (path.name, len(blob)))
        for path in Path(tmp).iterdir():
            path.replace(out / path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sing-box', default='sing-box', help='path to the sing-box CLI')
    args = parser.parse_args()
    rules = load_domains()
    with urllib.request.urlopen(RU_TEXT, timeout=60) as response:
        networks = ru_networks(response.read().decode('utf-8'))
    # Sanity-check against truncated downloads (normally ~23k prefixes, ~1k domains).
    if len(networks) < 5000 or sum(map(len, rules['ru-direct'].values())) < 500:
        raise ValueError('unexpectedly small RU lists; refusing to publish')
    rules['ru'] = {'ip_cidr': networks}
    compile_sets(rules, args.sing_box, OUT)


if __name__ == '__main__':
    main()
