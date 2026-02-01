"""Reusable SQL queries for dashboard analytics."""

def get_commissioner_stats(commissioner_name=None):
    """Get voting statistics for commissioners."""
    where_clause = f"WHERE commissioner_name = '{commissioner_name}'" if commissioner_name else ""

    return f"""
    SELECT
        commissioner_name,
        COUNT(*) as total_votes,
        SUM(CASE WHEN vote_cast = 'Aye' THEN 1 ELSE 0 END) as approvals,
        SUM(CASE WHEN vote_cast = 'Nay' THEN 1 ELSE 0 END) as denials,
        SUM(CASE WHEN vote_cast = 'Abstain' THEN 1 ELSE 0 END) as abstentions,
        ROUND(100.0 * SUM(CASE WHEN vote_cast = 'Aye' THEN 1 ELSE 0 END) / COUNT(*), 1) as approval_rate
    FROM votes
{where_clause}
    GROUP BY commissioner_name
    ORDER BY approval_rate DESC
    """

def get_project_summary():
    """Get summary of all projects with engagement metrics."""
    return """
    SELECT
        p.project_id,
        p.project_name,
        p.project_type,
        p.current_status,
        p.vote_result,
        p.first_meeting_date,
        p.final_vote_date,
        COUNT(DISTINCT pub.public_comment_id) as public_comments,
        SUM(CASE WHEN pub.position = 'Support' THEN 1 ELSE 0 END) as support_count,
        SUM(CASE WHEN pub.position = 'Opposition' THEN 1 ELSE 0 END) as opposition_count,
        SUM(CASE WHEN pub.position = 'Neutral' THEN 1 ELSE 0 END) as neutral_count
    FROM projects p
    LEFT JOIN meetings m ON p.project_id = m.project_id
    LEFT JOIN public pub ON m.discussion_id = pub.discussion_id
    GROUP BY p.project_id
    ORDER BY p.first_meeting_date DESC
    """

def get_voting_alignment():
    """Calculate voting alignment matrix between commissioners."""
    return """
    WITH vote_pairs AS (
        SELECT
            v1.commissioner_name as commissioner_1,
            v2.commissioner_name as commissioner_2,
            v1.project_id,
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
    ORDER BY agreement_rate DESC
    """

def get_public_engagement_by_type():
    """Analyze public engagement patterns by project type."""
    return """
    SELECT
        p.project_type,
        COUNT(DISTINCT pub.public_comment_id) as total_comments,
        COUNT(DISTINCT pub.speaker_name) as unique_speakers,
        ROUND(100.0 * SUM(CASE WHEN pub.position = 'Opposition' THEN 1 ELSE 0 END) /
              COUNT(*), 1) as pct_opposition
    FROM projects p
    LEFT JOIN meetings m ON p.project_id = m.project_id
    LEFT JOIN public pub ON m.discussion_id = pub.discussion_id
    WHERE pub.public_comment_id IS NOT NULL
    GROUP BY p.project_type
    ORDER BY total_comments DESC
    """