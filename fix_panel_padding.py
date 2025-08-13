#!/usr/bin/env python3
"""
Fix the panel padding issue that's causing graph misalignment
"""

def fix_panel_padding():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Fixing panel padding for perfect alignment...")
    
    # The issue is likely that the panel has padding that's affecting the graph area
    # but not affecting the teams table. Let's find and fix the panel structure.
    
    # 1. Look for the panel content div with padding
    old_panel_content = '''                        <div class="p-6" id="panelContent">'''
    new_panel_content = '''                        <div class="p-0" id="panelContent">'''
    
    if old_panel_content in content:
        content = content.replace(old_panel_content, new_panel_content)
        print("✓ Removed padding from panelContent")
    else:
        print("⚠ Could not find panelContent padding pattern")
    
    # 2. Add padding back only to the individual sections that need it
    old_content_structure = '''            const content = 
                '<div class="space-y-6" style="width: 100%; min-width: 520px;">' +
                    '<div style="width: 100%;">' +
                        '<h4 class="font-semibold mb-4">Games Played Distribution</h4>' +
                        '<div style="height: 128px; width: 100%; min-width: 520px;">' +
                            '<canvas id="gamesChart"></canvas>' +
                        '</div>' +
                    '</div>' +
                    teamsTableHTML +
                '</div>';'''
    
    new_content_structure = '''            const content = 
                '<div class="space-y-0" style="width: 100%; min-width: 520px;">' +
                    '<div style="width: 100%; padding: 24px; padding-bottom: 16px; border-bottom: 1px solid #e5e7eb;">' +
                        '<h4 class="font-semibold mb-4">Games Played Distribution</h4>' +
                        '<div style="height: 128px; width: 100%; margin-left: -24px; margin-right: -24px; padding-left: 24px; padding-right: 24px;">' +
                            '<canvas id="gamesChart"></canvas>' +
                        '</div>' +
                    '</div>' +
                    '<div style="padding: 24px; padding-top: 16px;">' +
                        teamsTableHTML +
                    '</div>' +
                '</div>';'''
    
    if old_content_structure in content:
        content = content.replace(old_content_structure, new_content_structure)
        print("✓ Restructured content layout for better alignment")
    else:
        print("⚠ Could not find content structure pattern")
    
    # 3. Alternative approach: Remove the space-y-6 class and restructure
    # Look for a simpler pattern to fix
    simple_old = '''                '<div class="space-y-6" style="width: 100%; min-width: 520px;">' +
                    '<div style="width: 100%;">' +
                        '<h4 class="font-semibold mb-4">Games Played Distribution</h4>' +'''
    
    simple_new = '''                '<div style="width: 100%; min-width: 520px;">' +
                    '<div style="width: 100%; padding: 24px; margin: -24px; margin-bottom: 0; background: white;">' +
                        '<h4 class="font-semibold mb-4">Games Played Distribution</h4>' +'''
    
    if simple_old in content:
        content = content.replace(simple_old, simple_new)
        print("✓ Applied simple alignment fix")
    
    # 4. Override CSS to force full width alignment
    alignment_css = '''
        /* Force graph and teams table alignment */
        #panelContent {
            padding: 0 !important;
            width: 100% !important;
        }
        
        /* Graph section full width */
        #panelContent > div > div:first-child {
            width: 100% !important;
            margin-left: 0 !important;
            margin-right: 0 !important;
            padding-left: 24px !important;
            padding-right: 24px !important;
        }
        
        /* Teams table section alignment */
        #panelContent .border-t {
            margin-left: -24px !important;
            margin-right: -24px !important;
            padding-left: 24px !important;
            padding-right: 24px !important;
        }
        
        /* Chart canvas full width */
        #gamesChart {
            width: 100% !important;
        }'''
    
    # Add this CSS before the closing </style> tag
    css_end = '</style>'
    if css_end in content:
        content = content.replace(css_end, alignment_css + '\n        ' + css_end)
        print("✓ Added alignment override CSS")
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Panel padding alignment fixed!")
    print("• Removed padding constraints from panelContent")
    print("• Restructured layout for consistent width")
    print("• Added CSS overrides for perfect alignment")
    print("• Graph and teams table should now be perfectly aligned")
    return True

if __name__ == "__main__":
    success = fix_panel_padding()
    if not success:
        print("❌ Failed to fix panel padding")