"""
Custom Query Interface Page

Allows users to:
- Run custom SQL queries on the planning commission database
- Use pre-built query templates
- Export results as CSV
- Save favorite queries (future feature)
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from utils.database import get_connection

# Page config
st.set_page_config(
    page_title="Custom Query",
    page_icon="🔍",
    layout="wide"
)

st.title("🔍 Custom SQL Query Interface")
st.markdown("Run custom queries to explore the planning commission data in detail.")

# Initialize database
conn = get_connection()

# Sidebar with database schema
with st.sidebar:
    st.header("Database Schema")
    
    st.subheader("📋 Projects Table")
    st.code("""
project_id
project_name
applicant_name
project_address
project_type
project_description
first_meeting_date
last_meeting_date
total_meetings
current_status
final_vote_date
vote_result
    """, language="text")
    
    st.subheader("🗳️ Votes Table")
    st.code("""
vote_id
project_id
meeting_date
vote_type
commissioner_name
vote_cast
vote_outcome
vote_count
    """, language="text")
    
    st.subheader("👥 Commissioners Table")
    st.code("""
comment_id
discussion_id
commissioner_name
comment_type
comment_summary
position_indicated
key_topics
    """, language="text")
    
    st.subheader("🗣️ Public Table")
    st.code("""
public_comment_id
discussion_id
speaker_name
speaker_type
position
comment_summary
concerns_raised
time_spoken
    """, language="text")
    
    st.subheader("📅 Meetings Table")
    st.code("""
discussion_id
project_id
meeting_date
agenda_item_number
discussion_type
staff_recommendation
key_issues_discussed
conditions_proposed
    """, language="text")

# Main content area
st.header("Query Templates")
st.markdown("Select a pre-built query or write your own SQL below.")

# Query templates
query_templates = {
    "Show All Projects": {
        "query": "SELECT * FROM projects ORDER BY first_meeting_date DESC LIMIT 100;",
        "description": "View all projects with basic information"
    },
    
    "Commissioner Voting Records": {
        "query": """
SELECT 
    commissioner_name,
    COUNT(*) as total_votes,
    SUM(CASE WHEN vote_cast = 'Aye' THEN 1 ELSE 0 END) as approvals,
    SUM(CASE WHEN vote_cast = 'Nay' THEN 1 ELSE 0 END) as denials,
    ROUND(100.0 * SUM(CASE WHEN vote_cast = 'Aye' THEN 1 ELSE 0 END) / COUNT(*), 1) as approval_rate
FROM votes
WHERE vote_cast != 'Absent'
GROUP BY commissioner_name
ORDER BY approval_rate DESC;
        """,
        "description": "Summary of each commissioner's voting record"
    },
    
    "Voting Alignment Matrix": {
        "query": """
WITH vote_pairs AS (
    SELECT 
        v1.commissioner_name as commissioner_1,
        v2.commissioner_name as commissioner_2,
        CASE WHEN v1.vote_cast = v2.vote_cast THEN 1 ELSE 0 END as agreed
    FROM votes v1
    JOIN votes v2 ON v1.project_id = v2.project_id 
        AND v1.commissioner_name < v2.commissioner_name
    WHERE v1.vote_cast != 'Absent' AND v2.vote_cast != 'Absent'
)
SELECT 
    commissioner_1,
    commissioner_2,
    COUNT(*) as votes_together,
    SUM(agreed) as times_agreed,
    ROUND(100.0 * SUM(agreed) / COUNT(*), 1) as agreement_rate
FROM vote_pairs
GROUP BY commissioner_1, commissioner_2
ORDER BY agreement_rate DESC;
        """,
        "description": "Shows which commissioners vote together most often"
    },
    
    "Projects with Most Public Engagement": {
        "query": """
SELECT 
    p.project_name,
    p.project_type,
    p.vote_result,
    COUNT(DISTINCT pub.public_comment_id) as total_comments,
    SUM(CASE WHEN pub.position = 'Support' THEN 1 ELSE 0 END) as support,
    SUM(CASE WHEN pub.position = 'Opposition' THEN 1 ELSE 0 END) as opposition,
    SUM(CASE WHEN pub.position = 'Neutral' THEN 1 ELSE 0 END) as neutral
FROM projects p
JOIN meetings m ON p.project_id = m.project_id
JOIN public pub ON m.discussion_id = pub.discussion_id
GROUP BY p.project_id
ORDER BY total_comments DESC
LIMIT 20;
        """,
        "description": "Projects ranked by number of public comments"
    },
    
    "Approval Rates by Project Type": {
        "query": """
SELECT 
    project_type,
    COUNT(*) as total_projects,
    SUM(CASE WHEN vote_result = 'Approved' THEN 1 ELSE 0 END) as approved,
    SUM(CASE WHEN vote_result = 'Denied' THEN 1 ELSE 0 END) as denied,
    ROUND(100.0 * SUM(CASE WHEN vote_result = 'Approved' THEN 1 ELSE 0 END) / COUNT(*), 1) as approval_rate
FROM projects
WHERE vote_result IS NOT NULL
GROUP BY project_type
ORDER BY total_projects DESC;
        """,
        "description": "Success rates for different types of projects"
    },
    
    "Most Common Public Concerns": {
        "query": """
SELECT 
    concerns_raised,
    COUNT(*) as frequency,
    ROUND(100.0 * SUM(CASE WHEN position = 'Opposition' THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_opposition,
    ROUND(100.0 * SUM(CASE WHEN position = 'Support' THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_support
FROM public
GROUP BY concerns_raised
ORDER BY frequency DESC
LIMIT 20;
        """,
        "description": "What concerns are raised most frequently"
    },
    
    "Commissioner Topic Expertise": {
        "query": """
SELECT 
    commissioner_name,
    key_topics,
    COUNT(*) as mentions,
    GROUP_CONCAT(DISTINCT comment_type) as comment_types
FROM commissioners
GROUP BY commissioner_name, key_topics
ORDER BY commissioner_name, mentions DESC;
        """,
        "description": "Topics each commissioner focuses on"
    },
    
    "Project Timeline Analysis": {
        "query": """
SELECT 
    project_name,
    project_type,
    first_meeting_date,
    final_vote_date,
    total_meetings,
    julianday(final_vote_date) - julianday(first_meeting_date) as days_to_decision,
    vote_result
FROM projects
WHERE final_vote_date IS NOT NULL
ORDER BY days_to_decision DESC;
        """,
        "description": "How long projects take from first mention to decision"
    },
    
    "Opposition vs Approval Outcome": {
        "query": """
SELECT 
    p.project_name,
    p.project_type,
    p.vote_result,
    COUNT(CASE WHEN pub.position = 'Opposition' THEN 1 END) as opposition_count,
    COUNT(CASE WHEN pub.position = 'Support' THEN 1 END) as support_count,
    COUNT(DISTINCT pub.public_comment_id) as total_comments
FROM projects p
LEFT JOIN meetings m ON p.project_id = m.project_id
LEFT JOIN public pub ON m.discussion_id = pub.discussion_id
WHERE p.vote_result IS NOT NULL
GROUP BY p.project_id
HAVING total_comments > 0
ORDER BY opposition_count DESC;
        """,
        "description": "Correlation between public opposition and project outcomes"
    },
    
    "Staff Recommendations vs Final Decisions": {
        "query": """
SELECT 
    m.staff_recommendation,
    p.vote_result,
    COUNT(*) as frequency,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY m.staff_recommendation), 1) as percentage
FROM meetings m
JOIN projects p ON m.project_id = p.project_id
WHERE p.vote_result IS NOT NULL
GROUP BY m.staff_recommendation, p.vote_result
ORDER BY m.staff_recommendation, frequency DESC;
        """,
        "description": "How often does the commission follow staff recommendations"
    }
}

# Template selector
selected_template = st.selectbox(
    "Choose a query template:",
    options=["Custom Query"] + list(query_templates.keys()),
    index=0
)

# Display template description
if selected_template != "Custom Query":
    st.info(f"📊 **Description:** {query_templates[selected_template]['description']}")

# Query editor
st.subheader("SQL Query")

if selected_template == "Custom Query":
    default_query = "-- Write your custom SQL query here\nSELECT * FROM projects LIMIT 10;"
else:
    default_query = query_templates[selected_template]['query']

query_text = st.text_area(
    "Edit the query below:",
    value=default_query,
    height=300,
    help="Write any valid SQLite query. Use the schema reference in the sidebar."
)

# Query execution controls
col1, col2, col3 = st.columns([1, 1, 2])

with col1:
    run_query = st.button("▶️ Run Query", type="primary", use_container_width=True)

with col2:
    explain_query = st.button("📖 Explain Query", use_container_width=True)

with col3:
    st.markdown("")  # Spacer

# Execute query
if run_query:
    try:
        with st.spinner("Executing query..."):
            result_df = pd.read_sql_query(query_text, conn)
        
        st.success(f"✅ Query returned {len(result_df)} rows")
        
        # Display results
        st.subheader("Query Results")
        
        # Show metrics if result is small enough
        if len(result_df) <= 1000:
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.dataframe(result_df, use_container_width=True, hide_index=True)
            
            with col2:
                st.metric("Rows Returned", len(result_df))
                st.metric("Columns", len(result_df.columns))
                
                # Data types
                st.markdown("**Column Types:**")
                for col in result_df.columns[:5]:  # Show first 5
                    st.text(f"{col}: {result_df[col].dtype}")
                
                if len(result_df.columns) > 5:
                    st.text(f"... and {len(result_df.columns) - 5} more")
        else:
            st.warning(f"Large result set ({len(result_df)} rows). Showing first 1000 rows.")
            st.dataframe(result_df.head(1000), use_container_width=True, hide_index=True)
        
        # Download button
        st.markdown("---")
        csv = result_df.to_csv(index=False)
        st.download_button(
            label="📥 Download Results as CSV",
            data=csv,
            file_name=f"query_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=False
        )
        
        # Option to visualize (if applicable)
        if len(result_df) > 0 and len(result_df.columns) >= 2:
            with st.expander("📊 Quick Visualization"):
                viz_col1, viz_col2 = st.columns(2)
                
                with viz_col1:
                    x_col = st.selectbox("X-axis", options=result_df.columns, index=0)
                
                with viz_col2:
                    # Only show numeric columns for y-axis
                    numeric_cols = result_df.select_dtypes(include=['number']).columns.tolist()
                    if numeric_cols:
                        y_col = st.selectbox("Y-axis", options=numeric_cols, index=0)
                    else:
                        st.warning("No numeric columns available for Y-axis")
                        y_col = None
                
                chart_type = st.selectbox("Chart Type", ["Bar", "Line", "Scatter"])
                
                if y_col and st.button("Generate Chart"):
                    import plotly.express as px
                    
                    if chart_type == "Bar":
                        fig = px.bar(result_df, x=x_col, y=y_col)
                    elif chart_type == "Line":
                        fig = px.line(result_df, x=x_col, y=y_col, markers=True)
                    else:  # Scatter
                        fig = px.scatter(result_df, x=x_col, y=y_col)
                    
                    st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.error(f"❌ Query Error: {str(e)}")
        
        # Provide helpful error messages
        if "no such table" in str(e).lower():
            st.warning("💡 **Tip:** Check the table name. Available tables are listed in the sidebar.")
        elif "no such column" in str(e).lower():
            st.warning("💡 **Tip:** Check the column names in the schema sidebar.")
        elif "syntax error" in str(e).lower():
            st.warning("💡 **Tip:** Check your SQL syntax. Common issues include missing commas or unmatched quotes.")

# Explain query functionality
if explain_query:
    st.subheader("Query Explanation")
    
    # Parse query to provide helpful explanation
    query_lower = query_text.lower()
    
    st.markdown("**What this query does:**")
    
    if "join" in query_lower:
        st.info("🔗 This query **joins** multiple tables together to combine related data.")
    
    if "group by" in query_lower:
        st.info("📊 This query **groups** data and calculates aggregate values (like COUNT or SUM).")
    
    if "where" in query_lower:
        st.info("🔍 This query **filters** results based on specific conditions.")
    
    if "order by" in query_lower:
        st.info("📈 This query **sorts** results in a specific order.")
    
    if "case when" in query_lower:
        st.info("🔀 This query uses **conditional logic** to create calculated fields.")
    
    # Show which tables are used
    tables = []
    for table in ['projects', 'votes', 'commissioners', 'public', 'meetings']:
        if table in query_lower:
            tables.append(table)
    
    if tables:
        st.markdown(f"**Tables used:** {', '.join(tables)}")

# Help section
st.markdown("---")
with st.expander("❓ Query Writing Help"):
    st.markdown("""
    ### SQL Query Basics
    
    **Structure of a basic query:**
    ```sql
    SELECT column1, column2
    FROM table_name
    WHERE condition
    ORDER BY column1;
    ```
    
    **Common Functions:**
    - `COUNT(*)` - Count rows
    - `SUM(column)` - Sum values
    - `AVG(column)` - Average values
    - `MIN(column)` / `MAX(column)` - Min/max values
    - `ROUND(value, decimals)` - Round numbers
    
    **Filtering:**
    - `WHERE column = 'value'` - Exact match
    - `WHERE column LIKE '%text%'` - Contains text
    - `WHERE column IN ('value1', 'value2')` - Multiple values
    - `WHERE column IS NOT NULL` - Not empty
    
    **Joining Tables:**
    ```sql
    SELECT p.project_name, v.commissioner_name
    FROM projects p
    JOIN votes v ON p.project_id = v.project_id
    ```
    
    **Grouping & Aggregating:**
    ```sql
    SELECT project_type, COUNT(*) as total
    FROM projects
    GROUP BY project_type
    ORDER BY total DESC;
    ```
    
    **Tips:**
    - Use `LIMIT 10` to test queries on small result sets first
    - Add comments with `--` to document your queries
    - Use table aliases (p, v, m) to make queries shorter
    - Check the sidebar for exact column names
    """)

# Example queries section
with st.expander("💡 Example Queries for Inspiration"):
    st.markdown("""
    ### Find projects that had split votes
    ```sql
    SELECT DISTINCT p.project_name, v.vote_count
    FROM projects p
    JOIN votes v ON p.project_id = v.project_id
    WHERE v.vote_count NOT LIKE '%-%'
    AND v.vote_outcome = 'Passed';
    ```
    
    ### Most active commissioners (by comments, not just votes)
    ```sql
    SELECT commissioner_name, COUNT(*) as comment_count
    FROM commissioners
    GROUP BY commissioner_name
    ORDER BY comment_count DESC;
    ```
    
    ### Projects by neighborhood/street
    ```sql
    SELECT project_address, project_name, project_type, vote_result
    FROM projects
    WHERE project_address LIKE '%Street Name%'
    ORDER BY first_meeting_date DESC;
    ```
    
    ### Find projects with specific concerns
    ```sql
    SELECT DISTINCT p.project_name, pub.concerns_raised
    FROM projects p
    JOIN meetings m ON p.project_id = m.project_id
    JOIN public pub ON m.discussion_id = pub.discussion_id
    WHERE pub.concerns_raised LIKE '%traffic%'
    ORDER BY p.first_meeting_date DESC;
    ```
    """)
