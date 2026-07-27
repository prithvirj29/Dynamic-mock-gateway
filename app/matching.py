"""
Strategy pattern: each function below is an interchangeable "matcher"
strategy that decides whether an incoming request satisfies part of a
rule's match conditions. `rule_matches` composes them.

Keeping these as small pure functions (rather than one big if/else block)
means new match types (e.g. matching on path params, cookies, JWT claims)
can be added without touching existing logic — open/closed principle.
"""

from typing import Any, Dict

from .models import MatchConfig


def _query_matches(actual: Dict[str, str], expected: Dict[str, str]) -> bool:
    return all(actual.get(k) == v for k, v in expected.items())


def _headers_match(actual: Dict[str, str], expected: Dict[str, str]) -> bool:
    # Header names are case-insensitive over the wire; normalize both sides.
    actual_lower = {k.lower(): v for k, v in actual.items()}
    return all(actual_lower.get(k.lower()) == v for k, v in expected.items())


def _body_contains_matches(actual_body: Any, expected: Dict[str, Any]) -> bool:
    if not expected:
        return True
    if not isinstance(actual_body, dict):
        return False
    return all(actual_body.get(k) == v for k, v in expected.items())


def rule_matches(
    match: MatchConfig,
    *,
    query_params: Dict[str, str],
    headers: Dict[str, str],
    body: Any,
) -> bool:
    return (
        _query_matches(query_params, match.query)
        and _headers_match(headers, match.headers)
        and _body_contains_matches(body, match.body_contains)
    )
