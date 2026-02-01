"""
Project Analysis Page

Provides detailed analysis of planning commission projects including:
- Filtering by type, status, and date range
- Public engagement metrics
- Approval rate analysis
- Project timeline visualization
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
from utils.database import get_connection
from utils.visualizations import (
    create_project_timeline,
    create_approval_rate_bar_chart,
    create_engagement_comparison_chart
)

# Page config
st.set_page_config(
    page_title="Project Analysis",
    page_icon="🏗️",
    layout="wide"
)

st.title("🏗️ Project Analysis")
st.markdown("Analyze planning commission projects, outcomes, and public engagement patterns.")

# Initialize database connection
conn = get_connection()

# Sidebar filters
st.sidebar.header("Filters")

# Get filter options from database
project_types = pd.read_sql_query(
    "SELECT DISTINCT project_type FROM projects ORDER BY project_type",
    conn
)['project_type'].tolist()

statuses = pd.read_sql_query(
    "SELECT DISTINCT current_status FROM projects WHERE current_status IS NOT NULL ORDER BY current_status",
    conn
)['current_status'].tolist()

# Date range filter
min_date = pd.read_sql_query(
    "SELECT MIN(first_meeting_date) as min_date FROM projects",
    conn
).iloc[0]['min_date']

max_date = pd.read_sql_query(
    "SELECT MAX(COALESCE(final_vote_date, first_meeting_date)) as max_date FROM projects",
    conn
).iloc[0]['max_date']

if min_date and max_date:
    min_date = pd.to_datetime(min_date).date()
    max_date = pd.to_datetime(max_date).date()
    
    date_range = st.sidebar.date_input(
        "Meeting Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
else:
    st.warning("No date information available in projects data.")
    date_range = None

# Type filter
selected_types = st.sidebar.multiselect(
    "Project Type",
    options=project_types,
    default=project_types
)

# Status filter
selected_statuses = st.sidebar.multiselect(
    "Project Status",
    options=statuses,
    default=statuses
)

# Build filtered query
type_filter = "','".join(selected_types) if selected_types else "''"
status_filter = "','".join(selected_statuses) if selected_statuses else "''"

if date_range and len(date_range) == 2:
    date_condition = f"AND first_meeting_date BETWEEN '{date_range[0]}' AND '{date_range[1]}'"
else:
    date_condition = ""

# Main query for filtered projects
filtered_query = f"""
    SELECT 
        p.project_id,
        p.project_name,
        p.project_type,
        p.current_status,
        p.vote_result,
        p.first_meeting_date,
        p.final_vote_date,
        p.total_meetings,
        COUNT(DISTINCT pub.public_comment_id) as public_comments,
        SUM(CASE WHEN pub.position = 'Support' THEN 1 ELSE 0 END) as support_count,
        SUM(CASE WHEN pub.position = 'Opposition' THEN 1 ELSE 0 END) as opposition_count,
        SUM(CASE WHEN pub.position = 'Neutral' THEN 1 ELSE 0 END) as neutral_count
    FROM projects p
    LEFT JOIN meetings m ON p.project_id = m.project_id
    LEFT JOIN public pub ON m.discussion_id = pub.discussion_id
    WHERE p.project_type IN ('{type_filter}')
        AND p.current_status IN ('{status_filter}')
        {date_condition}
    GROUP BY p.project_id
    ORDER BY p.first_meeting_date DESC
"""

projects_df = pd.read_sql_query(filtered_query, conn)

# Display metrics
st.header("Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Projects", len(projects_df))

with col2:
    approved = len(projects_df[projects_df['vote_result'] == 'Approved'])
    approval_rate = (approved / len(projects_df) * 100) if len(projects_df) > 0 else 0
    st.metric("Approval Rate", f"{approval_rate:.1f}%")

with col3:
    avg_comments = projects_df['public_comments'].mean()
    st.metric("Avg Public Comments", f"{avg_comments:.1f}")

with col4:
    avg_meetings = projects_df['total_meetings'].mean()
    st.metric("Avg Meetings/Project", f"{avg_meetings:.1f}")

st.markdown("---")

# Project timeline visualization
st.subheader("Project Timelines")

timeline_df = projects_df[projects_df['final_vote_date'].notna()].copy()

if not timeline_df.empty:
    fig = create_project_timeline(timeline_df)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No completed projects in selected filters.")

st.markdown("---")

# Approval rates by project type
st.subheader("Approval Rates by Project Type")

approval_by_type = pd.read_sql_query(f"""
    SELECT 
        project_type,
        COUNT(*) as total_projects,
        SUM(CASE WHEN vote_result = 'Approved' THEN 1 ELSE 0 END) as approved,
        ROUND(100.0 * SUM(CASE WHEN vote_result = 'Approved' THEN 1 ELSE 0 END) / COUNT(*), 1) as approval_rate
    FROM projects
    WHERE vote_result IS NOT NULL
        AND project_type IN ('{type_filter}')
        {date_condition}
    GROUP BY project_type
    HAVING COUNT(*) > 0
    ORDER BY approval_rate DESC
""", conn)

if not approval_by_type.empty:
    col1, col2 = st.columns([2, 1])
    
    with col1:
        fig = create_approval_rate_bar_chart(
            approval_by_type,
            x_col='project_type',
            y_col='approval_rate',
            title="Approval Rate by Project Type"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.dataframe(
            approval_by_type[['project_type', 'total_projects', 'approval_rate']],
            hide_index=True,
            use_container_width=True
        )
else:
    st.info("No completed projects to analyze.")

st.markdown("---")

# Public engagement analysis
st.subheader("Public Engagement Impact")

engagement_analysis = pd.read_sql_query(f"""
    SELECT 
        CASE 
            WHEN opposition_count = 0 THEN 'No Opposition'
            WHEN opposition_count = 1 THEN '1 Opposition Comment'
            WHEN opposition_count BETWEEN 2 AND 3 THEN '2-3 Opposition Comments'
            ELSE '4+ Opposition Comments'
        END as opposition_level,
        COUNT(*) as total_projects,
        SUM(CASE WHEN vote_result = 'Approved' THEN 1 ELSE 0 END) as approved,
        ROUND(100.0 * SUM(CASE WHEN vote_result = 'Approved' THEN 1 ELSE 0 END) / COUNT(*), 1) as approval_rate
    FROM (
        SELECT 
            p.project_id,
            p.vote_result,
            COUNT(CASE WHEN pub.position = 'Opposition' THEN 1 END) as opposition_count
        FROM projects p
        LEFT JOIN meetings m ON p.project_id = m.project_id
        LEFT JOIN public pub ON m.discussion_id = pub.discussion_id
        WHERE p.vote_result IS NOT NULL
            AND p.project_type IN ('{type_filter}')
            {date_condition}
        GROUP BY p.project_id
    )
    GROUP BY opposition_level
    ORDER BY 
        CASE opposition_level
            WHEN 'No Opposition' THEN 1
            WHEN '1 Opposition Comment' THEN 2
            WHEN '2-3 Opposition Comments' THEN 3
            ELSE 4
        END
""", conn)

if not engagement_analysis.empty:
    col1, col2 = st.columns([2, 1])
    
    with col1:
        fig = px.bar(
            engagement_analysis,
            x='opposition_level',
            y='approval_rate',
            title="How Does Public Opposition Affect Approval Rates?",
            text='approval_rate',
            color='approval_rate',
            color_continuous_scale='RdYlGn'
        )
        fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig.update_layout(showlegend=False, yaxis_range=[0, 110])
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("**Key Insight:**")
        st.dataframe(
            engagement_analysis[['opposition_level', 'total_projects', 'approval_rate']],
            hide_index=True,
            use_container_width=True
        )
        
        # Calculate correlation insight
        if len(engagement_analysis) >= 2:
            no_opp_rate = engagement_analysis[
                engagement_analysis['opposition_level'] == 'No Opposition'
            ]['approval_rate'].values
            
            with_opp_rate = engagement_analysis[
                engagement_analysis['opposition_level'] != 'No Opposition'
            ]['approval_rate'].mean()
            
            if len(no_opp_rate) > 0:
                diff = no_opp_rate[0] - with_opp_rate
                st.metric(
                    "Opposition Impact",
                    f"{abs(diff):.1f}%",
                    f"{'Lower' if diff > 0 else 'Higher'} approval with opposition"
                )

st.markdown("---")

# Detailed project table
st.subheader("Project Details")

# Add search functionality
search_term = st.text_input("🔍 Search projects by name or type")

display_df = projects_df.copy()
if search_term:
    display_df = display_df[
        display_df['project_name'].str.contains(search_term, case=False, na=False) |
        display_df['project_type'].str.contains(search_term, case=False, na=False)
    ]

# Column selection
columns_to_show = st.multiselect(
    "Select columns to display",
    options=[
        'project_name', 'project_type', 'current_status', 'vote_result',
        'first_meeting_date', 'final_vote_date', 'total_meetings',
        'public_comments', 'support_count', 'opposition_count'
    ],
    default=[
        'project_name', 'project_type', 'current_status', 'vote_result',
        'public_comments', 'support_count', 'opposition_count'
    ]
)

if columns_to_show:
    st.dataframe(
        display_df[columns_to_show],
        use_container_width=True,
        hide_index=True
    )

    # Download button
    csv = display_df[columns_to_show].to_csv(index=False)
    st.download_button(
        label="📥 Download Filtered Data as CSV",
        data=csv,
        file_name=f"project_analysis_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
else:
    st.warning("Please select at least one column to display.")

# Project detail expander
st.markdown("---")
st.subheader("Individual Project Deep Dive")

selected_project = st.selectbox(
    "Select a project to view details",
    options=projects_df['project_name'].tolist(),
    index=0 if len(projects_df) > 0 else None
)

if selected_project:
    project_data = projects_df[projects_df['project_name'] == selected_project].iloc[0]
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Status", project_data['current_status'])
        st.metric("Vote Result", project_data['vote_result'] if pd.notna(project_data['vote_result']) else "Pending")
    
    with col2:
        st.metric("Total Meetings", int(project_data['total_meetings']))
        st.metric("Public Comments", int(project_data['public_comments']))
    
    with col3:
        st.metric("Support", int(project_data['support_count']))
        st.metric("Opposition", int(project_data['opposition_count']))
    
    # Get detailed comments for this project
    project_id = project_data['project_id']
    
    comments_query = f"""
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
        ORDER BY m.meeting_date
    """
    
    comments_df = pd.read_sql_query(comments_query, conn)
    
    if not comments_df.empty:
        st.markdown("#### Public Comments")
        st.dataframe(comments_df, use_container_width=True, hide_index=True)
    else:
        st.info("No public comments recorded for this project.")
