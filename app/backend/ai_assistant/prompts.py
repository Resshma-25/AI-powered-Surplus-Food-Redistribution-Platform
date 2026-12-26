# Keep names, questions, locations and raw records out of external prompts.
OPENINGS = {
    "impact": ["Here’s the monthly meal count.", "Here’s the latest impact summary."],
    "expiry": ["Let’s check the next pickup deadlines.", "Here’s your pickup window."],
    "matching": ["Let’s look at NGO capacity and location.", "Here’s what the matching tool found."],
    "nearby": ["Let’s check the area around your NGO.", "Here’s the local search result."],
    "volunteers": ["Let’s check pickup coverage.", "Here’s the volunteer search result."],
}


def prompt(intent, has_rows):
    return (f"Write a concise FoodRescue chat response about {intent}. "
            f"Supporting records follow: {has_rows}. Choose the most natural opening from "
            f"{OPENINGS[intent]} and follow it with the literal placeholder {{result}}. "
            "Return the opening and placeholder only.")
