# Pod in CrashLoopBackOff

A container starts, exits, and Kubernetes starts it again. The pod status stays CrashLoopBackOff.

## What you check first

Read the last logs with `kubectl logs <pod> --previous` if the current container has already restarted. Then `kubectl describe pod <pod>` and look at the last State, the Exit Code, and the Events.

## Usual causes

The process inside the image exits. Typical reasons are a bad command, a missing required environment variable, or a failing readiness probe that is unrelated to the crash itself. A crash is not the same thing as ImagePullBackOff.

## What not to do

Do not delete the Deployment to "clear" the crash. Fix the process, then let the ReplicaSet roll the pods. Deleting random pods hides the evidence.
