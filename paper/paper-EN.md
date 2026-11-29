# TCP Recovery Is Not Data Recovery

LEGACY VERIFIED · REANALYZED · NEW EXECUTION

## 1. Research question

When may an operator use a reading again? In the delayed-ready fixture the client reported a TCP connection after 69 ms and a usable publication after 1,774 ms. The endpoint changes the answer by 1.705 s.

## 2. Related work

Modbus V1.1b3 defines the read transaction. Identifying an exchange across two processes also requires ordering evidence, as in Lamport’s treatment of events. A transport peer and a transaction ID carry no measurement timestamp.

## 3. Existing evidence

The six original 101→102 trials average 0.801 s with a one-second fixed retry and 5.810 s with 2/6 s stepped retry, three trials per arm. A separate 999-pair archive comparison found 1.010828 s for fixed two seconds minus fixed 250 ms. These contrasts involve different timers.

## 4. Hypotheses

H1.1 Can the protocol handler become ready after TCP? H1.2 Can a valid response contain expired data? H1.3 Can TCP-only recovery create a false green interval? H1.4 Can the layered monitor detect this false recovery?

## 5. Acceptance and rejection criteria

H1.1 One witnessed positive gap in a delayed-ready control supports the existence claim. If none occurs in the test set, it remains unresolved. H1.2 Require a syntactically valid FC03 with expired source age. All fresh responses in the stale control would contradict the predicted treatment effect. H1.3 Measure positive displayed uptime before the first valid reading. Zero in the positive-control scenario falsifies that local prediction. H1.4 Accept a complete valid chain and withdraw on expiry, epoch change or contract failure. A false accept refutes the tested implementation.

## 6. Experimental design

The design combines a delayed-ready socket-byte trace, a separate stale-data control under Node.js and cohort ledgers. A complete transaction is the positive control. Deleted requests, duplicate publications and reordered logs challenge the observer.

## 7. Environment

A Linux host runs a real loopback TCP client and a separate FC03 server process on a common monotonic clock. TCP success is a user-space observation of connect completion. The actual ACK and a full Node-RED runtime were outside the observation boundary.

## 8. Measurement protocol

From the final service reopening, time the first client-observed connect, valid PDU, validated publication and third consecutive validated publication. For the fourth endpoint only the span of the three readings is capped at 500 ms. An idle client must still expire its last value.

## 9. Raw evidence

Evidence comes from the original timing archive, the readiness socket trace, standalone Node.js events and the revision cohort logs. Archived server reply records were logged after drain. New traces pair a pre-write emit marker with independently received bytes. A pre-write marker alone cannot establish delivery.

Event | Measured interval
--- | ---
Original fixed 1 s · 3 runs | 0.801 s mean
Original stepped 2/6 s · 3 runs | 5.810 s mean
Delayed-ready · first TCP / first fresh | 0.069 / 1.774 s
Standalone stale · false green / no fresh since reopen | 0.904 / 1.151 s

## 10. Statistical analysis

The standalone stale-data control rejected six readings. A TCP-only dashboard replay remained falsely green for 0.904 s. Time from reopening to the first usable sample was 1.151 s. These durations describe a witnessed episode; they do not estimate field incidence.

## 11. Mathematical interpretation

The monitor retains transport and protocol state, source epoch, contract validity and sample birth time. Successful validation emits DATA VALIDATED. Availability is evaluated when the clock advances, including without any new message. Reboot, contract failure, expiry and disconnect have distinct transitions.

## 12. Alternative explanations

In 418 of 688 archived cohort logs at least one publication lacks a complete time-ordered witness. All 2,406 ambiguous links have matching server bytes logged later. Completion of drain and scheduling in separate processes can produce that ordering. The ambiguity belongs to the evidence.

## 13. Hypothesis verdict

H1.1 SUPPORTED · H1.2 SUPPORTED · H1.3 SUPPORTED · H1.4 SUPPORTED

## 14. Independent checks within the study

The original verifier accepted all four damaged archive controls. Accepting disputed links or instead waiting for the next fully witnessed reading brackets mean Group First at 0.3333–0.3364 s for fixed and 0.8334–0.8465 s for adaptive. These sensitivity bounds preserve the ordering and have no confidence-level interpretation.

## 15. Limitations

Completeness is conditional on the two supplied ledgers and their recorded row counts. A loss before both accounting points is unobservable. Correlated serialization errors and a downstream HMI that latches a stale value remain possible.

## 16. Practical implications

An acceptance test should specify when the operator may rely on the reading, who establishes ground truth and when it expires. Report the four milestones and false-green duration. Preserve a connection incarnation, transaction ID and one consumable request/response witness per publication.

## 17. Reproduction guide

python3 verification/prior_claims.py && python3 verification/archive_check.py && python3 verification/sensitivity.py

## 18. Open question

An external HMI may retain a different state after disconnect. Measuring that state transition in the selected runtime is an open integration question.

[Modbus Organization · protocol and TCP/IP guides](https://www.modbus.org/modbus-specifications)
[Lamport · Time, Clocks, and the Ordering of Events](https://www.microsoft.com/en-us/research/publication/time-clocks-ordering-events-distributed-system/)
