# MUSIC questionnaire — SQLite database test campaign

**Status:** Initial manual campaign completed.
**Started:** 2026-12-30
**Completed:** 2026-12-31
**Tester:** Mélina
**AI assistance:** ChatGPT (scenarios, SQL queries, support for test design) and Claude Code (incident investigation, scenario files, read-only checks, drafting of this document). See [Contributions](#10-contributions).

| Test case | Scenario | Expected | Status |
| --- | --- | --- | --- |
| [TC-DB-01](#tc-db-01--alice-martin-multiple-tracks) | Alice: several activities, volume per activity, several usages | Stored | Passed |
| [TC-DB-02](#tc-db-02--paul-dupont-single-track) | Paul: single track, personal use | Stored | Passed |
| [TC-DB-03](#tc-db-03--clara-bernard-not-sure-yet) | Clara: undecided project, advertising, event, custom licence duration | Stored | Passed |
| [TC-DB-04](#tc-db-04--david-moreau-overall-volume) | David: several activities, overall volume, recurring deliveries | Stored | Passed |
| [TC-DB-05](#tc-db-05-to-15--integrity-constraints) | NOT NULL: client without a name | Rejected | Passed (reported) |
| [TC-DB-06](#tc-db-05-to-15--integrity-constraints) | CHECK: invalid service category | Rejected | Passed (reported) |
| [TC-DB-07](#tc-db-05-to-15--integrity-constraints) | Boundary value: `track_count` = 0 | Rejected | Passed (reported) |
| [TC-DB-08](#tc-db-05-to-15--integrity-constraints) | Boundary value: `track_count` = 1 | Accepted | Passed (reported) |
| [TC-DB-09](#tc-db-05-to-15--integrity-constraints) | Boundary value: `track_count` = 2 | Accepted | Passed (reported) |
| [TC-DB-10](#tc-db-05-to-15--integrity-constraints) | Boundary value: `track_count` = 998 | Accepted | Passed (reported) |
| [TC-DB-11](#tc-db-05-to-15--integrity-constraints) | Boundary value: `track_count` = 999 | Accepted | Passed |
| [TC-DB-12](#tc-db-05-to-15--integrity-constraints) | Boundary value: `track_count` = 1000 | Rejected | Passed (reported) |
| [TC-DB-13](#tc-db-05-to-15--integrity-constraints) | UNIQUE: duplicate usage | Rejected | Passed (reported) |
| [TC-DB-14](#tc-db-05-to-15--integrity-constraints) | PRIMARY KEY: duplicate client identifier | Rejected | Passed (reported) |
| [TC-DB-15](#tc-db-05-to-15--integrity-constraints) | FOREIGN KEY: request linked to a missing client | Rejected | Passed (reported) |

**How to read the statuses**
- **Passed**: Mélina reported a result as expected, and the stored data confirms it (read-only check by Claude Code, 2026-12-31).
- **Passed (reported)**: Mélina reported a result as expected during her manual run. No screenshot, output or exact error message was kept, so the result cannot be proven afterwards.

## 1. Context

The MUSIC questionnaire collects the information needed to prepare a quote for a music project. Its answers will be stored in a SQLite database of six tables. During the manual campaign, the Python questionnaire was not connected to this database, so the answers were inserted with SQL scripts.

## 2. Objectives

- Check that the schema can store complete and realistic questionnaire answers.
- Check that each value is stored in the right table and column.
- Check that each record is linked to the right client and request.
- Check that the integrity constraints reject invalid data.

## 3. Scope

| Level | What is checked | Status |
| --- | --- | --- |
| **Database checks (this campaign)** | Data inserted directly in SQL, then read back with `SELECT` queries | Initial campaign completed |
| **Python / SQLite integration tests** | Answers entered in the Python questionnaire, converted and saved by the program, then checked in the database | Outside this campaign. Started after it: see [section 11](#11-automation-and-integration) |

A passed test here shows that the database can store the data. It does not show that the Python program saves it correctly.

Out of scope: the questionnaire interface, input validation in Python, the website.

## 4. Test basis

- Functional specification: [`music-questionnaire.md`](../specifications/music-questionnaire.md), version 0.2, rules MUS-05 to MUS-28 and section 8 bis (SQLite storage).
- Database structure: [`schema.sql`](../../database/schema.sql).

## 5. Environment and tools

| Item | Detail |
| --- | --- |
| Test database | `database/meily-lab-test.db` (local, ignored by Git) |
| Main database | `database/meily-lab.db`, not used for the tests |
| SQLite | 3.45.1 |
| Editor | Visual Studio Code 1.151.1 |
| Extension | SQLite (`alexcvzz.vscode-sqlite`) 0.14.1 |
| System | Ubuntu 24.04.5 LTS |

| File | Use |
| --- | --- |
| [`schema.sql`](../../database/schema.sql) | Database structure |
| [`test_music_request.sql`](../../database/test_music_request.sql) | Positive scenarios: TC-DB-01 to 04 |
| [`test_music_constraints.sql`](../../database/test_music_constraints.sql) | Constraint tests: TC-DB-05 to 15 |
| [`test_queries.sql`](../../database/test_queries.sql) | Queries to read and check the data. The old write statements are commented out: see [Replay precautions](#replay-precautions) |

## 6. Preconditions and test data

**Preconditions**
1. The six tables of `schema.sql` exist in the test database.
2. `meily-lab-test.db` is the database selected in the extension.
3. For the positive scenarios: their identifiers are not used yet.
4. For the constraint tests: the four positive scenarios are recorded.

**Test data** (fictional people)

| | Alice Martin | Paul Dupont | Clara Bernard | David Moreau |
| --- | --- | --- | --- | --- |
| Client / request identifiers | 1 / 1 | 2 / 2 | 3 / 3 | 4 / 4 |
| Email | alice@example.com | paul@example.com | clara@example.com | david@example.com |
| Organisation | Studio Horizon | None | Studio Nova | Studio Atlas |
| Project type | Multiple tracks | Single track | Not sure yet | Multiple tracks |
| Activities | Pilates, Cardio | One, without a name | One, without a name | Relaxation, Meditation |
| Volume | Per activity: 10 tracks / 7200 s (2 h) | 1 track of 222 s (3 min 42 s) | None | Overall: 10800 s (3 h) |
| Usages | Physical venues, Digital content | Personal use | Advertising, Events | Digital content |
| Licence duration | 1 year | One-time use | Custom: 18 months | 6 months |
| Service | Recurring deliveries, monthly | One-time delivery | To be discussed | Recurring deliveries, every 3 months |

## 7. Test cases

### TC-DB-01 — Alice Martin, Multiple tracks

**Objective:** store a request with several activities, a volume per activity, several usages and recurring deliveries.

**References:** MUS-05, MUS-06, MUS-09, MUS-11, MUS-13 to MUS-17, MUS-21 to MUS-28.

**Steps**
1. Insert the client, the request and the MUSIC answers in the test database.
2. Read each table with `SELECT` queries.
3. Compare the stored values with the scenario data.

**Expected results**

| Table | Expected |
| --- | --- |
| `clients` | Alice Martin, alice@example.com, Studio Horizon |
| `requests` | One Music request linked to client 1, status `New request`, `is_read` = 0 |
| `music_requests` | Multiple tracks, Volume per activity, 1 year, exclusivity No, Recurring deliveries, Monthly, Expand my existing library, Around March, 300 EUR Per delivery |
| `music_activities` | Pilates: Ambient, 10 tracks. Cardio: Electronic, 7200 seconds |
| `music_usages` | Physical venues: 1 location. Digital content: monetised (1) |
| `music_usage_channels` | Social media and Website, linked to Digital content |

**Observed result:** Mélina checked the data manually in the different tables and found it consistent with the expected results.

**Status:** Passed (2026-12-30)

**Read-only check (Claude Code, 2026-12-31):** the stored data matches the scenario, except the Pilates `track_count`: 999 instead of 10. This came from the boundary value tests, not from this scenario. Mélina restored it the same day. See [Checks after the campaign](#checks-after-the-campaign).

**Note:** Alice was recorded before the scenario file was completed with the client and the request. Whether Mélina has replayed the current version: Not documented.

### TC-DB-02 — Paul Dupont, Single track

**Objective:** store a simple request with one track, a specific duration and personal use.

**References:** MUS-05 to MUS-07, MUS-15, MUS-20 to MUS-23, MUS-28.

**Steps**
1. Open the file containing the scenario and select `meily-lab-test.db` (Use Database). On 2026-12-30 it was a separate file, `test_music_request_paul.sql`. The scenario is now in `test_music_request.sql`.
2. Run the scenario.
3. Read the final control query: database used, client name, project type.
4. Read each table and compare the stored values with the scenario data.

**Expected and observed results**

| Table | Expected | Stored data (read-only check, 2026-12-31) |
| --- | --- | --- |
| Final control query | `meily-lab-test.db`, Paul Dupont, Single track | As expected (observed by Mélina, 2026-12-30) |
| `clients` | Paul Dupont, paul@example.com, organisation NULL | As expected |
| `requests` | One Music request linked to client 2, status `New request`, `is_read` = 0 | As expected |
| `music_requests` | Personal music project, Single track, 1 track, 222 seconds, Specific duration, One-time use, exclusivity No, One-time delivery. Other columns NULL | As expected |
| `music_activities` | One activity: Cinematic, specific requirements No. Other optional columns NULL | As expected |
| `music_usages` | One usage: Personal use. Other optional columns NULL | As expected |
| `music_usage_channels` | No row for this request | As expected |

**Execution history (2026-12-30)**

| Run | Result |
| --- | --- |
| First attempt, original file | No data recorded, no explicit error: see [INC-01](#8-incident-inc-01--scenario-silently-ignored-by-the-sqlite-extension) |
| Second attempt, separate file | Only `PRAGMA foreign_keys = ON;` displayed, no data recorded |
| Third attempt, after the workaround | Recorded, control query as expected |

**Observed result:** Mélina reported the scenario as compliant.

**Status:** Passed (2026-12-31)

### TC-DB-03 — Clara Bernard, Not sure yet

**Objective:** store an undecided project with advertising, an event and a custom licence duration.

**References:** MUS-05, MUS-06, MUS-08, MUS-15, MUS-18, MUS-19, MUS-21 to MUS-23, MUS-28.

**Steps:** run the scenario, read each table, compare the stored values with the scenario data.

| Table | Expected | Stored data (read-only check, 2026-12-31) |
| --- | --- | --- |
| `clients` | Clara Bernard, clara@example.com, Studio Nova | As expected |
| `requests` | One Music request linked to client 3, status `New request`, `is_read` = 0 | As expected |
| `music_requests` | Not sure yet, Custom duration, 18 months, exclusivity and service To be discussed. No volume, no budget | As expected |
| `music_activities` | One activity: Atmospheric electronic, specific requirements Yes, Instrumental only | As expected |
| `music_usages` | Advertising. Events: Corporate event, One-time | As expected |
| `music_usage_channels` | Online advertising, linked to Advertising. No channel for Events | As expected |

**Observed result:** Mélina reported the scenario as compliant.

**Status:** Passed (2026-12-31)

### TC-DB-04 — David Moreau, Overall volume

**Objective:** store several activities sharing one overall volume, with recurring deliveries.

**References:** MUS-05, MUS-06, MUS-09, MUS-11, MUS-12, MUS-14, MUS-15, MUS-17, MUS-21 to MUS-25, MUS-27, MUS-28.

**Steps:** run the scenario, read each table, compare the stored values with the scenario data.

| Table | Expected | Stored data (read-only check, 2026-12-31) |
| --- | --- | --- |
| `clients` | David Moreau, david@example.com, Studio Atlas | As expected |
| `requests` | One Music request linked to client 4, status `New request`, `is_read` = 0 | As expected |
| `music_requests` | Multiple tracks, Overall volume, Total duration, 10800 seconds, 6 months, exclusivity Yes, Recurring deliveries, Every 3 months, Replace my entire library, 450 EUR Whole project | As expected |
| `music_activities` | Relaxation: Ambient, requirements No. Meditation: Acoustic, Not sure yet. No volume per activity | As expected |
| `music_usages` | Digital content, not monetised (0) | As expected |
| `music_usage_channels` | Podcasts | As expected |

**Observed result:** Mélina reported the scenario as compliant.

**Status:** Passed (2026-12-31)

### TC-DB-05 to 15 — Integrity constraints

**Objective:** check that the database rejects invalid data and accepts the valid values at the limits.

**Steps:** run one block of `test_music_constraints.sql`, note whether it is accepted or rejected, then run the control `SELECT`.

**Boundary values:** the schema accepts a `track_count` from 1 to 999. This gives three equivalence classes: below 1 (invalid), 1 to 999 (valid), above 999 (invalid). The three-value analysis tests each limit and its two neighbours: 0, 1, 2 and 998, 999, 1000. Tests run on Alice's Pilates activity (`activity_id` = 1).

| Test case | Data | Constraint | Expected | Result reported by Mélina | State of the test database afterwards (read-only) |
| --- | --- | --- | --- | --- | --- |
| TC-DB-05 | Client 999 without `full_name` | NOT NULL | Rejected | As expected | No client 999 |
| TC-DB-06 | Request 999, category `Photography` | CHECK | Rejected | As expected | No request 999 |
| TC-DB-07 | `track_count` = 0 | CHECK | Rejected | As expected | No trace available |
| TC-DB-08 | `track_count` = 1 | CHECK | Accepted | As expected | No trace available (overwritten) |
| TC-DB-09 | `track_count` = 2 | CHECK | Accepted | As expected | No trace available (overwritten) |
| TC-DB-10 | `track_count` = 998 | CHECK | Accepted | As expected | No trace available (overwritten) |
| TC-DB-11 | `track_count` = 999 | CHECK | Accepted | As expected | 999 is stored: accepted |
| TC-DB-12 | `track_count` = 1000 | CHECK | Rejected | As expected | 1000 is not stored |
| TC-DB-13 | Second `Digital content` usage for request 1 | UNIQUE | Rejected | As expected | Only one `Digital content` usage |
| TC-DB-14 | Thomas Martin with `client_id` 1 | PRIMARY KEY | Rejected | As expected | Client 1 is still Alice Martin |
| TC-DB-15 | Request 1001 linked to client 999 | FOREIGN KEY | Rejected | As expected | No request 1001 |

For a rejected test, the absence of the row is consistent with the rejection, but does not prove that the test was run.

**Exact error messages seen by Mélina:** Not documented.

**Status:** Passed, as reported on 2026-12-31. Only TC-DB-11 is directly confirmed by the stored data.

### Checks after the campaign

Read-only checks by Claude Code on 2026-12-31.

| Check | Result |
| --- | --- |
| Alice's initial data restored | First check: no, Pilates `track_count` was 999 instead of 10. Second check, after Mélina's correction: yes, the value is 10 |
| Main database without fictional data | Confirmed: the six tables of `meily-lab.db` are empty |
| Integrity of the test database | `integrity_check`: ok. `foreign_key_check`: no orphan record |
| Structure of both databases | Same as `schema.sql` (one trailing space differs in the main database, no effect) |

**Restoration:** Mélina ran this query on the test database. Claude Code had detected the difference and provided the query.

```sql
UPDATE music_activities SET track_count = 10 WHERE activity_id = 1;
```

### Replay precautions

**`test_queries.sql`**: contained four old write statements. They were commented out on 2026-12-31, at Mélina's request, to avoid running them by accident. Only `SELECT` queries remain active. Do not uncomment these statements:

| Statement | Effect if replayed |
| --- | --- |
| `INSERT` Alice without an identifier | Creates a duplicate Alice each time |
| `DELETE` clients 2 and 3 | **Dangerous.** With foreign keys off, deletes Paul and Clara and leaves their requests without a client. With foreign keys on, rejected |
| `UPDATE` Alice's organisation | No change on the current data |
| `INSERT` a request for client 1 | Creates an extra request each time |

**`test_music_constraints.sql`**: run one block at a time. The extension stops at the first error, and these tests cause errors on purpose. For TC-DB-15, run the `PRAGMA` and the `INSERT` together: without the `PRAGMA`, the invalid request is accepted.

**`test_music_request.sql`**: run it as a whole only on an empty test database. If Alice already exists, the extension stops at her scenario and the next ones are not run. Its first comments still describe a file with a single scenario.

## 8. Incident INC-01 — Scenario silently ignored by the SQLite extension

**Type:** test tool issue. No defect was found in the database schema or in the scenario data.

**Status:** Workaround applied and confirmed. The extension itself is not fixed.

**Impact:** a scenario can look executed although nothing was recorded, which can lead to a wrong test conclusion.

**Severity:** to be assessed by Mélina.

**Expected behaviour:** the extension runs every statement of the file, or displays an error.

**Observed behaviour:** only the `PRAGMA` statement ran. Paul was missing from the database and no explicit error was displayed.

**Steps to reproduce**
1. Create a SQL file containing `PRAGMA foreign_keys = ON;`, then `BEGIN;`, one or more `INSERT` statements and `COMMIT;`.
2. Select a test database and run the whole file with `Ctrl+Shift+Q`.
3. Read the target table: the inserted data is missing.

**Investigation**
1. Mélina noticed that Paul was missing and reported that no explicit error was displayed.
2. Claude ran Paul's SQL block alone on a copy of the test database, with the `sqlite3` command. It worked, so the SQL was valid.
3. Claude first suspected a selection that stopped before `COMMIT;`. **This hypothesis was wrong.** Its first simulation skipped the step where the extension splits the file into statements.
4. Mélina ran the separate file and reported that only the `PRAGMA` was displayed. This observation redirected the investigation.
5. Claude read the extension's code, reproduced the same result on a copy, then identified the cause.

**Root cause:** before running a file, the extension splits it into statements. When it reads `BEGIN`, it stops treating `;` as the end of a statement until it finds `END` or `TRANSACTION`. With `BEGIN;` alone, it never finds the end, and everything after the `PRAGMA` is dropped without a message.

**Workaround:** write `BEGIN TRANSACTION;` instead of `BEGIN;`. Both mean the same thing in SQLite.

**Other measures**
- One file per scenario, always run as a whole (2026-12-30). On 2026-12-31, Mélina grouped the positive scenarios in one file; `BEGIN TRANSACTION;` is kept in each block.
- Fixed identifiers, so that a second run is rejected instead of creating duplicates.
- A final control query showing the database used and the recorded request.

**Validation**
- Claude, on copies: both scenarios were recorded, and a second run was rejected with a `UNIQUE` error and no duplicate.
- Mélina, on the test database: Paul's scenario was recorded and the control query displayed the expected line.

**Not documented:** the exact text selected during the first attempt, and the method used to insert Alice's data.

## 9. Coverage limits and next steps

This initial campaign is **not** an exhaustive validation of the business rules, and **not** a Python / SQLite integration test.

**Not covered**
- Each type of constraint was tested on one example, not on every column that uses it. The boundary values were tested on `music_activities` only, not on `music_requests`.
- Rules that the schema does not enforce, such as the conditional questions of the specification.
- Several allowed values, including `Other` usages, `Other` delivery frequency and currencies other than EUR.
- Updating and deleting complete requests.
- Python / SQLite integration.

**Points to watch**
- SQLite only checks foreign keys if `PRAGMA foreign_keys = ON;` is active for the current connection.
- The maximum of 999 tracks was an open question during the manual campaign. Mélina confirmed it as a business rule later on 2026-12-31.
- For the next campaign, keep the exact output of each test as evidence.

**Next step:** see [Automation and integration](#11-automation-and-integration).

## 10. Contributions

**Mélina**
- Ran the scenarios on the test database.
- Checked Alice's data manually.
- Integrated, ran and checked the SQL instructions in VS Code. Reported the 15 test cases as expected.
- Adapted the queries of the constraint tests.
- Corrected the filters of the check queries, after understanding the difference between `request_id` and `usage_id`.
- Restored Alice's data after the boundary value tests.
- Identified the six boundary values of `track_count` on her own.
- Grouped the positive scenarios in one file and organised the four SQL files.
- Detected the missing data for Paul and reported the observation that led to the root cause.
- Confirmed the workaround on the test database.
- Defined the content and the limits of this document.

**ChatGPT**
- Proposed the initial SQL of the four scenarios (Alice, Paul, Clara, David) and the SQL queries.
- Supported the design of the constraint test cases.

**Claude Code**
- Investigated the incident, identified the root cause and proposed the workaround.
- Split the scenarios into two files, completed Alice's file and added the control queries.
- Ran technical checks on temporary copies. They do not count as executed test cases.
- Drafted this document, including the expected results taken from the scenario files and the schema.
- On 2026-12-31: compared the stored data with the scenarios in read-only mode, and replayed the original constraint file and `test_queries.sql` on temporary copies.
- On 2026-12-31: reworked `test_music_constraints.sql`. The original file only contained the value 1000; the blocks for the six values, the `ROLLBACK` and the comments were added after Mélina's manual run.
- On 2026-12-31: commented out the old write statements in `test_queries.sql`.

**Related Git commit:** not committed yet.

## 11. Automation and integration

Added on 2026-12-31, after the manual campaign. Code and test design by Claude Code, delegated by Mélina.

```bash
python3 -m unittest discover -s tests -v
```

| File | Content | Result |
| --- | --- | --- |
| [`test_music_database.py`](../../tests/test_music_database.py) | The 15 test cases of this campaign, one test each, plus one automated-only test: unique client email | 16 passed |
| [`test_music_storage.py`](../../tests/test_music_storage.py) | Python / SQLite integration: conversion, transaction, client reuse, complete simulated runs | 13 passed |

- Each test creates its own database, in memory or in a temporary folder. No project database is opened.
- For rejected data, the tests check the type of constraint that caused the error.
- Claude Code weakened the schema in memory, one rule at a time (10 variants): each change made at least one of the 15 tests fail.
- Claude Code also ran the real program with prepared answers on a copy of the main database. The request was recorded as expected.

**Limits:** the automated tests do not replace a manual run of the questionnaire. Mélina has not tested the integration yet.

**Schema changes:** the `budget_currency_details` column and the unique index `clients_email_unique` were added to `schema.sql` and to the empty main database, with Mélina's agreement. The index replaces the initial choice, which allowed several clients with the same email. The manual test database `meily-lab-test.db` was not changed.
