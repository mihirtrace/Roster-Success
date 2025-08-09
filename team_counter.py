#!/usr/bin/env python3
"""
Centralized Team/Division Counting Module
Provides modular counting methods that can be easily updated and reused across all scripts
"""

import mysql.connector
from mysql.connector import Error as MySQLError
import os
from dotenv import load_dotenv
from typing import Dict, List, Tuple, Optional

# Load environment variables
load_dotenv()

class TeamCounter:
    """Centralized counter for teams and divisions"""
    
    def __init__(self, connection=None):
        """Initialize with optional connection (can reuse existing connections)"""
        self.connection = connection
        self.owns_connection = False
        
    def __enter__(self):
        """Context manager entry"""
        if not self.connection:
            self.connection = self._create_connection()
            self.owns_connection = True
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - only close if we created the connection"""
        if self.owns_connection and self.connection:
            self.connection.close()
            
    def _create_connection(self):
        """Create MySQL connection"""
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
            raise Exception(f"Error connecting to MySQL: {e}")
    
    def count_team_roster(self, team_id: int, method: str = 'roster') -> Dict:
        """
        Count players/families for a single team
        
        Args:
            team_id: The team ID to count
            method: 'roster' (counts individual players), 'family' (counts families)
            
        Returns:
            Dictionary with count details
        """
        if not self.connection:
            self.connection = self._create_connection()
            self.owns_connection = True
            
        cursor = self.connection.cursor(dictionary=True)
        
        try:
            if method == 'roster':
                return self._count_roster_method(cursor, team_id)
            elif method == 'family':
                return self._count_family_method(cursor, team_id)
            else:
                raise ValueError(f"Unknown counting method: {method}")
        finally:
            cursor.close()
    
    def count_division_rosters(self, division_ids: List[int], method: str = 'roster') -> Dict[int, int]:
        """
        Count players/families for multiple divisions
        
        Args:
            division_ids: List of division IDs to count
            method: 'roster' (counts individual players), 'family' (counts families)
            
        Returns:
            Dictionary mapping division_id to count
        """
        if not division_ids:
            return {}
            
        if not self.connection:
            self.connection = self._create_connection()
            self.owns_connection = True
            
        cursor = self.connection.cursor()
        
        try:
            if method == 'roster':
                return self._count_divisions_roster_method(cursor, division_ids)
            elif method == 'family':
                return self._count_divisions_family_method(cursor, division_ids)
            else:
                raise ValueError(f"Unknown counting method: {method}")
        finally:
            cursor.close()
    
    def _count_roster_method(self, cursor, team_id: int) -> Dict:
        """
        V3 roster counting method - counts actual players on roster
        Uses COUNT(DISTINCT person_id) to avoid double-counting
        """
        # Single query that counts distinct person_ids (avoiding duplicates)
        cursor.execute("""
            SELECT COUNT(DISTINCT person_id) as total_count
            FROM (
                -- Real players
                SELECT players.user_id as person_id
                FROM team_players tp
                INNER JOIN users players ON tp.user_id = players.user_id
                WHERE tp.team_id = %s
                AND tp.is_active = 1
                AND tp.is_follower = 0
                AND players.email NOT LIKE 'dummy%%@traceup.com'
                AND players.email NOT LIKE 'web-app%%@traceup.com'
                
                UNION ALL
                
                -- Dummy players (represented by their parents)
                SELECT parents.user_id as person_id
                FROM team_players tp
                INNER JOIN users players ON tp.user_id = players.user_id
                LEFT JOIN (
                    SELECT user_id, MIN(related_user_id) AS related_user_id
                    FROM user_relationships
                    GROUP BY user_id
                ) ur ON players.user_id = ur.user_id
                LEFT JOIN users parents ON ur.related_user_id = parents.user_id
                WHERE tp.team_id = %s
                AND tp.is_active = 1
                AND tp.is_follower = 0
                AND (players.email LIKE 'dummy%%@traceup.com' OR players.email LIKE 'web-app%%@traceup.com')
                AND parents.user_id IS NOT NULL
            ) all_roster
        """, (team_id, team_id))
        total = cursor.fetchone()['total_count']
        
        # Get breakdown for reporting
        cursor.execute("""
            SELECT COUNT(DISTINCT players.user_id) as count
            FROM team_players tp
            INNER JOIN users players ON tp.user_id = players.user_id
            WHERE tp.team_id = %s
            AND tp.is_active = 1
            AND tp.is_follower = 0
            AND players.email NOT LIKE 'dummy%%@traceup.com'
            AND players.email NOT LIKE 'web-app%%@traceup.com'
        """, (team_id,))
        real_players = cursor.fetchone()['count']
        
        cursor.execute("""
            SELECT COUNT(DISTINCT parents.user_id) as count
            FROM team_players tp
            INNER JOIN users players ON tp.user_id = players.user_id
            LEFT JOIN (
                SELECT user_id, MIN(related_user_id) AS related_user_id
                FROM user_relationships
                GROUP BY user_id
            ) ur ON players.user_id = ur.user_id
            LEFT JOIN users parents ON ur.related_user_id = parents.user_id
            WHERE tp.team_id = %s
            AND tp.is_active = 1
            AND tp.is_follower = 0
            AND (players.email LIKE 'dummy%%@traceup.com' OR players.email LIKE 'web-app%%@traceup.com')
            AND parents.user_id IS NOT NULL
        """, (team_id,))
        dummy_via_parents = cursor.fetchone()['count']
        
        return {
            'total': total,
            'real_players': real_players,
            'dummy_players': dummy_via_parents,
            'method': 'roster',
            'note': 'V3 method with duplicate detection'
        }
    
    def _count_family_method(self, cursor, team_id: int) -> Dict:
        """
        V3 family counting method - counts unique families
        Uses COUNT(DISTINCT person_id) to avoid double-counting when a real player is also a parent
        """
        # Single query that counts distinct person_ids as families (avoiding duplicates)
        cursor.execute("""
            SELECT COUNT(DISTINCT person_id) as total_families
            FROM (
                -- Non-dummy players as families
                SELECT u.user_id as person_id
                FROM team_players tp
                INNER JOIN users u ON tp.user_id = u.user_id
                WHERE tp.team_id = %s
                AND tp.is_active = 1
                AND tp.is_follower = 0
                AND u.email NOT LIKE 'dummy%%@traceup.com'
                AND u.email NOT LIKE 'web-app%%@traceup.com'
                
                UNION ALL
                
                -- Parents of dummy players as families
                SELECT parents.user_id as person_id
                FROM team_players tp
                INNER JOIN users players ON tp.user_id = players.user_id
                LEFT JOIN (
                    SELECT user_id, MIN(related_user_id) AS related_user_id
                    FROM user_relationships
                    GROUP BY user_id
                ) ur ON players.user_id = ur.user_id
                LEFT JOIN users parents ON ur.related_user_id = parents.user_id
                WHERE tp.team_id = %s
                AND tp.is_active = 1
                AND tp.is_follower = 0
                AND (players.email LIKE 'dummy%%@traceup.com' OR players.email LIKE 'web-app%%@traceup.com')
                AND parents.user_id IS NOT NULL
            ) all_families
        """, (team_id, team_id))
        total = cursor.fetchone()['total_families']
        
        # Get breakdown for reporting (these might overlap)
        cursor.execute("""
            SELECT COUNT(DISTINCT u.user_id) as count
            FROM team_players tp
            INNER JOIN users u ON tp.user_id = u.user_id
            WHERE tp.team_id = %s
            AND tp.is_active = 1
            AND tp.is_follower = 0
            AND u.email NOT LIKE 'dummy%%@traceup.com'
            AND u.email NOT LIKE 'web-app%%@traceup.com'
        """, (team_id,))
        non_dummy_families = cursor.fetchone()['count']
        
        cursor.execute("""
            SELECT COUNT(DISTINCT parents.user_id) as count
            FROM team_players tp
            INNER JOIN users players ON tp.user_id = players.user_id
            LEFT JOIN (
                SELECT user_id, MIN(related_user_id) AS related_user_id
                FROM user_relationships
                GROUP BY user_id
            ) ur ON players.user_id = ur.user_id
            LEFT JOIN users parents ON ur.related_user_id = parents.user_id
            WHERE tp.team_id = %s
            AND tp.is_active = 1
            AND tp.is_follower = 0
            AND (players.email LIKE 'dummy%%@traceup.com' OR players.email LIKE 'web-app%%@traceup.com')
            AND parents.user_id IS NOT NULL
        """, (team_id,))
        dummy_families = cursor.fetchone()['count']
        
        return {
            'total': total,
            'non_dummy_families': non_dummy_families,
            'dummy_families': dummy_families,
            'method': 'family',
            'note': 'V3 method - total may be less than sum due to overlap'
        }
    
    def _count_divisions_roster_method(self, cursor, division_ids: List[int]) -> Dict[int, int]:
        """
        Count roster players for multiple divisions using the new method
        """
        placeholders = ','.join(['%s'] * len(division_ids))
        
        query = f"""
        SELECT 
            division_id,
            COUNT(DISTINCT person_id) as num_roster_players
        FROM (
            -- Real players
            SELECT 
                dt.division_id,
                players.user_id as person_id
            FROM division_teams dt
            INNER JOIN team_players tp ON dt.team_id = tp.team_id
            INNER JOIN users players ON tp.user_id = players.user_id
            WHERE dt.division_id IN ({placeholders})
            AND tp.is_active = 1
            AND tp.is_follower = 0
            AND players.email NOT LIKE 'dummy%%@traceup.com'
            AND players.email NOT LIKE 'web-app%%@traceup.com'
            
            UNION ALL
            
            -- Dummy players (via parents)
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
            WHERE dt.division_id IN ({placeholders})
            AND tp.is_active = 1
            AND tp.is_follower = 0
            AND (players.email LIKE 'dummy%%@traceup.com' OR players.email LIKE 'web-app%%@traceup.com')
            AND parents.user_id IS NOT NULL
        ) roster_counts
        GROUP BY division_id
        """
        
        cursor.execute(query, division_ids + division_ids)
        results = cursor.fetchall()
        
        counts = {}
        for row in results:
            counts[row[0]] = int(row[1]) if row[1] is not None else 0
        
        return counts
    
    def _count_divisions_family_method(self, cursor, division_ids: List[int]) -> Dict[int, int]:
        """
        Count families for multiple divisions using the original method
        """
        placeholders = ','.join(['%s'] * len(division_ids))
        
        query = f"""
        SELECT 
            division_id,
            SUM(family_count) as num_families
        FROM (
            -- Non-dummy players as families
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
            
            -- Unique parents as families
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
        
        cursor.execute(query, division_ids + division_ids)
        results = cursor.fetchall()
        
        counts = {}
        for row in results:
            counts[row[0]] = int(row[1]) if row[1] is not None else 0
        
        return counts

def get_cohort_label(count: int, method: str = 'roster') -> str:
    """
    Convert count to cohort label
    
    Args:
        count: The count value
        method: 'roster' or 'family' to determine appropriate ranges
    """
    if method == 'roster':
        if count == 0:
            return '0 players'
        elif 1 <= count <= 5:
            return '1-5 players'
        elif 6 <= count <= 10:
            return '6-10 players'
        elif 11 <= count <= 15:
            return '11-15 players'
        elif 16 <= count <= 20:
            return '16-20 players'
        else:
            return '21+ players'
    else:  # family method
        if count == 0:
            return '0 families'
        elif 1 <= count <= 2:
            return '1-2 families'
        elif 3 <= count <= 4:
            return '3-4 families'
        elif 5 <= count <= 6:
            return '5-6 families'
        else:
            return '7+ families'


# Convenience functions for backwards compatibility and simple usage
def count_team(team_id: int, method: str = 'family') -> int:
    """Simple function to get just the count for a team"""
    with TeamCounter() as counter:
        result = counter.count_team_roster(team_id, method)
        return result['total']

def count_divisions(division_ids: List[int], method: str = 'family') -> Dict[int, int]:
    """Simple function to get counts for multiple divisions"""
    with TeamCounter() as counter:
        return counter.count_division_rosters(division_ids, method)