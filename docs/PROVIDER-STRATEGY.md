# Inference provider strategy

## Baseline
CPU execution is the required baseline and must work on supported Windows systems without a vendor-specific GPU stack.

## Optional acceleration
AMD, NVIDIA and Intel providers may be offered when the selected runtime and model support them. Provider availability is determined by a real smoke test that executes representative tensor operations and, later, a representative model inference.

## Capability reporting
Report separately:
- detected hardware,
- installed runtime providers,
- providers that passed the smoke test,
- provider selected for the current model/job.

Never report a GPU as supported solely because it appears in a device list.

## Failure behaviour
If a provider fails to initialise or execute, record a concise diagnostic, fall back to CPU where possible and keep the service usable. Do not make GPU setup a prerequisite for installing or running PHASESHIFT.
