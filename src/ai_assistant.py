"""
AI-powered executive summary generation. Takes ALREADY-CALCULATED
business metrics and rule-based recommendations (never raw data) and
asks an LLM to turn them into a written executive summary: main risks,
opportunities, and recommended priorities.

If no API key is configured, or the API call fails for any reason,
falls back to a plain-text summary built directly from the rule-based
recommendations, so the app always produces useful output.
"""

import os

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

from src.metrics import (
    get_sales_with_products,
    total_revenue,
    gross_profit,
    profit_margin_pct,
    month_over_month_growth,
    top_products,
    bottom_products,
)
from src.recommendations import generate_all_recommendations

load_dotenv()

MODEL_NAME = "gpt-4o-mini"  # a small, low-cost model — plenty capable for this task


def _get_client():
    """
    Returns an OpenAI client if an API key is configured, otherwise None.
    Centralizing this check in one place means every function that needs
    the API can just call this and handle the None case consistently.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    return OpenAI(api_key=api_key)


def build_business_context() -> dict:
    """
    Gathers already-calculated metrics and recommendations into one
    structured dictionary. THIS is what gets sent to the AI — never the
    raw sales/product/customer tables themselves.
    """
    sales_df = get_sales_with_products()

    growth_table = month_over_month_growth(sales_df)
    latest_growth = None
    if len(growth_table) > 0 and growth_table["growth_pct"].notna().any():
        latest_growth = growth_table.dropna(subset=["growth_pct"]).iloc[-1]["growth_pct"]

    context = {
        "total_revenue": total_revenue(sales_df),
        "gross_profit": gross_profit(sales_df),
        "profit_margin_pct": profit_margin_pct(sales_df),
        "latest_month_growth_pct": latest_growth,
        "top_products": top_products(sales_df, n=5)[["product_name", "revenue", "contribution_pct"]].to_dict("records"),
        "bottom_products": bottom_products(sales_df, n=5)[["product_name", "revenue", "contribution_pct"]].to_dict("records"),
        "recommendations": generate_all_recommendations(),
    }
    return context


def _format_context_as_text(context: dict) -> str:
    """Turns the structured context dictionary into a clean, readable
    text block for the prompt — the LLM works better with clearly
    labeled plain text than with raw nested JSON."""
    lines = [
        f"Total Revenue: ${context['total_revenue']:,.2f}",
        f"Gross Profit: ${context['gross_profit']:,.2f}",
        f"Profit Margin: {context['profit_margin_pct']:.1f}%",
    ]

    if context["latest_month_growth_pct"] is not None:
        lines.append(f"Most Recent Month-over-Month Growth: {context['latest_month_growth_pct']:.1f}%")

    lines.append("\nTop 5 Products by Revenue:")
    for p in context["top_products"]:
        lines.append(f"  - {p['product_name']}: ${p['revenue']:,.2f} ({p['contribution_pct']:.1f}% of revenue)")

    lines.append("\nBottom 5 Products by Revenue:")
    for p in context["bottom_products"]:
        lines.append(f"  - {p['product_name']}: ${p['revenue']:,.2f} ({p['contribution_pct']:.1f}% of revenue)")

    lines.append("\nRule-Based Recommendations Already Identified:")
    if context["recommendations"]:
        for r in context["recommendations"]:
            lines.append(f"  - [{r['severity']}] {r['message']}")
    else:
        lines.append("  - None flagged.")

    return "\n".join(lines)


SYSTEM_PROMPT = """You are a business analyst assistant for an internal analytics platform.
You will be given pre-calculated business metrics and rule-based flags as structured data.
Never invent numbers that are not in the provided data.
Write a concise executive summary covering: overall business health, main risks,
key opportunities, and 2-3 recommended priorities for next month.
Reference specific figures from the data provided.
If the data is insufficient to answer confidently about something, say so explicitly
rather than guessing. Keep the summary under 250 words."""


def generate_executive_summary() -> dict:
    """
    Generates an executive summary. Returns a dictionary:
        {"summary": str, "source": "ai" or "fallback", "error": str or None}

    Always returns something usable — never raises an exception up to
    the caller — so the UI layer never has to handle a crash here.
    """
    context = build_business_context()
    context_text = _format_context_as_text(context)

    client = _get_client()
    if client is None:
        return {
            "summary": _fallback_summary(context),
            "source": "fallback",
            "error": "No API key configured (OPENAI_API_KEY missing in .env).",
        }

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": context_text},
            ],
            max_tokens=400,  # limits response length, which also limits cost
        )
        summary_text = response.choices[0].message.content
        return {"summary": summary_text, "source": "ai", "error": None}

    except OpenAIError as e:
        return {
            "summary": _fallback_summary(context),
            "source": "fallback",
            "error": f"AI request failed: {e}",
        }


def _fallback_summary(context: dict) -> str:
    """
    A plain-text summary built directly from the rule-based
    recommendations, used whenever the AI call isn't available. This
    guarantees the app always has SOMETHING useful to show.
    """
    lines = [
        f"Business Summary (rule-based, AI unavailable)",
        f"Total Revenue: ${context['total_revenue']:,.2f} | "
        f"Gross Profit: ${context['gross_profit']:,.2f} | "
        f"Margin: {context['profit_margin_pct']:.1f}%",
        "",
    ]

    if context["recommendations"]:
        lines.append("Key items flagged by the recommendation engine:")
        for r in context["recommendations"]:
            lines.append(f"  - [{r['severity']}] {r['message']}")
    else:
        lines.append("No issues were flagged by the recommendation engine.")

    return "\n".join(lines)

CHAT_SYSTEM_PROMPT = """You are a business analyst assistant for an internal analytics platform.
You will be given pre-calculated business metrics and rule-based flags as structured data,
followed by a specific question from a business user.
Answer ONLY using the data provided. Never invent numbers that are not given to you.
Reference specific figures in your answer where relevant.
If the provided data is not sufficient to answer the question confidently,
say so explicitly rather than guessing.
Keep answers focused and under 200 words unless the question clearly requires more detail."""


def ask_business_question(question: str) -> dict:
    """
    Answers a natural-language business question using the same
    structured context as the executive summary.

    Input:
        question: the user's question, e.g. "Why did revenue decrease?"

    Output:
        A dictionary: {"answer": str, "source": "ai" or "fallback", "error": str or None}
    """
    context = build_business_context()
    context_text = _format_context_as_text(context)

    client = _get_client()
    if client is None:
        return {
            "answer": _fallback_answer(question, context),
            "source": "fallback",
            "error": "No API key configured (OPENAI_API_KEY missing in .env).",
        }

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": CHAT_SYSTEM_PROMPT},
                {"role": "user", "content": f"Business data:\n{context_text}\n\nQuestion: {question}"},
            ],
            max_tokens=350,
        )
        answer_text = response.choices[0].message.content
        return {"answer": answer_text, "source": "ai", "error": None}

    except OpenAIError as e:
        return {
            "answer": _fallback_answer(question, context),
            "source": "fallback",
            "error": f"AI request failed: {e}",
        }


def _fallback_answer(question: str, context: dict) -> str:
    """
    A simple keyword-matching fallback: since we can't call the AI,
    this looks for a few common question patterns and returns the most
    directly relevant pre-calculated data instead of a written answer.
    Not as polished as a real AI response, but still genuinely useful
    and never wrong, since it's just surfacing real numbers.
    """
    question_lower = question.lower()

    if "revenue" in question_lower and ("decrease" in question_lower or "decline" in question_lower or "drop" in question_lower):
        growth = context["latest_month_growth_pct"]
        if growth is not None and growth < 0:
            declining_categories = [
                r["message"] for r in context["recommendations"]
                if r["rule"] == "category_margin_review"
            ]
            answer = f"The most recent month's revenue changed by {growth:.1f}% compared to the prior month."
            if declining_categories:
                answer += " The following categories were flagged with declining revenue and below-average margin:\n"
                answer += "\n".join(f"- {msg}" for msg in declining_categories)
            return answer
        return "Recent revenue growth is positive or flat based on the available data — no decline was detected in the most recent month."

    if "discontinu" in question_lower or "should we improve" in question_lower or "review" in question_lower:
        bottom = context["bottom_products"]
        if bottom:
            lines = [f"- {p['product_name']}: ${p['revenue']:,.2f} ({p['contribution_pct']:.1f}% of revenue)" for p in bottom]
            return "Based on lowest revenue contribution, these products are worth reviewing:\n" + "\n".join(lines)
        return "No clearly underperforming products were identified in the available data."

    if "valuable" in question_lower or "best customer" in question_lower or "top customer" in question_lower:
        return (
            "This question requires customer-level data not included in the current "
            "summary context. Please check the Customer Analytics page for the top "
            "customers by lifetime value."
        )

    if "priorit" in question_lower or "next month" in question_lower or "focus" in question_lower:
        if context["recommendations"]:
            top_items = context["recommendations"][:3]
            lines = [f"- [{r['severity']}] {r['message']}" for r in top_items]
            return "Based on the current recommendations, the top priorities are:\n" + "\n".join(lines)
        return "No priority items were flagged by the recommendation engine."

    return (
        "This fallback mode (AI unavailable) can only answer a few common question "
        "types about revenue decline, underperforming products, and priorities. "
        "For other questions, please check the relevant dashboard page directly, "
        "or enable the AI assistant by configuring billing on the OpenAI account."
    )