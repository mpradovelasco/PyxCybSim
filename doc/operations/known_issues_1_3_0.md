# Known issues in PyxCybSim 1.3.0

The corrections documented here are available in the verified stable release
[PyxCybSim 1.3.1](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.3.1).
See the release notes for migration from 1.3.0 and the DG03 compatibility change.
Use the checks below to decide which previously computed studies need review.
[Release notes](release_notes_1_3_1.md) · [Verification record](../validation/pyxcybsim_1_3_1_public_release.md)

Review **R197 and R208 first** if a study uses approximate boluses or delayed infusions. In the verified cases, execution could finish normally even though the simulation received a different amount or started receiving it earlier than intended.

This notice covers the [v1.3.0 release source](https://github.com/mpradovelasco/PyxCybSim/tree/v1.3.0), commit `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. The numerical cases below were reproduced from matching source in the development environment. The tutorial also has distribution-payload evidence as described below. Consult the release record for the scope of installed and portable product checks. [Reproduction summary](../validation/post_book_01/PB01-C2-dynamic-reconciliation.md) · [Verification outcomes](../validation/post_book_01/empirical-verification-results.tsv) · [Release record](../validation/pyxcybsim_1_3_public_release.md)

## Dose amount and timing

### R197 · Approximate bolus with mixed time units

When a bolus is approximated as a short infusion (`short_infusion`), expressing its duration in a unit different from the model time coordinate can change how long the input is applied. The compiler can calculate the correct rate and still place the end of the pulse at the wrong time.

In an hour-based model, a 60 mg test dose starting at time zero with a duration of 6 min produced 600 mg/h for **6 h**, for a compiled total of **3,600 mg**. Expressing the same duration as **0.1 h**, with the event time fields in hours, gave 600 mg/h for 0.1 h and the intended 60 mg. Other equivalent duration representations produced both excess and insufficient amounts in this fixture.

**Check affected studies.** For this route, express the event times and duration coherently in the model's time coordinate. Recheck the compiled start, end and rate, and integrate the administered input over its support. Apply the unit conversion to the time fields that share that coordinate. The verified control uses hours in an hour-based model. [CV05 and F0002](../validation/post_book_01/empirical-verification-results.tsv)

**Corrected in 1.3.1 by PBM-01.** The compiler converts the bolus duration to model time when placing the end of the pulse. The focused source validation passed all 35 tests. The published v1.3.0 artifacts remain affected. [PBM-01 acceptance](../pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-01--2026-12-11)

### R208 · Delayed infusion with automatic grouping

In the demonstrated linear and hybrid/split routes, automatic grouping can apply an infusion channel before its first scheduled event. Both the timing of exposure and the dose integrated by the model can change. Background input or synthesis can already be active before the event, so inspect the delayed infusion's contribution separately.

| Demonstrated route | Scheduled infusion and intended amount | Total in grouped event channel |
| --- | --- | ---: |
| Linear | 150 mg/h from 24 to 26 h, 300 mg | 3,900 mg |
| Hybrid/split | Equivalent of 165 mg/h from 120 to 121 h, 165 mg | 19,965 mg |

The explicit direct-channel controls used the intended start and end and recovered the intended amounts in those fixtures. The linear example also showed a changed central amount at 1 h, and the hybrid example showed a pre-onset depot contribution.

**Check affected studies.** Confirm the event channel and its mapping to the model. Check its value before onset, support through termination, amount and resulting trajectory against a correctly configured direct-channel run or an independent propagation reference. Verify background and synthesis separately. Direct-channel equivalence was checked in the listed fixtures. [CV06, F0003 and F0004](../validation/post_book_01/empirical-verification-results.tsv)

**Corrected in 1.3.1 by PBM-02.** Automatic grouping applies the event channel only over its scheduled support. Background inputs and general trajectories retain their endpoint semantics. The already published v1.3.0 artifacts remain affected. [PBM-02 acceptance](../pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-02--2026-12-11)

- **Linear.** The central event channel delivered 300 mg over `[24, 26) h`. The trajectory agreed with the independent piecewise matrix solution and the direct-channel run.
- **Hybrid/split.** The depot event channel delivered the molar equivalent of 165 mg over `[120, 121) h`. The depot contribution was zero before onset and the trajectory agreed with the closed-form depot solution and the direct-channel run. The separate synthesis channel retained its rate.

## Nonlinear trajectories and sampled moments

### R170 · Nonlinear state jump between report times

When a physical state jump occurs between reports, the nonlinear route can start the next integration at the first subsequent report time using the state immediately after the jump. This omits the propagation between the event and that report.

For a 30 mg jump at 120 h with the next report at 120.24 h, the depot amount was 49.102317650855 mg there. The analytical reference was 48.950336152733 mg. Including the physical event in the report grid brought the error at the corresponding control point to about 8 × 10⁻⁹ mg.

**Check affected studies.** Compare physical event times with the reporting grid and verify the first subsequent state against propagation from the event. Including the event in a suitable report grid was a verified control for this profile. Preserve the study horizon and check its first post-event point after changing the grid. [CV04 and F0001](../validation/post_book_01/empirical-verification-results.tsv)

**Corrected in 1.3.1 by PBM-03.** The nonlinear engine resumes integration from the physical event time with the post-jump state and returns results on the requested reporting grid. **The already published v1.3.0 artifacts remain affected.** Positivity and scale-sensitive numerical accuracy remain separate concerns under R171. [PBM-03 closeout](../pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-03--2026-12-11)

### R249 · Overlapping domains in legacy sampled moments

In affected legacy sampled-moment routes with extrapolation, the observed profile may be integrated past the time from which the fitted tail is added. Both contributions then cover part of the same interval. AUC and AUMC can change through the legacy `moment`, `auc` and `aumc` functions. Dependent calculations through `CL_moments` and `Vss_moments` can change as well.

With hourly samples of `exp(-t/5)` through 14 h and a supplied zero at 15 h, the legacy calculation integrated the observed profile through 15 h and added a tail from 14 h onward. It returned AUC 5.030405 and AUMC 25.435805 in concentration × h and concentration × h², respectively. Independent integration identifies the overlap on 14–15 h. The expected result for a disjoint calculation depends on the scientific treatment of the terminal sample and on the chosen extrapolation boundary.

**Check affected studies.** Record the last observed integration time, the terminal fit and the actual extrapolation start. Verify those domains independently and check whether the intended infinite-horizon estimator is admissible for the supplied profile. Preserve the supplied values and the intended estimand during that review. The tested v1.3.0 infinite-horizon routes, `MRT_moments` with `tail=True` and `Rbar_moments` with `mode="single_dose"` and `tail=True`, already reject this terminal-zero profile. [CV08 and F0006](../validation/post_book_01/empirical-verification-results.tsv) · [Integration domains and numerical controls](../validation/post_book_01/contract-decisions.md#cdec-01--r249-y-los-dominios-de-integración)

**Corrected in 1.3.1 by PBM-05.** The integrated exponential tail starts at the last observed time with the measured positive concentration there. The fit requires an admissible declining, contiguous suffix. The observed window is integrated in full and the two domains are disjoint. **The already published v1.3.0 artifacts remain affected.** [PBM-05 closeout](../pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-05--2026-12-11)

**DG03 compatibility in 1.3.1.** An inadmissible `tail=True` request raises `ValueError`, including calls that use this default and previously could return a finite result silently. The bounded M1/M2 harmonization applies the same candidate admissibility to the integrated tail in `MRT_moments` and single-dose `Rbar_moments`. A candidate containing an interior nonpositive observation is rejected. Adaptive selection can choose a later admissible suffix while keeping the observed integration window. Explicit `tail=False` retains its existing finite-window estimand. Observed-cycle accumulation and the independent slope-fitting contract of `VCLz_moments` retain their existing semantics. [Approved DG03 contract](../pyxcybsim_corrective_maintenance_roadmap.md#pbm-04--contrato-de-cola-de-momentos-legacy)

## Study construction and tutorial

- **R236 · Expert study node.** In v1.3.0, compilation of a valid expert-wrapped grid can raise `TypeError`. The 2 × 3 reference grid expanded successfully through a direct `SweepPlan` and the ordinary `StudyPlan` grid route, yielding six cases in the same order. For an equivalent study on v1.3.0, use one of those verified routes and compare the case identities, parameters and metadata. [CV07 and F0005](../validation/post_book_01/empirical-verification-results.tsv)

  **Corrected in 1.3.1 by PBM-06.** The compiler accepts structurally valid expert sweep nodes and reuses the supplied node in the sweep plan. The three CV07 routes match on case identity, order, overrides and metadata. The runner continues to reject unknown override keys under its default strict policy. **The already published v1.3.0 artifacts remain affected.** [PBM-06 closeout](../pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-06--2026-12-11)
- **R40/R202 · Distributed sweep tutorial.** In v1.3.0, `Sweep_Runners.ipynb` passes `subject_id` as a model parameter and the runner rejects the unknown override. Use case metadata for subject and therapy identity and reserve overrides for parameters declared by the model. The v1.3.0 source notebook matches the D1 payload, and Gate F records payload parity for D2. The reproduction ran isolated notebook copies in the development environment. [S01 and F0007](../validation/post_book_01/PB01-C2-dynamic-reconciliation.md#oráculos-nativos-y-externos)

  **Corrected in 1.3.1 by PBM-07.** The tutorial carries subject, therapy and administration context as case metadata. Its joint sampling example stores `DiseaseGrade` in metadata and `CL` in model overrides, with all ten sampled pairs preserved. The tutorial ran all 22 code cells and produced 18 successful grouped results, six per therapy, in both the development-source run and the verified 1.3.1 D1 run using the bundled IPython. **The already published v1.3.0 artifacts remain affected.** [Corrected tutorial in v1.3.1](https://github.com/mpradovelasco/PyxCybSim/blob/v1.3.1/experiments/tutorial/Sweep_Runners.ipynb) · [PBM-07 closeout](../pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-07--2026-12-11)

For saved results, review the actual inputs, route, time grid and estimator used by a study. Prioritize a recheck where those conditions match and the affected quantity matters to a conclusion. The numerical values above describe specific fixtures. Record any reanalysis with its source version, inputs and estimator.
