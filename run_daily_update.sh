#!/bin/bash

# Daily Roster Cohorts Update Script
# Run this script each day to generate fresh data with all enhancements

echo "🔄 Starting daily roster cohorts update..."
echo "📅 $(date)"

cd "/Users/mihirkumar/Desktop/Owner Onboarding/Roster-Success"

# Activate virtual environment
source venv/bin/activate

# Generate fresh HTML with latest data
echo "📊 Generating fresh roster cohorts analysis..."
python3 roster_cohorts_analysis.py

# Apply all the enhancements that were working
echo "🔧 Applying enhancements..."

# 1. Fix weeks array to show March data instead of June
echo "  → Fixing weeks array for March data..."
python3 fix_weeks_array.py

# 2. Add Division ID and Max Focus columns
echo "  → Adding Division ID and Max Focus columns..."
python3 minimal_columns_only.py

# 3. Add sorting functionality
echo "  → Adding sorting functionality..."
python3 independent_sorting.py

# 4. Add average Max Focus display
echo "  → Adding average Max Focus display..."
python3 add_max_focus_average.py

# 5. Fix the average display to show calculated value
echo "  → Fixing average Max Focus display..."
python3 fix_avg_display_final.py

# 6. Fix average calculation to be division-based
echo "  → Fixing average calculation to be division-based..."
python3 fix_avg_by_divisions.py

# 7. Add logged-in users column
echo "  → Adding logged-in users column..."
python3 add_logged_users_column.py
python3 fix_logged_users_final.py

# 8. Fix panel width for better visibility
echo "  → Fixing panel width for better header visibility..."
python3 fix_panel_width.py

# 9. Align graph width with teams table
echo "  → Aligning graph width with teams table..."
python3 align_graph_width.py

# 10. Fix panel padding alignment
echo "  → Fixing panel padding for perfect alignment..."
python3 fix_panel_padding.py

# 11. Match panel widths for perfect alignment
echo "  → Matching Games Played Distribution width to teams table..."
python3 match_panel_widths.py

echo "✅ Daily update complete!"
echo "📁 Updated file: index.html"
echo "🌐 Open index.html in your browser to view the results"