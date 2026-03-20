# CS-06: The GPUTooOldForTriton Cascade

## Source
- Governance section: S13
- Original incident date: January 2026
- Related PIR/AAR: None

## The Failure
**What happened:** An agent pushed a LoRA fine-tuning notebook to a cloud platform. The kernel started training successfully but crashed at the first forward pass.

**Error message:** `GPUTooOldForTriton`

**Platform:** Cloud notebook platform (P100 GPU assigned)
**GPU:** P100 (CUDA capability 6.0)

## Root Cause
1. **Silent GPU assignment**: The platform assigned a P100 GPU (CUDA 6.0) despite a T4 being expected
2. **Deep framework dependency**: The training framework internally used Triton for fused operations, which requires CUDA capability >= 7.0
3. **No pre-flight check**: The notebook did not validate GPU capability before training
4. **Invisible requirement**: The Triton-CUDA requirement was not documented in the framework's README

## The Fix
1. Add explicit GPU capability check with graceful degradation in Cell 1
2. Disable torch.compile when CUDA capability < 7.0: `os.environ["TORCH_COMPILE_DISABLE"] = "1"`
3. Set `torch_compile=False` in TrainingArguments
4. Set framework-specific compile disable environment variables before any imports

## Governance Rules Created
| Rule | ID | Summary |
|------|----|---------|
| GPU Capability Gate | S13.1 | Explicit capability check with graceful degradation |
| torch_compile=False | S13.2 | Disable torch compilation for CUDA < 7.0 |
| Environment Variable Override | S13.3 | Set compile-disable vars before imports |

## Triage Signature
**Error taxonomy category:** RESOURCE.GPU_OLD, ENV.TRITON
**Detection regex:** `GPUTooOldForTriton|CUDA capability.*too low|compute capability`
**Time to detect:** Minutes (crashes at first forward pass)
**False positive risk:** LOW

## Prevention
The check skill's GPU capability gate (S11.1) validates CUDA capability before push. The `preflight_check.py` script flags missing GPU checks as a WARNING.
