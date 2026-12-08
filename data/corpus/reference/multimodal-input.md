# Blue Whale image input specification

Intended input specification, not verified extraction quality.

Source: docs/multimodal-spec.md.

## 1. Overview & Goal
Extract structured project decisions (project name, database, framework) from sanitized screenshots or staged photographs containing fictional text to support conversational state recovery.

## 2. Input Contract & Pre-processing
- **Input:** Image file (PNG/JPG) under 2MB.
- **Pre-processing:** Downscale image so that its longest edge does not exceed 1024 pixels, preserving aspect ratio.
