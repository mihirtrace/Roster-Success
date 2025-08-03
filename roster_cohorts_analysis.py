#!/usr/bin/env python3
"""
Roster Cohorts Analysis
Generates interactive HTML visualization of roster cohorts over time
"""

import json
import os
import shutil
from datetime import datetime, timedelta
from data_fetcher import fetch_complete_data_with_filters

def generate_html_fixed(all_divisions):
    """Generate HTML using the working template"""
    
    if not all_divisions:
        print("No data to visualize")
        return None
    
    # Add month information to each division
    for division in all_divisions:
        if division['week'] != 'Not Started':
            week_parts = division['week'].split('/')
            month = int(week_parts[0])
            year = 2025
            month_names = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            division['month'] = f"{month_names[month]} {year}"
        else:
            division['month'] = 'Not Started'
    
    # Generate weeks exactly like the working version
    weeks = ["06/09", "06/16", "06/23", "06/30", "07/07", "07/14", "07/21", "07/28", "08/04"]
    if any(d['week'] == 'Not Started' for d in all_divisions):
        weeks.append('Not Started')
    
    months = ['Jun 2025', 'Jul 2025']
    if any(d['month'] == 'Not Started' for d in all_divisions):
        months.append('Not Started')
    
    family_cohorts = ['1-2 families', '3-4 families', '5-6 families', '7+ families']
    
    # Read the working HTML as template
    with open('template.html', 'r') as f:
        template = f.read()
    
    # Find where the data starts
    data_start = template.find('const allDivisions = ')
    data_end = template.find('];', data_start) + 2
    
    # Replace just the data part
    new_data = f'const allDivisions = {json.dumps(all_divisions)};'
    
    # Also update weeks, months, and family cohorts
    weeks_start = template.find('const weeks = ')
    weeks_end = template.find('];', weeks_start) + 2
    new_weeks = f'const weeks = {json.dumps(weeks)};'
    
    months_start = template.find('const months = ')
    months_end = template.find('];', months_start) + 2
    new_months = f'const months = {json.dumps(months)};'
    
    # Build the new HTML
    html_content = (
        template[:data_start] + 
        new_data + 
        template[data_end:weeks_start] +
        new_weeks +
        template[weeks_end:months_start] +
        new_months +
        template[months_end:]
    )
    
    # Replace the generation date placeholder with current date/time
    current_datetime = datetime.now()
    formatted_date = current_datetime.strftime("%B %d, %Y at %I:%M %p")
    html_content = html_content.replace('{GENERATION_DATE}', formatted_date)
    
    # Clean up old timestamped HTML files
    import glob
    old_files = glob.glob('roster_cohorts_*.html')
    if old_files:
        print(f"\nCleaning up {len(old_files)} old HTML files...")
        for old_file in old_files:
            try:
                os.remove(old_file)
                print(f"  Deleted: {old_file}")
            except Exception as e:
                print(f"  Error deleting {old_file}: {e}")
    
    # Archive existing index.html if it exists
    if os.path.exists('index.html'):
        # Create archive folder if it doesn't exist
        archive_folder = 'archive'
        if not os.path.exists(archive_folder):
            os.makedirs(archive_folder)
            print(f"Created archive folder: {archive_folder}")
        
        # Get creation time of current index.html
        try:
            # Try to get creation time (birth time)
            stat = os.stat('index.html')
            if hasattr(stat, 'st_birthtime'):
                creation_time = datetime.fromtimestamp(stat.st_birthtime)
            else:
                # Fall back to modification time if creation time not available
                creation_time = datetime.fromtimestamp(stat.st_mtime)
        except:
            # If all else fails, use current time
            creation_time = datetime.now()
        
        # Format filename with creation timestamp
        archive_filename = creation_time.strftime("roster_cohorts_%Y%m%d_%H%M%S.html")
        archive_path = os.path.join(archive_folder, archive_filename)
        
        # Move current index.html to archive
        shutil.move('index.html', archive_path)
        print(f"Archived existing index.html to: {archive_path}")
    
    # Write new content to index.html
    with open('index.html', 'w') as f:
        f.write(html_content)
    
    return 'index.html'

def main():
    """Main execution function"""
    print("📊 Roster Cohorts Analysis")
    print("=" * 50)
    
    # Fetch data
    all_divisions = fetch_complete_data_with_filters()
    
    if all_divisions:
        output_file = generate_html_fixed(all_divisions)
        
        if output_file:
            print(f"\n✅ HTML saved to: {output_file}")
            
            # Print summary
            total_divisions = len(all_divisions)
            print(f"\n📈 Summary:")
            print(f"• Total divisions loaded: {total_divisions}")
            print(f"\n🌐 Open index.html in your browser to view the latest results")
            print(f"📁 Previous versions are saved in the archive folder")
    else:
        print("❌ Failed to fetch data")

if __name__ == "__main__":
    main()