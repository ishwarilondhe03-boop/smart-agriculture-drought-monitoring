# AI-Based Smart Agriculture & Drought Risk Monitoring – All-in-One Dashboard

## Uses one dataset only
Place `IMD_Historical_Rainfall_5_Districts_2006_2016.csv` in the `datasets` folder.

Districts: Pune, Nashik, Solapur, Nagpur and Satara.

## Run on Windows
1. Extract this ZIP.
2. Put the CSV file in `datasets`.
3. Double-click `run_dashboard.bat`.
4. Open the Local URL shown in the terminal (usually http://localhost:8501).

## Dashboard pages
- Overview
- Historical Trends
- Seasonal Analysis
- District Comparison
- Rainfall & Drought Indicators
- Agriculture Insights
- Data Explorer

## Data interpretation
Historical observations are nearest 0.25-degree IMD grid-cell values to district headquarters, not district-wide averages. The relative low-rainfall indicators compare annual totals with each district's mean over the selected period. They are exploratory indicators only, not official drought classifications, SPI/SPEI, or a validated prediction model. Crop recommendations are not generated.
