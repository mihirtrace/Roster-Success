#!/usr/bin/env python3
"""
Add average Max Focus value as a header next to the team count
"""

def add_max_focus_average():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Adding average Max Focus value to teams table header...")
    
    # Find where the teams table header is built and modify it
    # Look for the existing teams count header
    old_teams_header = r'(\s+teamsTableHTML = \s+\'<div class="border-t pt-6">\' \+\s+\'<h4 class="font-semibold mb-4">\' \+ teamsArray\.length \+ \' Teams</h4>\' \+)'
    
    new_teams_header = '''                teamsTableHTML = 
                    '<div class="border-t pt-6">' +
                        '<div class="flex items-center justify-between mb-4">' +
                            '<h4 class="font-semibold">' + teamsArray.length + ' Teams</h4>' +
                            '<div class="text-sm text-gray-600">' +
                                'Avg Max Focus: <span class="font-medium" id="avgMaxFocus">--</span>' +
                            '</div>' +
                        '</div>' +'''
    
    import re
    if re.search(old_teams_header, content):
        content = re.sub(old_teams_header, new_teams_header, content)
        print("✓ Updated teams table header structure")
    else:
        print("⚠ Could not find teams header pattern, trying alternative approach...")
        
        # Alternative approach - look for the simpler pattern
        simple_pattern = r'(\'<h4 class="font-semibold mb-4">\' \+ teamsArray\.length \+ \' Teams</h4>\')'
        simple_replacement = '''\'<div class="flex items-center justify-between mb-4">\' +
                                \'<h4 class="font-semibold">\' + teamsArray.length + \' Teams</h4>\' +
                                \'<div class="text-sm text-gray-600">\' +
                                    \'Avg Max Focus: <span class="font-medium" id="avgMaxFocus">--</span>\' +
                                \'</div>\' +
                            \'</div>\''''
        
        if re.search(simple_pattern, content):
            content = re.sub(simple_pattern, simple_replacement, content)
            print("✓ Updated teams table header with alternative pattern")
        else:
            print("⚠ Could not find teams header pattern")
            return False
    
    # Add JavaScript to calculate and display the average
    js_calculation = '''
                
                // Calculate average Max Focus value
                let totalMaxFocus = 0;
                let validEntries = 0;
                
                teamsArray.forEach(team => {
                    const maxFocus = team.max_total_playerfocus_quantity || 0;
                    if (maxFocus > 0) {
                        totalMaxFocus += maxFocus;
                        validEntries++;
                    }
                });
                
                const avgMaxFocus = validEntries > 0 ? Math.round(totalMaxFocus / validEntries * 10) / 10 : 0;'''
    
    # Find where teamsArray is sorted and add the calculation after it
    teams_array_line = 'const teamsArray = Array.from(teamsMap.values()).sort((a, b) => a.team_name.localeCompare(b.team_name));'
    if teams_array_line in content:
        content = content.replace(teams_array_line, teams_array_line + js_calculation)
        print("✓ Added average calculation logic")
    
    # Update the avgMaxFocus span after the table is built
    # Find where the teamsTableHTML is set to the modal content
    modal_update_pattern = r'(document\.getElementById\(\'teamsList\'\)\.innerHTML = teamsTableHTML;)'
    modal_update_replacement = '''document.getElementById('teamsList').innerHTML = teamsTableHTML;
                
                // Update average Max Focus display
                const avgMaxFocusElement = document.getElementById('avgMaxFocus');
                if (avgMaxFocusElement) {
                    avgMaxFocusElement.textContent = avgMaxFocus.toFixed(1);
                }'''
    
    if re.search(modal_update_pattern, content):
        content = re.sub(modal_update_pattern, modal_update_replacement, content)
        print("✓ Added average display update")
    else:
        print("⚠ Could not find modal update pattern")
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Average Max Focus value added to teams table header!")
    print("• Shows next to the team count")
    print("• Calculates average of all non-zero Max Focus values")
    print("• Updates automatically when table is populated")
    return True

if __name__ == "__main__":
    success = add_max_focus_average()
    if not success:
        print("❌ Failed to add average Max Focus value")