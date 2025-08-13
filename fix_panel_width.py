#!/usr/bin/env python3
"""
Fix the panel width to make headers fully visible
"""

def fix_panel_width():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Fixing panel width...")
    
    # Update the right panel width
    old_panel = '''                <div class="flex-shrink-0" style="width: 350px;">'''
    new_panel = '''                <div class="flex-shrink-0" style="width: 550px;">'''
    
    if old_panel in content:
        content = content.replace(old_panel, new_panel)
        print("✓ Increased panel width from 350px to 550px")
    else:
        print("⚠ Could not find panel width pattern")
        return False
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Panel width fixed!")
    print("• Teams table panel is now 550px wide")
    print("• Headers should be fully visible and sortable")
    return True

if __name__ == "__main__":
    success = fix_panel_width()
    if not success:
        print("❌ Failed to fix panel width")