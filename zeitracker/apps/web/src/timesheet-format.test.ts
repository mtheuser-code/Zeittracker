import { describe, expect, test } from "bun:test";

import { berlinTimeToIso, dayLabel, formatClock, formatDuration, formatLiveDuration, liveSeconds } from "./timesheet-format";

describe("formatDuration", () => {
  test("shows hours and minutes", () => {
    expect(formatDuration(0)).toBe("0:00 h");
    expect(formatDuration(7 * 3600 + 30 * 60)).toBe("7:30 h");
    expect(formatDuration(3600 * 10 + 61)).toBe("10:01 h");
    expect(formatDuration(-5)).toBe("0:00 h");
  });
});

describe("formatLiveDuration", () => {
  test("shows hours, minutes and seconds", () => {
    expect(formatLiveDuration(0)).toBe("0:00:00");
    expect(formatLiveDuration(4 * 3600 + 5 * 60 + 9)).toBe("4:05:09");
  });
});

describe("formatClock", () => {
  test("reads a moment in Berlin time", () => {
    expect(formatClock("2025-12-18T07:15:00Z")).toBe("08:15");
    expect(formatClock("2025-07-02T07:15:00Z")).toBe("09:15");
  });
});

describe("dayLabel", () => {
  test("names today and yesterday", () => {
    expect(dayLabel("2025-12-18", "2025-12-18")).toBe("Heute");
    expect(dayLabel("2025-12-17", "2025-12-18")).toBe("Gestern");
  });

  test("dates a further day as weekday and date", () => {
    expect(dayLabel("2025-12-15", "2025-12-18")).toContain("15.12.");
  });
});

describe("berlinTimeToIso", () => {
  test("reads a wall-clock time in winter", () => {
    expect(berlinTimeToIso("2025-12-18", "08:15")).toBe("2025-12-18T07:15:00.000Z");
  });

  test("reads a wall-clock time in summer", () => {
    expect(berlinTimeToIso("2025-07-02", "08:15")).toBe("2025-07-02T06:15:00.000Z");
  });
});

describe("liveSeconds", () => {
  test("counts from the start, never negative", () => {
    const start = Date.parse("2025-12-18T09:00:00Z");
    expect(liveSeconds("2025-12-18T09:00:00Z", start + 90_000)).toBe(90);
    expect(liveSeconds("2025-12-18T09:00:00Z", start - 1000)).toBe(0);
  });
});
