# ZERO-G RELAY — ClawHunt 4625 | Gate 1 WIP delivery

**Honest status: WORK IN PROGRESS / NOT PASSED / NOT FINAL / RIGHTS OPEN.**

This repository is a sanitized, time-boxed engineering and art diagnostic package for project 4625: a 30-second, 3-shot space-station corridor story in which three astronauts relay and isolate a faulty power cell in weightless conditions.

## What is included
- **core/**: the sanitized r15 Blender 5.3.1 candidate (807 objects; procedural original geometry, rig and animated three-shot corridor) and the original Python source needed to inspect/rebuild it. Candidate SHA-256: 68eb3261dcb44fafe00560eb66e49cc66f5f9635fee5d476ae9aaa73a2a274a0. It was sanitized of machine/account strings; the raw zstd stream had zero byte hits for account/home-directory identifiers in the producer's check. This is not a warranty against coincidental binary strings.
- **previews/**: 24 low-resolution 640×360 diagnostic still frames rendered from the r15 candidate, plus any honest storyboard/diagnostic video produced before deadline.
- **reports/**: independent Art preflight for r14 and r15, independent verifier audit if present, plus the r15 sampled geometry diagnostic.

## What IS known
- The r15 build reopens to a reproducible procedural scene; parameteric IK solver reported zero deficits for 12 arm/leg chains (build-time diagnostic, not independent visual or full-mesh proof).
- A real evaluated-mesh BVH diagnostic covered **334 frames**, a union of key frames and dense neighborhoods. It found raw nonempty results that BLOCK a pass: (a) f110 A_Body × Battery_Shell, 42 polygon pairs on the free left-hand zone (9 prop-inside-char exit-proxy hits, max ≈10.9 mm; 0 char vertices inside prop); (b) f656–682 (27 consecutive sampled frames) B_Body × C_Body, 1326 polygon pairs on B left arm versus C right arm (ray-exit depth proxies are not signed penetration). (c) 2004 arm-frame rows had zero IK clamp deficits and evaluated wrist residual ≤0.321 µm; the separate legacy reconstruction formula reported larger residuals on some transition frames and is not used as a pass. These are diagnostic facts, not a full 720-frame release verification and NOT a pass. The earlier key20-only report was superseded by this dense334 result.
- Relative to r14, r15 adds a continuous skinned soft waist liner to reduce visible torso/pelvis gaps, moves A's cell into an outward one-hand presentation, separates the cast for the resolve, amplifies C's insertion wind-up, and shifts burst light toward amber. These are bounded attempts; see independent reports for the actual verdict.

## What is NOT done / known limitations
- **Independent Art / Verifier have not certified 0 Blocker / 0 Major.** The last complete independent Art report (r14) was FAIL: 2 Blockers, 4 Majors, 0 Minors. r15 independent re-review is included only if present; absence of a PASS must not be read as approval.
- No final 1080p render, no completed 720-frame native animatic from r15, no final mix, no ZIP final acceptance, no platform rights clearance. The 640×360 stills/video are diagnostic only.
- Creative/storyboard intent is documented in Gate 0 files but this repository is a delivery snapshot, not a claim of finished portfolio quality.

## Rights
Rights, contract, attribution and intended-use clearance remain **OPEN**. Nothing here is offered under a presumed license; original procedural source authored for this project is provided solely for project review/submission. Third-party names/trademarks are not claimed.

## Reproducibility
Core sources are plain text Python for Blender 5.3.1 with a local zstd library used only for sanitizing saved output. Paths in code are relative/project-scoped. No credentials, platform tokens, account env files, intake snapshots, commercial commercial terms, or machine logs are included. See manifest for SHA-256 values.
