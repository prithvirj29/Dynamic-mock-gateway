"""
Config schema for the Mocking Gateway.

A config file defines a list of mock routes. Each route can have multiple
rules (Strategy pattern) that are evaluated in order — the first rule whose
match conditions are satisfied wins. If no rule matches, the route's
default response (or a 404) is returned.

Routes can also define a `sequence` of responses instead of `rules`. When a
sequence is present, the gateway acts as a tiny per-route state machine:
each call to that route advances to the next response in the list, and
cycles back to the start once exhausted.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ResponseConfig(BaseModel):
    status: int = 200
    body: Any = None
    headers: Dict[str, str] = Field(default_factory=dict)
    delay_ms: int = 0  # optional artificial latency, useful for testing timeouts


class MatchConfig(BaseModel):
    """Conditions a request must satisfy for a rule to apply.

    Empty match = always matches (used as a catch-all / default rule).
    """

    query: Dict[str, str] = Field(default_factory=dict)
    headers: Dict[str, str] = Field(default_factory=dict)
    body_contains: Dict[str, Any] = Field(default_factory=dict)


class RuleConfig(BaseModel):
    match: MatchConfig = Field(default_factory=MatchConfig)
    response: ResponseConfig


class RouteConfig(BaseModel):
    path: str
    method: str = "GET"
    rules: Optional[List[RuleConfig]] = None
    sequence: Optional[List[ResponseConfig]] = None

    def model_post_init(self, __context: Any) -> None:
        if not self.rules and not self.sequence:
            raise ValueError(
                f"Route {self.method} {self.path} must define either "
                "'rules' or 'sequence'"
            )


class GatewayConfig(BaseModel):
    routes: List[RouteConfig]
