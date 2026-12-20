# Symbolic Math Lab: Scientific and Engineering Working Draft

**Version 0.5 (draft) · 5 December 2026 · Rigene Project · Roberto De Biase**

Repository: https://github.com/rigeneproject/symbolic_math_lab

This is a living document. It is updated at every development of the project and always describes the state of the repository at the version stated above. Section 2 explains how to update it.

## 1. Abstract

Symbolic Math Lab is a staged experimental programme that starts from a neural network written as spreadsheet formulas and moves, one falsifiable experiment at a time, towards a symbolic search system whose search strategy adapts. Each stage has a test that can fail, a reference to compare against, and thresholds fixed before execution.

Five stages exist so far. A 2-4-1 network trained with spreadsheet formulas learns XOR (Phase 0). A 2-16-16-1 network meets pre-set error thresholds on one of five two-variable functions and fails outside the data domain (Phase A). Exhaustive symbolic search over exact primitives recovers all five functions exactly, on problems that are expressible in the search grammar (Phase B). In a preregistered experiment, a 13-number cost vector evolved over training problems recovers more test functions than the initial vector, exhaustive search and a cost-matched random search on the training distribution, with no advantage on a shifted distribution and a break-even point of about 5,700 problems (Phase C). An independent Python implementation reproduces every recovery outcome of Phase C and exposed a defect in duplicate detection that did not change any conclusion. A per-problem regulation mechanism with potential, adaptive threshold and refractory period now has an engine, a second implementation that agrees with it on 540 of 540 development runs, parameters tuned and frozen on a development set, and a draft preregistration; it has not been run on the test problems (Phase D). A further stage that adapts the learning strategy itself is only a proposal (Phase E).

None of these results demonstrates general mathematical discovery, AGI or ASI.

## 2. Document status and how to update it

### 2.1 Change log

| Version | Date | Changes |
| --- | --- | --- |
| 0.1 | 2026-12-05 | First draft. Covers Phases 0, A, B, C, the Python verification of Phase C and the Phase D mechanism specification. |
| 0.2 | 2026-12-05 | Phase D specification revised to 0.3: distinct shapes defined by normalised signature, presence as a class fraction, system-level false-spike control, base threshold raised from 3 to 4, six tuning configurations declared. Added the Phase E proposal (meta-adaptation of the learning strategy). |
| 0.5 | 2026-12-05 | Phase D protocol draft 0.2: primary test moved to a new 240-problem confirmation set from the shifted distribution (pending approval); hypotheses, exclusions, missing-result rules and a specification-code-protocol concordance table added; second runner check on Phase C training problems disclosed. Notes on biological inspiration, shortcuts and efficiency added as candidate ideas outside the work sequence (`docs/NOTE_ISPIRAZIONE_BIOLOGICA.md`). |
| 0.4 | 2026-12-05 | Phase D: specification 0.4 (four clarifications), round-based engine with exact duplicate keys, 19 integration tests, Python cross-check, tuning of six configurations on the development set, parameters frozen (T2), typed genome v0, draft preregistration PREREG-ESML-D1. No test problem used. |
| 0.3 | 2026-12-05 | Work sequence fixed in `ROADMAP.md`: recursive self-improvement scheduled in two modes (Phase E, parametric; Phase G, structural), with a multi-agent phase F in between and a typed genome schema started alongside the Phase D engine. Research direction stated separately from results. |

### 2.2 Update rules

1. Add a row to the change log and raise the version in the title line.
2. Describe a result only after the run exists in the repository. Mark planned work as planned.
3. Give every claim one of the evidence tags of Section 2.3.
4. Never rewrite the description of a frozen experiment. Corrections go into an erratum subsection, as in Section 11.
5. Add every new source to Section 15 with its verification status.
6. Rebuild the PDF with `python3 docs/build_pdf.py` and commit both files together.

### 2.3 Evidence tags

| Tag | Meaning | What it supports |
| --- | --- | --- |
| RUN | Executed; code and outputs are in the repository | The stated numbers, under the stated settings |
| PREREG | Executed under a protocol frozen and hashed before the runs | The preregistered conclusions, within the stated scope |
| XIMPL | Reproduced by a second implementation | That the result does not depend on one code base |
| SPEC | Specified and unit-tested, not run as an experiment | Nothing about performance |
| DEV | Run on a development set used to choose parameters | Engineering decisions only; estimates are optimistic and are not results |
| LIT | Published literature | Reasons for a design choice |
| PLAN | Proposal | Nothing, until it is run with predictions written beforehand |

## 3. Scope and claims discipline

The project question is narrow: which mechanisms measurably improve the recovery of mathematical functions from data, at what cost, and where does the improvement stop?

Three levels are kept distinct throughout:

- **Spreadsheet**: an inspectable computational substrate.
- **Agent**: a functional unit with inputs, state, a transformation, outputs, adaptive parameters and an activation condition.
- **Neural network**: one possible internal mechanism of an agent, not the only one.

Rules applied to every stage:

- Thresholds, seeds, budgets and the statistical analysis are fixed before the run.
- Every treatment is compared with a reference and, where learning is involved, with a cost-matched random control.
- Costs include the cost of learning.
- A decreasing training loss is never reported as success.
- Negative results are reported with the same prominence as positive ones.

## 4. Background and related work

**Neural function approximation.** Feed-forward networks with one hidden layer can approximate continuous functions on compact sets [1, 2]. The theorem states existence of weights; it says nothing about learnability, error size or behaviour outside the training domain. Phases 0 and A use backpropagation [3], Xavier initialisation [4] and Adam [5].

**Symbolic regression.** Searching the space of expressions for one that fits data goes back to genetic programming [6] and was popularised for scientific law discovery by Schmidt and Lipson [7]. Later systems combine search with neural fitting and physical priors [8] or with multi-population evolution and constant optimisation [9]. SRBench provides a common benchmark and shows that exact recovery degrades with noise [10]. Phase B is deliberately simpler than these systems: exhaustive bottom-up enumeration with exact primitives and no noise.

**Enumerative synthesis and learned search order.** Bottom-up enumeration with pruning of observationally equivalent candidates is a standard technique in program synthesis [11, 12]. DreamCoder learns both a library and a neural search policy from solved problems [13]. Phase C learns only a per-symbol cost vector, the smallest instance of a learned search prior.

**Model selection.** Phase B scores formulas with a two-part description length in the spirit of MDL [14].

**Evolutionary search and its controls.** Phase C uses a (1+lambda) evolution strategy [15]. Random search is a strong baseline for low-dimensional configuration problems [16], which is why Phase C includes a cost-matched random control.

**Statistics and preregistration.** Paired sign-flip permutation tests [17], the Holm correction [18] and the bootstrap [19] are used as stated in each protocol. Preregistration separates prediction from postdiction [20].

**Distribution shift.** A model adapted to one data distribution can lose its advantage on another [21]. Phase C measures this directly with a second test set.

**Spiking and event-driven computation.** Spiking neuron models add accumulation, threshold and refractory dynamics to artificial neurons [22]. SpikingBrain applies adaptive spiking neurons, linear attention and, in its larger variant, mixture-of-experts to large language models, reporting performance comparable to Transformer baselines with high activation sparsity [23, 24]. Phase D transfers only the principle of selective activation; it does not reproduce that architecture.

**Spreadsheets as a substrate.** A small language model has been executed inside a spreadsheet for teaching purposes [25]. The present project uses the spreadsheet only in Phase 0.

## 5. System overview

```mermaid
flowchart LR
  G[Problem generator] --> D[Data: 200 points in the unit square]
  D --> S[Search engine]
  P[Exact primitives] --> S
  C[Cost vector: genome] --> S
  S --> V[Verifier: equivalence on independent points]
  V --> R[Results and cost ledger]
  T[Training problems] --> E[Evolution or random search]
  E --> C
  R --> ST[Preregistered statistics]
```

| Component | Role | Introduced in |
| --- | --- | --- |
| Problem generator | Draws random formulas from the grammar and samples data | Phase C |
| Primitives | Variables x1, x2; constants 2, pi; unary sqrt, abs, sin, cos, square; binary plus, minus, times, divide | Phase B |
| Search engine | Enumerates formulas bottom-up, discards duplicates, stops at an exact fit or at the budget | Phase B, extended in C |
| Genome | 13 integer costs in 1..4, one per symbol; sets the exploration order | Phase C |
| Verifier | Judges a found formula on points the search never saw | Phase B |
| Cost ledger | Counts formulas evaluated, including learning | Phase C |
| Regulator | Adjusts costs during the search of one problem | Phase D, engine built, tuned on development problems, test run pending |

## 6. Common methods

**Random numbers.** All randomness comes from the mulberry32 generator [26] with seeds stated in each protocol. Identical seeds give identical runs.

**Data.** Each problem has 200 points drawn uniformly in [0,1] x [0,1], without noise. The first 24 points are *probe points*: they are used to compare candidates cheaply. A candidate that is exact on the probes is confirmed on all 200 points.

**Duplicate detection.** Two candidates whose values on the 24 probe points agree after rounding to 1e-7 count as one function; only the first is kept.

**Cost unit.** One *formula evaluated* is one candidate formula built and computed on the probe points, including candidates then discarded. The count is deterministic and machine-independent. Wall-clock time is secondary.

**Recovery levels (Phase C onwards).**

| Level | Definition | Role |
| --- | --- | --- |
| In-domain functional recovery | The found formula equals the generating one on 2,000 independent points in the unit square, within 1e-9 relative | Primary |
| Extended-domain equivalence | The same on 2,000 points in [-3,3] x [-3,3] where the generating formula is defined | Secondary |
| Syntactic recovery | Identical formula up to the order of operands of sums and products | Secondary |

Equivalence is numerical, not a symbolic proof.

**Freezing.** A protocol is frozen by writing SHA-256 hashes of the protocol text and of every source file into a JSON record. The runner refuses to start if any hash differs.

## 7. Phase 0: a neural network in a spreadsheet [RUN, XIMPL]

**Question.** Can a neural network be trained using spreadsheet formulas only?

**Design.** A 2-4-1 network with sigmoid activations and binary cross-entropy loss, 17 weights. One spreadsheet row holds one step of full-batch gradient descent: weights, forward pass for the four XOR samples, loss, hand-derived gradients. Each row reads its weights from the previous row, which avoids circular references. Initial weights are fixed values, so the sheet is reproducible. Learning rate 1; 1,000 steps; about 55,000 formulas.

**Result.** Loss falls from 0.7639 to 0.0115. Outputs for the four inputs are 0.009, 0.988, 0.989 and 0.013. A NumPy implementation of the same network matches the sheet on all 1,001 steps to 5e-14. First-layer gradients match finite differences to 7e-11.

**Limits.** Formulas were recalculated with LibreOffice, not Excel. The network represents one function of two bounded inputs at a time.

**Files.** `fase_0_rete_xor/`.

## 8. Phase A: learning continuous functions [RUN, XIMPL]

**Question.** Does a 2-16-16-1 network learn five two-variable functions well enough to meet error thresholds fixed in advance, and does it generalise beyond the training domain?

**Protocol.**

| Item | Value |
| --- | --- |
| Functions | `(x1+x2)/2`; `x1*x2`; `sqrt((x1^2+x2^2)/2)`; `abs(x1-x2)`; `sin(pi*x1*x2)` |
| Training data | 200 random points in the unit square, seeded |
| Test data | 41 x 41 grid on the unit square, never used for training |
| Out-of-domain data | 41 x 41 grid on [-0.5,1.5] squared, points outside the unit square only |
| Network | tanh hidden units, linear output, mean squared error, 337 weights |
| Optimiser | Full-batch Adam, 3,000 steps, learning rate 0.01 decaying linearly to zero |
| Baselines | 2-4-1 network (17 weights), linear least squares (3 coefficients) |
| Thresholds | Test RMSE at most 5% of the function's standard deviation on the test grid; maximum absolute error at most 5% of its range |
| Capability rule | Both thresholds met with all three seeds |

**Results for the 2-16-16-1 network, test RMSE / maximum error per seed.**

| Function | RMSE threshold | Seed 1 | Seed 2 | Seed 3 | Seeds passed |
| --- | --- | --- | --- | --- | --- |
| Normalised sum | 0.0105 | 0.0037 / 0.020 | 0.0026 / 0.014 | 0.0033 / 0.016 | 3 of 3 |
| Product | 0.0113 | 0.0077 / 0.059 | 0.0050 / 0.033 | 0.0088 / 0.051 | 1 of 3 |
| Quadratic mean | 0.0103 | 0.0127 / 0.045 | 0.0059 / 0.036 | 0.0069 / 0.066 | 1 of 3 |
| Absolute difference | 0.0121 | 0.0262 / 0.099 | 0.0112 / 0.065 | 0.0158 / 0.094 | 0 of 3 |
| Sine of product | 0.0170 | 0.0147 / 0.141 | 0.0148 / 0.168 | 0.0152 / 0.120 | 0 of 3 |

The maximum-error threshold is 0.05 for every function.

**Findings.**

- Only the normalised sum is verified, and for that function linear regression is exact, so the network is unnecessary.
- Failures are mostly on the maximum error, not on the mean error.
- Outside the unit square the RMSE rises from 0.004 to 0.029 on the sum and to 0.20-0.32 on the other four functions (seed 1).

**Declared deviation.** Learning-rate decay was added after a first test run showed that constant-rate Adam sometimes ended on a loss spike, which also made JavaScript and Python disagree. The change was confirmed on separate validation points. Thresholds were never changed.

**Cross-check.** A Python implementation gives the same RMSE and maximum error on all functions and both networks (seed 1).

**Files.** `fase_a_math_lab/`.

## 9. Phase B: exhaustive symbolic regression [RUN]

**Question.** Given exact primitives, does exhaustive search recover the five functions of Phase A exactly, including outside the data domain?

**Method.** Formulas are enumerated by increasing node count, up to 8 nodes or 1.5 million distinct formulas, with duplicate detection on 24 probe points. Power is restricted to squaring and the only constants are 2 and pi.

The score of a formula f with n nodes on N = 200 points is

`J(f) = (N/2) * log2(MSE + eps^2) + n * log2(13)` bits, with eps = 1e-9.

Each node costs log2(13) bits because the alphabet has 13 symbols; there is no free trade-off parameter. The search stops at the first formula with MSE at most eps^2, since no longer formula can have a lower J.

**Results, three seeds each.**

| Function | Formula found | Nodes | Seeds recovered |
| --- | --- | --- | --- |
| Normalised sum | `(x1 + x2) / 2` | 5 | 3 of 3 |
| Product | `x1 * x2` | 3 | 3 of 3 |
| Quadratic mean | `sqrt((x1^2 + x2^2) / 2)` | 8 | 3 of 3 |
| Absolute difference | `abs(x1 - x2)` | 4 | 3 of 3 |
| Sine of product | `sin(x1 * x2 * pi)` | 6 | 3 of 3 |

Errors are zero or of order 1e-15 on the test grid, outside the domain and on 2,000 verification points in [-3,3] squared. The quadratic mean is the most expensive: 1.18 million formulas tried, about 1.2 s in Chrome.

**Limits.** The targets are expressible in the grammar within 8 nodes and the data are noise-free. The experiment shows that the search and the criterion work, not a general discovery ability. One control formula outside the five, cos(x1) - x2, was recovered.

**Files.** `fase_b_symbolic_math_lab/`.

## 10. Phase C: evolved search priorities [PREREG, XIMPL]

Protocol: `fase_c_esml/PREREG_ESML_C1.md`. Record: `fase_c_esml/prereg_esml_c1.json`, frozen 2026-12-05T14:39:57Z, `prereg_sha256 = 2e081864df5430003b0b82697f4a26bd2734491ebfc31f28635391bb2e072925`. No deviations were recorded.

### 10.1 Question

Does evolving a vector of symbol priorities improve the efficiency of formula search compared with the initial strategy, with exhaustive search, and with a random selection of vectors at the same learning cost, on a defined distribution of problems?

The discriminating comparison is against the random control. Beating the first two shows adaptation to the problem distribution; only beating the third shows an advantage specific to evolution.

### 10.2 Design

**Genome and engine.** The genome assigns an integer cost in 1..4 to each of the 13 symbols. The cost of a formula is the sum of its symbol costs. The engine enumerates formulas by increasing total cost. With equal costs the order is by node count, so the uniform genome coincides with exhaustive search. The genome changes the order of exploration; it adds or removes no formula.

**Problems.** Random formulas of 5 to 11 nodes from the grammar, with non-uniform symbol frequencies. Three sets of 60 problems: training, IID test (same frequencies) and shifted test (nearly reversed frequencies). No test function coincides with a training function.

**Arms.**

| Arm | System | Learning |
| --- | --- | --- |
| A | Guided engine, initial genome (all costs 2) | None |
| B | Exhaustive search of Phase B, separate code | None |
| C | Guided engine, evolved genome; 5 runs | (1+6) evolution, 30 generations |
| D | Guided engine, best of random genomes; 5 runs | Uniform random search at the learning cost of the paired C run |

**Budgets.** 200,000 formulas per problem at test; 20,000 per problem during learning.

**Analysis.** The statistical unit is the test problem (60 per set). The score of C and D on a problem is the fraction of their five runs that recover it. Three paired sign-flip permutation tests on the IID set (C against A, B and D), two-sided, 100,000 permutations, Holm correction, alpha 0.05.

### 10.3 Results

**In-domain functional recoveries, out of 60.**

| Arm | IID test | Shifted test | Mean inference cost, IID |
| --- | --- | --- | --- |
| A, initial genome | 31 | 37 | 105,963 |
| B, exhaustive | 32 | 37 | 105,582 |
| C, evolved (runs: 39, 40, 43, 43, 42) | 41.4 | 35.0 | 81,299 |
| D, random (runs: 37, 25, 38, 36, 37) | 34.6 | 35.6 | 100,136 |

**Preregistered tests, IID set.**

| Comparison | Mean score difference | p | Holm-corrected p | Outcome |
| --- | --- | --- | --- | --- |
| C vs A | +0.173 | 0.0005 | 0.0010 | won by C |
| C vs B | +0.157 | 0.0011 | 0.0011 | won by C |
| C vs D | +0.113 | 0.00003 | 0.00009 | won by C |

On the shifted set the differences are -0.033, -0.033 and -0.010, none significant.

**Preregistered reading.** Advantage specific to evolution on this benchmark.

**Other recovery levels, IID set.** Extended-domain equivalence: A 27, B 28, C 36.8, D 30.4. Syntactic recovery: A 10, B 10, C 14.4, D 11.8.

**Genomes.** Evolved: 2123243322314, 1122242431212, 2123343431313, 2123343421312, 2233343421312 (symbol order: x1, x2, 2, pi, sqrt, abs, sin, cos, square, plus, minus, times, divide). They make plus and times cheap and abs and cos expensive, mirroring the generator's frequencies, which the genome never receives.

**Costs, in formulas evaluated.**

| Quantity | Value |
| --- | --- |
| Learning cost, C (mean of 5 runs) | 140,469,382 |
| Learning cost, D (mean of 5 runs) | 140,948,414 |
| Total on 60 IID problems, A | 6,357,772 |
| Total on 60 IID problems, C including learning | 145,347,304 |
| Break-even of C against A | about 5,700 problems |
| Break-even of D against A | about 24,200 problems |

**Predictions written before the runs.** C beats A and B on IID: confirmed. C vs D: declared uncertain; C won, exceeding its paired D run in 5 of 5 runs. Smaller advantage on the shifted set: confirmed, the advantage disappears. A and B agree except near the budget boundary: confirmed, 1 differing problem of 120. Few syntactic recoveries in all arms: confirmed.

### 10.4 Interpretation and limits

- The system learned a distribution of symbol priorities, not a general mathematical strategy.
- The advantage does not transfer to a shifted distribution.
- In formulas evaluated, learning costs about 23 times the work of solving 60 problems with the initial genome.
- The random control samples genomes uniformly; a stronger local random control could reduce the gap.
- Five runs support inference over problems for these runs, not over the evolutionary procedure in general.
- Problems are generated by the same grammar the search uses, and data are noise-free.

## 11. Independent verification of Phase C and erratum [XIMPL]

Report: `fase_c_esml/verifica_python/REPORT_VERIFICA_PYTHON.md`.

**Method.** The Phase C engine, problem generator, judge, evolution and random search were rewritten in Python from the protocol rules, with a different code structure: block evaluation with NumPy, exact dictionary keys for duplicates, trees as tuples.

| Check | Result |
| --- | --- |
| Generated problems | 180 of 180 formulas identical |
| Recovery outcome and found formula | identical in 1,440 of 1,440 test cells |
| Formulas evaluated per cell | identical in 1,437 cells; +1, +4, +5 in three cells of arm A |
| Evolution, 5 runs | identical genome, per-generation history and cost |
| Random search, 5 runs | same selected genome; learning cost higher by 1 to 24 formulas in about 140 million |

**Defect found.** In the JavaScript guided engine, duplicates are recognised by a 64-bit code of the rounded probe values. For constant-valued formulas this code collides often: 43,576 collisions among 2 million distinct random constants. At candidate 23,399 of one IID problem, `cos(pi / sin(sqrt(pi)))` was discarded as a duplicate of `sin(sqrt(sqrt(2 + pi)))`, which has a different value. On the 60 IID problems with the uniform genome, 780 of 7.6 million kept formulas would have been wrongly discarded, all of them constants. Arm B uses a different code and matches Python in 120 of 120 cells.

**Consequence.** The coverage guarantee stated in the protocol, that costs do not alter the set of admissible formulas, did not hold for some constant sub-formulas in arms A, C and D. The automated check for it compared the engine with itself and could not detect the problem.

**Effect on registered results.** No recovery outcome changes. Counts differ in 3 cells by at most 5 formulas. All preregistered conclusions stand.

**Decision.** Phase C files remain frozen. The Phase D engine will use exact keys. The Python comparison and a collision test on constants become standing checks.

**Limit.** Both implementations share one author and one rule set; this verification finds implementation errors, not errors common to the rules.

## 12. Phase D: per-problem regulation [SPEC, DEV, XIMPL]

Specification: `fase_d_regolazione/SPEC_REGOLAZIONE_D.md`, version 0.5. Draft protocol: `fase_d_regolazione/PREREG_ESML_D1.md` (draft 0.2), not frozen. The mechanism has been run only on development problems. No number in this section is an experimental result.

**Hypothesis to be tested.** Dynamic regulation of symbol costs, driven only by evidence available during the search of a single problem, improves recovery on the shifted distribution relative to the initial genome, while remaining competitive with the evolved genome on the IID distribution.

**Search in rounds.** The 200,000-formula budget is split into rounds of 10,000, 20,000 and 40,000 formulas followed by the remaining 130,000. Each round restarts with the current costs; re-explored formulas are counted again.

**Distinct shapes.** A candidate's *signature* is its vector of probe values normalised to zero mean and unit standard deviation, with a canonical sign, rounded to 1e-6. Candidates with the same signature have the same shape: they are affine transforms of one another, possibly with opposite sign. Equal score, equal shape and equal formula are three different notions; only the second defines a class.

**Evidence.** Candidates are ranked by the absolute Pearson correlation with the target on the probe points. The presence of a symbol in a shape is the fraction of that shape's formulas that contain it. With p_top the mean presence over the 50 best shapes, and p_all and v_all the mean and variance of presence over all shapes of the round:

`e_i = (p_top - p_all) / sqrt(v_all / 50)`

If v_all is zero the evidence is zero. If a round yields fewer than 50 shapes, the number of shapes replaces 50 both in the mean and in the denominator, and the evidence is then zero. Under random selection e_i has mean 0 and standard deviation about 1; this is an approximation, because the best shapes are drawn without replacement from a finite population and symbols are not independent. The control that matters is the system-level simulation below.

**Dynamics.** Per symbol: cost c_i, potential u_i, threshold theta_i, refractory counter r_i.

1. `u_i <- alpha * u_i + beta * e_i`
2. If r_i > 0, no spike and r_i decreases by one. Otherwise an excitatory spike when u_i >= theta_i lowers the cost by 1, an inhibitory spike when u_i <= -theta_i raises it by 1; after a spike u_i is reset and r_i is set to R.
3. `theta_i <- theta_0 + gamma * (theta_i - theta_0) + delta * |spike_i|`

Reference values: alpha 0.5, beta 1, theta_0 4, gamma 0.5, delta 4, R 1. Values frozen after tuning: the same, with theta_0 and delta equal to 5.

**System-level null control.** With 13 symbols and three updates per problem, a per-symbol false-spike rate is not the relevant quantity. In a null simulation where the best shapes are drawn at random, the share of problems with at least one spurious spike is:

| Base threshold | Problems with a spurious spike |
| --- | --- |
| 3.0 | 21.4% |
| 3.5 | 6.8% |
| 4.0 | 1.8% |
| 4.5 | 0.7% |

The limit fixed before the calculation was 5%. The threshold of draft 0.2 (3.0) fails it; the base threshold is now 4, the lowest value on a 0.5 grid that meets it. This is a design calculation on simulated data, not tuning on problems.

**Tests.** 19 tests pass. They cover the dynamics, signatures, class presence, zero-variance symbols, determinism, permutation equivariance and the system-level null control, including a test that the null control fails for threshold 3.

**Information boundary.** The mechanism uses only the problem's data and the candidates of its own search, never the generating formula or the generator's frequencies.

**Decisions taken.** Arms A, C, E (treatment) and F (shuffled-evidence control, 5 seeds, per-problem score equal to the fraction of seeds that recover it). Non-inferiority margin of 0.05 against the evolved genomes on IID, about 29% of their advantage over A. Combined and ablation arms deferred to a later experiment. Results of A and C are imported from Phase C; their run times are re-measured separately. Parameters are tuned on a development set of 60 problems from a third distribution with uniform symbol frequencies, choosing among six declared configurations by recoveries, then by formulas evaluated.

### 12.1 Engine, cross-check and tuning [DEV, XIMPL]

**Engine.** `src/engine_d.js` enumerates formulas in the Phase C order but detects duplicates by exact comparison of rounded probe values, so the false duplicates of the Phase C engine cannot occur. With fixed costs it matches the Phase C engine on 19 of the first 20 training problems; on the remaining one the counts are 193,123 (Phase C) and 193,128 (Phase D), and the exact-key Python engine gives 193,128.

**Integration tests.** 20 tests pass: budget never exceeded, round sizes, accounting of re-explored formulas, stop on solution, one update per completed non-final round, costs within 1 to 4 and changed only by spikes, determinism, no duplicate kept, evidence dependent on probe points only, properties of the F permutation, identity of the first round of E and F, agreement with Python, typed genome, frozen parameters, and refusal to load test problems without a frozen preregistration.

**Second implementation.** A Python rewrite from the specification agrees with the JavaScript engine on recovery, formulas evaluated, final costs, spikes and every per-round quantity in 540 of 540 development runs (fixed costs, six configurations, two shuffled-evidence runs). Both implementations have the same author and specification: the comparison excludes programming errors, not design errors.

**Control F, fixed rule.** One fixed-point-free permutation per problem and seed, generated by a documented seeded procedure and reused for all updates of that problem.

**Tuning on the development set** (60 problems, uniform symbol frequencies, disjoint from all Phase C sets).

| Configuration | Recoveries of 60 | Mean formulas | Mean spikes | Null control, problems with a spurious spike |
| --- | --- | --- | --- | --- |
| A, fixed costs | 27 | 119,162 | 0 | n/a |
| T1 reference | 29 | 116,683 | 4.52 | 1.82% |
| T2 threshold 5 | 31 | 110,555 | 3.15 | 0.10% |
| T3 no persistence | 31 | 115,746 | 3.37 | 0.85% |
| T4 k = 100 | 30 | 110,955 | 5.75 | 1.68% |
| T5 two updates | 31 | 110,772 | 3.48 | 1.10% |
| T6 shorter rounds | 31 | 114,956 | 4.60 | 1.82% |

The pre-declared rule (most recoveries, then fewest formulas, then lowest index) selects T2. Parameters are frozen in `parametri_congelati.json` as a typed genome with hash `b07a3fcd...f569`.

**What the development numbers do and do not show.**

- T2 recovers 5 problems that fixed costs miss and misses 1 that fixed costs recover. With the planned test this gives p = 0.22, and T2 is the best of six configurations on the same problems. It is not evidence of an advantage.
- On the 26 problems recovered by both, regulation evaluates more formulas than fixed costs (581,479 against 491,846): re-exploration has a cost.
- Shuffled evidence (5 seeds) recovers about 20.5 problems, below fixed costs. Misassigned evidence harms the search, so beating F shows that the symbol-evidence association matters, not that regulation helps.
- Regulation takes about three times the run time of fixed costs. No efficiency claim is allowed when formulas and time move in opposite directions.
- Spikes on real problems are far more frequent than in the null simulation, so the signal is not noise. Whether it is useful is the question of the test.

**Typed genome v0.** `src/genoma.js` defines a schema for the adjustable parameters only (13 costs, regulation parameters, round sizes), with validation, canonical serialisation, hashing, and a version register in which a change is promoted only with an externally supplied verification outcome and can always be rolled back. Verifier, tolerances, budget, problem sets, thresholds and analysis are outside the schema.

**Statistical power and confirmation set, pending approval.** With 60 binary outcomes the primary test detects only large effects: 5 against 1 is not significant. The draft protocol therefore moves the primary test to a confirmation set of 240 new problems from the Phase C shifted distribution (seed 2026120701, disjoint from the training, IID, shifted and development sets, SHA-256 `dc4d12ee...bc36`). Its purpose is an independent confirmation with adequate power on that distribution, not a test of generalisation to other distributions. The 60 shifted Phase C problems become a descriptive secondary analysis. No search has been run on the confirmation set.

**Second runner check, disclosed.** After adding the confirmation set, the test runner was exercised once on the 60 Phase C training problems in place of all test sets: fixed costs 28, regulation 35, shuffled evidence about 21, evolved genomes (trained on these problems) 34.8. E-only against A-only: 8 against 1, uncorrected p = 0.039. This is one look at 60 problems of another distribution, made to check the code; no parameter or analysis changed afterwards. It is recorded in the protocol because it changed the stated expectation for the primary hypothesis from about 15% to about 50%.

**Order of work.** Done: clarifications, engine, tests, cross-check, tuning, parameter freeze, draft protocol. Pending approval: freezing of the preregistration. Not authorised yet: the single run on the Phase C problems.

**Predictions recorded before the engine existed.** E vs A on the shifted set: uncertain, leaning to no advantage, because E spends 35% of the budget before using its final costs and spikes will be rare at threshold 4. E beats F. Non-inferiority to C on IID is not met. Refractory period and adaptive threshold matter little with three updates per problem. The prediction that spikes would be rare was wrong on development problems. The predictions that bind the test are in the draft protocol: E against A uncertain (about 50% chance of a win), E against F won (about 97%), non-inferiority to C on IID not met (about 5%).

### 12.2 Proposed follow-up: meta-adaptation of the learning strategy [PLAN]

Proposal: `fase_e_meta/PROPOSTA_FASE_E.md`. No code exists.

A request to add recursive self-improvement was examined. The decision is to pursue it after Phase D, restricted to two adaptive levels under a fixed top level: the search strategy (13 costs), the learning procedure that adapts it, and a self-adaptive rule that adapts the parameters of that procedure (mutation probability, offspring count, number of training problems per evaluation, training budget per problem). The verifier, the problem generator, the protocol, the budget and the promotion rule stay outside the adaptation space.

The measurable question is whether the system can learn at lower cost, since the cost of learning is the weak point measured in Phase C. Candidates are promoted only on fresh validation problems never used before. Arms: fixed procedure, procedure tuned once, self-adapted procedure, randomly changed procedure at equal budget. The discriminating comparison is self-adaptation against one-time tuning.

Recorded expectation: one-time tuning captures most of the gain and self-adaptation adds little. A third level is considered only if that expectation is refuted, because the number of observations available to each level falls by about an order of magnitude.

Rewriting of agent topology, Hebbian routing, sparsity rewards and gates based on invariant identities were examined and not adopted: no agent topology exists yet, and such gates show that a system is not broken, not that it has improved.

## 13. Engineering and reproducibility

### 13.1 Repository layout

| Path | Content |
| --- | --- |
| `fase_0_rete_xor/` | Spreadsheet and browser page |
| `fase_a_math_lab/` | Self-contained page and results |
| `fase_b_symbolic_math_lab/` | Self-contained page and results |
| `fase_c_esml/` | Frozen protocol, sources, runner, outputs, report page |
| `fase_c_esml/verifica_python/` | Python reimplementation, comparison tools, report |
| `fase_d_regolazione/` | Mechanism specification, module, tests, threshold calculation |
| `fase_e_meta/` | Proposal for meta-adaptation of the learning strategy |
| `docs/` | This document, its PDF and the build script |
| `ROADMAP.md` | Research direction and work sequence |

### 13.2 Environments used

| Component | Version |
| --- | --- |
| Node.js | v22.23.5 |
| Browser checks | headless Chrome 158 |
| Python | 3 with NumPy 2.2.6 |
| Spreadsheet recalculation | LibreOffice |

### 13.3 Commands

```
cd fase_c_esml
node test_c.js                 # engine checks
node run_c.js report           # recompute statistics from archived outputs
cd verifica_python
python3 esml_check.py prova A 2222222222222 py_test_A.json
python3 confronta.py ../out risultati verifica.json
cd ../../fase_d_regolazione
node test_regolazione.js       # mechanism, 19 tests
node test_engine_d.js          # engine integration, 19 tests
node run_d.js sviluppo         # tuning on the development set
cd verifica_python && python3 confronta_d.py
```

A full rerun of Phase C takes about 7.5 CPU-minutes in Node. The Python learning runs take about 8 minutes each.

### 13.4 Engineering notes

- **Line endings.** `.gitattributes` disables conversion, because the runner verifies file hashes.
- **Node performance.** Loading sources with `eval` made variable access about 13 times slower; sources are loaded as global scripts instead. Throughput is about 2 million formulas per second per core.
- **Browser pages.** Each page embeds its data and engine, re-runs its checks in a worker thread and can re-execute individual experiment cells.
- **Known defect.** The 64-bit duplicate code of the Phase C guided engine (Section 11). Not fixed in the frozen files.

## 14. Threats to validity and roadmap

### 14.1 Threats to validity

| Threat | Where it applies | Status |
| --- | --- | --- |
| Problems expressible in the search grammar | Phases B, C | Open; a harder battery is planned |
| Noise-free data | Phases A, B, C | Open |
| Numerical, not symbolic, equivalence | Phases B, C | Declared; symbolic check planned as an extra outcome |
| Single author for both implementations | Section 11 | Declared |
| Weak random control | Phase C | Open; a local random control needs its own preregistration |
| Few independent runs | Phase C | Declared; inference limited to problems |
| Formula count is not compute time | Phase C | Time to be measured sequentially in Phase D |
| Test sets reused across phases | Phases C, D | Parameters of D are tuned on a separate development distribution |

### 14.2 Research direction and work sequence [PLAN]

**Direction.** The long-term aim is an inspectable system of mathematical agents that self-organises, activates on events, communicates with vectors and recursively improves its own strategies and structure, as a possible pathway towards general capabilities. None of this is demonstrated today. The repository file `ROADMAP.md` maps each concept of this direction to its current status.

**Sequence.** Each phase starts when the previous one is concluded, whatever its outcome, and has its own preregistration.

| Order | Phase | Content | Status |
| --- | --- | --- | --- |
| 1 | D | Per-problem regulation of costs | Engine, cross-check, tuning and parameter freeze done; preregistration drafted, awaiting approval; test run not authorised |
| 1a | T1 | Typed genome v0: schema, validation, serialisation, hashing and rollback for existing parameters | Done: `fase_d_regolazione/src/genoma.js` |
| 2 | C2, B2 | Stronger random control for Phase C; hard battery for Phase B | To do |
| 3 | E | Recursive self-improvement, mode 1: a cycle that formulates, verifies and proposes strategy improvements, applied only when they pass independent verification | Proposal written |
| 4 | F | Multi-agent architecture with routing and event-driven activation; minimal vector interaction protocol | To be designed |
| 5 | G | Recursive self-improvement, mode 2: the system modifies topology, thresholds and assigned formulas, treating the architecture as a genome | To be designed; starts only if F shows an advantage |

**Mode 2 in steps.** G1 structured genome with typed fields; G2 plasticity of thresholds and routing; G3 budding and pruning of agents, with an ablation test before any removal; G4 meta-selection of modification operators; G5 full recursive cycle over several generations. Each operator is tested separately against random modifications at equal budget. The verifier, the tests, the acceptance thresholds and the promotion rule are never part of the genome.

**Criterion for the name.** The system may be called recursively self-improving only if G5 shows improvements over several generations, on problems not used to produce the modifications, without touching the verifier.

### 14.3 Open questions

- Can a strategy adapted on one distribution be made transferable, cumulative and cheaper to learn?
- Which signal available during search carries information about the target's structure?
- At what problem scale does a learned search order pay for itself?

## 15. References

Status: **V** = bibliographic data verified against the publisher or repository page on 5 December 2026; **M** = cited from memory, to be verified before formal use.

1. Cybenko, G. (1989). Approximation by superpositions of a sigmoidal function. *Mathematics of Control, Signals and Systems* 2, 303-314. [M]
2. Hornik, K., Stinchcombe, M., White, H. (1989). Multilayer feedforward networks are universal approximators. *Neural Networks* 2(5), 359-366. [M]
3. Rumelhart, D. E., Hinton, G. E., Williams, R. J. (1986). Learning representations by back-propagating errors. *Nature* 323, 533-536. [M]
4. Glorot, X., Bengio, Y. (2010). Understanding the difficulty of training deep feedforward neural networks. *Proc. AISTATS*, PMLR 9, 249-256. [M]
5. Kingma, D. P., Ba, J. (2015). Adam: a method for stochastic optimization. *ICLR*. arXiv:1412.6980. [M]
6. Koza, J. R. (1992). *Genetic Programming: On the Programming of Computers by Means of Natural Selection*. MIT Press. [M]
7. Schmidt, M., Lipson, H. (2009). Distilling free-form natural laws from experimental data. *Science* 324(5923), 81-85. doi:10.1126/science.1165893. [V]
8. Udrescu, S.-M., Tegmark, M. (2020). AI Feynman: a physics-inspired method for symbolic regression. *Science Advances* 6, eaay2631. arXiv:1905.11481. [V]
9. Cranmer, M. (2023). Interpretable machine learning for science with PySR and SymbolicRegression.jl. arXiv:2305.01582. [M]
10. La Cava, W., Orzechowski, P., Burlacu, B., de França, F. O., Virgolin, M., Jin, Y., Kommenda, M., Moore, J. H. (2021). Contemporary symbolic regression methods and their relative performance. *NeurIPS 2021 Track on Datasets and Benchmarks*. arXiv:2107.14351. [V]
11. Udupa, A., Raghavan, A., Deshmukh, J. V., Mador-Haim, S., Martin, M. M. K., Alur, R. (2013). TRANSIT: specifying protocols with concolic snippets. *Proc. PLDI*. [M]
12. Albarghouthi, A., Gulwani, S., Kincaid, Z. (2013). Recursive program synthesis. *Proc. CAV*. [M]
13. Ellis, K., Wong, C., Nye, M., Sablé-Meyer, M., Morales, L., Hewitt, L., Cary, L., Solar-Lezama, A., Tenenbaum, J. B. (2021). DreamCoder: bootstrapping inductive program synthesis with wake-sleep library learning. *Proc. PLDI '21*. doi:10.1145/3453483.3454080. [V]
14. Rissanen, J. (1978). Modeling by shortest data description. *Automatica* 14(5), 465-471. [M]
15. Beyer, H.-G., Schwefel, H.-P. (2002). Evolution strategies: a comprehensive introduction. *Natural Computing* 1, 3-52. [M]
16. Bergstra, J., Bengio, Y. (2012). Random search for hyper-parameter optimization. *Journal of Machine Learning Research* 13(10), 281-305. [V]
17. Good, P. (2005). *Permutation, Parametric, and Bootstrap Tests of Hypotheses*, 3rd ed. Springer. [M]
18. Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics* 6(2), 65-70. [M]
19. Efron, B. (1979). Bootstrap methods: another look at the jackknife. *Annals of Statistics* 7(1), 1-26. [M]
20. Nosek, B. A., Ebersole, C. R., DeHaven, A. C., Mellor, D. T. (2018). The preregistration revolution. *PNAS* 115(11), 2600-2606. doi:10.1073/pnas.1708274114. [V]
21. Quiñonero-Candela, J., Sugiyama, M., Schwaighofer, A., Lawrence, N. D. (eds.) (2009). *Dataset Shift in Machine Learning*. MIT Press. [M]
22. Maass, W. (1997). Networks of spiking neurons: the third generation of neural network models. *Neural Networks* 10(9), 1659-1671. [M]
23. Pan, Y., et al. (2025). SpikingBrain: spiking brain-inspired large models. arXiv:2509.05276 (v1 5 September 2025; v3 1 December 2025). [V]
24. BICLab. SpikingBrain-7B, code repository. https://github.com/BICLab/SpikingBrain-7B. [V, as cited in 23]
25. Anand, I. (2023). Spreadsheets are all you need. https://spreadsheets-are-all-you-need.ai. [M]
26. Ettinger, T. Mulberry32, a 32-bit pseudo-random number generator. [M]

**Project documents.**

27. De Biase, R. (2026). PREREG-ESML-C1, Evolutionary Symbolic Math Lab, Phase C. `fase_c_esml/PREREG_ESML_C1.md`, this repository.
28. De Biase, R. (2026). Phase C verification with a second implementation in Python. `fase_c_esml/verifica_python/REPORT_VERIFICA_PYTHON.md`, this repository.
29. De Biase, R. (2026). Phase D regulation mechanism specification, version 0.4. `fase_d_regolazione/SPEC_REGOLAZIONE_D.md`, this repository.
30. De Biase, R. (2026). Digital Brain-Genome-Epigenome-Organism: a minimal mathematical specification for the genAI Lab-brain, v0.2. https://github.com/rigeneproject/genAI_lab_brain.

## Appendix A. Glossary of Italian identifiers

Protocols, file names and JSON keys in the repository are in Italian.

| Italian | English |
| --- | --- |
| addestramento | training |
| prova (IID, alterata) | test (IID, shifted) |
| braccio | arm |
| genoma | genome (cost vector) |
| formule valutate | formulas evaluated |
| recupero funzionale in dominio | in-domain functional recovery |
| equivalente dominio esteso | extended-domain equivalent |
| sintattico | syntactic |
| budget esaurito senza soluzione | budget exhausted without solution |
| costo di apprendimento | learning cost |
| pareggio | break-even |
| punti sonda | probe points |
| doppione | duplicate |
| regolazione | regulation |
| soglia, potenziale, refrattario | threshold, potential, refractory |
| corsa | run |
| seme | seed |
