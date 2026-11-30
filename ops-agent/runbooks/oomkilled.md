# Container OOMKilled

The kernel killed the container because it exceeded its memory limit. Describe the pod and look for Reason: OOMKilled and Exit Code 137.

## What you check first

Compare the container memory limit with the process high-water mark. A limit that is lower than the app needs will OOMKilled it under load even when the node has free memory.

## Usual causes

A memory limit set too low, a leak, or a cache that grows without a bound. Node memory pressure is a different runbook: that one evicts pods, it does not necessarily mark the container OOMKilled.

## What not to do

Do not remove the memory limit to make the alert go away. Set a limit the process can live inside, or fix the leak.
