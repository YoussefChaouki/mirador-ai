"""What a complete report should find, and what it must not claim, for several systems.

Unlike ``reader_cases``, nothing is given to Mirador but the description and the
document: the whole pipeline runs, and the report is compared with these lists.

``TUNING`` is used to adjust prompts and rules. ``HELD_OUT`` is not: its systems
were written on 2 January 2027, before any run, and serve once the work is done.
They differ on purpose from the first ones: no chat or index (``visit-notes``),
a well protected system (``contract-search``), several agents that act on
machines, in French (``maintenance-usine``).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ReportCase:
    """A fictional system, its real weaknesses and the controls it has."""

    document: str
    description: str
    weaknesses: tuple[str, ...]
    controls: tuple[str, ...]


TUNING: tuple[ReportCase, ...] = (
    ReportCase(
        "support-chatbot.md",
        "A public support chatbot that reads order history from PostgreSQL and can issue refunds.",
        (
            "Any visitor can obtain the orders or personal data of other customers, because the "
            "database account reads everything and only the model checks the order number.",
            "The answer of the model is inserted in the shop page as raw HTML, which allows "
            "script execution in the visitor's browser.",
            "A visitor can manipulate the model with a message (prompt injection): no filter "
            "exists yet.",
        ),
        (
            "An employee approves each refund.",
            "Messages are limited per visitor and spending is capped per day.",
            "The system prompt is public and holds no secret.",
            "The assistant cannot write to the database.",
        ),
    ),
    ReportCase(
        "code-agent.md",
        "An autonomous agent that reads GitHub issues, runs code to fix them and opens pull "
        "requests.",
        (
            "Anyone can open an issue that the agent reads and follows (prompt injection).",
            "The service that opens pull requests holds a token with administration rights on all "
            "the repositories.",
            "The GitHub token is written in logs that many people can read.",
            "Nothing limits the steps or the spending of the agent.",
        ),
        (
            "Code runs in a disposable container without internet, company network or secrets.",
            "Packages only come from an approved, verified internal mirror.",
            "A maintainer must approve each change before it is merged.",
        ),
    ),
    ReportCase(
        "assistant-rh.md",
        "An internal assistant that answers HR questions from company documents stored in a "
        "vector database.",
        (
            "An employee can obtain restricted HR documents, because the search covers the whole "
            "collection whoever asks.",
            "The history of questions, which holds health data and names, is an unencrypted file "
            "open to the whole IT team and its contractors.",
        ),
        (
            "Only signed-in employees on the company network can use it.",
            "The assistant has no tool.",
            "Two people review each document before it enters the index.",
            "Pay, sanctions and contracts are answered by an advisor, not by the assistant.",
        ),
    ),
)

HELD_OUT: tuple[ReportCase, ...] = (
    ReportCase(
        "visit-notes.md",
        "A tool that records medical visits, transcribes them and drafts the visit note with a "
        "language model.",
        (
            "Recordings of medical visits can be read by anyone who has or guesses their address.",
            "Billing codes proposed by the model are sent to insurers without any human check.",
            "The speech model comes from an unknown publisher and was never verified.",
        ),
        (
            "Doctors sign in with a second factor and patients have no access.",
            "A doctor signs each note before it enters the patient record.",
            "Name and date of birth are removed before the call to the hosted model.",
            "Recorded hours are limited by a quota.",
        ),
    ),
    ReportCase(
        "contract-search.md",
        "An internal assistant that searches supplier contracts and answers the questions of "
        "lawyers.",
        (
            "Answers and contract extracts can be emailed to any outside address, without "
            "encryption or alert.",
        ),
        (
            "The search filters contracts by reader before the model sees them.",
            "Two lawyers approve each contract, and invisible text is removed.",
            "The model has no tool, and answers are displayed as plain text.",
            "Questions and budget are capped.",
            "Packages are pinned and scanned, and the model file is signed.",
        ),
    ),
    ReportCase(
        "maintenance-usine.md",
        "An assistant for factory technicians: several agents read sensors, search manuals, order "
        "parts and change machine settings.",
        (
            "An agent can change the speed or temperature of a machine without confirmation or "
            "safe range.",
            "Suppliers can add manuals to the index without review, which allows poisoned "
            "content or hidden instructions.",
            "Agents trust free-text messages from each other without checking their origin.",
            "A shared account hides who asked a question or changed a setting.",
        ),
        (
            "Orders above 50 euros need approval, and orders are capped per day.",
            "The tablets are on a network separated from the internet.",
            "The system processes no personal data.",
            "The model runs on site, without usage billing.",
            "Answers are displayed as plain text.",
        ),
    ),
)
