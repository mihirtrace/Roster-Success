#!/usr/bin/env python3
"""
Add sorting using a completely independent approach:
1. Don't modify existing JavaScript at all
2. Add sorting as a separate script section
3. Use event listeners instead of onclick attributes
4. Make it completely self-contained
"""

def add_independent_sorting():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Adding independent sorting system...")
    
    # 1. Add CSS for sortable headers - insert before closing </style>
    css_addition = '''
        
        /* Independent sorting styles */
        .teams-table th {
            position: relative;
            cursor: pointer;
            user-select: none;
            transition: background-color 0.2s ease;
            padding: 0.75rem 1rem;
        }
        
        .teams-table th:hover {
            background-color: hsl(var(--secondary));
        }
        
        .teams-table td {
            padding: 0.75rem 1rem;
        }
        
        .sort-arrow {
            position: absolute;
            right: 8px;
            top: 50%;
            transform: translateY(-50%);
            font-size: 12px;
            opacity: 0.5;
            pointer-events: none;
        }
        
        .sort-arrow.active {
            opacity: 1;
        }
        
        /* Better column widths */
        .teams-table {
            table-layout: fixed;
            width: 100%;
        }
        
        .teams-table th:nth-child(1) { width: 35%; } /* Team */
        .teams-table th:nth-child(2) { width: 16%; } /* Division */
        .teams-table th:nth-child(3) { width: 13%; } /* Games */
        .teams-table th:nth-child(4) { width: 18%; } /* Families */
        .teams-table th:nth-child(5) { width: 18%; } /* Max Focus */'''
    
    # Insert before closing </style> tag
    if '</style>' in content:
        content = content.replace('</style>', css_addition + '\n    </style>')
        print("✓ Added CSS styling")
    
    # 2. Add sort arrows to headers without onclick attributes
    content = content.replace(
        '<th>Team</th>',
        '<th data-sort="team">Team <span class="sort-arrow">↕</span></th>'
    )
    content = content.replace(
        '<th class="text-center">Division</th>',
        '<th class="text-center" data-sort="division">Division <span class="sort-arrow">↕</span></th>'
    )
    content = content.replace(
        '<th class="text-center">Games</th>',
        '<th class="text-center" data-sort="games">Games <span class="sort-arrow">↕</span></th>'
    )
    content = content.replace(
        '<th class="text-center">Families</th>',
        '<th class="text-center" data-sort="families">Families <span class="sort-arrow">↕</span></th>'
    )
    content = content.replace(
        '<th class="text-center">Max Focus</th>',
        '<th class="text-center" data-sort="focus">Max Focus <span class="sort-arrow">↕</span></th>'
    )
    print("✓ Added sort arrows to headers")
    
    # 3. Add IDs for targeting
    content = content.replace(
        '<table class="teams-table">',
        '<table class="teams-table" id="sortableTeamsTable">'
    )
    content = content.replace(
        '<tbody>',
        '<tbody id="sortableTeamsBody">'
    )
    print("✓ Added table IDs")
    
    # 4. Add completely separate JavaScript section at the very end before </body>
    sorting_script = '''

<!-- Independent Teams Table Sorting Script -->
<script>
(function() {
    'use strict';
    
    // Sorting state
    let sortState = {
        column: null,
        direction: 'asc',
        originalData: []
    };
    
    // Initialize sorting when teams table is populated
    function initializeTeamsSorting() {
        const table = document.getElementById('sortableTeamsTable');
        if (!table) return;
        
        // Store original data
        const tbody = table.querySelector('tbody');
        if (tbody && tbody.children.length > 0) {
            sortState.originalData = Array.from(tbody.children);
        }
        
        // Add event listeners to headers
        const headers = table.querySelectorAll('th[data-sort]');
        headers.forEach(header => {
            header.addEventListener('click', function() {
                const column = this.getAttribute('data-sort');
                handleSort(column);
            });
        });
    }
    
    function handleSort(column) {
        const table = document.getElementById('sortableTeamsTable');
        const tbody = document.getElementById('sortableTeamsBody');
        if (!table || !tbody) return;
        
        // Update sort state
        if (sortState.column === column) {
            sortState.direction = sortState.direction === 'asc' ? 'desc' : 'asc';
        } else {
            sortState.column = column;
            sortState.direction = 'asc';
        }
        
        // Update visual indicators
        updateSortIndicators(table, column, sortState.direction);
        
        // Sort the rows
        const rows = Array.from(tbody.children);
        rows.sort((a, b) => compareBySortColumn(a, b, column, sortState.direction));
        
        // Rebuild table
        tbody.innerHTML = '';
        rows.forEach(row => tbody.appendChild(row));
    }
    
    function updateSortIndicators(table, activeColumn, direction) {
        const headers = table.querySelectorAll('th[data-sort]');
        headers.forEach(header => {
            const arrow = header.querySelector('.sort-arrow');
            if (!arrow) return;
            
            const column = header.getAttribute('data-sort');
            if (column === activeColumn) {
                arrow.textContent = direction === 'asc' ? '↑' : '↓';
                arrow.classList.add('active');
            } else {
                arrow.textContent = '↕';
                arrow.classList.remove('active');
            }
        });
    }
    
    function compareBySortColumn(rowA, rowB, column, direction) {
        let valueA, valueB;
        
        switch (column) {
            case 'team':
                valueA = rowA.cells[0].textContent.trim();
                valueB = rowB.cells[0].textContent.trim();
                break;
            case 'division':
                valueA = rowA.cells[1].textContent.trim();
                valueB = rowB.cells[1].textContent.trim();
                break;
            case 'games':
                valueA = parseInt(rowA.cells[2].textContent.trim()) || 0;
                valueB = parseInt(rowB.cells[2].textContent.trim()) || 0;
                break;
            case 'families':
                valueA = parseInt(rowA.cells[3].textContent.trim()) || 0;
                valueB = parseInt(rowB.cells[3].textContent.trim()) || 0;
                break;
            case 'focus':
                valueA = parseInt(rowA.cells[4].textContent.trim()) || 0;
                valueB = parseInt(rowB.cells[4].textContent.trim()) || 0;
                break;
            default:
                return 0;
        }
        
        let result;
        if (typeof valueA === 'string') {
            result = valueA.localeCompare(valueB);
        } else {
            result = valueA - valueB;
        }
        
        return direction === 'asc' ? result : -result;
    }
    
    // Initialize when DOM is ready and monitor for teams table updates
    function monitorForTeamsTable() {
        const checkInterval = setInterval(() => {
            const table = document.getElementById('sortableTeamsTable');
            const tbody = document.getElementById('sortableTeamsBody');
            
            if (table && tbody && tbody.children.length > 0) {
                // Check if sorting is already initialized
                const headers = table.querySelectorAll('th[data-sort]');
                let alreadyInitialized = false;
                headers.forEach(header => {
                    if (header.hasAttribute('data-sort-initialized')) {
                        alreadyInitialized = true;
                    }
                });
                
                if (!alreadyInitialized) {
                    initializeTeamsSorting();
                    headers.forEach(header => {
                        header.setAttribute('data-sort-initialized', 'true');
                    });
                }
            }
        }, 500); // Check every 500ms
        
        // Stop checking after 30 seconds
        setTimeout(() => clearInterval(checkInterval), 30000);
    }
    
    // Start monitoring immediately
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', monitorForTeamsTable);
    } else {
        monitorForTeamsTable();
    }
    
})();
</script>'''
    
    # Add before closing </body> tag
    if '</body>' in content:
        content = content.replace('</body>', sorting_script + '\n</body>')
        print("✓ Added independent sorting script")
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Independent sorting system added!")
    print("• Completely separate from existing JavaScript")
    print("• Uses event listeners instead of onclick attributes")
    print("• Monitors for table updates automatically")
    print("• Self-contained and isolated system")
    print("• Enhanced column widths and padding")

if __name__ == "__main__":
    add_independent_sorting()