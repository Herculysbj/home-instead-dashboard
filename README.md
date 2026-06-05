# Home Instead — Executive Dashboard

A Python script that reads monthly operational data from three franchise locations and renders an interactive HTML dashboard for executive review.

---

## Output

Running the script produces two files:

| File | Description |
|---|---|
| `executive_dashboard.html` | Interactive dashboard — open in any browser |
| `executive_dashboard.pdf` | Static PDF export (requires `kaleido`) |

An executive summary is also printed to the terminal.

---

## Requirements

**Python 3.8+**

Install dependencies:

```bash
pip install pandas plotly
```

For PDF export, also install:

```bash
pip install kaleido
```

---

## Folder Structure

The script expects the following directory layout alongside `dashboard.py`:

```
project/
├── dashboard.py
├── HITC Location/
│   ├── *client*.csv
│   ├── *care_professional*.csv
│   ├── *revenue*.csv          # or *payroll*.csv
│   └── *quality*.csv
├── KWGC_Location/
│   └── (same four files)
└── YORK_Location/
    └── (same four files)
```

Filenames are matched by keywords, not exact names. The script detects each file by scanning for these patterns in the filename:

| File | Keyword match rule |
|---|---|
| Clients | contains `client`, does not contain `care` |
| Caregivers | contains `care_professional` |
| Revenue / Payroll | contains `revenue` or `payroll` |
| Quality | contains `quality` |

If any of the four files is missing for a location, that location is skipped.

---

## Required CSV Columns

### Clients file
| Column | Notes |
|---|---|
| `Billing Start Month` | Format: `YYYY-MM` |
| `Active` | Active client count |
| `Deactivated` | Clients lost that month |
| `Hours` *(optional)* | Billed hours — dollar signs and commas are stripped automatically |
| `Gross Billing` *(optional)* | Dollar signs and commas are stripped automatically |

### Care Professionals (Caregivers) file
| Column | Notes |
|---|---|
| `Billing Start Month` | Format: `YYYY-MM` |
| `Active CPs` | Active caregiver count |
| `CPs Deactivated` | Caregivers lost that month |

### Revenue / Payroll file
| Column | Notes |
|---|---|
| `Billing Start Month` | Format: `YYYY-MM` |
| `Gross Billing` | Dollar signs and commas stripped |
| `Gross Pay` | Dollar signs and commas stripped |
| `Payroll with Burden` | Dollar signs and commas stripped |
| `Total Profit (w/ Burden)` | Dollar signs and commas stripped |
| `Profit % (w/ Burden)` | Percent signs stripped |

### Quality file
| Column position | Content |
|---|---|
| Column 0 | Month (`YYYY-MM`) — data starts at row 2 (row 1 is skipped as a header row) |
| Column 2 | Quality Assurance Visit count |

---

## Dashboard Layout

The dashboard is a 3×2 grid of panels:

| | Left | Right |
|---|---|---|
| Row 1 | Active Clients Over Time (line chart, Jun 2025 – May 2026) | Avg Profit Margin — Last 3 Months |
| Row 2 | Client Retention — Last 3 Months | Caregiver Retention — Last 3 Months |
| Row 3 | QA Visits — Last 3 Months | Executive Summary Panel |

Each location uses a fixed colour across all charts:

| Location | Colour |
|---|---|
| HITC | Sky blue `#4fc3f7` |
| KWGC | Teal `#00c98d` |
| YORK | Amber `#ff9f40` |

The Executive Summary panel (bottom right) displays overall performance metrics, best performers, a location that needs attention, top recommendations, and data gaps — all computed automatically from the loaded data.

---

## Running the Script

From the project folder:

```bash
python dashboard.py
```

Then open `executive_dashboard.html` in a browser. The dashboard is fully interactive — hover over any chart element to see exact values.

---

## Adding or Renaming Locations

Edit the `locations` dictionary near the top of `dashboard.py`:

```python
locations = {
    'HITC': 'HITC Location',
    'KWGC': 'KWGC_Location',
    'YORK': 'YORK_Location',
}
```

The key is the short code used in charts and the summary. The value is the folder name on disk. You must also add a matching entry to the `PALETTE` dictionary with a hex colour:

```python
PALETTE = {
    ...
    'NEWLOC': '#a855f7',
}
```

---

## Changing the Date Range

The Active Clients line chart filters data to a fixed window. To change it, edit these two lines:

```python
date_min = pd.Timestamp('2025-06-01')
date_max = pd.Timestamp('2026-05-31')
```

The bar charts (profit, retention, QA) always use the most recent 3 months of available data regardless of this setting.
