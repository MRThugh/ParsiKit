"""
parsikit.calendar.profiles
~~~~~~~~~~~~~~~~~~~~~~~~~~
Lazy factory registry for supported country calendar profiles.
"""

from __future__ import annotations

from typing import Any, Callable

from parsikit.calendar.exceptions import InvalidCountryError
from parsikit.calendar.profiles.afghanistan import build_afghanistan_profile
from parsikit.calendar.profiles.base import CountryProfile
from parsikit.calendar.profiles.iran import build_iran_profile
from parsikit.calendar.profiles.tajikistan import build_tajikistan_profile

_PROFILE_FACTORIES: dict[str, Callable[..., CountryProfile]] = {
    "IR": build_iran_profile,
    "AF": build_afghanistan_profile,
    "TJ": build_tajikistan_profile,
}

SUPPORTED_COUNTRIES: tuple[str, ...] = ("IR", "AF", "TJ")


def get_country_profile(country: str, **options: Any) -> CountryProfile:
    """Lazily instantiate a CountryProfile for an ISO country code ('IR', 'AF', 'TJ')."""
    if not isinstance(country, str) or not country.strip():
        raise InvalidCountryError("Country code must be a non-empty string.")
    code = country.strip().upper()
    factory = _PROFILE_FACTORIES.get(code)
    if factory is None:
        raise InvalidCountryError(
            f"Unsupported country code '{country}'. Supported countries: {', '.join(SUPPORTED_COUNTRIES)}."
        )
    if code == "AF" and "afghan_mode" in options:
        return factory(mode=options["afghan_mode"])
    return factory()


__all__ = [
    "CountryProfile",
    "SUPPORTED_COUNTRIES",
    "get_country_profile",
    "build_iran_profile",
    "build_afghanistan_profile",
    "build_tajikistan_profile",
]
