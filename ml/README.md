# Machine learning integration

This project provides the integration boundary for a supervised student dropout model.

## Planned workflow

1. Validate the student record.
2. Apply the exact preprocessing pipeline used during training.
3. Load the approved model artifact.
4. Generate probability and explanation output.
5. Save prediction results and alert metadata.
6. Record audit events.

## Current status

No production model artifact or dataset has been included in this workspace. The implementation is ready for the service boundary, but a training run and artifact deployment are still required.
