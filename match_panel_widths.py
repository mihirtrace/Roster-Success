#!/usr/bin/env python3
"""
Make the Games Played Distribution panel width match the teams table width
"""

def match_panel_widths():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Matching Games Played Distribution panel width to teams table...")
    
    # The issue is clear: the teams table is wider than the graph panel above it
    # We need to make the entire card structure wider, not just the content
    
    # 1. Find and update the main card/panel structure
    # The panel itself needs to be wider to accommodate the 6-column table
    old_card_class = '''                    <div class="card" id="rightPanel">'''
    new_card_class = '''                    <div class="card" id="rightPanel" style="min-width: 600px;">'''
    
    if old_card_class in content:
        content = content.replace(old_card_class, new_card_class)
        print("✓ Added min-width to card container")
    else:
        print("⚠ Could not find card container")
    
    # 2. Update the overall panel width to be even wider
    old_panel_width = '''                <div class="flex-shrink-0" style="width: 550px;">'''
    new_panel_width = '''                <div class="flex-shrink-0" style="width: 600px;">'''
    
    if old_panel_width in content:
        content = content.replace(old_panel_width, new_panel_width)
        print("✓ Increased panel width from 550px to 600px")
    else:
        print("⚠ Could not find panel width")
    
    # 3. Update the teams table layout to prevent overflow
    old_teams_table_css = '''        .teams-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 1rem;
            table-layout: fixed; /* Force fixed layout for better control */
            min-width: 520px; /* Ensure minimum width for all columns */
        }'''
    
    new_teams_table_css = '''        .teams-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 1rem;
            table-layout: fixed; /* Force fixed layout for better control */
            min-width: 570px; /* Ensure minimum width for all columns */
            max-width: 100%; /* Prevent overflow */
        }'''
    
    if old_teams_table_css in content:
        content = content.replace(old_teams_table_css, new_teams_table_css)
        print("✓ Updated teams table CSS constraints")
    
    # 4. Update the graph container to match the new width
    old_graph_container = '''                        '<div style="height: 128px; width: 100%; min-width: 520px;">' +'''
    new_graph_container = '''                        '<div style="height: 128px; width: 100%; min-width: 570px;">' +'''
    
    if old_graph_container in content:
        content = content.replace(old_graph_container, new_graph_container)
        print("✓ Updated graph container width")
    
    # 5. Update content div min-width
    old_content_min = '''                '<div style="width: 100%; min-width: 520px;">' +'''
    new_content_min = '''                '<div style="width: 100%; min-width: 570px;">' +'''
    
    if old_content_min in content:
        content = content.replace(old_content_min, new_content_min)
        print("✓ Updated content div min-width")
    
    # 6. Add CSS to ensure the graph section matches table width
    width_matching_css = '''
        /* Ensure Games Played Distribution panel matches teams table width */
        #rightPanel {
            min-width: 600px !important;
            width: 600px !important;
        }
        
        /* Make sure all panel content uses the full available width */
        #panelContent > div {
            width: 100% !important;
            min-width: 570px !important;
        }
        
        /* Graph section should match teams table */
        #panelContent canvas {
            width: 100% !important;
            min-width: 570px !important;
        }
        
        /* Teams table container should not exceed panel width */
        .teams-table {
            max-width: 570px !important;
            width: 100% !important;
        }'''
    
    # Add this CSS before the closing </style> tag
    css_end = '</style>'
    if css_end in content:
        content = content.replace(css_end, width_matching_css + '\n        ' + css_end)
        print("✓ Added width-matching CSS")
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Panel widths matched successfully!")
    print("• Increased overall panel width from 550px to 600px")
    print("• Updated all content containers to 570px min-width")
    print("• Added CSS constraints to prevent overflow")
    print("• Games Played Distribution should now match teams table width")
    return True

if __name__ == "__main__":
    success = match_panel_widths()
    if not success:
        print("❌ Failed to match panel widths")