# Agent Workflows

This document outlines the workflows and step-by-step sequential interactions for the core features of the **Smart Cooking Assistant**.

---

## 1. Recipe Understanding Workflow
```
[User uploads PDF/Text File]
          │
          ▼
[Extract raw text from PDF/TXT]
          │
          ▼
   [Has Gemini Key?]
   ├── Yes ──> [Send to Gemini Model] ──> [Format structured JSON] ──┐
   └── No  ──> [Execute Local Regex]  ──> [Extract title/qty list]  ──┤
                                                                     │
                                                                     ▼
                                                          [Render ingredients checklist]
                                                          [Set current step = 1]
                                                          [Reset detected checklist status]
```

---

## 2. Ingredient Recognition and Matching Workflow
```
[User points Camera & clicks Scan] ──> [Capture base64 image]
                                                │
                                                ▼
                                     [Send POST payload to API]
                                                │
                                                ▼
                                        [Has Gemini Key?]
                                 ┌──────────────┴──────────────┐
                              Yes│                             │No
                                 ▼                             ▼
                      [Run Multimodal Vision]        [Analyze filename / hint]
                      [Generate JSON description]    [Query mock database entries]
                                 │                             │
                                 └──────────────┬──────────────┘
                                                │
                                                ▼
                                   [Calculate confidence score]
                                                │
                                                ▼
                                   [Compare with active recipe]
                                                │
                                                ▼
                                     [Is confidence >= 0.85?]
                                 ┌──────────────┴──────────────┐
                              Yes│                             │No
                                 ▼                             ▼
                      [Auto-check checklist]         [Prompt: Confirm/Reject]
                      [Display match info]           [Show Agent reasoning]
                                 │                             │
                                 │                      [User click Confirm?]
                                 │                     ┌───────┴───────┐
                                 │                  Yes│               │No
                                 │                     ▼               ▼
                                 └───────────────> [Check item]   [Discard scan]
```

---

## 3. Cooking Guide and Step Wizard Workflow
1. **Load step context**: For the current step, extract the step description.
2. **Text-To-Speech (TTS)**: Speak the description aloud using browser synthesis.
3. **Parse step durations**: If the step text has phrases like `cook for 5-7 minutes`, extract the duration and render the count-down timer.
4. **Determine active ingredients**: Check if any recipe ingredients are mentioned in the active step description. Highlight their scanned status (🟢 Scanned / 🔴 Missing) to assist the user.
5. **Progress tracking**: Display progress percentage on the guide progress bar.
