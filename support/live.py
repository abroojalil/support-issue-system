"""Optional live mode: send the same masked prompts to the Claude API.

Only this file needs the 'anthropic' package and an API key. The answers are checked like
the saved ones, kept in output/live/ and never used in the management report, because
nobody has reviewed them.
"""
import json
import os

from support import ai_checks, pipeline

MODEL = "claude-opus-5-6"
FOLDER = "output/live"
SELECTED_FOR_REPLY = ["T01", "T03", "T04", "T08", "T11", "T17", "T19", "T23"]


class LiveError(Exception):
    """The AI service could not give a usable answer."""


def build_prompt(name, rows):
    """Put the masked complaints into a prompt template."""
    if name.startswith("replies"):
        chosen = []
        for row in rows:
            if row["ticket"] in SELECTED_FOR_REPLY:
                chosen.append(row)
        rows = chosen
    lines = []
    for row in rows:
        lines.append(json.dumps(row))
    with open(f"prompts/templates/{name}.txt", encoding="utf-8") as file:
        template = file.read()
    return template.replace("{complaints}", "\n".join(lines))


def ask_claude(prompt):
    """Send one prompt and return the answer text."""
    try:
        import anthropic
    except ImportError:
        raise LiveError("Live mode needs one package: pip install anthropic")
    try:
        client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from your computer
        with client.beta.messages.stream(
            model=MODEL,
            max_tokens=32000,
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # if the model declines, the service tries another
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            message = stream.get_final_message()
    except anthropic.AuthenticationError:
        raise LiveError("The API key was rejected. Check ANTHROPIC_API_KEY.")
    except anthropic.RateLimitError:
        raise LiveError("Too many requests. Wait a minute and try again.")
    except anthropic.APIConnectionError:
        raise LiveError("Could not reach the API. Check the internet connection.")
    except anthropic.APIStatusError as error:
        raise LiveError(f"The API returned error {error.status_code}: {error.message}")
    except (anthropic.AnthropicError, TypeError) as error:
        # the SDK raises TypeError when it finds no key at all
        raise LiveError(f"Could not call the API. Is ANTHROPIC_API_KEY set? ({error})")
    if message.stop_reason != "end_turn":
        raise LiveError(f"The answer is incomplete (stop reason: {message.stop_reason}).")
    text = ""
    for block in message.content:
        if block.type == "text":
            text += block.text
    return text


def get_answer(name, rows, ask, folder):
    """Ask, save the answer unchanged, and read the JSON out of it."""
    text = ask(build_prompt(name, rows))
    path = os.path.join(folder, f"{name.split('_v')[0]}.json")
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
    return ai_checks.load_answer(path)


def stop_if(problems):
    if problems:
        raise ai_checks.AIOutputError("Live AI answer failed checks: " + "; ".join(problems))


def run(result, ask=ask_claude, folder=FOLDER):
    """Make the three calls, check every answer and return a readable comparison."""
    rows = result["ai_rows"]
    os.makedirs(folder, exist_ok=True)
    try:
        items = get_answer("classify_v2", rows, ask, folder)["complaints"]
        stop_if(ai_checks.check_classification(items, rows))
        insights = get_answer("insights", rows, ask, folder)
        stop_if(ai_checks.check_ticket_references(insights, rows))
        replies = get_answer("replies_v2", rows, ask, folder)["replies"]
        answered = sorted(reply["ticket"] for reply in replies)
        if answered != SELECTED_FOR_REPLY:
            stop_if([f"replies are for tickets {answered}, not the selected ones"])

        live_answers = pipeline.by_ticket(items)
        saved = pipeline.by_ticket(
            ai_checks.load_answer("ai_outputs/classify_v2_run1.json")["complaints"])
        same = pipeline.consistency(saved, live_answers, rows)

        lines = ["LIVE AI RESULTS (NOT reviewed, not used in the report)",
                 f"Compared with the saved answers: same category for "
                 f"{same['agreed']['category']}, same priority for {same['agreed']['priority']} "
                 f"of {same['total']} complaints."]
        for difference in same["differences"]:
            lines.append(f"  saved / live: {difference}")
        lines.append("\nPriority differences between Python and the live AI:")
        for row in result["comparison"]:
            ai_priority = live_answers[row["ticket"]]["priority"]
            if row["python_priority"] != ai_priority:
                lines.append(f"  {row['customer_id']}: Python {row['python_priority']}, "
                             f"AI {ai_priority}")
        lines.append("\nDraft replies. A person must check each one before sending:")
        complaints = pipeline.by_ticket(rows)
        for reply in replies:
            ticket = reply["ticket"]
            flags = ai_checks.check_reply(reply["reply"], complaints[ticket]["complaint"])
            lines.append(f"\n{ticket} ({result['key'][ticket]}) "
                         f"flags: {'; '.join(flags) or 'none'}\n{reply['reply']}")
    except (KeyError, TypeError, AttributeError) as error:
        raise ai_checks.AIOutputError(f"Live AI answer is not in the expected form: {error!r}")
    lines.append(f"\nRaw answers saved in {folder}/")
    return "\n".join(lines)
