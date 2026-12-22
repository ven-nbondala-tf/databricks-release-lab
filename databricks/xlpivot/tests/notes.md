# xlpivot on Databricks Free Edition: test notes

Date: 2026-12-21. xlpivot 0.1.4 from PyPI, serverless compute (environment version 2, Python 3.11).

- `%pip install xlpivot` works on serverless. openpyxl 3.1.x is already present.
- Run 1 failed: two row fields with several value fields is not supported yet. The notebook now uses one row field with the pairs form.
- Run 2 failed: `wb.save()` straight to `/Volumes/...` raises `OSError: [Errno 5]`, because a zip file needs random access writes. Fix: save to local disk, then copy.
- Run 3 failed: `dbutils.fs.cp("file:/tmp/...")` is denied on serverless (LocalFilesystemAccessDeniedException). Fix: `shutil.copyfile` to the volume path.
- Run 4 passed in 28 s. The file is on the volume, `xlpivot.check` reports both pivots current, and pandas reads the real totals back.
- The file was downloaded and opened in Excel 16.110 for Mac. Refresh changed no cell in either pivot. No repair message.
- Test objects: schema workspace.xlpivot_test, volume reports, notebook under the user folder. Remove them after the article is published.
