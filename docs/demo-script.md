# RaastaVaani — 3-Minute Demo Video Script

**Target Duration:** 2 minutes 50 seconds (strictly under 3 minutes)  
**Visibility:** Public or Unlisted on YouTube  
**Rule:** Show the working product end-to-end; do not spend the video reading slides.

---

### 0:00 – 0:20 | The Real-World Problem
- **Visual:** Quick opening frame showing the RaastaVaani Driver Home screen on mobile viewport.
- **Narration:** "Over 70% of India's freight moves by road, mostly by small operators with 1 to 5 trucks. When a truck breaks down at night on NH-44, the driver has to coordinate a replacement truck and E-Way Bill Part-B update under tight CGST Rule 138(10) windows—without a laptop or English portal skills. RaastaVaani turns natural speech into validated, human-confirmed workflows."

### 0:20 – 0:45 | Launch & Multilingual Selection (Zero API Keys)
- **Visual:** Show `http://localhost:3000`, highlight the active voice provider badge (`BROWSER FALLBACK` / `DEMO MODE`), tap **हिन्दी (Hindi)**, show the microphone privacy note, and tap **ब्रेकडाउन बातचीत शुरू करें (Start Breakdown Conversation)**.
- **Narration:** "RaastaVaani boots from a single Docker Compose command with zero API keys required. It supports Hindi, Telugu, and English, with BHASHINI as primary provider and transparent browser voice and demo fallbacks."

### 0:45 – 1:30 | Voice Breakdown Report & Live Extraction
- **Visual:** Tap the large Microphone button (or clearly labeled Demo Mode Hindi step), speak/send: *"मेरी गाड़ी TS09 AB 1234 कामारेड्डी टोल के पास खराब हो गई है, टायर पंचर हो गया है."* Watch the **Extracted Breakdown Details** cards populate in real time with `Valid` badges and confidence scores while missing fields (`Replacement Vehicle`, `E-Way Bill`, `Remaining Distance`) remain clearly marked `Missing`.
- **Narration:** "As the driver speaks in Hindi, RaastaVaani extracts the existing vehicle, location, and breakdown reason—and immediately sees which mandatory fields are still missing."

### 1:30 – 2:00 | Conversational Clarification & Validation
- **Visual:** Assistant asks in Hindi for the replacement truck and E-Way Bill. Provide `TS08 CD 5678`, `123456789012`, and `180 किमी`. Show all 6 cards turning `Valid` and the workflow state advancing to `AWAITING USER CONFIRMATION`.
- **Narration:** "Notice the core safety rule: AI interprets speech, but deterministic rules validate Indian vehicle plates and 12-digit E-Way Bills. RaastaVaani never guesses or executes silently."

### 2:00 – 2:25 | Explicit Confirmation & Simulated Execution
- **Visual:** Highlight the amber banner (`SIMULATED — NOT SUBMITTED TO GSTN`), tap **Confirm All Details**, then tap **Run Simulated E-Way Bill Update**. Show the Simulation Reference (`RV-SIM-...`), Case ID, and timestamp.
- **Narration:** "Only after the driver explicitly confirms every critical identifier does the workflow engine run an idempotent simulated E-Way Bill update and record an immutable audit trail."

### 2:25 – 2:45 | Downloadable PDF Report & Fleet Dashboard
- **Visual:** Click **Download Simulation PDF Report**, open the generated ReportLab PDF showing Unicode Hindi/English details, audit trail, and the non-government simulation notice. Briefly switch to **Fleet Dashboard** to show the newly logged case in SQLite.
- **Narration:** "The driver and fleet owner immediately get a structured PDF report—clearly marked as simulated—and the case appears live on the Fleet Dashboard."

### 2:45 – 3:00 | Closing Statement
- **Visual:** Return to Driver Home showing Hindi, Telugu, and English selector.
- **Narration:** "India doesn't need another complex form for highway drivers. It needs a voice-first, human-confirmed workflow built for real operators. Thank you."
