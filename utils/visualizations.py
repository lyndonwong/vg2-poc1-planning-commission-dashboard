"""
Reusable visualization functions for Planning Commission Dashboard.

This module provides pre-configured Plotly charts that can be used
across different pages of the dashboard.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def create_voting_alignment_heatmap(alignment_df):
    """
    Create heatmap showing voting alignment between commissioners.
    
    Args:
        alignment_df: DataFrame with columns: commissioner_1, commissioner_2, agreement_rate
        
    Returns:
        Plotly Figure object
    """
    # Get unique commissioners
    commissioners = sorted(set(
        list(alignment_df['commissioner_1']) + 
        list(alignment_df['commissioner_2'])
    ))
    
    # Create matrix
    matrix = pd.DataFrame(100, index=commissioners, columns=commissioners)
    
    # Fill matrix with alignment rates
    for _, row in alignment_df.iterrows():
        matrix.loc[row['commissioner_1'], row['commissioner_2']] = row['agreement_rate']
        matrix.loc[row['commissioner_2'], row['commissioner_1']] = row['agreement_rate']
    
    fig = go.Figure(data=go.Heatmap(
        z=matrix.values,
        x=matrix.columns,
        y=matrix.index,
        colorscale='RdYlGn',
        text=matrix.values,
        texttemplate='%{text:.1f}%',
        textfont={"size": 10},
        colorbar=dict(title="Agreement %")
    ))
    
    fig.update_layout(
        title="Commissioner Voting Alignment Matrix",
        xaxis_title="Commissioner",
        yaxis_title="Commissioner",
        height=500
    )
    
    return fig


def create_project_timeline(projects_df):
    """
    Create timeline visualization of project durations.
    
    Args:
        projects_df: DataFrame with columns: project_name, first_meeting_date, 
                     final_vote_date, project_type, vote_result
        
    Returns:
        Plotly Figure object
    """
    # Filter for projects with completion dates
    df = projects_df[projects_df['final_vote_date'].notna()].copy()
    
    if df.empty:
        # Return empty figure with message
        fig = go.Figure()
        fig.add_annotation(
            text="No completed projects to display",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Convert dates
    df['first_meeting_date'] = pd.to_datetime(df['first_meeting_date'])
    df['final_vote_date'] = pd.to_datetime(df['final_vote_date'])
    
    fig = px.timeline(
        df,
        x_start='first_meeting_date',
        x_end='final_vote_date',
        y='project_name',
        color='vote_result',
        title="Project Review Timelines",
        hover_data=['project_type'],
        color_discrete_map={
            'Approved': '#2ecc71',
            'Denied': '#e74c3c',
            'Split Decision': '#f39c12'
        }
    )
    
    fig.update_yaxes(categoryorder="total ascending")
    fig.update_layout(height=max(400, len(df) * 30))
    
    return fig


def create_commissioner_radar_chart(commissioner_data):
    """
    Create radar chart showing commissioner's focus areas.
    
    Args:
        commissioner_data: DataFrame with columns: key_topics, mentions
        
    Returns:
        Plotly Figure object
    """
    if commissioner_data.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="No topic data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=commissioner_data['mentions'],
        theta=commissioner_data['key_topics'],
        fill='toself',
        name='Topic Focus'
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, commissioner_data['mentions'].max() * 1.2]
            )
        ),
        showlegend=False,
        title="Commissioner Topic Focus Areas"
    )
    
    return fig


def create_public_concern_pie_chart(concerns_df):
    """
    Create pie chart of public concerns distribution.
    
    Args:
        concerns_df: DataFrame with columns: concerns_raised, count
        
    Returns:
        Plotly Figure object
    """
    fig = px.pie(
        concerns_df,
        names='concerns_raised',
        values='count',
        title="Distribution of Public Concerns",
        hole=0.3  # Donut chart
    )
    
    fig.update_traces(textposition='inside', textinfo='percent+label')
    
    return fig


def create_approval_rate_bar_chart(approval_df, x_col, y_col='approval_rate', title=None):
    """
    Create bar chart for approval rates.
    
    Args:
        approval_df: DataFrame containing approval rate data
        x_col: Column name for x-axis
        y_col: Column name for y-axis (default: 'approval_rate')
        title: Chart title (optional)
        
    Returns:
        Plotly Figure object
    """
    fig = px.bar(
        approval_df,
        x=x_col,
        y=y_col,
        title=title or f"Approval Rate by {x_col}",
        text=y_col,
        color=y_col,
        color_continuous_scale='RdYlGn'
    )
    
    fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
    fig.update_layout(
        yaxis_title="Approval Rate (%)",
        showlegend=False,
        yaxis_range=[0, 110]  # Give space for text labels
    )
    
    return fig


def create_engagement_comparison_chart(engagement_df):
    """
    Create grouped bar chart comparing support vs opposition.
    
    Args:
        engagement_df: DataFrame with columns: category, support_count, opposition_count
        
    Returns:
        Plotly Figure object
    """
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Support',
        x=engagement_df['category'],
        y=engagement_df['support_count'],
        marker_color='#2ecc71'
    ))
    
    fig.add_trace(go.Bar(
        name='Opposition',
        x=engagement_df['category'],
        y=engagement_df['opposition_count'],
        marker_color='#e74c3c'
    ))
    
    fig.update_layout(
        barmode='group',
        title="Public Support vs Opposition by Category",
        xaxis_title="Category",
        yaxis_title="Number of Comments"
    )
    
    return fig


def create_project_status_funnel(status_counts):
    """
    Create funnel chart showing project status progression.
    
    Args:
        status_counts: DataFrame with columns: status, count
        
    Returns:
        Plotly Figure object
    """
    # Define typical status progression order
    status_order = ['Under Review', 'Continued', 'Approved', 'Denied', 'Withdrawn']
    
    # Sort by defined order
    status_counts['sort_order'] = status_counts['status'].map(
        {s: i for i, s in enumerate(status_order)}
    )
    status_counts = status_counts.sort_values('sort_order')
    
    fig = go.Figure(go.Funnel(
        y=status_counts['status'],
        x=status_counts['count'],
        textinfo="value+percent initial",
        marker=dict(
            color=['#3498db', '#f39c12', '#2ecc71', '#e74c3c', '#95a5a6']
        )
    ))
    
    fig.update_layout(title="Project Status Distribution")
    
    return fig


def create_meeting_activity_line_chart(meeting_df):
    """
    Create line chart showing meeting activity over time.
    
    Args:
        meeting_df: DataFrame with columns: meeting_date, metric (e.g., public_comments)
        
    Returns:
        Plotly Figure object
    """
    df = meeting_df.copy()
    df['meeting_date'] = pd.to_datetime(df['meeting_date'])
    df = df.sort_values('meeting_date')
    
    fig = px.line(
        df,
        x='meeting_date',
        y='public_comments',
        title="Public Engagement Over Time",
        markers=True
    )
    
    fig.update_layout(
        xaxis_title="Meeting Date",
        yaxis_title="Number of Public Comments",
        hovermode='x unified'
    )
    
    return fig


def create_dual_axis_chart(df, date_col, y1_col, y2_col, title=None):
    """
    Create chart with two y-axes for comparing different metrics.
    
    Args:
        df: DataFrame containing the data
        date_col: Column name for x-axis (dates)
        y1_col: Column name for left y-axis
        y2_col: Column name for right y-axis
        title: Chart title
        
    Returns:
        Plotly Figure object
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    fig.add_trace(
        go.Scatter(x=df[date_col], y=df[y1_col], name=y1_col, mode='lines+markers'),
        secondary_y=False
    )
    
    fig.add_trace(
        go.Scatter(x=df[date_col], y=df[y2_col], name=y2_col, mode='lines+markers'),
        secondary_y=True
    )
    
    fig.update_xaxes(title_text=date_col)
    fig.update_yaxes(title_text=y1_col, secondary_y=False)
    fig.update_yaxes(title_text=y2_col, secondary_y=True)
    
    fig.update_layout(title=title or f"{y1_col} vs {y2_col}")
    
    return fig


def apply_custom_theme(fig):
    """
    Apply consistent theme to any Plotly figure.
    
    Args:
        fig: Plotly Figure object
        
    Returns:
        Modified Plotly Figure object
    """
    fig.update_layout(
        font_family="sans-serif",
        title_font_size=18,
        title_font_color="#2c3e50",
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        margin=dict(t=60, b=40, l=40, r=40)
    )
    
    fig.update_xaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='rgba(128,128,128,0.2)'
    )
    
    fig.update_yaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='rgba(128,128,128,0.2)'
    )
    
    return fig
