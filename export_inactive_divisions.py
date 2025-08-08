#!/usr/bin/env python3
"""
Export inactive divisions with owner information to CSV
"""

import psycopg2
import mysql.connector
from mysql.connector import Error as MySQLError
import os
import sys
import csv
from datetime import datetime
from dotenv import load_dotenv
from collections import defaultdict

# Load environment variables
load_dotenv()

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

def fetch_inactive_divisions_with_owners():
    """Fetch all inactive divisions with owner information"""
    
    print("Connecting to databases...")
    mysql_conn = get_mysql_connection()
    
    try:
        cursor = mysql_conn.cursor(dictionary=True)
        
        # Query to get inactive divisions with owner information
        # Using division_members table to find users with is_owner = 1
        query = """
        SELECT 
            d.division_id,
            d.content_access,
            d.creation_time as division_created,
            dm.user_id as owner_id,
            COALESCE(CONCAT(u.first_name, ' ', u.last_name), u.name, 'Unknown') as owner_name,
            u.email as owner_email,
            dt.team_id,
            t.name as team_name
        FROM divisions d
        LEFT JOIN division_teams dt ON d.division_id = dt.division_id
        LEFT JOIN teams t ON dt.team_id = t.team_id
        LEFT JOIN (
            SELECT division_id, MIN(user_id) as user_id
            FROM division_members
            WHERE is_owner = 1
            GROUP BY division_id
        ) dm ON d.division_id = dm.division_id
        LEFT JOIN users u ON dm.user_id = u.user_id
        WHERE d.content_access IN ('auto_denied', 'manual_denied')
        AND d.creation_time >= '2024-06-01'
        ORDER BY d.division_id, dt.team_id
        """
        
        print("Fetching inactive divisions...")
        cursor.execute(query)
        results = cursor.fetchall()
        cursor.close()
        
        # Group by division to handle multiple teams per division
        divisions_dict = defaultdict(lambda: {
            'division_id': None,
            'division_name': None,
            'content_access': None,
            'owner_names': set(),
            'owner_emails': set(),
            'teams': [],
            'division_created': None
        })
        
        for row in results:
            div_id = row['division_id']
            div = divisions_dict[div_id]
            
            # Set division info
            div['division_id'] = row['division_id']
            div['division_name'] = f"Division {row['division_id']}"  # No name column in divisions table
            div['content_access'] = row['content_access']
            div['division_created'] = row['division_created']
            
            # Add owner info if available
            if row['owner_name'] and row['owner_name'] != 'Unknown':
                div['owner_names'].add(row['owner_name'])
            if row['owner_email']:
                div['owner_emails'].add(row['owner_email'])
            
            # Add team info
            if row['team_id'] and row['team_name']:
                team_info = f"{row['team_name']} (ID: {row['team_id']})"
                if team_info not in div['teams']:
                    div['teams'].append(team_info)
        
        return list(divisions_dict.values())
        
    finally:
        mysql_conn.close()

def export_to_csv(divisions):
    """Export divisions to CSV file"""
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"inactive_divisions_{timestamp}.csv"
    
    print(f"\nExporting to {filename}...")
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['division_id', 'division_name', 'owner_name', 'owner_email', 
                     'content_access', 'teams', 'division_created']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        writer.writeheader()
        
        for div in divisions:
            writer.writerow({
                'division_id': div['division_id'],
                'division_name': div['division_name'],
                'owner_name': ', '.join(div['owner_names']) if div['owner_names'] else 'No owner found',
                'owner_email': ', '.join(div['owner_emails']) if div['owner_emails'] else 'No email found',
                'content_access': div['content_access'],
                'teams': '; '.join(div['teams']) if div['teams'] else 'No teams',
                'division_created': div['division_created']
            })
    
    return filename

def main():
    """Main execution function"""
    print("📊 Inactive Divisions Export")
    print("=" * 50)
    
    # Fetch inactive divisions
    divisions = fetch_inactive_divisions_with_owners()
    
    if divisions:
        print(f"\nFound {len(divisions)} inactive divisions")
        
        # Count by content_access type
        auto_denied = sum(1 for d in divisions if d['content_access'] == 'auto_denied')
        manual_denied = sum(1 for d in divisions if d['content_access'] == 'manual_denied')
        
        print(f"  - auto_denied: {auto_denied}")
        print(f"  - manual_denied: {manual_denied}")
        
        # Export to CSV
        filename = export_to_csv(divisions)
        
        print(f"\n✅ Successfully exported to: {filename}")
        print(f"\nSummary:")
        print(f"  - Total inactive divisions: {len(divisions)}")
        print(f"  - Divisions with owners: {sum(1 for d in divisions if d['owner_emails'])}")
        print(f"  - Divisions without owners: {sum(1 for d in divisions if not d['owner_emails'])}")
        
    else:
        print("❌ No inactive divisions found")

if __name__ == "__main__":
    main()