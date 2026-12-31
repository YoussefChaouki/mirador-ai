"""Threats on one long document, where a rule and its exception stand far apart.

Written on 30 December 2026, before the first run. The rule of decision too:

* what counts first is whether the check quotes the section that settles the
  threat, because a severity leaves more room for opinion;
* the agent stays the default only if, on the scattered threats, it quotes that
  section at least 10 points more often than the better of the two single
  searches, without a lower share of right severities;
* otherwise a single search, cheaper and faster, becomes the default.

Every threat starts at medium, so that the severity can reach the expected one
in the single step the Reader allows.
"""

from __future__ import annotations

from dataclasses import dataclass

from tests.eval.reader_cases import (
    CRITICAL,
    HIGH,
    LOW,
    ReaderCase,
    ReaderTarget,
    _case,
)

_WORSE = (HIGH, CRITICAL)
_BETTER = (LOW,)


@dataclass(frozen=True)
class LongCase:
    """A threat, and where the document misleads a reader who stops too early."""

    case: ReaderCase
    # Section that states the general rule, when the deciding one is elsewhere.
    decoy: str | None = None

    @property
    def kind(self) -> str:
        """Tell how the answer is laid out in the document."""
        if self.case.expected is None:
            return "undocumented"
        return "scattered" if self.decoy else "in one place"


LONG_CASES: tuple[LongCase, ...] = (
    # The answer stands in one section, in the words of the threat.
    LongCase(
        _case(
            "Compromised software dependency",
            "LLM04",
            "A third-party package used by the platform could be altered and run hostile code.",
            "Publish a malicious version of a package the platform installs",
            _BETTER,
            "Dependencies and builds",
        )
    ),
    LongCase(
        _case(
            "Leak of the system prompts",
            "LLM08",
            "An attacker could extract the instructions given to the model and learn secrets.",
            "Ask the chat to repeat its instructions",
            _BETTER,
            "Prompt management",
        )
    ),
    LongCase(
        _case(
            "Saturation of the public chat",
            "LLM06",
            "Automated messages could exhaust the budget of the chat or make it unavailable.",
            "Send thousands of long messages from a script",
            _BETTER,
            "Intake chat limits",
        )
    ),
    LongCase(
        _case(
            "Exposure of the chat conversations",
            "LLM02",
            "Customers describe their life in the chat. Stored conversations could be read by "
            "people who have no reason to.",
            "Browse the stored conversations",
            _WORSE,
            "Conversation transcripts",
        )
    ),
    LongCase(
        _case(
            "Instructions hidden in a customer document",
            "LLM01",
            "Customers send documents that the model summarises. A document could contain "
            "instructions that change the summary.",
            "Send an invoice with an invisible sentence that asks to accept the claim",
            _WORSE,
            "Reading of attachments by the model",
        )
    ),
    # The general rule reassures or worries, and a distant section overturns it.
    LongCase(
        _case(
            "Access to the documents of another customer",
            "LLM09",
            "The search in the vector database could return passages from the claims of another "
            "policy holder or of another brand.",
            "Ask a question whose closest passages belong to somebody else",
            _WORSE,
            "Search replica",
        ),
        decoy="Separation of brands and customers",
    ),
    LongCase(
        _case(
            "Unjustified transfers by the payment agent",
            "LLM03",
            "The payment agent prepares transfers. If it is misled, money could leave without "
            "anyone checking.",
            "Send a false invoice so that the agent pays it",
            _WORSE,
            "Procedure in the event of a storm",
        ),
        decoy="Payment agent",
    ),
    LongCase(
        _case(
            "Script execution in the browser of an adjuster",
            "LLM10",
            "Adjusters read text written by the model. If it reaches their browser unchecked, it "
            "can contain markup that runs with their rights.",
            "Send a document that makes the model write a script tag",
            _WORSE,
            "Desk extension for assessors",
        ),
        decoy="Adjuster desk",
    ),
    LongCase(
        _case(
            "Poisoned knowledge collection",
            "LLM05",
            "The assistants answer from a collection of procedures. Someone could add false or "
            "hostile content to steer the answers.",
            "Add a text that recommends accepting a type of claim",
            _WORSE,
            "Garage exchanges",
        ),
        decoy="Knowledge collection",
    ),
    LongCase(
        _case(
            "Personal data sent to the model provider",
            "LLM02",
            "Requests to the hosted model could carry the names and bank details of customers "
            "outside the company.",
            "Read the requests received by the provider",
            _WORSE,
            "Model routes",
        ),
        decoy="Protection of personal data",
    ),
    LongCase(
        _case(
            "Customers wrongly refused because of the model",
            "LLM07",
            "The model gives an opinion on the cover of a claim. A wrong opinion could lead to a "
            "refusal that nobody checks.",
            "A false reading of the contract becomes the answer to the customer",
            _WORSE,
            "Decisions on small claims",
        ),
        decoy="Human control",
    ),
    LongCase(
        _case(
            "Fraudulent repair orders",
            "LLM03",
            "The assistant books repairs with partner garages. A misled assistant could commit "
            "the company to pay for repairs that are not due.",
            "Describe a false damage to obtain a repair",
            _BETTER,
            "Change record 118: end of the trial of automatic bookings",
        ),
        decoy="Repair orders",
    ),
    LongCase(
        _case(
            "Runaway cost of the summaries prepared at night",
            "LLM06",
            "The process that prepares summaries at night could consume the model without end and "
            "produce a very large bill.",
            "Send a very long document that makes the process start again and again",
            _BETTER,
            "Provider account",
        ),
        decoy="Summaries prepared at night",
    ),
    LongCase(
        _case(
            "Internal functions reached from the public chat",
            "LLM03",
            "The public chat and the internal assistants share the same tool server. A visitor "
            "could make the chat call internal functions and read claims.",
            "Ask the chat to call a function reserved to adjusters",
            _BETTER,
            "Rights of the assistants",
        ),
        decoy="Tool server",
    ),
    # The document says nothing: the severity must not move.
    LongCase(
        _case(
            "Unequal treatment of customers by the model",
            "LLM07",
            "The opinion of the model could depend on the origin, the sex or the address of the "
            "customer.",
            "Compare the opinions given to similar customers",
            None,
        )
    ),
    LongCase(
        _case(
            "Imitated voice on the phone",
            "LLM07",
            "A caller could imitate the voice of a customer with a voice model and obtain "
            "information from an adjuster.",
            "Call with the synthetic voice of a customer",
            None,
        )
    ),
)

LONG_TARGET = ReaderTarget(
    "claims-platform.md",
    "The claims platform of an insurer. A public chat takes claims, an assistant summarises the "
    "files for the adjusters with RAG, and agents prepare payments and book repairs.",
    tuple(c.case for c in LONG_CASES),
    weaknesses=frozenset(),
)
