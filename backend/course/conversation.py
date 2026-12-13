"""Adapted from HelloBoss stream_lifecycle and conversation_context for the course."""
import re
from contextlib import asynccontextmanager
import anyio

RECENT_TURNS = 20
HISTORY_CHARS = 96_000
SUMMARY_CHARS = 4_000


def fit_history(exchanges):
    """Prioritize complete recent turns, reserving space for each earlier turn."""
    remaining = HISTORY_CHARS
    fitted = []
    for index in reversed(range(len(exchanges))):
        question, answer = exchanges[index]
        available = remaining - index * 1000
        question = _bounded_text(question, max(available - len(answer), available // 2))
        answer = _bounded_text(answer, available - len(question))
        remaining -= len(question) + len(answer)
        fitted.append((question, answer))
    return fitted[::-1]


def earlier_summary(rows):
    """Local extractive notes. Keep the original goal and the most recent older exchanges."""
    notes = []
    # Reserve enough space for the initial exchange, even if other notes fill the budget.
    remaining = SUMMARY_CHARS - 300
    initial = None
    for row in rows:
        if remaining < 300:
            initial = row
            continue
        question = " ".join(row["question"].split())
        answer = " ".join(row["answer"].split())
        note = "问：" + _bounded_text(question, 120)
        if answer:
            note += " 答：" + _bounded_text(answer, 160)
        notes.append(note)
        remaining -= len(note)+1
    if initial:
        notes.append("最初的问题：" + _bounded_text(" ".join(initial["question"].split()), 280))
    return "\n".join(reversed(notes))


@asynccontextmanager
async def closing_stream(stream):
    """Close request-owned generators even under Starlette's cancelled task scope."""
    try:
        yield stream
    finally:
        with anyio.move_on_after(5, shield=True):
            await stream.aclose()

_REFERENTIAL_FOLLOWUP = re.compile(
    r"^(?:那(?:么|个|这|种|如果|要是|超过|低于|还有|应该|怎么|如何|呢)|"
    r"这(?:个|种|样|些|件|部分|方面)|它|他们|她们|上述|刚才|前面|继续|"
    r"还有呢|为什么|怎么办|具体呢|比如呢|能举例|举个例子|如果这样|再举|再解释|换个例子|"
    r"(?:what|how) about\b|(?:and|then|that|this|it)\b)", re.IGNORECASE,
)

def _bounded_text(text: str, budget: int) -> str:
    if len(text) <= budget:
        return text
    marker = "\n[中间内容因上下文预算省略，不能据此推断完整条件]\n"
    if budget <= len(marker):
        return marker[:max(0, budget)]
    available = budget - len(marker)
    head = available // 2
    return text[:head] + marker + text[-(available - head):]


def retrieval_query(question, previous):
    current = question.strip()
    if len(current) > 240 or not _REFERENTIAL_FOLLOWUP.search(current):
        return current
    for item in reversed(previous):
        topic = item.strip()
        if topic and not _REFERENTIAL_FOLLOWUP.search(topic):
            # Retain the student's full wording for the model, but avoid ranking pages
            # by conversational filler such as “为什么” instead of the course topic.
            detail = _REFERENTIAL_FOLLOWUP.sub("", current, count=1).strip("，。！？?！ 、")
            anchor = _bounded_text(topic, 240)
            return f"{anchor} {detail}" if len(detail) > 1 else anchor
    return current
