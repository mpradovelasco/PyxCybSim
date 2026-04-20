Date: 2026-04-20  
Area: tooling  
Topic: tooling-ai-shell-ps5-ps7

Objective:
Stabilize ai-shell deployment so ai-plan and ai-arch run correctly after installation in both Windows PowerShell 5.1 and PowerShell 7.
Preserve installer/profile behavior with minimal coherent script changes.

State:
- Done:
  - Patched argument forwarding in profile and wrapper scripts to avoid parameter-collapse/binding failures.
  - Patched installer for PowerShell 5.1 compatibility and host-profile legacy block cleanup.
  - Reinstalled ai-shell with force and validated cross-shell behavior.
- Validated:
  - PowerShell 7.6.0: ai-status, ai-plan "hi", ai-plan with -Files succeeded after explicit profile reload.
  - Windows PowerShell 5.1.26100.8115: ai-status, ai-plan "hi", ai-plan with -Files, and ai-arch "hi" succeeded in fresh powershell.exe process.
  - Get-Command ai-plan and Get-Command ask confirmed active definitions from current profile load.
- Pending:
  - None for the requested fix scope.

Issues:
- Remaining errors:
  - None observed in requested smoke tests.
- Fragile components:
  - User-local profile customizations can reintroduce shadowing if additional ai-shell function blocks are manually added to host-specific profiles.
- Missing information:
  - No automated regression test harness yet for ai-shell deploy/profile contracts.

Decisions:
- Keep canonical ai-shell function block in Documents/PowerShell/Profile.ps1 and keep host-specific profiles as loader-only.
- Use explicit named parameter forwarding for ai-plan/ai-arch wrappers across layers; avoid splatting-dependent behavior that can vary in practice.
- Preserve backend contract: map files using repeated --file and --read flags only; never pass -Files to aider CLI.
- Keep installer compatible with both PS5.1 and PS7 profile locations.

Files:
- ai-shell-deploy/install-ai-shell.ps1
- ai-shell-deploy/templates/profile.block.ps1
- ai-shell-deploy/templates/ai-plan.ps1
- ai-shell-deploy/templates/ai-arch.ps1
- ai-shell-deploy/templates/backend.ps1

Validation:
- .\ai-shell-deploy\install-ai-shell.ps1 -Force
- . $PROFILE
- $PSVersionTable.PSVersion
- $PROFILE
- Get-Command ai-plan
- Get-Command ask
- ai-status
- ai-plan "hi"
- ai-plan -Files core/scenarios/datasets.py "Explain the full pipeline from dose_events to dataset export, including unit handling"
- powershell.exe -NoLogo -Command '. $PROFILE; $PSVersionTable.PSVersion; $PROFILE; Get-Command ai-plan; Get-Command ask; ai-status; ai-plan "hi"; ai-plan -Files "core/scenarios/datasets.py" "Explain the full pipeline from dose_events to dataset export, including unit handling"; ai-arch "hi"'

Constraints:
- Maintain separation between canonical profile block and host-loader blocks.
- Validate only after explicit profile reload or fresh shell start.
- Support both Documents/PowerShell/* and Documents/WindowsPowerShell/* targets.
- Keep minimal-diff script edits focused on deploy/wrapper behavior.

Next step:
- Add a small automated smoke script that runs install + profile introspection + ai-plan/ai-arch checks for both pwsh and powershell.exe.

Notes:
- Previous failure was caused by stale legacy ai-shell function block in host-specific profile overriding the canonical updated block.
