-- ===================================================================
-- EKLIPSE AI DATA OPTIMIZATION TEST - TASK 3
-- SQL QUERIES FOR BUSINESS METRICS ANALYSIS
-- ===================================================================

-- QUERY 1: USER ENGAGEMENT METRICS
-- Purpose: Analyze user engagement by measuring gaming sessions and clip creation activity
-- Business Value: Understand user activity patterns and identify highly engaged users

SELECT 
    g.user_id,
    COUNT(DISTINCT g.id) as total_sessions,
    AVG(g.duration) as avg_session_duration,
    SUM(g.duration) as total_gaming_time,
    COUNT(DISTINCT c.id) as clips_created,
    COUNT(DISTINCT dc.id) as clips_downloaded,
    COUNT(DISTINCT sc.clip_id) as clips_shared,
    CASE 
        WHEN COUNT(DISTINCT c.id) > 0 THEN 
            ROUND(COUNT(DISTINCT dc.id) * 100.0 / COUNT(DISTINCT c.id), 2)
        ELSE 0 
    END as download_rate_percentage,
    CASE 
        WHEN COUNT(DISTINCT c.id) > 0 THEN 
            ROUND(COUNT(DISTINCT sc.clip_id) * 100.0 / COUNT(DISTINCT c.id), 2)
        ELSE 0 
    END as share_rate_percentage
FROM gamesession g
LEFT JOIN clips c ON g.id = c.gamesession_Id
LEFT JOIN downloaded_clips dc ON c.id = dc.clip_id
LEFT JOIN shared_clips sc ON c.id = sc.clip_id
WHERE g.user_id IS NOT NULL
GROUP BY g.user_id
HAVING COUNT(DISTINCT g.id) > 1  -- Users with more than 1 session
ORDER BY total_gaming_time DESC, clips_created DESC
LIMIT 100;

-- ===================================================================

-- QUERY 2: PREMIUM CONVERSION AND RETENTION ANALYSIS
-- Purpose: Analyze premium subscription patterns and user retention
-- Business Value: Understand premium conversion rates and identify churn patterns

SELECT 
    p.user_id,
    p.starts_at,
    p.ends_at,
    p.canceled_at,
    CASE 
        WHEN p.canceled_at IS NOT NULL THEN 'Cancelled'
        WHEN p.ends_at < CURRENT_DATE THEN 'Expired'
        ELSE 'Active'
    END as subscription_status,
    JULIANDAY(COALESCE(p.canceled_at, p.ends_at)) - JULIANDAY(p.starts_at) as subscription_days,
    COUNT(DISTINCT g.id) as sessions_during_premium,
    AVG(g.duration) as avg_session_duration_premium,
    COUNT(DISTINCT c.id) as clips_created_premium,
    COUNT(DISTINCT dc.id) as clips_downloaded_premium,
    CASE 
        WHEN COUNT(DISTINCT g.id) > 0 THEN 
            ROUND(COUNT(DISTINCT c.id) * 1.0 / COUNT(DISTINCT g.id), 2)
        ELSE 0 
    END as clips_per_session_ratio
FROM premium p
LEFT JOIN gamesession g ON p.user_id = g.user_id 
    AND DATE(g.created_at) BETWEEN DATE(p.starts_at) AND DATE(COALESCE(p.canceled_at, p.ends_at))
LEFT JOIN clips c ON g.id = c.gamesession_Id
LEFT JOIN downloaded_clips dc ON c.id = dc.clip_id
GROUP BY p.user_id, p.starts_at, p.ends_at, p.canceled_at
ORDER BY subscription_days DESC, clips_created_premium DESC;

-- ===================================================================

-- QUERY 3: CLIP PERFORMANCE AND CONTENT ANALYSIS
-- Purpose: Analyze clip performance across different games and events
-- Business Value: Identify most popular content types and games for content optimization

SELECT 
    c.game_name,
    c.event_name,
    COUNT(DISTINCT c.id) as total_clips_created,
    COUNT(DISTINCT dc.id) as total_downloads,
    COUNT(DISTINCT sc.clip_id) as total_shares,
    AVG(c.duration) as avg_clip_duration,
    COUNT(DISTINCT c.user_id) as unique_creators,
    COUNT(DISTINCT dc.user_Id) as unique_downloaders,
    CASE 
        WHEN COUNT(DISTINCT c.id) > 0 THEN 
            ROUND(COUNT(DISTINCT dc.id) * 100.0 / COUNT(DISTINCT c.id), 2)
        ELSE 0 
    END as download_conversion_rate,
    CASE 
        WHEN COUNT(DISTINCT c.id) > 0 THEN 
            ROUND(COUNT(DISTINCT sc.clip_id) * 100.0 / COUNT(DISTINCT c.id), 2)
        ELSE 0 
    END as share_conversion_rate,
    CASE 
        WHEN COUNT(DISTINCT dc.id) > 0 THEN 
            ROUND(COUNT(DISTINCT sc.clip_id) * 100.0 / COUNT(DISTINCT dc.id), 2)
        ELSE 0 
    END as share_after_download_rate
FROM clips c
LEFT JOIN downloaded_clips dc ON c.id = dc.clip_id
LEFT JOIN shared_clips sc ON c.id = sc.clip_id
WHERE c.game_name IS NOT NULL AND c.event_name IS NOT NULL
GROUP BY c.game_name, c.event_name
HAVING COUNT(DISTINCT c.id) >= 3  -- Events with at least 3 clips
ORDER BY download_conversion_rate DESC, total_downloads DESC;

-- ===================================================================

-- QUERY 4: USER RETENTION AND LIFECYCLE ANALYSIS
-- Purpose: Analyze user retention patterns and lifecycle stages
-- Business Value: Understand user journey and identify retention improvement opportunities

WITH user_activity_timeline AS (
    SELECT 
        g.user_id,
        MIN(DATE(g.created_at)) as first_session_date,
        MAX(DATE(g.created_at)) as last_session_date,
        COUNT(DISTINCT DATE(g.created_at)) as active_days,
        COUNT(DISTINCT g.id) as total_sessions,
        JULIANDAY(MAX(DATE(g.created_at))) - JULIANDAY(MIN(DATE(g.created_at))) + 1 as lifetime_days
    FROM gamesession g
    WHERE g.user_id IS NOT NULL
    GROUP BY g.user_id
),
user_premium_status AS (
    SELECT 
        user_id,
        COUNT(*) as premium_subscriptions,
        MIN(starts_at) as first_premium_date,
        MAX(ends_at) as last_premium_date
    FROM premium
    GROUP BY user_id
)

SELECT 
    uat.user_id,
    uat.first_session_date,
    uat.last_session_date,
    uat.active_days,
    uat.total_sessions,
    uat.lifetime_days,
    CASE 
        WHEN uat.lifetime_days > 0 THEN 
            ROUND(uat.active_days * 100.0 / uat.lifetime_days, 2)
        ELSE 0 
    END as activity_rate_percentage,
    COALESCE(ups.premium_subscriptions, 0) as premium_subscriptions,
    ups.first_premium_date,
    COUNT(DISTINCT c.id) as total_clips,
    COUNT(DISTINCT dc.id) as total_downloads,
    CASE 
        WHEN uat.lifetime_days <= 7 THEN 'New User (0-7 days)'
        WHEN uat.lifetime_days <= 30 THEN 'Recent User (8-30 days)'
        WHEN uat.lifetime_days <= 90 THEN 'Regular User (31-90 days)'
        ELSE 'Veteran User (90+ days)'
    END as user_lifecycle_stage,
    CASE 
        WHEN uat.last_session_date >= DATE('now', '-7 days') THEN 'Active'
        WHEN uat.last_session_date >= DATE('now', '-30 days') THEN 'At Risk'
        ELSE 'Churned'
    END as current_status
FROM user_activity_timeline uat
LEFT JOIN user_premium_status ups ON uat.user_id = ups.user_id
LEFT JOIN clips c ON uat.user_id = c.user_id
LEFT JOIN downloaded_clips dc ON c.id = dc.clip_id
GROUP BY uat.user_id, uat.first_session_date, uat.last_session_date, 
         uat.active_days, uat.total_sessions, uat.lifetime_days,
         ups.premium_subscriptions, ups.first_premium_date
ORDER BY uat.lifetime_days DESC, uat.total_sessions DESC;

-- ===================================================================

-- QUERY 5: GAME POPULARITY AND REVENUE CORRELATION
-- Purpose: Analyze game popularity trends and their correlation with premium subscriptions
-- Business Value: Identify which games drive the most engagement and premium conversions

WITH game_metrics AS (
    SELECT 
        g.game_name,
        COUNT(DISTINCT g.user_id) as unique_players,
        COUNT(DISTINCT g.id) as total_sessions,
        AVG(g.duration) as avg_session_duration,
        SUM(g.duration) as total_playtime,
        COUNT(DISTINCT c.id) as clips_generated
    FROM gamesession g
    LEFT JOIN clips c ON g.id = c.gamesession_Id
    WHERE g.game_name IS NOT NULL
    GROUP BY g.game_name
),
premium_game_correlation AS (
    SELECT 
        g.game_name,
        COUNT(DISTINCT p.user_id) as premium_users_playing,
        COUNT(DISTINCT CASE WHEN DATE(g.created_at) BETWEEN DATE(p.starts_at) AND DATE(p.ends_at) THEN p.user_id END) as active_premium_sessions_users
    FROM gamesession g
    LEFT JOIN premium p ON g.user_id = p.user_id
    WHERE g.game_name IS NOT NULL
    GROUP BY g.game_name
)

SELECT 
    gm.game_name,
    gm.unique_players,
    gm.total_sessions,
    ROUND(gm.avg_session_duration, 2) as avg_session_duration_minutes,
    ROUND(gm.total_playtime / 60.0, 2) as total_playtime_hours,
    gm.clips_generated,
    COALESCE(pgc.premium_users_playing, 0) as premium_users,
    COALESCE(pgc.active_premium_sessions_users, 0) as active_premium_users,
    CASE 
        WHEN gm.unique_players > 0 THEN 
            ROUND(COALESCE(pgc.premium_users_playing, 0) * 100.0 / gm.unique_players, 2)
        ELSE 0 
    END as premium_conversion_rate,
    CASE 
        WHEN gm.total_sessions > 0 THEN 
            ROUND(gm.clips_generated * 100.0 / gm.total_sessions, 2)
        ELSE 0 
    END as clip_creation_rate,
    ROUND(gm.total_sessions * 1.0 / gm.unique_players, 2) as sessions_per_user,
    CASE 
        WHEN gm.unique_players >= 100 THEN 'High Popularity'
        WHEN gm.unique_players >= 50 THEN 'Medium Popularity'
        WHEN gm.unique_players >= 10 THEN 'Low Popularity'
        ELSE 'Niche'
    END as popularity_category
FROM game_metrics gm
LEFT JOIN premium_game_correlation pgc ON gm.game_name = pgc.game_name
WHERE gm.unique_players >= 5  -- Games with at least 5 unique players
ORDER BY gm.unique_players DESC, premium_conversion_rate DESC;

-- ===================================================================
-- END OF SQL QUERIES
-- ===================================================================