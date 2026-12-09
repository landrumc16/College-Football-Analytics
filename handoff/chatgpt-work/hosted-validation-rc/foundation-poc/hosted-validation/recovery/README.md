# Recovery validation

See Recovery-Validation-Report.md for scope and limits. The original failed experiment is retained in prior-failure. Sequential mode deliberately reproduces its connection-order deadlock; concurrent mode fixes it under unchanged file/IP restrictions and exact model/hash comparisons.

Minimal backup pilot: Synthetic-Only-Recovery-Pilot.zip is secret-free synthetic fixtures/public owner code only. It requires no encryption key or owner key-management task. Verify with the included standard-library script. It is not a real private-data or provider/account-loss backup.

Optional owner_envelope.py provides a public-recipient-only encryptor for a separately chosen future private-data workflow. No real persistent key exists, and this optional tool is not required for the current proof. Self-tests use ephemeral in-memory keys. Never supply private key/passphrase through chat, cloud environment or command argument.

Omit runs/*/runtime and synthetic-restored from delivery. Keep compact receipts, logs, source and the small synthetic ZIP. No external uploads are performed by these commands.
