// The Rust root tested from TypeScript: `nsh test` runs this file in a
// headless runner it builds with the crate, and `open(".")` starts the root
// (`nsh.json` "root").
import { expect, open, test } from "nsh/test";

test("presses a focused button and updates state", async () => {
  const app = await open(".");
  expect(app.texts()).toContain("NSH D-pad probe");
  expect(app.texts()).toContain("Presses: 0  ·  Last: A1");
  await app.press("A1");
  expect(app.texts()).toContain("Presses: 1  ·  Last: A1");
  await app.press("B2");
  expect(app.texts()).toContain("Presses: 2  ·  Last: B2");
});
