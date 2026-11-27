# Frozen projected-state failure and numerical diagnosis

The original actual-weight Bonsai9B recurrent block fails the predeclared
16K state-drift ceiling. `projected-deltanet-9b-t16384.json` remains unchanged:
state NMSE3.023652570147464e-10 exceeds1e-12, with64-step state NMSE
3.093054692298299e-13. Final output NMSE1.8661330919639828e-12 passes the
separate1e-7 output tolerance. This is a failed B1/R4 frontier, not parity.
The execution sidecar binds criterion021795f, staged imports, modules and R1.
The R0 inventory retains its historical unverified whole-file flag; the named
R1 receipt independently verifies the complete published file SHA and each
imported tensor digest.

The unchanged GPU recurrent operator was rerun with identical actual inputs,
with auxiliary FP64 trajectories to isolate error sources. At16K:

| Comparison | State NMSE |
|---|---:|
| GPU vs FP64 fed the same GPU projection bytes |3.02667859861354e-10|
| Projection rounding alone |1.2021445998427209e-13|
| Nearest-F32 decay coefficient alone |3.41118928940133e-14|
| Nearest-F32 stored state alone |2.614297515648932e-13|

These auxiliary baselines do not replace the frozen unrounded FP64 gate.
They show that the observed failure substantially exceeds the measured
projection and state-storage rounding effects. The diagnostic receipt records
per-head errors and actual decay ranges. The original synthetic operator
fixtures forgot their state faster and did not expose this trained slow-decay
case.

A separate lab-only shader records six raw gate intermediates. On8192 actual
unsigned-norm-derived coefficients, the original GPU decay has positive mean
error2.8551317300157494e-9 versus FP64. The independently compiled pinned
Prism CPU float expressions have mean error2.8944717631431885e-10. The donor
CPU exp2/log2 expressions have mean error2.555907973132456e-9. The GPU differs
from nearest-F32 decay by as much as6ULP on these inputs. These measurements
support a source-expression/intrinsic bias; they do not establish a physical
console error or independently attribute every state-error component.

A lab-only candidate preserves FP32 state and global fast-math policy. It
replaces `log1p(u)` for0<=u<1/16 with the alternating polynomial through
-u^6/6, whose exact-arithmetic remainder is <=u^7/7<5.33e-10. For
-1/32<g<=0 it evaluates exp(g) through g^6/720 with explicit FMA; its
exact-arithmetic remainder is <5.96e-15. Original paths remain outside these
branches. F32 rounding and hardware exp2 error in u remain subject to measured
checks. The candidate negative-tail grid eliminates the original5376
softplus-to-zero cases. The candidate is diagnostic source only; the native
Bonaire source and shipped bundle remain frozen. Full state results are
separate receipts.

Candidate1's complete16K diagnostic finishes at state NMSE
2.189798847952716e-12 against the unchanged ideal oracle. That improves the
original error but still exceeds the frozen1e-12 limit. Its combined
nearest-F32-decay plus F32-state-store auxiliary trajectory has NMSE
1.0709103294071807e-12. These trajectories are baselines, not mathematical
lower bounds on every FP32 implementation.

Candidate2 carries the near-one polynomial as expm1(g), then applies
`fma(prior, expm1(g), prior)` rather than rounding1+expm1(g) to a standalone
F32 decay coefficient. It adds no persistent storage and retains F32 state.
Adjacent-F32 branch checks cover10230 combinations of the1/16 softplus and
-1/32 decay thresholds, tiny negative g, signed zero and priors from1e-20 to
1e20. All state updates are within1ULP of nearest-F32 exactexp(g)*prior;
softplus maximum relative error is9.79587122168586e-7. The emitted test
assembly contains18FMA instructions. This remains diagnostic evidence; the
native bundle has not been promoted by these checks.

Candidate2 completes the diagnostic16K trajectory at state NMSE
4.1036226127998834e-13 (64-step2.8940524140008384e-13), satisfying the
unchanged1e-12 diagnostic endpoint ceiling. This justifies testing the native
source change under a new complete committed criterion; it is not a formal
projected-layer result. The promoted native rebuild has no scratch/FLAT/ds128,
117VGPR and81SGPR for the state kernel, with unchanged60-byte kernarg ABI.
The fresh gfx1151 module is byte-identical to the measured candidate2 module.
The original failed formal receipt and failed candidate1 diagnostic remain
immutable.

The formal projected rerun under complete source criterion
775b886b39fb3495d79b9099fea186327b348110 passes at1/64/16384. At16K,
state NMSE4.1036226127998834e-13 stays below the unchanged1e-12 drift
ceiling; complete block output NMSE is3.987027757962728e-13. Its raw
receipt, Git-based source/module/native snapshot and execution binding are
retained separately from the original failure. This proves the selected
actual-weight recurrent layer endpoints with external independent inputs;
full-model logits, quality, packaging and physical console gates remain open.
