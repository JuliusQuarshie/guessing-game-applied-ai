from logic_utils import check_guess, parse_guess, update_score

# check_guess returns a tuple: (outcome, message). app.py needs the message to
# render the hint, so the tuple stays and the tests unpack it.


# ---------------------------------------------------------------- starter tests

def test_winning_guess():
    # If the secret is 50 and guess is 50, it should be a win
    outcome, _ = check_guess(50, 50)
    assert outcome == "Win"


def test_guess_too_high():
    # If secret is 50 and guess is 60, hint should be "Too High"
    outcome, _ = check_guess(60, 50)
    assert outcome == "Too High"


def test_guess_too_low():
    # If secret is 50 and guess is 40, hint should be "Too Low"
    outcome, _ = check_guess(40, 50)
    assert outcome == "Too Low"


# ------------------------------------------- bug 1: hint pointed the wrong way

def test_too_high_tells_player_to_go_lower():
    # The original bug: guessing above the secret said "Go HIGHER".
    _, message = check_guess(60, 50)
    assert "LOWER" in message


def test_too_low_tells_player_to_go_higher():
    _, message = check_guess(40, 50)
    assert "HIGHER" in message


# ------------------------------- bug 4: secret arrived as a str on even turns

def test_string_secret_still_compares_numerically():
    # "6" > "50" is True in string order, which is what made a guess of 6
    # against a secret of 50 report "Too High".
    assert check_guess(6, "50")[0] == "Too Low"
    assert check_guess(60, "50")[0] == "Too High"


# --------------------------------------- bug 2: wrong guesses must cost 5 each

def test_wrong_guess_always_costs_five():
    # "Too High" used to ADD 5 on even attempt numbers.
    assert update_score(100, "Too High", 2) == 95
    assert update_score(100, "Too High", 3) == 95
    assert update_score(100, "Too Low", 2) == 95


def test_score_falls_steadily_across_a_losing_game():
    score = 0
    for attempt in range(1, 5):
        score = update_score(score, "Too High", attempt)
    assert score == -20


# ------------------------------------- bug 6: out-of-range guesses were valid

def test_guess_below_range_is_rejected():
    ok, value, error = parse_guess("-7", 1, 100)
    assert ok is False
    assert value is None
    assert "between 1 and 100" in error


def test_guess_above_range_is_rejected():
    ok, _, error = parse_guess("250", 1, 100)
    assert ok is False
    assert "between 1 and 100" in error


def test_range_boundaries_are_allowed():
    assert parse_guess("1", 1, 100) == (True, 1, None)
    assert parse_guess("100", 1, 100) == (True, 100, None)


def test_easy_range_is_narrower():
    # Easy is 1..20, so 50 is a valid Normal guess but not a valid Easy one.
    assert parse_guess("50", 1, 100)[0] is True
    assert parse_guess("50", 1, 20)[0] is False


def test_non_numbers_and_blanks_still_rejected():
    assert parse_guess("abc", 1, 100)[2] == "That is not a number."
    assert parse_guess("", 1, 100)[2] == "Enter a guess."
    assert parse_guess(None, 1, 100)[2] == "Enter a guess."
