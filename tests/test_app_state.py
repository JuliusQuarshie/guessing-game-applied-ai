"""Streamlit session-state tests for the bugs that live in app.py.

These use st.testing.v1.AppTest, which runs app.py headlessly and lets us
inspect widgets and session_state between reruns.
"""

from streamlit.testing.v1 import AppTest

APP = "app.py"


def start(secret=50):
    """Boot the app with a known secret so hints are predictable."""
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["secret"] = secret
    at.run()
    return at


def guess(at, text):
    """Type into the form and submit it."""
    at.text_input[0].set_value(text)
    at.get("button")[0].click().run()
    return at


def new_game(at):
    at.get("button")[1].click().run()
    return at


# ----------------------------------------------- bug 3: attempt off-by-one

def test_fresh_game_starts_with_zero_attempts():
    at = start()
    assert at.session_state["attempts"] == 0


def test_normal_difficulty_advertises_all_eight_attempts():
    at = start()
    assert "Attempts left: 8" in at.info[0].value


def test_all_eight_guesses_are_playable():
    at = start(secret=50)
    for n, wrong in enumerate(["1", "2", "3", "4", "5", "6", "7", "8"], start=1):
        guess(at, wrong)
        assert at.session_state["attempts"] == n, f"lost a guess at attempt {n}"
        if n < 8:
            assert at.session_state["status"] == "playing"
    # The 8th wrong guess is what ends the game, not the 7th.
    assert at.session_state["status"] == "lost"


# --------------------------------------------- bug 7: form wiring for Enter

def test_guess_input_lives_inside_a_form():
    # A form submit button is what makes Enter-to-submit work. A plain
    # st.button cannot do it.
    at = start()
    assert at.get("button")[0].key.startswith("FormSubmitter:guess_form")


def test_submitting_the_form_registers_the_guess():
    at = start(secret=50)
    guess(at, "60")
    assert at.session_state["attempts"] == 1
    assert at.session_state["history"] == [60]


# ------------------------------------- bug 5: New Game after a loss / a win

def test_new_game_revives_a_lost_game():
    at = start(secret=50)
    for wrong in ["1", "2", "3", "4", "5", "6", "7", "8"]:
        guess(at, wrong)
    assert at.session_state["status"] == "lost"

    new_game(at)
    assert at.session_state["status"] == "playing"
    assert at.session_state["attempts"] == 0
    assert at.session_state["score"] == 0
    assert at.session_state["history"] == []


def test_new_game_is_playable_again_after_a_loss():
    at = start(secret=50)
    for wrong in ["1", "2", "3", "4", "5", "6", "7", "8"]:
        guess(at, wrong)
    new_game(at)

    at.session_state["secret"] = 50
    guess(at, "50")
    assert at.session_state["status"] == "won"


def test_new_game_reports_itself_to_the_player():
    # The old code called st.success() immediately before st.rerun(), so the
    # message was discarded before it could render.
    at = start()
    new_game(at)
    assert any("New game started" in s.value for s in at.success)


def test_new_game_rolls_the_secret_inside_the_difficulty_range():
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    at.selectbox[0].set_value("Easy").run()
    for _ in range(15):
        new_game(at)
        assert 1 <= at.session_state["secret"] <= 20


# ------------------------------------- bug 4: secret stringified on even turns

def test_hints_stay_correct_on_every_attempt():
    # The secret used to be cast to str on even attempts, so attempt 2 compared
    # "6" > "50" and told the player to go LOWER.
    at = start(secret=50)
    for n, low_guess in enumerate(["6", "7", "8", "9"], start=1):
        guess(at, low_guess)
        assert "HIGHER" in at.warning[0].value, f"wrong hint on attempt {n}"


# --------------------------- range validation must not silently cost a turn

def test_out_of_range_guess_is_rejected_without_costing_an_attempt():
    at = start()
    guess(at, "250")
    assert at.session_state["attempts"] == 0
    assert "between 1 and 100" in at.error[0].value


def test_typo_does_not_cost_an_attempt():
    at = start()
    guess(at, "abc")
    assert at.session_state["attempts"] == 0
    assert at.error[0].value == "That is not a number."


def test_easy_difficulty_prompt_matches_its_real_range():
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    at.selectbox[0].set_value("Easy").run()
    assert "between 1 and 20" in at.info[0].value
