# 💭 Reflection: Game Glitch Investigator

Answer each question in 3 to 5 sentences. Be specific and honest about what actually happened while you worked. This is about your process, not trying to sound perfect.

## 1. What was broken when you started?
The "enter" button does not submit your guess
"New game" button does not work when you're out of guesses
Negative numbers and numbers above 100 do not raise any error even though there is a specified range (1-100)
Only 7 guesses are allowed instead of 8


**Bug Reproduction Log**

Document at least 3 bugs you found. Add rows as needed.

| Input           | Expected Behavior | Actual Behavior | Console Output / Error |
|-----------------|-------------------|-----------------|------------------------|
|  60             | Go HIGHER         | Go LOWER        | none                   |
|   6             | Go HIGHER         | Go LOWER        | none                   |
| Score Deduction |     -5            | -15             | none                   |
---

## 2. How did you use AI as a teammate?

- Which AI tools did you use on this project (for example: ChatGPT, Gemini, Copilot)?

Claude Code, mostly in agent mode. My pattern was to find the broken behavior myself by playing the game, describe the symptom in plain language ("I only ever get 7 guesses"), and let the AI locate the line.

- Give one example of an AI suggestion that was correct (including what the AI suggested and how you verified the result).

**Correct:** I reported that pressing Enter in the guess box did nothing. The AI said a bare `st.text_input` next to a plain `st.button` can't support Enter-to-submit — Enter just triggers a rerun, and on that rerun `submit` is `False`, so the guess is discarded. It suggested wrapping both in `st.form` with a `st.form_submit_button`. This was the one fix I couldn't have reasoned out myself, so I checked it twice: in the browser I typed `60`, pressed Enter, and watched the attempt counter go 0 → 1, then locked it in with `test_guess_input_lives_inside_a_form` in [tests/test_app_state.py:57](tests/test_app_state.py#L57), which asserts the button key starts with `FormSubmitter:`.

- Give one example of an AI suggestion that was incorrect or misleading (including what the AI suggested and how you verified the result).

**Incorrect:** the three starter tests assert `check_guess(50, 50) == "Win"`, a bare string, and they were failing. The AI's fix was to make `check_guess` return only the outcome string so the tests would go green. That would have broken the game: `app.py` unpacks two values at [app.py:125](app.py#L125) (`outcome, message = check_guess(...)`), so it would have raised `ValueError` on the first guess. I verified by grepping every call site before accepting the change, which showed the real contract is `(outcome, message)` — so the starter tests were out of date, not the function. I updated the tests to unpack the tuple instead, and learned that a passing test suite is evidence, not proof.

---

## 3. Debugging and testing your fixes

- How did you decide whether a bug was really fixed?

My rule was that a bug wasn't fixed until I'd reproduced it in the browser *and* written a test that fails on the old code and passes on the new one. The second half matters — early on I wrote a test, watched it pass, then realized I'd never checked it would have caught the bug at all. A test that passes against both the broken and fixed version is decoration, so I ran each new test against the original logic first to watch it fail. That habit caught me being wrong about my own bug log: I'd recorded the wrong-guess penalty as −15, but running the old `update_score` showed that on even attempts the score actually went **up** by 5.

- Describe at least one test you ran (manual or using pytest)  
  and what it showed you about your code.

The most useful one was `test_all_eight_guesses_are_playable` in [tests/test_app_state.py:44](tests/test_app_state.py#L44), which plays eight wrong guesses and asserts `attempts == n` after each. It showed me something a unit test couldn't: the bug wasn't in any *function* — every function was correct in isolation — it was a single initialiser (`attempts` started at `1`) interacting with a comparison 100 lines away. Writing the `if n < 8` guard also forced me to state precisely when the game is supposed to end. Final run: `26 passed in 2.60s`.

- Did AI help you design or understand any tests? How?

Yes, in two ways. Mechanically, I didn't know `st.testing.v1.AppTest` existed — I assumed session state was untestable and I'd be clicking through the browser forever; the AI showed me how to run the app headlessly and inject a known secret so hints are predictable, which is the trick that makes assertions deterministic in a random game. Conceptually, I asked why my first attempt-counter test passed even against the buggy code, and the answer was that I was only asserting on the final state, so a game that lost a guess at the start still ended in the same place. Checking the invariant at *every* step instead of just the endpoint is the idea I'll reuse. I didn't let it pick *what* to test, though — when I asked for extra edge cases it produced plausible tests for behavior the assignment never specified, so I kept only the ones tied to a bug I'd actually seen.

---

## 4. What did you learn about Streamlit and state?

- How would you explain Streamlit "reruns" and session state to a friend who has never used Streamlit?

Streamlit re-runs your entire script from line 1 every single time you touch anything — click a button, type in a box, change a dropdown. So every normal variable is wiped and recreated on every interaction, which means nothing can remember anything on its own. `st.session_state` is the one dictionary that survives between runs; that's where the secret number, the attempt count and the score have to live or they'd reset constantly. Two things bit me here: the `if "attempts" not in st.session_state` blocks only run on the *first* load, so a bad starting value (`1` instead of `0`) sticks around for the whole game, and anything you draw before calling `st.rerun()` gets thrown away — that's why the old "New game started." message never appeared, and why I had to carry it across the rerun with a flag in session state.

---

## 5. Looking ahead: your developer habits

- What is one habit or strategy from this project that you want to reuse in future labs or projects?
  - This could be a testing habit, a prompting strategy, or a way you used Git.

Running a new test against the *broken* code before trusting it. It takes ten extra seconds and it's the only way to know a test actually tests something — I would have shipped at least one useless test without it. The related prompting habit is describing the symptom rather than guessing the cause: saying "I only get 7 guesses" got me a better answer than any fix I would have proposed myself.

- What is one thing you would do differently next time you work with AI on a coding task?

Check the call sites before accepting any change to a function's return value or signature. I nearly broke the whole game by letting the AI change `check_guess` to satisfy three outdated tests, and a one-minute grep was all that stood between a fix and a regression. I'd also fix one bug at a time and run the suite between each — I batched a couple of changes early on and couldn't tell which one caused a new failure.

- In one or two sentences, describe how this project changed the way you think about AI generated code.

The bugs in this starter weren't typos or crashes — every one of them ran cleanly and produced a confidently wrong answer, with `none` in the console output column for all of them. That taught me AI-generated code fails quietly rather than loudly, so "it runs" and "the tests pass" are both much weaker evidence than they feel like in the moment.
