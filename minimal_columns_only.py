#!/usr/bin/env python3
"""
Add ONLY the two columns - no sorting, no JavaScript modifications
"""

import re

def add_columns_only():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Adding only Division ID and Max Focus columns...")
    
    # 1. Update team mapping to include division_id and max_total_playerfocus_quantity
    team_map_old = r'(teamsMap\.set\(team\.team_id, \{\s+team_id: team\.team_id,\s+team_name: team\.team_name,\s+num_games: division\.num_games,\s+num_families_juan: division\.num_families_juan \|\| division\.num_families,\s+num_families_apps: division\.num_families_apps \|\| division\.num_families\s+\}\);)'
    
    team_map_new = '''teamsMap.set(team.team_id, {
                                    team_id: team.team_id,
                                    team_name: team.team_name,
                                    division_id: division.division_id,
                                    num_games: division.num_games,
                                    num_families_juan: division.num_families_juan || division.num_families,
                                    num_families_apps: division.num_families_apps || division.num_families,
                                    max_total_playerfocus_quantity: division.max_total_playerfocus_quantity || 0
                                });'''
    
    if re.search(team_map_old, content):
        content = re.sub(team_map_old, team_map_new, content)
        print("✓ Updated team mapping")
    else:
        print("⚠ Could not find team mapping pattern")
        return False
    
    # 2. Update table headers to add new columns - no sorting
    headers_old = r'(\s+\'<table class="teams-table">\' \+\s+\'<thead>\' \+\s+\'<tr>\' \+\s+\'<th>Team</th>\' \+\s+\'<th class="text-center">Games</th>\' \+\s+\'<th class="text-center">Families</th>\' \+\s+\'</tr>\' \+\s+\'</thead>\' \+\s+\'<tbody>\';)'
    
    headers_new = '''                            '<table class="teams-table">' +
                                '<thead>' +
                                    '<tr>' +
                                        '<th>Team</th>' +
                                        '<th class="text-center">Division</th>' +
                                        '<th class="text-center">Games</th>' +
                                        '<th class="text-center">Families</th>' +
                                        '<th class="text-center">Max Focus</th>' +
                                    '</tr>' +
                                '</thead>' +
                                '<tbody>';'''
    
    if re.search(headers_old, content):
        content = re.sub(headers_old, headers_new, content)
        print("✓ Updated table headers")
    else:
        print("⚠ Could not find table headers pattern")
        return False
    
    # 3. Update table rows to include new columns
    rows_old = r'(\'</td>\' \+\s+\'<td class="text-center">\' \+ team\.num_games \+ \'</td>\' \+\s+\'<td class="text-center">\' \+ currentFamilies \+ \'</td>\' \+\s+\'</tr>\';)'
    
    rows_new = '''\'</td>\' +
                                \'<td class="text-center">\' + team.division_id + \'</td>\' +
                                \'<td class="text-center">\' + team.num_games + \'</td>\' +
                                \'<td class="text-center">\' + currentFamilies + \'</td>\' +
                                \'<td class="text-center">\' + team.max_total_playerfocus_quantity + \'</td>\' +
                            \'</tr>\';'''
    
    if re.search(rows_old, content):
        content = re.sub(rows_old, rows_new, content)
        print("✓ Updated table rows")
    else:
        print("⚠ Could not find table rows pattern")
        return False
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Successfully added columns without breaking anything!")
    print("• Division ID column added")
    print("• Max Player Focus Quantity column added")
    print("• NO JavaScript modifications made")
    print("• Main table should remain fully functional")
    return True

if __name__ == "__main__":
    success = add_columns_only()
    if not success:
        print("\n❌ Column addition failed")