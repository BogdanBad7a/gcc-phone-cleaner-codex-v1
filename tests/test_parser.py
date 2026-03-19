import unittest

from gcc_phone_cleaner.parser import GCCPhoneCleaner, extract_candidates


class ParserTests(unittest.TestCase):
    def test_extracts_slash_ranges(self):
        self.assertEqual(
            extract_candidates("0501234567/68"),
            ["0501234567", "0501234568"],
        )

    def test_matches_explicit_uae_number(self):
        cleaner = GCCPhoneCleaner(["AE"], strictness="balanced")
        matches = cleaner.match_candidate("+971501234567")
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["country"], "AE")
        self.assertEqual(matches[0]["e164"], "+971501234567")

    def test_matches_local_saudi_number_when_scope_is_saudi(self):
        cleaner = GCCPhoneCleaner(["SA"], strictness="balanced")
        matches = cleaner.match_candidate("0551234567")
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["country"], "SA")
        self.assertEqual(matches[0]["e164"], "+966551234567")

    def test_marks_cross_country_local_numbers_as_ambiguous(self):
        cleaner = GCCPhoneCleaner(["KW", "BH"], strictness="balanced")
        record = cleaner.process_value(
            value="66661234",
            sheet_name="Sheet1",
            row_number=2,
            column_name="Phone",
        )[0]
        self.assertEqual(record.status, "ambiguous")

    def test_rejects_when_strict_scope_is_too_wide_for_local_number(self):
        cleaner = GCCPhoneCleaner(["AE", "SA", "QA"], strictness="strict")
        record = cleaner.process_value(
            value="0501234567",
            sheet_name="Sheet1",
            row_number=2,
            column_name="Phone",
        )[0]
        self.assertEqual(record.status, "rejected")


if __name__ == "__main__":
    unittest.main()
