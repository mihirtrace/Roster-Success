#!/usr/bin/env python3
"""
Roster Cohorts Analysis
Generates interactive HTML visualization of roster cohorts over time
"""

import json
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
    
    # Generate timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"roster_cohorts_{timestamp}.html"
    
    with open(output_file, 'w') as f:
        f.write(html_content)
    
    return output_file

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
            print(f"\n🌐 Open the HTML file in your browser")
    else:
        print("❌ Failed to fetch data")

if __name__ == "__main__":
    main()