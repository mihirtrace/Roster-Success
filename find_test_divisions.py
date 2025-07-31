#!/usr/bin/env python3
"""
Find Test Divisions - Helper script to find interesting divisions for testing
"""

import psycopg2
import mysql.connector
import os
import sys
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def get_connections():
    """Get database connections"""
    mysql_conn = mysql.connector.connect(
        host=os.getenv('MYSQL_HOST'),
        port=3306,
        database=os.getenv('MYSQL_DATABASE'),
        user=os.getenv('MYSQL_USER'),
        password=os.getenv('MYSQL_PASSWORD')
    )
    
    redshift_conn = psycopg2.connect(
        host=os.getenv('REDSHIFT_HOST'),
        database=os.getenv('REDSHIFT_DATABASE'),
        user=os.getenv('REDSHIFT_USER'),
        password=os.getenv('REDSHIFT_PASSWORD'),
        port=5439
    )
    redshift_conn.autocommit = True
    
    cursor = redshift_conn.cursor()
    schema = os.getenv('REDSHIFT_SCHEMA')
    if schema:
        cursor.execute(f"SET search_path TO {schema}")
    cursor.close()
    
    return mysql_conn, redshift_conn

def find_interesting_divisions():
    """Find divisions with various characteristics for testing"""
    mysql_conn, redshift_conn = get_connections()
    
    print("Finding interesting divisions for testing...\n")
    
    # 1. Find divisions with different family count discrepancies
    print("1. Divisions with Juan vs Apps count differences:")
    print("-" * 60)
    
    cursor = redshift_conn.cursor()
    query = """
    SELECT 
        division_id,
        max_num_non_dummy_family_ids as juan_count,
        num_games,
        first_game_date,
        channels
    FROM dbt_prod.flex_watch_divisions_over_games
    WHERE division_creation_time >= '2025-06-01'
    AND max_num_non_dummy_family_ids > 0
    ORDER BY max_num_non_dummy_family_ids DESC
    LIMIT 20
    """
    
    cursor.execute(query)
    divisions = cursor.fetchall()
    cursor.close()
    
    # Get Apps counts for these divisions
    if divisions:
        division_ids = [d[0] for d in divisions]
        cursor = mysql_conn.cursor()
        
        placeholders = ','.join(['%s'] * len(division_ids))
        query = f"""
        SELECT 
            division_id,
            SUM(family_count) as apps_count
        FROM (
            SELECT dt.division_id, COUNT(DISTINCT u.user_id) as family_count
            FROM division_teams dt
            INNER JOIN team_players tp ON dt.team_id = tp.team_id
            INNER JOIN users u ON tp.user_id = u.user_id
            WHERE dt.division_id IN ({placeholders})
            AND tp.is_active = 1 AND tp.is_follower = 0
            AND u.email NOT LIKE 'dummy%%@traceup.com'
            AND u.email NOT LIKE 'web-app%%@traceup.com'
            GROUP BY dt.division_id
            
            UNION ALL
            
            SELECT dt.division_id, COUNT(DISTINCT parents.user_id) as family_count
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
            AND tp.is_active = 1 AND tp.is_follower = 0
            AND (players.email LIKE 'dummy%%@traceup.com' OR players.email LIKE 'web-app%%@traceup.com')
            AND parents.user_id IS NOT NULL
            GROUP BY dt.division_id
        ) family_counts
        GROUP BY division_id
        """
        
        cursor.execute(query, division_ids + division_ids)
        apps_counts = {row[0]: row[1] for row in cursor.fetchall()}
        cursor.close()
        
        print(f"{'Division ID':<12} {'Juan':<6} {'Apps':<6} {'Diff':<6} {'Games':<6} {'Channel':<10}")
        print("-" * 60)
        
        interesting = []
        for div in divisions[:10]:
            div_id = div[0]
            juan = div[1]
            apps = apps_counts.get(div_id, 0)
            diff = abs(juan - apps)
            games = div[2]
            channel = div[4] or 'None'
            
            print(f"{div_id:<12} {juan:<6} {apps:<6} {diff:<6} {games:<6} {channel:<10}")
            
            if diff > 0:
                interesting.append(div_id)
    
    # 2. Find divisions with specific characteristics
    print("\n2. Divisions by characteristics:")
    print("-" * 60)
    
    # Bulk divisions
    cursor = redshift_conn.cursor()
    cursor.execute("""
        SELECT division_id, max_num_non_dummy_family_ids, num_games
        FROM dbt_prod.flex_watch_divisions_over_games
        WHERE division_creation_time >= '2025-06-01'
        AND channels = 'Bulk'
        LIMIT 3
    """)
    bulk_divs = cursor.fetchall()
    
    print("\nBulk Divisions:")
    for div in bulk_divs:
        print(f"  {div[0]} (families: {div[1]}, games: {div[2]})")
    
    # Not started divisions
    cursor.execute("""
        SELECT division_id, max_num_non_dummy_family_ids
        FROM dbt_prod.flex_watch_divisions_over_games
        WHERE division_creation_time >= '2025-06-01'
        AND (first_game_date IS NULL OR num_games = 0)
        AND max_num_non_dummy_family_ids > 0
        LIMIT 3
    """)
    not_started = cursor.fetchall()
    
    print("\nNot Started Divisions (with families):")
    for div in not_started:
        print(f"  {div[0]} (families: {div[1]})")
    
    # High game count divisions
    cursor.execute("""
        SELECT division_id, num_games, max_num_non_dummy_family_ids
        FROM dbt_prod.flex_watch_divisions_over_games
        WHERE division_creation_time >= '2025-06-01'
        AND num_games > 10
        ORDER BY num_games DESC
        LIMIT 3
    """)
    high_games = cursor.fetchall()
    
    print("\nHigh Game Count Divisions:")
    for div in high_games:
        print(f"  {div[0]} (games: {div[1]}, families: {div[2]})")
    
    cursor.close()
    
    # 3. Find divisions with all tracked actions
    print("\n3. Divisions with complete tracked actions:")
    print("-" * 60)
    
    cursor = mysql_conn.cursor()
    query = """
    SELECT 
        dt.division_id,
        MAX(CASE WHEN ta1.division_id IS NOT NULL THEN 1 ELSE 0 END) as has_onboarding,
        MAX(CASE WHEN ta2.division_id IS NOT NULL THEN 1 ELSE 0 END) as finished_onboarding,
        MAX(CASE WHEN ta3.acting_division_id IS NOT NULL THEN 1 ELSE 0 END) as bot_contacted
    FROM division_teams dt
    LEFT JOIN (
        SELECT DISTINCT dtm.division_id
        FROM division_teams dtm
        INNER JOIN team_players tp ON dtm.team_id = tp.team_id
        INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
        WHERE ta.action_category = 'Owner Onboarding Flow'
        AND ta.creation_time >= '2025-06-01'
    ) ta1 ON dt.division_id = ta1.division_id
    LEFT JOIN (
        SELECT DISTINCT dtm.division_id
        FROM division_teams dtm
        INNER JOIN team_players tp ON dtm.team_id = tp.team_id
        INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
        WHERE ta.action_category = 'Owner Onboarding Flow'
        AND ta.action_name = 'Step Visited: Download App'
        AND ta.creation_time >= '2025-06-01'
    ) ta2 ON dt.division_id = ta2.division_id
    LEFT JOIN (
        SELECT DISTINCT acting_division_id
        FROM tracked_actions
        WHERE action_category = 'Owner Onboarding Bot'
        AND creation_time >= '2025-06-01'
    ) ta3 ON dt.division_id = ta3.acting_division_id
    WHERE dt.division_id IN (%s)
    GROUP BY dt.division_id
    HAVING has_onboarding = 1 AND finished_onboarding = 1 AND bot_contacted = 1
    LIMIT 5
    """
    
    if interesting:
        placeholders = ','.join(['%s'] * len(interesting))
        query = query.replace('%s', placeholders)
        cursor.execute(query, interesting)
        complete_actions = cursor.fetchall()
        
        print("Divisions with all tracked actions:")
        for div in complete_actions:
            print(f"  {div[0]}")
    
    cursor.close()
    mysql_conn.close()
    redshift_conn.close()
    
    print("\n" + "="*60)
    print("RECOMMENDED TEST DIVISIONS:")
    print("="*60)
    
    if interesting:
        print(f"\n1. Division with count discrepancy: {interesting[0]}")
    if bulk_divs:
        print(f"2. Bulk division: {bulk_divs[0][0]}")
    if not_started:
        print(f"3. Not started division: {not_started[0][0]}")
    if high_games:
        print(f"4. High game count division: {high_games[0][0]}")
    
    print("\nRun: python division_inspector.py <division_id>")

if __name__ == "__main__":
    find_interesting_divisions()