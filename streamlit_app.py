"""Planning Commission Analytics Dashboard - Homepage"""

import streamlit as st
import pandas as pd
from utils.database import get_connection
from utils.queries import get_project_summary, get_commissioner_stats

# Page config
st.set_page_config(
    page_title="Planning Commission Analytics",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database
conn = get_connection()

# Header
st.title("🏛️ Planning Commission Analytics Dashboard")
st.markdown("### Data-Driven Insights into Local Government Decision-Making")

# Sidebar info
with st.sidebar:
    st.markdown("## About This Dashboard")
    st.info("""
    This dashboard analyzes planning commission meetings using AI-extracted data
    from meeting transcripts and official records.

    **Navigate using the pages above** to explore:
    - Commissioner voting patterns
    - Project analysis and outcomes
    - Public engagement metrics
    - Custom data queries
    """)

    st.markdown("---")
    st.markdown("**Data Source:** Planning Commission Meeting Transcripts")
    st.markdown("**Extraction Method:** LLM Analysis")
    st.markdown("**Last Updated:** January 2026")

# Key metrics
st.header("Dashboard Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    total_projects = pd.read_sql_query(
        "SELECT COUNT(*) as cnt FROM projects",
        conn
    ).iloc[0]['cnt']
    st.metric("Total Projects", total_projects)

with col2:
    approved = pd.read_sql_query(
        "SELECT COUNT(*) as cnt FROM projects WHERE vote_result = 'Approved'",
        conn
    ).iloc[0]['cnt']
    approval_rate = round(100 * approved / total_projects, 1) if total_projects > 0 else 0
    st.metric("Approval Rate", f"{approval_rate}%")

with col3:
    total_commissioners = pd.read_sql_query(
        "SELECT COUNT(DISTINCT commissioner_name) as cnt FROM votes",
        conn
    ).iloc[0]['cnt']
    st.metric("Active Commissioners", total_commissioners)

with col4:
    total_comments = pd.read_sql_query(
        "SELECT COUNT(*) as cnt FROM public",
        conn
    ).iloc[0]['cnt']
    st.metric("Public Comments", total_comments)

st.markdown("---")

# Recent projects table
st.subheader("Recent Projects")

recent_projects = pd.read_sql_query("""
    SELECT
        project_name,
        project_type,
        current_status,
        vote_result,
        first_meeting_date,
        final_vote_date
    FROM projects
    ORDER BY first_meeting_date DESC
    LIMIT 10
""", conn)

st.dataframe(recent_projects, use_container_width=True)

# Commissioner summary
st.subheader("Commissioner Overview")

commissioner_stats = pd.read_sql_query(
    get_commissioner_stats(),
    conn
)

# Display as columns for visual appeal
cols = st.columns(len(commissioner_stats))
for idx, (_, row) in enumerate(commissioner_stats.iterrows()):
    with cols[idx]:
        st.metric(
            row['commissioner_name'],
            f"{row['approval_rate']}%",
            f"{row['total_votes']} votes"
        )

# Quick insights
st.markdown("---")
st.subheader("Quick Insights")

col1, col2 = st.columns(2)

with col1:
    st.markdown("#### Most Active Project Types")
    project_types = pd.read_sql_query("""
        SELECT
            project_type,
            COUNT(*) as count
        FROM projects
        GROUP BY project_type
        ORDER BY count DESC
        LIMIT 5
    """, conn)
    st.dataframe(project_types, hide_index=True)

with col2:
    st.markdown("#### Top Public Concerns")
    concerns = pd.read_sql_query("""
        SELECT
            concerns_raised,
            COUNT(*) as mentions
        FROM public
        GROUP BY concerns_raised
        ORDER BY mentions DESC
        LIMIT 5
    """, conn)
    st.dataframe(concerns, hide_index=True)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p>Built with Streamlit | Deployed on Streamlit Community Cloud</p>
    <p>Source code available on GitHub</p>
</div>
""", unsafe_allow_html=True)