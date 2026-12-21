"""SRS Table 17: hash_password() / verify_password() (US-02)."""
import pytest

from app.security import hash_password, password_meets_policy, verify_password


def test_hash_differs_from_input_and_verifies():
    hashed = hash_password("Clinic@2026")
    assert hashed != "Clinic@2026"
    assert hashed.startswith("$2")  # bcrypt
    assert verify_password("Clinic@2026", hashed) is True


def test_wrong_password_is_rejected():
    hashed = hash_password("Clinic@2026")
    assert verify_password("Clinic@2027", hashed) is False


def test_same_password_gets_different_salt():
    assert hash_password("Clinic@2026") != hash_password("Clinic@2026")


@pytest.mark.parametrize("func", [hash_password, lambda p: verify_password(p, "$2b$12$x")])
def test_empty_password_raises_value_error(func):
    with pytest.raises(ValueError):
        func("")


@pytest.mark.parametrize("password", ["Abcde1!x", "Aa1!" + "x" * 60])
def test_edge_lengths_8_and_64_characters(password):
    hashed = hash_password(password)
    assert verify_password(password, hashed) is True


@pytest.mark.parametrize(
    "password,ok",
    [
        ("Clinic@2026", True),
        ("Abcde1!x", True),          # exactly 8
        ("Abcdefghij1!klmnopqr", True),  # exactly 20
        ("Abc1!xy", False),          # 7 characters
        ("Abcdefghij1!klmnopqrs", False),  # 21 characters
        ("clinic@2026", False),      # no uppercase
        ("CLINIC@2026", False),      # no lowercase
        ("Clinic@abcd", False),      # no digit
        ("Clinic2026", False),       # no special character
    ],
)
def test_password_policy(password, ok):
    assert password_meets_policy(password) is ok
