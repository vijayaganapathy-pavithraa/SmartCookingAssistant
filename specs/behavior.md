# Agent Behavior Specification

This document defines the runtime behavior, decision-making processes, interactions, and fallback heuristics for the **Smart Cooking Assistant**.

## 1. What the Agent Does
The agent serves as an interactive culinary assistant targeting post-graduation youngsters who are learning to cook.
- **Recipe Parsing**: Extracts title, structured ingredients (name, quantity, unit), and step-by-step instructions from user-uploaded PDFs, text files, or raw text.
- **Ingredient Scanner**: Accesses the user's camera (webcam or mobile) to snap photos of ingredients, matches them against active recipe requirements, and explains culinary usage.
- **Cooking Guidance**: Guides the user sequentially, calculates step ingredients, activates automatic countdown timers based on text instructions, and reads steps out loud using voice synthesis.

---

## 2. Decision-Making Heuristics

The agent makes decisions using a combination of LLM capabilities (when Gemini API is active) and robust rules/heuristics (when Gemini API is offline):

```
                       [Ingredient Input Received]
                                    |
                            [Gemini API Active?]
                            /                \
                         (Yes)               (No)
                          /                    \
             [Run Multimodal Prompt]    [Search Mock DB / Filename]
             - Name, confidence, use     - Keyword-based matching
                          \                    /
                       [Compare with Active Recipe]
                                    |
                      [Confidence >= 0.85 Threshold?]
                       /                           \
                    (Yes)                          (No)
                     /                               \
     [Add directly to checklist]          [Flag: Requires Confirmation]
     - Mark as checked                    - Display prompt in UI
     - Display normal match info          - Explain agent's reasoning
                                          - Await Confirm/Reject input
```

### Key Decision Rules:
1. **Confidence Verification**: Any scanned ingredient with a confidence score $< 0.85$ must be flagged with `requires_confirmation: true`. The agent is forbidden from automatically ticking this ingredient off the user's checklist until the user confirms.
2. **Safety Warnings**: If an ingredient is identified as a common allergen or requires warning (e.g. uncooked meats), the agent must insert warning tips into the `how_to_add` instruction.
3. **No Blind Guesses**: If the image is extremely unclear or doesn't match any known ingredients in simulation mode, the agent returns an explicit low-confidence failure indicating it is unable to identify it safely.

---

## 3. Tool Usage & Capabilities
- **WebRTC Camera API**: Standard browser-level tool used to query media devices and stream video frames to a canvas.
- **Text-to-Speech (Web Speech API)**: System speech synthesizer used to read instructions to youngsters while hands are occupied.
- **PDF Text Extractor (pypdf)**: Backend python parser used to extract raw characters from uploaded files.
- **Generative AI Vision & Text Model (Gemini 2.5 Flash)**: AI model used to extract recipes from messy raw text and classify ingredients from camera feeds.

---

## 4. Expected User Interactions
1. **Recipe Loading**: User uploads a file or clicks a sample. The checklist and guided steps panel refresh.
2. **Servings Scaling**: User clicks `0.5x`, `1x`, or `2x` serving buttons. The checklist quantities adjust dynamically in real time.
3. **Webcam Scan**: User starts the camera, holds an ingredient up, and presses "Scan".
4. **Validation Dialog**: For low-confidence scans, the user clicks "Confirm" to accept the detection or "Reject" to discard it.
5. **Step Guidance**: User navigates steps using "Back" and "Next" and listens to the text read aloud. They can trigger/pause step timers.
