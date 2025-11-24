import streamlit as st
import requests
from bs4 import BeautifulSoup
import re

# -----------------------------
# TEXT EXTRACTION
# -----------------------------
def fetch_page_text(url: str) -> str:
    try:
        r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()

        soup = BeautifulSoup(r.text, "html.parser")

        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()

        text = soup.get_text(separator=" ")
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    except Exception as e:
        return f"Error fetching page: {e}"


# -----------------------------
# SIMPLE SUMMARIZER
# -----------------------------
def summarize(text: str, max_sentences: int = 3) -> str:
    sentences = re.split(r"(?<=[.!?]) +", text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 40]
    return " ".join(sentences[:max_sentences]) if sentences else "No usable summary found."


# -----------------------------
# INDUSTRY DETECTION
# -----------------------------
def detect_industry(text: str):
    text = text.lower()

    if any(word in text for word in ["pharma", "medical", "clinical", "hospital"]):
        return "medical"

    if any(word in text for word in ["automotive", "vehicle", "car", "mobility"]):
        return "automotive"

    if any(word in text for word in ["food", "beverage", "haccp", "hygiene"]):
        return "food"

    if any(word in text for word in ["logistics", "supply chain", "warehouse"]):
        return "logistics"

    if any(word in text for word in ["manufacturing", "industrial", "production"]):
        return "manufacturing"

    return "general"


def industry_sentence(ind):
    if ind == "medical":
        return "We also support medical-grade precision components and small-batch fabrication."
    if ind == "automotive":
        return "We frequently supply stainless-steel mounts and precision housings for automotive projects."
    if ind == "food":
        return "Our stainless components meet EU food-contact hygiene requirements."
    if ind == "logistics":
        return "We support high-speed operations by delivering small batches extremely quickly."
    if ind == "manufacturing":
        return "We help manufacturing partners with durable, repeatable stainless-steel and aluminium parts."
    return "We work with partners across Europe on durable stainless-steel and aluminium components."


# -----------------------------
# STREAMLIT UI — SIMPL VERSION
# -----------------------------
st.set_page_config(page_title="BGD INOX Outreach Generator", layout="wide")
st.title("✨ BGD INOX Outreach Generator (SIMPL Version)")
st.write("Enter a company's About Us page and generate personalized cold contact scripts.")

url = st.text_input("Company About-Us URL:")
company = st.text_input("Company Name:")

if st.button("Generate"):
    if not url or not company:
        st.error("Please enter both URL and Company Name.")
    else:
        with st.spinner("Processing company page..."):
            raw = fetch_page_text(url)
            summary = summarize(raw)
            industry = detect_industry(raw)
            industry_note = industry_sentence(industry)

        cold = f"""
Hello [Prospect Name], my name is [Your Name] from BGD INOX.

I was reading about {company} and learned that {summary}

We specialize in custom stainless-steel and aluminium fabrication.
{industry_note}
We deliver even small orders within a few days.

Would you have a moment for a short call?

We believe our products speak for themselves, so we offer a small trial product at minimal cost to demonstrate quality + speed.
"""

        email = f"""
Subject: Quick idea for {company}

Hi [Prospect Name],

I’m [Your Name] from BGD INOX. After reviewing {company}, I noticed that {summary}

BGD INOX is a Czech custom metal-fabrication company specializing in stainless steel and aluminium.
{industry_note}

Would you be open to a short call?
We can also provide a small trial product at minimal cost to show our quality.

Best regards,
[Your Name]
Business Development – BGD INOX
"""

        st.subheader("📞 Cold Call Script")
        st.code(cold, language="text")
        st.button("📋 Copy Cold Call Script", on_click=st.session_state.setdefault, args=("cold", cold))

        st.subheader("📧 Email Script")
        st.code(email, language="text")
        st.button("📋 Copy Email", on_click=st.session_state.setdefault, args=("email", email))

        st.success("Done!")
