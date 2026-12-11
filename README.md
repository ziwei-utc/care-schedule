# Care Schedule — Render Free Tier

## Existing Render service (recommended to preserve your URL)
1. Back up any existing SQLite registrations before redeploying. This release starts with an empty PostgreSQL table; it does not migrate SQLite automatically.
2. Replace the files at the root of your existing GitHub repository with the files in this archive. Commit changes.
3. In Render choose New > PostgreSQL, name it care-schedule-db, select Free and the same region as your web service. Create it and copy its Internal Database URL.
4. In your existing web service > Environment, add DATABASE_URL with that internal URL and ACCESS_CODE with a strong private group code. Remove DB_PATH if present. Save and deploy. Keep Free instance type, build `pip install -r requirements.txt`, start `gunicorn --workers 1 --bind 0.0.0.0:$PORT app:app`.
5. Open your existing public URL, join, add a test entry, refresh on another device, then clear the test entry. Export CSV and test after a restart.

## New deployment via Blueprint (alternative, not needed for existing service)
Upload all files to the root of a private GitHub repository. In Render choose New > Blueprint, connect the repository, review both resources as Free, supply ACCESS_CODE when prompted, and deploy. render.yaml links DATABASE_URL automatically. Avoid creating duplicate services if you already have one. Review the pricing and region before confirming.

## Notes
Free web services may sleep; free PostgreSQL expires (historically 30 days; verify current dashboard). Export CSV regularly and before expiry. No persistent disk is needed. All members with the code can edit all slots. Keep the code private; do not include sensitive details. The public landing page displays the schedule title, but entries require the code. The code is not a personal login. PostgreSQL atomic conditional writes prevent stale updates. No live Render or WeChat/LINE test was performed.

Local: install requirements, set DATABASE_URL to a running PostgreSQL connection string and ACCESS_CODE, run python app.py, visit http://127.0.0.1:8000.
