#!/usr/bin/env python3
"""
Test script to count players/families on a team using the centralized module
"""

import mysql.connector
from mysql.connector import Error as MySQLError
import os
import sys
from dotenv import load_dotenv
from team_counter import TeamCounter, count_team, get_cohort_label

# Load environment variables
load_dotenv()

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

def count_team_players_apps_method(team_id):
    """Count roster players on a team using the centralized module"""
    
    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # First, get basic team info
        print(f"\n=== Team {team_id} Analysis ===\n")
        
        cursor.execute("SELECT name, creation_time FROM teams WHERE team_id = %s", (team_id,))
        team_info = cursor.fetchone()
        if team_info:
            print(f"Team Name: {team_info['name']}")
            print(f"Created: {team_info['creation_time']}")
        else:
            print(f"Team {team_id} not found!")
            return
        
        print("\n--- Database Counts ---")
        
        # Total players on team
        cursor.execute("""
            SELECT COUNT(*) as total_players
            FROM team_players
            WHERE team_id = %s
        """, (team_id,))
        result = cursor.fetchone()
        print(f"Total players in database: {result['total_players']}")
        
        # Active players
        cursor.execute("""
            SELECT COUNT(*) as active_players
            FROM team_players
            WHERE team_id = %s AND is_active = 1
        """, (team_id,))
        result = cursor.fetchone()
        print(f"Active players: {result['active_players']}")
        
        # Active non-followers
        cursor.execute("""
            SELECT COUNT(*) as active_non_followers
            FROM team_players
            WHERE team_id = %s AND is_active = 1 AND is_follower = 0
        """, (team_id,))
        result = cursor.fetchone()
        print(f"Active non-followers: {result['active_non_followers']}")
        
        # Use the centralized counter for both methods
        with TeamCounter(connection=conn) as counter:
            print("\n--- Using Centralized Counter Module ---")
            
            # Roster method (new)
            roster_result = counter.count_team_roster(team_id, method='roster')
            print(f"\nRoster Method (counts individual players):")
            print(f"  Real players: {roster_result['real_players']}")
            print(f"  Dummy players (via parents): {roster_result['dummy_players']}")
            print(f"  Total roster count: {roster_result['total']}")
            print(f"  Cohort: {get_cohort_label(roster_result['total'], 'roster')}")
            
            # Family method (original)
            family_result = counter.count_team_roster(team_id, method='family')
            print(f"\nFamily Method (counts unique families):")
            print(f"  Non-dummy families: {family_result['non_dummy_families']}")
            print(f"  Dummy families: {family_result['dummy_families']}")
            print(f"  Total family count: {family_result['total']}")
            print(f"  Cohort: {get_cohort_label(family_result['total'], 'family')}")
        
        # Also demonstrate the simple convenience function
        print("\n--- Using Simple Convenience Function ---")
        simple_count_family = count_team(team_id)  # Default is now 'family'
        simple_count_roster = count_team(team_id, method='roster')
        print(f"count_team({team_id}) = {simple_count_family} families (default)")
        print(f"count_team({team_id}, 'roster') = {simple_count_roster} players")
        
        print("\n--- Player Details ---")
        
        # Get all players with their details
        cursor.execute("""
            SELECT 
                tp.user_id,
                u.email,
                u.name,
                tp.is_active,
                tp.is_follower,
                CASE 
                    WHEN u.email LIKE 'dummy%%@traceup.com' THEN 'dummy'
                    WHEN u.email LIKE 'web-app%%@traceup.com' THEN 'web-app-dummy'
                    ELSE 'real'
                END as user_type
            FROM team_players tp
            INNER JOIN users u ON tp.user_id = u.user_id
            WHERE tp.team_id = %s
            ORDER BY user_type, u.email
        """, (team_id,))
        
        players = cursor.fetchall()
        
        real_players = [p for p in players if p['user_type'] == 'real']
        dummy_players = [p for p in players if p['user_type'] in ['dummy', 'web-app-dummy']]
        
        print(f"\nReal players ({len(real_players)}):")
        for p in real_players[:10]:  # Show first 10
            active = "✓" if p['is_active'] else "✗"
            follower = "F" if p['is_follower'] else ""
            print(f"  [{active}] {p['email']:<40} {p['name'] or 'No name':<20} {follower}")
        if len(real_players) > 10:
            print(f"  ... and {len(real_players) - 10} more")
        
        print(f"\nDummy players ({len(dummy_players)}):")
        for p in dummy_players[:5]:  # Show first 5
            active = "✓" if p['is_active'] else "✗"
            print(f"  [{active}] {p['email']:<40} {p['name'] or 'No name'}")
        if len(dummy_players) > 5:
            print(f"  ... and {len(dummy_players) - 5} more")
        
        # Check if team is in a division
        cursor.execute("""
            SELECT dt.division_id
            FROM division_teams dt
            WHERE dt.team_id = %s
        """, (team_id,))
        
        divisions = cursor.fetchall()
        if divisions:
            print(f"\n--- Division Membership ---")
            for div in divisions:
                print(f"Division ID: {div['division_id']}")
        
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    if len(sys.argv) > 1:
        team_id = int(sys.argv[1])
    else:
        team_id = 547618  # Default team
    
    count_team_players_apps_method(team_id)