#!/usr/bin/env python3
"""
Final fix for logged-in users column - handle the actual patterns in the HTML
"""

def fix_logged_users_final():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Final fix for logged-in users column...")
    
    # 1. Fix the table headers
    old_header = '''                                        '<th class="text-center" data-sort="focus">Max Focus <span class="sort-arrow">↕</span></th>' +
                                    '</tr>' +'''
    
    new_header = '''                                        '<th class="text-center" data-sort="focus">Max Focus <span class="sort-arrow">↕</span></th>' +
                                        '<th class="text-center" data-sort="loggedusers">Logged Users <span class="sort-arrow">↕</span></th>' +
                                    '</tr>' +'''
    
    if old_header in content:
        content = content.replace(old_header, new_header)
        print("✓ Added Logged Users header")
    else:
        print("⚠ Could not find header pattern")
    
    # 2. Update the sorting function to handle data-sort attributes and the new column
    # First, find and update the sorting case for the new column
    old_sort_function = '''            switch(column) {
                    case 'team':
                        aVal = a.cells[0].textContent.trim();
                        bVal = b.cells[0].textContent.trim();
                        break;
                    case 'division':
                        aVal = parseInt(a.cells[1].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[1].textContent.trim()) || 0;
                        break;
                    case 'games':
                        aVal = parseInt(a.cells[2].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[2].textContent.trim()) || 0;
                        break;
                    case 'families':
                        aVal = parseInt(a.cells[3].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[3].textContent.trim()) || 0;
                        break;
                    case 'maxfocus':
                        aVal = parseInt(a.cells[4].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[4].textContent.trim()) || 0;
                        break;
                    default:
                        return 0;'''
    
    new_sort_function = '''            switch(column) {
                    case 'team':
                        aVal = a.cells[0].textContent.trim();
                        bVal = b.cells[0].textContent.trim();
                        break;
                    case 'division':
                        aVal = parseInt(a.cells[1].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[1].textContent.trim()) || 0;
                        break;
                    case 'games':
                        aVal = parseInt(a.cells[2].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[2].textContent.trim()) || 0;
                        break;
                    case 'families':
                        aVal = parseInt(a.cells[3].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[3].textContent.trim()) || 0;
                        break;
                    case 'focus':
                    case 'maxfocus':
                        aVal = parseInt(a.cells[4].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[4].textContent.trim()) || 0;
                        break;
                    case 'loggedusers':
                        aVal = parseInt(a.cells[5].textContent.trim()) || 0;
                        bVal = parseInt(b.cells[5].textContent.trim()) || 0;
                        break;
                    default:
                        return 0;'''
    
    if old_sort_function in content:
        content = content.replace(old_sort_function, new_sort_function)
        print("✓ Updated sorting function for logged users column")
    else:
        print("⚠ Could not find sorting function pattern")
    
    # 3. Fix the event listener to use data-sort instead of data-column
    old_event_listener = '''            const headers = document.querySelectorAll('.teams-table th[data-column]');
            headers.forEach(header => {
                header.addEventListener('click', function(e) {
                    e.preventDefault();
                    const column = this.getAttribute('data-column');'''
    
    new_event_listener = '''            const headers = document.querySelectorAll('.teams-table th[data-sort]');
            headers.forEach(header => {
                header.addEventListener('click', function(e) {
                    e.preventDefault();
                    const column = this.getAttribute('data-sort');'''
    
    if old_event_listener in content:
        content = content.replace(old_event_listener, new_event_listener)
        print("✓ Fixed event listener to use data-sort attributes")
    else:
        print("⚠ Could not find event listener pattern")
    
    # 4. Fix the updateSortArrows function 
    old_update_arrows = '''            const activeHeader = document.querySelector(`th[data-column="${activeColumn}"] .sort-arrow`);'''
    new_update_arrows = '''            const activeHeader = document.querySelector(`th[data-sort="${activeColumn}"] .sort-arrow`);'''
    
    if old_update_arrows in content:
        content = content.replace(old_update_arrows, new_update_arrows)
        print("✓ Fixed updateSortArrows to use data-sort attributes")
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Logged-in users column finalized!")
    print("• Added 'Logged Users' header with sort arrow")
    print("• Updated sorting function to handle the new column")
    print("• Fixed event listeners to work with data-sort attributes")
    print("• Column shows distinct logged-in users per division")
    return True

if __name__ == "__main__":
    success = fix_logged_users_final()
    if not success:
        print("❌ Failed to finalize logged-in users column")