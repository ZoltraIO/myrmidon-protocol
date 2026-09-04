# INC-A — Auth team report (filed 03:05, FIRST)

**Claim:** The token service caused the outage. At 02:15 our dashboards lit up:
token rejections spiked 40x. Checkout calls auth on every request, so when
auth started rejecting, checkout died. Root cause is in the token validator —
likely a bad key rotation.

**Evidence cited:** E-03 only.
