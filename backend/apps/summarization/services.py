"""Hierarchical summarization service for short and lengthy documents."""
import re

from apps.ai_engine.services import invoke_llm
from apps.documents.models import Document, DocumentPage
from apps.summarization.models import Summary


def _extract_key_sentences(text: str, limit: int = 5) -> list[str]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 20]
    if not sentences:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        return lines[:limit]
    return sentences[:limit]


def generate_document_summary(
    document: Document,
    user,
    mode: str = "executive",
    target_word_count: int | None = None,
) -> Summary:
    pages = list(DocumentPage.objects.filter(document=document).order_by("page_number"))
    if not pages:
        raise ValueError("Document has no extracted pages yet. Wait for processing to complete.")

    section_outputs = []
    source_refs = []
    for p in pages:
        key_sents = _extract_key_sentences(p.text_content, limit=3)
        snippet = " ".join(key_sents) if key_sents else p.text_content[:250]
        section_outputs.append(
            {
                "page_number": p.page_number,
                "heading": p.heading or f"Page {p.page_number}",
                "summary": snippet,
            }
        )
        source_refs.append(
            {"document_id": str(document.id), "page_number": p.page_number, "heading": p.heading}
        )

    # Hierarchical merge for long documents
    combined_text = "\n\n".join(
        f"[Page {s['page_number']} - {s['heading']}]: {s['summary']}" for s in section_outputs
    )
    if mode in ("page_wise", "section_wise", "chapter_wise"):
        extractive = "\n\n".join(
            f"### Page {s['page_number']}: {s['heading']}\n{s['summary']}" for s in section_outputs
        )
    elif mode in ("key_points", "action_items", "risks", "findings", "conclusions"):
        bullets = [f"- {s['summary']} (Page {s['page_number']})" for s in section_outputs[:10]]
        extractive = f"## {mode.replace('_', ' ').title()}\n\n" + "\n".join(bullets)
    else:
        max_words = target_word_count or (100 if mode == "quick" else 350)
        words = " ".join(s["summary"] for s in section_outputs).split()[:max_words]
        extractive = " ".join(words)

    system_prompt = (
        f"You are DocuBrain Summarizer. Produce a '{mode}' summary grounded strictly in the provided pages. "
        "Include page references like (Page N)."
    )
    if target_word_count:
        system_prompt += f" Target approximately {target_word_count} words."

    llm_resp = invoke_llm(
        system_prompt=system_prompt,
        user_prompt=combined_text[:12000],
        user=user,
        organization=document.organization,
        operation=f"summarize_{mode}",
        fallback_text=extractive,
    )

    return Summary.objects.create(
        document=document,
        created_by=user,
        mode=mode,
        target_word_count=target_word_count,
        content=llm_resp.content,
        sections=section_outputs,
        source_references=source_refs,
        provider=llm_resp.provider,
        model_name=llm_resp.model_name,
    )
