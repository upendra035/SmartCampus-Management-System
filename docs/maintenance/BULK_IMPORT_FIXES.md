# Bulk import patch
- Fee and timetable imports now map named headers rather than column positions, accepting the supplied friendly labels and existing templates.
- Existing IDs take precedence over exact case-insensitive unique full names; missing or ambiguous people are rejected. No master records are invented.
- Fee amounts, balance and status are validated. Same student/total/due date is treated as duplicate, not a payment update (model has no fee type).
- Existing identical timetable rows are duplicates, not conflicts. Genuine overlaps remain rejected.
- The two supplied timetable files contain the same 108 rows; upload only one. There are 40 overlapping room pairs. Room assignments were not changed because actual room availability is unknown.
- No semester field exists; semester-specific scheduling remains outside this patch.
- Python compilation passed. Django/MySQL integration was not run: Django is unavailable in this environment and dependency installation failed. No live database was provided. Back up the database before deployment.
