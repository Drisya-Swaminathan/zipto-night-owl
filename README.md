# Zippto Night Owl

- `sql/01_clean.sql`, `sql/02_questions.sql`: cleaning and the 12 questions (DuckDB)
- `build.py <raw_dir>`: runs the SQL, writes `docs/answer_table.md` and `data/`
- `analysis.py <raw_dir>`: unit economics, experiment, scenarios, forecast
- `make_docs.py`: builds `docs/report.pdf` and `docs/CFO_memo.pdf` (narrative numbers are typed in; recheck them if data change)
- `app.py`: dashboard (`streamlit run app.py`)

Run: `pip install -r requirements.txt && python build.py raw && python analysis.py raw && python make_docs.py`
