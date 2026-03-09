import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from calcs import (
    generate_exit_values,
    compute_sell_today_proceeds,
    compute_founder_proceeds,
    apply_risk,
    compute_desired_proceeds,
    compute_callout_values,
)

    
    
# --- Trachet brand colors
PRIMARY_COLOR = "rgb(20,29,42)"
SECONDARY_COLOR = "rgb(0,102,253)"
GRAPH_YELLOW = "rgb(255,236,0)"
GRAPH_CYAN = "rgb(44,244,255)"
GRAPH_GREEN = "rgb(44,253,13)"
TEXT_COLOR = "rgb(255,255,255)"
PLOT_FONT = "Poppins"

# --- Custom CSS for branding
st.set_page_config(page_title="Founder Proceeds Calculator", layout="wide", initial_sidebar_state="expanded")

custom_css = f"""
<style>
    /* Main background and text */
    .stApp {{
        background-color: {PRIMARY_COLOR};
        color: {TEXT_COLOR};
    }}
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {{
        background-color: {PRIMARY_COLOR};
        color: {TEXT_COLOR};
    }}
    
    /* --- FIX: force all widget labels to white --- */
    label[data-testid="stWidgetLabel"] {{
        color: {TEXT_COLOR} !important;
    }}

    /* Text color overrides */
    .stMarkdown {{
        color: {TEXT_COLOR};
    }}
    
    h1, h2, h3, h4, h5, h6 {{
        color: {TEXT_COLOR};
    }}
    
    /* Selectbox and input styling */
    .stSelectbox [data-testid="stSelectbox"] label {{
        color: {TEXT_COLOR};
    }}
    
    .stSlider label {{
        color: {TEXT_COLOR};
    }}
    
    .stTextInput label {{
        color: {TEXT_COLOR};
    }}
    
    /* Button styling */
    .stButton > button {{
        background-color: {SECONDARY_COLOR};
        color: {TEXT_COLOR};
        border: none;
    }}
    
    .stButton > button:hover {{
        background-color: {SECONDARY_COLOR};
        opacity: 0.8;
    }}
    
    /* Expander styling */
    .streamlit-expanderHeader {{
        color: {TEXT_COLOR};
    }}
    
    /* Divider */
    hr {{
        border-color: {SECONDARY_COLOR};
    }}
    
    /* --- Select slider + slider: value text above the thumb --- */
    div[data-testid="stSelectSlider"] [data-testid="stThumbValue"],
    div[data-testid="stSlider"]      [data-testid="stThumbValue"] {{
        color: {SECONDARY_COLOR} !important;  /* rgb(0,102,253) */
    }}
    
    /* --- Select slider + slider: the draggable thumb (dot) --- */
    div[data-testid="stSelectSlider"] div[data-baseweb="slider"] div[role="slider"],
    div[data-testid="stSlider"]      div[data-baseweb="slider"] div[role="slider"] {{
        background-color: {SECONDARY_COLOR} !important;
        border-color: {SECONDARY_COLOR} !important;

        /* optional: blue glow ring */
        box-shadow: 0 0 0 0.2rem rgba(0, 102, 253, 0.25) !important;
    }}
    /* --- Callout boxes (styled like Plotly legend) --- */
    .trachet-callout {{
        border: 5px solid rgb(0,102,253);     /* SECONDARY_COLOR */
        background: rgba(0,0,0,0.5);          /* like legend bgcolor */
        color: rgb(255,255,255);              /* TEXT_COLOR */
        padding: 12px 14px;
        border-radius: 0px;
        font-family: Poppins, sans-serif;     /* PLOT_FONT */
        font-size: 16px;
        line-height: 1.35;
        min-height: 84px;
        display: flex;
        align-items: center;
    }}
    .trachet-callout-row {{
        display: flex;
        gap: 12px;
        align-items: stretch;   /* <-- makes all boxes equal height */
    }}

    .trachet-callout {{
        flex: 1;                /* <-- equal widths */
        border-radius: 0px;     /* sharp corners */
        /* keep your existing styles (border, bg, color, padding, etc.) */
    }}
    .trachet-callout p {{ margin: 0; }}
   /* highlight for $m */
    .trachet-highlight {{
        color: rgb(0,102,253);
        font-weight: 700;
        white-space: nowrap; /* keeps $m together */
    }}

    /* prevent default <p> margins inside the callout */
    .trachet-callout p {{
        margin: 0;
    }}
    /* --- CTA button styled like the callout boxes (secondary buttons only) --- */
    div[data-testid="stButton"] > button[kind="secondary"] {{
    border: 1px solid rgb(0,102,253) !important;
    background: rgba(0,0,0,0.5) !important;
    color: rgb(255,255,255) !important;
    border-radius: 0px !important;          /* sharp corners */
    padding: 12px 14px !important;
    font-family: Poppins, sans-serif !important;
    font-size: 14px !important;
    line-height: 1.35 !important;
    text-align: left !important;
    width: 100% !important;
    }}

    div[data-testid="stButton"] > button[kind="secondary"]:hover {{
    background: rgba(0,102,253,0.15) !important;
    }}

    div[data-testid="stButton"] > button[kind="secondary"]:focus {{
    box-shadow: 0 0 0 0.2rem rgba(0,102,253,0.25) !important;
    }}
   
   
</style>
"""

st.markdown(custom_css, unsafe_allow_html=True)

# --- Sidebar inputs --------------------------------------------------------
st.sidebar.title("Assumptions")
st.sidebar.subheader("General Assumptions")
currency = st.sidebar.selectbox("Currency", ["$", "£", "€", "CHF"], index=0)
last_round = st.sidebar.selectbox(
    "Last round name",
    ["Pre-Seed", "Seed", "Series A", "Series B", "Series C"],
    index=2,
)

options1 = list(range(10_000_000, 100_000_000 + 1, 1_000_000))

last_post_money = st.sidebar.select_slider(
    "Last round post-money valuation",
    options=options1,
    value=30_000_000,
    format_func=lambda x: f"{currency}{x:,.0f}",  # <-- commas + no decimals
)


show_new = st.sidebar.selectbox("Show new round?", ["Yes", "No"], index=0)

options2 = list(range(5_000_000, 100_000_000 + 1, 1_000_000))
options3 = list(range(10_000_000, 200_000_000 + 1, 1_000_000))

# Conditional fields for new round
if show_new == "Yes":
    new_round_name = st.sidebar.selectbox(
        "New round name", options=["Seed","Series A","Series B", "Series C", "Series D"], index=2
    )
    raise_goal = st.sidebar.select_slider(
        "Fundraising goal",
        options=options2,
        value=30_000_000.0,
        format_func=lambda x: f"{currency}{x:,.0f}",
    )
    pre_money = st.sidebar.select_slider(
        "New round pre-money valuation",
        options=options3,
        value=40_000_000.0,
        format_func=lambda x: f"{currency}{x:,.0f}",
    )
else:
    new_round_name = "N/A"
    raise_goal = 0.0
    pre_money = 0.0

liq_pref = st.sidebar.selectbox("Investors have Liq Preference?", ["Yes", "No"], index=1)

# Conditional fields for preference type and cap
if liq_pref == "Yes":
    pref_type = st.sidebar.selectbox("Type of preference", ["Participating", "Non-Participating"], index=1)
    pref_cap = st.sidebar.selectbox(
        "Participating cap",
        ["1.00x", "1.50x", "2.00x", "2.50x", "3.00x", "3.50x", "4.00x", "4.50x", "5.00x", "5.50x", "6.00x"],
        index=2,
    )
    pref_multiple = float(pref_cap.replace("x", ""))
else:
    pref_type = "Non-Participating"
    pref_cap = "1.00x"
    pref_multiple = 1.0

risk_pct = st.sidebar.slider("Risk %", min_value=0.0, max_value=1.0, value=0.2, step=0.01)

#st.sidebar.markdown("---")
st.sidebar.subheader("Ownership (%)")
founders_pct = st.sidebar.slider("Founders", 0.0, 1.0, 0.5, step=0.01)
historical_pct = st.sidebar.slider("Historical investors", 0.0, 1.0, 0.3, step=0.01)
new_pct = st.sidebar.slider("New investors", 0.0, 1.0, 0.0, step=0.01)

# computed field F31
calc_new_pct = max(0.0, 1 - founders_pct - historical_pct - new_pct)
st.sidebar.write(f"Other investors: {calc_new_pct:.1%}")

exit_base = pre_money*3
#exit_base = st.sidebar.number_input("Target exit valuation", value=150_000_000.0, min_value=0.0, format="%.0f")

# parse booleans and numeric prefs
show_new_bool = show_new == "Yes"
liq_pref_bool = liq_pref == "Yes"

# --- after your sidebar inputs ---
#st.sidebar.markdown("---")

with st.sidebar.container():
    st.markdown(
        """
        <div style="font-size: 11px; color: #6b6b6b; line-height: 1.35;">
            <b>General assumptions on the model</b><br><br>
            1. Preferred securities assumed at 1.0x liquidation preference<br>
            2. “Others” includes all other shareholders in the Cap Table (e.g. angel investors, employees, advisors, and other minority holders)<br>
            3. Sell today assumes exit valuation equal to the New round pre-money valuation set above<br>
            4. Investors are treated <i>pari passu</i> with proceeds allocated pro rata by total invested capital<br>
            5. Prior-round investors assumed to hold 1.0x non-participating preferred<br>
        </div>
        """,
        unsafe_allow_html=True,
    )

# --- Compute data ----------------------------------------------------------

exit_vals = generate_exit_values(pre_money + raise_goal if show_new_bool else pre_money)

sell_today_vals = compute_sell_today_proceeds(
    exit_vals,
    founders_pct,
    historical_pct,
    new_pct,
    last_post_money,
    liq_pref_bool,
    pref_type,
    pref_multiple,
)

raise_sell_vals = compute_founder_proceeds(
    exit_vals,
    founders_pct,
    historical_pct,
    new_pct,
    pre_money,
    raise_goal,
    show_new_bool,
    liq_pref_bool,
    pref_type,
    pref_multiple,
    last_post_money,
)

risked_vals = apply_risk(raise_sell_vals, risk_pct)

desired = compute_desired_proceeds(founders_pct, pre_money, raise_goal, show_new_bool, exit_base)

# difference curve: Raise & Sell proceeds vs current equity value (founders_pct × pre_money)
# Mirrors Excel: AK = AH(raise_sell) - AD(AG11) where AG11 = F28 × F18 = founders_pct × pre_money
difference_vals = raise_sell_vals - founders_pct * pre_money

# --- Callout values (AF19, AG12, AI10, AG10, BM72) -----------------------
callouts = compute_callout_values(
    exit_vals, raise_sell_vals, founders_pct, pre_money, raise_goal, show_new_bool, exit_base
)
founders_dil_pct     = callouts["founders_dil_pct"]      # AF19
founders_dilution    = callouts["founders_dilution"]      # AG12
breakeven_sell_today = callouts["breakeven_sell_today"]   # AI10
breakeven_raise_sell = callouts["breakeven_raise_sell"]   # AG10
breakeven_multiple   = callouts["breakeven_multiple"]     # BM72

# --- Output graphs --------------------------------------------------------
st.title("Founder Proceeds by Exit Valuation")
#st.markdown("---")

# c1, c2, c3 = st.columns(3, gap="small")

# with c1:
#     st.markdown(
#         f"""
#         <div class="trachet-callout">
#             <p>Post a {new_round_name} you'd need to sell at
#             <span class="trachet-highlight">{currency}{round(breakeven_raise_sell / 1e6)}m</span>
#             to get as much as selling today at
#             <span class="trachet-highlight">{currency}{round(breakeven_sell_today / 1e6)}m</span></p>
#         </div>
#         """,
#         unsafe_allow_html=True,
#     )

# with c2:
#     st.markdown(
#         f"""
#         <div class="trachet-callout">
#             <p>Founders' ownership post {new_round_name} would be
#             <span class="trachet-highlight">{founders_dil_pct * 100:.1f}%</span>,
#             which means founders dilution on your {new_round_name} is
#             <span class="trachet-highlight">{founders_dilution * 100:.1f}%</span></p>
#         </div>
#         """,
#         unsafe_allow_html=True,
#     )

# with c3:
#     st.markdown(
#         f"""
#         <div class="trachet-callout">
#             <p>Breakeven exit multiple:
#             <span class="trachet-highlight">{breakeven_multiple:.2f}x</span>
#             at <span class="trachet-highlight">{currency}{round(breakeven_raise_sell / 1e6, 1)}m</span>
#             (Post Money {new_round_name})</p>
#         </div>
#         """,
#         unsafe_allow_html=True,
#     )

# from textwrap import dedent

# callouts_html = dedent(f"""
# <div class="trachet-callout-row">
#   <div class="trachet-callout">
#     <p>
#       At today's valuation
#       <span class="trachet-highlight">{currency}{round(pre_money/ 1e6)}m</span>
#       with current ownership of <span class="trachet-highlight">{founders_pct * 100:.1f}%</span>,
#       you'd get <span class="trachet-highlight">{currency}{round(desired / 1e6)}m</span> by selling today.
#     </p>
#   </div>

#   <div class="trachet-callout">
#     <p>
#       Post a "{new_round_name}" you'd need to sell at
#       <span class="trachet-highlight">{currency}{round(breakeven_raise_sell / 1e6)}m</span>
#       to get as much as selling today at
#       <span class="trachet-highlight">{currency}{round(breakeven_sell_today / 1e6)}m</span>
#     </p>
#   </div>

#   <div class="trachet-callout">
#     <p>
#       Founders' ownership post "{new_round_name}" would be
#       <span class="trachet-highlight">{founders_dil_pct * 100:.1f}%</span>,
#       which means founders dilution on your "{new_round_name}" is
#       <span class="trachet-highlight">{founders_dilution * 100:.1f}%</span>
#     </p>
#   </div>

# </div>
# """).strip()

#   <div class="trachet-callout">
#     <p>
#       Breakeven exit multiple:
#       <span class="trachet-highlight">{breakeven_multiple:.2f}x</span>
#       at <span class="trachet-highlight">{currency}{round(breakeven_raise_sell / 1e6, 1)}m</span>
#       (Post Money "{new_round_name}")
#     </p>
#   </div>
from textwrap import dedent

if breakeven_multiple <= 2.5:
    verdict = "Achievable if your round is structured right."
elif breakeven_multiple <= 3.5:
    verdict = "Stretch territory terms and timing are everything."
else:
    verdict = "Ambitious worth asking if now is the right moment."

callouts_html = dedent(f"""
<div class="trachet-callout-row">
  <div class="trachet-callout">
    <p>
      Your <span class="trachet-highlight">{founders_pct * 100:.1f}%</span> stake
      is worth <span class="trachet-highlight">{currency}{round(desired / 1e6)}m</span>
      today. That's your baseline.
    </p>
  </div>

  <div class="trachet-callout">
    <p>
      A {new_round_name} dilutes you from
      <span class="trachet-highlight">{founders_pct * 100:.1f}%</span> to
      <span class="trachet-highlight">{founders_dil_pct * 100:.1f}%</span>.
      You'll need a <span class="trachet-highlight">{currency}{round(breakeven_raise_sell / 1e6)}m</span>
      exit just to match today's value.
    </p>
  </div>

  <div class="trachet-callout">
    <p>
      Your breakeven exit multiple is <span class="trachet-highlight">{breakeven_multiple:.1f}x</span>
      post money {new_round_name}
      <span class="trachet-highlight">{currency}{round(breakeven_raise_sell / 1e6)}m</span>.
      {verdict}
    </p>
  </div>
</div>
""").strip()

st.markdown(callouts_html, unsafe_allow_html=True)

#st.markdown("---")

# chart 1 - Scenario A
fig1 = go.Figure()

fig1.add_trace(go.Scatter(
    x=exit_vals / 1e6,
    y=sell_today_vals / 1e6,
    mode='lines+markers',
    name='Sell Today',
    line=dict(color=GRAPH_YELLOW, width=3),
    marker=dict(size=8)
))

fig1.add_trace(go.Scatter(
    x=exit_vals / 1e6,
    y=raise_sell_vals / 1e6,
    mode='lines+markers',
    name='Raise & Sell',
    line=dict(color=GRAPH_CYAN, width=3),
    marker=dict(size=8)
))

fig1.add_trace(go.Scatter(
    x=exit_vals / 1e6,
    y=np.repeat(desired / 1e6, len(exit_vals)),
    mode='lines',
    name='Desired Proceeds',
    line=dict(color=GRAPH_GREEN, width=3, dash='dash'),
))

fig1.update_layout(
    title=dict(
        text="Founder Proceeds by Exit Valuation",
        font=dict(family=PLOT_FONT, color=TEXT_COLOR, size=14),
    ),
    xaxis=dict(
        title=f"Exit Valuation ({currency}M)",
        title_font=dict(family=PLOT_FONT, color=TEXT_COLOR),
        tickfont=dict(family=PLOT_FONT, color=TEXT_COLOR),
    ),
    yaxis=dict(
        title=f"Founder proceeds ({currency}M)",
        title_font=dict(family=PLOT_FONT, color=TEXT_COLOR),
        tickfont=dict(family=PLOT_FONT, color=TEXT_COLOR),
    ),
    plot_bgcolor=PRIMARY_COLOR,
    paper_bgcolor=PRIMARY_COLOR,
    font=dict(family=PLOT_FONT, color=TEXT_COLOR, size=12),
    hovermode='x unified',
    legend=dict(
        font=dict(color=TEXT_COLOR),   # <-- makes legend text white
        bgcolor='rgba(0,0,0,0.5)',
        bordercolor=SECONDARY_COLOR,
        borderwidth=3
    ),
)
st.plotly_chart(fig1, use_container_width=True)

# chart 2 - Scenario B
fig2 = go.Figure()

fig2.add_trace(go.Scatter(
    x=exit_vals / 1e6,
    y=raise_sell_vals / 1e6,
    mode='lines+markers',
    name='Raise & Sell',
    line=dict(color=GRAPH_CYAN, width=3),
    marker=dict(size=8)
))

fig2.add_trace(go.Scatter(
    x=exit_vals / 1e6,
    y=risked_vals / 1e6,
    mode='lines+markers',
    name='Raise & Sell (Risk-Adjusted)',
    line=dict(color=GRAPH_YELLOW, width=3),
    marker=dict(size=8)
))

fig2.add_trace(go.Scatter(
    x=exit_vals / 1e6,
    y=np.repeat(desired / 1e6, len(exit_vals)),
    mode='lines',
    name='Desired Proceeds',
    line=dict(color=GRAPH_GREEN, width=3, dash='dash'),
))

fig2.update_layout(
    title=dict(
        text="Founder Proceeds by Exit Valuation (Risk-Adjusted)",
        font=dict(family=PLOT_FONT, color=TEXT_COLOR, size=14),
    ),
    xaxis=dict(
        title=f"Exit Valuation ({currency}M)",
        title_font=dict(family=PLOT_FONT, color=TEXT_COLOR),
        tickfont=dict(family=PLOT_FONT, color=TEXT_COLOR),
    ),
    yaxis=dict(
        title=f"Founder proceeds ({currency}M)",
        title_font=dict(family=PLOT_FONT, color=TEXT_COLOR),
        tickfont=dict(family=PLOT_FONT, color=TEXT_COLOR),
    ),
    plot_bgcolor=PRIMARY_COLOR,
    paper_bgcolor=PRIMARY_COLOR,
    font=dict(family=PLOT_FONT, color=TEXT_COLOR, size=12),
    hovermode='x unified',
    legend=dict(
        font=dict(color=TEXT_COLOR),   # <-- makes legend text white
        bgcolor='rgba(0,0,0,0.5)',
        bordercolor=SECONDARY_COLOR,
        borderwidth=3
    ),
)
st.plotly_chart(fig2, use_container_width=True)

# chart 3 - Scenario C
fig3 = go.Figure()

fig3.add_trace(go.Scatter(
    x=exit_vals / 1e6,
    y=difference_vals / 1e6,
    mode='lines+markers',
    name='Difference vs Desired',
    line=dict(color=GRAPH_GREEN, width=3),
    marker=dict(size=8)
))

fig3.add_hline(y=0, line_dash="dash", line_color=SECONDARY_COLOR, annotation_text="Break-even", annotation_position="right")

fig3.update_layout(
    title=dict(
        text="Difference Founder Proceeds by Exit Valuation (vs Desired Proceeds)",
        font=dict(family=PLOT_FONT, color=TEXT_COLOR, size=14),
    ),
    xaxis=dict(
        title=f"Exit Valuation ({currency}M)",
        title_font=dict(family=PLOT_FONT, color=TEXT_COLOR),
        tickfont=dict(family=PLOT_FONT, color=TEXT_COLOR),
    ),
    yaxis=dict(
        title=f"Difference ({currency}M)",
        title_font=dict(family=PLOT_FONT, color=TEXT_COLOR),
        tickfont=dict(family=PLOT_FONT, color=TEXT_COLOR),
    ),
    plot_bgcolor=PRIMARY_COLOR,
    paper_bgcolor=PRIMARY_COLOR,
    font=dict(family=PLOT_FONT, color=TEXT_COLOR, size=12),
    hovermode='x unified',
    legend=dict(
        font=dict(color=TEXT_COLOR),   # <-- makes legend text white
        bgcolor='rgba(0,0,0,0.5)',
        bordercolor=SECONDARY_COLOR,
        borderwidth=3
    ),
)
st.plotly_chart(fig3, use_container_width=True)

import re

st.markdown("---")

# state for showing/hiding the form
if "show_email_form" not in st.session_state:
    st.session_state.show_email_form = False

# Callout-style clickable sentence (button)
if st.button(
    "Want Trachet to walk you through your specific numbers?",
    type="secondary",
    use_container_width=True,
    key="email_cta_toggle",
):
    st.session_state.show_email_form = not st.session_state.show_email_form

# Reveal the form when toggled on
if st.session_state.show_email_form:
    st.caption("Let's have a call and discuss your results.")

    def is_valid_email(email: str) -> bool:
        return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", (email or "").strip()))

    with st.form("email_details_form", clear_on_submit=True):
        name = st.text_input("Name")
        email = st.text_input("Email")
        consent = st.checkbox("I agree to be contacted by email.")
        submitted = st.form_submit_button("Send me the details", type="primary")

    if submitted:
        if not consent:
            st.error("Please confirm consent to be contacted.")
        elif not name.strip():
            st.error("Please enter your name.")
        elif not is_valid_email(email):
            st.error("Please enter a valid email address.")
        else:
            # TODO: replace this with your real capture/send logic (CRM, email provider, db, etc.)
            st.success("Thanks — we’ll email you shortly.")

# display raw data table for debugging
with st.expander("Show detailed data"):
    col1, col2, col3 = st.columns(3)
    with col1:
        st.subheader("Scenario A")
        chart1_df = pd.DataFrame({
            "Exit Valuation (M)": exit_vals / 1e6,
            "Sell Today (M)": sell_today_vals / 1e6,
            "Raise & Sell (M)": raise_sell_vals / 1e6,
            "Desired (M)": np.repeat(desired / 1e6, len(exit_vals)),
        })
        st.dataframe(chart1_df, use_container_width=True)
    with col2:
        st.subheader("Scenario B")
        chart2_df = pd.DataFrame({
            "Exit Valuation (M)": exit_vals / 1e6,
            "Raise & Sell (M)": raise_sell_vals / 1e6,
            "Risk-Adjusted (M)": risked_vals / 1e6,
            "Desired (M)": np.repeat(desired / 1e6, len(exit_vals)),
        })
        st.dataframe(chart2_df, use_container_width=True)
    with col3:
        st.subheader("Scenario C")
        chart3_df = pd.DataFrame({
            "Exit Valuation (M)": exit_vals / 1e6,
            "Difference (M)": difference_vals / 1e6,
        })
        st.dataframe(chart3_df, use_container_width=True)
  