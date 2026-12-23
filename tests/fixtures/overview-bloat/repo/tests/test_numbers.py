from catalogue.numbers import object_sort_key


def test_numbers_sort_by_value():
    numbers = ["1987.12.10", "1987.12.3", "1987.2.1"]
    assert sorted(numbers, key=object_sort_key) == ["1987.2.1", "1987.12.3", "1987.12.10"]
