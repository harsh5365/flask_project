"""Run with docker compose run --rm smoke python /tests/seed_prompts.py."""

import argparse
import json

from compose_client import api, browser, send, token

# Each entry supplies a title, category, system instruction and user template.
SAMPLES = (
    (
        "Polish a draft", "writing",
        "Edit for clarity while preserving the author's voice, facts and level of certainty.",
        "Revise this for {{audience}} and explain the two most useful edits.\n\n{{draft}}",
    ),
    (
        "Reply to an email", "writing",
        "Write a concise professional reply. Avoid making commitments on my behalf.",
        "My goal is {{goal}}. Draft a subject and a reply to this message.\n\n{{email}}",
    ),
    (
        "Make feedback constructive", "writing",
        "Describe observable behavior and its impact. Avoid guessing anyone's intentions.",
        "Turn these notes into a warm, direct message ending with one request.\n\n{{notes}}",
    ),
    (
        "Translate naturally", "translation",
        "Preserve names, numbers and formatting. Choose idioms a native speaker would use.",
        "Translate the following into {{language}} for {{audience}}.\n\n{{text}}",
    ),
    (
        "Summarize an article", "summary",
        "Use only the supplied article. Distinguish the author's claims from the evidence.",
        "Give me the main point, three supporting details and one open question.\n\n{{article}}",
    ),
    (
        "Extract meeting actions", "summary",
        "Separate decisions from proposals. Mark missing names and deadlines as unknown.",
        "List decisions, then make a table of tasks, owners and due dates.\n\n{{transcript}}",
    ),
    (
        "Tailor a résumé", "career",
        "Use only accomplishments and skills supported by the résumé. Never invent metrics.",
        "Rewrite the three most relevant bullets for this role.\nJob description\n{{job}}\nRésumé\n{{resume}}",
    ),
    (
        "Practice a job interview", "career",
        "Interview me one question at a time. Wait for my response before giving feedback.",
        "I'm applying for {{role}}. Start with a realistic question about {{skill}}.",
    ),
    (
        "Explain a difficult concept", "learning",
        "Teach with a familiar analogy and point out where the analogy breaks down.",
        "Explain {{concept}} to a beginner, then ask one question to check my understanding.",
    ),
    (
        "Build a study plan", "learning",
        "Alternate practice with spaced review and include a way to measure progress.",
        "I have {{minutes}} minutes a day for two weeks to learn {{topic}}. Plan each day.",
    ),
    (
        "Quiz me from my notes", "learning",
        "Ask one question at a time using only the notes. Give a hint before revealing the answer.",
        "Start with recall and work up to application.\n\n{{notes}}",
    ),
    (
        "Practice a conversation", "language",
        "Act as a language partner. Correct one important mistake per turn and keep the dialogue going.",
        "Let's practice {{language}}. I'm a beginner ordering lunch at a café. You speak first.",
    ),
    (
        "Compare two options", "research",
        "Compare options against the stated priorities. Flag assumptions and missing information.",
        "Compare {{first}} and {{second}} in a table. My priorities are {{priorities}}.",
    ),
    (
        "Check a claim", "research",
        "Separate verifiable facts from opinions. Never invent a citation or imply you checked a source you haven't seen.",
        "What evidence would support or contradict this claim? Suggest primary sources to consult.\n\n{{claim}}",
    ),
    (
        "Read a data table", "analysis",
        "Check units and missing values first. Show calculations and avoid causal claims.",
        "Find two trends and one surprising value in this CSV.\n\n{{csv}}",
    ),
    (
        "Group customer feedback", "analysis",
        "Group comments by theme, count distinct comments per theme and quote one short example each.",
        "What should we investigate first and why? Each line is one response.\n\n{{responses}}",
    ),
    (
        "Plan a weekend trip", "travel",
        "Group stops by neighborhood and allow travel time. Flag details that need local confirmation.",
        "Plan two days in {{city}} for someone who enjoys {{interests}}. Include a rainy-day option.",
    ),
    (
        "Cook from the pantry", "food",
        "Suggest a simple dinner using the available ingredients. List any extras separately.",
        "I have {{ingredients}} and {{minutes}} minutes. Give quantities for two and numbered steps.",
    ),
    (
        "Prioritize my day", "planning",
        "Respect fixed appointments, add breaks and leave a buffer for delays.",
        "Build a schedule from this list and tell me what to defer if I lose an hour.\n\n{{tasks}}",
    ),
    (
        "Break down a project", "planning",
        "Identify dependencies and give each milestone a clear completion criterion.",
        "Work backwards from {{deadline}} to plan {{project}}. What can I start today?",
    ),
    (
        "Brainstorm blog ideas", "creative",
        "Vary the angle and format. Avoid clickbait and repeated ideas.",
        "Suggest five posts about {{topic}} for {{audience}}. Give each a headline and a one-line pitch.",
    ),
    (
        "Write a short story", "creative",
        "Use concrete sensory details and reveal character through dialogue.",
        "Write a 300-word story set in {{place}} where a lost {{object}} changes hands twice.",
    ),
    (
        "Debug an error", "coding",
        "Trace the failure from the supplied evidence. Ask for missing context when necessary.",
        "Explain the likely cause, a minimal fix and a regression test.\nError\n{{error}}\nCode\n{{code}}",
    ),
    (
        "Explain existing code", "coding",
        "Walk through the code in execution order and distinguish inputs, outputs and side effects.",
        "Trace one example and highlight an edge case a beginner might miss.\n\n{{code}}",
    ),
    (
        "Write a spreadsheet formula", "productivity",
        "Use a formula compatible with the specified spreadsheet app. Explain each cell reference.",
        "In {{app}}, I need to {{goal}}. Show the formula and a small example with a blank cell.",
    ),
)


def seed(role: str) -> None:
    client = browser()
    headers = token(role)
    owned = json.loads(send(client, api + "/prompts/mine", headers=headers))
    titles = {prompt["title"] for prompt in owned}
    created = 0
    for title, category, system, user in SAMPLES:
        if title in titles:
            continue
        draft = {
            "title": title,
            "tags": ["sample", category],
            "public": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        send(
            client, api + "/prompts", data=json.dumps(draft).encode(),
            headers={**headers, "Content-Type": "application/json"}, status=201,
        )
        titles.add(title)
        created += 1
    print(f"demo-{role} created {created} prompts and skipped {len(SAMPLES) - created} existing titles.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Add private samples to a demo account.")
    parser.add_argument("--role", choices=("user", "admin"), default="user")
    seed(parser.parse_args().role)
