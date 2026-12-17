import { describe, expect, it } from "vitest";

import { contrast, TEAM_COLORS, teamChipColor } from "./teams";

describe("team chips (ADR-113)", () => {
  it.each(Object.keys(TEAM_COLORS))("%s: white text on the chip reaches 4.5:1", (team) => {
    expect(contrast(teamChipColor(team), "#ffffff")).toBeGreaterThanOrEqual(4.5);
  });

  it("keeps a team color that already passes", () => {
    expect(teamChipColor("BAL")).toBe(TEAM_COLORS.BAL);
  });

  it("uses the neutral color for an unknown team", () => {
    expect(contrast(teamChipColor(null), "#ffffff")).toBeGreaterThanOrEqual(4.5);
  });

  it("measures contrast like WCAG", () => {
    expect(contrast("#000000", "#ffffff")).toBeCloseTo(21, 0);
  });
});
