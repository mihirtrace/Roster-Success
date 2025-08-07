#!/usr/bin/env python3
"""
Dynamic Roster Cohort Matrix with Client-Side Filtering
Supports both Juan and Apps query methods for family counting
Uses dual database connections: Redshift for divisions, MySQL for everything else
"""

import psycopg2
import mysql.connector
from mysql.connector import Error as MySQLError
import os
import sys
import threading
import time
import json
from datetime import datetime
from dotenv import load_dotenv
from collections import defaultdict

# Load environment variables
load_dotenv()

class Spinner:
    """ASCII loading spinner for CLI operations."""
    def __init__(self, message="Loading"):
        self.spinner_cycle = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self.stop_running = threading.Event()
        self.spin_thread = None
        self.message = message
        self.is_tty = sys.stdout.isatty()
        
    def start(self):
        if not self.is_tty:
            print(f"{self.message}...")
            return
        self.stop_running.clear()
        self.spin_thread = threading.Thread(target=self._spin)
        self.spin_thread.daemon = True
        self.spin_thread.start()
        
    def _spin(self):
        i = 0
        while not self.stop_running.is_set():
            sys.stdout.write(f'\r{self.spinner_cycle[i % len(self.spinner_cycle)]} {self.message}...')
            sys.stdout.flush()
            time.sleep(0.1)
            i += 1
            
    def stop(self):
        if not self.is_tty:
            return
        if self.spin_thread:
            self.stop_running.set()
            self.spin_thread.join()
            sys.stdout.write('\r' + ' ' * (len(self.message) + 10) + '\r')
            sys.stdout.flush()

def get_redshift_connection():
    """Create database connection to Redshift"""
    try:
        connection = psycopg2.connect(
            host=os.getenv('REDSHIFT_HOST'),
            database=os.getenv('REDSHIFT_DATABASE'),
            user=os.getenv('REDSHIFT_USER'),
            password=os.getenv('REDSHIFT_PASSWORD'),
            port=5439
        )
        connection.autocommit = True
        
        cursor = connection.cursor()
        schema = os.getenv('REDSHIFT_SCHEMA')
        if schema:
            cursor.execute(f"SET search_path TO {schema}")
        cursor.close()
        
        return connection
    except Exception as e:
        print(f"Error connecting to Redshift: {e}")
        sys.exit(1)

def get_mysql_connection():
    """Create database connection to MySQL"""
    try:
        connection = mysql.connector.connect(
            host=os.getenv('MYSQL_HOST'),
            port=3306,
            database=os.getenv('MYSQL_DATABASE'),
            user=os.getenv('MYSQL_USER'),
            password=os.getenv('MYSQL_PASSWORD')
        )
        return connection
    except MySQLError as e:
        print(f"Error connecting to MySQL: {e}")
        sys.exit(1)

def fetch_divisions_from_redshift(redshift_conn):
    """Fetch division data from Redshift"""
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
    WHERE d.division_creation_time >= '2025-06-01'
    """
    
    cursor = redshift_conn.cursor()
    cursor.execute(query)
    results = cursor.fetchall()
    cursor.close()
    
    divisions = {}
    for row in results:
        divisions[row[0]] = {
            'division_id': row[0],
            'first_game_week': row[1],
            'num_games': row[2],
            'num_families_juan': row[3],
            'game_status': row[4],
            'first_game_date': row[5],
            'is_bulk': row[6]
        }
    
    return divisions

def fetch_division_status_from_mysql(mysql_conn, division_ids):
    """Fetch division content_access status from MySQL"""
    if not division_ids:
        return {}
    
    cursor = mysql_conn.cursor()
    
    # Create placeholders for the query
    placeholders = ','.join(['%s'] * len(division_ids))
    query = f"""
    SELECT 
        division_id,
        content_access
    FROM divisions
    WHERE division_id IN ({placeholders})
    """
    
    cursor.execute(query, division_ids)
    results = cursor.fetchall()
    cursor.close()
    
    # Create dictionary with status
    division_status = {}
    for row in results:
        content_access = row[1]
        # Active if auto_allowed or manual_allowed, Inactive otherwise
        if content_access in ['auto_allowed', 'manual_allowed']:
            division_status[row[0]] = 'active'
        else:
            division_status[row[0]] = 'inactive'
    
    return division_status

def fetch_division_teams_from_mysql(mysql_conn, division_ids):
    """Fetch division teams mapping from MySQL"""
    if not division_ids:
        return {}
    
    cursor = mysql_conn.cursor(dictionary=True)
    
    # Create placeholders for the query
    placeholders = ','.join(['%s'] * len(division_ids))
    query = f"""
    SELECT 
        dt.division_id,
        dt.team_id,
        t.name as team_name
    FROM division_teams dt
    INNER JOIN teams t ON dt.team_id = t.team_id
    WHERE dt.division_id IN ({placeholders})
    """
    
    cursor.execute(query, division_ids)
    results = cursor.fetchall()
    cursor.close()
    
    # Group by division_id
    division_teams = defaultdict(list)
    for row in results:
        division_teams[row['division_id']].append({
            'team_id': row['team_id'],
            'team_name': row['team_name']
        })
    
    return division_teams

def fetch_apps_family_counts_from_mysql(mysql_conn, division_ids):
    """Fetch Apps method family counts from MySQL"""
    if not division_ids:
        return {}
    
    cursor = mysql_conn.cursor()
    
    # Create placeholders
    placeholders = ','.join(['%s'] * len(division_ids))
    
    # Apps method query adapted for MySQL
    query = f"""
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
    """
    
    # Execute with division_ids twice (for both parts of the UNION)
    cursor.execute(query, division_ids + division_ids)
    results = cursor.fetchall()
    cursor.close()
    
    apps_counts = {}
    for row in results:
        apps_counts[row[0]] = int(row[1]) if row[1] is not None else 0
    
    return apps_counts

def fetch_tracked_actions_flags_from_mysql(mysql_conn, division_ids):
    """Fetch tracked actions flags from MySQL"""
    if not division_ids:
        return {}, {}, {}, {}, {}, {}, {}, {}
    
    cursor = mysql_conn.cursor()
    
    # Create placeholders
    placeholders = ','.join(['%s'] * len(division_ids))
    
    # Owner onboarding divisions
    query1 = f"""
    SELECT DISTINCT dtm.division_id
    FROM division_teams dtm
    INNER JOIN team_players tp ON dtm.team_id = tp.team_id
    INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
    WHERE dtm.division_id IN ({placeholders})
    AND ta.action_category = 'Owner Onboarding Flow'
    AND ta.creation_time >= '2025-06-01'
    """
    cursor.execute(query1, division_ids)
    owner_onboarding = set(row[0] for row in cursor.fetchall())
    
    # Finished onboarding divisions
    query2 = f"""
    SELECT DISTINCT dtm.division_id
    FROM division_teams dtm
    INNER JOIN team_players tp ON dtm.team_id = tp.team_id
    INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
    WHERE dtm.division_id IN ({placeholders})
    AND ta.action_category = 'Owner Onboarding Flow'
    AND ta.action_name = 'Step Visited: Download App'
    AND ta.creation_time >= '2025-06-01'
    """
    cursor.execute(query2, division_ids)
    finished_onboarding = set(row[0] for row in cursor.fetchall())
    
    # Added players onboarding divisions
    query3 = f"""
    SELECT DISTINCT dtm.division_id
    FROM division_teams dtm
    INNER JOIN team_players tp ON dtm.team_id = tp.team_id
    INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
    WHERE dtm.division_id IN ({placeholders})
    AND ta.action_category = 'Owner Onboarding Flow'
    AND ta.action_name LIKE '%%Players Added%%'
    AND ta.creation_time >= '2025-06-01'
    """
    cursor.execute(query3, division_ids)
    added_players_onboarding = set(row[0] for row in cursor.fetchall())
    
    # Added players team page divisions
    query4 = f"""
    SELECT DISTINCT dtm.division_id
    FROM division_teams dtm
    INNER JOIN team_players tp ON dtm.team_id = tp.team_id
    INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
    WHERE dtm.division_id IN ({placeholders})
    AND ta.action_category = 'Team Page'
    AND ta.action_name LIKE '%%Players Added%%'
    AND ta.creation_time >= '2025-06-01'
    """
    cursor.execute(query4, division_ids)
    added_players_team_page = set(row[0] for row in cursor.fetchall())
    
    # Bot contacted divisions
    query5 = f"""
    SELECT DISTINCT acting_division_id
    FROM tracked_actions
    WHERE acting_division_id IN ({placeholders})
    AND action_category = 'Owner Onboarding Bot'
    AND creation_time >= '2025-06-01'
    """
    cursor.execute(query5, division_ids)
    bot_contacted = set(row[0] for row in cursor.fetchall())
    
    # Lock games modal divisions
    query6 = f"""
    SELECT DISTINCT dtm.division_id
    FROM division_teams dtm
    INNER JOIN tracked_actions ta ON dtm.team_id = ta.target_team_id
    WHERE dtm.division_id IN ({placeholders})
    AND ta.action_category = 'Lock Games Modal'
    AND ta.creation_time >= '2025-06-01'
    """
    cursor.execute(query6, division_ids)
    lock_games_modal = set(row[0] for row in cursor.fetchall())
    
    # Onboarding A divisions (action_group = 'A')
    query7 = f"""
    SELECT DISTINCT dtm.division_id
    FROM division_teams dtm
    INNER JOIN team_players tp ON dtm.team_id = tp.team_id
    INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
    WHERE dtm.division_id IN ({placeholders})
    AND ta.action_category = 'Owner Onboarding Flow'
    AND ta.action_group = 'A'
    AND ta.creation_time >= '2025-06-01'
    """
    cursor.execute(query7, division_ids)
    onboarding_a = set(row[0] for row in cursor.fetchall())
    
    # Onboarding B divisions (action_group = 'B')
    query8 = f"""
    SELECT DISTINCT dtm.division_id
    FROM division_teams dtm
    INNER JOIN team_players tp ON dtm.team_id = tp.team_id
    INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
    WHERE dtm.division_id IN ({placeholders})
    AND ta.action_category = 'Owner Onboarding Flow'
    AND ta.action_group = 'B'
    AND ta.creation_time >= '2025-06-01'
    """
    cursor.execute(query8, division_ids)
    onboarding_b = set(row[0] for row in cursor.fetchall())
    
    cursor.close()
    
    return owner_onboarding, finished_onboarding, added_players_onboarding, added_players_team_page, bot_contacted, lock_games_modal, onboarding_a, onboarding_b

def fetch_complete_data_with_both_methods():
    """Fetch all division data with filter metadata and both family counting methods"""
    
    spinner = Spinner("Connecting to databases")
    spinner.start()
    redshift_conn = get_redshift_connection()
    mysql_conn = get_mysql_connection()
    spinner.stop()
    
    try:
        # 1. Fetch divisions from Redshift
        spinner = Spinner("Fetching divisions from Redshift")
        spinner.start()
        divisions = fetch_divisions_from_redshift(redshift_conn)
        spinner.stop()
        
        division_ids = list(divisions.keys())
        print(f"Found {len(division_ids)} divisions")
        
        # 2. Fetch division status from MySQL
        spinner = Spinner("Fetching division status from MySQL")
        spinner.start()
        division_status = fetch_division_status_from_mysql(mysql_conn, division_ids)
        spinner.stop()
        
        # 3. Fetch division teams from MySQL
        spinner = Spinner("Fetching teams from MySQL")
        spinner.start()
        division_teams = fetch_division_teams_from_mysql(mysql_conn, division_ids)
        spinner.stop()
        
        # 4. Fetch Apps family counts from MySQL
        spinner = Spinner("Fetching Apps family counts from MySQL")
        spinner.start()
        apps_counts = fetch_apps_family_counts_from_mysql(mysql_conn, division_ids)
        spinner.stop()
        
        # 5. Fetch tracked actions flags from MySQL
        spinner = Spinner("Fetching tracked actions from MySQL")
        spinner.start()
        owner_onboarding, finished_onboarding, added_players_onboarding, added_players_team_page, bot_contacted, lock_games_modal, onboarding_a, onboarding_b = \
            fetch_tracked_actions_flags_from_mysql(mysql_conn, division_ids)
        spinner.stop()
        
        # 5. Combine all data
        all_divisions = []
        for division_id, div_data in divisions.items():
            # Format week
            if div_data['first_game_week'] is None:
                week_str = 'Not Started'
            else:
                week_date = div_data['first_game_week']
                week_str = week_date.strftime('%m/%d')
                
                # Skip weeks before 6/9 (June 9th)
                if week_date < datetime(2025, 6, 9):
                    continue
            
            # Get family counts
            num_families_juan = div_data['num_families_juan']
            num_families_apps = apps_counts.get(division_id, 0)
            
            # Determine family cohorts
            family_cohort_juan = get_family_cohort(num_families_juan)
            family_cohort_apps = get_family_cohort(num_families_apps)
            
            # Get teams
            teams = division_teams.get(division_id, [])
            
            all_divisions.append({
                'division_id': division_id,
                'week': week_str,
                'family_cohort': family_cohort_juan,  # Default to Juan method
                'family_cohort_juan': family_cohort_juan,
                'family_cohort_apps': family_cohort_apps,
                'num_games': div_data['num_games'],
                'num_families': num_families_juan,  # Default to Juan method
                'num_families_juan': num_families_juan,
                'num_families_apps': num_families_apps,
                'game_status': div_data['game_status'],
                'division_status': division_status.get(division_id, 'inactive'),
                'visited_owner_onboarding': division_id in owner_onboarding,
                'finished_owner_onboarding': division_id in finished_onboarding,
                'added_players_onboarding': division_id in added_players_onboarding,
                'added_players_team_page': division_id in added_players_team_page,
                'bot_contacted': division_id in bot_contacted,
                'lock_games_modal': division_id in lock_games_modal,
                'onboarding_a': division_id in onboarding_a,
                'onboarding_b': division_id in onboarding_b,
                'is_bulk': div_data['is_bulk'],
                'teams': teams
            })
        
        return all_divisions
        
    finally:
        redshift_conn.close()
        mysql_conn.close()

def get_family_cohort(num_families):
    """Convert family count to cohort string"""
    if num_families == 0:
        return '0 families'
    elif 1 <= num_families <= 2:
        return '1-2 families'
    elif 3 <= num_families <= 4:
        return '3-4 families'
    elif 5 <= num_families <= 6:
        return '5-6 families'
    else:
        return '7+ families'

# Keep the original function name for backward compatibility
def fetch_complete_data_with_filters():
    """Wrapper for backward compatibility"""
    return fetch_complete_data_with_both_methods()