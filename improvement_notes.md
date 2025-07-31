# Improvement Notes for Data Fetcher Redesign

## Current Issues and Proposed Solutions

### 1. Query Organization

**Current Issues:**
- Multiple separate queries for tracked actions (6 different queries)
- No query reuse or parameterization
- Hard-coded date filters throughout

**Proposed Improvements:**
```python
class QueryBuilder:
    """Centralized query management with reusable components"""
    
    BASE_DATE_FILTER = "2025-06-01"
    
    @staticmethod
    def tracked_actions_base(action_category, action_name=None):
        """Build base tracked actions query with parameters"""
        base = """
        SELECT DISTINCT dtm.division_id
        FROM division_teams dtm
        INNER JOIN team_players tp ON dtm.team_id = tp.team_id
        INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
        WHERE dtm.division_id IN ({placeholders})
        AND ta.action_category = %s
        AND ta.creation_time >= %s
        """
        if action_name:
            base += " AND ta.action_name = %s"
        return base
```

### 2. Database Connection Management

**Current Issues:**
- Connections created/closed for each fetch operation
- No connection pooling
- No retry logic

**Proposed Improvements:**
```python
class DatabaseManager:
    """Manage database connections with pooling and retry logic"""
    
    def __init__(self):
        self.mysql_pool = mysql.connector.pooling.MySQLConnectionPool(
            pool_name="mysql_pool",
            pool_size=5,
            **self.get_mysql_config()
        )
        self.redshift_conn = None
        
    def get_mysql_connection(self):
        """Get connection from pool with retry logic"""
        for attempt in range(3):
            try:
                return self.mysql_pool.get_connection()
            except Exception as e:
                if attempt == 2:
                    raise
                time.sleep(1)
```

### 3. Data Fetching Architecture

**Current Issues:**
- Single monolithic fetch function
- No caching mechanism
- All data fetched even if not needed

**Proposed Improvements:**
```python
class DataFetcher:
    """Modular data fetching with caching"""
    
    def __init__(self, db_manager, cache_ttl=300):
        self.db = db_manager
        self.cache = {}
        self.cache_ttl = cache_ttl
        
    @cached_method
    def fetch_divisions(self, date_filter=None):
        """Fetch divisions with optional filtering"""
        pass
        
    @cached_method
    def fetch_teams_for_divisions(self, division_ids):
        """Fetch teams only for requested divisions"""
        pass
        
    def fetch_data_lazy(self, options):
        """Fetch only requested data components"""
        data = {}
        if options.get('divisions'):
            data['divisions'] = self.fetch_divisions()
        if options.get('teams'):
            data['teams'] = self.fetch_teams_for_divisions(...)
        return data
```

### 4. Query Performance

**Current Issues:**
- No query optimization
- Fetching all columns even if not needed
- Multiple round trips for related data

**Proposed Improvements:**
```python
# Combine multiple tracked actions into single query
COMBINED_TRACKED_ACTIONS_QUERY = """
SELECT 
    dtm.division_id,
    MAX(CASE WHEN ta.action_category = 'Owner Onboarding Flow' THEN 1 ELSE 0 END) as has_owner_onboarding,
    MAX(CASE WHEN ta.action_category = 'Owner Onboarding Flow' 
             AND ta.action_name = 'Step Visited: Download App' THEN 1 ELSE 0 END) as finished_onboarding,
    MAX(CASE WHEN ta.action_category = 'Owner Onboarding Flow' 
             AND ta.action_name LIKE '%Players Added%' THEN 1 ELSE 0 END) as added_players_onboarding,
    MAX(CASE WHEN ta.action_category = 'Team Page' 
             AND ta.action_name LIKE '%Players Added%' THEN 1 ELSE 0 END) as added_players_team_page
FROM division_teams dtm
INNER JOIN team_players tp ON dtm.team_id = tp.team_id
INNER JOIN tracked_actions ta ON tp.user_id = ta.acting_user_id
WHERE dtm.division_id IN ({placeholders})
AND ta.creation_time >= %s
GROUP BY dtm.division_id
"""
```

### 5. Error Handling and Logging

**Current Issues:**
- Basic error handling with sys.exit()
- No detailed logging
- No partial failure handling

**Proposed Improvements:**
```python
import logging
from contextlib import contextmanager

class DataFetchError(Exception):
    """Custom exception for data fetch operations"""
    pass

@contextmanager
def query_timer(query_name):
    """Context manager for timing queries"""
    start = time.time()
    try:
        yield
    finally:
        duration = time.time() - start
        logging.info(f"Query '{query_name}' took {duration:.2f}s")
```

### 6. Configuration Management

**Current Issues:**
- Hard-coded values throughout code
- No configuration validation
- Environment variables scattered

**Proposed Improvements:**
```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class FetcherConfig:
    """Centralized configuration"""
    base_date_filter: str = "2025-06-01"
    week_start_filter: str = "2025-06-09"
    dummy_email_patterns: list = None
    family_cohort_ranges: dict = None
    
    def __post_init__(self):
        if self.dummy_email_patterns is None:
            self.dummy_email_patterns = [
                'dummy%@traceup.com',
                'web-app%@traceup.com'
            ]
        if self.family_cohort_ranges is None:
            self.family_cohort_ranges = {
                '0 families': (0, 0),
                '1-2 families': (1, 2),
                '3-4 families': (3, 4),
                '5-6 families': (5, 6),
                '7+ families': (7, float('inf'))
            }
```

### 7. Testing Support

**Current Issues:**
- No built-in testing support
- Hard to mock database connections
- No data validation

**Proposed Improvements:**
```python
class DataValidator:
    """Validate fetched data integrity"""
    
    @staticmethod
    def validate_division(division):
        """Validate division data structure"""
        required_fields = ['division_id', 'first_game_week', 'num_families_juan']
        for field in required_fields:
            if field not in division:
                raise ValueError(f"Missing required field: {field}")
        
        if division['num_families_juan'] < 0:
            raise ValueError("Negative family count")
            
    @staticmethod
    def validate_consistency(divisions):
        """Cross-validate data consistency"""
        # Check that Apps counts are reasonable vs Juan counts
        for div in divisions:
            if abs(div['num_families_juan'] - div['num_families_apps']) > 10:
                logging.warning(f"Large discrepancy in division {div['division_id']}")
```

### 8. API Design

**Current Issues:**
- Single function returns everything
- No flexibility in data selection
- Hard to extend

**Proposed Improvements:**
```python
class RosterDataAPI:
    """Clean API for roster data access"""
    
    def get_divisions(self, filters=None, include_teams=False, include_actions=False):
        """Get divisions with optional related data"""
        pass
        
    def get_division_details(self, division_id):
        """Get detailed information for single division"""
        pass
        
    def get_cohort_summary(self, date_range=None, counting_method='juan'):
        """Get summary statistics by cohort"""
        pass
        
    def compare_counting_methods(self, division_ids=None):
        """Compare Juan vs Apps counting for analysis"""
        pass
```

### 9. Documentation

**Current Issues:**
- Limited inline documentation
- No API documentation
- No usage examples

**Proposed Improvements:**
- Add comprehensive docstrings
- Create API documentation
- Add usage examples
- Document data models
- Explain business logic

### 10. Monitoring and Observability

**Proposed Additions:**
```python
class MetricsCollector:
    """Collect metrics for monitoring"""
    
    def __init__(self):
        self.metrics = {
            'query_times': {},
            'error_counts': {},
            'cache_hits': 0,
            'cache_misses': 0
        }
        
    def record_query_time(self, query_name, duration):
        """Record query execution time"""
        if query_name not in self.metrics['query_times']:
            self.metrics['query_times'][query_name] = []
        self.metrics['query_times'][query_name].append(duration)
        
    def get_summary(self):
        """Get metrics summary"""
        return {
            'avg_query_times': {
                name: sum(times)/len(times) 
                for name, times in self.metrics['query_times'].items()
            },
            'cache_hit_rate': self.metrics['cache_hits'] / 
                             (self.metrics['cache_hits'] + self.metrics['cache_misses'])
        }
```

## Implementation Priority

1. **High Priority:**
   - Query consolidation (reduce 6 queries to 1-2)
   - Error handling improvements
   - Configuration management

2. **Medium Priority:**
   - Connection pooling
   - Basic caching
   - API redesign

3. **Low Priority:**
   - Full metrics/monitoring
   - Advanced caching strategies
   - Performance optimizations

## Migration Strategy

1. Create new modules alongside existing code
2. Implement compatibility layer
3. Gradually migrate functionality
4. Maintain backward compatibility
5. Deprecate old functions after transition