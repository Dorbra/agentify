# Ingress certificate expired

Clients see a TLS error. The certificate notAfter date is in the past. Browsers say the certificate has expired.

## What you check first

Find which certificate the ingress is serving and its notAfter date. If cert-manager issued it, describe the Certificate and the CertificateRequest. An expired certificate is not a CrashLoopBackOff of the app container.

## Usual causes

The issuer could not renew, a DNS challenge failed, or someone pinned a static secret and nobody rotated it.

## What not to do

Do not disable TLS verification in the client to "unblock" users. Renew the certificate.
