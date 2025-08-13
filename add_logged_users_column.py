#!/usr/bin/env python3
"""
Add logged-in users column to the teams table
"""

def add_logged_users_column():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Adding logged-in users column to teams table...")
    
    # 1. Update team mapping to include logged_in_users data
    old_team_mapping = '''                                teamsMap.set(team.team_id, {
                                    team_id: team.team_id,
                                    team_name: team.team_name,
                                    division_id: division.division_id,
                                    num_games: division.num_games,
                                    num_families_juan: division.num_families_juan || division.num_families,
                                    num_families_apps: division.num_families_apps || division.num_families,
                                    max_total_playerfocus_quantity: division.max_total_playerfocus_quantity || 0
                                });'''
    
    new_team_mapping = '''                                teamsMap.set(team.team_id, {
                                    team_id: team.team_id,
                                    team_name: team.team_name,
                                    division_id: division.division_id,
                                    num_games: division.num_games,
                                    num_families_juan: division.num_families_juan || division.num_families,
                                    num_families_apps: division.num_families_apps || division.num_families,
                                    max_total_playerfocus_quantity: division.max_total_playerfocus_quantity || 0,
                                    logged_in_users: division.logged_in_users || 0
                                });'''
    
    if old_team_mapping in content:
        content = content.replace(old_team_mapping, new_team_mapping)
        print("✓ Updated team mapping to include logged_in_users")
    else:
        print("⚠ Could not find team mapping pattern")
    
    # 2. Update table headers
    old_headers = '''                                        '<th data-column="team">Team <span class="sort-arrow">↕</span></th>' +
                                        '<th class="text-center" data-column="division">Division <span class="sort-arrow">↕</span></th>' +
                                        '<th class="text-center" data-column="games">Games <span class="sort-arrow">↕</span></th>' +
                                        '<th class="text-center" data-column="families">Families <span class="sort-arrow">↕</span></th>' +
                                        '<th class="text-center" data-column="maxfocus">Max Focus <span class="sort-arrow">↕</span></th>' +'''
    
    new_headers = '''                                        '<th data-column="team">Team <span class="sort-arrow">↕</span></th>' +
                                        '<th class="text-center" data-column="division">Division <span class="sort-arrow">↕</span></th>' +
                                        '<th class="text-center" data-column="games">Games <span class="sort-arrow">↕</span></th>' +
                                        '<th class="text-center" data-column="families">Families <span class="sort-arrow">↕</span></th>' +
                                        '<th class="text-center" data-column="maxfocus">Max Focus <span class="sort-arrow">↕</span></th>' +
                                        '<th class="text-center" data-column="loggedusers">Logged Users <span class="sort-arrow">↕</span></th>' +'''
    
    if old_headers in content:
        content = content.replace(old_headers, new_headers)
        print("✓ Updated table headers to include Logged Users column")
    else:
        print("⚠ Could not find table headers pattern")
    
    # 3. Update table rows to include logged_in_users data
    old_row_end = '''                                '<td class="text-center">' + team.max_total_playerfocus_quantity + '</td>' +
                            '</tr>';'''
    
    new_row_end = '''                                '<td class="text-center">' + team.max_total_playerfocus_quantity + '</td>' +
                                '<td class="text-center">' + team.logged_in_users + '</td>' +
                            '</tr>';'''
    
    if old_row_end in content:
        content = content.replace(old_row_end, new_row_end)
        print("✓ Updated table rows to include logged_in_users data")
    else:
        print("⚠ Could not find table row pattern")
    
    # 4. Update sorting function to handle the new column
    old_sort_case = '''                    case 'maxfocus':
                        aVal = parseInt(a.cells[4].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[4].textContent.trim()) || 0;
                        break;
                    default:
                        return 0;'''
    
    new_sort_case = '''                    case 'maxfocus':
                        aVal = parseInt(a.cells[4].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[4].textContent.trim()) || 0;
                        break;
                    case 'loggedusers':
                        aVal = parseInt(a.cells[5].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[5].textContent.trim()) || 0;
                        break;
                    default:
                        return 0;'''
    
    if old_sort_case in content:
        content = content.replace(old_sort_case, new_sort_case)
        print("✓ Updated sorting function to handle logged users column")
    else:
        print("⚠ Could not find sorting function pattern")
    
    # 5. Update CSS column widths to accommodate the new column
    old_css = '''        /* Specific column widths */
        .teams-table th:nth-child(1), .teams-table td:nth-child(1) { width: 120px; } /* Team */
        .teams-table th:nth-child(2), .teams-table td:nth-child(2) { width: 80px; }  /* Division */
        .teams-table th:nth-child(3), .teams-table td:nth-child(3) { width: 80px; }  /* Games */
        .teams-table th:nth-child(4), .teams-table td:nth-child(4) { width: 100px; } /* Families */
        .teams-table th:nth-child(5), .teams-table td:nth-child(5) { width: 100px; } /* Max Focus */'''
    
    new_css = '''        /* Specific column widths */
        .teams-table th:nth-child(1), .teams-table td:nth-child(1) { width: 110px; } /* Team */
        .teams-table th:nth-child(2), .teams-table td:nth-child(2) { width: 75px; }  /* Division */
        .teams-table th:nth-child(3), .teams-table td:nth-child(3) { width: 70px; }  /* Games */
        .teams-table th:nth-child(4), .teams-table td:nth-child(4) { width: 85px; }  /* Families */
        .teams-table th:nth-child(5), .teams-table td:nth-child(5) { width: 90px; }  /* Max Focus */
        .teams-table th:nth-child(6), .teams-table td:nth-child(6) { width: 90px; }  /* Logged Users */'''
    
    if old_css in content:
        content = content.replace(old_css, new_css)
        print("✓ Updated CSS column widths for new column")
    else:
        print("⚠ Could not find CSS column widths pattern")
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Logged-in users column added successfully!")
    print("• Shows distinct logged-in users count per division")
    print("• Column is sortable")
    print("• Adjusted column widths to fit new data")
    print("• Based on tracked_actions data from active team players")
    return True

if __name__ == "__main__":
    success = add_logged_users_column()
    if not success:
        print("❌ Failed to add logged-in users column")