# Node DiskPressure

The node condition DiskPressure is True. Kubernetes evicts pods to free disk. This is node pressure, not a container OOMKilled.

## What you check first

`kubectl describe node <node>` and look at Conditions. Then find what filled the disk: container logs, emptyDir volumes, or images. DiskPressure and MemoryPressure are different conditions.

## Usual causes

Logs without rotation, an emptyDir that grew, or images that were never garbage-collected.

## What not to do

Do not cordon every node. Cordon the one that is under pressure, free disk, and confirm the condition returns to False.
