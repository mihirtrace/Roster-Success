#!/usr/bin/env python3
"""
Division Inspector - Detailed query-by-query analysis for a single division
Shows results from each query in the data fetcher to help validate against ground truth
"""

import psycopg2
import mysql.connector
from mysql.connector import Error as MySQLError
import os
import sys
from datetime import datetime
from dotenv import load_dotenv
from collections import defaultdict
import json

# Load environment variables
load_dotenv()

class DivisionInspector:
    """Inspect all data for a single division through each query"""
    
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
        print(f"DIVISION INSPECTOR - Division ID: {division_id}")
        print(f"{'='*80}")
        
        # Run each query in sequence
        division_data = self.query1_redshift_division()
        if not division_data:
            print(f"\n❌ Division {division_id} not found in Redshift")
            return
        
        teams = self.query2_mysql_teams()
        division_members = self.query2b_mysql_division_members()  # NEW
        apps_family_count = self.query3_mysql_apps_families()
        tracked_actions = self.query4_mysql_tracked_actions()
        
        # Summary
        self.print_summary(division_data, teams, apps_family_count, tracked_actions)
    
    def query1_redshift_division(self):
        """Query 1: Fetch division data from Redshift"""
        print(f"\n{'='*60}")
        print("QUERY 1: Redshift Division Data")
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
            END as is_bulk,
            d.division_creation_time,
            d.channels,
            d.num_teams
        FROM dbt_prod.flex_watch_divisions_over_games d
        WHERE d.division_id = %s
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
                'is_bulk': result[6],
                'division_creation_time': result[7],
                'channels': result[8],
                'num_teams': result[9]
            }
            
            print(f"Division ID: {data['division_id']}")
            print(f"Creation Time: {data['division_creation_time']}")
            print(f"First Game Date: {data['first_game_date']}")
            print(f"First Game Week: {data['first_game_week']}")
            print(f"Game Status: {data['game_status']}")
            print(f"Number of Games: {data['num_games']}")
            print(f"Number of Teams: {data['num_teams']}")
            print(f"Families (Juan Method): {data['num_families_juan']}")
            print(f"Channels: {data['channels']}")
            print(f"Is Bulk: {data['is_bulk']}")
            
            # Calculate cohort
            families = data['num_families_juan']
            if families == 0:
                cohort = '0 families'
            elif 1 <= families <= 2:
                cohort = '1-2 families'
            elif 3 <= families <= 4:
                cohort = '3-4 families'
            elif 5 <= families <= 6:
                cohort = '5-6 families'
            else:
                cohort = '7+ families'
            print(f"Family Cohort (Juan): {cohort}")
            
            return data
        else:
            return None
    
    def query2_mysql_teams(self):
        """Query 2: Fetch teams for this division"""
        print(f"\n{'='*60}")
        print("QUERY 2: MySQL Division Teams")
        print(f"{'='*60}")
        
        cursor = self.mysql_conn.cursor(dictionary=True)
        
        query = """
        SELECT 
            dt.division_id,
            dt.team_id,
            t.name as team_name,
            t.creation_time as team_creation_time,
            COUNT(DISTINCT tp.user_id) as total_players,
            COUNT(DISTINCT CASE WHEN tp.is_active = 1 THEN tp.user_id END) as active_players,
            COUNT(DISTINCT CASE WHEN tp.is_follower = 0 THEN tp.user_id END) as non_followers
        FROM division_teams dt
        INNER JOIN teams t ON dt.team_id = t.team_id
        LEFT JOIN team_players tp ON dt.team_id = tp.team_id
        WHERE dt.division_id = %s
        GROUP BY dt.division_id, dt.team_id, t.name, t.creation_time
        ORDER BY t.name
        """
        
        cursor.execute(query, (self.division_id,))
        teams = cursor.fetchall()
        cursor.close()
        
        print(f"Total teams found: {len(teams)}")
        for i, team in enumerate(teams, 1):
            print(f"\nTeam {i}:")
            print(f"  Team ID: {team['team_id']}")
            print(f"  Team Name: {team['team_name']}")
            print(f"  Created: {team['team_creation_time']}")
            print(f"  Total Players: {team['total_players']}")
            print(f"  Active Players: {team['active_players']}")
            print(f"  Non-Followers: {team['non_followers']}")
        
        return teams
    
    def query2b_mysql_division_members(self):
        """Query 2b: Fetch division members (NEW)"""
        print(f"\n{'='*60}")
        print("QUERY 2b: MySQL Division Members")
        print(f"{'='*60}")
        
        cursor = self.mysql_conn.cursor(dictionary=True)
        
        query = """
        SELECT 
            dm.division_id,
            dm.user_id,
            u.email,
            u.name,
            u.first_name,
            u.last_name
        FROM division_members dm
        INNER JOIN users u ON dm.user_id = u.user_id
        WHERE dm.division_id = %s
        ORDER BY u.email
        """
        
        cursor.execute(query, (self.division_id,))
        members = cursor.fetchall()
        cursor.close()
        
        print(f"Total division members found: {len(members)}")
        for i, member in enumerate(members[:10], 1):
            name = member['name'] or f"{member['first_name']} {member['last_name']}".strip() or "No name"
            print(f"\nMember {i}:")
            print(f"  User ID: {member['user_id']}")
            print(f"  Email: {member['email']}")
            print(f"  Name: {name}")
        
        if len(members) > 10:
            print(f"\n... and {len(members) - 10} more members")
        
        return members
    
    def query3_mysql_apps_families(self):
        """Query 3: Apps method family counting with detailed breakdown"""
        print(f"\n{'='*60}")
        print("QUERY 3: MySQL Apps Family Count")
        print(f"{'='*60}")
        
        cursor = self.mysql_conn.cursor(dictionary=True)
        
        # Part 1: Non-dummy players
        print("\nPart 1: Non-dummy players")
        print("-" * 40)
        
        query1 = """
        SELECT 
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
        
        print(f"Non-dummy players found: {len(non_dummy_players)}")
        for i, player in enumerate(non_dummy_players[:10], 1):  # Show first 10
            name = player['name'] or f"{player['first_name']} {player['last_name']}".strip() or "No name"
            print(f"  {i}. User {player['user_id']}: {player['email']} ({name})")
        if len(non_dummy_players) > 10:
            print(f"  ... and {len(non_dummy_players) - 10} more")
        
        # Part 2: Dummy players and their parents
        print("\nPart 2: Dummy players and their parents")
        print("-" * 40)
        
        query2 = """
        SELECT 
            players.user_id as player_id,
            players.email as player_email,
            players.name as player_name,
            ur.related_user_id as parent_id,
            parents.email as parent_email,
            parents.name as parent_name,
            tp.team_id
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
        ORDER BY players.email
        """
        
        cursor.execute(query2, (self.division_id,))
        dummy_players = cursor.fetchall()
        
        print(f"Dummy players found: {len(dummy_players)}")
        unique_parents = {}
        for player in dummy_players[:10]:  # Show first 10
            print(f"  Dummy {player['player_id']}: {player['player_email']}")
            if player['parent_id']:
                print(f"    → Parent {player['parent_id']}: {player['parent_email']}")
                unique_parents[player['parent_id']] = player['parent_email']
            else:
                print(f"    → No parent found!")
        if len(dummy_players) > 10:
            print(f"  ... and {len(dummy_players) - 10} more")
        
        # Count all unique parents
        for player in dummy_players:
            if player['parent_id']:
                unique_parents[player['parent_id']] = player['parent_email']
        
        # Calculate total
        total_families_apps = len(non_dummy_players) + len(unique_parents)
        
        print(f"\nApps Method Summary:")
        print(f"  Non-dummy players: {len(non_dummy_players)}")
        print(f"  Unique parents of dummies: {len(unique_parents)}")
        print(f"  Total families (Apps): {total_families_apps}")
        
        # Calculate cohort
        if total_families_apps == 0:
            cohort = '0 families'
        elif 1 <= total_families_apps <= 2:
            cohort = '1-2 families'
        elif 3 <= total_families_apps <= 4:
            cohort = '3-4 families'
        elif 5 <= total_families_apps <= 6:
            cohort = '5-6 families'
        else:
            cohort = '7+ families'
        print(f"  Family Cohort (Apps): {cohort}")
        
        cursor.close()
        return {
            'non_dummy_count': len(non_dummy_players),
            'unique_parent_count': len(unique_parents),
            'total_families': total_families_apps,
            'cohort': cohort
        }
    
    def query4_mysql_tracked_actions(self):
        """Query 4: All tracked actions queries"""
        print(f"\n{'='*60}")
        print("QUERY 4: MySQL Tracked Actions (6 queries)")
        print(f"{'='*60}")
        
        cursor = self.mysql_conn.cursor(dictionary=True)
        results = {}
        
        # First, let's see what tracked actions exist for our division members
        print("\nDEBUG: Checking all tracked actions for division members")
        print("-" * 40)
        
        debug_query = """
        SELECT 
            dm.user_id,
            u.email,
            COUNT(ta.acting_user_id) as total_actions,
            COUNT(DISTINCT ta.action_category) as unique_categories
        FROM division_members dm
        INNER JOIN users u ON dm.user_id = u.user_id
        LEFT JOIN tracked_actions ta ON dm.user_id = ta.acting_user_id
        WHERE dm.division_id = %s
        AND (ta.creation_time >= '2025-06-01' OR ta.creation_time IS NULL)
        GROUP BY dm.user_id, u.email
        """
        
        cursor.execute(debug_query, (self.division_id,))
        debug_results = cursor.fetchall()
        
        for user in debug_results:
            print(f"User {user['user_id']} ({user['email']}): {user['total_actions']} total actions, {user['unique_categories']} categories")
        
        # Let's also see a sample of their actions
        sample_query = """
        SELECT 
            ta.acting_user_id,
            ta.action_category,
            ta.action_name,
            ta.creation_time
        FROM division_members dm
        INNER JOIN tracked_actions ta ON dm.user_id = ta.acting_user_id
        WHERE dm.division_id = %s
        AND ta.creation_time >= '2025-06-01'
        ORDER BY ta.creation_time DESC
        LIMIT 10
        """
        
        cursor.execute(sample_query, (self.division_id,))
        sample_actions = cursor.fetchall()
        
        if sample_actions:
            print("\nSample of recent actions by division members:")
            for action in sample_actions:
                print(f"  {action['creation_time']}: {action['action_category']} - {action['action_name']}")
        else:
            print("\nNo tracked actions found for division members since 2025-06-01")
            
        # Let's check specific categories
        category_query = """
        SELECT 
            ta.action_category,
            ta.action_name,
            COUNT(*) as count
        FROM division_members dm
        INNER JOIN tracked_actions ta ON dm.user_id = ta.acting_user_id
        WHERE dm.division_id = %s
        AND ta.creation_time >= '2025-06-01'
        AND ta.action_category IN ('Owner Onboarding Flow', 'Team Page', 'Lock Games Modal')
        GROUP BY ta.action_category, ta.action_name
        ORDER BY ta.action_category, COUNT(*) DESC
        """
        
        cursor.execute(category_query, (self.division_id,))
        category_actions = cursor.fetchall()
        
        if category_actions:
            print("\nBreakdown of actions by category:")
            for action in category_actions:
                print(f"  {action['action_category']} - {action['action_name']}: {action['count']} times")
        
        if sample_actions:
            print("\nSample of recent actions by division members:")
            for action in sample_actions:
                print(f"  {action['creation_time']}: {action['action_category']} - {action['action_name']}")
        else:
            print("\nNo tracked actions found for division members since 2025-06-01")
        
        # 4a. Owner Onboarding
        print("\n4a. Owner Onboarding Divisions")
        print("-" * 40)
        
        query4a = """
        SELECT 
            COUNT(DISTINCT ta.acting_user_id) as unique_users,
            COUNT(*) as total_actions,
            MIN(ta.creation_time) as first_action,
            MAX(ta.creation_time) as last_action
        FROM division_members dm
        INNER JOIN tracked_actions ta ON dm.user_id = ta.acting_user_id
        WHERE dm.division_id = %s
        AND ta.action_category = 'Owner Onboarding Flow'
        AND ta.creation_time >= '2025-06-01'
        """
        
        cursor.execute(query4a, (self.division_id,))
        result = cursor.fetchone()
        has_owner_onboarding = result['total_actions'] > 0
        results['owner_onboarding'] = has_owner_onboarding
        
        print(f"Has Owner Onboarding: {has_owner_onboarding}")
        if has_owner_onboarding:
            print(f"  Unique users: {result['unique_users']}")
            print(f"  Total actions: {result['total_actions']}")
            print(f"  First action: {result['first_action']}")
            print(f"  Last action: {result['last_action']}")
        
        # 4b. Finished Onboarding
        print("\n4b. Finished Onboarding (Download App)")
        print("-" * 40)
        
        query4b = """
        SELECT 
            COUNT(DISTINCT ta.acting_user_id) as unique_users,
            COUNT(*) as total_actions
        FROM division_members dm
        INNER JOIN tracked_actions ta ON dm.user_id = ta.acting_user_id
        WHERE dm.division_id = %s
        AND ta.action_category = 'Owner Onboarding Flow'
        AND ta.action_name = 'Step Visited: Download App'
        AND ta.creation_time >= '2025-06-01'
        """
        
        cursor.execute(query4b, (self.division_id,))
        result = cursor.fetchone()
        finished_onboarding = result['total_actions'] > 0
        results['finished_onboarding'] = finished_onboarding
        
        print(f"Finished Onboarding: {finished_onboarding}")
        if finished_onboarding:
            print(f"  Unique users: {result['unique_users']}")
            print(f"  Total actions: {result['total_actions']}")
        
        # 4c. Added Players Onboarding
        print("\n4c. Added Players (Onboarding Flow)")
        print("-" * 40)
        
        query4c = """
        SELECT 
            COUNT(DISTINCT ta.acting_user_id) as unique_users,
            COUNT(*) as total_actions,
            GROUP_CONCAT(DISTINCT ta.action_name) as action_names
        FROM division_members dm
        INNER JOIN tracked_actions ta ON dm.user_id = ta.acting_user_id
        WHERE dm.division_id = %s
        AND ta.action_category = 'Owner Onboarding Flow'
        AND (ta.action_name LIKE '%%Player Added%%' OR ta.action_name LIKE '%%Players Added%%')
        AND ta.creation_time >= '2025-06-01'
        """
        
        cursor.execute(query4c, (self.division_id,))
        result = cursor.fetchone()
        added_players_onboarding = result['total_actions'] > 0
        results['added_players_onboarding'] = added_players_onboarding
        
        print(f"Added Players (Onboarding): {added_players_onboarding}")
        if added_players_onboarding:
            print(f"  Unique users: {result['unique_users']}")
            print(f"  Total actions: {result['total_actions']}")
            if result['action_names']:
                print(f"  Action names: {result['action_names']}")
        
        # 4d. Added Players Team Page
        print("\n4d. Added Players (Team Page)")
        print("-" * 40)
        
        query4d = """
        SELECT 
            COUNT(DISTINCT ta.acting_user_id) as unique_users,
            COUNT(*) as total_actions,
            GROUP_CONCAT(DISTINCT ta.action_name) as action_names
        FROM division_members dm
        INNER JOIN tracked_actions ta ON dm.user_id = ta.acting_user_id
        WHERE dm.division_id = %s
        AND ta.action_category = 'Team Page'
        AND (ta.action_name LIKE '%%Player Added%%' OR ta.action_name LIKE '%%Players Added%%')
        AND ta.creation_time >= '2025-06-01'
        """
        
        cursor.execute(query4d, (self.division_id,))
        result = cursor.fetchone()
        added_players_team_page = result['total_actions'] > 0
        results['added_players_team_page'] = added_players_team_page
        
        print(f"Added Players (Team Page): {added_players_team_page}")
        if added_players_team_page:
            print(f"  Unique users: {result['unique_users']}")
            print(f"  Total actions: {result['total_actions']}")
            if result['action_names']:
                print(f"  Action names: {result['action_names']}")
        
        # 4e. Bot Contacted
        print("\n4e. Bot Contacted")
        print("-" * 40)
        
        query4e = """
        SELECT 
            COUNT(*) as total_actions,
            MIN(creation_time) as first_contact,
            MAX(creation_time) as last_contact
        FROM tracked_actions
        WHERE acting_division_id = %s
        AND action_category = 'Owner Onboarding Bot'
        AND creation_time >= '2025-06-01'
        """
        
        cursor.execute(query4e, (self.division_id,))
        result = cursor.fetchone()
        bot_contacted = result['total_actions'] > 0
        results['bot_contacted'] = bot_contacted
        
        print(f"Bot Contacted: {bot_contacted}")
        if bot_contacted:
            print(f"  Total actions: {result['total_actions']}")
            print(f"  First contact: {result['first_contact']}")
            print(f"  Last contact: {result['last_contact']}")
        
        # 4f. Lock Games Modal
        print("\n4f. Lock Games Modal")
        print("-" * 40)
        
        # Check if division members used Lock Games Modal
        query4f = """
        SELECT 
            COUNT(DISTINCT ta.acting_user_id) as unique_users,
            COUNT(*) as total_actions
        FROM division_members dm
        INNER JOIN tracked_actions ta ON dm.user_id = ta.acting_user_id
        WHERE dm.division_id = %s
        AND ta.action_category = 'Lock Games Modal'
        AND ta.creation_time >= '2025-06-01'
        """
        
        cursor.execute(query4f, (self.division_id,))
        result = cursor.fetchone()
        lock_games_modal = result['total_actions'] > 0
        results['lock_games_modal'] = lock_games_modal
        
        print(f"Lock Games Modal: {lock_games_modal}")
        if lock_games_modal:
            print(f"  Unique users: {result['unique_users']}")
            print(f"  Total actions: {result['total_actions']}")
        
        cursor.close()
        return results
    
    def print_summary(self, division_data, teams, apps_family_count, tracked_actions):
        """Print final summary for validation"""
        print(f"\n{'='*80}")
        print("SUMMARY FOR VALIDATION")
        print(f"{'='*80}")
        
        print(f"\nDivision ID: {self.division_id}")
        print(f"Creation Date: {division_data['division_creation_time']}")
        print(f"Game Status: {division_data['game_status']}")
        print(f"Number of Games: {division_data['num_games']}")
        print(f"Number of Teams: {len(teams)}")
        
        print(f"\nFamily Counts:")
        print(f"  Juan Method (Redshift): {division_data['num_families_juan']}")
        print(f"  Apps Method (MySQL): {apps_family_count['total_families']}")
        print(f"  Difference: {abs(division_data['num_families_juan'] - apps_family_count['total_families'])}")
        
        print(f"\nTracked Actions Flags:")
        for action, value in tracked_actions.items():
            print(f"  {action}: {value}")
        
        print(f"\nData to Validate:")
        print(f"1. Check if {len(teams)} teams is correct")
        print(f"2. Verify family counts match reality")
        print(f"3. Confirm tracked action flags are accurate")
        print(f"4. Validate game status and count")

def main():
    """Main execution"""
    if len(sys.argv) < 2:
        print("Usage: python division_inspector.py <division_id>")
        print("Example: python division_inspector.py 12345")
        sys.exit(1)
    
    division_id = sys.argv[1]
    
    inspector = DivisionInspector()
    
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