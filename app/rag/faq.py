"""Small, self-written FAQ and price list used for retrieval-augmented answers."""
from __future__ import annotations

import re

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever


FAQ_DOCUMENTS = [
    Document(
        page_content="Q: How do I confirm or reschedule a visit?\nA: Press 1 to confirm tomorrow's visit, 2 to cancel, or 3 to reschedule.",
        metadata={"source": "faq/visit-actions"},
    ),
    Document(
        page_content="Q: What is the visit fee?\nA: The visit fee is ₹499, payable after the service.",
        metadata={"source": "price-list/visit-fee"},
    ),
    Document(
        page_content="Q: Is there a warranty on replaced parts?\nA: Replaced parts have a 30-day service warranty.",
        metadata={"source": "faq/warranty"},
    ),
    Document(
        page_content="Q: Can I reschedule my visit?\nA: Press 3 and share your preferred time slot before 6 PM.",
        metadata={"source": "faq/rescheduling"},
    ),
    Document(
        page_content="Q: What if I smell burning from an appliance?\nA: Stop using the appliance, keep people away, and request urgent human assistance.",
        metadata={"source": "faq/safety"},
    ),
    Document(
        page_content="Q: How do I share my address landmark?\nA: Tell the agent a nearby gate, building, street, or other easy-to-find landmark.",
        metadata={"source": "faq/address"},
    ),
]


_STOPWORDS = {
    "a", "an", "the", "is", "are", "do", "does", "did", "can", "could", "i", "me", "my", "you", "your",
    "how", "what", "when", "where", "why", "will", "would", "much", "many", "offer", "please", "tell", "about",
}


class FAQRetriever(BaseRetriever):
    """Keyword retrieval with an all-terms check to avoid invented price answers."""

    documents: list[Document] = FAQ_DOCUMENTS

    def _get_relevant_documents(self, query: str, *, run_manager=None) -> list[Document]:
        del run_manager
        tokens = re.findall(r"[a-z0-9]+", query.lower())
        terms = [token for token in tokens if token not in _STOPWORDS and len(token) > 1]
        if not terms:
            terms = tokens
        matches = []
        for document in self.documents:
            text = document.page_content.lower()
            if terms and all(term in text for term in terms):
                matches.append(document)
        # A single distinctive term is enough for a short FAQ, but not for a
        # multi-term question such as 'repair cost'.
        if not matches and len(terms) == 1:
            matches = [d for d in self.documents if terms[0] in d.page_content.lower()]
        return matches[:2]


def retrieve_faq(query: str) -> list[Document]:
    return FAQRetriever().invoke(query)


def format_faq_context(documents: list[Document]) -> str:
    if not documents:
        return "No relevant FAQ or price-list entry found."
    return "\n".join(document.page_content for document in documents)
