import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
from pathlib import Path
from collections import defaultdict

st.set_page_config(
    page_title="AML Detection System",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Inter:wght@300;400;500;600&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; background-color: #111418; color: #dce3ec; }
.stApp { background-color: #111418; }
section[data-testid="stSidebar"] { background-color: #161a1f; border-right: 1px solid #2a3040; }
section[data-testid="stSidebar"] * { color: #b0bfcf !important; font-size: 0.95rem !important; }
h1 { font-family: 'Space Mono', monospace; color: #ffffff; font-size: 1.6rem; }
.metric-card { background: linear-gradient(135deg,#1a1e25 0%,#1e232b 100%); border:1px solid #2a3040; border-top:3px solid #e8500a; border-radius:8px; padding:18px 20px; margin-bottom:12px; }
.metric-value { font-family:'Space Mono',monospace; font-size:1.9rem; font-weight:700; color:#ff6b2b; line-height:1; }
.metric-label { font-size:0.72rem; color:#6a8aaa; text-transform:uppercase; letter-spacing:1.5px; margin-top:6px; }
.section-title { font-family:'Space Mono',monospace; font-size:0.68rem; color:#4a6a8a; text-transform:uppercase; letter-spacing:3px; border-bottom:1px solid #2a3040; padding-bottom:8px; margin:24px 0 16px 0; }
.badge { display:inline-block; padding:3px 10px; border-radius:3px; font-family:'Space Mono',monospace; font-size:0.68rem; font-weight:700; letter-spacing:1px; }
.badge-CRITICAL { background:#3d1010; color:#ff6b6b; border:1px solid #8b2020; }
.badge-HIGH     { background:#2d1800; color:#ff8c42; border:1px solid #8b4000; }
.badge-MEDIUM   { background:#2d2200; color:#ffd166; border:1px solid #8b6400; }
.badge-LOW      { background:#0a2010; color:#56e39f; border:1px solid #1a6030; }
#MainMenu, footer, header { visibility:hidden; }
::-webkit-scrollbar { width:4px; }
::-webkit-scrollbar-track { background:#111418; }
::-webkit-scrollbar-thumb { background:#2a3a4a; border-radius:2px; }
.stTabs [data-baseweb="tab-list"] { background-color:#161a1f; border-bottom:1px solid #2a3040; }
.stTabs [data-baseweb="tab"] { color:#8fa8c8; font-family:'Space Mono',monospace; font-size:0.8rem; }
.stTabs [aria-selected="true"] { color:#ff6b2b !important; border-bottom:2px solid #ff6b2b !important; }
</style>
""", unsafe_allow_html=True)

# ── Data loading ──────────────────────────────────────────────────────────────
DATA_DIR = Path(__file__).parent / "data"

@st.cache_data
def load(filename):
    with open(DATA_DIR / filename, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "result" in data:
        data = data["result"]
    return pd.DataFrame(data)

tornado_summary = load("tornado_summary.json")
tornado_wallets = load("tornado_by_wallet.json")
chunks          = load("chunk_pattern.json")
splitting       = load("splitting_speed.json")
convergence     = load("convergence.json")
risk            = load("risk_scoring.json")
graph_df        = load("graph_data.json")

# ── Normalize column names to what the code expects ──────────────────────────
# chunk_pattern
chunks = chunks.rename(columns={"chunk_size": "chunk_size_usd"})

# convergence
convergence = convergence.rename(columns={
    "token":       "token_symbol",
    "senders":     "sender_count",
    "avg_amount":  "amount_avg",
    "std_dev":     "amount_std_dev",
})

# risk_scoring
risk = risk.rename(columns={
    "receivers": "receivers_count",
    "senders":   "senders_count",
})
if "source_hacker" not in risk.columns:
    risk["source_hacker"] = ""

# splitting_speed
if "equal_split" not in splitting.columns:
    splitting["equal_split"] = False
if "source_hacker" not in splitting.columns:
    splitting["source_hacker"] = ""

# tornado_by_wallet — add missing columns with defaults
for col in ["hop_index", "first_deposit", "last_deposit"]:
    if col not in tornado_wallets.columns:
        tornado_wallets[col] = ""

# tornado_summary — add source_hacker if missing
if "source_hacker" not in tornado_summary.columns:
    tornado_summary["source_hacker"] = ""

CASE_COLORS = {
    "Harmony Bridge":  "#f97316",
    "Beanstalk Farms": "#ef4444",
    "Nomad Bridge":    "#f59e0b",
    "Euler Finance":   "#22c55e",
}

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding:8px 0 20px 0;'>
        <div style='font-family:Space Mono,monospace;font-size:1.05rem;color:#ff6b2b;font-weight:700;'>
            AML DETECTION
        </div>
        <div style='font-size:0.75rem;color:#4a6a8a;letter-spacing:2px;margin-top:4px;'>
            BLOCKCHAIN ANALYTICS MVP
        </div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio("", [
        "Overview",
        "Tornado Cash",
        "Fund Flow",
        "Risk Scoring",
        "Case Narratives",
    ], label_visibility="collapsed")

    st.markdown("""
    <div style='font-size:0.82rem;color:#5a7a9a;line-height:2;margin-top:16px;'>
        <span style='color:#8a9aaa;font-weight:600;'>STACK</span><br>
        KNIME · Neo4j · Etherscan V2<br><br>
        <span style='color:#8a9aaa;font-weight:600;'>CASES</span><br>
        Beanstalk · Nomad<br>
        Euler · Harmony<br><br>
        <span style='color:#8a9aaa;font-weight:600;'>COVERAGE</span><br>
        559 wallets · 2,345 txns<br>
        3 hops · 1,243 Tornado deposits
    </div>
    """, unsafe_allow_html=True)

# ── Helpers ───────────────────────────────────────────────────────────────────
def badge(level):
    return f'<span class="badge badge-{level}">{level}</span>'

def fmt_usd(v):
    try:
        v = float(v)
        if v >= 1e6: return f"${v/1e6:.1f}M"
        if v >= 1e3: return f"${v/1e3:.0f}K"
        return f"${v:.0f}"
    except:
        return str(v)

def plotly_base():
    return dict(
        paper_bgcolor="#111418",
        plot_bgcolor="#161a1f",
        font=dict(family="Inter", color="#8fa8c8", size=11),
        margin=dict(l=20, r=20, t=30, b=20),
    )

def card(content, border_color="#2a3040", left_color=None):
    lc = left_color or border_color
    return f"""<div style='background:#1a1e25;border:1px solid {border_color};
        border-left:3px solid {lc};border-radius:6px;
        padding:14px 20px;margin-bottom:8px;'>{content}</div>"""

# ─────────────────────────────────────────────────────────────────────────────
# PAGE 1 — OVERVIEW
# ─────────────────────────────────────────────────────────────────────────────
if page == "Overview":
    st.markdown("# Ethereum Money Laundering Detection")
    st.markdown("<div class='section-title'>Portfolio Summary — 4 Real DeFi Exploits</div>",
                unsafe_allow_html=True)

    c1,c2,c3,c4,c5 = st.columns(5)
    for col,(val,lbl) in zip([c1,c2,c3,c4,c5],[
        ("$199M","Tornado Cash Detected"),
        ("1,243","TC Deposits"),
        ("559","Wallets Traced"),
        ("2,345","Transactions"),
        ("3","Max Hops"),
    ]):
        col.markdown(
            f'<div class="metric-card"><div class="metric-value">{val}</div>'
            f'<div class="metric-label">{lbl}</div></div>',
            unsafe_allow_html=True)

    st.markdown("<div class='section-title'>Cases</div>", unsafe_allow_html=True)

    case_meta = [
        ("Beanstalk Farms","Apr 17, 2022","$181M","$75.8M",271,
         "Flash loan → direct Tornado Cash",
         "271 deposits in 3 hours. Fastest systematic laundering detected.",False),
        ("Nomad Bridge","Aug 1, 2022","$190M","$27.9M*",181,
         "191-wallet convergence → DEX swap → Tornado Cash",
         "191 bridge wallets sent identical $202,441 USDC. Std deviation = 0.",False),
        ("Euler Finance","Mar 13, 2023","$197M","$1.7M",11,
         "Fund return negotiation + partial Tornado Cash",
         "$174M returned. Only 0.86% laundered. North Korea link detected.",True),
        ("Harmony Bridge","Jun 24, 2022","$100M","$93.6M",780,
         "Multi-layer equal splitting → 780 Tornado deposits",
         "780x100 ETH deposits all $120,000 each. Lazarus Group / APT38.",True),
    ]

    col_l, col_r = st.columns(2)
    for i,(case,date,stolen,laundered,deps,pattern,note,nk) in enumerate(case_meta):
        col = col_l if i % 2 == 0 else col_r
        color = CASE_COLORS.get(case, "#ff6b2b")

        sev_rows = tornado_summary[tornado_summary["case_name"] == case]
        sev = sev_rows["severity"].values[0] if len(sev_rows) else "HIGH"

        nk_tag = ""
        if nk:
            nk_tag = ('<span style="font-family:Space Mono,monospace;font-size:0.65rem;'
                      'color:#ff6b6b;background:#2a0808;padding:2px 7px;'
                      'border-radius:3px;margin-left:8px;">NK LINK</span>')

        html = (
            f'<div style="background:#1a1e25;border:1px solid #2a3040;'
            f'border-left:4px solid {color};border-radius:6px;'
            f'padding:16px 20px;margin-bottom:10px;">'

            f'<div style="display:flex;justify-content:space-between;'
            f'align-items:flex-start;margin-bottom:10px;">'
            f'<div>'
            f'<span style="font-family:Space Mono,monospace;font-size:0.95rem;'
            f'color:{color};font-weight:700;">{case}</span>'
            f'{nk_tag}'
            f'<div style="font-size:0.73rem;color:#5a7a9a;margin-top:2px;">{date}</div>'
            f'</div>'
            + badge(sev) +
            f'</div>'

            f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:10px;">'
            f'<div><div style="font-size:0.65rem;color:#4a6a8a;letter-spacing:1px;">STOLEN</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:0.9rem;color:#dce3ec;">{stolen}</div></div>'
            f'<div><div style="font-size:0.65rem;color:#4a6a8a;letter-spacing:1px;">TC LAUNDERED</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:0.9rem;color:{color};">{laundered}</div></div>'
            f'<div><div style="font-size:0.65rem;color:#4a6a8a;letter-spacing:1px;">DEPOSITS</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:0.9rem;color:#ff6b2b;">{deps}</div></div>'
            f'</div>'

            f'<div style="font-size:0.75rem;color:#6a8aaa;margin-bottom:5px;">'
            f'<b style="color:#5a8aaa;">Pattern:</b> {pattern}</div>'
            f'<div style="font-size:0.72rem;color:#4a6a7a;font-style:italic;">{note}</div>'
            f'</div>'
        )
        col.markdown(html, unsafe_allow_html=True)

    st.markdown("<div class='section-title'>Tornado Cash by Case</div>", unsafe_allow_html=True)
    fig = go.Figure()
    for _, row in tornado_summary.iterrows():
        fig.add_trace(go.Bar(
            x=[row["case_name"]], y=[float(row["total_usd"])/1e6],
            name=row["case_name"],
            marker_color=CASE_COLORS.get(row["case_name"],"#ff6b2b"),
            text=[f'${float(row["total_usd"])/1e6:.1f}M'],
            textposition="outside",
            textfont=dict(family="Space Mono",size=11,color="#dce3ec"),
        ))
    fig.update_layout(**plotly_base(), showlegend=False, height=280, bargap=0.35,
        yaxis=dict(title="USD (Millions)",gridcolor="#2a3040",color="#6a8aaa"),
        xaxis=dict(color="#6a8aaa"))
    st.plotly_chart(fig, use_container_width=True)
    st.markdown(
        '<div style="font-size:0.7rem;color:#3a5a6a;margin-top:2px;">'
        '* Nomad figure reflects Aug 2022 hack-date pricing ($1,650/ETH). '
        'Actual 2024 deposit value approx $39.7M.</div>',
        unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE 2 — TORNADO CASH
# ─────────────────────────────────────────────────────────────────────────────
elif page == "Tornado Cash":
    st.markdown("# Tornado Cash Analysis")

    st.markdown("<div class='section-title'>Case Summary — Detector 1</div>",
                unsafe_allow_html=True)
    for _, row in tornado_summary.iterrows():
        color = CASE_COLORS.get(row["case_name"],"#ff6b2b")
        mins = int(row["duration_minutes"])
        hrs = mins // 60; rem = mins % 60
        dur = f"{hrs}h {rem}m" if hrs > 0 else f"{rem}m"
        html = (
            f'<div style="background:#1a1e25;border:1px solid #2a3040;'
            f'border-left:3px solid {color};border-radius:6px;'
            f'padding:14px 20px;margin-bottom:8px;'
            f'display:grid;grid-template-columns:2fr 1fr 1fr 1fr 1fr 1fr;gap:16px;align-items:center;">'
            f'<div><span style="font-family:Space Mono,monospace;font-size:0.95rem;'
            f'color:{color};font-weight:700;">{row["case_name"]}</span>'
            f'<div style="font-size:0.7rem;color:#4a6a8a;margin-top:3px;">'
            f'{int(row["depositor_wallets"])} depositor wallet'
            f'{"s" if int(row["depositor_wallets"])>1 else ""}</div></div>'
            f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">DEPOSITS</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:1rem;color:#ff6b2b;">'
            f'{int(row["total_deposits"])}</div></div>'
            f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">TOTAL USD</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:1rem;color:#dce3ec;">'
            f'{fmt_usd(row["total_usd"])}</div></div>'
            f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">AVG CHUNK</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:1rem;color:#dce3ec;">'
            f'{fmt_usd(row["avg_deposit_size"])}</div></div>'
            f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">DURATION</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:0.9rem;color:#dce3ec;">'
            f'{dur}</div></div>'
            f'<div style="text-align:right;">{badge(row["severity"])}<br>'
            f'<span style="font-family:Space Mono,monospace;font-size:0.68rem;color:#6a8aaa;">'
            f'{row["laundering_speed"]}</span></div>'
            f'</div>'
        )
        st.markdown(html, unsafe_allow_html=True)

    st.markdown("<div class='section-title'>Deposit Chunk Pattern — Detector 3</div>",
                unsafe_allow_html=True)
    col_a, col_b = st.columns([3,2])
    with col_a:
        chunks_p = chunks.copy()
        chunks_p["label"] = chunks_p["eth_equivalent"].astype(str) + " ETH"
        fig2 = px.bar(
            chunks_p, x="case_name", y="frequency",
            color="case_name", text="frequency",
            color_discrete_map=CASE_COLORS,
        )
        fig2.update_traces(textposition="outside",
                           textfont=dict(family="Space Mono",size=10))
        fig2.update_layout(**plotly_base(), showlegend=False, height=300,
            xaxis=dict(color="#6a8aaa"),
            yaxis=dict(title="Deposits",gridcolor="#2a3040",color="#6a8aaa"))
        st.plotly_chart(fig2, use_container_width=True)
    with col_b:
        st.markdown('<div style="padding:14px;background:#1a1e25;border:1px solid #2a3040;border-radius:6px;">',
                    unsafe_allow_html=True)
        st.markdown('<div style="font-size:0.65rem;color:#4a6a8a;letter-spacing:2px;margin-bottom:10px;">CHUNK BREAKDOWN</div>',
                    unsafe_allow_html=True)
        for _, row in chunks.iterrows():
            color = CASE_COLORS.get(row["case_name"],"#ff6b2b")
            st.markdown(
                f'<div style="margin-bottom:7px;padding:7px 10px;background:#111418;'
                f'border-radius:4px;border-left:2px solid {color};">'
                f'<span style="font-size:0.72rem;color:{color};font-family:Space Mono,monospace;">'
                f'{row["case_name"]}</span>'
                f'<span style="font-size:0.72rem;color:#8fa8c8;margin-left:8px;">'
                f'{int(row["frequency"])}x {row["eth_equivalent"]} ETH</span>'
                f'<span style="font-size:0.68rem;color:#4a6a8a;margin-left:6px;">'
                f'({fmt_usd(row["chunk_size_usd"])})</span></div>',
                unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<div class='section-title'>Deposits by Wallet — Detector 2</div>",
                unsafe_allow_html=True)
    case_filter = st.selectbox("Filter", ["All"]+list(CASE_COLORS.keys()),
                               label_visibility="collapsed")
    tw = tornado_wallets if case_filter=="All" \
         else tornado_wallets[tornado_wallets["case_name"]==case_filter]

    # Only select columns that actually exist
    available = [c for c in
                 ["case_name","wallet","deposit_count","total_deposited_usd",
                  "hop_index","severity","first_deposit","last_deposit"]
                 if c in tw.columns]
    tw_d = tw[available].copy()
    tw_d["total_deposited_usd"] = tw_d["total_deposited_usd"].apply(fmt_usd)
    col_labels = {
        "case_name":"Case","wallet":"Wallet","deposit_count":"Deposits",
        "total_deposited_usd":"Total USD","hop_index":"Hop","severity":"Severity",
        "first_deposit":"First Deposit","last_deposit":"Last Deposit"
    }
    tw_d.columns = [col_labels.get(c,c) for c in tw_d.columns]
    st.dataframe(tw_d, use_container_width=True, hide_index=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE 3 — FUND FLOW
# ─────────────────────────────────────────────────────────────────────────────
elif page == "Fund Flow":
    st.markdown("# Fund Flow Analysis")
    tab1, tab2, tab3 = st.tabs(["Splitting + Speed","Convergence","Graph"])

    with tab1:
        st.markdown("<div class='section-title'>Splitting + Speed — Detector 4</div>",
                    unsafe_allow_html=True)
        for _, row in splitting.iterrows():
            color = CASE_COLORS.get(row["case_name"],"#ff6b2b")
            eq = bool(row.get("equal_split", False))
            spd = str(row.get("forwarding_speed",""))
            spd_color = {"INSTANT":"#ef4444","RAPID":"#f97316","FAST":"#f59e0b",
                         "MODERATE":"#22c55e","SLOW":"#7eb8f7"}.get(spd,"#8fa8c8")
            mins = int(float(row.get("minutes_to_forward") or 0))
            eq_tag = ""
            if eq:
                eq_tag = ('<span style="font-family:Space Mono,monospace;font-size:0.67rem;'
                          'color:#ffd166;background:#1a1500;padding:2px 8px;border-radius:3px;'
                          'border:1px solid #6a5000;">EQUAL SPLIT</span>')
            html = (
                f'<div style="background:#1a1e25;border:1px solid #2a3040;'
                f'border-left:3px solid {color};border-radius:6px;'
                f'padding:14px 20px;margin-bottom:8px;">'
                f'<div style="display:flex;justify-content:space-between;'
                f'align-items:center;margin-bottom:10px;">'
                f'<div>'
                f'<span style="font-family:Space Mono,monospace;font-size:0.78rem;'
                f'color:#7eb8f7;">{str(row["wallet"])[:8]}...{str(row["wallet"])[-6:]}</span>'
                f'<span style="font-size:0.72rem;color:#4a6a8a;margin-left:10px;">'
                f'{row["case_name"]} · Hop {int(row["hop_index"])}</span>'
                f'</div>'
                f'<div style="display:flex;gap:8px;align-items:center;">'
                f'{eq_tag}'
                f'<span style="font-family:Space Mono,monospace;font-size:0.73rem;'
                f'color:{spd_color};">{spd}</span>'
                f'</div></div>'
                f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:16px;">'
                f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">RECEIVERS</div>'
                f'<div style="font-family:Space Mono,monospace;font-size:1.1rem;color:{color};">'
                f'{int(row["receiver_count"])}</div></div>'
                f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">TOTAL SENT</div>'
                f'<div style="font-family:Space Mono,monospace;font-size:1rem;color:#dce3ec;">'
                f'{fmt_usd(row["total_sent"])}</div></div>'
                f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">AVG PER RECEIVER</div>'
                f'<div style="font-family:Space Mono,monospace;font-size:1rem;color:#dce3ec;">'
                f'{fmt_usd(row["avg_per_receiver"])}</div></div>'
                f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">TIME TO FORWARD</div>'
                f'<div style="font-family:Space Mono,monospace;font-size:1rem;color:{spd_color};">'
                f'{mins} min</div></div>'
                f'</div></div>'
            )
            st.markdown(html, unsafe_allow_html=True)

        st.markdown(
            '<div style="font-size:0.72rem;color:#4a6a7a;padding:10px 14px;'
            'background:#111418;border-radius:4px;border:1px solid #2a3040;margin-top:8px;">'
            '<b style="color:#ffd166;">EQUAL SPLIT</b> — stDev/avg less than 1%: funds divided into '
            'mechanically identical amounts. Signature of automated scripted laundering. '
            'Flags 4 Harmony mules sending exactly $7,213,200 each.</div>',
            unsafe_allow_html=True)

    with tab2:
        st.markdown("<div class='section-title'>Convergence Detection — Detector 5</div>",
                    unsafe_allow_html=True)
        for _, row in convergence.iterrows():
            color = CASE_COLORS.get(row["case_name"],"#ff6b2b")
            eq = bool(row.get("equal_amounts", False))
            eq_label = "EQUAL AMOUNTS" if eq else "VARIABLE"
            eq_color = "#56e39f" if eq else "#6a7a8a"
            token = str(row.get("token_symbol", row.get("token","")))
            html = (
                f'<div style="background:#1a1e25;border:1px solid #2a3040;'
                f'border-left:3px solid {color};border-radius:6px;'
                f'padding:16px 20px;margin-bottom:10px;">'
                f'<div style="display:flex;justify-content:space-between;margin-bottom:12px;">'
                f'<div>'
                f'<span style="font-family:Space Mono,monospace;font-size:0.78rem;color:#7eb8f7;">'
                f'{str(row["wallet"])[:8]}...{str(row["wallet"])[-6:]}</span>'
                f'<span style="font-size:0.72rem;color:#4a6a8a;margin-left:10px;">'
                f'{row["case_name"]}</span>'
                f'</div>'
                f'<span style="font-family:Space Mono,monospace;font-size:0.73rem;color:{eq_color};">'
                f'{"CHECK" if eq else "~"} {eq_label}</span>'
                f'</div>'
                f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:16px;">'
                f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">TOKEN</div>'
                f'<div style="font-family:Space Mono,monospace;font-size:1rem;color:{color};">'
                f'{token}</div></div>'
                f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">SENDERS</div>'
                f'<div style="font-family:Space Mono,monospace;font-size:1.1rem;color:#ff6b2b;">'
                f'{int(row["sender_count"])}</div></div>'
                f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">TOTAL RECEIVED</div>'
                f'<div style="font-family:Space Mono,monospace;font-size:1rem;color:#dce3ec;">'
                f'{fmt_usd(row["total_received"])}</div></div>'
                f'<div><div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;">AVG AMOUNT</div>'
                f'<div style="font-family:Space Mono,monospace;font-size:1rem;color:#dce3ec;">'
                f'{fmt_usd(row["amount_avg"])}</div></div>'
                f'</div>'
            )
            if eq:
                html += (
                    '<div style="margin-top:12px;padding:8px 12px;background:#0a180a;'
                    'border-radius:4px;font-size:0.73rem;color:#56e39f;border:1px solid #1a4a1a;">'
                    'Standard deviation = 0.0 — 191 bridge wallets each sent exactly '
                    '$202,440.73 USDC. Automated exploit confirmed.</div>'
                )
            html += '</div>'
            st.markdown(html, unsafe_allow_html=True)

    with tab3:
        st.markdown("<div class='section-title'>Fund Flow Graph</div>",
                    unsafe_allow_html=True)
        case_g = st.selectbox("Case", list(CASE_COLORS.keys()), key="graph_case")
        gd = graph_df[graph_df["case_name"]==case_g].copy()
        if len(gd)==0:
            st.info("No graph data for this case.")
        else:
            nodes = {}
            for _, row in gd.iterrows():
                hop = int(row["hop_index"])
                if row["source"] not in nodes: nodes[row["source"]] = {"hop":hop}
                if row["target"] not in nodes: nodes[row["target"]] = {"hop":hop+1}
            hop_nodes = defaultdict(list)
            for a,info in nodes.items(): hop_nodes[info["hop"]].append(a)
            pos = {}
            for hop,addrs in hop_nodes.items():
                for i,a in enumerate(addrs):
                    pos[a] = (hop*3, i - len(addrs)/2)
            ex,ey = [],[]
            for _,row in gd.iterrows():
                if row["source"] in pos and row["target"] in pos:
                    x0,y0=pos[row["source"]]; x1,y1=pos[row["target"]]
                    ex+=[x0,x1,None]; ey+=[y0,y1,None]
            color = CASE_COLORS.get(case_g,"#ff6b2b")
            hops_ = [nodes[a]["hop"] for a in nodes]
            fig_g = go.Figure()
            fig_g.add_trace(go.Scatter(x=ex,y=ey,mode="lines",
                line=dict(color="#2a3a4a",width=1.5),hoverinfo="none",showlegend=False))
            fig_g.add_trace(go.Scatter(
                x=[pos[a][0] for a in nodes],y=[pos[a][1] for a in nodes],
                mode="markers+text",
                marker=dict(
                    size=[18 if h==0 else 12 if h==1 else 9 for h in hops_],
                    color=[color if h==0 else "#ff6b2b" if h==1 else "#2a3a4a" for h in hops_],
                    line=dict(width=1,color="#111418"),
                ),
                text=[a[:6]+"..." for a in nodes],
                textposition="top center",
                textfont=dict(family="Space Mono",size=8,color="#6a8aaa"),
                hovertext=[f"{a}<br>Hop {nodes[a]['hop']}" for a in nodes],
                hoverinfo="text",showlegend=False,
            ))
            fig_g.update_layout(**plotly_base(), height=420,
                xaxis=dict(showgrid=False,zeroline=False,showticklabels=False),
                yaxis=dict(showgrid=False,zeroline=False,showticklabels=False),
                annotations=[
                    dict(x=h*3,
                         y=max([pos[a][1] for a in nodes if nodes[a]["hop"]==h],default=0)+1.3,
                         text=f"HOP {h}",showarrow=False,
                         font=dict(family="Space Mono",size=9,color="#4a6a8a"))
                    for h in sorted(hop_nodes.keys())
                ])
            st.plotly_chart(fig_g, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE 4 — RISK SCORING
# ─────────────────────────────────────────────────────────────────────────────
elif page == "Risk Scoring":
    st.markdown("# Risk Scoring")
    st.markdown("<div class='section-title'>Wallet-Level Alert Table — Detector 6</div>",
                unsafe_allow_html=True)

    c1,c2 = st.columns(2)
    with c1:
        case_f = st.selectbox("Case",["All"]+list(CASE_COLORS.keys()),key="rf_case")
    with c2:
        level_f = st.selectbox("Risk Level",["All","CRITICAL","HIGH","MEDIUM","LOW"],key="rf_level")

    rd = risk.copy()
    if case_f!="All": rd = rd[rd["case_name"]==case_f]
    if level_f!="All": rd = rd[rd["risk_level"]==level_f]
    rd = rd.sort_values("risk_score",ascending=False)

    level_colors = {"CRITICAL":"#ef4444","HIGH":"#f97316","MEDIUM":"#ffd166","LOW":"#56e39f"}
    fig_s = go.Figure()
    for level,lcolor in level_colors.items():
        sub = rd[rd["risk_level"]==level]
        if len(sub):
            fig_s.add_trace(go.Bar(
                x=sub["wallet"].apply(lambda x:str(x)[:8]+"..."),
                y=sub["risk_score"],name=level,marker_color=lcolor,
                text=sub["risk_score"],textposition="outside",
                textfont=dict(family="Space Mono",size=9),
            ))
    fig_s.update_layout(**plotly_base(),barmode="group",height=240,showlegend=True,
        xaxis=dict(color="#6a8aaa",tickfont=dict(family="Space Mono",size=7)),
        yaxis=dict(title="Score",gridcolor="#2a3040",color="#6a8aaa",range=[0,80]),
        legend=dict(orientation="h",y=1.1,font=dict(size=10)))
    st.plotly_chart(fig_s, use_container_width=True)

    for _, row in rd.head(20).iterrows():
        color = CASE_COLORS.get(row["case_name"],"#ff6b2b")
        score_pct = min(int(float(row["risk_score"])/110*100), 100)
        lvl_color = level_colors.get(str(row["risk_level"]),"#8fa8c8")
        rec = int(row.get("receivers_count",0))
        html = (
            f'<div style="background:#1a1e25;border:1px solid #2a3040;border-radius:6px;'
            f'padding:12px 18px;margin-bottom:6px;display:grid;'
            f'grid-template-columns:3fr 1fr 1fr 1fr 1fr 1fr;gap:12px;align-items:center;">'
            f'<div>'
            f'<div style="font-family:Space Mono,monospace;font-size:0.72rem;color:#7eb8f7;">'
            f'{row["wallet"]}</div>'
            f'<div style="font-size:0.68rem;color:#4a6a8a;margin-top:3px;">'
            f'{row["case_name"]} · Hop {int(row["hop_index"])}</div>'
            f'</div>'
            f'<div><div style="font-size:0.6rem;color:#4a6a8a;letter-spacing:1px;">SCORE</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:1.1rem;color:{lvl_color};font-weight:700;">'
            f'{int(row["risk_score"])}</div>'
            f'<div style="background:#2a3040;border-radius:2px;height:3px;margin-top:3px;">'
            f'<div style="background:{lvl_color};width:{score_pct}%;height:3px;border-radius:2px;"></div>'
            f'</div></div>'
            f'<div><div style="font-size:0.6rem;color:#4a6a8a;letter-spacing:1px;">TC DEPOSITS</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:0.95rem;color:#ff6b2b;">'
            f'{int(row["tornado_deposits"])}</div></div>'
            f'<div><div style="font-size:0.6rem;color:#4a6a8a;letter-spacing:1px;">TC USD</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:0.9rem;color:#dce3ec;">'
            f'{fmt_usd(row["tornado_usd"])}</div></div>'
            f'<div><div style="font-size:0.6rem;color:#4a6a8a;letter-spacing:1px;">RECEIVERS</div>'
            f'<div style="font-family:Space Mono,monospace;font-size:0.95rem;color:#dce3ec;">'
            f'{rec}</div></div>'
            f'<div style="text-align:right;">{badge(row["risk_level"])}</div>'
            f'</div>'
        )
        st.markdown(html, unsafe_allow_html=True)

    st.markdown(
        '<div style="font-size:0.7rem;color:#4a6a7a;margin-top:8px;padding:10px 14px;'
        'background:#111418;border-radius:4px;border:1px solid #2a3040;">'
        '<b style="color:#ff6b2b;">SCORING MODEL</b> (max 110 pts) — '
        'Tornado count (40) + Tornado USD (15) + Splitting (25) + Convergence (20) + Value received (10). '
        'Behavioral risk: a wallet personally depositing into Tornado Cash scores higher '
        'than an originator who delegated.</div>',
        unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE 5 — CASE NARRATIVES
# ─────────────────────────────────────────────────────────────────────────────
elif page == "Case Narratives":
    st.markdown("# Case Narratives")
    selected_case = st.selectbox("", list(CASE_COLORS.keys()),
                                 label_visibility="collapsed")
    color = CASE_COLORS[selected_case]

    narratives = {
        "Beanstalk Farms": {
            "date": "April 17, 2022",
            "stolen": "$181M",
            "technique": "Flash Loan Governance Attack",
            "hacker": "0x1c5dcdd006ea78a7e4783f9e6021c32935a10fb4",
            "north_korea": False,
            "stats": [("$75.8M","Laundered"),("271","TC Deposits"),("1","Depositor Wallet"),
                      ("178 min","Duration"),("100 ETH","Primary Chunk"),("62","Risk Score")],
            "story": [
                ("The Attack",
                 "The Beanstalk Farms attacker exploited a critical flaw in the protocol's "
                 "governance mechanism. By taking a $1B flash loan they temporarily acquired "
                 "enough voting power to pass a malicious governance proposal that drained "
                 "the protocol treasury in a single transaction."),
                ("What the system detected",
                 "The primary hacker wallet received the stolen funds and immediately began "
                 "systematic Tornado Cash deposits. In under 3 hours 271 deposits were made: "
                 "247 of exactly 100 ETH ($305,000 each), 14 of 10 ETH, 9 of 1 ETH, and 1 of "
                 "0.1 ETH. This standardized chunk pattern is a textbook signature of automated "
                 "laundering scripts."),
                ("Key finding",
                 "All 271 deposits came from a single wallet with no intermediate splitting. "
                 "The entire $75.8M laundering operation completed in 178 minutes. "
                 "RAPID classification confirmed — fastest case in the dataset."),
            ]
        },
        "Nomad Bridge": {
            "date": "Aug 1, 2022 (hack) / August 2024 (laundering)",
            "stolen": "$190M",
            "technique": "Message Verification Bypass",
            "hacker": "0xbf293d5138a2a1ba407b43672643434c43827179",
            "north_korea": False,
            "stats": [("$27.9M*","Laundered"),("181","TC Deposits"),("191","USDC Senders"),
                      ("0.0","Std Deviation"),("2 years","Patience"),("57","Risk Score")],
            "story": [
                ("The Attack",
                 "The Nomad Bridge hack was unique in that it was not a single attacker. "
                 "A vulnerability in message verification allowed anyone to copy the original "
                 "exploit transaction and drain funds. Over 300 addresses participated making "
                 "attribution complex."),
                ("What the system detected",
                 "The primary exploiter received 191 identical USDC transfers of exactly "
                 "$202,440.73 each with a standard deviation of 0.0. This perfect convergence "
                 "pattern proves automated systematic exploitation. Two years later in August "
                 "2024, $39.75M in DAI was swapped via CoW Protocol and laundered through "
                 "181 Tornado Cash deposits across 3 days."),
                ("Key finding",
                 "The 2-year gap between hack and laundering is forensically significant "
                 "— patience designed to outlast investigative attention. The USDC convergence "
                 "signal (191 wallets sending identical amounts) is the strongest equal-amounts "
                 "pattern in the dataset."),
                ("Pricing note",
                 "Nomad USD figures reflect Aug 2022 hack-date pricing ($1,650/ETH). "
                 "Actual 2024 deposit value is approximately $39.7M. "
                 "Transaction-date pricing is on the Phase 2 roadmap."),
            ]
        },
        "Euler Finance": {
            "date": "March 13, 2023",
            "stolen": "$197M",
            "technique": "Donate/Liquidation Flash Loan",
            "hacker": "0xb66cd966670d962c227b3eaba30a872dbfb995db",
            "north_korea": True,
            "stats": [("$1.7M","Laundered"),("11","TC Deposits"),("$174M","Returned"),
                      ("0.86%","Laundering Rate"),("North Korea","Cross-Case Link"),
                      ("35","Risk Score")],
            "story": [
                ("The Attack",
                 "The Euler Finance case is the most analytically complex in the dataset. "
                 "The attacker exploited a flaw in Euler's donation mechanism to manipulate "
                 "liquidation prices and drain $197M. What followed was not laundering "
                 "but negotiation."),
                ("What the system detected",
                 "The hacker distributed funds to 8 wallets sending $83.7M immediately to "
                 "the Euler Deployer address as a return. Over the following days additional "
                 "funds were returned through multiple paths totaling approximately $174M. "
                 "Only one exploiter wallet made 11 Tornado Cash deposits totaling $1.7M "
                 "— just 0.86% of stolen funds."),
                ("North Korea connection",
                 "The system detected a $155,000 transfer to the Ronin Bridge Exploiter "
                 "address, a known Lazarus Group wallet. Ronin then sent $3,100 back in a "
                 "single transaction — an on-chain encrypted message, a known North Korean "
                 "communication technique. This cross-case link is only visible through "
                 "multi-case infrastructure."),
                ("Key finding",
                 "Euler demonstrates fund return detection, partial laundering identification, "
                 "and cross-case entity linking in a single case. The 0.86% laundering rate "
                 "reflects successful negotiation not a detection failure."),
            ]
        },
        "Harmony Bridge": {
            "date": "June 24, 2022",
            "stolen": "$100M",
            "technique": "Compromised Multi-Sig Keys",
            "hacker": "0x0d043128146654c7683fbf30ac98d7b2285ded00",
            "north_korea": True,
            "stats": [("$93.6M","Laundered"),("780","TC Deposits"),("13","Depositor Wallets"),
                      ("100 ETH","Every Deposit"),("91%","Detection Rate"),
                      ("Lazarus Group","Attribution")],
            "story": [
                ("The Attack",
                 "The Harmony Horizon Bridge hack is attributed to Lazarus Group (APT38), "
                 "the North Korean state-sponsored hacking group. The attackers compromised "
                 "multi-signature private keys to authorize fraudulent bridge transactions "
                 "draining $100M in mixed assets."),
                ("What the system detected",
                 "The primary wallet converted all stolen tokens (ETH, USDC, USDT, DAI, "
                 "SUSHI, AAVE) to native ETH within hours then split funds to 8 intermediate "
                 "wallets. Those wallets each split again to 3 more wallets — 4 of which "
                 "received exactly equal amounts of $7.2M with equal_split TRUE, confirming "
                 "mechanically scripted distribution."),
                ("Tornado Cash phase",
                 "The final 13 Tornado Cash wallets each deposited exactly 60 transactions "
                 "of 100 ETH in sequential batches over 5 days. Every single deposit was "
                 "exactly $120,000. 780 of 857 documented deposits were detected "
                 "— 91% coverage."),
                ("Key finding",
                 "The three-layer equal-splitting architecture and fully uniform 100 ETH "
                 "deposit pattern confirm automated North Korean-style systematic laundering. "
                 "The 9% gap (77 deposits) is attributable to one wallet falling below "
                 "the $10,000 frontier threshold."),
            ]
        },
    }

    n = narratives[selected_case]

    nk_html = ""
    if n["north_korea"]:
        nk_html = (
            '<span style="font-family:Space Mono,monospace;font-size:0.7rem;'
            'color:#ff6b6b;background:#2a0808;padding:3px 10px;border-radius:3px;'
            'border:1px solid #6a1515;">WARNING: NORTH KOREA LINK</span>'
        )

    laundered_val = n["stats"][0][0]

    header_html = (
        f'<div style="background:linear-gradient(135deg,#1a1e25 0%,#1e232b 100%);'
        f'border:1px solid #2a3040;border-left:4px solid {color};'
        f'border-radius:8px;padding:22px 26px;margin-bottom:18px;">'
        f'<div style="display:flex;justify-content:space-between;align-items:flex-start;">'
        f'<div>'
        f'<div style="font-family:Space Mono,monospace;font-size:1.3rem;'
        f'color:{color};font-weight:700;">{selected_case}</div>'
        f'<div style="font-size:0.78rem;color:#4a6a8a;margin-top:4px;">{n["date"]}</div>'
        f'<div style="font-size:0.78rem;color:#6a8aaa;margin-top:6px;">'
        f'Technique: {n["technique"]}</div>'
        f'<div style="font-family:Space Mono,monospace;font-size:0.68rem;'
        f'color:#3a5a7a;margin-top:6px;">Seed: {n["hacker"]}</div>'
        f'</div>'
        f'<div style="text-align:right;">'
        f'{nk_html}'
        f'<div style="font-family:Space Mono,monospace;font-size:1.9rem;'
        f'color:{color};font-weight:700;margin-top:8px;">{laundered_val}</div>'
        f'<div style="font-size:0.68rem;color:#4a6a8a;">LAUNDERED</div>'
        f'</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(header_html, unsafe_allow_html=True)

    cols = st.columns(len(n["stats"]))
    for col,(val,label) in zip(cols, n["stats"]):
        col.markdown(
            f'<div style="background:#1a1e25;border:1px solid #2a3040;border-radius:6px;'
            f'padding:10px 12px;text-align:center;margin-bottom:12px;">'
            f'<div style="font-family:Space Mono,monospace;font-size:0.9rem;'
            f'color:{color};font-weight:700;">{val}</div>'
            f'<div style="font-size:0.62rem;color:#4a6a8a;letter-spacing:1px;margin-top:3px;">'
            f'{label}</div></div>',
            unsafe_allow_html=True)

    for section_title, section_text in n["story"]:
        st.markdown(
            f'<div style="background:#1a1e25;border:1px solid #2a3040;border-radius:6px;'
            f'padding:16px 20px;margin-bottom:10px;">'
            f'<div style="font-family:Space Mono,monospace;font-size:0.68rem;color:{color};'
            f'letter-spacing:2px;text-transform:uppercase;margin-bottom:8px;">{section_title}</div>'
            f'<div style="font-size:0.85rem;color:#b0bfcf;line-height:1.75;">{section_text}</div>'
            f'</div>',
            unsafe_allow_html=True)

    case_wallets = tornado_wallets[tornado_wallets["case_name"]==selected_case].copy()
    if len(case_wallets) > 0:
        st.markdown("<div class='section-title'>Tornado Cash Deposits by Wallet</div>",
                    unsafe_allow_html=True)
        case_wallets = case_wallets.copy()
        case_wallets["short"] = case_wallets["wallet"].apply(lambda x: str(x)[:8]+"...")
        fig_c = px.bar(
            case_wallets, x="short", y="deposit_count",
            color_discrete_sequence=[color], text="deposit_count",
            labels={"short":"Wallet","deposit_count":"Deposits"},
        )
        fig_c.update_traces(textposition="outside",
                            textfont=dict(family="Space Mono",size=10))
        fig_c.update_layout(**plotly_base(), height=250, showlegend=False,
            xaxis=dict(color="#6a8aaa",tickfont=dict(family="Space Mono",size=9)),
            yaxis=dict(gridcolor="#2a3040",color="#6a8aaa"))
        st.plotly_chart(fig_c, use_container_width=True)
