# Zippto Night Owl dashboard

Live dashboard for the Zippto Night Owl analysis (delivered orders since 28 Sep 2026, all times IST).

## Run locally

    pip install -r requirements.txt
    streamlit run app.py

## Files
- app.py: the dashboard (Performance tab and Free-delivery experiment tab)
- dashboard_data.csv: orders by date, store, hour and experiment group
- customer_data.csv: one row per customer, used for the night repeat rate
- experiment_weekly.csv, experiment_effects.csv: experiment readout

All four CSV files must sit in the same folder as app.py.

## Definitions
- Net GMV = GMV minus refunds
- Contribution margin = 22% of (GMV - discount) + delivery fee - rider cost - Rs 7 packaging - night store cost
- Night store cost = Rs 2,300 per night-enabled store per night, including nights with no orders
- Night = 00:00 to 03:59 IST
