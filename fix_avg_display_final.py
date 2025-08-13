#!/usr/bin/env python3
"""
Final fix for avgMaxFocus display - replace the hardcoded '--' with the calculated value
"""

def fix_avg_display_final():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Fixing avgMaxFocus display to use calculated value...")
    
    # Find and replace the hardcoded '--' with the avgMaxFocus variable
    old_html = '''                                'Avg Max Focus: <span class="font-medium" id="avgMaxFocus">--</span>' +'''
    new_html = '''                                'Avg Max Focus: <span class="font-medium" id="avgMaxFocus">' + avgMaxFocus.toFixed(1) + '</span>' +'''
    
    if old_html in content:
        content = content.replace(old_html, new_html)
        print("✓ Replaced hardcoded '--' with avgMaxFocus.toFixed(1)")
    else:
        print("⚠ Could not find avgMaxFocus hardcoded pattern")
        # Try to find any avgMaxFocus with '--' pattern
        import re
        pattern = r"(.*avgMaxFocus[^>]*>)--(<\/span>.*)"
        matches = re.findall(pattern, content)
        if matches:
            print(f"Found {len(matches)} potential patterns to fix")
            content = re.sub(pattern, r"\1' + avgMaxFocus.toFixed(1) + '\2", content)
            print("✓ Used regex to fix avgMaxFocus display")
        else:
            print("❌ Could not find any avgMaxFocus patterns")
            return False
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ avgMaxFocus display fixed!")
    print("• Now uses the calculated avgMaxFocus value instead of '--'")
    print("• Shows the actual average with one decimal place")
    return True

if __name__ == "__main__":
    success = fix_avg_display_final()
    if not success:
        print("❌ Failed to fix avgMaxFocus display")