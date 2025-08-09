#!/usr/bin/env python3
"""
Division Roster Inspector - Uses exact same SQL logic as data_fetcher.py
Focuses specifically on roster player counting methods for detailed analysis
"""

import psycopg2
import mysql.connector
from mysql.connector import Error as MySQLError
import os
import sys
from datetime import datetime
from dotenv import load_dotenv
from collections import defaultdict
from team_counter import TeamCounter, get_cohort_label

# Load environment variables
load_dotenv()

class DivisionRosterInspector:
    """Inspect roster player counting for a single division using data_fetcher logic"""
    
    def __init__(self):
        self.mysql_conn = None
        self.redshift_conn = None
        self.division_id = None
        
    def connect_databases(self):
        """Establish database connections"""
        try:
            # MySQL connection
            self.mysql_conn = mysql.connector.connect(
                host=os.getenv('MYSQL_HOST'),
                port=3306,
                database=os.getenv('MYSQL_DATABASE'),
                user=os.getenv('MYSQL_USER'),
                password=os.getenv('MYSQL_PASSWORD')
            )
            print("✓ Connected to MySQL")
            
            # Redshift connection
            self.redshift_conn = psycopg2.connect(
                host=os.getenv('REDSHIFT_HOST'),
                database=os.getenv('REDSHIFT_DATABASE'),
                user=os.getenv('REDSHIFT_USER'),
                password=os.getenv('REDSHIFT_PASSWORD'),
                port=5439
            )
            self.redshift_conn.autocommit = True
            
            cursor = self.redshift_conn.cursor()
            schema = os.getenv('REDSHIFT_SCHEMA')
            if schema:
                cursor.execute(f"SET search_path TO {schema}")
            cursor.close()
            print("✓ Connected to Redshift")
            
        except Exception as e:
            print(f"Error connecting to databases: {e}")
            sys.exit(1)
    
    def disconnect_databases(self):
        """Close database connections"""
        if self.mysql_conn:
            self.mysql_conn.close()
        if self.redshift_conn:
            self.redshift_conn.close()
    
    def inspect_division(self, division_id):
        """Run all queries for a specific division"""
        self.division_id = division_id
        
        print(f"\n{'='*80}")
        print(f"DIVISION ROSTER INSPECTOR - Division ID: {division_id}")
        print(f"{'='*80}")
        
        # Run queries in same order as data_fetcher
        division_data = self.fetch_division_from_redshift()
        if not division_data:
            print(f"\n❌ Division {division_id} not found in Redshift")
            return
        
        teams = self.fetch_teams_from_mysql()
        apps_family_count = self.fetch_apps_family_count_from_mysql()
        tracked_actions = self.fetch_tracked_actions_from_mysql()
        
        # Summary
        self.print_summary(division_data, teams, apps_family_count, tracked_actions)
    
    def fetch_division_from_redshift(self):
        """Fetch division data from Redshift - EXACT same query as data_fetcher"""
        print(f"\n{'='*60}")
        print("REDSHIFT: Division Data (Juan Method)")
        print(f"{'='*60}")
        
        query = """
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
        WHERE d.division_id = %s
        AND d.division_creation_time >= '2025-06-01'
        """
        
        cursor = self.redshift_conn.cursor()
        cursor.execute(query, (self.division_id,))
        result = cursor.fetchone()
        cursor.close()
        
        if result:
            data = {
                'division_id': result[0],
                'first_game_week': result[1],
                'num_games': result[2],
                'num_families_juan': result[3],
                'game_status': result[4],
                'first_game_date': result[5],
                'is_bulk': result[6]
            }
            
            print(f"Division ID: {data['division_id']}")
            print(f"First Game Date: {data['first_game_date']}")
            print(f"First Game Week: {data['first_game_week']}")
            print(f"Game Status: {data['game_status']}")
            print(f"Number of Games: {data['num_games']}")
            print(f"Families (Juan Method): {data['num_families_juan']}")
            print(f"Is Bulk: {data['is_bulk']}")
            
            # Calculate cohort using same logic
            families = data['num_families_juan']
            cohort = self.get_family_cohort(families)
            print(f"Family Cohort (Juan): {cohort}")
            
            return data
        else:
            return None
    
    def fetch_teams_from_mysql(self):
        """Fetch teams - EXACT same query as data_fetcher"""
        print(f"\n{'='*60}")
        print("MYSQL: Division Teams")
        print(f"{'='*60}")
        
        cursor = self.mysql_conn.cursor(dictionary=True)
        
        query = """
        SELECT 
            dt.division_id,
            dt.team_id,
            t.name as team_name
        FROM division_teams dt
        INNER JOIN teams t ON dt.team_id = t.team_id
        WHERE dt.division_id = %s
        """
        
        cursor.execute(query, (self.division_id,))
        teams = cursor.fetchall()
        cursor.close()
        
        print(f"Total teams found: {len(teams)}")
        for i, team in enumerate(teams, 1):
            print(f"  Team {i}: {team['team_name']} (ID: {team['team_id']})")
        
        return teams
    
    def fetch_apps_family_count_from_mysql(self):
        """Fetch family count using centralized module"""
        print(f"\n{'='*60}")
        print("MYSQL: Family Count Method")
        print(f"{'='*60}")
        
        # Use the centralized counter
        with TeamCounter(connection=self.mysql_conn) as counter:
            # Get counts for this division
            division_counts = counter.count_division_rosters([self.division_id], method='family')
            family_count = division_counts.get(self.division_id, 0)
            
            # Also get detailed breakdown for a single team (if needed for display)
            # We'll still show the detailed query results for transparency
        
        cursor = self.mysql_conn.cursor(dictionary=True)
        
        # Part 1: Non-dummy players (exact query from data_fetcher)
        print("\nPart 1: Non-dummy active non-follower players")
        print("-" * 40)
        
        query1 = """
        SELECT 
            dt.division_id,
            u.user_id,
            u.email,
            u.name,
            u.first_name,
            u.last_name,
            tp.team_id,
            tp.is_active,
            tp.is_follower
        FROM division_teams dt
        INNER JOIN team_players tp ON dt.team_id = tp.team_id
        INNER JOIN users u ON tp.user_id = u.user_id
        WHERE dt.division_id = %s
        AND tp.is_active = 1
        AND tp.is_follower = 0
        AND u.email NOT LIKE 'dummy%%@traceup.com'
        AND u.email NOT LIKE 'web-app%%@traceup.com'
        ORDER BY u.email
        """
        
        cursor.execute(query1, (self.division_id,))
        non_dummy_players = cursor.fetchall()
        
        print(f"Found {len(non_dummy_players)} non-dummy active non-follower players")
        for i, player in enumerate(non_dummy_players[:10], 1):
            name = player['name'] or f"{player['first_name']} {player['last_name']}".strip() or "No name"
            print(f"  {i}. User {player['user_id']}: {player['email']} ({name})")
        if len(non_dummy_players) > 10:
            print(f"  ... and {len(non_dummy_players) - 10} more")
        
        # Part 2: Dummy players and their first parent (exact query from data_fetcher)
        print("\nPart 2: Dummy players and their first parent (MIN)")
        print("-" * 40)
        
        query2 = """
        SELECT 
            players.user_id as player_id,
            players.email as player_email,
            ur.related_user_id as parent_id,
            parents.user_id as parent_user_id,
            parents.email as parent_email,
            parents.name as parent_name,
            tp.team_id,
            tp.is_active,
            tp.is_follower
        FROM division_teams dt
        INNER JOIN team_players tp ON dt.team_id = tp.team_id
        INNER JOIN users players ON tp.user_id = players.user_id
        LEFT JOIN (
            SELECT user_id, MIN(related_user_id) AS related_user_id
            FROM user_relationships
            GROUP BY user_id
        ) ur ON players.user_id = ur.user_id
        LEFT JOIN users parents ON ur.related_user_id = parents.user_id
        WHERE dt.division_id = %s
        AND tp.is_active = 1
        AND tp.is_follower = 0
        AND (players.email LIKE 'dummy%%@traceup.com' OR players.email LIKE 'web-app%%@traceup.com')
        AND parents.user_id IS NOT NULL
        ORDER BY players.email
        """
        
        cursor.execute(query2, (self.division_id,))
        dummy_players = cursor.fetchall()
        
        print(f"Found {len(dummy_players)} dummy active non-follower players with parents")
        unique_parents = {}
        for player in dummy_players[:10]:
            print(f"  Dummy {player['player_id']}: {player['player_email']} (active={player['is_active']}, follower={player['is_follower']})")
            if player['parent_id']:
                print(f"    → First Parent {player['parent_id']}: {player['parent_email']}")
                unique_parents[player['parent_id']] = player['parent_email']
        if len(dummy_players) > 10:
            print(f"  ... and {len(dummy_players) - 10} more")
        
        # Count all unique parents (for all dummy players, not just first 10)
        unique_parents = {}
        for player in dummy_players:
            if player['parent_id']:
                unique_parents[player['parent_id']] = player['parent_email']
        
        # Run the combined query as data_fetcher does
        print("\nRunning combined query (as data_fetcher does):")
        print("-" * 40)
        
        combined_query = """
        SELECT 
            division_id,
            COUNT(DISTINCT person_id) as num_roster_players
        FROM (
            -- Part 1: Count individual non-dummy players (real players)
            SELECT 
                dt.division_id,
                players.user_id as person_id
            FROM division_teams dt
            INNER JOIN team_players tp ON dt.team_id = tp.team_id
            INNER JOIN users players ON tp.user_id = players.user_id
            WHERE dt.division_id = %s
            AND tp.is_active = 1
            AND tp.is_follower = 0
            AND players.email NOT LIKE 'dummy%%@traceup.com'
            AND players.email NOT LIKE 'web-app%%@traceup.com'
            
            UNION ALL
            
            -- Part 2: For dummy players, count their first parent (representing the dummy child)
            SELECT 
                dt.division_id,
                parents.user_id as person_id
            FROM division_teams dt
            INNER JOIN team_players tp ON dt.team_id = tp.team_id
            INNER JOIN users players ON tp.user_id = players.user_id
            LEFT JOIN (
                SELECT user_id, MIN(related_user_id) AS related_user_id
                FROM user_relationships
                GROUP BY user_id
            ) ur ON players.user_id = ur.user_id
            LEFT JOIN users parents ON ur.related_user_id = parents.user_id
            WHERE dt.division_id = %s
            AND tp.is_active = 1
            AND tp.is_follower = 0
            AND (players.email LIKE 'dummy%%@traceup.com' OR players.email LIKE 'web-app%%@traceup.com')
            AND parents.user_id IS NOT NULL
        ) roster_counts
        GROUP BY division_id
        """
        
        cursor.execute(combined_query, (self.division_id, self.division_id))
        result = cursor.fetchone()
        
        if result and result['num_roster_players'] is not None:
            total_from_query = int(result['num_roster_players'])
        else:
            total_from_query = 0
        
        # Manual calculation for verification
        total_roster_manual = len(non_dummy_players) + len(unique_parents)
        
        print(f"\nRoster Count Summary:")
        print(f"  Real players on roster: {len(non_dummy_players)}")
        print(f"  Dummy players (via parents): {len(unique_parents)}")
        print(f"  Total roster (manual): {total_roster_manual}")
        print(f"  Total roster (query): {total_from_query}")
        
        if total_roster_manual != total_from_query:
            print(f"  ⚠️  WARNING: Manual count ({total_roster_manual}) differs from query ({total_from_query})")
        
        # Calculate cohort using same logic
        cohort = self.get_family_cohort(total_from_query)
        print(f"  Roster Cohort: {cohort}")
        
        cursor.close()
        return {
            'non_dummy_count': len(non_dummy_players),
            'unique_parent_count': len(unique_parents),
            'total_families_manual': total_families_manual,
            'total_families_query': total_from_query,
            'cohort': cohort
        }
    
    def fetch_tracked_actions_from_mysql(self):
        """Fetch tracked actions - EXACT same queries as data_fetcher"""
        print(f"\n{'='*60}")
        print("MYSQL: Tracked Actions (6 flags)")
        print(f"{'='*60}")
        
        cursor = self.mysql_conn.cursor()
        results = {}
        
        # 1. Owner onboarding
        query1 = """
        SELECT DISTINCT dtm.division_id
        FROM division_teams dtm
        INNER JOIN team_players tp ON dtm.team_id = tp.team_id
        INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
        WHERE dtm.division_id = %s
        AND ta.action_category = 'Owner Onboarding Flow'
        AND ta.creation_time >= '2025-06-01'
        """
        cursor.execute(query1, (self.division_id,))
        has_owner_onboarding = len(cursor.fetchall()) > 0
        results['owner_onboarding'] = has_owner_onboarding
        print(f"1. Owner Onboarding: {has_owner_onboarding}")
        
        # 2. Finished onboarding
        query2 = """
        SELECT DISTINCT dtm.division_id
        FROM division_teams dtm
        INNER JOIN team_players tp ON dtm.team_id = tp.team_id
        INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
        WHERE dtm.division_id = %s
        AND ta.action_category = 'Owner Onboarding Flow'
        AND ta.action_name = 'Step Visited: Download App'
        AND ta.creation_time >= '2025-06-01'
        """
        cursor.execute(query2, (self.division_id,))
        finished_onboarding = len(cursor.fetchall()) > 0
        results['finished_onboarding'] = finished_onboarding
        print(f"2. Finished Onboarding: {finished_onboarding}")
        
        # 3. Added players onboarding
        query3 = """
        SELECT DISTINCT dtm.division_id
        FROM division_teams dtm
        INNER JOIN team_players tp ON dtm.team_id = tp.team_id
        INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
        WHERE dtm.division_id = %s
        AND ta.action_category = 'Owner Onboarding Flow'
        AND ta.action_name LIKE '%%Players Added%%'
        AND ta.creation_time >= '2025-06-01'
        """
        cursor.execute(query3, (self.division_id,))
        added_players_onboarding = len(cursor.fetchall()) > 0
        results['added_players_onboarding'] = added_players_onboarding
        print(f"3. Added Players (Onboarding): {added_players_onboarding}")
        
        # 4. Added players team page
        query4 = """
        SELECT DISTINCT dtm.division_id
        FROM division_teams dtm
        INNER JOIN team_players tp ON dtm.team_id = tp.team_id
        INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
        WHERE dtm.division_id = %s
        AND ta.action_category = 'Team Page'
        AND ta.action_name LIKE '%%Players Added%%'
        AND ta.creation_time >= '2025-06-01'
        """
        cursor.execute(query4, (self.division_id,))
        added_players_team_page = len(cursor.fetchall()) > 0
        results['added_players_team_page'] = added_players_team_page
        print(f"4. Added Players (Team Page): {added_players_team_page}")
        
        # 5. Bot contacted
        query5 = """
        SELECT DISTINCT acting_division_id
        FROM tracked_actions
        WHERE acting_division_id = %s
        AND action_category = 'Owner Onboarding Bot'
        AND creation_time >= '2025-06-01'
        """
        cursor.execute(query5, (self.division_id,))
        bot_contacted = len(cursor.fetchall()) > 0
        results['bot_contacted'] = bot_contacted
        print(f"5. Bot Contacted: {bot_contacted}")
        
        # 6. Lock games modal
        query6 = """
        SELECT DISTINCT dtm.division_id
        FROM division_teams dtm
        INNER JOIN tracked_actions ta ON dtm.team_id = ta.target_team_id
        WHERE dtm.division_id = %s
        AND ta.action_category = 'Lock Games Modal'
        AND ta.creation_time >= '2025-06-01'
        """
        cursor.execute(query6, (self.division_id,))
        lock_games_modal = len(cursor.fetchall()) > 0
        results['lock_games_modal'] = lock_games_modal
        print(f"6. Lock Games Modal: {lock_games_modal}")
        
        cursor.close()
        return results
    
    def get_family_cohort(self, num_families):
        """Convert family count to cohort string - uses centralized function"""
        return get_cohort_label(num_families, method='family')
    
    def print_summary(self, division_data, teams, apps_family_count, tracked_actions):
        """Print final summary"""
        print(f"\n{'='*80}")
        print("SUMMARY - DATA_FETCHER LOGIC")
        print(f"{'='*80}")
        
        print(f"\nDivision ID: {self.division_id}")
        print(f"Game Status: {division_data['game_status']}")
        print(f"Number of Games: {division_data['num_games']}")
        print(f"Number of Teams: {len(teams)}")
        
        print(f"\nRoster Counts:")
        print(f"  Juan Method (Redshift families): {division_data['num_families_juan']}")
        print(f"  Roster Method (MySQL query): {apps_family_count['total_families_query']}")
        print(f"  Roster Method (MySQL manual): {apps_family_count['total_families_manual']}")
        
        print(f"\nRoster Cohorts:")
        print(f"  Juan (as families): {division_data['num_families_juan']}")
        print(f"  Roster Players: {apps_family_count['cohort']}")
        
        print(f"\nTracked Actions Flags:")
        for action, value in tracked_actions.items():
            print(f"  {action}: {value}")

def main():
    """Main execution"""
    if len(sys.argv) < 2:
        print("Usage: python division_family_inspector.py <division_id>")
        print("Example: python division_family_inspector.py 19069")
        sys.exit(1)
    
    division_id = sys.argv[1]
    
    inspector = DivisionRosterInspector()
    
    try:
        inspector.connect_databases()
        inspector.inspect_division(division_id)
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    finally:
        inspector.disconnect_databases()

if __name__ == "__main__":
    main()