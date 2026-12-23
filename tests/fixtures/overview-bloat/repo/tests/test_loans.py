import pytest

from catalogue.loans import advance


def test_a_loan_is_insured_before_it_is_packed():
    assert advance("requested") == "insured"
    assert advance("insured") == "packed"


def test_a_returned_loan_is_finished():
    with pytest.raises(ValueError):
        advance("returned")
