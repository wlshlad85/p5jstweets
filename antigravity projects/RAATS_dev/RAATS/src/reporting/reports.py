"""Report Generation Module

Generates HTML reports.
"""
from typing import Dict
import datetime

def generate_html_report(
    metrics: Dict[str, float],
    equity_chart_b64: str,
    regime_chart_b64: str,
    output_path: str
):
    """Generate HTML report with metrics and charts.
    
    Args:
        metrics: Dictionary of performance metrics
        equity_chart_b64: Base64 string of equity chart
        regime_chart_b64: Base64 string of regime chart
        output_path: File path to save HTML
    """
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>RAATS Performance Report</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; }}
            h1 {{ color: #333; }}
            .metrics-table {{ border-collapse: collapse; width: 50%; margin-bottom: 30px; }}
            .metrics-table td, .metrics-table th {{ border: 1px solid #ddd; padding: 8px; }}
            .metrics-table th {{ padding-top: 12px; padding-bottom: 12px; text-align: left; background-color: #4CAF50; color: white; }}
            .chart {{ margin-bottom: 30px; border: 1px solid #eee; padding: 10px; }}
        </style>
    </head>
    <body>
        <h1>RAATS Performance Report</h1>
        <p>Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        
        <h2>Performance Metrics</h2>
        <table class="metrics-table">
            <tr>
                <th>Metric</th>
                <th>Value</th>
            </tr>
            {"".join(f"<tr><td>{k}</td><td>{v:.4f}</td></tr>" for k, v in metrics.items())}
        </table>
        
        <h2>Equity Curve</h2>
        <div class="chart">
            <img src="data:image/png;base64,{equity_chart_b64}" alt="Equity Curve" style="max-width: 100%;">
        </div>
        
        <h2>Regime Analysis</h2>
        <div class="chart">
            <img src="data:image/png;base64,{regime_chart_b64}" alt="Regime Chart" style="max-width: 100%;">
        </div>
        
    </body>
    </html>
    """
    
    with open(output_path, 'w') as f:
        f.write(html_content)
    
    print(f"Report saved to {output_path}")
