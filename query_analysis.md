# Data Fetcher Query Analysis (Updated)

## Overview
The data_fetcher.py script uses dual database connections:
- **Redshift**: For division data (from dbt_prod.flex_watch_divisions_over_games)
- **MySQL**: For all other data (teams, players, tracked actions)

## Important Discovery
Based on testing with division 19068, we found that the `division_members` table contains only staff/administrative users (e.g., 2 members), not all players (e.g., 98 players across teams). This affects how tracked actions should be queried.

## Query Inventory

### 1. Redshift Query - Fetch Divisions
**Location**: `fetch_divisions_from_redshift()` (lines 98-118)
**Purpose**: Get division data including game status and family counts (Juan method)

```sql
SELECT 
    d.division_id,
    CASE 
        WHEN d.first_game_date IS NOT NULL THEN DATE_TRUNC('week', d.first_game_date::timestamp)
        ELSE NULL
    END as first_game_week,
    d.num_games,
    d.max_num_non_dummy_family_ids as num_families_juan,
    CASE 
        WHEN d.first_game_date IS NULL OR d.num_games = 0 THEN 'Not Started'
        ELSE 'Started'
    END as game_status,
    d.first_game_date,
    CASE 
        WHEN d.channels = 'Bulk' THEN true
        ELSE false
    END as is_bulk
FROM dbt_prod.flex_watch_divisions_over_games d
WHERE d.division_creation_time >= '2025-06-01'
```

**Returns**: Dictionary of divisions with:
- division_id
- first_game_week (truncated to week)
- num_games
- num_families_juan (from max_num_non_dummy_family_ids)
- game_status ('Started' or 'Not Started')
- first_game_date
- is_bulk (boolean based on channels = 'Bulk')

### 2. MySQL Query - Fetch Division Teams
**Location**: `fetch_division_teams_from_mysql()` (lines 148-156)
**Purpose**: Get teams associated with each division

```sql
SELECT 
    dt.division_id,
    dt.team_id,
    t.name as team_name
FROM division_teams dt
INNER JOIN teams t ON dt.team_id = t.team_id
WHERE dt.division_id IN ({placeholders})
```

**Returns**: Dictionary mapping division_id to list of teams (team_id, team_name)

### 3. MySQL Query - Apps Family Counts
**Location**: `fetch_apps_family_counts_from_mysql()` (lines 183-225)
**Purpose**: Calculate family counts using Apps method (alternative to Juan's method)

```sql
SELECT 
    division_id,
    SUM(family_count) as num_families_apps
FROM (
    -- Part 1: Count non-dummy players
    SELECT 
        dt.division_id,
        COUNT(DISTINCT u.user_id) as family_count
    FROM division_teams dt
    INNER JOIN team_players tp ON dt.team_id = tp.team_id
    INNER JOIN users u ON tp.user_id = u.user_id
    WHERE dt.division_id IN ({placeholders})
    AND tp.is_active = 1
    AND tp.is_follower = 0
    AND u.email NOT LIKE 'dummy%%@traceup.com'
    AND u.email NOT LIKE 'web-app%%@traceup.com'
    GROUP BY dt.division_id
    
    UNION ALL
    
    -- Part 2: For dummy players, count their first parent (MIN)
    SELECT 
        dt.division_id,
        COUNT(DISTINCT parents.user_id) as family_count
    FROM division_teams dt
    INNER JOIN team_players tp ON dt.team_id = tp.team_id
    INNER JOIN users players ON tp.user_id = players.user_id
    LEFT JOIN (
        SELECT user_id, MIN(related_user_id) AS related_user_id
        FROM user_relationships
        GROUP BY user_id
    ) ur ON players.user_id = ur.user_id
    LEFT JOIN users parents ON ur.related_user_id = parents.user_id
    WHERE dt.division_id IN ({placeholders})
    AND tp.is_active = 1
    AND tp.is_follower = 0
    AND (players.email LIKE 'dummy%%@traceup.com' OR players.email LIKE 'web-app%%@traceup.com')
    AND parents.user_id IS NOT NULL
    GROUP BY dt.division_id
) family_counts
GROUP BY division_id
```

**Key Logic**:
- Non-dummy players: Count directly as families
- Dummy players: Find their first parent (MIN related_user_id) and count distinct parents

### 4. MySQL Queries - Tracked Actions Flags

**IMPORTANT UPDATE**: The current implementation uses `division_teams → team_players → tracked_actions` to find actions by ALL players in the division. An alternative approach using `division_members → tracked_actions` would only capture actions by staff/admin users (typically 2-3 per division vs 50-100 players).

**Location**: `fetch_tracked_actions_flags_from_mysql()` (lines 249-327)
**Purpose**: Get various activity flags for each division

#### 4a. Owner Onboarding Divisions
```sql
SELECT DISTINCT dtm.division_id
FROM division_teams dtm
INNER JOIN team_players tp ON dtm.team_id = tp.team_id
INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
WHERE dtm.division_id IN ({placeholders})
AND ta.action_category = 'Owner Onboarding Flow'
AND ta.creation_time >= '2025-06-01'
```

#### 4b. Finished Onboarding Divisions
```sql
SELECT DISTINCT dtm.division_id
FROM division_teams dtm
INNER JOIN team_players tp ON dtm.team_id = tp.team_id
INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
WHERE dtm.division_id IN ({placeholders})
AND ta.action_category = 'Owner Onboarding Flow'
AND ta.action_name = 'Step Visited: Download App'
AND ta.creation_time >= '2025-06-01'
```

#### 4c. Added Players Onboarding
```sql
SELECT DISTINCT dtm.division_id
FROM division_teams dtm
INNER JOIN team_players tp ON dtm.team_id = tp.team_id
INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
WHERE dtm.division_id IN ({placeholders})
AND ta.action_category = 'Owner Onboarding Flow'
AND ta.action_name LIKE '%%Players Added%%'
AND ta.creation_time >= '2025-06-01'
```

**Known Issue**: Action names might be singular ("Player Added") not plural

#### 4d. Added Players Team Page
```sql
SELECT DISTINCT dtm.division_id
FROM division_teams dtm
INNER JOIN team_players tp ON dtm.team_id = tp.team_id
INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
WHERE dtm.division_id IN ({placeholders})
AND ta.action_category = 'Team Page'
AND ta.action_name LIKE '%%Players Added%%'
AND ta.creation_time >= '2025-06-01'
```

**Known Issue**: Should check for both "Player Added" and "Players Added"

#### 4e. Bot Contacted
```sql
SELECT DISTINCT acting_division_id
FROM tracked_actions
WHERE acting_division_id IN ({placeholders})
AND action_category = 'Owner Onboarding Bot'
AND creation_time >= '2025-06-01'
```

**Note**: This query directly uses `acting_division_id`, not going through teams/players

#### 4f. Lock Games Modal
```sql
SELECT DISTINCT dtm.division_id
FROM division_teams dtm
INNER JOIN tracked_actions ta ON dtm.team_id = ta.target_team_id
WHERE dtm.division_id IN ({placeholders})
AND ta.action_category = 'Lock Games Modal'
AND ta.creation_time >= '2025-06-01'
```

**Note**: This looks at `target_team_id` to find actions targeting teams in the division

## Alternative Query Approach Using Division Members

If you want to track actions by division staff/admins only (not all players):

```sql
-- Example: Owner Onboarding by Division Members
SELECT DISTINCT dm.division_id
FROM division_members dm
INNER JOIN tracked_actions ta ON dm.user_id = ta.acting_user_id
WHERE dm.division_id IN ({placeholders})
AND ta.action_category = 'Owner Onboarding Flow'
AND ta.creation_time >= '2025-06-01'
```

## Query Flow Diagram

```
┌─────────────────┐
│   Start         │
└────────┬────────┘
         │
         v
┌─────────────────────────────┐
│ 1. Fetch Divisions          │
│    (Redshift)               │
│    - Get division_ids       │
│    - Juan family counts     │
│    - Game status            │
└────────┬────────────────────┘
         │ division_ids
         v
┌─────────────────────────────┐
│ 2. Fetch Division Teams     │
│    (MySQL)                  │
│    - Team mappings          │
└────────┬────────────────────┘
         │
         v
┌─────────────────────────────┐
│ 3. Fetch Apps Family Counts │
│    (MySQL)                  │
│    - Alternative counting   │
└────────┬────────────────────┘
         │
         v
┌─────────────────────────────┐
│ 4. Fetch Tracked Actions    │
│    (MySQL - 6 queries)      │
│    - Owner onboarding       │
│    - Finished onboarding    │
│    - Added players (2x)     │
│    - Bot contacted          │
│    - Lock games modal       │
└────────┬────────────────────┘
         │
         v
┌─────────────────────────────┐
│ Combine All Data            │
│ - Apply cohort logic        │
│ - Filter by date            │
│ - Format output             │
└─────────────────────────────┘
```

## Key Observations

1. **Date Filtering**: All queries filter by `creation_time >= '2025-06-01'`
2. **Two Family Counting Methods**:
   - Juan: From Redshift `max_num_non_dummy_family_ids`
   - Apps: Complex MySQL query with dummy player parent logic
3. **Batch Processing**: Division IDs fetched once and used for all subsequent queries
4. **Performance Consideration**: Multiple separate queries to MySQL for tracked actions (could be combined)
5. **Data Cohorts**: Families grouped into: 0, 1-2, 3-4, 5-6, 7+ families

## Discovered Issues Through Testing

1. **Action Name Variations**:
   - "Player Added Via Email" vs "Players Added" 
   - Queries should use `LIKE '%Player Added%' OR LIKE '%Players Added%'`

2. **Division Members vs Team Players**:
   - `division_members` table contains only staff/admins (~2 per division)
   - `team_players` contains all players (~50-100 per division)
   - Choice affects which actions are captured

3. **Actual Tracked Action Names Found**:
   - "Lock Games Modal - Lock Games Modal Shown"
   - "Lock Games Modal - User X Clicked"
   - "Team Page - Player Added Via Email"
   - "Team Page - Clicked on Add Players Manually"
   - "Team Page - User Clicked Add player(s)"

## Recommendations

1. **Clarify Intent**: Decide whether to track actions by:
   - All players in division (current approach)
   - Only division staff/admins (division_members approach)
   - Both (UNION approach)

2. **Fix Action Name Matching**: Update queries to handle singular/plural variations

3. **Consolidate Queries**: Combine the 6 tracked action queries into 1-2 queries for better performance

4. **Add Validation**: Verify that division_members and team_players represent the intended user sets