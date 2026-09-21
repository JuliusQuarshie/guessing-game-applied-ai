"""Pure game logic for Glitchy Guesser.

Nothing in here imports Streamlit. That is the point of the split: these
functions can be called from a test without spinning up a web app.

# FIX: Refactored the four logic functions out of app.py into this module
# using Claude Code in agent mode. I asked for the split so the logic could be
# unit tested; I reviewed each moved function line by line afterwards, which is
# how I caught that the bugs came along with the move and still needed fixing.
"""


def get_range_for_difficulty(difficulty: str):
    """Return (low, high) inclusive range for a given difficulty."""
    if difficulty == "Easy":
        return 1, 20
    if difficulty == "Normal":
        return 1, 100
    if difficulty == "Hard":
        return 1, 50
    return 1, 100


def parse_guess(raw: str, low: int = None, high: int = None):
    """
    Parse user input into an int guess.

    Returns: (ok: bool, guess_int: int | None, error_message: str | None)

    When `low` and `high` are supplied the guess must fall inside that
    inclusive range, otherwise it is rejected with an error message.
    """
    if raw is None:
        return False, None, "Enter a guess."

    raw = raw.strip()

    if raw == "":
        return False, None, "Enter a guess."

    try:
        if "." in raw:
            value = int(float(raw))
        else:
            value = int(raw)
    except Exception:
        return False, None, "That is not a number."

    # FIXED (bug 6): out-of-range guesses used to sail through, so -7 and 250
    # counted as real attempts against a 1..100 secret.
    # FIX: I spotted this one by playing the game; the AI then added the
    # optional low/high parameters so the range travels with the difficulty
    # instead of being hard-coded to 1..100.
    if low is not None and value < low:
        return False, None, f"Guess must be between {low} and {high}."
    if high is not None and value > high:
        return False, None, f"Guess must be between {low} and {high}."

    return True, value, None


def check_guess(guess, secret):
    """
    Compare guess to secret and return (outcome, message).

    outcome examples: "Win", "Too High", "Too Low"
    """
    # Compare as numbers no matter what the caller passed in. The old version
    # fell back to comparing strings on TypeError, so "6" > "50" read as
    # "Too High" -- that is why guessing 6 against 50 told you to go LOWER.
    # FIX: paired with the AI here. It explained why the except TypeError
    # branch silently produced wrong answers instead of crashing; I decided to
    # delete the branch outright rather than patch it.
    guess = int(guess)
    secret = int(secret)

    if guess == secret:
        return "Win", "🎉 Correct!"

    # FIXED (bug 1): the hint told the player to move in the same direction as
    # their error. A guess ABOVE the secret must send them LOWER, not higher.
    # FIX: I found this by playing; the AI wrote the two regression tests that
    # assert on the message text, not just the outcome label.
    if guess > secret:
        return "Too High", "📉 Go LOWER!"
    return "Too Low", "📈 Go HIGHER!"


def update_score(current_score: int, outcome: str, attempt_number: int):
    """Update score based on outcome and attempt number."""
    if outcome == "Win":
        points = 100 - 10 * (attempt_number + 1)
        if points < 10:
            points = 10
        return current_score + points

    # FIXED (bug 2): a wrong guess costs a flat 5 points. "Too High" used to
    # ADD 5 on even attempt numbers, so the score went UP on those turns.
    # FIX: collapsed the two outcome branches into one with the AI after we
    # confirmed there was no rule anywhere saying "Too High" should score
    # differently from "Too Low".
    if outcome in ("Too High", "Too Low"):
        return current_score - 5

    return current_score
