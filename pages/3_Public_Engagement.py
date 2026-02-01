"""
Public Engagement Analysis Page

Analyzes patterns in public participation including:
- Who speaks at meetings
- What concerns are most common
- How engagement varies by project type
- Speaker demographics and positions
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.database import get_connection
from utils.visualizations import (
    create_public_concern_pie_chart,
    create_engagement_comparison_chart
)

# Page config
st.set_page_config(
    page_title="Public Engagement",
    page_icon="🗣️",
    layout="wide"
)

st.title("🗣️ Public Engagement Analysis")
st.markdown("Understand who participates in planning commission meetings and what they care about.")

# Initialize database
conn = get_connection()

# Overview metrics
st.header("Engagement Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    total_comments = pd.read_sql_query(
        "SELECT COUNT(*) as cnt FROM public",
        conn
    ).iloc[0]['cnt']
    st.metric("Total Comments", total_comments)

with col2:
    unique_speakers = pd.read_sql_query(
        "SELECT COUNT(DISTINCT speaker_name) as cnt FROM public WHERE speaker_name != 'Anonymous'",
        conn
    ).iloc[0]['cnt']
    st.metric("Unique Speakers", unique_speakers)

with col3:
    support_pct = pd.read_sql_query(
        "SELECT ROUND(100.0 * SUM(CASE WHEN position = 'Support' THEN 1 ELSE 0 END) / COUNT(*), 1) as pct FROM public",
        conn
    ).iloc[0]['pct']
    st.metric("Support %", f"{support_pct}%")

with col4:
    opposition_pct = pd.read_sql_query(
        "SELECT ROUND(100.0 * SUM(CASE WHEN position = 'Opposition' THEN 1 ELSE 0 END) / COUNT(*), 1) as pct FROM public",
        conn
    ).iloc[0]['pct']
    st.metric("Opposition %", f"{opposition_pct}%")

st.markdown("---")

# Speaker type analysis
st.subheader("Who Participates?")

speaker_analysis = pd.read_sql_query("""
    SELECT 
        speaker_type,
        COUNT(*) as comment_count,
        ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM public), 1) as percentage,
        ROUND(100.0 * SUM(CASE WHEN position = 'Support' THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_support,
        ROUND(100.0 * SUM(CASE WHEN position = 'Opposition' THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_opposition,
        ROUND(100.0 * SUM(CASE WHEN position = 'Neutral' THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_neutral
    FROM public
    GROUP BY speaker_type
    ORDER BY comment_count DESC
""", conn)

col1, col2 = st.columns([1, 1])

with col1:
    # Pie chart of speaker types
    fig = px.pie(
        speaker_analysis,
        names='speaker_type',
        values='comment_count',
        title="Comments by Speaker Type",
        hole=0.4
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Stacked bar chart of positions by speaker type
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Support',
        x=speaker_analysis['speaker_type'],
        y=speaker_analysis['pct_support'],
        marker_color='#2ecc71'
    ))
    
    fig.add_trace(go.Bar(
        name='Neutral',
        x=speaker_analysis['speaker_type'],
        y=speaker_analysis['pct_neutral'],
        marker_color='#95a5a6'
    ))
    
    fig.add_trace(go.Bar(
        name='Opposition',
        x=speaker_analysis['speaker_type'],
        y=speaker_analysis['pct_opposition'],
        marker_color='#e74c3c'
    ))
    
    fig.update_layout(
        barmode='stack',
        title="Position Distribution by Speaker Type",
        xaxis_title="Speaker Type",
        yaxis_title="Percentage (%)",
        yaxis_range=[0, 100]
    )
    
    st.plotly_chart(fig, use_container_width=True)

# Show detailed table
st.dataframe(speaker_analysis, use_container_width=True, hide_index=True)

st.markdown("---")

# Common concerns analysis
st.subheader("What Are People Concerned About?")

concerns_analysis = pd.read_sql_query("""
    SELECT 
        concerns_raised,
        COUNT(*) as frequency,
        ROUND(100.0 * SUM(CASE WHEN position = 'Opposition' THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_opposition,
        ROUND(100.0 * SUM(CASE WHEN position = 'Support' THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_support
    FROM public
    GROUP BY concerns_raised
    ORDER BY frequency DESC
""", conn)

col1, col2 = st.columns([1, 1])

with col1:
    # Bar chart of concern frequency
    fig = px.bar(
        concerns_analysis.head(10),
        x='concerns_raised',
        y='frequency',
        title="Top 10 Public Concerns",
        text='frequency',
        color='frequency',
        color_continuous_scale='Blues'
    )
    fig.update_traces(textposition='outside')
    fig.update_layout(showlegend=False, xaxis_title="Concern Type", yaxis_title="Mentions")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Opposition rate by concern
    fig = px.scatter(
        concerns_analysis,
        x='frequency',
        y='pct_opposition',
        size='frequency',
        text='concerns_raised',
        title="Concern Frequency vs Opposition Rate",
        labels={'pct_opposition': 'Opposition Rate (%)', 'frequency': 'Number of Mentions'}
    )
    fig.update_traces(textposition='top center')
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# Engagement by project type
st.subheader("Engagement Patterns by Project Type")

engagement_by_type = pd.read_sql_query("""
    SELECT 
        p.project_type,
        COUNT(DISTINCT pub.public_comment_id) as total_comments,
        COUNT(DISTINCT pub.speaker_name) as unique_speakers,
        ROUND(AVG(CASE WHEN pub.position IS NOT NULL THEN 1.0 ELSE 0 END), 2) as avg_comments_per_project,
        SUM(CASE WHEN pub.position = 'Support' THEN 1 ELSE 0 END) as support_count,
        SUM(CASE WHEN pub.position = 'Opposition' THEN 1 ELSE 0 END) as opposition_count,
        SUM(CASE WHEN pub.position = 'Neutral' THEN 1 ELSE 0 END) as neutral_count
    FROM projects p
    LEFT JOIN meetings m ON p.project_id = m.project_id
    LEFT JOIN public pub ON m.discussion_id = pub.discussion_id
    GROUP BY p.project_type
    HAVING total_comments > 0
    ORDER BY total_comments DESC
""", conn)

if not engagement_by_type.empty:
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Grouped bar chart of support vs opposition by project type
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            name='Support',
            x=engagement_by_type['project_type'],
            y=engagement_by_type['support_count'],
            marker_color='#2ecc71'
        ))
        
        fig.add_trace(go.Bar(
            name='Opposition',
            x=engagement_by_type['project_type'],
            y=engagement_by_type['opposition_count'],
            marker_color='#e74c3c'
        ))
        
        fig.add_trace(go.Bar(
            name='Neutral',
            x=engagement_by_type['project_type'],
            y=engagement_by_type['neutral_count'],
            marker_color='#95a5a6'
        ))
        
        fig.update_layout(
            barmode='group',
            title="Support vs Opposition by Project Type",
            xaxis_title="Project Type",
            yaxis_title="Number of Comments"
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.dataframe(
            engagement_by_type[['project_type', 'total_comments', 'unique_speakers']],
            hide_index=True,
            use_container_width=True
        )
else:
    st.info("No public engagement data available.")

st.markdown("---")

# Most active speakers
st.subheader("Most Active Participants")

active_speakers = pd.read_sql_query("""
    SELECT 
        speaker_name,
        speaker_type,
        COUNT(*) as comment_count,
        GROUP_CONCAT(DISTINCT position) as positions_taken,
        GROUP_CONCAT(DISTINCT concerns_raised) as concerns
    FROM public
    WHERE speaker_name != 'Anonymous'
    GROUP BY speaker_name, speaker_type
    HAVING comment_count > 1
    ORDER BY comment_count DESC
    LIMIT 20
""", conn)

if not active_speakers.empty:
    st.dataframe(active_speakers, use_container_width=True, hide_index=True)
    
    st.info("""
    **Privacy Note:** This data comes from public meeting records. 
    Speakers who participated in public comment sessions are listed as they 
    identified themselves in official transcripts.
    """)
else:
    st.info("No repeat participants found in the data.")

st.markdown("---")

# Concerns by project - detailed view
st.subheader("Explore Concerns by Specific Projects")

# Get list of projects with public comments
projects_with_comments = pd.read_sql_query("""
    SELECT DISTINCT p.project_name, p.project_id
    FROM projects p
    JOIN meetings m ON p.project_id = m.project_id
    JOIN public pub ON m.discussion_id = pub.discussion_id
    ORDER BY p.project_name
""", conn)

if not projects_with_comments.empty:
    selected_project = st.selectbox(
        "Select a project to view public comments",
        options=projects_with_comments['project_name'].tolist()
    )
    
    if selected_project:
        project_id = projects_with_comments[
            projects_with_comments['project_name'] == selected_project
        ].iloc[0]['project_id']
        
        project_comments = pd.read_sql_query(f"""
            SELECT 
                pub.speaker_name,
                pub.speaker_type,
                pub.position,
                pub.concerns_raised,
                pub.comment_summary,
                m.meeting_date
            FROM public pub
            JOIN meetings m ON pub.discussion_id = m.discussion_id
            WHERE m.project_id = '{project_id}'
            ORDER BY m.meeting_date, pub.position
        """, conn)
        
        # Summary metrics for this project
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Comments", len(project_comments))
        
        with col2:
            support = len(project_comments[project_comments['position'] == 'Support'])
            st.metric("Support", support)
        
        with col3:
            opposition = len(project_comments[project_comments['position'] == 'Opposition'])
            st.metric("Opposition", opposition)
        
        # Show all comments
        st.dataframe(project_comments, use_container_width=True, hide_index=True)
        
        # Download option
        csv = project_comments.to_csv(index=False)
        st.download_button(
            label="📥 Download Project Comments as CSV",
            data=csv,
            file_name=f"comments_{selected_project.replace(' ', '_')}.csv",
            mime="text/csv"
        )
else:
    st.info("No projects with public comments found.")

# Footer insights
st.markdown("---")
st.subheader("Key Insights")

col1, col2 = st.columns(2)

with col1:
    st.markdown("#### Engagement Patterns")
    st.markdown("""
    - **Most active group:** Check the speaker type distribution above
    - **Common concerns:** See the top concerns chart
    - **Position balance:** Review support vs opposition metrics
    """)

with col2:
    st.markdown("#### Implications")
    st.markdown("""
    - Projects with higher public engagement may face more scrutiny
    - Opposition from organized groups may indicate broader community concerns
    - Neutral comments often ask clarifying questions or raise procedural issues
    """)
