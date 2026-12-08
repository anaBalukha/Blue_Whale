# December 8 live provider diagnostics

Remote workflow:
https://github.com/anaBalukha/Blue_Whale/actions/runs/47950890977

Tested main commit: 4597e93.

Observed results:

- API secret configuration: passed.
- Live embedding index construction: passed.
- Golden evaluation: interrupted by ProviderUnavailable.
- Evidence artifact upload: passed.

Local diagnostics:

1. Answer model: baidu/ernie-5.5-flash-preview:free.
   Structured-output request returned HTTP 404.

2. Candidate replacement: liquid/lfm-3-1.7b:free.
   First request was interrupted by the operator while
   waiting for a response.

3. Second Liquid request returned HTTP 429.

The independent judge request was not reached.

The precise reason for the 404 and the scope of the
429 rate limit were not established.

No successful live benchmark is claimed from these
attempts. Existing completed live evaluation reports
and remote offline green/red evidence remain valid.

Decision: stop additional live requests and complete
the remaining offline course requirements.
