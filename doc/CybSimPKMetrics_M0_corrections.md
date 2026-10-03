# CybSimPKMetrics — M0 manual scientific-source correction ledger

Final source verification: **successful; see section 9 (2026-10-03)**.
Q-01–Q-06 and E-01–E-07 are **APPLIED AND VERIFIED IN REVISED F1**.
Q-07 remains **HOLD_FOR_NUMERICAL_VALIDATION**; N-01 remains
**NO_DOCUMENT_CHANGE_REQUIRED**. M0 is PASS / COMPLETE / AUTHOR APPROVED.
Sections 1–7 preserve the original recommendations and pending-at-audit-time
labels as historical revision evidence, not current approval status.
Section 8 preserves an unsuccessful intermediate verification; section 9
supersedes its current-file identity and blockers. No PDF was edited by the agent.

## 1. Purpose, authority and status

This ledger was generated from Metrics M0, especially M0.A–G in the
[canonical roadmap](pyxcybsim_next_product_stage_roadmap.md), and checked against
the published PDFs themselves. It is a human-facing aid for the author to
revise the source document underlying **CybSimPKMetrics** manually. It is not a
replacement scientific source, a new campaign roadmap, an implementation, or
evidence of numerical validation. No correction in this ledger has been
applied to either PDF by this task.

Date: **2026-10-01**. PyxCybSim baseline after fetching origin: branch main;
HEAD and origin/main both **2a9921cd540d34037697bfbbc0a11241266aea80**
(Define Metrics roadmap and add scientific references). The starting working
tree contained only the authorized, uncommitted M0 changes to
doc/pyxcybsim_next_product_stage_roadmap.md. This follow-up preserves them.

| Source | Repository identity verified before this ledger | Size / pages | Git status |
|---|---|---|---|
| F1: [doc/CybSimPKMetrics.pdf](CybSimPKMetrics.pdf) | SHA-256: 746bc50dc11b8b249ce5e88e814b4eb39312795db364c63931f90b1ae279dfb1 | 1,461,578 bytes / 116 pages | Tracked in HEAD and origin/main; unchanged |
| F2: [doc/MainRevisitingVd.pdf](MainRevisitingVd.pdf) | SHA-256: 409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435 | 1,450,626 bytes / 38 pages | Tracked in HEAD and origin/main; unchanged |

Page numbers below are one-based PDF pages and coincide with the printed page
numbers at the cited passages. Equation numbers refer to that exact F1
identity, except where F2 is explicitly named. F2 is reconciliation context;
this ledger recommends no edits to F2.

**AUTHOR APPROVED M0 decision:** MTTi, MRNi and MRTi are mandatory M1
capabilities as mathematical/regional LTI residence-time metrics within the
existing PyxCybSim Metrics architecture. This does not authorize a port of
CybSim MLMA infrastructure, regional tracking components, Modelica mechanisms
or multi-layer execution machinery.

M0 remains **AUDIT DELIVERED / AUTHOR REVIEW REQUIRED**, not globally author
approved. D1–D7 remain **PROPOSED DEFERRAL — PENDING AUTHOR APPROVAL**.
Neither those decisions nor proposed API signatures are approved by this ledger.
No M0C or later phase is authorized.

Once the author revises and republishes F1, this ledger becomes historical
revision evidence tied to the old hash. Record the applied revision identity
and remaining holds before treating the new PDF as the scientific source.
Do not silently transfer the old hash or page locators to the revised PDF.

## 2. Status vocabulary

| Status | Meaning for manual revision |
|---|---|
| APPLY_NOW | Algebraic/dimensional correction is sufficiently established for the author to edit now; no new numerical value is asserted. It does not mean already applied or globally author approved. |
| CLARIFY_NOW | Add or qualify definitions, assumptions or estimand labels now; preserve valid restricted results. |
| HOLD_FOR_NUMERICAL_VALIDATION | Do not replace example values or claim their validation until the specified independent numerical work is complete. |
| NO_DOCUMENT_CHANGE_REQUIRED | The reviewed difference does not establish a source error. Do not change the document merely to match software. |
| AUTHOR_DECISION_REQUIRED | An unresolved scientific presentation/scope choice remains; alternatives are identified, not silently selected. |

Each row's status concerns its primary manual action. Linked records separate
an established formula repair from example numbers that remain on hold.
A proposed software deferral is never converted into an author-approved
decision or a scientific correction.

## 3. Executive correction table

| ID | Status | Section / PDF page | Equation or paragraph | Current issue | Recommended action | Scientific consequence |
|---|---|---|---|---|---|---|
| Q-01 | APPLY_NOW | S1.1.3, pp.39–40 | (220)–(225), especially matrix factors in (223)/(225) | Wrong sign in periodic geometric resolvent; causal/support conditions must remain explicit | Use $I-e^{K\tau}$ in (223)/(225); retain correct (221)/(227) and qualify convolution limits | Correct stable periodic R(t); M2 series oracle |
| Q-02 | APPLY_NOW | S1.1.3, pp.34–37 | Case labels, (208)–(210), first/third-case prose on p.37 | Small-period/high-accumulation regime inverted; exact scalar formula confused with its Taylor limit | Use $\tau/MRT_y\ll1$ for the expansion; large-period limit is 1; retain exact monoexponential expression at order-one periods | Correct Rbar approximation regimes; M2 |
| Q-03 | CLARIFY_NOW | S1.1.4–S1.1.6, pp.41–45 | (229)–(244), chiefly (239)/(240) | Integrated observable gain/stock treated as dimensionless Fabs; boundary and identifiability ambiguity | Remove general Fabs interpretation of (240); distinguish gain, flow, first-pass amount and conventional exposure inference | No unidentified matrix Fabs; conventional M3 only after M0 approval |
| Q-04 | CLARIFY_NOW | S1.1.2, pp.25–31; S1.3.2 p.67; S1.4.2 pp.73–81 | (142)–(159), (178)–(182), (359)–(364), (382)–(397) | Observable centroid, true residence and regional transit/visits can be conflated; scalar loss row abbreviated as matrix | Define four MRT quantities; preserve structural Vss identity; distinguish MTTi/MRNi/MRTi and entry assumptions | Mandatory mathematical M1 scope; MLMA infrastructure still excluded |
| Q-05 | CLARIFY_NOW | S1.1.3, pp.38–41 | (215), (219)–(228) and interpretation | Fixed-phase, peak/minimum and predose ratios are different estimands | Retain (215) as restricted/attributed evidence; add phase/extrema definitions and denominator/side conditions | M2 R(t) is not an extrema-search API |
| Q-06 | CLARIFY_NOW | S1.1.3, pp.34–37; S1.2 pp.51–53 | (199)–(214), (279)–(289) | MRT/tau read as universal LTI coefficient; insufficient observable/modal assumptions | State general small-period coefficient H0/h(0); restrict MRT and terminal approximations; see E-01 | Prevent invalid MRT-based Rbar and dosage inference |
| Q-07 | HOLD_FOR_NUMERICAL_VALIDATION | S1.2 pp.47,50–52; S1.3.2–3 pp.67–68 | (251)–(255), (270)–(274), (284), (353)/(354) and two p.68 bullets | Infusion factors, ratios and percentages not independently validated | Keep example numbers uncorrected pending M1 input/MRT and M2 accumulation oracles; apply separate analytic repairs E-03–E-05 | No unvalidated test/manuscript expectations |
| E-01 | APPLY_NOW | S1.2, p.52 | (283) and following AUC inequality | Terminal-area dominance inequality reversed | Replace both $\ll$ by $\gg$ under nonnegative modal-area assumptions | Correct terminal approximation condition; Q-06/M2 |
| E-02 | APPLY_NOW | S1.3.1, p.61 | Final tail term in (332) | Missing square on lambda_z | Use $c_{\rm last}/\lambda_z^2$; retain $t_{\rm last}c_{\rm last}/\lambda_z$ | Correct AUMC dimensions, NCA/MRT and M1/M2 oracles |
| E-03 | APPLY_NOW | S1.2, p.50 | Intermediate fraction in (270) | Infusion first-moment fraction inverted | Put $(D/T_{\rm inf})\int_0^{T_{\rm inf}}r\,dr$ above D; retain endpoint $T_{\rm inf}/2$ | Correct derivation of MRT_u; M1 |
| E-04 | APPLY_NOW | S1.2, p.47 | Resonant branch of (255), checked against (254) | Growing instead of decaying exponential | Use $t e^{-\lambda_i t}$ for each coincident mode | Stable absorption/infusion limits; M1/M2 |
| E-05 | CLARIFY_NOW | S1.3.3, p.68 | Prose before/after (354) | Actual initial concentration c(0) mistaken for an amplitude coefficient | Name coefficient $D\hat a_i/(\lambda_i T_{\rm inf})$ and use it at end infusion | Correct interpretation; held example numbers unchanged |
| E-06 | APPLY_NOW | S1.4.2, p.75; same formula in S1.1.5, p.43 | (367), repeated in (236) | Inlet/outlet extraction ratio reversed against positive-loss balance | Use $(c_{\rm in}-c_{\rm out})/c_{\rm in}$ for matched flow/concentration conventions | Correct extraction/branch interpretation; not a general Fabs algorithm |
| E-07 | AUTHOR_DECISION_REQUIRED | S1.4.2, pp.77–78 | Definition after (376), (377)–(381) | Expected visit count called probability; first-hit term misses repeated visits within a pass | Correct terminology; author must restrict reduction to at most one visit per pass or rederive expected visit counts | Unqualified circulation reduction cannot be M1 oracle |
| N-01 | NO_DOCUMENT_CHANGE_REQUIRED | S1.3.1, p.61 | LULD sentence after (332) | LULD on t*c differs from integrating t times a concentration interpolant | Do not replace a quadrature convention just to match PyxCybSim; label comparisons by actual method | Method-specific NCA validation; independent of E-02 tail error |

E-01–E-07 are additional document-level issues identified by M0.A/C, not a
general editorial review of the PDF. E-06 records the same extraction formula
at its earlier occurrence to avoid contradictory definitions after revision.
N-01 records a demonstrated method difference, not a newly alleged defect.

## 4. Detailed Q-01–Q-07 records

### Q-01 — Stable periodic geometric sum

**Source locator and existing target:** F1 S1.1.3 p.39 (220)–(222), p.40
(223)/(225), with correct cross-checks (227) and p.41 (228).
The erroneous matrix factor in (223)/(225) is $(I-e^{-K\tau})^{-1}$.
The spectral side of (225) instead uses $1/(1-e^{-\lambda_i\tau})$.

**Issue:** sign error under the PDF's stable-generator convention $e^{Kt}$;
causality/support assumptions must not disappear during repair.

**Recommended corrected form and justification:** for Hurwitz K and tau>0,
$E=e^{K\tau}$ has spectral radius less than one. Multiplication by I-E gives

$$
\sum_{k=0}^{\infty}E^k=(I-E)^{-1},\qquad
\sum_{k=1}^{\infty}E^k=E(I-E)^{-1}.
$$

For periodic bolus input in the fixed direction B used in (223),

$$
R(t)=\frac{C e^{Kt}(I-e^{K\tau})^{-1}B}{C e^{Kt}B}.
$$

Use the effective fixed direction when B has several input columns. A common
dose multiplier cancels. The denominator must be positive. For K=-k, k>0,
the result is $1/(1-e^{-k\tau})$, positive and greater than one; the wrong
matrix sign would produce a negative scalar factor.

For general input shape phi, retain causal integration limits 0 to t for the
current response and 0 to t+k*tau for a past administration as in (220).
An integral to infinity in (217)/(218) needs the impulse response explicitly
zero for negative elapsed time. Equation (222) exploits support within
[0,tau]; it is not a formula for infinite-support absorption input.

**Downstream implications / independent future oracle:** M2 exact R(t) must
agree with a separately bounded sum of past causal responses and the scalar
closed form. A second wrapper of the same resolvent is not independent evidence.
This correction supplies no dosage-prescription rule.

**Manual edit instruction:** replace the negative-K exponent inside the
resolvent in (223) and the matrix side of (225). Keep the correct signs
in (221)/(227) and the spectral factor in (225). Add the causal/support
qualification next to the general-input derivation.

### Q-02 — Rbar asymptotic regime assignment

**Source locator and existing target:** F1 S1.1.3 p.34 case enumeration,
p.36 second-case heading and (208)–(210), p.37 opening claim
“due to MRT_y << tau” and third-case statement that (208) cannot apply.

**Issue:** regime inversion and conflation of an exact scalar expression
with a truncated asymptotic approximation.

**Recommended corrected form and justification:** for a monoexponential
bolus observable, $MRT_y=1/k$ and $x=k\tau=\tau/MRT_y$:

$$
\bar R=\frac{1}{1-e^{-x}}
 =\frac1x+\frac12+\frac{x}{12}-\frac{x^3}{720}+O(x^5)
 \quad(x\to0).
$$

Thus $\tau/MRT_y\ll1$ is the small-period/high-accumulation regime:
$\bar R=MRT_y/\tau+1/2+\cdots$. As x tends to infinity, Rbar tends to 1.
For x of order one, the exact monoexponential formula remains valid; its
small-x truncation need not be accurate. In a multimodal system, terminal
dominance is an additional approximation with its own error requirement.
No scalar MRT alone supplies a universal finite-period accuracy threshold.
For any stable, integrable nonnegative impulse response, the exact
large-period limit follows from convergence of its finite-interval area to
its total area, independently of the MRT approximation.

**Downstream implications / independent future oracle:** M2 requires
independent scalar limits and a remainder/error bound for any later approved
approximation. D4 remains pending; no approximation API is approved here.

**Manual edit instruction:** reconcile the p.34 enumeration with its
small-period first case; separate the p.36 terminal-dominance assumption from
the period regime. Replace the reversed inequality after (210) by
$\tau\ll MRT_y$. On p.37 replace “cannot apply (208)” with “cannot justify
the small-period truncation of (208) solely from terminal dominance.”
Keep the series coefficients in (210).

### Q-03 — Observable gain is not general absolute bioavailability

**Source locator and existing target:** F1 S1.1.4 pp.41–42 (229)–(234);
S1.1.5 pp.43–44 (235)–(242), particularly $F_{\rm abs}=C(-K^{-1})B1_u$
in (240); S1.1.6 p.45 (243)/(244). F2 Appendix C pp.35–36 (C32)–(C41)
distinguishes integrated, instantaneous and terminal clearances.

**Issue:** dimensional inconsistency, stock/flow/first-pass ambiguity and
non-identifiability. Repeated entries are already acknowledged in (230)–(234);
that valid warning must remain.

**Recommended corrected form:** replace the claim of a general Fabs identity
in (240) by an integrated observable-gain statement. With $G=-K^{-1}$ and
unit-effective-amount direction b,

$$
H_0^{(C)}(b)=CGb=\int_0^\infty C e^{Kt}b\,dt.
$$

Suggested replacement text:

> The integrated observable gain is not, in general, an absorbed fraction.
> An amount selector gives a residence-time gain, and a concentration selector
> gives exposure per unit administered amount. Mean amount present at steady
> state is a stock, not cumulative first-pass entry. An absorbed fraction
> requires a specified first-pass boundary or independently identifiable
> conventional bioavailability comparison.

**Dimensional/conceptual justification:** K has inverse-time units; with
dimensionless amount direction b, CGb has time units for an amount selector
and time/volume for a concentration selector. A loss-rate row can yield a
dimensionless integrated loss, but that measures its specified boundary, not
arbitrary tissue first-pass absorption. Amount has mass units; flow has
mass/time. Integrated positive entry flow has mass and can count repeat
visits; its ratio to dose can exceed one without being a conventional fraction.

For periodic steady state define the mean input **rate**
$\bar u=\tau^{-1}\int_{\rm cycle}u(t)\,dt$. Then
$\bar y_{ss}=CGB\bar u$; an amount-selecting C gives mean stock.
The effective input amount per cycle is $\tau\mathbf1^T B\bar u$.
Do not interchange rate, dose and stock in (239)/(240).

For complete matched exposures, the same observable and common disposition
/ clearance, conventional inference is

$$
F_{\rm rel}=\frac{AUC_{\rm test}/D_{\rm test}}
                  {AUC_{\rm ref}/D_{\rm ref}},\qquad
F_{\rm abs,test}=F_{\rm ref}F_{\rm rel}.
$$

F_ref must be independently known for the stated boundary; a route label
alone does not establish it. A single AUC/D identifies F/CL, not F and CL
separately. Using clearance inferred from that same unknown-F exposure is
circular. Known F used in another calculation is not estimated F.
A partial exposure ratio is descriptive relative exposure unless further
identification is supplied.

**Downstream implications / independent future oracle:** M3 paired exposures
require independently parameterized reference/test profiles and an F/CL
confounding example. M0 did not identify a general replacement matrix Fabs
formula. D3 remains pending; no regional first-pass or MLMA algorithm is implied.

**Manual edit instruction:** remove the unqualified Fabs equality in (240);
recast (239) as mean observable gain with a defined input rate. Qualify Ae
in (229)–(234) so repeat-entry amount is not silently called a first-pass
fraction. Preserve the restricted identifiable interpretation of (235)/(238)
with explicit boundary/reference/disposition assumptions. Do not insert
another conjectural general matrix fraction.

### Q-04 — MRT terminology, identities and regional mathematics

**Source locator and existing target:** F1 S1.1.2 pp.25–28 (142)–(159),
especially $C=C_K=-K$ after (147) and before (159), and the “same time for
the observation region” sentence on p.27; pp.30–31 (171)–(182), especially
the restriction following (181); S1.3.2 p.67 repeats the loss-observable
shorthand. Regional definitions: S1.4.2 pp.73–74 (359)–(364); LTI block
derivation: pp.78–81 (382)–(397). Reconciliation: F2 p.8 (8)/(9), p.35
(C32)/(C33), p.36 (C34)–(C41).

**Issue:** terminology ambiguity, insufficient assumptions and scalar/vector
notation mismatch. The PDF already distinguishes several MRT concepts;
retain that distinction and repair passages that collapse them.

**Recommended definitions and derivation:** use a stable conserved amount
subsystem with no synthesis/traps, zero predose state and fixed nonnegative
direction d. Let $s=\mathbf1^Td>0$, $b=d/s$, $G=-K^{-1}$. For finite complete
moments and fixed temporal input q:

| Quantity | Definition | Meaning |
|---|---|---|
| MRT_system | $\mathbf1^TGd/s=\int A_{\rm total}(t)\,dt/D_{\rm eff}$ | Actual time spent in the declared amount subsystem |
| MRT_y | $AUMC_y/AUC_y$ | Observable time centroid relative to the administration origin |
| MRT_y,system | $CG^2d/(CGd)$ | Impulse observable centroid, not automatically amount residence |
| MRT_u | $\int t q(t)\,dt/\int q(t)\,dt$ | Temporal input centroid |

Scalar convolution gives $AUC_y=H_0Q_0$ and
$AUMC_y=H_1Q_0+H_0Q_1$, hence
$MRT_y=MRT_{y,\rm system}+MRT_u$. This needs finite complete moments and one
fixed spatial direction; independently varying channel trajectories need
their own weights. A regional concentration centroid is not per-visit time.

The scalar elimination row is

$$
\ell^T=-\mathbf1^T K,\qquad r_e(t)=\ell^T A(t),
$$

not the n-by-n matrix -K. Since $\ell^TGd=s$ and
$\ell^TG^2d=\mathbf1^TGd$, its impulse centroid is MRT_system.
For non-bolus input, subtract MRT_u to recover amount residence; the
uncorrected elimination-time centroid also includes input timing.
For a concentration observable retain volume scaling: central concentration
means $C=e_1^T/V_1$, not an unscaled amount selector. A constant output scale
cancels from MRT, but not from AUC or clearance.

For the stated concentration/balance definitions,

$$
CL^{(C)}(b)=\frac1{CGb},\quad
V_{ss}^{(C)}(b)=\frac{\mathbf1^TGb}{CGb},\quad
MRT_{\rm system}(b)=\mathbf1^TGb,
$$

so $V_{ss}^{(C)}(b)=CL^{(C)}(b)MRT_{\rm system}(b)$ holds without a
central-only elimination requirement. Replacing MRT_system by $CG^2b/(CGb)$
needs an additional demonstrated equality; proportional total elimination
and observation is sufficient. Peripheral elimination alone does not
invalidate the structural amount identity. Equations (178)/(179)/(182)
using concentration moments retain their restricted assumptions.

**Regional definitions and author-approved M1 scope:** for an exhaustive
disjoint partition, let $a_i=\int A_{i,\rm total}(t)\,dt$,
$E_i=\int r_{i,\rm in}(t)\,dt$ and D_eff be total external effective amount.
Here E_i denotes integrated entry amount, not the extraction ratio denoted
E_i in (367); use distinct labels if inserting this derivation into the source.
Under complete entry/exit balance,

$$
MTT_i=\frac{a_i}{E_i},\qquad MRN_i=\frac{E_i}{D_{\rm eff}},\qquad
MRT_i=\frac{a_i}{D_{\rm eff}}=MTT_i\,MRN_i,\qquad
MRT_{\rm system}=\sum_i MRT_i.
$$

MTTi is time per visit, MRNi is a dimensionless expected number of visits
(possibly greater than one), MRTi is the regional contribution to total time.
These are not regional AUMC/AUC, hit probabilities or absorbed fractions.
For an unvisited region the conditional per-visit time is undefined; visit
count and amount-residence contribution are zero. Compute the latter directly,
not by multiplying an undefined MTT by zero.

For LTI impulse d, g=Gd and region S with complement T:
$J_i=d_S+K_{ST}g_T$, $E_i=\mathbf1_S^TJ_i$, $a_i=\mathbf1_S^Tg_S$.
Integrated block balance gives $K_{SS}g_S+J_i=0$ and
$MTT_i=\mathbf1_S^T(-K_{SS}^{-1})(J_i/E_i)$ when E_i>0.
Count true boundary entries, including the external bolus atom, not internal
transfers within a multi-state region. In (386), zero initial state means
predose zero if the bolus is included as an input atom; a post-bolus nonzero
initial state cannot be dropped. The scalar-input cancellation in (388)
removes temporal shape/scale, not dependence on entry direction.

**Downstream implications / independent future oracle:** M1 must include
MTTi/MRNi/MRTi mathematics, as explicitly AUTHOR APPROVED, within the existing
Metrics modules. Use independent amount/flow integrals and a two-state
jump-chain oracle: with transfer probabilities p,q and total exit rates r1,r2,
entry into state 1 yields MRN1=1/(1-pq), MRN2=p/(1-pq), MTT1=1/r1,
MTT2=1/r2 for pq<1. Validate multi-state grouping and unvisited regions
separately. Use independent observable-versus-amount counterexamples for
the four MRTs. No MLMA components or runtime tracking are required.

**Manual edit instruction:** replace the loss-row shorthand at
(147)/(159)/p.67; qualify the regional interpretation on p.27 and the
restriction following (181). Add a four-quantity glossary near (157) and
cross-reference S1.4.2. Preserve (359)–(364) and the block mathematics with
entry/balance assumptions explicit. In the p.74 paragraph after (364),
normalize the displayed entry-time mean by $\int r_{i,\rm in}(t)\,dt$,
as already required by (360); immediately before (396), call the computed
quantity MTTi rather than MRTi. These are local consistency clarifications,
not a rewrite of the MLMA chapter. Retain valid CybSim implementation material.

### Q-05 — Fixed phase, peaks, minima and troughs

**Source locator and existing target:** F1 S1.1.3 p.38 (215) equates
Css,min/C1,min and Css,max/C1,max; pp.39–41 (219)–(228) define phase R
and the restricted scalar bolus case. The text already warns that (215)
is not general; preserve that critical/attributed context.

**Issue:** estimand ambiguity if restricted equalities are reused unqualified.

**Recommended clarification:**

$$
R(t_\phi)=\frac{y_{ss}(t_\phi)}{y_{sd}(t_\phi)},\qquad
R_{\rm peak}=\frac{\max_{\rm cycle}y_{ss}}{\max_{\rm cycle}y_{sd}},\qquad
R_{\rm min}=\frac{\min_{\rm cycle}y_{ss}}{\min_{\rm cycle}y_{sd}}.
$$

The extrema may occur at different phases. Their ratios are generally neither
the extrema of R(t) nor R evaluated at either profile's extremum.
Predose trough ratio means $y_{ss}(\tau^-)/y_{sd}(\tau^-)$; it does not assert
a cycle minimum. Bolus $0^+$ and $\tau^-$ are distinct one-sided observations.
A zero denominator gives an undefined ratio, not an automatic zero or one.
Rbar is a ratio of cycle integrals; where pointwise ratios exist it is a
single-dose-signal-weighted average of R, not an unweighted time average.

**Justification / downstream implications:** maximization and division do
not commute. The constant monoexponential-bolus ratio in (228) is a valid
sufficient case for equal ratios, not general multiphasic/delayed equivalence.
M2 uses explicit phase/side semantics; extrema searches remain pending D4.

**Independent future oracle:** separately locate extrema of analytic
two-exponential/absorption profiles and compare their ratios to same-phase
evaluations, including delayed input with a zero phase-zero denominator.

**Manual edit instruction:** add definitions/qualification by (215)/(219),
and describe (228) as the demonstrated restricted case. Do not erase the
attributed (215) or claim the paper endorses it universally. No general
dosage-prescription rule follows.

### Q-06 — MRT-based accumulation is conditional

**Source locator and existing target:** F1 S1.1.3 pp.34–37 (199)–(214),
especially reductions to MRT_y/tau in (201)/(203) and the truncated denominator
in (212)/(214); S1.2 pp.51–53 (279)–(289).

**Issue:** insufficient assumptions when an approximation is read as a
universal LTI identity or definition.

**Recommended corrected statement and derivation:** for a nonnegative scalar
bolus response h with finite H0 and h(0)>0,

$$
\int_0^\tau h(t)\,dt=h(0)\tau+\tfrac12h'(0)\tau^2+\cdots,\qquad
\bar R\sim\frac{H_0}{h(0)\tau},\quad H_0=\int_0^\infty h(t)\,dt.
$$

This coefficient is not generally MRT_y=H1/H0, nor MRT_system.
For $h(t)=e^{-t}+e^{-2t}$ in one stated time unit, H0=3/2, H1=5/4 and
h(0)=2; H0/h(0)=3/4 while MRT_y=5/6. This analytic counterexample needs no
simulation. When h(0)=0, possible for non-central input and central observation,
the leading small-period order itself changes.

Suggested wording following (201)/(203):

> The approximation by MRT_y/tau is conditional, not the definition of
> accumulation. For an immediate bolus response the general leading
> coefficient is H0/h(0). Identifying it with MRT requires additional
> restrictions on the observable, input geometry and system structure.

Keep the p.34 assumption Vc approximately Vss explicit; observing elimination
or central concentration alone does not prove H0/h(0)=MRT_y.
Taylor truncation of every contributing exponential needs control of its
rate times tau or a bounded negligible contribution. Terminal area dominance
does not validate a short-time truncation of fast modes; tau/MRT_y of order
one does not justify (214) generally. Nonnegative modal-area bounds need
nonnegative residues, which positivity of a compartmental realization does
not guarantee for every input/output pair. E-01 repairs the reversed
terminal-area inequality.

**Downstream implications / independent future oracle:** exact structural
and sampled Rbar in M2 do not depend on MRT shortcuts. Any later approximation
needs full-response integration, the counterexample, zero-initial-response
cases and a stated error bound. D4 remains pending. Do not use the shortcut
as a universal loading/maintenance dose or regimen rule.

**Manual edit instruction:** retain restricted examples but attach their
assumptions to (201)/(203)/(214); insert the general small-period form.
Do not describe an unvalidated rational truncation as universally valid near
tau approximately MRT. No VdStudy inputs/results are to be altered to fit it.

### Q-07 — Infusion numerical examples remain on hold

**Source locator and existing target:** F1 S1.2 p.47 (251)–(255), p.50
(270)–(274), pp.51–52 (279)–(284); S1.3.2–3 pp.67–68, especially
(353)/(354) and the two bullets after (353). The printed example uses
half-life 8 h, lambda_z reported as 0.0866/h, tau=12 h, T_inf=2 or 4 h.
Listed factors are 0.917/0.847; comparisons are 1.72 versus 1.63 (+6%)
and 2.00 versus 1.43 (+15%). These identify unvalidated source values;
they are not approved numerical expectations.

**Issue:** values not independently validated; analytic repairs must not
be mistaken for completed numerical validation.

**Analytically established form:** for a single rate k>0, dose D, volume V,
constant infusion duration T>0 into an initially empty compartment,

$$
c(t)=\begin{cases}
\dfrac{D}{VkT}(1-e^{-kt}),&0\le t\le T,\\
\dfrac{D}{VkT}(1-e^{-kT})e^{-k(t-T)},&t>T.
\end{cases}
$$

Integration gives $AUC_\infty=D/(Vk)$ and $MRT_y=1/k+T/2$.
Input centroid is T/2; first-order input adds 1/ka. A rectangle feeding an
excluded first-order depot has input centroid T/2+1/ka.
For 0<T<=tau the omitted single-dose tail fraction at tau is
$F_{\rm inf}e^{-k(\tau-T)}$, where

$$
F_{\rm inf}=\frac{1-e^{-kT}}{kT},\qquad
\bar R=\frac{1}{1-F_{\rm inf}e^{-k(\tau-T)}}.
$$

The tail fraction equals $e^{-k\tau}(e^{kT}-1)/(kT)$, which increases with T
at fixed k,tau. Thus exact Rbar increases with T in this domain.
The decreasing exact-Rbar values in the two bullets contradict that trend.
This flags a problem; it establishes no replacement decimals.
Setting F_inf=1 while retaining T in the exponent, as in (353), is a
particular approximation and not the complete bolus limit.

**Required later validation/oracle:** M1 must independently check input
centroids/convolution and MRT before adopting infusion MRT expectations.
M2 must validate both durations, all reported factors, Rbar values and
percentage denominators by (a) piecewise quadrature of a separately derived
single-dose profile and (b) an independently integrated linear ODE with
explicit infusion stop times, including a periodic cycle. Use k=ln(2)/(8 h)
and separately document the effect of the printed rounding.
Check dose balance, T tending to zero, T=tau and continuous absorption/
disposition rate coincidence. Bound finite-horizon tails and quadrature/ODE
errors and demonstrate convergence with tighter settings. Another wrapper
of the same matrix helper is not an independent oracle.

**Downstream implications:** Q-07 remains **ANALYTIC CONTRACT PROPOSED /
NUMERICAL VALIDATION OPEN IN M1/M2**. It blocks adoption of the example numbers
as test/manuscript expectations, not algebraic manual repairs E-03–E-05.
No infusion simulation, PKNCA comparison or numerical replacement ran here.

**Manual edit instruction:** mark the two p.68 comparisons as awaiting
independent validation. Do not replace factors, ratios or percentages yet.
After M1/M2 validation, record parameters, estimands, error budget and evidence
before changing those numbers.

## 5. Other source corrections established by M0

### E-01 — Terminal-area dominance

**Locator / existing target / issue:** F1 S1.2 p.52 (283) prints
$a_z/\lambda_z\ll\sum_{i\ne z}a_i/\lambda_i$; the next sentence repeats that
direction for AUC. This is a regime/inequality inversion.

**Corrected form / derivation:** with nonnegative modal areas
$w_i=a_i/\lambda_i$ and positive total area,
$\beta_z=w_z/(w_z+\sum_{i\ne z}w_i)$. For beta_z to approach one the
other-area/terminal-area ratio must vanish:

$$
\frac{a_z}{\lambda_z}\gg\sum_{i\ne z}\frac{a_i}{\lambda_i},
\qquad AUC_z\gg\sum_{i\ne z}AUC_i.
$$

**Implications / oracle:** Q-06 and M2 terminal bounds. Preserve the warning
after (283) that area dominance need not make the error small when the
period-dependent factor is small. Future validation must check full modal
contributions and residue-sign assumptions, not beta_z alone.
**Manual edit:** replace both reversed inequalities and state nonnegative
weights where (281)/(282) are used as bounds. Do not certify all terminal
approximations through this local correction.

### E-02 — Exponential AUMC tail

**Locator / existing target / issue:** F1 S1.3.1 p.61 (332) ends with
$t_{\rm last}c_{\rm last}/\lambda_z+c_{\rm last}/\lambda_z$; the final
term lacks a square.

**Corrected form / derivation:** for the assumed terminal extrapolation
$c(t)=c_{\rm last}e^{-\lambda_z(t-t_{\rm last})}$, lambda_z>0,

$$
\int_{t_{\rm last}}^\infty t\,c(t)\,dt
=c_{\rm last}\left(\frac{t_{\rm last}}{\lambda_z}
                  +\frac1{\lambda_z^2}\right).
$$

Substitute s=t-t_last and integrate s and the constant t_last separately.
Both terms have concentration*time^2 units; the printed final term has
concentration*time units.
**Implications / oracle:** NCA AUMC, observable MRT, moment-derived volume
and M1/M2 tails; the analytic antiderivative is independent of the software
helper. Tail-slope estimation uncertainty remains separate.
**Manual edit:** square the final denominator only. Do not automatically
alter finite-interval LULD choices (N-01) or certify a fitted terminal slope.

### E-03 — Infusion input-centroid fraction

**Locator / existing target / issue:** F1 S1.2 p.50 (270), middle expression
$D/[(D/T_{\rm inf})\int_0^{T_{\rm inf}}r\,dr]$ is inverted;
the final T_inf/2 is correct.

**Corrected form / derivation:**

$$
MRT_u=\frac{\int_0^\infty r\,u(r)\,dr}{\int_0^\infty u(r)\,dr}
 =\frac{(D/T_{\rm inf})\int_0^{T_{\rm inf}}r\,dr}{D}
 =\frac{T_{\rm inf}}2.
$$

The numerator is dose*time, denominator dose. The printed intermediate
fraction has inverse-time units.
**Implications / oracle:** M1 input correction and Q-07; direct integration
of a uniform input is independent of any moments helper.
**Manual edit:** invert only the middle fraction; retain the centroid
definition, final T_inf/2 and separately valid first-order centroid (271).
This does not validate p.68 decimals.

### E-04 — Coincident absorption/disposition rates

**Locator / existing target / issue:** F1 S1.2 p.47, second branch of (255),
$t e^{+\lambda_i t}$, contradicts the immediately preceding (254).

**Corrected form / derivation:** let alpha=k_a1/F. For each mode,

$$
\int_0^t e^{-\lambda_i(t-r)}e^{-\alpha r}\,dr
=\begin{cases}
\dfrac{e^{-\lambda_i t}-e^{-\alpha t}}{\alpha-\lambda_i},
 &\alpha\ne\lambda_i,\\
t e^{-\lambda_i t},&\alpha=\lambda_i.
\end{cases}
$$

At coincidence the integrand is constant in r apart from the factor
$e^{-\lambda_i t}$. Multiply by D*k_a1*a_i and sum the modes.
**Implications / oracle:** M1/M2 convolution/rate-coincidence tests need an
independent integral or continuous limit; positive rates give no growing
resonant response.
**Manual edit:** change the sign in (255). Apply the branch mode by mode
if only some rates coincide, rather than selecting one branch for every
term. Retain the decay already present in (254).

### E-05 — End-infusion amplitude versus initial concentration

**Locator / existing target / issue:** F1 S1.3.3 p.68 prose before/after
(354) calls the prefactor c(0) and concludes
$c(T_{\rm inf})=c(0)(1-e^{-\lambda_iT_{\rm inf}})$.

**Corrected form / derivation:** (354) gives the modal coefficient

$$
c_{{\rm scale},i}=\frac{D\hat a_i}{\lambda_iT_{\rm inf}},\qquad
c_i(T_{\rm inf})=c_{{\rm scale},i}(1-e^{-\lambda_iT_{\rm inf}}).
$$

Sum over modes for multimodal concentration. For the zero-state infusion
under discussion, actual c(0)=0; the coefficient is not the initial value.
**Implications / oracle:** Q-07 interpretation and M1/M2 endpoint oracles,
obtained by a direct constant-input integral. No claim about current PKNCA
behavior is established by this correction.
**Manual edit:** replace c(0) with the explicitly named coefficient in both
prose occurrences; keep (354)'s established formula and Q-07's numeric hold.

### E-06 — Extraction ratio orientation

**Locator / existing target / issue:** F1 S1.4.2 p.75 (367) explicitly
defines c_i,in as inlet and c_i as outlet, but prints $E_i=1-c_{i,\rm in}/c_i$.
The following positive-loss balance contradicts it. The same reversed
formula appears in S1.1.5 p.43 (236).

**Corrected form / derivation:** under the stated common flow Q_i,
matched concentration basis, positive inlet and no generation,

$$
Q_i(c_{i,\rm in}-c_i)=Q_iE_i c_{i,\rm in}
\quad\Longrightarrow\quad
E_i=\frac{c_{i,\rm in}-c_i}{c_{i,\rm in}}
=1-\frac{c_i}{c_{i,\rm in}},\qquad F_i=\frac{c_i}{c_{i,\rm in}}.
$$

For a removing region this gives 0<=E_i<=1. Zero inlet or inconsistent
plasma/blood concentration conventions need a separate domain statement;
this is not a general nonlinear-generation or stock formula.
**Implications / oracle:** first-pass branch probabilities and regional
reductions in Q-03/Q-04. A hand-calculated positive extraction balance is an
independent reference; it does not identify a general matrix Fabs.
**Manual edit:** replace (367) and reconcile (236) using the same explicit
inlet/outlet definitions. Preserve the restricted serial first-pass
interpretation of (237), not arbitrary recirculating entry counts.

### E-07 — Probability versus expected visit count

**Locator / existing target / issue:** F1 S1.4.2 p.77 after (376) calls
v_i|O a probability, yet (377) equates it to an expected visit count;
p.78 (380)/(381) use first-hit probability B^(i)_j,i for visits during
the current pass. First-hit probability does not count repeated visits.

**Established clarification:** v_i|O must mean expected number of visits
from origin O, not probability. The first-hit term equals the visit-count
expectation only when at most one visit to i occurs before absorption or
arterial mixing. The reduction cannot be applied unqualified to general
within-pass circulation.

**Derivation / choices requiring the author:** the transient matrix
$N=(I-Q)^{-1}$ already introduced at (378) sums expected visits before the
pass ends; B^(i) records whether i was hit first. Either restrict the pass
topology to at most one visit to the target, or rederive (380)/(381) using
expected within-pass counts with a consistent arterial renewal boundary.
For transient starting state j the corresponding renewal decomposition is
$v_{i|j}=N_{ji}+B_{j,\rm art}v_{i|\rm art}$, with N counting the initial visit
when j=i and B computed for the original absorbing pass. This explains the
missing count; it does not certify the entire arterial reduction, including
its construction of v_i|art.

**Implications / future oracle:** general block-flow MTTi/MRNi/MRTi in M1
does not depend on this disputed reduction. Any revised circulation formula
needs an independently enumerated jump-chain example with and without
repeated within-pass visits, plus positive boundary-flow integrals.
No new numerical validation was performed here.
**Manual edit:** correct the probability label now, but keep the general
formula revision at **AUTHOR_DECISION_REQUIRED** until the author selects
the topology restriction or approves a fully rederived renewal formulation.
Do not resolve D1–D7 through this separate presentation choice.

### N-01 — Finite-interval AUMC quadrature is a method choice

**Locator / existing target:** F1 S1.3.1 p.61 after (332): LULD applied to
t*c(t). M0.A records that PyxCybSim integrates $t^mc(t)$ with linear-up/
log-down interpolation of c.
**Issue:** different estimators, not a demonstrated universal source error.

**Justification:** even on a linear concentration segment, trapezoids of
t*c differ from the exact integral of t times that interpolant.
Log interpolation of t*c likewise differs from t times log interpolation
of c. Software agreement cannot choose the scientific convention.
**Recommended action / implications:** no forced replacement of the PDF's
finite-interval rule. State the actual rule in comparisons and use its own
antiderivative/refinement oracle. The E-02 analytic tail correction is
independent and still applies.
**Manual instruction:** do not change this sentence merely to match
PyxCybSim or claim PKNCA equivalence without a matched-method audit.

## 6. Items deliberately not to change

- Keep valid CybSim MLMA science and implementation descriptions. Exclusion
  from PyxCybSim V1 is a software boundary, not evidence that Modelica
  components, regional tracking or multi-layer execution are scientifically
  wrong. Preserve S1.4.2 mathematics; MTTi/MRNi/MRTi are mandatory M1.
- Do not replace mathematical direction normalization with PyxCybSim's
  _u_direction convention. Direction, effective administered amount and
  temporal shape remain separate. B/j/u already exist; no redesign is proposed.
- Do not rewrite valid general-C mathematics because current public APIs
  expose central-observable selections. C defaults, V1/Vc and central_idx
  ambiguity rules are proposed software contracts, not PDF errata. Clarify
  dimensions only where the scientific passage itself needs them.
- Do not replace amount-based MRT with generic concentration AUMC/AUC.
  Do not invalidate structural Vss=CL*MRT_system merely because elimination
  occurs peripherally.
- Do not change mrt_matrix, mrt_moments, Vss_moments tuple semantics, time
  horizons, VdStudy doses/observables, Lymph input direction, datasets or
  accepted article results through this ledger. The roadmap owns migration.
- Do not add public functions for every equation or production mrt.py,
  acc.py or accumulation.py. Exact structural metrics remain in
  core/metrics/ltimetrics.py; sampled metrics in core/metrics/moments.py.
  No production file is edited by this task.
- Do not delete source sections because D1–D7 propose software deferrals.
  All seven remain pending author approval. E-07 does not resolve any of them.
- Do not replace held infusion decimals with hand calculations or adopt
  them as test expectations before independent validation. No scientific
  tests, notebooks, R/PKNCA, OM/FMU, providers or book builds ran here.
- Dosage prescription/regimen optimization remains post-V1. Book Phase 9
  remains gated on Metrics code readiness; LLM and DB work remain unauthorized.

## 7. Revision identity and manual checklist

Applied revision identity: **not yet supplied; no revised PDF produced**.
New PDF SHA-256: **pending author revision/publication**.
Retain the original F1 hash and record applied, held, rejected or superseded
items when the new identity is available.

- [ ] Q-01 applied: (223)/(225) signs and causal/support qualification.
- [ ] Q-02 applied: small-period regime and exact-versus-asymptotic wording.
- [ ] Q-03 clarified: stock/gain/flow/fraction and identifiable Frel/Fabs.
- [ ] Q-04 clarified: four MRT objects and structural versus observable identity.
- [ ] Q-05 clarified: fixed phase, extrema and predose side conventions.
- [ ] Q-06 clarified: conditional MRT/terminal accumulation approximations.
- [ ] Q-07 numerical validation completed in M1/M2 before changing example values.
- [ ] E-01 terminal-area inequalities corrected with residue assumptions.
- [ ] E-02 AUMC tail power corrected.
- [ ] E-03 infusion centroid intermediate fraction corrected.
- [ ] E-04 resonant exponential sign corrected mode by mode.
- [ ] E-05 end-infusion coefficient distinguished from actual c(0).
- [ ] E-06 inlet/outlet extraction ratios reconciled at (236)/(367).
- [ ] E-07 author's restriction/rederivation decision recorded and independently checked.
- [ ] N-01 finite-interval quadrature preserved or separately justified.
- [ ] MRT terminology reconciled across S1.1.2, S1.3.2 and S1.4.2.
- [ ] MTTi/MRNi/MRTi terminology, normalized entry mean and bolus boundary checked.
- [ ] Fabs section corrected/qualified without inventing a general matrix fraction.
- [ ] Valid CybSim MLMA content preserved; PyxCybSim exclusion kept separate.
- [ ] Regenerated PDF hash recorded; no old hash reused for a new source.
- [ ] New PDF copied to doc/CybSimPKMetrics.pdf under separate author authorization.
- [ ] Ledger updated with applied revision identity, remapped locators and remaining holds.

## 8. Historical intermediate author revision — 2026-10-03 (then blocked)

This static verification supersedes the original recommendations only to the
extent recorded below. It does not mark M0 globally approved or authorize
M0C. The author has authorized whole-M0 approval and the exact D1–D7
deferrals, conditional on successful source verification; that condition is
not yet satisfied. No source PDF was edited by the agent.

- **M0 input / pre-correction revision:** F1 SHA-256
  746bc50dc11b8b249ce5e88e814b4eb39312795db364c63931f90b1ae279dfb1.
- **Current author-revised F1, pending successful closeout verification:**
  SHA-256 498f9221300561c364c1f2fb257fd03f35f0009a48c627d58b2b907bf713bc3b;
  1,497,689 bytes, 123 pages; tracked path doc/CybSimPKMetrics.pdf, locally
  modified. PDF metadata records creation/modification on 2026-10-03.
- **Closeout baseline:** main; HEAD and fetched origin/main both
  2a9921cd540d34037697bfbbc0a11241266aea80. Initial changes were F1 and the
  roadmap, plus this untracked ledger. No unrelated changes were present.
- **F2 unchanged:** SHA-256
  409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435.

New locators below belong to this 123-page revision, not the original PDF.
APPLIED AND VERIFIED IN REVISED F1 denotes static equation/text verification,
never numerical validation or blanket certification of surrounding material.

| Record | Static result in revised F1 | New locator / observed evidence |
|---|---|---|
| Q-01 | Periodic-resolvent correction APPLIED AND VERIFIED IN REVISED F1 | p.42 (222)/(224): I minus exp(K tau); p.41 (219)/(220) retain causal limits and stable geometric sum |
| Q-02 | PARTIALLY APPLIED — CLOSEOUT BLOCKER | pp.37–38 (207)/(209) correctly state the small-period expansion and large-period limit, but the p.35 case enumeration and p.38 third-case opening still contradict that correction; exact targets below |
| Q-03 | APPLIED AND VERIFIED IN REVISED F1 | pp.43–47 (228)–(245), especially p.46 (238)–(240): stock, input rate and integrated observable gain distinguished from Fabs; independent-reference/clearance identifiability stated |
| Q-04 | APPLIED AND VERIFIED IN REVISED F1 | pp.26–29 (147)–(159) and glossary; p.32 (180) structural identity; pp.77–78 (363)–(367) regional definitions; pp.85–88 (385)–(400) block balance, predose condition and MTT terminology |
| Q-05 | APPLIED AND VERIFIED IN REVISED F1 | pp.39–43 (214)/(218): separate fixed-phase, peak/minimum and predose estimands; undefined denominator and weighted-average qualification |
| Q-06 | Conditionality clarification APPLIED AND VERIFIED IN REVISED F1 | p.35 H0/h(0) expansion and two-exponential counterexample; pp.36–39 (200)–(213) restrictions and mode-by-mode truncation qualification |
| Q-07 | HOLD_FOR_NUMERICAL_VALIDATION | pp.70–71 (354)–(357) and two infusion bullets: author changed example decimals, but no independent M1/M2 numerical validation has been executed or supplied by this task |
| E-01 | APPLIED AND VERIFIED IN REVISED F1 | p.54 (284) and following AUC inequality: terminal area dominates; nonnegative-weight assumption precedes (283) |
| E-02 | APPLIED AND VERIFIED IN REVISED F1 | p.64 (333): final AUMC tail term has lambda_z squared |
| E-03 | APPLIED AND VERIFIED IN REVISED F1 | p.52 (271): input first moment divided by dose, yielding T_inf/2 |
| E-04 | APPLIED AND VERIFIED IN REVISED F1 | p.49 (255)/(256), continuing p.50: decaying resonant exponential and mode-by-mode coincidence |
| E-05 | APPLIED AND VERIFIED IN REVISED F1 | p.71 (357) and surrounding prose: explicit scale coefficient, distinguished from actual initial zero concentration |
| E-06 | APPLIED AND VERIFIED IN REVISED F1 | p.45 (235), p.79 (370): matched inlet/outlet extraction ratios and positive inlet domain |
| E-07 | APPLIED AND VERIFIED IN REVISED F1 — author adopts general expected-visit renewal derivation | pp.80–82 (380)–(384): N counts repeated visits, arterial restart distribution pi defines per-pass counts and sink probabilities, and (383)/(384) use N_ji |
| N-01 | NO_DOCUMENT_CHANGE_REQUIRED | p.64 prose after (333) retains LULD on t*c; no forced software-method substitution |

**E-07 resolution actually found:** option (b), with the restricted topology
also identified as a special case. The revised source sets
v_i|art = m_i|art/(1-p_art), where m_i|art = sum_j pi_j N_ji and
p_art = sum_j pi_j B_j,art, with positive absorption probability.
Equation (383) is v_i|j = N_ji + B_j,art v_i|art; (384) aggregates origins
using expected counts. Initial occupancy is counted when j=i. First-hit
probabilities are explicitly restricted to the at-most-one-visit reduction.
The preceding AUTHOR_DECISION_REQUIRED passage has been removed.
These analytic definitions preserve mandatory M1 MTTi/MRNi/MRTi scope;
they do not authorize CybSim MLMA infrastructure or execution machinery.

**Remaining Q-02 manual targets (same ledger issue, not a new campaign):**

1. Page 35, “Relationship Rbar – MRT_y”, sentence beginning “We distinguish
   three cases”: the enumeration still starts with MRT_y much smaller than
   tau and retains that inequality in the terminal-mode case. Align the
   enumeration with the corrected first-case small-period regime and the
   second-case terminal-dominance heading on p.37.
2. Page 38, “Third case (MRT_y approximately tau)”, opening paragraph:
   it still concludes “cannot apply the equation (207)”. This contradicts
   the immediately preceding correct statement that the monoexponential
   expression (207) may still be used at intermediate tau/MRT_y under its
   approximation assumptions. Restrict the prohibition to the small-period
   truncation (209), not the exact monoexponential expression.

Q-07's revised decimals are author source content, not agent-generated
replacements or validated test expectations. Its independent quadrature/ODE
and input-centroid obligations in M1/M2 remain mandatory. No additional
numerical values were calculated here.

No publication branch, staging, commit, push or promotion was performed in
this verification attempt. Complete source verification after the two Q-02
passages are reconciled, then resume the already authorized closeout workflow.

## 9. Final author-corrected canonical revision — 2026-10-03

**M0 — PASS / COMPLETE / AUTHOR APPROVED.** The author explicitly approved
whole M0 conditional on successful static source verification. The latest
manually supplied F1 satisfies that condition. All entries intended for
manual correction have been checked against the revised PDF; the two Q-02
contradictions recorded in section 8 are now resolved. This is documentary
equation/text verification, not numerical validation or certification of
unreviewed surrounding material. The original recommendations and derivations
above are retained; APPLIED AND VERIFIED IN REVISED F1 records their verified
application, rather than merely repeating a recommended correction.

| Revision | Identity |
|---|---|
| M0 input / pre-correction revision | doc/CybSimPKMetrics.pdf; 116 pages; SHA-256 746bc50dc11b8b249ce5e88e814b4eb39312795db364c63931f90b1ae279dfb1 |
| Post-M0 author-corrected canonical revision | doc/CybSimPKMetrics.pdf; 123 pages; 1,697,943 bytes; SHA-256 3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626; revision date 2026-10-03 |
| Unchanged F2 | doc/MainRevisitingVd.pdf; SHA-256 409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435 |
| PyxCybSim closeout baseline | main; HEAD and fetched origin/main 2a9921cd540d34037697bfbbc0a11241266aea80 |
| Closeout revision | Commit containing this dated record on codex/metrics-m0-closeout, message: Close Metrics M0 and revise scientific reference; exact SHA in Git history and publication report |

Both PDFs are tracked repository sources. The intermediate hash in section 8
identifies an earlier local revision, not the current canonical file. The
agent did not modify the PDFs. This ledger now serves as durable historical
manual-revision evidence and remains advisory, never a replacement source.
All locators in the following table refer to the current 123-page revision.

| Record | Static result in revised F1 | New locator / observed evidence |
|---|---|---|
| Q-01 | Periodic-resolvent correction APPLIED AND VERIFIED IN REVISED F1 | p.42 (222)/(224): I minus exp(K tau); p.41 (219)/(220) retain causal limits and stable geometric sum |
| Q-02 | APPLIED AND VERIFIED IN REVISED F1 | p.35 enumeration now uses tau much smaller than MRT_y and separately states terminal dominance; pp.37–38 (207)/(209) assign the small-period expansion correctly and Rbar tends to 1 for large periods; p.38 third case rejects truncation (209), not the conditional monoexponential expression (207) |
| Q-03 | APPLIED AND VERIFIED IN REVISED F1 | pp.43–47 (228)–(245), especially p.46 (238)–(240): stock, input rate and integrated observable gain distinguished from Fabs; independent-reference/clearance identifiability stated |
| Q-04 | APPLIED AND VERIFIED IN REVISED F1 | pp.26–29 (147)–(159) and glossary; p.32 (180) structural identity; pp.77–78 (363)–(367) regional definitions; pp.85–88 (385)–(400) block balance, predose condition and MTT terminology |
| Q-05 | APPLIED AND VERIFIED IN REVISED F1 | pp.39–43 (214)/(218): separate fixed-phase, peak/minimum and predose estimands; undefined denominator and weighted-average qualification |
| Q-06 | Conditionality clarification APPLIED AND VERIFIED IN REVISED F1 | p.35 H0/h(0) expansion and two-exponential counterexample; pp.36–39 (200)–(213) restrictions and mode-by-mode truncation qualification |
| Q-07 | HOLD_FOR_NUMERICAL_VALIDATION | pp.70–71 (354)–(357) and two infusion bullets: author changed example decimals, but no independent M1/M2 numerical validation has been executed or supplied by this task |
| E-01 | APPLIED AND VERIFIED IN REVISED F1 | p.54 (284) and following AUC inequality: terminal area dominates; nonnegative-weight assumption precedes (283) |
| E-02 | APPLIED AND VERIFIED IN REVISED F1 | p.64 (333): final AUMC tail term has lambda_z squared |
| E-03 | APPLIED AND VERIFIED IN REVISED F1 | p.52 (271): input first moment divided by dose, yielding T_inf/2 |
| E-04 | APPLIED AND VERIFIED IN REVISED F1 | p.49 (255)/(256), continuing p.50: decaying resonant exponential and mode-by-mode coincidence |
| E-05 | APPLIED AND VERIFIED IN REVISED F1 | p.71 (357) and surrounding prose: explicit scale coefficient, distinguished from actual initial zero concentration |
| E-06 | APPLIED AND VERIFIED IN REVISED F1 | p.45 (235), p.79 (370): matched inlet/outlet extraction ratios and positive inlet domain |
| E-07 | APPLIED AND VERIFIED IN REVISED F1 — author adopts general expected-visit renewal derivation | pp.80–82 (380)–(384): N counts repeated visits, arterial restart distribution pi defines per-pass counts and sink probabilities, and (383)/(384) use N_ji |
| N-01 | NO_DOCUMENT_CHANGE_REQUIRED | p.64 prose after (333) retains LULD on t*c; no forced software-method substitution |

**Final E-07 author resolution: option (b), expected visits with recurrence.**
The fundamental matrix N=(I-Q)^-1 counts repeated visits within a pass.
The arterial restart distribution pi defines
m_i|art=sum_j pi_j N_ji and p_art=sum_j pi_j B_j,art.
Positive absorption probability 1-p_art permits the renewal relation
v_i|art=m_i|art/(1-p_art). Equations (383)/(384) use
v_i|j=N_ji+B_j,art v_i|art and aggregate the origins. Initial occupancy is
included when j=i. First-access probabilities are explicitly confined to
the at-most-one-visit special case. The author has made the choice explicit;
no new inference about their intended topology is required.

**Q-07 remains HOLD_FOR_NUMERICAL_VALIDATION.** The author changed example
decimals in pp.70–71; that is not independent verification. Do not adopt them
as expected test values. M1 must independently check temporal-input moments
and centroid assumptions. M2 must check the infusion examples using
piecewise numerical quadrature and an independent ODE solve, with explicit
infusion start/end boundaries and convergence/error control. Compare exact
formulae and these independent oracles before treating example values as
validated. No replacement values, simulations or scientific tests were
generated or run during this closeout.

**Approved scope:** MTTi/MRNi/MRTi are mandatory M1 mathematical capabilities.
CybSim MLMA infrastructure, regional tracking components, Modelica mechanisms
and multi-layer execution remain excluded from PyxCybSim. D1–D7 in canonical
M0.G are now AUTHOR APPROVED DEFERRAL, exactly as defined there, without
enlargement. Historical pending labels in sections 1–8 do not override this
explicit author decision. M0C is READY FOR SEPARATE AUTHOR AUTHORIZATION /
NOT STARTED. No implementation or automatic continuation is authorized.

### Final manual-revision checklist

- [x] Q-01 periodic resolvent and causal qualifications applied and verified.
- [x] Q-02 regimes reconciled, including the two intermediate-review targets.
- [x] Q-03 integrated gain distinguished from identifiable Fabs.
- [x] Q-04 MRT terminology and structural identity clarified.
- [x] Q-05 fixed phase distinguished from extrema and predose estimands.
- [x] Q-06 conditional/asymptotic limits stated.
- [ ] Q-07 independent numerical validation completed in M1/M2 before accepting example values.
- [x] E-01–E-06 analytic/formulation corrections applied and verified.
- [x] E-07 repeated-visit derivation verified; MTTi/MRNi/MRTi terminology checked.
- [x] N-01 NO_DOCUMENT_CHANGE_REQUIRED preserved.
- [x] Author-regenerated PDF copied to doc/CybSimPKMetrics.pdf; current hash recorded.
- [x] Ledger records applied revision identity and remapped locators.
- [ ] Record future Q-07 numerical evidence under its separately authorized phase.
