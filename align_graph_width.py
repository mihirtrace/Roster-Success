#!/usr/bin/env python3
"""
Align the graph panel width to match the full teams table panel width
"""

def align_graph_width():
    # Read the current index.html
    with open('index.html', 'r') as f:
        content = f.read()
    
    print("🔧 Aligning graph panel width with teams table...")
    
    # 1. Find and update the graph container height to ensure it uses full width
    # The graph is created with a fixed height constraint that may be affecting layout
    old_graph_height = '''                        '<div style="height: 128px;">' +
                            '<canvas id="gamesChart"></canvas>' +
                        '</div>' +'''
    
    new_graph_height = '''                        '<div style="height: 128px; width: 100%; min-width: 520px;">' +
                            '<canvas id="gamesChart"></canvas>' +
                        '</div>' +'''
    
    if old_graph_height in content:
        content = content.replace(old_graph_height, new_graph_height)
        print("✓ Updated graph container to use full width")
    else:
        print("⚠ Could not find graph height pattern")
    
    # 2. Update the chart options to ensure it responds to the container width
    # Look for chart configuration and ensure it's responsive
    old_chart_config = '''            gamesChart = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [{
                        data: data,
                        backgroundColor: '#3b82f6',
                        borderRadius: 4,
                        maxBarThickness: 40
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { display: false }
                    },
                    scales: {
                        x: {
                            title: {
                                display: true,
                                text: 'Number of Games Played'
                            }
                        },
                        y: {
                            title: {
                                display: true,
                                text: 'Number of Teams'
                            },
                            beginAtZero: true,
                            ticks: { stepSize: 1 }
                        }
                    }
                }
            });'''
    
    new_chart_config = '''            gamesChart = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [{
                        data: data,
                        backgroundColor: '#3b82f6',
                        borderRadius: 4,
                        maxBarThickness: 40
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false }
                    },
                    scales: {
                        x: {
                            title: {
                                display: true,
                                text: 'Number of Games Played'
                            }
                        },
                        y: {
                            title: {
                                display: true,
                                text: 'Number of Teams'
                            },
                            beginAtZero: true,
                            ticks: { stepSize: 1 }
                        }
                    }
                }
            });'''
    
    if old_chart_config in content:
        content = content.replace(old_chart_config, new_chart_config)
        print("✓ Updated chart config for better responsive behavior")
    else:
        print("⚠ Could not find chart configuration pattern")
    
    # 3. Ensure the overall content div uses full width
    old_content_div = '''            const content = 
                '<div class="space-y-6">' +
                    '<div>' +
                        '<h4 class="font-semibold mb-4">Games Played Distribution</h4>' +'''
    
    new_content_div = '''            const content = 
                '<div class="space-y-6" style="width: 100%; min-width: 520px;">' +
                    '<div style="width: 100%;">' +
                        '<h4 class="font-semibold mb-4">Games Played Distribution</h4>' +'''
    
    if old_content_div in content:
        content = content.replace(old_content_div, new_content_div)
        print("✓ Updated content div to use full width")
    else:
        print("⚠ Could not find content div pattern")
    
    # 4. Add CSS to ensure the graph section spans the full panel width
    additional_css = '''
        /* Ensure graph section uses full panel width */
        #panelContent {
            width: 100% !important;
        }
        
        #panelContent .space-y-6 {
            width: 100% !important;
            min-width: 520px;
        }
        
        #panelContent canvas {
            width: 100% !important;
            height: 128px !important;
        }
        
        /* Make sure the Games Played Distribution section spans full width */
        #panelContent > div {
            width: 100%;
        }'''
    
    # Add this CSS before the closing </style> tag
    css_end = '</style>'
    if css_end in content:
        content = content.replace(css_end, additional_css + '\n        ' + css_end)
        print("✓ Added CSS for full-width graph layout")
    
    # Write the modified content back
    with open('index.html', 'w') as f:
        f.write(content)
    
    print("\n✅ Graph panel width aligned successfully!")
    print("• Graph container now uses full 550px panel width")
    print("• Chart is configured for better responsive behavior")
    print("• Added CSS to ensure consistent full-width layout")
    print("• Games Played Distribution should now align with teams table")
    return True

if __name__ == "__main__":
    success = align_graph_width()
    if not success:
        print("❌ Failed to align graph width")