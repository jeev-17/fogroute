import assert from "node:assert/strict";
import test from "node:test";
import { formatDuration, formatVisibility } from "./format.ts";

test("formatDuration formats minutes and hours cleanly", () => {
  assert.equal(formatDuration(45), "45m");
  assert.equal(formatDuration(120), "2h");
  assert.equal(formatDuration(220), "3h 40m");
});

test("formatVisibility formats meters and kilometers cleanly", () => {
  assert.equal(formatVisibility(null), "Unavailable");
  assert.equal(formatVisibility(35), "35 m");
  assert.equal(formatVisibility(1800), "1.8 km");
});
