# Frost_app-project


This Streamlit app allows users to find out how many frost days (temperature below 0°C) occurred in a selected French city during a given period.

## Features
- Select a French city from a dropdown list
- Choose a start and end date
- Displays number of frost days, detailed city information, and a temperature chart
- Data from Open-Meteo API and official city data (data.gouv.fr)

## How to run
```bash
pip install -r frost_app_requirements.txt
streamlit run frost_app.py
