# PHASESHIFT-AI

PHASESHIFT-AI is the separately versioned local AI service — the replaceable brain for the PHASESHIFT DJ workstation.

## Responsibilities
- Track analysis: BPM, key, beatgrid, phrase and section structure.
- Track compatibility and transition planning.
- Set generation and DJ assistance.
- Optional stem-separation orchestration.
- Model catalogue access, installation, activation and rollback.
- Hardware/provider discovery with real inference smoke tests.

## Non-negotiable boundaries
- CPU inference is mandatory as a fallback; GPU acceleration is optional.
- Device enumeration does not prove that a provider works. Run a real smoke test.
- The service does not own audio devices, playback or real-time mixing.
- Long-running work is asynchronous and cancellable.
- Do not provide arbitrary code execution through model or plugin packages.
- Models are independently installed, versioned and rollback-capable.
- Bind the service to loopback and authenticate local requests.

## Initial implementation direction
Python 3.12; FastAPI or an equivalent HTTP framework; Pydantic contracts; ONNX Runtime where supported; provider-specific inference adapters; separate Windows executable packaging.

## Planned source layout

```text
src/phaseshift_ai/
  api/          routes and authentication
  jobs/         asynchronous job lifecycle
  analysis/     BPM, key, beatgrid, structure
  transitions/  compatibility and transition plans
  sets/         set construction
  stems/        source separation orchestration
  models/       registry and activation
  providers/    CPU / AMD / NVIDIA / Intel adapters
  contracts/    API schemas
tests/
docs/
```

The initial API contract is maintained in the PHASESHIFT repository at [API-CONTRACT.md](https://github.com/G4MERL1FE/PHASESHIFT/blob/main/API-CONTRACT.md). Contract tests will be added before the first production release.
