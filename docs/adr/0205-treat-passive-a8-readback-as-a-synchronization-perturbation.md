# ADR 0205: Treat passive A8 readback as a synchronization perturbation

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1026
- Production behavior changed: no

## Context

WP1025 found high-chroma corruption in the top scanlines of an ordinary A8
main-display frame. WP1026 placed captures immediately before and after the one
ordinary cloud draw. It changed no render state and added no draw.

The accepted run passed every route gate and contained none of WP1025's 22,291
high-chroma or 2,255 saturated-primary pixels. The cloud boundary itself changed
only 5,344 pixels, all by the exact RGB delta `(0,-1,-1)`, in bounds
`[0,0,1279,46]`.

However, each nominally passive frame capture copies the 720-line display in
four bands of at most 199 rows. Every band uses `rsxSetTransferImage` followed
by `rsxFinish`. The pre-capture therefore inserts four transfer-and-finish
barriers before the ordinary draw, and the post-capture inserts four more before
later frame work.

## Decision

Accept the run as evidence that the A8 failure is synchronization, transfer, or
cache sensitive. Do not accept it as localization of the corruption to the
cloud draw or to later UI/presentation work. The capture is not observationally
neutral because the exact corruption under investigation is not reproduced.

Retain the WP1025 rejection of A8 as a production repair. WP1027 will isolate
synchronization by issuing one `rsxFinish` immediately before the ordinary A8
cloud draw, with no transfer, readback, duplicate draw, clear, or render-state
change.

## Consequence

If finish-only suppresses the corruption, synchronization alone is sufficient
to explain the WP1025/WP1026 difference. If corruption remains, the next probe
must isolate the transfer/readback or cache effect.

No hardware package or hardware test is requested. RPCS3 remains implementation
evidence only, and the separate single-player and TES3MP physical visible-world
gates remain open.
