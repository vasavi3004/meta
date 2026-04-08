from __future__ import annotations

import json
import re
import uuid
from datetime import datetime
from email import policy
from email.parser import Parser
from html import escape
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from backend.app.env import EmailTriageOpenEnv
from backend.app.models import Action
from backend.app.tasks import TASK_SPECS
from backend.app.training_db import fetch_events, fetch_summary, init_db, log_event

# Initialize database
init_db()

st.set_page_config(
    page_title="Mata: OpenEnv Email Operations",
    page_icon="📧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ===== PREMIUM DARK THEME CSS =====
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700;800&family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    * {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
    }
    
    html, body, [data-testid="stAppViewContainer"] {
        background: linear-gradient(135deg, #0a0f1a 0%, #0f1827 50%, #0a0f1a 100%) !important;
        color: #e2e8f0;
        font-family: 'Inter', sans-serif;
    }
    
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a2332 0%, #0f1827 100%) !important;
        border-right: 1px solid rgba(0, 217, 163, 0.2);
    }
    
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Space Grotesk', sans-serif;
        letter-spacing: -0.02em;
        color: #e2e8f0 !important;
    }
    
    .header-container {
        background: linear-gradient(135deg, #0f3d35 0%, #1a5a4a 100%);
        padding: 2.5rem;
        border-radius: 1.2rem;
        margin-bottom: 2rem;
        backdrop-filter: blur(20px);
        border: 1.5px solid rgba(0, 217, 163, 0.3);
        box-shadow: 0 8px 32px rgba(0, 217, 163, 0.1);
    }
    
    .header-title {
        font-size: 2.2rem;
        font-weight: 800;
        color: #00d9a3;
        margin-bottom: 0.5rem;
        text-shadow: 0 4px 20px rgba(0, 217, 163, 0.2);
    }
    
    .header-subtitle {
        color: rgba(255, 255, 255, 0.75);
        font-size: 0.95rem;
        letter-spacing: 0.02em;
    }
    
    .card {
        background: rgba(26, 35, 50, 0.85);
        backdrop-filter: blur(15px);
        border: 1px solid rgba(148, 163, 184, 0.15);
        border-radius: 1rem;
        padding: 1.8rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 24px rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
    }
    
    .card:hover {
        border-color: rgba(0, 217, 163, 0.3);
        box-shadow: 0 8px 32px rgba(0, 217, 163, 0.1);
    }
    
    .card-title {
        font-weight: 700;
        font-size: 0.95rem;
        color: #00d9a3;
        margin-bottom: 1.2rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }
    
    .email-panel {
        background: rgba(15, 23, 42, 0.8);
        border-left: 4px solid #00d9a3;
        padding: 1.25rem;
        border-radius: 0.75rem;
        margin-bottom: 1.5rem;
        box-shadow: inset 0 2px 8px rgba(0, 0, 0, 0.2);
    }
    
    .email-sender {
        font-weight: 700;
        color: #00d9a3;
        margin-bottom: 0.5rem;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    
    .email-subject {
        font-weight: 700;
        color: #e2e8f0;
        margin-bottom: 1rem;
        font-size: 1.15rem;
        line-height: 1.4;
    }
    
    .email-body {
        color: rgba(226, 232, 240, 0.85);
        line-height: 1.7;
        font-size: 0.95rem;
        white-space: pre-wrap;
        word-wrap: break-word;
    }
    
    .feedback-badge {
        background: linear-gradient(135deg, rgba(0, 217, 163, 0.2) 0%, rgba(13, 148, 136, 0.1) 100%);
        border: 1.5px solid rgba(0, 217, 163, 0.5);
        padding: 1rem;
        border-radius: 0.75rem;
        color: #00d9a3;
        font-size: 0.9rem;
        margin-top: 1rem;
        font-weight: 500;
        box-shadow: 0 4px 12px rgba(0, 217, 163, 0.1);
    }
    
    .score-display {
        font-size: 3rem;
        font-weight: 900;
        background: linear-gradient(135deg, #00d9a3 0%, #0d9488 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin: 1.5rem 0;
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #0d9488 0%, #00d9a3 100%) !important;
        color: #0a0f1a !important;
        border: none !important;
        font-weight: 700 !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 12px rgba(0, 217, 163, 0.3) !important;
    }
    
    .stButton > button:hover {
        box-shadow: 0 8px 24px rgba(0, 217, 163, 0.5) !important;
        transform: translateY(-2px) !important;
    }
    
    .stSelectbox [data-baseweb="select"],
    .stTextInput input,
    .stTextArea textarea {
        background-color: rgba(15, 23, 42, 0.6) !important;
        border: 1px solid rgba(0, 217, 163, 0.2) !important;
        color: #e2e8f0 !important;
        border-radius: 0.5rem !important;
    }
    
    .stSelectbox [data-baseweb="select"]:hover,
    .stTextInput input:hover,
    .stTextArea textarea:hover {
        border-color: rgba(0, 217, 163, 0.4) !important;
    }
    
    .stCheckbox {
        color: #e2e8f0 !important;
    }
    
    .stRadio {
        color: #e2e8f0 !important;
    }
    
    .stMetric {
        background: rgba(26, 35, 50, 0.6) !important;
        border: 1px solid rgba(0, 217, 163, 0.15) !important;
        border-radius: 0.75rem !important;
    }
    
    .stProgress progress {
        accent-color: #00d9a3 !important;
    }
    
    [data-testid="stDataFrame"] {
        background: rgba(26, 35, 50, 0.8) !important;
    }
    
    [data-testid="stDataFrame"] table {
        background: transparent !important;
    }
    
    [data-testid="stDataFrame"] th {
        background: rgba(0, 217, 163, 0.15) !important;
        color: #00d9a3 !important;
        font-weight: 700 !important;
    }
    
    [data-testid="stDataFrame"] td {
        color: #e2e8f0 !important;
    }
    
    [data-testid="stCaption"] {
        color: rgba(226, 232, 240, 0.6) !important;
    }
    
    hr {
        border-color: rgba(0, 217, 163, 0.2) !important;
    }
    
    .stInfo, .stSuccess, .stWarning, .stError {
        background: rgba(26, 35, 50, 0.8) !important;
        border: 1px solid rgba(0, 217, 163, 0.2) !important;
    }
    
    [data-testid="stExpanderDetails"] {
        background: rgba(15, 23, 42, 0.6) !important;
        border: 1px solid rgba(0, 217, 163, 0.15) !important;
        border-radius: 0.75rem !important;
    }
    
    .ai-suggestion {
        background: linear-gradient(135deg, rgba(0, 217, 163, 0.1) 0%, rgba(13, 148, 136, 0.05) 100%);
        border-left: 3px solid #00d9a3;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    
    .quick-action-btn {
        background: linear-gradient(135deg, rgba(0, 217, 163, 0.2) 0%, rgba(13, 148, 136, 0.15) 100%);
        border: 1px solid rgba(0, 217, 163, 0.4);
        color: #00d9a3;
        padding: 0.75rem 1rem;
        border-radius: 0.5rem;
        cursor: pointer;
        transition: all 0.2s ease;
        font-weight: 600;
    }
    
    .quick-action-btn:hover {
        border-color: #00d9a3;
        background: linear-gradient(135deg, rgba(0, 217, 163, 0.3) 0%, rgba(13, 148, 136, 0.2) 100%);
    }
    
    .threat-high {
        color: #ff6b6b;
        font-weight: 700;
    }
    
    .threat-medium {
        color: #ffd93d;
        font-weight: 700;
    }
    
    .threat-low {
        color: #51cf66;
        font-weight: 700;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def init_session() -> None:
    """Initialize session state with unique session ID and training log."""
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())[:8]
    if "task_id" not in st.session_state:
        st.session_state.task_id = "spam_triage_easy"
    if "env" not in st.session_state:
        st.session_state.env = EmailTriageOpenEnv(st.session_state.task_id)
        st.session_state.obs = st.session_state.env.reset()
        st.session_state.log = []
        st.session_state.episode_done = False
        st.session_state.episode_start = datetime.now()
        st.session_state.total_reward = 0.0
    if "uploaded_email" not in st.session_state:
        st.session_state.uploaded_email = None
    if "fraud_report" not in st.session_state:
        st.session_state.fraud_report = None


def reset_env(task_id: str) -> None:
    """Reset environment and start new episode."""
    st.session_state.task_id = task_id
    st.session_state.env = EmailTriageOpenEnv(task_id)
    st.session_state.obs = st.session_state.env.reset()
    st.session_state.log = []
    st.session_state.episode_done = False
    st.session_state.episode_start = datetime.now()
    st.session_state.total_reward = 0.0


def analyze_email_sentiment(email_body: str) -> tuple[str, float]:
    """Analyze email sentiment to suggest classification."""
    body_lower = email_body.lower()
    
    # Threat keywords (spam indicators)
    threat_keywords = ["click here", "urgent", "verify account", "confirm identity", "update payment", "act now", "limited time", "congratulations won", "claim prize"]
    threat_score = sum(1 for kw in threat_keywords if kw in body_lower)
    
    # Professional keywords
    pro_keywords = ["regarding", "please advise", "best regards", "sincerely", "kind regards", "thank you"]
    pro_score = sum(1 for kw in pro_keywords if kw in body_lower)
    
    # Complaint keywords
    complaint_keywords = ["issue", "problem", "not working", "broken", "complaint", "disappointed", "unsatisfied"]
    complaint_score = sum(1 for kw in complaint_keywords if kw in body_lower)
    
    if threat_score >= 2:
        return "spam", min(0.95, 0.7 + threat_score * 0.1)
    elif complaint_score >= 2:
        return "not_spam", 0.85
    elif pro_score >= 2:
        return "not_spam", 0.9
    else:
        return "not_spam", 0.65


def get_ai_suggestions(email_body: str, sender: str) -> dict[str, Any]:
    """Generate AI-powered suggestions for email handling."""
    suggestions = {
        "recommended_action": "classify",
        "suggested_classification": "not_spam",
        "suggested_confidence": 0.65,
        "suggested_intent": "inquiry",
        "should_escalate": False,
        "threat_level": "low",
        "reasoning": []
    }
    
    body_lower = email_body.lower()
    
    # Classification suggestion
    classification, confidence = analyze_email_sentiment(email_body)
    suggestions["suggested_classification"] = classification
    suggestions["suggested_confidence"] = confidence
    
    # Threat level
    if classification == "spam":
        suggestions["threat_level"] = "high"
        suggestions["reasoning"].append("🚨 Potential phishing/spam detected")
    else:
        suggestions["threat_level"] = "low"
    
    # Intent suggestion
    if "refund" in body_lower or "return" in body_lower or "money back" in body_lower:
        suggestions["suggested_intent"] = "refund"
        suggestions["reasoning"].append("💰 Refund request detected")
    elif "complaint" in body_lower or "issue" in body_lower or "problem" in body_lower:
        suggestions["suggested_intent"] = "complaint"
        suggestions["reasoning"].append("⚠️ Customer complaint detected")
    elif "bug" in body_lower or "error" in body_lower or "crash" in body_lower:
        suggestions["suggested_intent"] = "bug"
        suggestions["reasoning"].append("🐛 Technical issue reported")
    elif "account" in body_lower or "login" in body_lower or "password" in body_lower:
        suggestions["suggested_intent"] = "account"
        suggestions["reasoning"].append("🔐 Account-related inquiry")
    elif "how" in body_lower or "what" in body_lower or "why" in body_lower or "where" in body_lower:
        suggestions["suggested_intent"] = "inquiry"
        suggestions["reasoning"].append("❓ Information request")
    
    # Escalation suggestion
    if classification == "spam" or len(body_lower) > 500 or "urgent" in body_lower:
        suggestions["should_escalate"] = True
    
    return suggestions


def parse_uploaded_email(raw_email: str) -> dict[str, str]:
    """Parse an uploaded raw email into sender, subject, and body."""
    try:
        parsed = Parser(policy=policy.default).parsestr(raw_email)
        sender = parsed.get("From", "unknown@sender")
        subject = parsed.get("Subject", "(No Subject)")
        if parsed.is_multipart():
            body_parts: list[str] = []
            for part in parsed.walk():
                if part.get_content_type() == "text/plain":
                    body_parts.append(str(part.get_content()))
            body = "\n".join(body_parts).strip()
        else:
            body = str(parsed.get_content()).strip()
        return {
            "sender": sender or "unknown@sender",
            "subject": subject or "(No Subject)",
            "body": body or raw_email,
        }
    except Exception:
        lines = raw_email.splitlines()
        sender = "unknown@sender"
        subject = "(No Subject)"
        body_start = 0
        for idx, line in enumerate(lines[:30]):
            if line.lower().startswith("from:"):
                sender = line.split(":", 1)[1].strip() or sender
            if line.lower().startswith("subject:"):
                subject = line.split(":", 1)[1].strip() or subject
            if not line.strip() and idx > 0:
                body_start = idx + 1
                break
        body = "\n".join(lines[body_start:]).strip() or raw_email
        return {"sender": sender, "subject": subject, "body": body}


def compute_fraud_report(sender: str, subject: str, body: str) -> dict[str, Any]:
    """Compute fraud risk score and explain detected signals."""
    sender_l = sender.lower()
    subject_l = subject.lower()
    body_l = body.lower()
    content = f"{subject_l}\n{body_l}"

    score = 0
    signals: list[str] = []

    suspicious_urgency = ["urgent", "immediately", "action required", "final warning", "expires today"]
    credential_terms = ["password", "otp", "verify account", "confirm identity", "ssn", "bank account"]
    payment_terms = ["wire transfer", "gift card", "crypto", "bitcoin", "pay now", "update payment"]
    reward_terms = ["you won", "claim prize", "lottery", "free money", "congratulations"]

    urgency_hits = sum(1 for k in suspicious_urgency if k in content)
    if urgency_hits:
        score += min(25, urgency_hits * 8)
        signals.append("Urgency language detected")

    cred_hits = sum(1 for k in credential_terms if k in content)
    if cred_hits:
        score += min(25, cred_hits * 10)
        signals.append("Credential or identity request detected")

    pay_hits = sum(1 for k in payment_terms if k in content)
    if pay_hits:
        score += min(20, pay_hits * 8)
        signals.append("Suspicious payment request detected")

    reward_hits = sum(1 for k in reward_terms if k in content)
    if reward_hits:
        score += min(18, reward_hits * 9)
        signals.append("Prize or reward scam language detected")

    links = re.findall(r"https?://\S+|www\.\S+|bit\.ly/\S+|tinyurl\.com/\S+", content)
    if links:
        score += min(20, len(links) * 5)
        signals.append("External link(s) found")

    if any(domain in sender_l for domain in ["gmail.com", "yahoo.com", "outlook.com"]) and any(
        brand in content for brand in ["bank", "microsoft", "paypal", "amazon", "support team"]
    ):
        score += 15
        signals.append("Possible sender/domain mismatch")

    if len(body.strip()) < 40 and any(k in content for k in ["click", "verify", "urgent"]):
        score += 10
        signals.append("Very short message with risky call-to-action")

    score = min(100, score)
    if score >= 70:
        level = "HIGH"
        recommendation = "Do not trust this email. Escalate to security immediately."
    elif score >= 40:
        level = "MEDIUM"
        recommendation = "Treat as suspicious. Verify sender through trusted channel."
    else:
        level = "LOW"
        recommendation = "No strong fraud signals detected, but continue normal verification."

    return {
        "risk_score": score,
        "risk_level": level,
        "signals": signals or ["No major fraud indicators detected"],
        "recommendation": recommendation,
        "link_count": len(links),
    }


def submit_action(action_payload: dict[str, Any]) -> None:
    """Submit action and log to database."""
    action = Action.model_validate(action_payload)
    obs, reward, done, info = st.session_state.env.step(action)
    st.session_state.obs = obs
    st.session_state.episode_done = done
    st.session_state.total_reward += reward.score

    # Log to database
    log_event(
        session_id=st.session_state.session_id,
        task_id=st.session_state.task_id,
        step=obs.step_count,
        email_id=info.get("email_id"),
        action=action.model_dump(),
        reward=reward.score,
        done=done,
        feedback=reward.feedback,
        info=info,
    )

    # Log to local history
    st.session_state.log.append(
        {
            "Step": obs.step_count,
            "Email ID": info.get("email_id"),
            "Reward": f"{reward.score:.2f}",
            "Action": action.action_type,
            "Feedback": reward.feedback,
        }
    )


# Initialize session
init_session()
obs = st.session_state.obs

# ===== SIDEBAR NAVIGATION =====
with st.sidebar:
    st.markdown(
        '<div style="font-size: 1.8rem; font-weight: 700; color: #00d9a3; margin-bottom: 0.5rem;">📧 Mata</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div style="color: rgba(255,255,255,0.6); margin-bottom: 1.5rem;">OpenEnv Email Agent v1.0</div>', unsafe_allow_html=True)
    
    page = st.radio(
        "Navigation",
        ["🎮 Agent", "📥 Upload & Fraud Check", "📊 Training Dashboard", "❓ Help", "⚙️ Settings"],
        label_visibility="collapsed",
    )
    
    st.divider()
    
    st.markdown("**Session Info**")
    st.caption(f"ID: `{st.session_state.session_id}`")
    st.caption(f"Started: {st.session_state.episode_start.strftime('%H:%M:%S')}")
    st.caption(f"Actions: {len(st.session_state.log)}")

# ===== PAGE: AGENT INTERFACE =====
if page == "🎮 Agent":
    # Header
    st.markdown(
        '<div class="header-container">'
        '<div class="header-title">📧 Email Triage Agent</div>'
        '<div class="header-subtitle">Interact with real-world support workflow: classify, route, respond</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    col_left, col_right = st.columns([1, 1.5], gap="large")

    # ===== LEFT PANEL: CONTROLS =====
    with col_left:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">⚙️ Task Control</div>', unsafe_allow_html=True)

        task_list = list(TASK_SPECS.keys())
        selected_idx = task_list.index(st.session_state.task_id) if st.session_state.task_id in task_list else 0
        selected_task = st.selectbox("Select Task", options=task_list, index=selected_idx, label_visibility="collapsed")

        if selected_task != st.session_state.task_id:
            reset_env(selected_task)
            obs = st.session_state.obs
            st.rerun()

        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Reset", use_container_width=True):
                reset_env(st.session_state.task_id)
                obs = st.session_state.obs
                st.rerun()
        with col2:
            if st.session_state.episode_done:
                st.button("✓ Done", disabled=True, use_container_width=True)

        st.markdown("</div>", unsafe_allow_html=True)

        # ===== TASK STATS =====
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">📊 Episode Stats</div>', unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Difficulty", obs.difficulty.value.upper(), label_visibility="collapsed")
        with col2:
            st.metric("Step", obs.step_count, label_visibility="collapsed")
        with col3:
            st.metric("Remaining", obs.remaining, label_visibility="collapsed")

        progress_pct = (obs.step_count / 5.0) if obs.step_count > 0 else 0
        st.progress(min(1.0, progress_pct))
        st.caption(f"{progress_pct*100:.0f}% complete")

        st.markdown(f'<div class="score-display">{obs.running_score:.2f}</div>', unsafe_allow_html=True)
        st.caption("Current Score (0.0–1.0)")

        st.markdown("</div>", unsafe_allow_html=True)

        # ===== OBJECTIVE =====
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">🎯 Objective</div>', unsafe_allow_html=True)
        st.write(obs.objective)
        st.markdown("</div>", unsafe_allow_html=True)

    # ===== RIGHT PANEL: EMAIL & ACTIONS =====
    with col_right:
        # ===== EMAIL DISPLAY =====
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">📬 Current Email</div>', unsafe_allow_html=True)

        if obs.current_email:
            st.markdown(
                f'<div class="email-panel">'
                f'<div class="email-sender">From: {obs.current_email.sender}</div>'
                f'<div class="email-subject">{obs.current_email.subject}</div>'
                f'<div class="email-body">{obs.current_email.body}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if obs.last_feedback:
                st.markdown(f'<div class="feedback-badge">💡 {obs.last_feedback}</div>', unsafe_allow_html=True)
        else:
            st.info("✓ Episode finished. All emails processed.")

        st.markdown("</div>", unsafe_allow_html=True)

        # ===== ACTION FORM =====
        if obs.current_email and not st.session_state.episode_done:
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.markdown('<div class="card-title">✍️ Take Action</div>', unsafe_allow_html=True)

            # Get AI suggestions
            ai_suggestions = get_ai_suggestions(obs.current_email.body, obs.current_email.sender)
            
            # Show AI advice
            with st.expander("🤖 AI Suggestions", expanded=True):
                col1, col2, col3 = st.columns(3)
                with col1:
                    threat_colors = {"high": "🔴", "medium": "🟡", "low": "🟢"}
                    st.metric("Threat Level", threat_colors.get(ai_suggestions["threat_level"], "❓"), label_visibility="collapsed")
                with col2:
                    st.metric("Suggested Confidence", f"{ai_suggestions['suggested_confidence']:.0%}", label_visibility="collapsed")
                with col3:
                    intent_emoji = {
                        "refund": "💰",
                        "complaint": "⚠️",
                        "inquiry": "❓",
                        "account": "🔐",
                        "bug": "🐛",
                        "other": "📌"
                    }
                    st.metric("Intent", intent_emoji.get(ai_suggestions["suggested_intent"], "❓"), label_visibility="collapsed")
                
                if ai_suggestions["reasoning"]:
                    st.markdown("**AI Analysis:**")
                    for reason in ai_suggestions["reasoning"]:
                        st.caption(reason)

            with st.form("action_form"):
                col1, col2 = st.columns(2)
                
                with col1:
                    action_type = st.selectbox(
                        "Action Type",
                        ["classify", "route", "draft_reply", "ignore", "noop"],
                        label_visibility="collapsed",
                        help="🤖 AI recommends: " + ai_suggestions["recommended_action"]
                    )
                    classification = st.selectbox(
                        "Classification",
                        ["not_spam", "spam"],
                        index=0 if ai_suggestions["suggested_classification"] == "not_spam" else 1,
                        label_visibility="collapsed",
                        help="🤖 AI suggests: " + ai_suggestions["suggested_classification"]
                    )
                
                with col2:
                    intent = st.selectbox(
                        "Intent",
                        ["refund", "complaint", "inquiry", "account", "bug", "other"],
                        index=["refund", "complaint", "inquiry", "account", "bug", "other"].index(ai_suggestions["suggested_intent"]),
                        label_visibility="collapsed",
                        help="🤖 AI suggests: " + ai_suggestions["suggested_intent"]
                    )
                    escalate = st.checkbox(
                        "Escalate to human queue",
                        value=ai_suggestions["should_escalate"],
                        help="🤖 AI recommendation"
                    )
                
                confidence = st.slider(
                    "Confidence Level",
                    0.0, 1.0,
                    ai_suggestions["suggested_confidence"],
                    0.05,
                    label_visibility="collapsed",
                    help="Your confidence in this action (0.0-1.0)"
                )
                
                response = st.text_area(
                    "Draft Response (if applicable)",
                    placeholder="Write a helpful response...",
                    height=100,
                    label_visibility="collapsed"
                )
                
                # Quick action buttons
                col_btn1, col_btn2, col_btn3 = st.columns([2, 1, 1])
                with col_btn1:
                    submitted = st.form_submit_button("▶️ Submit Action", use_container_width=True)
                with col_btn2:
                    if st.form_submit_button("🤖 Use AI", use_container_width=True):
                        submit_action(
                            {
                                "action_type": ai_suggestions["recommended_action"],
                                "classification": ai_suggestions["suggested_classification"],
                                "intent": ai_suggestions["suggested_intent"],
                                "escalate": ai_suggestions["should_escalate"],
                                "response": f"[AI-generated] {ai_suggestions['suggested_intent'].title()} request",
                                "confidence": ai_suggestions["suggested_confidence"],
                            }
                        )
                        st.rerun()
                with col_btn3:
                    if st.form_submit_button("⏭️ Skip", use_container_width=True):
                        submit_action(
                            {
                                "action_type": "noop",
                                "classification": "not_spam",
                                "intent": "other",
                                "escalate": False,
                                "response": "",
                                "confidence": 0.5,
                            }
                        )
                        st.rerun()
                
                if submitted:
                    submit_action(
                        {
                            "action_type": action_type,
                            "classification": classification,
                            "intent": intent,
                            "escalate": escalate,
                            "response": response,
                            "confidence": confidence,
                        }
                    )
                    st.rerun()

            st.markdown("</div>", unsafe_allow_html=True)

        # ===== TRAJECTORY LOG =====
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">📋 Action History</div>', unsafe_allow_html=True)

        if st.session_state.log:
            df = pd.DataFrame(st.session_state.log)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.caption("No actions yet. Submit actions to see history.")

        st.markdown("</div>", unsafe_allow_html=True)

# ===== PAGE: UPLOAD & FRAUD CHECK =====
elif page == "📥 Upload & Fraud Check":
    st.markdown(
        '<div class="header-container">'
        '<div class="header-title">📥 Upload Email Fraud Check</div>'
        '<div class="header-subtitle">Upload raw email (.txt/.eml) and detect phishing or fraud risk instantly</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">Upload Email</div>', unsafe_allow_html=True)
    uploaded = st.file_uploader("Upload email", type=["txt", "eml"], label_visibility="collapsed")

    if uploaded is not None:
        raw_text = uploaded.read().decode("utf-8", errors="ignore")
        parsed = parse_uploaded_email(raw_text)
        st.session_state.uploaded_email = parsed

    if st.session_state.uploaded_email:
        parsed_email = st.session_state.uploaded_email
        sender = st.text_input("Sender", value=parsed_email["sender"])
        subject = st.text_input("Subject", value=parsed_email["subject"])
        body = st.text_area("Body", value=parsed_email["body"], height=220)

        if st.button("🔍 Analyze Fraud Risk", use_container_width=True):
            st.session_state.fraud_report = compute_fraud_report(sender, subject, body)
            st.session_state.uploaded_email = {"sender": sender, "subject": subject, "body": body}

    st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.fraud_report and st.session_state.uploaded_email:
        report = st.session_state.fraud_report
        email_data = st.session_state.uploaded_email
        ai_guess = get_ai_suggestions(email_data["body"], email_data["sender"])

        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">Fraud Detection Report</div>', unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Risk Score", f"{report['risk_score']}/100")
        with col2:
            risk_badge = "🔴 HIGH" if report["risk_level"] == "HIGH" else "🟡 MEDIUM" if report["risk_level"] == "MEDIUM" else "🟢 LOW"
            st.metric("Risk Level", risk_badge)
        with col3:
            st.metric("Links Found", report["link_count"])

        st.markdown(f"**Recommendation:** {report['recommendation']}")
        st.markdown("**Detected Signals:**")
        for signal in report["signals"]:
            st.caption(f"- {signal}")

        st.divider()
        st.markdown("**AI Triage Suggestion:**")
        st.caption(f"Classification: {ai_guess['suggested_classification']}")
        st.caption(f"Intent: {ai_guess['suggested_intent']}")
        st.caption(f"Confidence: {ai_guess['suggested_confidence']:.0%}")
        st.caption(f"Escalate: {'Yes' if ai_guess['should_escalate'] else 'No'}")

        st.markdown("</div>", unsafe_allow_html=True)

        export_report = {
            "email": email_data,
            "fraud_report": report,
            "ai_suggestion": ai_guess,
            "generated_at": datetime.utcnow().isoformat() + "Z",
        }
        st.download_button(
            label="📥 Download Fraud Report (JSON)",
            data=json.dumps(export_report, indent=2),
            file_name="fraud_report.json",
            mime="application/json",
        )

        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">Uploaded Email Preview</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="email-panel">'
            f'<div class="email-sender">From: {escape(email_data["sender"])}</div>'
            f'<div class="email-subject">{escape(email_data["subject"])}</div>'
            f'<div class="email-body">{escape(email_data["body"])}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

# ===== PAGE: TRAINING DASHBOARD =====
elif page == "📊 Training Dashboard":
    st.markdown(
        '<div class="header-container">'
        '<div class="header-title">📊 Training Analytics</div>'
        '<div class="header-subtitle">View all sessions, rewards, and performance metrics</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    summary = fetch_summary()

    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Sessions", summary["sessions"])
    with col2:
        st.metric("Total Steps", summary["total_steps"])
    with col3:
        st.metric("Avg Reward", f"{summary['avg_reward']:.4f}")
    with col4:
        st.metric("DB Ready", "✓" if Path(summary["db_path"]).exists() else "✗")

    st.divider()

    # Per-task breakdown
    st.subheader("Performance by Task")
    if summary["by_task"]:
        task_df = pd.DataFrame(summary["by_task"])
        st.dataframe(task_df, use_container_width=True, hide_index=True)
    else:
        st.info("No training data yet. Start an episode to record data.")

    st.divider()

    # Recent events
    st.subheader("Recent Training Events")
    events = fetch_events(limit=50)
    if events:
        events_df = pd.DataFrame(
            [
                {
                    "Time": e["created_at"][:19],
                    "Session": e["session_id"][:8],
                    "Task": e["task_id"].split("_")[0].title(),
                    "Step": e["step"],
                    "Reward": f"{e['reward']:.2f}",
                    "Done": "✓" if e["done"] else "",
                }
                for e in events
            ]
        )
        st.dataframe(events_df, use_container_width=True, hide_index=True)
    else:
        st.info("No events recorded yet.")

# ===== PAGE: HELP & SHORTCUTS =====
elif page == "❓ Help":
    st.markdown(
        '<div class="header-container">'
        '<div class="header-title">❓ Help & Shortcuts</div>'
        '<div class="header-subtitle">Learn how to use Mata and master email triage</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # Getting Started
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">🚀 Getting Started</div>', unsafe_allow_html=True)
    st.write("""
    1. **Select a Task** from the dropdown (easy/medium/hard)
    2. **Read the Objective** to understand your goal
    3. **Review the Email** from the customer/user
    4. **Check AI Suggestions** for recommended actions
    5. **Take Action** using the form or AI quick buttons
    6. **Track Your Score** as you process emails
    """)
    st.markdown("</div>", unsafe_allow_html=True)

    # Task Descriptions
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">🟢 Easy Task</div>', unsafe_allow_html=True)
        st.write("""
        **Spam Triage**
        - Classify emails as spam/legitimate
        - Focus on detection accuracy
        - Confidence calibration matters
        """)
        st.markdown("</div>", unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">🟡 Medium Task</div>', unsafe_allow_html=True)
        st.write("""
        **Intent Routing**
        - Identify customer intent
        - Decide on escalation
        - Balance accuracy & routing
        """)
        st.markdown("</div>", unsafe_allow_html=True)
    
    with col3:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">🔴 Hard Task</div>', unsafe_allow_html=True)
        st.write("""
        **Response Quality**
        - Draft helpful responses
        - Use keywords correctly
        - Maintain professionalism
        """)
        st.markdown("</div>", unsafe_allow_html=True)

    st.divider()

    # AI Features
    st.subheader("🤖 AI Assistance Features")
    with st.expander("AI Suggestions Explained", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("""
            **Threat Level** 🔴 🟡 🟢
            - High: Likely phishing/spam
            - Medium: Suspicious signals
            - Low: Legitimate email
            """)
            st.markdown("""
            **Suggested Confidence**
            - AI's confidence in classification
            - Use as a starting point
            - Adjust based on your judgment
            """)
        with col2:
            st.markdown("""
            **Intent Detection** ❓ 💰 ⚠️ 🐛 🔐
            - Automatically recognized from content
            - Keywords detected: refund, bug, account...
            - Use to route efficiently
            """)
            st.markdown("""
            **Quick Buttons**
            - 🤖 Use AI: Accept all AI suggestions
            - ⏭️ Skip: Skip email with no-op action
            """)
    
    st.divider()

    # Scoring Guide
    st.subheader("📊 How Scoring Works")
    with st.expander("Scoring Details", expanded=True):
        st.markdown("""
        **Easy (Spam Triage)**
        - Classification correct: +0.85 points
        - Confidence ≥ 0.7: +0.15 bonus
        
        **Medium (Intent Routing)**
        - Intent match: +0.50 points
        - Correct escalation: +0.30 points
        - Confidence quality: +0.20 points
        
        **Hard (Response Quality)**
        - Keywords covered: +0.40 points
        - Politeness score: +0.30 points
        - Length appropriate: +0.20 points
        - Penalties for harmful language: -0.10 points
        """)

    st.divider()

    # Tips & Tricks
    st.subheader("💡 Tips & Tricks")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        ✅ **Do's**
        - Read emails carefully before acting
        - Adjust confidence based on certainty
        - Use AI suggestions as starting point
        - Check threat levels for risky emails
        - Draft helpful, professional responses
        """)
    with col2:
        st.markdown("""
        ❌ **Don'ts**
        - Trust AI blindly - verify suggestions
        - Low confidence with high certainty
        - Escalate every email
        - Use unclear language in responses
        - Miss context clues in email body
        """)

    st.divider()

    # Keyboard Shortcuts
    st.subheader("⌨️ Keyboard Shortcuts")
    shortcuts_data = [
        ["Shortcut", "Action"],
        ["Enter (in form)", "Submit action"],
        ["Tab", "Navigate fields"],
        ["Ctrl+1", "Easy task"],
        ["Ctrl+2", "Medium task"],
        ["Ctrl+3", "Hard task"],
    ]
    st.markdown("""
    | Shortcut | Action |
    |----------|--------|
    | `Space` | Focus form |
    | `Tab` | Navigate fields |
    | `Enter` | Submit action |
    """)

# ===== PAGE: SETTINGS =====
else:
    st.markdown(
        '<div class="header-container">'
        '<div class="header-title">⚙️ Settings</div>'
        '<div class="header-subtitle">Configuration and advanced options</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">Session Configuration</div>', unsafe_allow_html=True)
    st.write(f"**Session ID:** `{st.session_state.session_id}`")
    st.write(f"**Task:** `{st.session_state.task_id}`")
    st.write(f"**Difficulty:** `{obs.difficulty.value}`")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">Database</div>', unsafe_allow_html=True)
    
    summary = fetch_summary()
    db_path = summary["db_path"]
    st.write(f"**Location:** `{db_path}`")
    st.write(f"**Sessions:** {summary['sessions']}")
    st.write(f"**Total Steps:** {summary['total_steps']}")
    
    if st.button("📥 Export Training Data (JSON)"):
        export_data = {"summary": summary, "events": fetch_events(limit=1000)}
        st.download_button(
            label="Download JSON",
            data=json.dumps(export_data, indent=2),
            file_name=f"training_export_{st.session_state.session_id}.json",
            mime="application/json",
        )
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">About</div>', unsafe_allow_html=True)
    st.write("**Mata OpenEnv** v1.0")
    st.write("Real-world email triage environment for AI agents")
    st.write("Built with Streamlit, Pydantic, and SQLite")
    st.markdown("</div>", unsafe_allow_html=True)
