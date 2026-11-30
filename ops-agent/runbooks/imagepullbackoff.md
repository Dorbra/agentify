# Pod in ImagePullBackOff

Kubernetes cannot pull the container image. The pod never starts. This is not CrashLoopBackOff: there is no process exit yet, because the image is not on the node.

## What you check first

`kubectl describe pod <pod>` and read the Events. Look for the image name, the tag, and whether the error is manifest unknown, unauthorized, or a registry timeout.

## Usual causes

The tag does not exist, the node cannot reach the registry, or imagePullSecrets is missing. A typo in the image field of the Deployment is enough.

## What not to do

Do not raise the replica count. More pods will all fail to pull the same image.
