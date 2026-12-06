import test from "node:test";
import assert from "node:assert/strict";
import { domainFilter } from "../skills/desktop-browser/scripts/chromium_cookie_domains.mjs";

const wanted = domainFilter();

for (const domain of [".google.com", "accounts.google.fr", ".google.co.uk", ".google.com.au", ".youtube.com", "google.de"]) {
  test(`the default filter takes ${domain}`, () => assert.ok(wanted.test(domain)));
}

for (const domain of ["google.com.evil.example", "notgoogle.com", "google.example.org", ".youtube.com.evil.example"]) {
  test(`the default filter leaves ${domain}`, () => assert.ok(!wanted.test(domain)));
}

test("a pattern given on the command line replaces the default", () => {
  assert.ok(domainFilter("(^|\\.)example\\.org$").test("www.example.org"));
  assert.ok(!domainFilter("(^|\\.)example\\.org$").test(".google.com"));
});
