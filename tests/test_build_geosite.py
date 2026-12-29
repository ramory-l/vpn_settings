import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))

import pytest
from build_geosite import parse_list, build
ROOT, FULL, REGEX, PLAIN = "domain_suffix", "domain", "domain_regex", "domain_keyword"


def test_parse_bare_domain_is_root():
    assert parse_list("ozon.ru\n", lambda n: "") == [(ROOT, "ozon.ru")]


def test_parse_prefixes():
    text = "domain:a.ru\nfull:www.b.ru\nregexp:^c\\.ru$\nkeyword:dee\n"
    assert parse_list(text, lambda n: "") == [
        (ROOT, "a.ru"), (FULL, "www.b.ru"), (REGEX, "^c\\.ru$"), (PLAIN, "dee"),
    ]


def test_parse_strips_comments_and_attributes():
    text = "# comment\n\na.ru @cn\nb.ru  # trailing\n"
    assert parse_list(text, lambda n: "") == [(ROOT, "a.ru"), (ROOT, "b.ru")]


def test_parse_follows_include_without_looping():
    files = {"one": "include:two\na.ru\n", "two": "include:one\nb.ru\n"}
    assert parse_list(files["one"], files.get, seen={"one"}) == [(ROOT, "b.ru"), (ROOT, "a.ru")]


BASE_LOCAL = {
    "ru-direct.categories": "cat-a\n",
    "ru-direct.extra": "domain:ru\ndomain:su\n",
    "bulk-cdn": "steamcontent.com\n",
    "override-proxy": "broken.ru\n",
}

UPSTREAM = {"cat-a": "a.ru\n"}


def test_keeps_categories_and_match_types_separate():
    local = {**BASE_LOCAL, "ru-direct.extra": "domain:ru\nfull:a.ru\nkeyword:sub\nregexp:^test\na.ru"}
    assert build(UPSTREAM.__getitem__, local) == {
        "ru-direct": {"domain_suffix": ["a.ru", "ru"], "domain": ["a.ru"],
                      "domain_keyword": ["sub"], "domain_regex": ["^test"]},
        "bulk-cdn": {"domain_suffix": ["steamcontent.com"]},
        "override-proxy": {"domain_suffix": ["broken.ru"]},
    }


def test_build_rejects_ru_direct_with_no_upstream_entries():
    # Local .ru/.su suffixes must not mask a failed upstream fetch.
    with pytest.raises(ValueError, match="upstream"):
        build(fetch=lambda name: "", local=BASE_LOCAL)


def test_empty_optional_categories_never_match_all():
    cats = build(UPSTREAM.__getitem__, {**BASE_LOCAL, "bulk-cdn": "# none", "override-proxy": ""})
    assert cats["bulk-cdn"] == cats["override-proxy"] == {"domain_suffix": ["none.invalid"]}


def test_no_empty_suffix():
    with pytest.raises(ValueError, match="empty domain"):
        build(UPSTREAM.__getitem__, {**BASE_LOCAL, "bulk-cdn": "domain:"})
