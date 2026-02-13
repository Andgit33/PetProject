import streamlit as st


def inject_theme() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&family=Source+Sans+3:wght@400;500;600;700&display=swap');

        :root {
            --bg: #ffffff;
            --bg-soft: #f7fafc;
            --ink-900: #1a1a1a;
            --ink-700: #303030;
            --ink-600: #4b4b4b;
            --line: #ddd7d9;
            --line-soft: #ece8e9;
            --accent-700: #9f1239;
            --accent-600: #be123c;
            --accent-500: #dc2626;
            --accent-100: #ffe4e6;
            --shadow-soft: 0 6px 18px rgba(29, 17, 19, 0.08);
        }

        .stApp {
            background: var(--bg);
            color: var(--ink-900);
            font-family: 'Source Sans 3', sans-serif;
            --primary-color: var(--accent-600);
        }

        [data-testid='block-container'] {
            max-width: 1180px;
            padding-top: 1.1rem;
            padding-bottom: 2rem;
        }

        h1, h2, h3, h4 {
            font-family: 'Manrope', sans-serif !important;
            color: var(--ink-900);
            letter-spacing: -0.015em;
        }

        p, label {
            color: var(--ink-700);
        }

        .hero-wrap {
            border: none;
            border-radius: 14px;
            padding: 1.2rem 1.3rem;
            background: linear-gradient(180deg, #ffffff 0%, #f8fbfd 100%);
            box-shadow: var(--shadow-soft);
            margin-bottom: 0.8rem;
        }

        .hero-kicker {
            color: var(--accent-600);
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            font-size: 0.73rem;
            margin-bottom: 0.3rem;
        }

        .hero-sub {
            color: var(--ink-600);
            font-size: 1rem;
            margin-top: 0.2rem;
        }

        .subtle-caption {
            color: var(--ink-600);
            font-size: 0.95rem;
            margin-top: -0.15rem;
        }

        /* Remove default heavy edges from bordered containers */
        [data-testid='stVerticalBlockBorderWrapper'] {
            border: none !important;
            box-shadow: none !important;
            background: transparent !important;
            padding: 0 !important;
        }

        .stTabs [data-baseweb='tab-list'] {
            gap: 0.8rem;
            border-bottom: 1px solid var(--line);
            padding: 0 0 0.15rem;
            background: transparent;
        }

        .stTabs [data-baseweb='tab'] {
            border: none;
            border-radius: 0;
            height: 2.2rem;
            padding: 0 0.2rem;
            color: var(--ink-600);
            font-family: 'Manrope', sans-serif;
            font-size: 0.92rem;
            font-weight: 600;
        }

        .stTabs [data-baseweb='tab']:hover {
            color: var(--ink-900);
            background: transparent;
        }

        .stTabs [data-baseweb='tab-highlight'] {
            background: var(--accent-600) !important;
            height: 2.5px !important;
            border-radius: 999px;
        }

        .stTabs [aria-selected='true'] {
            color: var(--ink-900) !important;
            border-bottom: none !important;
        }

        a, a:visited {
            color: var(--accent-600);
        }

        .stTextArea textarea,
        .stTextInput input,
        .stNumberInput input {
            border-radius: 10px !important;
            border: 1px solid var(--line) !important;
            background: #ffffff !important;
            color: var(--ink-900) !important;
            font-size: 0.98rem;
        }

        .stSelectbox [data-baseweb='select'] > div {
            border-radius: 10px !important;
            border: 1px solid var(--line) !important;
            background: #ffffff !important;
            min-height: 40px !important;
            color: var(--ink-900) !important;
        }

        .stTextArea textarea:focus,
        .stTextInput input:focus,
        .stNumberInput input:focus,
        .stSelectbox [data-baseweb='select'] > div:focus-within {
            border-color: var(--accent-500) !important;
            box-shadow: 0 0 0 0.2rem rgba(220, 38, 38, 0.14) !important;
        }

        .stButton > button {
            border-radius: 10px !important;
            min-height: 40px !important;
            border: 1px solid var(--line) !important;
            background: #ffffff !important;
            color: var(--ink-900) !important;
            font-family: 'Manrope', sans-serif !important;
            font-size: 0.9rem !important;
            font-weight: 700 !important;
            letter-spacing: 0.01em;
            transition: border-color 0.16s ease, box-shadow 0.16s ease, transform 0.14s ease;
            box-shadow: none;
        }

        .stButton > button:hover {
            border-color: #b9cbd7 !important;
            box-shadow: 0 4px 10px rgba(19, 42, 53, 0.09);
            transform: translateY(-1px);
        }

        .stButton > button[kind='primary'],
        .stDownloadButton > button[kind='primary'] {
            border: none !important;
            background: linear-gradient(135deg, var(--accent-700) 0%, var(--accent-500) 100%) !important;
            color: #ffffff !important;
        }

        .stDownloadButton > button {
            border-radius: 10px !important;
            min-height: 40px !important;
            border: 1px solid #f2c8cf !important;
            background: #fff5f6 !important;
            color: var(--accent-700) !important;
            font-family: 'Manrope', sans-serif !important;
            font-size: 0.88rem !important;
            font-weight: 700 !important;
            letter-spacing: 0.01em;
            transition: border-color 0.16s ease, box-shadow 0.16s ease, transform 0.14s ease;
            box-shadow: none;
        }

        .stDownloadButton > button:hover {
            border-color: #e9aab5 !important;
            background: #ffecee !important;
        }

        .stButton > button[kind='primary'] *,
        .stDownloadButton > button[kind='primary'] * {
            color: #ffffff !important;
            fill: #ffffff !important;
        }

        .stButton > button:focus,
        .stDownloadButton > button:focus {
            box-shadow: 0 0 0 0.2rem rgba(220, 38, 38, 0.2) !important;
        }

        .stSlider [data-baseweb='slider'] [role='slider'] {
            background: var(--accent-700) !important;
            border-color: var(--accent-700) !important;
        }

        .stSlider [data-baseweb='slider'] > div > div > div {
            background: var(--accent-500) !important;
        }

        .stProgress > div > div > div > div {
            background: linear-gradient(90deg, var(--accent-700) 0%, var(--accent-500) 100%);
        }

        .score-pill {
            display: inline-block;
            border-radius: 999px;
            padding: 0.28rem 0.65rem;
            font-weight: 800;
            font-size: 0.8rem;
            border: none;
            font-family: 'Manrope', sans-serif;
        }

        .chip {
            display: inline-block;
            margin: 0 0.35rem 0.35rem 0;
            border-radius: 999px;
            padding: 0.26rem 0.6rem;
            font-size: 0.82rem;
            background: var(--accent-100);
            color: var(--accent-700);
            border: 1px solid #f2c8cf;
        }

        .dim-label {
            font-weight: 700;
            color: var(--ink-700);
            font-size: 0.84rem;
            margin-bottom: 0.24rem;
        }

        .dim-track {
            width: 100%;
            height: 8px;
            border-radius: 999px;
            background: #eceff2;
            overflow: hidden;
            margin-bottom: 0.22rem;
        }

        .dim-fill {
            height: 100%;
            border-radius: 999px;
        }

        .dim-meta {
            color: var(--ink-600);
            font-size: 0.78rem;
            font-weight: 600;
        }

        [data-baseweb='tag'] {
            border-radius: 999px !important;
            background: var(--accent-100) !important;
            border: 1px solid #f2c8cf !important;
            color: var(--accent-700) !important;
            font-weight: 700 !important;
        }

        [data-testid='stSidebar'] {
            border-right: 1px solid var(--line-soft);
            background: #ffffff;
        }

        [data-testid='stSidebar'] p,
        [data-testid='stSidebar'] li,
        [data-testid='stSidebar'] span,
        [data-testid='stSidebar'] div {
            color: var(--ink-700);
        }

        .stAlert {
            border-radius: 10px !important;
            border: 1px solid var(--line) !important;
            color: var(--ink-900) !important;
        }

        .stExpander {
            border-radius: 10px !important;
            border: 1px solid var(--line-soft) !important;
            background: #ffffff;
        }

        div[data-testid='stMetricValue'] {
            font-family: 'Manrope', sans-serif;
            color: var(--ink-900);
        }

        /* Improve readability for small helper labels */
        [data-testid='stCaptionContainer'] p,
        .stCaption {
            color: var(--ink-600) !important;
            font-size: 0.9rem !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
