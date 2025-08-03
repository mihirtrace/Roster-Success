-- Family Count Queries for Roster Success Dashboard
-- =================================================
-- This file contains the SQL queries used to calculate the number of families per division
-- using two different methods: Juan's method (Redshift) and Apps method (MySQL)

-- Method 1: Juan's Method (Redshift)
-- ----------------------------------
-- This query is run against Redshift and uses a pre-calculated field
-- from the dbt_prod.flex_watch_divisions_over_games table

SELECT 
    d.division_id,
    d.max_num_non_dummy_family_ids as num_families_juan
FROM dbt_prod.flex_watch_divisions_over_games d
WHERE d.season = 'Spring 2025';


-- Method 2: Apps Method (MySQL)
-- -----------------------------
-- This query calculates family counts by:
-- 1. Counting all non-dummy players as individual families
-- 2. For dummy players, counting their first parent (MIN related_user_id) as the family

SELECT 
    division_id,
    SUM(family_count) as num_families_apps
FROM (
    -- Part 1: Count non-dummy players (each non-dummy player counts as 1 family)
    SELECT 
        dt.division_id,
        COUNT(DISTINCT u.user_id) as family_count
    FROM division_teams dt
    INNER JOIN team_players tp ON dt.team_id = tp.team_id
    INNER JOIN users u ON tp.user_id = u.user_id
    WHERE dt.division_id IN (/* list of division IDs */)
    AND tp.is_active = 1
    AND tp.is_follower = 0
    AND u.email NOT LIKE 'dummy%@traceup.com'
    AND u.email NOT LIKE 'web-app%@traceup.com'
    GROUP BY dt.division_id
    
    UNION ALL
    
    -- Part 2: For dummy players, count their first parent (MIN related_user_id)
    SELECT 
        dt.division_id,
        COUNT(DISTINCT parents.user_id) as family_count
    FROM division_teams dt
    INNER JOIN team_players tp ON dt.team_id = tp.team_id
    INNER JOIN users players ON tp.user_id = players.user_id
    LEFT JOIN (
        -- Get the MIN (first) parent for each dummy player
        SELECT user_id, MIN(related_user_id) AS related_user_id
        FROM user_relationships
        GROUP BY user_id
    ) ur ON players.user_id = ur.user_id
    LEFT JOIN users parents ON ur.related_user_id = parents.user_id
    WHERE dt.division_id IN (/* list of division IDs */)
    AND tp.is_active = 1
    AND tp.is_follower = 0
    AND (players.email LIKE 'dummy%@traceup.com' OR players.email LIKE 'web-app%@traceup.com')
    AND parents.user_id IS NOT NULL
    GROUP BY dt.division_id
) family_counts
GROUP BY division_id;


-- Understanding the Difference
-- ---------------------------
-- Juan's Method (Redshift):
-- - Pre-calculated in the data warehouse
-- - Uses max_num_non_dummy_family_ids field
-- - Likely counts unique family relationships in a specific way
--
-- Apps Method (MySQL):
-- - Calculated on-the-fly from the application database
-- - Counts each non-dummy player as a family
-- - For dummy players, counts their first parent as the family representative
-- - This prevents double-counting families where multiple dummy players have the same parent


-- Example Output
-- -------------
-- Both queries return results in the format:
-- division_id | num_families
-- ------------|-------------
-- 12345       | 42
-- 67890       | 18
-- ...         | ...


-- Note on Team-Level Counts
-- ------------------------
-- The dashboard displays family counts at the DIVISION level, not team level.
-- Each division contains multiple teams, and the family count represents
-- the total unique families across all teams in that division.