# 🎮 Game Glitch Investigator: The Impossible Guesser

## 🚨 The Situation

You asked an AI to build a simple "Number Guessing Game" using Streamlit.
It wrote the code, ran away, and now the game is unplayable. 

- You can't win.
- The hints lie to you.
- The secret number seems to have commitment issues.

## 🛠️ Setup

1. Install dependencies: `pip install -r requirements.txt`
2. Run the broken app: `python -m streamlit run app.py`

## 🕵️‍♂️ Your Mission

1. **Play the game.** Open the "Developer Debug Info" tab in the app to see the secret number. Try to win.
2. **Find the State Bug.** Why does the secret number change every time you click "Submit"? Ask ChatGPT: *"How do I keep a variable from resetting in Streamlit when I click a button?"*
3. **Fix the Logic.** The hints ("Higher/Lower") are wrong. Fix them.
4. **Refactor & Test.** - Move the logic into `logic_utils.py`.
   - Run `pytest` in your terminal.
   - Keep fixing until all tests pass!

## 📝 Document Your Experience

- [x] Describe the game's purpose.
- [x] Detail which bugs you found.
- [x] Explain what fixes you applied.

### The game's purpose

Glitchy Guesser is a number-guessing game built with Streamlit. The app picks a
secret number inside a range set by the difficulty (Easy 1–20, Normal 1–100,
Hard 1–50) and the player has a fixed number of attempts to find it — 6, 8 and 5
respectively. After each guess the game says whether to go higher or lower, and
the score drops 5 points per wrong guess, with a win paying out more the fewer
attempts it took. A "Developer Debug Info" expander shows the secret and the
current session state, which is what makes the app useful as a debugging
exercise.

### Bugs found

All seven were **silent** — none of them raised an exception or printed anything
to the console. The game ran cleanly and gave confidently wrong answers.

| # | Bug | Symptom |
|---|-----|---------|
| 1 | Hint direction reversed | Guessing 60 against a secret of 50 said "Go HIGHER" |
| 2 | Score went up on wrong guesses | On even-numbered attempts, `"Too High"` **added** 5 points instead of subtracting 5 |
| 3 | Attempt counter off by one | `attempts` was initialised to `1`, so Normal advertised 8 guesses but granted 7 |
| 4 | Secret stringified on even turns | `app.py` cast the secret to `str` on every even attempt, so `check_guess` compared `"6" > "50"` lexically |
| 5 | "New Game" button did nothing | It reset only `attempts` and `secret`; `status` stayed `"lost"`, so the guard below `st.stop()`ed the script on the next rerun |
| 6 | No range validation | `-7` and `250` were accepted as real guesses against a 1–100 secret |
| 7 | Enter key did not submit | A bare `st.text_input` beside a plain `st.button` — Enter only triggered a rerun, and `submit` was `False` |

### Fixes applied

The four logic functions were first refactored out of `app.py` into
`logic_utils.py` so they could be unit tested without starting a web server.
Then:

- **Bugs 1 & 4** — `check_guess` now coerces both arguments with `int()` and
  returns the correct direction. The old `except TypeError` branch that fell
  back to string comparison was deleted rather than patched, since comparing
  numbers as text can only ever produce wrong answers silently.
- **Bug 2** — the `"Too High"` and `"Too Low"` branches in `update_score` were
  collapsed into one flat `-5`; there was no rule anywhere saying they should
  score differently.
- **Bug 3** — `attempts` now starts at `0`. I fixed the initialiser rather than
  the `>=` comparison further down, because "guesses actually made" is the
  meaning the rest of the file already assumes.
- **Bug 5** — the New Game handler now resets `status`, `score` and `history`
  too, and rolls the new secret inside the *current difficulty's* range instead
  of always 1–100. The confirmation message is carried across the rerun with a
  one-shot flag, because anything drawn before `st.rerun()` is discarded.
- **Bug 6** — `parse_guess` takes optional `low`/`high` bounds and rejects
  anything outside them. The attempt counter was also moved into the success
  branch, so a rejected guess no longer costs a turn.
- **Bug 7** — the input and its button moved inside `st.form` with a
  `st.form_submit_button`, which is what wires Enter to submission.

Each fix is marked in the source with a `# FIX:` comment explaining how the AI
and I split the work on it.

## 📸 Demo Walkthrough

A step-by-step record of one full game on the fixed app, so a reader can follow
the behavior end to end without running it. Difficulty is **Normal** (range
1–100, 8 attempts) and the secret is **50**, read from the Developer Debug Info
expander. The values below were captured by driving the real app.

| Step | Action | What the game does | Attempts used | Score |
|------|--------|--------------------|---------------|-------|
| 1 | App loads | Shows "Guess a number between 1 and 100. Attempts left: 8" | 0 | 0 |
| 2 | Enter `250`, press **Enter** | Rejected: "Guess must be between 1 and 100." No attempt is charged. | 0 | 0 |
| 3 | Enter `abc` | Rejected: "That is not a number." Still no attempt charged. | 0 | 0 |
| 4 | Enter `40` | Hint: "📈 Go HIGHER!" | 1 | −5 |
| 5 | Enter `70` | Hint: "📉 Go LOWER!" | 2 | −10 |
| 6 | Enter `55` | Hint: "📉 Go LOWER!" | 3 | −15 |
| 7 | Enter `50` | 🎉 Correct! Balloons, and "You won! The secret was 50. Final score: 35" | 4 | **35** |
| 8 | Click **New Game 🔁** | "New game started." appears, a fresh secret is rolled inside 1–100, and attempts, score and history all reset to 0 / 0 / empty | 0 | 0 |

Numbered, in prose:

1. The player loads the app on Normal difficulty and is told the range is 1–100
   with 8 attempts available.
2. A guess of `250` is **rejected** with a range error and does *not* consume an
   attempt — before the fix this was silently accepted and burned a turn.
3. A guess of `40` returns **"Go HIGHER"**, which is correct for a secret of 50.
   Before the fix the hints pointed the wrong way.
4. A guess of `70` returns **"Go LOWER"**, and `55` also returns "Go LOWER" —
   the direction stays correct on *every* attempt, including even-numbered ones,
   which used to compare the guess against the secret as text.
5. The score decreases by exactly 5 after each wrong guess (0 → −5 → −10 → −15),
   never increasing.
6. A guess of `50` wins: balloons fire, the win pays `100 − 10 × (4 + 1) = 50`
   points, and the final score settles at −15 + 50 = **35**.
7. Clicking **New Game 🔁** produces a playable game again — the confirmation
   message is visible, and the game does not get stuck on the "Game over"
   screen the way it did before the fix.
8. Every guess above was submitted by pressing **Enter**, not by clicking the
   button, confirming the form fix.

**Known remaining issue:** the "Attempts left" line is drawn near the top of the
script, before the submit handler runs, so on the run that processes a guess it
still shows the count from *before* that guess. The underlying `attempts` value
in session state is always correct (verified in the table above and in
`test_all_eight_guesses_are_playable`); only the on-screen caption lags by one
interaction. Moving the `st.info(...)` call below the submit block, or writing
it into an `st.empty()` placeholder after the guess is processed, would fix it.

**Screenshot** *(optional)*: <!-- Insert a screenshot of your fixed, winning game here -->

## 🧪 Test Results

**Challenge 1: Advanced Edge-Case Testing** — 26 tests across two files. The 13
in `tests/test_game_logic.py` cover the pure logic (hint direction, scoring,
range validation, non-numeric and blank input, difficulty boundaries). The 13 in
`tests/test_app_state.py` use `streamlit.testing.v1.AppTest` to drive the app
headlessly and cover the bugs that only exist in session state — the attempt
off-by-one, the New Game reset, and the form wiring — which unit tests on
`logic_utils.py` cannot reach.

```
$ python -m pytest tests/ -v

============================= test session starts ==============================
platform linux -- Python 3.11.2, pytest-9.1.1, pluggy-1.6.0 -- ./.venv/bin/python
cachedir: .pytest_cache
rootdir: .
plugins: anyio-4.15.1
collecting ... collected 26 items

tests/test_app_state.py::test_fresh_game_starts_with_zero_attempts PASSED [  3%]
tests/test_app_state.py::test_normal_difficulty_advertises_all_eight_attempts PASSED [  7%]
tests/test_app_state.py::test_all_eight_guesses_are_playable PASSED      [ 11%]
tests/test_app_state.py::test_guess_input_lives_inside_a_form PASSED     [ 15%]
tests/test_app_state.py::test_submitting_the_form_registers_the_guess PASSED [ 19%]
tests/test_app_state.py::test_new_game_revives_a_lost_game PASSED        [ 23%]
tests/test_app_state.py::test_new_game_is_playable_again_after_a_loss PASSED [ 26%]
tests/test_app_state.py::test_new_game_reports_itself_to_the_player PASSED [ 30%]
tests/test_app_state.py::test_new_game_rolls_the_secret_inside_the_difficulty_range PASSED [ 34%]
tests/test_app_state.py::test_hints_stay_correct_on_every_attempt PASSED [ 38%]
tests/test_app_state.py::test_out_of_range_guess_is_rejected_without_costing_an_attempt PASSED [ 42%]
tests/test_app_state.py::test_typo_does_not_cost_an_attempt PASSED       [ 46%]
tests/test_app_state.py::test_easy_difficulty_prompt_matches_its_real_range PASSED [ 50%]
tests/test_game_logic.py::test_winning_guess PASSED                      [ 53%]
tests/test_game_logic.py::test_guess_too_high PASSED                     [ 57%]
tests/test_game_logic.py::test_guess_too_low PASSED                      [ 61%]
tests/test_game_logic.py::test_too_high_tells_player_to_go_lower PASSED  [ 65%]
tests/test_game_logic.py::test_too_low_tells_player_to_go_higher PASSED  [ 69%]
tests/test_game_logic.py::test_string_secret_still_compares_numerically PASSED [ 73%]
tests/test_game_logic.py::test_wrong_guess_always_costs_five PASSED      [ 76%]
tests/test_game_logic.py::test_score_falls_steadily_across_a_losing_game PASSED [ 80%]
tests/test_game_logic.py::test_guess_below_range_is_rejected PASSED      [ 84%]
tests/test_game_logic.py::test_guess_above_range_is_rejected PASSED      [ 88%]
tests/test_game_logic.py::test_range_boundaries_are_allowed PASSED       [ 92%]
tests/test_game_logic.py::test_easy_range_is_narrower PASSED             [ 96%]
tests/test_game_logic.py::test_non_numbers_and_blanks_still_rejected PASSED [100%]

============================== 26 passed in 2.54s ==============================
```

Edge cases specifically covered: range boundaries (`1` and `100` are valid,
`0` and `101` are not), negative input, out-of-range input not costing an
attempt, non-numeric and empty and `None` input, a difficulty-specific range
(`50` is valid on Normal but rejected on Easy), a string secret still comparing
numerically, the 8th guess being the one that ends the game rather than the 7th,
and New Game rolling the secret inside the difficulty range across 15
consecutive resets.

## 🚀 Stretch Features

- [ ] [If you choose to complete Challenge 4, describe the Enhanced UI changes here — a screenshot is optional]
