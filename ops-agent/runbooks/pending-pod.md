# Pod stuck Pending

The pod is Pending when the scheduler has not bound it to a node.

## What you check first

`kubectl describe pod <pod>` and read the Events. The scheduler writes the reason there: insufficient cpu, insufficient memory, untolerated taint, or a PVC that is not bound.

## Usual causes

The requests are larger than any node, a node selector matches nothing, or a taint has no matching toleration. Pending is not a crash. There are no container logs yet.

## What not to do

Do not restart the Deployment until the event says why the pod cannot be scheduled.
