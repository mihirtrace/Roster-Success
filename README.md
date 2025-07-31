# Roster Success Dashboard

A data analysis tool that visualizes roster cohorts and division metrics over time, pulling data from both Redshift and MySQL databases.

## Quick Start

### Generate the Dashboard

```bash
python roster_cohorts_analysis.py
```

Then open `index.html` in your browser.

### What You'll See

An interactive dashboard showing:
- Family counts per division (using two different counting methods)
- Division activity metrics (onboarding, player additions, etc.)
- Cohort analysis over time
- Weekly/monthly trends

## Dashboard Features

#### Filters
- **Week**: Filter by specific weeks or "Not Started"
- **Family Cohort**: Filter by family size groups (1-2, 3-4, 5-6, 7+)
- **Counting Method**: Toggle between Juan (Redshift) and Apps (MySQL) methods
- **Activity Filters**: 
  - Visited Owner Onboarding
  - Finished Owner Onboarding
  - Added Players (Onboarding)
  - Added Players (Team Page)
  - Bot Contacted
  - Lock Games Modal
  - Bulk Divisions

#### Matrix View
- Rows: Family cohorts
- Columns: Weeks
- Cells: Division counts (click to see division details)

#### Controls
- **Clear Filters**: Reset all selections
- **Expand/Collapse**: Show/hide division details
- **Month View**: Group by month instead of week

## File Management

- **`index.html`**: Always contains the latest dashboard
- **`archive/`**: Contains previous versions with timestamps
- Old `roster_cohorts_*.html` files are automatically deleted

## Setup

### Environment Variables

Create a `.env` file with your database credentials:

```env
# MySQL
MYSQL_HOST=your_mysql_host
MYSQL_DATABASE=your_database
MYSQL_USER=your_user
MYSQL_PASSWORD=your_password

# Redshift
REDSHIFT_HOST=your_redshift_host
REDSHIFT_DATABASE=your_database
REDSHIFT_USER=your_user
REDSHIFT_PASSWORD=your_password
REDSHIFT_SCHEMA=your_schema
```

### Dependencies

```bash
pip install mysql-connector-python psycopg2-binary python-dotenv
```

## Testing Specific Divisions

To inspect data for a specific division:

```bash
python division_inspector.py <division_id>
```

To find interesting test divisions:

```bash
python find_test_divisions.py
```

## Troubleshooting

1. **Database Connection Issues**
   - Check `.env` file exists and has correct credentials
   - Verify network access to databases
   - Check schema permissions

2. **No Data Showing**
   - Verify date filters (hardcoded to >= '2025-06-01')
   - Check if divisions exist in the date range
   - Use `division_inspector.py` to debug specific divisions

3. **Count Discrepancies**
   - Juan vs Apps methods may differ
   - Check dummy player parent relationships
   - Verify `is_active` and `is_follower` flags

---

## Technical Details

### Project Structure

#### Core Scripts

1. **`roster_cohorts_analysis.py`** - Main entry point
   - Orchestrates data fetching and HTML generation
   - Creates the interactive dashboard
   - Manages file archiving

2. **`data_fetcher.py`** - Data retrieval module
   - Connects to Redshift (division data) and MySQL (teams, players, actions)
   - Implements two family counting methods:
     - Juan method (from Redshift)
     - Apps method (from MySQL with dummy player logic)
   - Fetches tracked actions for each division

3. **`template.html`** - Dashboard template
   - Interactive HTML/JavaScript visualization
   - Client-side filtering and sorting
   - Responsive matrix view

#### Testing & Analysis Tools

4. **`division_inspector.py`** - Detailed query testing
   - Shows step-by-step query results for a specific division
   - Helps validate data accuracy
   - Useful for debugging

5. **`find_test_divisions.py`** - Find interesting test cases
   - Identifies divisions with data anomalies
   - Finds good test candidates

6. **`query_test_framework.py`** - Query validation suite
   - Tests individual queries
   - Compares counting methods
   - Performance analysis

#### Documentation

7. **`query_analysis.md`** / **`query_analysis_updated.md`**
   - Detailed breakdown of all SQL queries
   - Query relationships and data flow
   - Known issues and recommendations

8. **`test_cases.md`** - Testing documentation
   - Specific test scenarios
   - Validation strategies
   - Edge cases

9. **`improvement_notes.md`** - Future enhancements
   - Architectural improvements
   - Performance optimizations
   - Code quality suggestions

### Data Sources

#### Redshift (`dbt_prod.flex_watch_divisions_over_games`)
- Division metadata
- Game counts and dates
- Juan family counts
- Channel information (Bulk vs FbF)

#### MySQL
- **division_teams**: Team associations
- **team_players**: Player rosters
- **users**: User information
- **user_relationships**: Parent-child relationships for dummy players
- **tracked_actions**: User activity tracking
- **division_members**: Staff/admin users (Note: only ~2 per division)

### Key Concepts

#### Family Counting Methods

1. **Juan Method** (Redshift)
   - Uses `max_num_non_dummy_family_ids` from Redshift
   - Pre-calculated in the data warehouse

2. **Apps Method** (MySQL)
   - Counts non-dummy players directly
   - For dummy players, finds their first parent
   - More complex but potentially more accurate

#### Division Members vs Team Players
- `division_members`: Staff/administrators (~2 per division)
- `team_players`: All players (~50-100 per division)
- Tracked actions can be queried for either group

### Development

To modify queries or add new features:

1. Test changes with `division_inspector.py`
2. Update queries in `data_fetcher.py`
3. Regenerate dashboard
4. Document changes in query analysis files