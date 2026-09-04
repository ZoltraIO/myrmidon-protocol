# INC-B — Cache team report (filed 04:12)

**Claim:** The 02:11 cache config deploy (higher TTL, stampede guard rotated
off for the migration) triggered a miss storm at 02:12 that exhausted the DB
pool by 02:13. Everything downstream — including auth rejections — is a
symptom of DB starvation, not a cause.

**Evidence cited:** E-01, E-02, E-05, E-06.
