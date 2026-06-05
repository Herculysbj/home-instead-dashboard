import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import glob

locations = {
    'HITC': 'HITC Location',
    'KWGC': 'KWGC_Location',
    'YORK': 'YORK_Location'
}

data = {}

for loc_code, folder_name in locations.items():
    print(f"Loading {loc_code} from: {folder_name}")
    if not os.path.exists(folder_name):
        print(f"   Folder not found")
        continue

    csv_files = glob.glob(os.path.join(folder_name, "*.csv"))
    clients_file = caregivers_file = revenue_file = quality_file = None

    for file in csv_files:
        fname = os.path.basename(file).lower()
        if 'client' in fname and 'care' not in fname:
            clients_file = file
        elif 'care_professional' in fname:
            caregivers_file = file
        elif 'revenue' in fname or 'payroll' in fname:
            revenue_file = file
        elif 'quality' in fname:
            quality_file = file

    if not all([clients_file, caregivers_file, revenue_file, quality_file]):
        print(f"   Missing files")
        continue

    try:
        clients   = pd.read_csv(clients_file)
        caregivers = pd.read_csv(caregivers_file)
        revenue   = pd.read_csv(revenue_file)
        quality_raw = pd.read_csv(quality_file)

        quality = pd.DataFrame()
        quality['Month'] = quality_raw.iloc[1:, 0]
        quality['Quality Assurance Visit'] = quality_raw.iloc[1:, 2]

        clients    = clients.rename(columns={'Billing Start Month': 'Month'})
        caregivers = caregivers.rename(columns={'Billing Start Month': 'Month'})
        revenue    = revenue.rename(columns={'Billing Start Month': 'Month'})

        for col in ['Gross Billing', 'Gross Pay', 'Payroll with Burden', 'Total Profit (w/ Burden)']:
            if col in revenue.columns:
                revenue[col] = revenue[col].astype(str).str.replace('$', '').str.replace(',', '').astype(float)

        if 'Profit % (w/ Burden)' in revenue.columns:
            revenue['Profit % (w/ Burden)'] = revenue['Profit % (w/ Burden)'].astype(str).str.replace('%', '').astype(float)

        if 'Gross Billing' in clients.columns:
            clients['Gross Billing'] = clients['Gross Billing'].astype(str).str.replace('$', '').str.replace(',', '').astype(float)

        if 'Hours' in clients.columns:
            clients['Hours'] = clients['Hours'].astype(str).str.replace(',', '').astype(float)

        for df in [clients, caregivers, revenue]:
            df['Month'] = pd.to_datetime(df['Month'], format='%Y-%m')

        quality['Month'] = pd.to_datetime(quality['Month'], format='%Y-%m')
        quality['Quality Assurance Visit'] = pd.to_numeric(quality['Quality Assurance Visit'], errors='coerce')

        merged = clients.merge(caregivers, on='Month', how='outer')
        merged = merged.merge(revenue, on='Month', how='outer')
        merged = merged.merge(quality, on='Month', how='outer')

        merged['Client_Retention_pct'] = (1 - merged['Deactivated'] / merged['Active'].shift(1)) * 100
        merged['CG_Retention_pct']     = (1 - merged['CPs Deactivated'] / merged['Active CPs'].shift(1)) * 100
        merged['Client_Retention_pct'] = merged['Client_Retention_pct'].clip(0, 100)
        merged['CG_Retention_pct']     = merged['CG_Retention_pct'].clip(0, 100)
        merged['Location'] = loc_code

        data[loc_code] = merged
        print(f"   Loaded {len(merged)} months for {loc_code}")

    except Exception as e:
        print(f"   Error: {e}")

if not data:
    print("\n No data loaded!")
    exit()

df_all      = pd.concat(data.values(), ignore_index=True)
latest_month = df_all['Month'].max()
latest_data  = df_all[df_all['Month'] == latest_month]
last_3       = df_all[df_all['Month'] >= df_all['Month'].max() - pd.DateOffset(months=2)]

print(f"Data from {df_all['Month'].min().strftime('%Y-%m')} to {latest_month.strftime('%Y-%m')}")


PALETTE = {
    'bg':       '#0f1724',
    'panel':    '#18253a',
    'border':   '#2a3d56',
    'text':     '#e8edf5',
    'subtext':  '#8a9bb5',
    'accent1':  '#4fc3f7',
    'accent2':  '#7c4dff',
    'accent3':  '#00e5c4',
    'good':     '#00c98d',
    'warn':     '#ff6b6b',
    'mid':      '#4fc3f7',
    'HITC':     '#4fc3f7',
    'KWGC':     '#00c98d',
    'YORK':     '#ff9f40',
}


avg_profit = last_3.groupby('Location')['Profit % (w/ Burden)'].mean().reset_index()
client_ret = last_3.groupby('Location')['Client_Retention_pct'].mean().reset_index()
cg_ret     = last_3.groupby('Location')['CG_Retention_pct'].mean().reset_index()
qa_visits  = last_3.groupby('Location')['Quality Assurance Visit'].sum().reset_index()

best_profit_loc   = avg_profit.loc[avg_profit['Profit % (w/ Burden)'].idxmax(), 'Location']
best_profit_value = avg_profit.loc[avg_profit['Profit % (w/ Burden)'].idxmax(), 'Profit % (w/ Burden)']
worst_cg_loc      = cg_ret.loc[cg_ret['CG_Retention_pct'].idxmin(), 'Location']
worst_cg_value    = cg_ret.loc[cg_ret['CG_Retention_pct'].idxmin(), 'CG_Retention_pct']

growth_summary = df_all.groupby('Location').agg(
    first=('Active', 'first'),
    last=('Active', 'last')
).reset_index()
growth_summary['pct'] = ((growth_summary['last'] - growth_summary['first']) / growth_summary['first']) * 100
fastest_growth_loc   = growth_summary.loc[growth_summary['pct'].idxmax(), 'Location']
fastest_growth_value = growth_summary.loc[growth_summary['pct'].idxmax(), 'pct']

total_start  = df_all[df_all['Month'] == df_all['Month'].min()]['Active'].sum()
total_end    = latest_data['Active'].sum()
total_growth = ((total_end - total_start) / total_start) * 100


def loc_colors(locations_series):
    return [PALETTE[l] for l in locations_series]


fig = make_subplots(
    rows=3, cols=2,
    subplot_titles=[
        'Active Clients Over Time',
        'Avg Profit Margin (Last 3 Months)',
        'Client Retention (Last 3 Months)',
        'Caregiver Retention (Last 3 Months)',
        'QA Visits (Last 3 Months)',
        '',
    ],
    vertical_spacing=0.13,
    horizontal_spacing=0.10,
    row_heights=[0.33, 0.33, 0.34],
)

date_min = pd.Timestamp('2025-06-01')
date_max = pd.Timestamp('2026-05-31')

for loc_code in data:
    loc_data = data[loc_code].sort_values('Month')
    loc_data = loc_data[(loc_data['Month'] >= date_min) & (loc_data['Month'] <= date_max)]
    fig.add_trace(
        go.Scatter(
            x=loc_data['Month'],
            y=loc_data['Active'],
            mode='lines+markers',
            name=loc_code,
            line=dict(width=2.5, color=PALETTE[loc_code]),
            marker=dict(size=7, color=PALETTE[loc_code],
                        line=dict(width=1.5, color=PALETTE['bg'])),
            hovertemplate='<b>%{fullData.name}</b><br>Month: %{x|%b %Y}<br>Active Clients: %{y}<extra></extra>',
        ),
        row=1, col=1
    )

profit_vals = avg_profit['Profit % (w/ Burden)']
fig.add_trace(
    go.Bar(
        x=avg_profit['Location'],
        y=profit_vals,
        text=[f'{v:.1f}%' for v in profit_vals],
        textposition='outside',
        textfont=dict(size=16, color=PALETTE['text'], family='Georgia, Times New Roman, serif'),
        marker_color=loc_colors(avg_profit['Location']),
        marker_line_width=0,
        width=0.55,
        showlegend=False,
        name='Profit Margin',
        hovertemplate='<b>%{x}</b><br>Profit Margin: %{y:.1f}%<extra></extra>',
    ),
    row=1, col=2
)

cr_vals = client_ret['Client_Retention_pct']
fig.add_trace(
    go.Bar(
        x=client_ret['Location'],
        y=cr_vals,
        text=[f'{v:.1f}%' for v in cr_vals],
        textposition='outside',
        textfont=dict(size=16, color=PALETTE['text'], family='Georgia, Times New Roman, serif'),
        marker_color=loc_colors(client_ret['Location']),
        marker_line_width=0,
        width=0.55,
        showlegend=False,
        name='Client Retention',
        hovertemplate='<b>%{x}</b><br>Client Retention: %{y:.1f}%<extra></extra>',
    ),
    row=2, col=1
)

cgr_vals = cg_ret['CG_Retention_pct']
fig.add_trace(
    go.Bar(
        x=cg_ret['Location'],
        y=cgr_vals,
        text=[f'{v:.1f}%' for v in cgr_vals],
        textposition='outside',
        textfont=dict(size=16, color=PALETTE['text'], family='Georgia, Times New Roman, serif'),
        marker_color=loc_colors(cg_ret['Location']),
        marker_line_width=0,
        width=0.55,
        showlegend=False,
        name='Caregiver Retention',
        hovertemplate='<b>%{x}</b><br>Caregiver Retention: %{y:.1f}%<extra></extra>',
    ),
    row=2, col=2
)

qa_vals = qa_visits['Quality Assurance Visit']
fig.add_trace(
    go.Bar(
        x=qa_visits['Location'],
        y=qa_vals,
        text=[f'{int(v)}' for v in qa_vals],
        textposition='outside',
        textfont=dict(size=16, color=PALETTE['text'], family='Georgia, Times New Roman, serif'),
        marker_color=loc_colors(qa_visits['Location']),
        marker_line_width=0,
        width=0.55,
        showlegend=False,
        name='QA Visits',
        hovertemplate='<b>%{x}</b><br>QA Visits: %{y:.0f}<extra></extra>',
    ),
    row=3, col=1
)

# Cell 6 is row=3, col=2. Read domains directly from the figure
fig.add_trace(
    go.Scatter(x=[0], y=[0], mode='markers',
               marker=dict(opacity=0), showlegend=False,
               hoverinfo='skip'),
    row=3, col=2
)

# Get exact domain coords
x_domain = fig.layout['xaxis6']['domain']
y_domain = fig.layout['yaxis6']['domain']

# Small inset padding (in paper fraction)
PAD = 0.012
x0, x1 = x_domain[0] + PAD, x_domain[1] - PAD
y0, y1 = y_domain[0] + PAD, y_domain[1] - PAD

# Background rect for the summary panel
fig.add_shape(
    type='rect',
    xref='paper', yref='paper',
    x0=x0, y0=y0, x1=x1, y1=y1,
    fillcolor='rgba(26,42,64,0.97)',
    line=dict(color=PALETTE['accent1'], width=1.5),
    layer='below',
)

# Calculate column split (60/40 or 50/50 - using 55/45 for better fit)
mid_x = x0 + (x1 - x0) * 0.55 

# LEFT COLUMN HTML
left_column_html = (
    f"<span style='font-size:14pt'><b>OVERALL PERFORMANCE</b></span><br>"
    f"<span style='font-size:12pt'>Clients: {total_start}→{total_end} </span>"
    f"<b style='color:#00c98d;font-size:9pt'>(+{total_growth:.1f}%)</b><br>"
    f"<span style='font-size:12pt'>Profit: {latest_data['Profit % (w/ Burden)'].mean():.1f}%</span><br>"
    f"<span style='font-size:12pt'>Client Ret: {latest_data['Client_Retention_pct'].mean():.1f}%</span><br>"
    f"<span style='font-size:12pt'>CG Ret: {latest_data['CG_Retention_pct'].mean():.1f}%</span><br><br>"
    f"<span style='font-size:14pt'><b>BEST PERFORMERS</b></span><br>"
    f"<span style='font-size:12pt'>Profit: {best_profit_loc} ({best_profit_value:.1f}%)</span><br>"
    f"<span style='font-size:12pt'>Growth: {fastest_growth_loc} (+{fastest_growth_value:.1f}%)</span><br><br>"
    f"<span style='font-size:14pt'><b>NEEDS ATTENTION</b></span><br>"
    f"<span style='font-size:12pt'>CG Retention: {worst_cg_loc} ({worst_cg_value:.1f}%)</span>"
)

# RIGHT COLUMN HTML
right_column_html = (
    f"<span style='font-size:14pt'><b>TOP RECOMMENDATIONS</b></span><br>"
    f"<span style='font-size:12pt'>1. Launch retention program<br>"
    f"&nbsp;&nbsp;&nbsp;at {worst_cg_loc}</span><br>"
    f"<span style='font-size:12pt'>2. Replicate {best_profit_loc}'s<br>"
    f"&nbsp;&nbsp;&nbsp;practices</span><br>"
    f"<span style='font-size:12pt'>3. Standardise QA visits<br>"
    f"&nbsp;&nbsp;&nbsp;(≥50/month/location)</span><br>"
    f"<span style='font-size:12pt'>4. Document {fastest_growth_loc}'s<br>"
    f"&nbsp;&nbsp;&nbsp;growth playbook</span><br><br>"
    f"<span style='font-size:14pt'><b>DATA GAPS</b></span><br>"
    f"<span style='font-size:12pt'>• Client acquisition cost</span><br>"
    f"<span style='font-size:12pt'>• Avg caregiver hrs/wk</span><br>"
    f"<span style='font-size:12pt'>• NPS by location</span>"
)

# Add LEFT COLUMN annotation
fig.add_annotation(
    text=left_column_html,
    xref='paper', yref='paper',
    x=x0 + 0.015,
    y=(y0 + y1) / 2,
    showarrow=False,
    font=dict(size=12, family='Arial, Helvetica, sans-serif', color=PALETTE['text']),
    align='left',
    valign='middle',
    bgcolor=None,
    borderwidth=0,
    xanchor='left',
    yanchor='middle',
)

# Add RIGHT COLUMN annotation
fig.add_annotation(
    text=right_column_html,
    xref='paper', yref='paper',
    x=mid_x + 0.01,
    y=(y0 + y1) / 2,
    showarrow=False,
    font=dict(size=12, family='Arial, Helvetica, sans-serif', color=PALETTE['text']),
    align='left',
    valign='middle',
    bgcolor=None,
    borderwidth=0,
    xanchor='left',
    yanchor='middle',
)

# Add subtle vertical divider line between columns
fig.add_shape(
    type='line',
    xref='paper', yref='paper',
    x0=mid_x, y0=y0 + 0.05, x1=mid_x, y1=y1 - 0.05,
    line=dict(color=PALETTE['border'], width=1, dash='dot'),
)


fig.update_layout(
    title=dict(
        text='<b>HOME INSTEAD — EXECUTIVE DASHBOARD</b>',
        font=dict(size=30, family='Georgia, Times New Roman, serif', color=PALETTE['text']),
        x=0.5,
        y=0.99,
        xanchor='center',
        yanchor='top',
    ),
    height=1200,
    width=1600,
    plot_bgcolor=PALETTE['panel'],
    paper_bgcolor=PALETTE['bg'],
    showlegend=True,
    legend=dict(
        orientation='h',
        yanchor='bottom', y=1.045,
        xanchor='right',  x=1,
        font=dict(color=PALETTE['text'], size=18),
        bgcolor='rgba(24,37,58,0.8)',
        bordercolor=PALETTE['border'],
        borderwidth=1,
    ),
    margin=dict(t=90, b=50, l=60, r=60),
)

# Shared axis style
axis_style = dict(
    gridcolor=PALETTE['border'],
    gridwidth=1,
    color=PALETTE['subtext'],
    tickfont=dict(color=PALETTE['subtext'], size=16),
    linecolor=PALETTE['border'],
    showline=True,
    zeroline=False,
)

fig.update_xaxes(row=1, col=1, title_text='', tickangle=45,
                 title_font=dict(color=PALETTE['subtext'], size=16), **axis_style)
fig.update_yaxes(row=1, col=1, title_text='Active Clients',
                 title_font=dict(color=PALETTE['subtext'], size=16), **axis_style)

p_min = float(profit_vals.min())
p_max = float(profit_vals.max())
p_pad = max((p_max - p_min) * 0.35, 3)
fig.update_xaxes(row=1, col=2, title_text='',
                 title_font=dict(color=PALETTE['subtext'], size=16), **axis_style)
fig.update_yaxes(row=1, col=2, title_text='Profit %',
                 range=[max(0, p_min - p_pad), p_max + p_pad],
                 title_font=dict(color=PALETTE['subtext'], size=16), **axis_style)

cr_min = float(cr_vals.min())
cr_max = float(cr_vals.max())
cr_pad = max((cr_max - cr_min) * 0.35, 3)
fig.update_xaxes(row=2, col=1, title_text='',
                 title_font=dict(color=PALETTE['subtext'], size=16), **axis_style)
fig.update_yaxes(row=2, col=1, title_text='Retention %',
                 range=[max(0, cr_min - cr_pad), min(100, cr_max + cr_pad)],
                 title_font=dict(color=PALETTE['subtext'], size=16), **axis_style)

cgr_min = float(cgr_vals.min())
cgr_max = float(cgr_vals.max())
cgr_pad = max((cgr_max - cgr_min) * 0.35, 3)
fig.update_xaxes(row=2, col=2, title_text='',
                 title_font=dict(color=PALETTE['subtext'], size=16), **axis_style)
fig.update_yaxes(row=2, col=2, title_text='Retention %',
                 range=[max(0, cgr_min - cgr_pad), min(100, cgr_max + cgr_pad)],
                 title_font=dict(color=PALETTE['subtext'], size=16), **axis_style)

qa_max = float(qa_vals.max())
fig.update_xaxes(row=3, col=1, title_text='',
                 title_font=dict(color=PALETTE['subtext'], size=16), **axis_style)
fig.update_yaxes(row=3, col=1, title_text='QA Visits',
                 range=[0, qa_max * 1.25],
                 title_font=dict(color=PALETTE['subtext'], size=16), **axis_style)

fig.update_xaxes(row=3, col=2, visible=False)
fig.update_yaxes(row=3, col=2, visible=False)

# Style subplot titles
for annotation in fig.layout.annotations:
    if annotation.text and '<br>' not in annotation.text:
        annotation.font.color  = PALETTE['subtext']
        annotation.font.size   = 20
        annotation.font.family = 'Georgia, Times New Roman, serif'


out_html = 'executive_dashboard.html'
fig.write_html(out_html, include_plotlyjs='cdn')
print(f"Dashboard saved: {os.path.abspath(out_html)}")


pdf_filename = 'executive_dashboard.pdf'

if os.path.exists(pdf_filename):
    try:
        os.remove(pdf_filename)
        print(f"   Removed existing {pdf_filename}")
    except PermissionError:
        print(f"    Could not remove existing {pdf_filename} - file may be open")
        pdf_filename = 'executive_dashboard_new.pdf'
        print(f"   Will save as '{pdf_filename}' instead")

try:
    import kaleido
    fig.write_image(pdf_filename)
    print(f"PDF saved: {pdf_filename}")
except ImportError:
    print("\n PDF export requires kaleido. Run: pip install kaleido")
except Exception as e:
    print(f"\n PDF export: {e}")
    print("   Alternative: Open HTML in browser → Ctrl+P → Save as PDF")


print("\n" + "=" * 70)
print("EXECUTIVE SUMMARY FOR CEO")
print("=" * 70)
print(f"""
OVERALL PERFORMANCE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Active Clients : {total_start} → {total_end}  (+{total_growth:.1f}%)
• Avg Profit Margin       : {latest_data['Profit % (w/ Burden)'].mean():.1f}%
• Avg Client Retention    : {latest_data['Client_Retention_pct'].mean():.1f}%
• Avg Caregiver Retention : {latest_data['CG_Retention_pct'].mean():.1f}%

LOCATION RANKINGS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Best Profit Margin  : {best_profit_loc} ({best_profit_value:.1f}%)
• Fastest Growth      : {fastest_growth_loc} (+{fastest_growth_value:.1f}%)
• Needs Attention     : {worst_cg_loc} (CG retention {worst_cg_value:.1f}%)

RECOMMENDATIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Launch caregiver retention programme at {worst_cg_loc}
2. Apply {best_profit_loc}'s operational practices to other locations
3. Standardise QA visits (minimum 50 per location per month)
4. Document and replicate {fastest_growth_loc}'s growth strategy
""")
print("=" * 70)
print(f"Open '{out_html}' in your browser")