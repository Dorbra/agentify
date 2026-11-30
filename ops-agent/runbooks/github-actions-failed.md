# GitHub Actions run failed

A workflow run finished with conclusion failure. The badge is red. Read the failing job log before you rerun.

## What you check first

Open the run URL. Identify the failed job and the first error line, not the last one. Cancelled is not the same conclusion as failure.

## Usual causes

A test failed, a required check timed out, or an action could not download a dependency. A red main branch is a fact from the API, not something to guess from the pull request title.

## What not to do

Do not rerun failed jobs in a loop without reading the log. Reruns hide a flaky test instead of fixing it.
