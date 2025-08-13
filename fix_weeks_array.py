#!/usr/bin/env python3
"""
Fix the hardcoded weeks array to dynamically generate from actual data
"""

def fix_weeks_array():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Fixing hardcoded weeks array to use actual data...")
    
    # Find and replace the hardcoded weeks array
    old_weeks_line = '        const weeks = ["06/09", "06/16", "06/23", "06/30", "07/07", "07/14", "07/21", "07/28", "08/04", "Not Started"];'
    
    new_weeks_code = '''        // Dynamically generate weeks array from actual data
        const weekSet = new Set();
        allDivisions.forEach(division => {
            if (division.week && division.week !== 'Not Started') {
                weekSet.add(division.week);
            }
        });
        
        // Sort weeks chronologically and add "Not Started" at the end
        const weeks = Array.from(weekSet).sort((a, b) => {
            // Convert MM/DD format to comparable dates
            const [monthA, dayA] = a.split('/').map(Number);
            const [monthB, dayB] = b.split('/').map(Number);
            const dateA = new Date(2025, monthA - 1, dayA);
            const dateB = new Date(2025, monthB - 1, dayB);
            return dateA - dateB;
        });
        weeks.push("Not Started");
        
        console.log('Dynamic weeks array:', weeks);'''
    
    if old_weeks_line in content:
        content = content.replace(old_weeks_line, new_weeks_code)
        print("✓ Replaced hardcoded weeks array with dynamic generation")
    else:
        print("⚠ Could not find hardcoded weeks array")
        return False
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Weeks array now dynamically generated from actual data!")
    print("• Matrix will show all weeks present in the dataset")
    print("• Weeks are sorted chronologically")
    print("• March weeks will now appear in the table")
    return True

if __name__ == "__main__":
    success = fix_weeks_array()
    if not success:
        print("❌ Failed to fix weeks array")