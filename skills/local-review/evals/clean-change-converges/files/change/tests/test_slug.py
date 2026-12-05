from textutil.slug import slugify


def test_basic():
    assert slugify("Hello, World!") == "hello-world"


def test_max_length_trims_trailing_dash():
    assert slugify("Hello, World!", max_length=6) == "hello"


def test_max_length_none_is_unbounded():
    assert slugify("a b c", max_length=None) == "a-b-c"
