# Reader Integration Review

Independent review against the actual Worker contract caught two incompatibilities before deployment: the hosted facts store uses a dictionary of games, while the first reader assumed an array; and genesis is revision 0, while the first reader rejected revisions below1. Both were corrected and explicit cases added. Completed-score observations are also explicitly excluded from the next-game selector: absence of a completed flag is not proof of an upcoming game.

The final reader suite passes21 assertions using actual browser-compatible WebCrypto, raw-response checksums, persistent-cache integrity, official-field consistency, rollback rejection, foreign-origin rejection and executed service-worker event handlers. These are local JavaScript contracts. The actual Chromium/service-worker browser suite was prepared but could not launch because the installed Chromium wrapper lacks its binary. The official Playwright distribution download returned403/400; retries were stopped and no alternate route was used. Installed Android, foreground behavior through a real PWA, public caching and mobile rendering therefore remain unaccepted.

The controlled browser test is retained for a functioning approved browser host. This limitation is an explicit release gate, not grounds to lower acceptance criteria.
