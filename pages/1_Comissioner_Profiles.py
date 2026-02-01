"""Commissioner Profiles Page"""

import streamlit as st
import pandas as pd
import plotly.express as px
from utils.database import get_connection
from utils.queries import get_voting_alignment

st.set_page_config(page_title="Commissioner Profiles", page_icon="👥", layout="wide")

conn = get_connection()

st.title("👥 Commissioner Profiles")

# Get list of commissioners
commissioners = pd.read_sql_query(
    "SELECT DISTINCT commissioner_name FROM votes ORDER BY commissioner_name",
    conn
)['commissioner_name'].tolist()

# Commissioner selector
selected_commissioner = st.selectbox("Select a Commissioner", commissioners)

if selected_commissioner:
    # Voting statistics
    st.header(f"Profile:{selected_commissioner}")

    vote_stats = pd.read_sql_query(f"""
        SELECT
            COUNT(*) as total_votes,
            SUM(CASE WHEN vote_cast = 'Aye' THEN 1 ELSE 0 END) as approvals,
            SUM(CASE WHEN vote_cast = 'Nay' THEN 1 ELSE 0 END) as denials,
            SUM(CASE WHEN vote_cast = 'Abstain' THEN 1 ELSE 0 END) as abstentions,
            ROUND(100.0 * SUM(CASE WHEN vote_cast = 'Aye' THEN 1 ELSE 0 END) /
                  COUNT(*), 1) as approval_rate
        FROM votes
        WHERE commissioner_name = '{selected_commissioner}'
            AND vote_cast != 'Absent'
    """, conn)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Votes", int(vote_stats.iloc[0]['total_votes']))
    with col2:
        st.metric("Approvals", int(vote_stats.iloc[0]['approvals']))
    with col3:
        st.metric("Denials", int(vote_stats.iloc[0]['denials']))
    with col4:
        st.metric("Approval Rate", f"{vote_stats.iloc[0]['approval_rate']}%")

    # Topic focus
    st.subheader("Topic Focus Areas")
    topics = pd.read_sql_query(f"""
        SELECT
            key_topics,
            COUNT(*) as mentions,
            GROUP_CONCAT(DISTINCT comment_type) as comment_types
        FROM commissioners
        WHERE commissioner_name = '{selected_commissioner}'
        GROUP BY key_topics
        ORDER BY mentions DESC
    """, conn)

    if not topics.empty:
        fig = px.bar(topics, x='key_topics', y='mentions',
                     title="Most Discussed Topics")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No detailed comment data available for this commissioner.")

    # Voting alignment
    st.subheader("Voting Alignment with Colleagues")
    alignment = pd.read_sql_query(f"""
        WITH vote_pairs AS (
            SELECT
                v2.commissioner_name as colleague,
                CASE WHEN v1.vote_cast = v2.vote_cast THEN 1 ELSE 0 END as agreed
            FROM votes v1
            JOIN votes v2 ON v1.project_id = v2.project_id
            WHERE v1.commissioner_name = '{selected_commissioner}'
                AND v2.commissioner_name != '{selected_commissioner}'
                AND v1.vote_cast != 'Absent'
                AND v2.vote_cast != 'Absent'
        )
        SELECT
            colleague,
            COUNT(*) as votes_together,
            SUM(agreed) as times_agreed,
            ROUND(100.0 * SUM(agreed) / COUNT(*), 1) as agreement_rate
        FROM vote_pairs
        GROUP BY colleague
        ORDER BY agreement_rate DESC
    """, conn)

    if not alignment.empty:
        fig = px.bar(alignment, x='colleague', y='agreement_rate',
                     title="Agreement Rate with Other Commissioners (%)")
        st.plotly_chart(fig, use_container_width=True)