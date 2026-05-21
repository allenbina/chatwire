"""Tests for the canonical handle normalization module."""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from handle_util import normalize_handle, all_handle_variants


class TestNormalizeHandle:
    def test_short_code_bare(self):
        assert normalize_handle("89361") == "89361"

    def test_short_code_with_plus(self):
        assert normalize_handle("+89361") == "89361"

    def test_short_code_with_dashes(self):
        assert normalize_handle("893-61") == "89361"

    def test_short_code_six_digits(self):
        assert normalize_handle("123456") == "123456"

    def test_us_10_digit_formatted(self):
        assert normalize_handle("(415) 359-4356") == "+14153594356"

    def test_us_10_digit_plain(self):
        assert normalize_handle("4153594356") == "+14153594356"

    def test_us_11_digit_with_plus(self):
        assert normalize_handle("+14153594356") == "+14153594356"

    def test_us_11_digit_no_plus(self):
        assert normalize_handle("14153594356") == "+14153594356"

    def test_international(self):
        assert normalize_handle("+447911123456") == "+447911123456"

    def test_international_no_plus(self):
        assert normalize_handle("447911123456") == "+447911123456"

    def test_email_mixed_case(self):
        assert normalize_handle("Alice@Example.com") == "alice@example.com"

    def test_email_already_lower(self):
        assert normalize_handle("alice@example.com") == "alice@example.com"

    def test_email_with_whitespace(self):
        assert normalize_handle("  alice@example.com  ") == "alice@example.com"

    def test_group_guid_unchanged(self):
        guid = "iMessage;+;chat8326345645490532"
        assert normalize_handle(guid) == guid

    def test_empty_string(self):
        assert normalize_handle("") == ""

    def test_whitespace_only(self):
        assert normalize_handle("   ") == ""

    def test_strip_whitespace_phone(self):
        assert normalize_handle("  +14153594356  ") == "+14153594356"

    def test_7_digit_international(self):
        # 7 digits — not a short code, not US — treated as international
        assert normalize_handle("1234567") == "+1234567"


class TestAllHandleVariants:
    def test_short_code_variants(self):
        result = all_handle_variants("89361")
        assert result == {"89361", "+189361", "+89361"}

    def test_short_code_with_plus_variants(self):
        # +89361 normalizes to 89361, then same as above
        result = all_handle_variants("+89361")
        assert result == {"89361", "+189361", "+89361"}

    def test_us_number_variants(self):
        result = all_handle_variants("+14153594356")
        assert result == {"+14153594356", "14153594356"}

    def test_us_10_digit_variants(self):
        result = all_handle_variants("4153594356")
        assert result == {"+14153594356", "14153594356"}

    def test_international_variants(self):
        result = all_handle_variants("+447911123456")
        assert result == {"+447911123456", "447911123456"}

    def test_email_no_extra_variants(self):
        result = all_handle_variants("alice@example.com")
        assert result == {"alice@example.com"}

    def test_group_guid_no_extra_variants(self):
        guid = "iMessage;+;chat8326345645490532"
        result = all_handle_variants(guid)
        assert result == {guid}
