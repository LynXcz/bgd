import streamlit as st
import requests
from bs4 import BeautifulSoup
import re

# -----------------------------
# TEXT EXTRACTION
# -----------------------------

def _clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def primary_fetch(url: str) -> str:
    r = requests.get(
        url,
        timeout=10,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
    )
    r.raise_for_status()
    return _clean_html(r.text)

def fallback_fetch(url: str) -> str:
    """
    Best-effort fallback:
    1) try URL without 'www.'
    2) try URL with http instead of https
    3) try simple text proxy (may or may not work; safe to remove if you don't like it)
    """
    # 1) without www.
    if "://www." in url:
        alt = url.replace("://www.", "://", 1)
        try:
            r = requests.get(
                alt,
                timeout=10,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            r.raise_for_status()
            return _clean_html(r.text)
        except Exception:
            pass

    # 2) http instead of https
    if url.startswith("https://"):
        alt = "http://" + url[len("https://"):]
        try:
            r = requests.get(
                alt,
                timeout=10,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            r.raise_for_status()
            return _clean_html(r.text)
        except Exception:
            pass

    # 3) simple text proxy (can fail, that's ok)
    try:
        proxy_url = "https://r.jina.ai/https://" + url.split("://")[-1]
        r = requests.get(proxy_url, timeout=10)
        r.raise_for_status()
        # jina.ai already returns plaintext
        text = re.sub(r"\s+", " ", r.text)
        return text.strip()
    except Exception:
        pass

    # If everything fails, raise so the caller can handle it
    raise RuntimeError("All fetch attempts failed.")

def fetch_page_text(url: str) -> (str, str):
    """
    Returns (text, error_message).
    text = cleaned page text OR "" if failed
    error_message = "" if ok, otherwise human-readable info
    """
    if not url:
        return "", "No URL provided."

    try:
        text = primary_fetch(url)
        return text, ""
    except Exception as e1:
        try:
            text = fallback_fetch(url)
            return text, ""
        except Exception as e2:
            return "", f"Could not fetch page (e.g. 403/blocked). Reason: {e1}"


# -----------------------------
# SIMPLE SUMMARIZER
# -----------------------------

def summarize(text: str, max_sentences: int = 3) -> str:
    sentences = re.split(r"(?<=[.!?]) +", text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 40]
    return " ".join(sentences[:max_sentences]) if sentences else ""


# -----------------------------
# INDUSTRY DETECTION
# -----------------------------

def detect_industry(text: str):
    t = text.lower()

    if any(w in t for w in ["pharma", "pharmaceutical", "medical", "clinical", "hospital", "healthcare"]):
        return "medical"
    if any(w in t for w in ["automotive", "vehicle", "car", "mobility", "oem"]):
        return "automotive"
    if any(w in t for w in ["food", "beverage", "dairy", "haccp", "hygiene"]):
        return "food"
    if any(w in t for w in ["logistics", "supply chain", "warehouse", "fulfilment", "fulfillment"]):
        return "logistics"
    if any(w in t for w in ["manufacturing", "industrial", "production", "fabrication"]):
        return "manufacturing"
    return "general"

def industry_sentence(ind):
    if ind == "medical":
        return "We also support medical-grade precision components and small-batch fabrication."
    if ind == "automotive":
        return "We frequently supply stainless-steel brackets, mounts and housings for automotive projects."
    if ind == "food":
        return "Our stainless components are suitable for food-processing environments and EU hygiene requirements."
    if ind == "logistics":
        return "We help logistics and warehousing operations with durable parts and very short lead times."
    if ind == "manufacturing":
        return "We support manufacturing partners with durable, repeatable stainless-steel and aluminium components."
    return "We work with partners across Europe on durable stainless-steel and aluminium components."


# -----------------------------
# STREAMLIT UI — SIMPL VERSION
# -----------------------------

st.set_page_config(page_title="BGD INOX Outreach Generator", layout="wide")
st.title("✨ BGD INOX Outreach Generator (SIMPL)")

st.write("Generate a personalized cold-call script and intro email from a company's About Us.")

col1, col2 = st.columns(2)
with col1:
    url = st.text_input("Company About-Us URL (optional if you paste text below):")
with col2:
    company = st.text_input("Company Name:")

st.markdown("**Or paste About Us / company description manually (recommended if the site is blocked or complex):**")
manual_text = st.text_area("About Us text (optional, overrides URL if filled):", height=200)

if st.button("Generate"):
    if not company:
        st.error("Please enter the company name.")
    else:
        # Decide data source
        if manual_text.strip():
            base_text = manual_text.strip()
            source_note = "from the description you provided"
            fetch_error = ""
        else:
            base_text, fetch_error = fetch_page_text(url)
            source_note = "from your About Us page and public information"

        if fetch_error:
            st.warning(
                "Could not fetch or parse the page reliably "
                "(common with some corporate sites / 403). "
                "You can paste the About Us text manually above for a better result."
            )

        if not base_text:
            # Total failure → safe generic summary
            summary = f"{company} is an established company in its field. I reviewed your public information to better understand your operations."
            industry = "general"
        else:
            summary = summarize(base_text)
            if not summary:
                summary = f"{company} is an established company in its field. I reviewed your public information to better understand your operations."
            industry = detect_industry(base_text)

        industry_note = industry_sentence(industry)

        # --------- Cold Call Script ----------
        cold = f"""
Hello [Prospect Name], my name is [Your Name] from BGD INOX.

I was reading about {company} and learned {source_note} that {summary}

We specialize in custom stainless-steel and aluminium fabrication.
{industry_note}
We deliver even small orders within a few days.

Would you have a moment for a short call?

We believe our products speak for themselves, so we offer a small trial product at minimal cost to demonstrate our quality and speed.
""".strip()

        # --------- Email Script ----------
        email = f"""
Subject: Quick idea for {company}

Hi [Prospect Name],

I’m [Your Name] from BGD INOX. After reviewing {company} {source_note}, I noted that {summary}

BGD INOX is a Czech custom metal-fabrication company specializing in stainless steel and aluminium.
{industry_note}

Would you be open to a short call?
To demonstrate our speed and quality, we can also produce a small trial product at minimal cost.

Best regards,
[Your Name]
Business Development – BGD INOX
[Email] | [Phone] | [Website]
""".strip()

        st.subheader("📞 Cold Call Script")
        st.code(cold, language="text")

        st.subheader("📧 Email Script")
        st.code(email, language="text")

        st.success("Scripts generated. You can copy them directly from the code blocks.")
