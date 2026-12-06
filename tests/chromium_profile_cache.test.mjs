import test from "node:test";
import assert from "node:assert/strict";
import { pruneCache, recordContext } from "../skills/desktop-browser/scripts/chromium_profile_cache.mjs";

test("pruneCache drops contexts that no longer exist", () => {
  const cache = { A: "Default", B: "Profile 1" };
  pruneCache(cache, ["A", "C"]);
  assert.deepEqual(cache, { A: "Default" });
});

test("a profile that comes back with a new context id is known again", () => {
  const cache = { A: "Default", B: "Profile 1" };
  pruneCache(cache, ["A", "C"]);
  recordContext(cache, "C", "Profile 1");
  assert.deepEqual(cache, { A: "Default", C: "Profile 1" });
});

test("recordContext replaces a stale id for the same profile", () => {
  const cache = { A: "Default", B: "Profile 1" };
  recordContext(cache, "C", "Profile 1");
  assert.deepEqual(cache, { A: "Default", C: "Profile 1" });
});

test("recordContext rejects a context cached for another profile", () => {
  assert.throws(() => recordContext({ A: "Default" }, "A", "Profile 1"), /cached as profile "Default"/);
});
