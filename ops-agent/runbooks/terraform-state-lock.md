# Terraform state lock

`terraform plan` or `terraform apply` fails because the state lock is already held. The error mentions the lock id and who acquired it.

## What you check first

Confirm a real apply is running. Look at the lock id in the error. In a CI system, check whether another job for the same state key is still in progress.

## How you clear it

Only after you know the holder is dead: `terraform force-unlock <LOCK_ID>`. Unlocking a live apply can corrupt state. Prefer waiting for the holder.

## What not to do

Do not delete the state file. Do not copy state to your laptop. The lock is a safety lock, not an error to skip.
