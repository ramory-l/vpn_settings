import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build_srs import compile_sets, ru_networks


def test_ru_networks_supports_both_families():
    assert ru_networks('# note\n203.0.113.0/24\n\n2001:db8::/32\n') == [
        '203.0.113.0/24', '2001:db8::/32']


@pytest.mark.parametrize('bad', ['', 'not a CIDR', '0.0.0.0/0', '::/0', '203.0.113.1/24'])
def test_never_allow_invalid_or_catch_all_networks(bad):
    with pytest.raises(ValueError):
        ru_networks(bad)


def test_publication_requires_all_categories(tmp_path, monkeypatch):
    def run(cmd, input, check):
        assert check and cmd[-1] == 'stdin'
        if json.loads(input)['rules'][0].get('domain_suffix') == ['error']:
            raise subprocess.CalledProcessError(1, cmd)
        Path(cmd[-2]).write_bytes(b'SRS' + input)

    monkeypatch.setattr(subprocess, 'run', run)
    rules = {'ru-direct': {'domain_suffix': ['ru']}}
    compile_sets(rules, 'sing-box', tmp_path)
    saved = (tmp_path / 'ru-direct.srs').read_bytes()
    assert (tmp_path / 'ru-direct.srs.sha256').read_text().strip() == hashlib.sha256(saved).hexdigest()
    rules['ru-direct'] = {'domain_suffix': ['ru', 'su']}
    rules['bulk-cdn'] = {'domain_suffix': ['error']}
    with pytest.raises(subprocess.CalledProcessError):
        compile_sets(rules, 'sing-box', tmp_path)
    assert (tmp_path / 'ru-direct.srs').read_bytes() == saved
    assert not (tmp_path / 'bulk-cdn.srs').exists()
