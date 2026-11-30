"""Spoken numbers: the forms a kirana shopkeeper actually says."""
import pytest

from khata.numbers import expand, find_numbers, parse_amount
from khata.say import english_words, hindi_words, rupees
from khata.text import tokens, transliterate


def amounts(text):
    return [n.value for n in find_numbers(expand(tokens(text)))]


@pytest.mark.parametrize("said, value", [
    ("teen sau chaalis", 340), ("teen sau chalis", 340), ("तीन सौ चालीस", 340), ("340", 340),
    ("₹1,240", 1240), ("1240 rupaye", 1240), ("३४०", 340),
    ("dedh sau", 150), ("डेढ़ सौ", 150), ("dhai hazaar", 2500), ("ढाई हज़ार", 2500),
    ("saade teen sau", 350), ("साढ़े तीन सौ", 350), ("paune do sau", 175), ("sawa sau", 125),
    ("do hazaar teen sau chaalis", 2340), ("barah sau", 1200), ("ek lakh bees hazaar", 120000),
    ("three hundred forty five", 345), ("twenty five", 25), ("do sau aur pachaas", 250),
    ("दोसो पचास", 250), ("pachpan", 55), ("निन्यानवे", 99), ("unchas", 49),
])
def test_spoken_amounts(said, value):
    assert amounts(said)[-1] == value


def test_neighbours_are_never_added():
    # "do teen din baad" means "in 2-3 days", not 5
    assert amounts("do teen din baad") == [2, 3]


def test_three_forty_is_340_and_flagged():
    nums = find_numbers(expand(tokens("three forty")))
    assert nums[0].value == 340 and nums[0].compound


@pytest.mark.parametrize("word, heard, maybe", [
    ("sattar", 70, 60), ("saath", 60, 70), ("satrah", 17, 70), ("fifteen", 15, 50), ("fifty", 50, 15),
    ("thirteen", 13, 30), ("सत्तर", 70, 60),
])
def test_confusable_words_are_remembered(word, heard, maybe):
    nums = find_numbers(expand(tokens(word)))
    assert nums[0].confusable == [(heard, maybe)]


def test_plain_digits_are_not_confusable():
    assert find_numbers(expand(tokens("70")))[0].confusable == []


def test_lone_multiplier_is_not_a_number():
    assert amounts("sau") == []


def test_parse_amount_takes_the_last_number():
    assert parse_amount(tokens("nahi, 430")) == 430


def test_transliteration():
    assert transliterate("शर्मा जी को") == "sharmaa jii ko"
    assert tokens("फ़ातिमा दीदी") == ["fatima", "didi"]


@pytest.mark.parametrize("n, hi, en", [
    (340, "तीन सौ चालीस", "three hundred and forty"), (1240, "एक हज़ार दो सौ चालीस", "one thousand two hundred and forty"),
    (70, "सत्तर", "seventy"), (2500, "दो हज़ार पांच सौ", "two thousand five hundred"),
])
def test_amount_words_for_read_back(n, hi, en):
    assert hindi_words(n) == hi
    assert english_words(n) == en


def test_indian_grouping():
    assert rupees(120000) == "1,20,000"
    assert rupees(1240) == "1,240"
    assert rupees(-860) == "-860"
