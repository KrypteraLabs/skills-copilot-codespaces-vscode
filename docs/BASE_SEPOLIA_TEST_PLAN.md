# Base Sepolia testing plan

## Safety objective

Validate read-only monitoring and risk classification on chain ID `84532`
without deploying a contract, signing or submitting a transaction, moving
funds, connecting a wallet, or changing any account. Use only a human-approved
RPC endpoint and public test addresses/contracts authorized for observation.
Do not use secrets in RPC URLs or logs.

## Preconditions

- [ ] Maintainer explicitly approves dependency setup and the external RPC
  connection for this test.
- [ ] Use a dedicated test configuration; do not reuse production endpoints.
- [ ] Obtain an operator-approved, read-only Base Sepolia RPC endpoint through
  local environment configuration.
- [ ] Prepare known public fixture addresses and expected block/transaction
  references from an approved source. Do not generate activity by signing or
  submitting transactions.
- [ ] Confirm latest dependency/security audit results and tests before RPC use.
- [ ] Confirm logs and test output do not expose endpoint credentials.

## Test phases

### A. Offline checks

- Run unit tests with mocked `eth.chain_id`, blocks, transactions, and logs.
- Verify an incorrect chain ID fails closed.
- Verify ERC-20 `Transfer`/`Approval`, `ApprovalForAll`,
  `OwnershipTransferred`, and recognized proxy upgrade topics are matched only
  for configured public wallets/contracts.
- Verify retries, rate limits, large-value thresholds, duplicate observations,
  shallow reorganization rollback, and finality labels.
- Verify all threat rules distinguish observed facts from suspected risk.
- Verify unapproved threat-intelligence source records are ignored.
- Verify AI input injection rejection, sensitive-field redaction, and offline
  analysis without a provider.

### B. Read-only endpoint smoke test

- Configure only `BASE_SEPOLIA_RPC_URL` and approved public watch addresses.
- Construct the monitor explicitly and verify RPC chain ID `84532`.
- Read a recent safe block and confirm block number/hash and response shape.
- Verify the monitor emits no wallet, signing, or transaction-submission calls.
- Stop the test if the endpoint reports a different chain, returns inconsistent
  block data, exceeds rate limits, or exposes credentials in diagnostics.

### C. Fixture-based event validation

- Compare monitored event topics and transaction references against approved
  public explorer/RPC evidence.
- Confirm wallet/contract filters, event deduplication, and report evidence
  references.
- Test reorganization behavior offline with mocked alternate parent/block hashes.
  Do not attempt to induce or manipulate a live-chain reorganization.
- Record false positives, missed events, RPC provider limitations, and the
  exact test block ranges.

## Acceptance criteria

- Chain identity is confirmed before any scan.
- Tests issue read-only requests only and no transaction or signing methods are
  called.
- Duplicate and replaced-branch observations do not remain in current in-memory
  findings.
- Confirmed-depth status is never assigned to a block that has not passed the
  configured confirmation-depth threshold.
- Reports identify the network, transaction/block reference, rule, evidence,
  confidence, and defensive action.
- Test operator records endpoint provider, test time, reviewed block range, and
  result without publishing credential-bearing configuration.

## Not included

Live payment tests, AI provider calls, wallet interactions, contract deployment,
transaction submission, mainnet testing, and production rollout.
