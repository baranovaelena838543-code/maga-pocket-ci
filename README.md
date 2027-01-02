# MAGA Pocket CI • 0.3.0

Compare JUnit XML reports by test identity before merging changes. Built with Python 3.10+ and the standard library. No network service required.

[Public benchmark and download](https://maga-pocket-ci.v010nd1a.chatgpt.site) · [Try a pilot and report feedback](https://github.com/baranovaelena838543-code/maga-pocket-ci/issues/new?template=feedback.md)

## Try it locally

    python -B -m unittest
    python -B review.py before.xml after.xml
    python -B review.py before.xml after.xml --details --gate

Both synthetic runs have two failures. The diff catches a new login regression, a persistent cache failure, a recovered export test, a skipped checkout test and a missing search test. The last command intentionally exits 1.

## Using real reports

Generate two complete reports with the same test selection, platform, runner and configuration. For example, in each trusted pytest checkout run python -m pytest --junitxml=report.xml and save the two files separately. Compare the baseline first and candidate second. No checkout or execution of the project is needed for review.py itself.

    python -B review.py base.xml candidate.xml --gate > changes.json

Exit 1 with --gate for passed tests that fail, other newly observed failures, tests now skipped or missing IDs. Exit 2 for invalid inputs. Otherwise exit 0. Preserve the runner's own exit code separately. Existing failures do not block this differential check. A new failure can reflect an environment change. The report cannot establish cause.

Reports must be UTF-8 JUnit XML up to 8 MiB each, with unique classname/name pairs. Separate matrix jobs and retries. Renames appear as missing and added. Only testcase elements are compared. Excess suite error or failure counts invalidate a report. Flaky retry extensions are unsupported. Use trusted reports. Test names can contain private parameters. Local --details uses Pocket to shorten the first 64 KiB of each failure to at most 480 UTF-8 bytes. Secret filtering is incomplete. Inspect before sharing. 

## По-русски

Запусти из папки проекта вторую команду из раздела Try it locally. В JSON regressions показывает новые падения ранее успешных тестов, still_failing — повторные падения, recovered — исправленные, missing — исчезнувшие, now_skipped — пропущенные. Сравнивай полные отчёты одного окружения. Переименование выглядит как удаление и добавление. Для проверки собственных файлов замени before.xml и after.xml путями к отчётам. Флаг --gate возвращает код 1 при новых падениях, исчезновении или пропуске ранее выполнявшихся тестов. Перед публикацией проверь имена тестов и выдержки на наличие личных данных.

## Pilot

Start with read-only comparisons. Record the two revisions, runner, expected changes, mislabeled tests and time to identify failures. Ask maintainers for permission before publishing results. Include synthetic regression tests for parser fixes.

## GitHub Action

On a trusted runner with Bash and Python 3.10+, check out this repository at the workspace root and run these steps after generating both reports. In other projects replace ./ with baranovaelena838543-code/maga-pocket-ci@COMMIT_SHA using the full reviewed commit SHA, and set both report paths. Never run an untrusted pull request checkout with elevated permissions.

```yaml
- uses: actions/setup-python@v5
  with:
    python-version: '3.12'
- uses: ./
  id: pocket
  with:
    baseline: before.xml
    current: after.xml
    gate: 'false'
```

The example posts counts to the job summary. Outputs are regressions, missing and blocked. Remove gate to enforce the check. Input errors still fail in advisory mode. The upstream test runner must remain authoritative.

## Pilot invitation

Try one pair of reports in advisory mode and share any mismatch via the pilot feedback issue template. Use invented case names. See [measurements](RESULTS.md) for what we have verified locally.

## Optional MAGA DEV module

[MAGA DEV Focus 1.26.0](maga-focus/README.md) provides offline triage of redacted findings, API catalog filtering and static HTML checks. It is separate from the JUnit comparison action.
