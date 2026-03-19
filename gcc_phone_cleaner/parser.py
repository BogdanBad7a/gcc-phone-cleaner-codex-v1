from dataclasses import asdict, dataclass
import re
from typing import Dict, List, Optional

from gcc_phone_cleaner.rules import COUNTRY_RULES, CountryRule


ARABIC_DIGIT_MAP = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


@dataclass
class PhoneRecord:
    source_sheet: str
    source_row: int
    source_column: str
    source_value: str
    candidate: str
    cleaned_number: str
    status: str
    detected_country: str
    number_type: str
    confidence: float
    notes: str


def normalize_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        try:
            if value.is_integer():
                return str(int(value))
        except Exception:
            pass
    text = str(value).translate(ARABIC_DIGIT_MAP).strip()
    if re.fullmatch(r"\d+(\.\d+)?[eE][+-]?\d+", text):
        try:
            return str(int(float(text)))
        except Exception:
            return text
    return text


def split_range_token(segment: str) -> List[str]:
    base, *tails = segment.split("/")
    if not tails:
        return [segment]
    if not re.search(r"\d+$", base):
        return [part for part in segment.split("/") if part]
    expanded = [base]
    for tail in tails:
        tail = tail.strip().strip(")")
        if not tail:
            continue
        if tail.isdigit() and len(tail) <= len(base):
            expanded.append(base[:-len(tail)] + tail)
        else:
            expanded.append(tail)
    return expanded


def extract_candidates(value) -> List[str]:
    text = normalize_text(value)
    if not text or text.lower() in {"nan", "none"}:
        return []

    text = re.sub(r"(?i)\b(and|or)\b", "|", text)
    text = re.sub(r"[\n;,|]+", "|", text)
    text = re.sub(r"\s+\+\s+", "|", text)
    parts = [part.strip() for part in text.split("|") if part.strip()]

    expanded: List[str] = []
    for part in parts:
        if "/" in part:
            expanded.extend(split_range_token(part))
        else:
            expanded.append(part)
    return expanded


def sanitize_candidate(candidate: str) -> str:
    text = normalize_text(candidate)
    text = text.replace("O", "0").replace("o", "0")
    text = re.sub(r"(?i)\b(ext|extension|x)\b.*$", "", text)
    text = re.sub(r"(?i)\bfax\b.*$", "", text)
    text = re.sub(r"[A-Za-z]+$", "", text)
    text = text.strip(" \t\r\n,;:'\"[]{}")
    text = re.sub(r"[()]", "", text)
    text = re.sub(r"[^0-9+/.\-\s]", "", text)
    text = text.replace(".", "")
    text = text.replace(" ", "").replace("-", "")
    text = re.sub(r"^\++", "+", text)
    if text.startswith("00"):
        text = "+" + text[2:]
    return text


def local_confidence(scope_size: int, strictness: str) -> float:
    if scope_size == 1:
        return 0.97 if strictness == "strict" else 0.94
    if scope_size <= 3:
        return 0.84 if strictness == "strict" else 0.8
    return 0.72 if strictness == "aggressive" else 0.66


class GCCPhoneCleaner:
    def __init__(self, allowed_countries: Optional[List[str]] = None, strictness: str = "balanced"):
        self.allowed_countries = allowed_countries or list(COUNTRY_RULES.keys())
        self.strictness = strictness

    def process_dataframe(self, dataframe):
        records: List[PhoneRecord] = []
        for row_index, (_, row) in enumerate(dataframe.iterrows(), start=2):
            sheet_name = str(row.get("__sheet_name__", "Sheet1"))
            for column_name, value in row.items():
                if column_name == "__sheet_name__":
                    continue
                records.extend(
                    self.process_value(
                        value=value,
                        sheet_name=sheet_name,
                        row_number=row_index,
                        column_name=str(column_name),
                    )
                )
        return records

    def process_value(self, value, sheet_name: str, row_number: int, column_name: str) -> List[PhoneRecord]:
        raw_value = normalize_text(value)
        candidates = extract_candidates(value)
        if not candidates:
            return []

        records: List[PhoneRecord] = []
        for candidate in candidates:
            records.append(
                self._record_for_candidate(
                    sheet_name=sheet_name,
                    row_number=row_number,
                    column_name=column_name,
                    raw_value=raw_value,
                    candidate=candidate,
                )
            )
        return records

    def _record_for_candidate(
        self,
        sheet_name: str,
        row_number: int,
        column_name: str,
        raw_value: str,
        candidate: str,
    ) -> PhoneRecord:
        cleaned = sanitize_candidate(candidate)
        matches = self.match_candidate(cleaned)

        if not cleaned or sum(char.isdigit() for char in cleaned) < 7:
            return PhoneRecord(
                source_sheet=sheet_name,
                source_row=row_number,
                source_column=column_name,
                source_value=raw_value,
                candidate=candidate,
                cleaned_number="",
                status="rejected",
                detected_country="",
                number_type="",
                confidence=0.0,
                notes="Not enough numeric content.",
            )

        if not matches:
            return PhoneRecord(
                source_sheet=sheet_name,
                source_row=row_number,
                source_column=column_name,
                source_value=raw_value,
                candidate=candidate,
                cleaned_number="",
                status="rejected",
                detected_country="",
                number_type="",
                confidence=0.0,
                notes="No supported GCC rule matched this candidate.",
            )

        if len(matches) > 1:
            status = "ambiguous"
            notes = "Candidate matched multiple countries: {}.".format(
                ", ".join(match["country"] for match in matches)
            )
            if self.strictness == "strict":
                status = "rejected"
                notes = "Strict mode rejected a local number that matched multiple countries."
            return PhoneRecord(
                source_sheet=sheet_name,
                source_row=row_number,
                source_column=column_name,
                source_value=raw_value,
                candidate=candidate,
                cleaned_number="",
                status=status,
                detected_country="",
                number_type="",
                confidence=max(match["confidence"] for match in matches),
                notes=notes,
            )

        match = matches[0]
        return PhoneRecord(
            source_sheet=sheet_name,
            source_row=row_number,
            source_column=column_name,
            source_value=raw_value,
            candidate=candidate,
            cleaned_number=match["e164"],
            status="valid",
            detected_country=match["country"],
            number_type=match["number_type"],
            confidence=match["confidence"],
            notes=match["notes"],
        )

    def match_candidate(self, cleaned: str) -> List[Dict]:
        matches: List[Dict] = []
        for code in self.allowed_countries:
            rule = COUNTRY_RULES[code]
            match = self._match_for_country(cleaned, rule)
            if match:
                matches.append(match)
        return matches

    def _match_for_country(self, cleaned: str, rule: CountryRule) -> Optional[Dict]:
        scope_size = len(self.allowed_countries)
        digits_only = cleaned.lstrip("+")

        if digits_only.startswith(rule.country_code):
            national = digits_only[len(rule.country_code) :]
            number_type = rule.classify(national)
            if number_type:
                return {
                    "country": rule.code,
                    "e164": rule.to_e164(national),
                    "number_type": number_type,
                    "confidence": 0.99,
                    "notes": "Matched explicit country code.",
                }

        if cleaned.startswith(rule.trunk_prefix):
            national = cleaned[len(rule.trunk_prefix) :]
            number_type = rule.classify(national)
            if number_type:
                if self.strictness == "strict" and scope_size > 1:
                    return None
                confidence = local_confidence(scope_size, self.strictness)
                return {
                    "country": rule.code,
                    "e164": rule.to_e164(national),
                    "number_type": number_type,
                    "confidence": round(confidence, 2),
                    "notes": "Matched local number using the selected country scope.",
                }

        if cleaned.isdigit():
            number_type = rule.classify(cleaned)
            if number_type:
                if self.strictness == "strict" and scope_size > 1:
                    return None
                confidence = local_confidence(scope_size, self.strictness)
                return {
                    "country": rule.code,
                    "e164": rule.to_e164(cleaned),
                    "number_type": number_type,
                    "confidence": round(confidence - 0.03, 2),
                    "notes": "Matched local number without a country code.",
                }

        return None


def records_as_dicts(records: List[PhoneRecord]) -> List[Dict]:
    return [asdict(record) for record in records]
