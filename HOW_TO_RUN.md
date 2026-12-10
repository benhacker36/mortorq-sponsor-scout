# How to run Sponsor Scout

You can run it in a web browser, with nothing to install on your computer.

## Run it

1. Sign in to GitHub and open a codespace on the `live-data` branch:
   https://codespaces.new/benhacker36/mortorq-sponsor-scout/tree/live-data
2. Click in the **Terminal** at the bottom. If it isn't there, open the
   menu (☰, top left), then Terminal, then New Terminal.
3. Install what the tool needs (once per codespace):

   ```bash
   pip install -r requirements.txt
   ```

4. Run it on the small sample list:

   ```bash
   python -m sponsor_scout.cli data/sample_sponsors.csv
   ```

   Cascade Manufacturing Co should be first with 100.

5. Or run it on the real list that GitHub downloaded last:

   ```bash
   python -m sponsor_scout.cli data/live_sponsors.csv
   ```

6. Find `sponsor_report.docx` in the file list, right-click it and choose
   **Download**. Upload it to Google Drive to open it as a Google Doc.
7. When you're done, stop the codespace at https://github.com/codespaces

To run it on your own computer instead, see "Setup" in `README.md`.

## Check that it works

```bash
python -m pytest tests/
```

The last line should say `55 passed`. Then try it by hand:

1. Add this as the last line of `data/sample_sponsors.csv` and save:

   ```
   Test Robotics Co,robotics,Beverly Hills,local,300,true,true,my test
   ```

2. Run the sample list again. Test Robotics Co ties for first with 100.
3. Change its `local` to `national`, save, and run it again. It drops to 84
   in `ranked_sponsors.csv`. Distance is 20% of the score, and it went from
   10 points to 2, so it loses 16.
4. Delete the test line when you're done.

## Get newer data

GitHub can download the newest teams and sponsors for you: open the Actions
tab, pick **Daily sponsor update**, then **Run workflow**. The new report
lands in `reports/`. This button and the once-a-day run only work after the
job is on the `main` branch.

Company sizes, industries and our own sponsors don't update by themselves.
Edit them in `data/known_companies.csv`.
