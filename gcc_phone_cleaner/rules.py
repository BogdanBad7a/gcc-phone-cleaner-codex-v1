from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class CountryRule:
    code: str
    name: str
    country_code: str
    trunk_prefix: str
    mobile_prefixes: tuple[str, ...]
    fixed_prefixes: tuple[str, ...]
    mobile_nsn_lengths: tuple[int, ...]
    fixed_nsn_lengths: tuple[int, ...]

    def classify(self, national_number: str) -> Optional[str]:
        if (
            any(national_number.startswith(prefix) for prefix in self.mobile_prefixes)
            and len(national_number) in self.mobile_nsn_lengths
        ):
            return "mobile"
        if (
            any(national_number.startswith(prefix) for prefix in self.fixed_prefixes)
            and len(national_number) in self.fixed_nsn_lengths
        ):
            return "fixed"
        return None

    def to_e164(self, national_number: str) -> str:
        return f"+{self.country_code}{national_number}"


COUNTRY_RULES: dict[str, CountryRule] = {
    "AE": CountryRule(
        code="AE",
        name="United Arab Emirates",
        country_code="971",
        trunk_prefix="0",
        mobile_prefixes=("50", "52", "54", "55", "56", "58"),
        fixed_prefixes=("2", "3", "4", "6", "7", "9"),
        mobile_nsn_lengths=(9,),
        fixed_nsn_lengths=(8,),
    ),
    "SA": CountryRule(
        code="SA",
        name="Saudi Arabia",
        country_code="966",
        trunk_prefix="0",
        mobile_prefixes=("50", "51", "53", "54", "55", "56", "57", "58", "59"),
        fixed_prefixes=("11", "12", "13", "14", "16", "17"),
        mobile_nsn_lengths=(9,),
        fixed_nsn_lengths=(9,),
    ),
    "QA": CountryRule(
        code="QA",
        name="Qatar",
        country_code="974",
        trunk_prefix="0",
        mobile_prefixes=("3", "5", "6", "7"),
        fixed_prefixes=("4",),
        mobile_nsn_lengths=(8,),
        fixed_nsn_lengths=(8,),
    ),
    "KW": CountryRule(
        code="KW",
        name="Kuwait",
        country_code="965",
        trunk_prefix="0",
        mobile_prefixes=("5", "6", "9"),
        fixed_prefixes=("2",),
        mobile_nsn_lengths=(8,),
        fixed_nsn_lengths=(8,),
    ),
    "BH": CountryRule(
        code="BH",
        name="Bahrain",
        country_code="973",
        trunk_prefix="0",
        mobile_prefixes=("3", "6"),
        fixed_prefixes=("1", "7"),
        mobile_nsn_lengths=(8,),
        fixed_nsn_lengths=(8,),
    ),
    "OM": CountryRule(
        code="OM",
        name="Oman",
        country_code="968",
        trunk_prefix="0",
        mobile_prefixes=("7", "9"),
        fixed_prefixes=("2",),
        mobile_nsn_lengths=(8,),
        fixed_nsn_lengths=(8,),
    ),
}

GCC_COUNTRY_OPTIONS = tuple((code, rule.name) for code, rule in COUNTRY_RULES.items())
