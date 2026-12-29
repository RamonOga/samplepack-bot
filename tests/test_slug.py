"""Тесты генерации slug."""

from slug import slug_from_filename, slugify, transliterate


def test_slugify_lowercases_and_dashes():
    assert slugify("Hello World") == "hello-world"


def test_slugify_transliterates_cyrillic():
    assert slugify("Мой Сэмпл Пак") == "moy-sempl-pak"


def test_slugify_strips_specials():
    assert slugify("  Foo!@# Bar  ") == "foo-bar"


def test_slugify_empty_falls_back_to_file():
    assert slugify("!!!") == "file"
    assert slugify("") == "file"


def test_slugify_collapses_dashes():
    assert slugify("a---b") == "a-b"


def test_transliterate():
    assert transliterate("Привет") == "privet"
    assert transliterate("ща") == "scha"


def test_slug_from_filename_strips_extensions():
    assert slug_from_filename("My Pack.zip") == "my-pack"
    assert slug_from_filename("Samples.tar.gz") == "samples"
    assert slug_from_filename("/some/dir/Файл Архива.rar") == "fayl-arhiva"
