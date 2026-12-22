# EduInsights dashboard (Python Streamlit)

CCS3133 Information Visualisation, Albukhary International University
Khin Pwint Yati Maung, Min Khant Maung, Chit Ko Ko

## Run it

1. Install Python 3.10 or newer from python.org. On Windows, tick "Add Python to PATH".
2. Open a terminal in this folder.
3. Install the libraries (needs internet, first time only):

       python -m pip install -r requirements.txt

4. Start the dashboard:

       python -m streamlit run app.py

It opens in your browser at http://localhost:8501. Press Ctrl+C in the terminal to stop it.

## Files

| File | Purpose |
|---|---|
| app.py | Pages, filters and charts |
| metrics.py | Calculations used by the pages |
| Student_Performance_Cleaned.csv | Cleaned data: 1,044 records, 34 fields |
| test_dashboard.py | Checks 810 filter combinations on each of five pages |
| Test_Results.csv | Results of that check |

To repeat the check, give it the folder that holds the two original UCI files:

    python test_dashboard.py "path/to/Originals"

Data: Cortez, P. (2008). Student Performance [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5TG7T (CC BY 4.0). The two subject files were combined and a subject label was added.
