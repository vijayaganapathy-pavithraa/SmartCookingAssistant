# Security & Privacy Review

This document reviews the permissions, data boundaries, API key security, and privacy details of the **Smart Cooking Assistant** prototype.

---

## 1. Permissions & Access Control

### Frontend Browser Permissions
- **Webcam Access**: The application utilizes standard WebRTC (`navigator.mediaDevices.getUserMedia`) to query the user's camera.
  - **Scope**: Access is scoped purely to video capture during cooking.
  - **Consent**: Browser prompts for webcam permission on first click. Access is terminated when the camera is stopped or the tab is closed.
- **Microphone / Audio**: No microphone capture is currently implemented (audio synthesis uses browser SpeechSynthesis out-bound ONLY).

### Backend Host Permissions
- **Filesystem Access**: The server has read/write access to the current directory to serve static assets and load configuration. It does not access system directories.
- **Network Access**: The server requires internet access to send recipe and ingredient vision requests to the Google Gemini API.

---

## 2. Data Flow & Processing Boundaries

- **Recipe Uploads**:
  - Files (PDF, TXT) are parsed in-memory using `pypdf`.
  - The extracted text is sent directly to the Gemini API (or parsed locally).
  - Uploaded files are not permanently stored on the server's disk.
- **Camera Frame Scan**:
  - The webcam stream is captured as a base64-encoded image string *strictly* inside the browser canvas.
  - The base64 data is POSTed to the backend, decoded into a Python PIL Image in-memory, and sent to the Gemini Vision API.
  - Captured images are never saved to the server disk, maintaining user privacy.

---

## 3. API Key Management

- **Storage**: The Google Gemini API key is loaded from the `.env` file at runtime via `python-dotenv`.
- **Environment Handling**:
  - `.env` is listed in `.gitignore` to prevent committing secrets to Version Control.
  - `.env.example` is provided as a template containing dummy placeholders.
- **Fallback safety**: If the Gemini API key is absent, the backend safely switches to a mock local database to protect developers from crashes or leaking credentials.

---

## 4. User Privacy Guidelines

- **No Analytics Tracking**: The application does not collect user usage telemetry, location data, or recipes.
- **Webcam Protection**: The scan line and preview feed are rendered inside the client browser. No video streams are broadcast or recorded.
