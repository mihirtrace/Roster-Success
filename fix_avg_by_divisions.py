#!/usr/bin/env python3
"""
Fix average Max Focus to calculate across divisions instead of teams
"""

def fix_avg_by_divisions():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Fixing average Max Focus to calculate across divisions...")
    
    # Find the current team-based calculation and replace it with division-based
    old_calculation = '''                let totalMaxFocus = 0;
                let validEntries = 0;
                
                teamsArray.forEach(team => {
                    const maxFocus = team.max_total_playerfocus_quantity || 0;
                    if (maxFocus > 0) {
                        totalMaxFocus += maxFocus;
                        validEntries++;
                    }
                });
                
                const avgMaxFocus = validEntries > 0 ? Math.round(totalMaxFocus / validEntries * 10) / 10 : 0;'''
    
    new_calculation = '''                // Calculate average Max Focus across divisions (not teams)
                // This ensures each division is counted only once, regardless of team count
                const divisionsMaxFocus = new Set();
                let totalMaxFocus = 0;
                let validDivisions = 0;
                
                divisions.forEach(division => {
                    const divisionId = division.division_id;
                    const maxFocus = division.max_total_playerfocus_quantity || 0;
                    
                    // Only count each division once (avoid duplicates from multiple teams)
                    if (!divisionsMaxFocus.has(divisionId)) {
                        divisionsMaxFocus.add(divisionId);
                        totalMaxFocus += maxFocus;
                        if (maxFocus > 0) {
                            validDivisions++;
                        }
                    }
                });
                
                const avgMaxFocus = validDivisions > 0 ? Math.round(totalMaxFocus / validDivisions * 10) / 10 : 0;
                console.log('Average Max Focus calculated across', validDivisions, 'divisions (with Max Focus > 0) out of', divisionsMaxFocus.size, 'total divisions');'''
    
    if old_calculation in content:
        content = content.replace(old_calculation, new_calculation)
        print("✓ Replaced team-based calculation with division-based calculation")
    else:
        print("⚠ Could not find the exact calculation pattern")
        # Try to find a simpler pattern
        simple_pattern = '''teamsArray.forEach(team => {
                    const maxFocus = team.max_total_playerfocus_quantity || 0;
                    if (maxFocus > 0) {
                        totalMaxFocus += maxFocus;
                        validEntries++;
                    }
                });
                
                const avgMaxFocus = validEntries > 0 ? Math.round(totalMaxFocus / validEntries * 10) / 10 : 0;'''
        
        simple_replacement = '''// Calculate average Max Focus across divisions (not teams)
                const divisionsMaxFocus = new Set();
                divisions.forEach(division => {
                    const divisionId = division.division_id;
                    const maxFocus = division.max_total_playerfocus_quantity || 0;
                    
                    if (!divisionsMaxFocus.has(divisionId)) {
                        divisionsMaxFocus.add(divisionId);
                        totalMaxFocus += maxFocus;
                        if (maxFocus > 0) {
                            validEntries++;
                        }
                    }
                });
                
                const avgMaxFocus = validEntries > 0 ? Math.round(totalMaxFocus / validEntries * 10) / 10 : 0;
                console.log('Average Max Focus:', avgMaxFocus, 'across', validEntries, 'divisions with Max Focus > 0');'''
        
        if simple_pattern in content:
            content = content.replace(simple_pattern, simple_replacement)
            print("✓ Applied division-based calculation using simple pattern")
        else:
            print("❌ Could not find calculation pattern to replace")
            return False
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Average Max Focus now calculated across divisions!")
    print("• Each division counted only once (not per team)")
    print("• Eliminates weighting bias from multi-team divisions")
    print("• More accurate representation of division-level Max Focus")
    print("• Still excludes divisions with Max Focus = 0")
    return True

if __name__ == "__main__":
    success = fix_avg_by_divisions()
    if not success:
        print("❌ Failed to fix division-based average calculation")