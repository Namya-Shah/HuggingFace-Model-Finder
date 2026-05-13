import os

import streamlit as st
from dotenv import load_dotenv

from model_taxonomy import CATEGORIES, format_subcategory, get_vram_for_tag
from scraper import fetch_models_for_tags, estimate_vram_from_model, get_cache_age
from agent import rank_models_for_usecase, generate_use_case_summary

load_dotenv()

# ─────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="HF Model Finder",
    page_icon="🤗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# CSS
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    background-color: #0d0f14;
    color: #e2e8f0;
}

.main .block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1200px;
}

.hf-header {
    font-family: 'Space Mono', monospace;
    font-size: 2.2rem;
    font-weight: 700;
    background: linear-gradient(135deg, #f5a623 0%, #ff6b35 50%, #e040fb 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0.2rem;
}

.hf-subheader {
    font-family: 'DM Sans', sans-serif;
    color: #64748b;
    font-size: 0.95rem;
    margin-bottom: 2rem;
    font-weight: 300;
}

section[data-testid="stSidebar"] {
    background-color: #111318 !important;
    border-right: 1px solid #1e2430;
}

section[data-testid="stSidebar"] .block-container {
    padding: 1.5rem 1rem;
}

div[data-testid="stRadio"] label {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.92rem;
    color: #94a3b8;
    padding: 0.3rem 0;
}

div[data-testid="stSlider"] label {
    font-family: 'Space Mono', monospace;
    font-size: 0.8rem;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

div[data-testid="stTextArea"] textarea {
    background-color: #151820 !important;
    border: 1px solid #1e2430 !important;
    border-radius: 10px !important;
    color: #e2e8f0 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 0.95rem !important;
}

div[data-testid="stTextArea"] textarea:focus {
    border-color: #f5a623 !important;
    box-shadow: 0 0 0 2px rgba(245, 166, 35, 0.15) !important;
}

div[data-testid="stButton"] button {
    background: linear-gradient(135deg, #f5a623, #ff6b35);
    color: #0d0f14;
    font-family: 'Space Mono', monospace;
    font-weight: 700;
    font-size: 0.85rem;
    border: none;
    border-radius: 8px;
    padding: 0.6rem 1.4rem;
    letter-spacing: 0.05em;
    transition: all 0.2s;
    text-transform: uppercase;
}

div[data-testid="stButton"] button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 20px rgba(245, 166, 35, 0.35);
}

.model-card {
    background: #111318;
    border: 1px solid #1e2430;
    border-radius: 12px;
    padding: 1.2rem 1.4rem 1.2rem 1.7rem;
    margin-bottom: 1rem;
    position: relative;
    overflow: hidden;
}

.model-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 3px; height: 100%;
    background: linear-gradient(180deg, #f5a623, #e040fb);
    border-radius: 2px 0 0 2px;
}

.model-card-top {
    background: #141720;
    border: 1px solid rgba(245, 166, 35, 0.4);
    border-radius: 12px;
    padding: 1.2rem 1.4rem 1.2rem 1.7rem;
    margin-bottom: 1rem;
    position: relative;
    overflow: hidden;
}

.model-card-top::before {
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 4px; height: 100%;
    background: linear-gradient(180deg, #f5a623, #ff6b35);
    border-radius: 2px 0 0 2px;
}

.model-name {
    font-family: 'Space Mono', monospace;
    font-size: 0.95rem;
    font-weight: 700;
    color: #f5a623;
    text-decoration: none;
    word-break: break-all;
}

.model-tag {
    display: inline-block;
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    padding: 2px 8px;
    border-radius: 4px;
    margin-right: 6px;
    margin-top: 6px;
}

.tag-task {
    background: rgba(224, 64, 251, 0.15);
    color: #e040fb;
    border: 1px solid rgba(224, 64, 251, 0.25);
}

.tag-vram {
    background: rgba(245, 166, 35, 0.12);
    color: #f5a623;
    border: 1px solid rgba(245, 166, 35, 0.25);
}

.tag-conf-high {
    background: rgba(52, 211, 153, 0.12);
    color: #34d399;
    border: 1px solid rgba(52, 211, 153, 0.25);
    display: inline-block;
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    padding: 2px 8px;
    border-radius: 4px;
    margin-right: 6px;
    margin-top: 6px;
}

.tag-conf-medium {
    background: rgba(251, 191, 36, 0.12);
    color: #fbbf24;
    border: 1px solid rgba(251, 191, 36, 0.25);
    display: inline-block;
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    padding: 2px 8px;
    border-radius: 4px;
    margin-right: 6px;
    margin-top: 6px;
}

.tag-conf-low {
    background: rgba(248, 113, 113, 0.12);
    color: #f87171;
    border: 1px solid rgba(248, 113, 113, 0.25);
    display: inline-block;
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    padding: 2px 8px;
    border-radius: 4px;
    margin-right: 6px;
    margin-top: 6px;
}

.model-stats {
    font-size: 0.8rem;
    color: #475569;
    margin-top: 0.5rem;
    font-family: 'Space Mono', monospace;
}

.model-reason {
    font-size: 0.88rem;
    color: #94a3b8;
    margin-top: 0.6rem;
    line-height: 1.5;
    border-left: 2px solid #1e2430;
    padding-left: 0.8rem;
    font-style: italic;
}

.top-badge {
    display: inline-block;
    background: linear-gradient(135deg, #f5a623, #ff6b35);
    color: #0d0f14;
    font-family: 'Space Mono', monospace;
    font-size: 0.65rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 4px;
    margin-left: 8px;
    vertical-align: middle;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.section-label {
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: #475569;
    margin-bottom: 0.5rem;
    margin-top: 1.5rem;
}

.summary-box {
    background: #0d1117;
    border: 1px solid rgba(245, 166, 35, 0.2);
    border-radius: 10px;
    padding: 1rem 1.2rem;
    margin-bottom: 1.5rem;
    font-size: 0.92rem;
    color: #94a3b8;
    line-height: 1.6;
}

.sidebar-label {
    font-family: 'Space Mono', monospace;
    font-size: 0.65rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: #475569;
    margin-bottom: 0.4rem;
    margin-top: 1rem;
}

.empty-state {
    text-align: center;
    padding: 3rem 1rem;
    color: #334155;
    font-family: 'Space Mono', monospace;
    font-size: 0.85rem;
}

hr { border-color: #1e2430; margin: 1.5rem 0; }

div[data-testid="metric-container"] {
    background: #111318;
    border: 1px solid #1e2430;
    border-radius: 10px;
    padding: 0.8rem 1rem;
}

div[data-testid="metric-container"] label {
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    text-transform: uppercase;
    color: #475569;
}

div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
    font-family: 'Space Mono', monospace;
    font-size: 1.4rem;
    color: #f5a623;
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

@st.cache_data(ttl=86400, show_spinner=False)
def load_models_cached(tags, vram_limit):
    models = fetch_models_for_tags(list(tags), limit_per_tag=25)
    for m in models:
        tag = m.get("pipeline_tag", "")
        default = get_vram_for_tag(tag)
        m["vram_estimate"] = estimate_vram_from_model(m, default_vram=default)
    return models


def render_model_card(model, rank):
    is_top = rank == 1
    mid = model.get("id", "unknown")
    tag = model.get("pipeline_tag", "")
    vram = model.get("vram_estimate", 4)
    downloads = model.get("downloads", 0)
    likes = model.get("likes", 0)
    reason = model.get("llm_reason", "")
    confidence = model.get("llm_confidence", "medium").lower()
    hf_url = "https://huggingface.co/{}".format(mid)
    task_label = format_subcategory(tag)
    conf_label = confidence.upper()

    card_class = "model-card-top" if is_top else "model-card"
    top_badge_html = '<span class="top-badge">★ Best Match</span>' if is_top else ""
    reason_html = '<div class="model-reason">{}</div>'.format(reason) if reason else ""

    # Confidence tag class — no nested f-strings, built separately
    if confidence == "high":
        conf_html = '<span class="tag-conf-high">⬥ {}</span>'.format(conf_label)
    elif confidence == "low":
        conf_html = '<span class="tag-conf-low">⬥ {}</span>'.format(conf_label)
    else:
        conf_html = '<span class="tag-conf-medium">⬥ {}</span>'.format(conf_label)

    html = (
        '<div class="{card_class}">'
        '<div>'
        '<a class="model-name" href="{hf_url}" target="_blank">{mid}</a>'
        '{top_badge}'
        '</div>'
        '<div>'
        '<span class="model-tag tag-task">{task}</span>'
        '<span class="model-tag tag-vram">⚡ ~{vram}GB VRAM</span>'
        '{conf}'
        '</div>'
        '<div class="model-stats">↓ {dl:,} downloads &nbsp;·&nbsp; ♥ {lk:,} likes</div>'
        '{reason}'
        '</div>'
    ).format(
        card_class=card_class,
        hf_url=hf_url,
        mid=mid,
        top_badge=top_badge_html,
        task=task_label,
        vram=vram,
        conf=conf_html,
        dl=downloads,
        lk=likes,
        reason=reason_html,
    )

    st.markdown(html, unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────

with st.sidebar:
    st.markdown('<div class="hf-header" style="font-size:1.3rem;">HF Finder</div>', unsafe_allow_html=True)
    st.markdown('<div class="hf-subheader" style="font-size:0.75rem;">Agentic Model Discovery</div>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-label">Category</div>', unsafe_allow_html=True)
    category_names = list(CATEGORIES.keys())
    selected_category = st.radio(
        label="Model Category",
        options=category_names,
        label_visibility="collapsed",
    )

    st.markdown("---")

    cat_data = CATEGORIES[selected_category]
    subcats = cat_data["subcategories"]
    formatted_subcats = [format_subcategory(s) for s in subcats]

    st.markdown('<div class="sidebar-label">Sub-categories</div>', unsafe_allow_html=True)
    default_subcats = formatted_subcats[:3] if len(formatted_subcats) >= 3 else formatted_subcats
    selected_subcats_display = st.multiselect(
        label="Sub-categories",
        options=formatted_subcats,
        default=default_subcats,
        label_visibility="collapsed",
        help="Select which sub-categories to search within",
    )

    display_to_tag = {format_subcategory(s): s for s in subcats}
    selected_tags = [display_to_tag[d] for d in selected_subcats_display if d in display_to_tag]

    st.markdown("---")

    st.markdown('<div class="sidebar-label">Max VRAM (GB)</div>', unsafe_allow_html=True)
    vram_limit = st.slider(
        label="Max VRAM",
        min_value=1,
        max_value=80,
        value=8,
        step=1,
        label_visibility="collapsed",
        help="Filter out models that require more VRAM than this",
        format="%dGB",
    )

    vram_note = "M1 MacBook Air safe" if vram_limit <= 8 else "Exceeds M1 Air 8GB RAM"
    vram_color = "#34d399" if vram_limit <= 8 else "#f87171"
    st.markdown(
        '<div style="font-family: Space Mono, monospace; font-size: 0.72rem; color: {}; margin-top: -0.5rem;">{}</div>'.format(
            vram_color, vram_note
        ),
        unsafe_allow_html=True,
    )

    st.markdown("---")

    api_key_set = bool(os.getenv("GROQ_API_KEY"))
    st.markdown('<div class="sidebar-label">Groq API</div>', unsafe_allow_html=True)
    if not api_key_set:
        groq_key_input = st.text_input(
            "Groq API Key",
            type="password",
            placeholder="gsk_...",
            label_visibility="collapsed",
            help="Get a free key at https://console.groq.com",
        )
        if groq_key_input:
            os.environ["GROQ_API_KEY"] = groq_key_input
            st.success("Key saved for this session")
    else:
        st.markdown(
            '<div style="font-size:0.78rem; color: #34d399; font-family: Space Mono, monospace;">✓ API Key configured</div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")
    force_refresh = st.button("Refresh Model Cache", use_container_width=True)


# ─────────────────────────────────────────────
# Main Content
# ─────────────────────────────────────────────

st.markdown('<div class="hf-header">HuggingFace Model Finder</div>', unsafe_allow_html=True)
st.markdown('<div class="hf-subheader">Agentic RAG · Daily Scrape · Groq-Powered Recommendations</div>', unsafe_allow_html=True)

if not selected_tags:
    st.warning("Select at least one sub-category from the sidebar.")
    st.stop()

with st.spinner("Loading models from HuggingFace..."):
    if force_refresh:
        st.cache_data.clear()
    all_models = load_models_cached(tuple(selected_tags), vram_limit)

filtered_models = [m for m in all_models if m.get("vram_estimate", 4) <= vram_limit]

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Models Found", len(all_models))
with col2:
    st.metric("Within VRAM Limit", len(filtered_models))
with col3:
    st.metric("VRAM Limit", "{}GB".format(vram_limit))
with col4:
    cache_age = get_cache_age(selected_tags[0]) if selected_tags else None
    st.metric("Cache Age", cache_age or "Fresh")

st.markdown("---")

st.markdown('<div class="section-label">Describe your use case</div>', unsafe_allow_html=True)

use_case = st.text_area(
    label="Use case",
    placeholder="e.g. I want to build a chatbot that can answer questions from scanned PDF documents in multiple languages...",
    height=100,
    label_visibility="collapsed",
)

find_btn = st.button("Find Best Models")

st.markdown("---")

if find_btn:
    if not use_case.strip():
        st.warning("Please describe your use case above.")
    elif not os.getenv("GROQ_API_KEY"):
        st.error("Please enter your Groq API key in the sidebar. Get one free at https://console.groq.com")
    elif not filtered_models:
        st.error("No models found within {}GB VRAM. Try increasing the slider or selecting more sub-categories.".format(vram_limit))
    else:
        with st.spinner("Agent is ranking models for your use case..."):
            try:
                ranked = rank_models_for_usecase(
                    use_case=use_case,
                    models=filtered_models,
                    vram_limit=vram_limit,
                    top_k=5,
                )

                if not ranked:
                    st.warning("No strong match found. Try broadening your sub-category selection or increasing the VRAM limit.")
                else:
                    with st.spinner("Generating explanation..."):
                        summary = generate_use_case_summary(use_case, ranked[0])

                    st.markdown(
                        '<div class="summary-box"><strong style="color:#f5a623; font-family: Space Mono, monospace; font-size:0.8rem;">WHY THIS RECOMMENDATION</strong><br><br>{}</div>'.format(summary),
                        unsafe_allow_html=True,
                    )

                    st.markdown(
                        '<div class="section-label">Top {} Matches</div>'.format(len(ranked)),
                        unsafe_allow_html=True,
                    )

                    for i, model in enumerate(ranked, 1):
                        render_model_card(model, rank=i)

            except RuntimeError as e:
                st.error(str(e))
            except Exception as e:
                st.error("Unexpected error: {}".format(e))

elif not find_btn and filtered_models:
    st.markdown('<div class="section-label">Top Models by Downloads</div>', unsafe_allow_html=True)
    top_by_downloads = sorted(filtered_models, key=lambda x: x.get("downloads", 0), reverse=True)[:8]
    for m in top_by_downloads:
        render_model_card(m, rank=0)

elif not filtered_models:
    st.markdown(
        '<div class="empty-state"><div style="font-size:2rem; margin-bottom:1rem;">⚡</div>No models found within VRAM limit.<br>Try increasing the slider or selecting more sub-categories.</div>',
        unsafe_allow_html=True,
    )