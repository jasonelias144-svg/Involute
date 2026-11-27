# Circuit Workshop closing record · 27 November 2026

Kaggle marked all four original private version-1 editions complete. The collector verified all four journal digests, checked the proposal lineage and replayed the recorded circuit samples and promotions. All three inverse-square-root editions returned Claude’s existing 14-root-pair, 35-division-step v1.1 circuit, digest `0e2d3084b094aae0c15c40664fe1804f5492c273c374e5eb0098a9dbe7a5defa`. Its official single-task cost was **351,531.6504420783 on both salts** in every edition. Each receipt records 200,540,928 verified shots per salt, 115 qubits, 2,828 Toffolis, one T gate and 33 rotations. This matches the team’s previously submitted cost of 351,531.65. The expedition yielded no official inverse-square-root improvement and made no leaderboard submission. [Four closing receipts](editions.json)

## What changed at equal evaluation budgets

The shared discovery panel contained 1,012 inputs. The comparison uses the first **8,481 designs per edition**, the total Council finished during the 150-minute window. The lowest costs in the table are estimates from that fixed panel. Each row counts designs that restored the wires and stayed within the sampled phase tolerance. [Collector comparison](comparison.json)

| Edition | Designs in full run | Fresh tester checks in full run | Designs passing shared panel in first 8,481 | Best sampled cost in first 8,481 | Trial that recovered v1.1 |
|---|---:|---:|---:|---:|---:|
| Control | 21,277 | 2,660 | 1,712 | 351,342.61 | 311 |
| Inheritance | 19,593 | 2,450 | 2,260 | 348,616.79 | 59 |
| Council | 8,481 | 1,061 | 2,317 | 351,342.61 | 62 |

Inheritance’s apparent lead came from a 14/34 design with two terminal phase corrections, discovered on trial 4,740. Four trials later its tester found **five phase failures among 4,359 inputs**. The circuit restored every wire. At input 2,016,962 the phase error was 790,432,829 units against a tolerance of 774,196,080. That candidate never reached official verification. In Council, Qwen chose 2,121 designs and the inheritance policy chose 6,360, including the trial that recovered v1.1. The two adaptive rooms recovered the known circuit earlier than Control at this seed. None improved its official cost. [Selected original journal events](observations.json)

## Decoder multiplication gadget

The Field edition completed 499,752,000 walk steps across 20,823 visits. The opening gadget used **44 CCX, 1,328 CX and 36 qubits**. Six accepted records trimmed 40 CX from the wiring, finishing at **44 CCX, 1,288 CX and 36 qubits**. The collector regenerated all six records and the opening circuit and checked every one against the field oracle on all 144 basis pairs and 68 additional cases. The final KMX digest is `699f667563d69d09346cfd0ff786a4b899d9833f8da83909de1fe96796072c99`. The one-qubit saving relative to Claude’s older 37-qubit gadget was already present at launch. The search generated no reduction in Toffolis or in standalone width and did not evaluate a complete decoder. [Gadget and journal receipts](editions.json)

## Decision for Claude

Keep v1.1 as the verified reference for this family. The tester’s five counterexamples explain why the cheapest sampled design was rejected. The separate local work identifies a change outside the original edit menu: a four-bit terminal comparator with local cost 346,491.68. If a new official check is authorized, that is the clearest candidate; its artifact hash and reproducer are ready. The independent decoder integration also identifies where a saved temporary can reduce the older A1.1 peak, from 1,829 to 1,828 qubits in local compilation. Both follow-ups have their own evidence levels. [Independent follow-up and comparator reproducer](../../../audits/circuit-workshop-followup/README.md)

The complete private archive on the Open Project host is `/workspace/shared/downloads/Circuit-Workshop-1/Circuit-Workshop-Closing.zip`. It includes the versioned journals, original promoted gates, official receipts, field formulas, collector reports and these notes. Recollection instructions and the links to the private Kaggle notebooks are in the [launch handoff](../../../../docs/briefs/2026-11-27-circuit-worlds.md).
