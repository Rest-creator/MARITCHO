---
name: diagnosing-bugs
description: Find the cause of a bug in Maritcho before changing code. Use when something is broken, failing, throwing or slow, or a fix didn't hold.
---

# Diagnosing bugs

Shortened for Maritcho from `diagnosing-bugs` in https://github.com/mattpocock/skills (MIT, see LICENSE).

1. **Get a failing command first.** One command that fails on this exact bug, gives the same answer
   each time and takes seconds. Prefer a test in `backend/tests/` or next to the web component, then
   an HTTP request, then a Playwright script. Don't build theories before you have it. For a bug that
   comes and goes, repeat or overlap the request until it fails often.
2. **Make it smaller.** Remove one input or step at a time until everything left is needed.
3. **Write 3 to 5 possible causes, most likely first.** Each must predict something:
   "If X is the cause, changing Y makes it stop."
4. **Test one prediction at a time.** Mark temporary logs with one tag such as `[DEBUG-a4f2]`.
   For slowness, measure before changing anything.
5. **Turn the small case into a test, watch it fail, then fix.** If no test can reach the real bug, say so.
6. **Clean up.** Rerun the original case, remove tagged logs, and put the real cause in the commit message.

Never show secrets, phone numbers or ID photos in output. Write `<REDACTED>`.
If you can't make it fail, list what you tried and ask for what's missing.
