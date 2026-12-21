"""The order Lineup and Matchup list a league's starting slots in, for any league (ADR-154)."""

import pytest

from app.services.views import shown_slots


@pytest.mark.parametrize(
    ("roster_slots", "shown"),
    [
        # Kicker before defense, as ESPN lists them.
        ("QB RB RB WR WR TE FLEX K DEF BN BN IR", "QB RB RB WR WR TE FLEX DEF K"),
        # Three flexes and three receivers.
        ("QB RB RB WR WR WR TE FLEX FLEX FLEX K DEF BN",
         "QB RB RB WR WR WR TE FLEX FLEX FLEX DEF K"),
        # Every kind of flex, kept in the platform's order.
        ("QB RB WR TE FLEX WRRB_FLEX REC_FLEX SUPER_FLEX K DEF",
         "QB RB WR TE FLEX WRRB_FLEX REC_FLEX SUPER_FLEX DEF K"),
        # Two quarterbacks, no kicker, no defense.
        ("QB QB RB RB WR WR TE TE FLEX BN TAXI", "QB QB RB RB WR WR TE TE FLEX"),
        # Listed in an unusual order.
        ("K DEF FLEX TE WR RB QB", "QB RB WR TE FLEX DEF K"),
    ],
)  # fmt: skip
def test_slots_in_screen_order_for_any_league(roster_slots: str, shown: str) -> None:
    assert shown_slots(roster_slots.split()) == shown.split()
