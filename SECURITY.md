# Security policy

## Project status

TaxaPIR is a research/engineering prototype. It has not undergone an independent security audit and must not be treated as a production-ready secure classification service.

The plaintext development API in `server/app.py` exposes `/dev/bucket/{index}` and reveals the requested bucket index. It is for local development only. Do not expose it to a network.

The HintlessPIR integration is intended to protect the selected database record under the protocol's assumptions. It does not hide client IP addresses, timing, request counts, message sizes, or other network metadata. The current cryptographic parameters are based on upstream example/test parameters and have not been independently reviewed for production use.

## Reporting a vulnerability

Please do not report security-sensitive issues in a public GitHub issue.

Use GitHub's private vulnerability reporting / Security Advisory feature for this repository if it is enabled. Otherwise, contact the repository maintainer privately through their GitHub profile and include:
- the affected component and revision;
- a description of the issue and potential impact;
- steps to reproduce, where safe;
- any suggested mitigation.

Please allow the maintainer a reasonable opportunity to investigate before public disclosure.
