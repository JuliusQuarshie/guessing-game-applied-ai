import random
import streamlit as st

from logic_utils import (
    check_guess,
    get_range_for_difficulty,
    parse_guess,
    update_score,
)

st.set_page_config(page_title="Glitchy Guesser", page_icon="🎮")

st.title("🎮 Game Glitch Investigator")
st.caption("An AI-generated guessing game. Something is off.")

st.sidebar.header("Settings")

difficulty = st.sidebar.selectbox(
    "Difficulty",
    ["Easy", "Normal", "Hard"],
    index=1,
)

attempt_limit_map = {
    "Easy": 6,
    "Normal": 8,
    "Hard": 5,
}
attempt_limit = attempt_limit_map[difficulty]

low, high = get_range_for_difficulty(difficulty)

st.sidebar.caption(f"Range: {low} to {high}")
st.sidebar.caption(f"Attempts allowed: {attempt_limit}")

if "secret" not in st.session_state:
    st.session_state.secret = random.randint(low, high)

if "attempts" not in st.session_state:
    # FIXED (bug 3): this was 1, so the player started the game already down a
    # guess -- Normal advertised 8 attempts but only ever granted 7. `attempts`
    # counts guesses actually made, so a fresh game starts at 0.
    # FIX: I counted the guesses by hand in the browser and reported "I only
    # get 7" to the AI. It located the initialiser; I chose to fix the
    # initialiser rather than change the >= comparison further down, because
    # "attempts made" is the meaning the rest of the file already assumes.
    st.session_state.attempts = 0

if "score" not in st.session_state:
    st.session_state.score = 0

if "status" not in st.session_state:
    st.session_state.status = "playing"

if "history" not in st.session_state:
    st.session_state.history = []

st.subheader("Make a guess")

st.info(
    f"Guess a number between {low} and {high}. "
    f"Attempts left: {attempt_limit - st.session_state.attempts}"
)

with st.expander("Developer Debug Info"):
    st.write("Secret:", st.session_state.secret)
    st.write("Attempts:", st.session_state.attempts)
    st.write("Score:", st.session_state.score)
    st.write("Difficulty:", difficulty)
    st.write("History:", st.session_state.history)

# FIXED (bug 7): a bare text_input next to a plain st.button meant pressing
# Enter only triggered a rerun -- `submit` was False, so the guess vanished.
# Inside st.form, Enter in the text box fires the form's submit button.
# FIX: Refactored into st.form on the AI's suggestion (agent mode). This was
# the one suggestion I could not have written myself -- I did not know Enter
# only works with a form submit button -- so I verified it in the browser AND
# with an AppTest before trusting it.
with st.form("guess_form", clear_on_submit=True):
    raw_guess = st.text_input(
        "Enter your guess:",
        key=f"guess_input_{difficulty}",
    )
    submit = st.form_submit_button("Submit Guess 🚀")

col2, col3 = st.columns(2)
with col2:
    new_game = st.button("New Game 🔁")
with col3:
    show_hint = st.checkbox("Show hint", value=True)

if new_game:
    # FIXED (bug 5): only `attempts` and `secret` were reset. `status` stayed
    # "lost", so the guard below st.stop()ed the script on the very next rerun
    # and the button looked dead. Score and history leaked across games too,
    # and the secret was always rolled 1..100 regardless of difficulty.
    # FIX: the AI's first pass only reset `status`. I asked "what else is in
    # session_state?", compared this block against the initialisers above, and
    # we added score, history and the difficulty-aware secret roll.
    st.session_state.attempts = 0
    st.session_state.secret = random.randint(low, high)
    st.session_state.score = 0
    st.session_state.status = "playing"
    st.session_state.history = []
    st.session_state.new_game_started = True
    st.rerun()

# The old st.success() sat directly before st.rerun(), so it was wiped out
# before it could render. Carry the notice across the rerun instead.
# FIX: the AI explained the rerun lifecycle here -- anything drawn before
# st.rerun() is thrown away, so a one-shot flag in session_state is the way to
# show a message that survives into the next run.
if st.session_state.pop("new_game_started", False):
    st.success("New game started.")

if st.session_state.status != "playing":
    if st.session_state.status == "won":
        st.success("You already won. Start a new game to play again.")
    else:
        st.error("Game over. Start a new game to try again.")
    st.stop()

if submit:
    ok, guess_int, err = parse_guess(raw_guess, low, high)

    if not ok:
        # Parse failures no longer cost an attempt. The counter used to be
        # bumped before parsing, so a typo or an out-of-range number burned a
        # turn without ever being compared against the secret.
        # FIX: moving the increment into the `else` branch was my call after
        # the AI added range validation -- rejecting a guess and still charging
        # the player for it would have been a new bug introduced by our fix.
        st.session_state.history.append(raw_guess)
        st.error(err)
    else:
        st.session_state.attempts += 1
        st.session_state.history.append(guess_int)

        # FIXED (bug 4): every even attempt used to stringify the secret, which
        # pushed check_guess into comparing "6" > "50" lexically. Just pass the
        # int through.
        # FIX: found by asking the AI to explain why the hint was only wrong on
        # some turns. Deleting the if/else here was mine; hardening check_guess
        # with int() was the AI's, and we kept both as belt and braces.
        outcome, message = check_guess(guess_int, st.session_state.secret)

        if show_hint:
            st.warning(message)

        st.session_state.score = update_score(
            current_score=st.session_state.score,
            outcome=outcome,
            attempt_number=st.session_state.attempts,
        )

        if outcome == "Win":
            st.balloons()
            st.session_state.status = "won"
            st.success(
                f"You won! The secret was {st.session_state.secret}. "
                f"Final score: {st.session_state.score}"
            )
        else:
            if st.session_state.attempts >= attempt_limit:
                st.session_state.status = "lost"
                st.error(
                    f"Out of attempts! "
                    f"The secret was {st.session_state.secret}. "
                    f"Score: {st.session_state.score}"
                )

st.divider()
st.caption("Built by an AI that claims this code is production-ready.")
