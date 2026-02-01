"""
Utility functions for Planning Commission Dashboard.

This package provides reusable database connections, SQL queries, 
and visualization helpers.
"""

from .database import get_connection, init_database, get_database_path
from .queries import (
    get_commissioner_stats,
    get_project_summary,
    get_voting_alignment,
    get_public_engagement_by_type
)
from .visualizations import (
    create_voting_alignment_heatmap,
    create_project_timeline,
    create_commissioner_radar_chart,
    create_public_concern_pie_chart,
    create_approval_rate_bar_chart
)

__all__ = [
    # Database functions
    'get_connection',
    'init_database',
    'get_database_path',
    
    # Query functions
    'get_commissioner_stats',
    'get_project_summary',
    'get_voting_alignment',
    'get_public_engagement_by_type',
    
    # Visualization functions
    'create_voting_alignment_heatmap',
    'create_project_timeline',
    'create_commissioner_radar_chart',
    'create_public_concern_pie_chart',
    'create_approval_rate_bar_chart',
]

__version__ = '1.0.0'
