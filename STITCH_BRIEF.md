# JARVIS — Stitch Design Brief

Paste relevant sections into Stitch's prompt window. For best results, generate **one screen at a time** with the global identity section (parts 1-4) included every time + the specific screen prompt.

---

## 1. Product (one-paragraph anchor — paste in every prompt)

JARVIS is a Windows desktop personal AI assistant in the spirit of Iron Man's Jarvis. Voice-first activation ("Hey Jarvis" wake word), backed by Claude Sonnet and GPT-4o. It lives in two windows: an always-on-top **compact overlay card** (Siri-style) that pops up when activated and auto-dismisses after replying, and a **full chat window** with sidebar navigation for deeper interaction (history, settings, dashboard). It calls the user "boss" and feels like a present, intelligent companion — not a productivity tool.

---

## 2. Visual identity — keywords to anchor every prompt

`holographic` · `sci-fi HUD` · `Apple Intelligence` · `iOS 18 Siri` · `Iron Man Jarvis` · `glassmorphism` · `dark navy + cyan glow` · `liquid metaball orb` · `HUD corner brackets` · `rotating rim glow` · `cinematic` · `voice-first`

**Vibe in one sentence:** A living holographic assistant that feels equal parts Siri's smooth elegance and Tony Stark's HUD intensity. Never feels like a productivity app — always feels like an AI companion.

---

## 3. Color palette (use exactly these tokens)

| Token | Hex / RGBA | Use |
|-------|------------|-----|
| `--bg-app` | `#030810` | App background, deepest layer |
| `--bg-elevated` | `#040A14` | Sidebar / elevated surfaces |
| `--card-glass` | `rgba(6,10,22,0.92)` | Cards over backdrop blur(28px) |
| `--accent-primary` | `#00B4D8` | Primary cyan accents, borders |
| `--accent-secondary` | `#48CAE4` | Hover, secondary glow |
| `--accent-glow` | `rgba(0,180,230,0.35)` | Outer glows, halos |
| `--text-main` | `#D0E8F2` | Body text |
| `--text-bright` | `#E5F4FB` | Display text, greetings |
| `--text-dim` | `rgba(208,232,242,0.4)` | Labels, hints |
| `--glass-border` | `rgba(0,180,216,0.18)` | Card borders |
| `--success` | `#00C7B0` | "Listening" state |
| `--warn` | `#FF6B6B` | Stop button, errors |

**Orb gradient (Apple Intelligence palette — use exactly these 5 colors for metaball blobs):**
- `#4080FF` blue
- `#BF40F2` purple
- `#FF3B7C` pink
- `#FF8C40` orange
- `#00C7B0` teal

**Rim glow (rotating conic gradient):** Cycles through the orb palette above, 4s linear rotation, glow opacity 1 when active, 0 when idle.

---

## 4. Typography

- **UI / body:** `-apple-system, 'Segoe UI', system-ui` — 13px regular
- **Display / greeting:** `'Outfit', sans-serif` — 36px light (300), letter-spacing -0.3px, gradient text fill
- **Status labels:** uppercase, letter-spacing 0.09em, 700 weight, 10.5-11px
- **Code blocks:** `'JetBrains Mono', monospace`

---

## 5. Core components inventory

### Metaball Orb (the soul of JARVIS)
- 5 colored radial-gradient blobs (`#4080FF`, `#BF40F2`, `#FF3B7C`, `#FF8C40`, `#FFC050`)
- SVG `feGaussianBlur` + `feColorMatrix` gooey filter merges them into one liquid shape
- Each blob orbits on independent elliptical paths with sine perturbation
- Outer **rotating conic-gradient rim** (Apple Intelligence colors), masked to show only as border
- Inner white specular highlight upper-left, glassy 3D feel
- Subtle outer halo / glow extending past the orb body
- **States:** `idle` (slow drift), `listening` (medium green-shifted), `thinking` (fast purple-shifted), `speaking` (rhythmic pink-shifted)
- Two sizes: **72px** in overlay, **100px** on welcome screen

### Overlay Card (always-on-top, Siri-style)
- Dimensions: **420 × 180px**, frameless, transparent window
- Position: bottom-right of primary display, 20px margin
- Card: `rgba(6,10,22,0.92)` background, 22px border-radius, backdrop-filter blur(28px)
- Layout (horizontal): `[Orb 72px] [Status + Reply text] [3 stacked icon buttons]`
- **Status line:** uppercase 11px label ("LISTENING", "THINKING", "SPEAKING") in state-tinted color
- **Reply line:** 13px body, 3-line clamp, streams as JARVIS speaks
- **Buttons:** Expand (open full chat), Stop (interrupt TTS), Dismiss (close overlay)
- **HUD chrome:** 4 corner brackets (cyan), top scanline accent
- **Rim glow:** rotating conic gradient on card edge — invisible idle, fades in when active
- Animations: slide-up cubic-bezier(0.34,1.48,0.64,1) on appear, fade-down on dismiss

### Main Chat Window
- Dimensions: 420 × 660 default, resizable, min 360 × 520
- Custom frameless title bar with: model selector pill, theme toggle, minimize/maximize/close
- **Left sidebar (60px wide):** vertical nav stack with icons + labels
  - Chat, Dashboard, History, Conversations, API Usage, Settings
  - Bottom: mic toggle, new chat button
- **Main content:** swappable pages, fade transitions
- **Status bar (bottom):** mini orb (24px canvas), status text, waveform during voice

### Message Bubble
- Avatar (24px circle with letter "A" for assistant, none for user)
- Role label: "JARVIS" or "You" in accent color, 10.5px uppercase
- Content: 14px body text, markdown rendering (headers, code blocks with copy button, lists, tables)
- Code blocks: monospace, language-tagged, syntax-highlighted via highlight.js
- User messages: right-aligned bubble, accent-tinted background

### Input Box (bottom of chat)
- Glassmorphism card, 8px from edges
- Layout: `[Attach 📎] [Textarea] [Mic 🎙] [Send/Stop ▶/■]`
- **Send button swaps to red pulsing Stop button** when JARVIS is thinking/speaking
- File attach bar appears above input when files are pending
- Drag-and-drop overlay covers the whole window during drag

### Welcome Screen (chat empty state)
- Centered metaball orb (100px) with rings (118, 148, 188px) spinning at different rates
- Greeting in 36px Outfit gradient text: "Good morning, boss." (time-adaptive)
- Subtitle: "Ask me anything, or press Ctrl+J to go hands-free."
- Suggested action chip grid below — categorized (Productivity, Creative, System, etc.)

---

## 6. Per-screen Stitch prompts (paste these one at a time)

### A. Overlay Card (highest priority — this is JARVIS's signature)
```
Design a compact always-on-top desktop overlay window for an AI assistant named JARVIS.

Dimensions: 420px wide × 180px tall, frameless, transparent background.
Position: appears in bottom-right corner of screen.

Layout (horizontal, left to right):
1. Metaball orb on the left (72px). Liquid multi-color blob with blue/purple/pink/orange/teal gradients merging via gooey filter. Outer rotating rainbow rim. Inner white specular highlight.
2. Center column: status label in uppercase (e.g., "LISTENING") + streaming reply text below (max 3 lines, 13px).
3. Right column: 3 small stacked icon buttons (24x24): expand to full chat, stop, dismiss.

Background: dark glassmorphic card rgba(6,10,22,0.92) with backdrop blur(28px), 22px rounded corners.
Border: 1.5px conic-gradient (cycling through #4080FF, #BF40F2, #FF3B7C, #FF8C40, #00C7B0) rotating slowly — like iOS 18 Apple Intelligence.
HUD corner brackets in 4 corners (cyan #00B4D8).
Top edge: subtle horizontal scanline gradient.

Mood: holographic, Iron Man Jarvis, Apple Intelligence. Living and animated, not static.
```

### B. Welcome Screen
```
Design the welcome / empty state of an AI assistant chat window named JARVIS.

Centered composition:
1. Top: large 100px metaball orb with 3 concentric thin rings around it (118, 148, 188px diameter) rotating at different speeds. Orb has Apple Intelligence colors (blue/purple/pink/teal) merging like liquid via gooey filter.
2. Below orb: greeting in large 36px Outfit Light font — "Good morning, boss." — gradient text fill (cyan to white).
3. Subtitle in 14px dim text: "Ask me anything, or press Ctrl+J to go hands-free."
4. Below: 4-column grid of suggested action chips, grouped by category (Productivity, Creative, System, Memory). Each chip is small pill with icon + label.

Background: deep navy #030810 with subtle dot grid pattern (radial-gradient dots at 28px intervals, very faint cyan).

Mood: cinematic, calm, premium AI assistant. Negative space generous. Not cluttered.
```

### C. Settings Page
```
Design a settings page for JARVIS desktop AI assistant. Single-column scrollable layout, max-width 480px centered.

Section blocks (each in a glass card):
1. PROFILE — name, city, college, year+branch (row), goals, interests (text inputs)
2. PERSONALITY — pill toggle row: [Jarvis] [Concise] [Friendly] [Custom]. Below: textarea for custom instructions.
3. VOICE — engine pill toggle [Edge TTS — Free] [ElevenLabs — Premium], then voice dropdown / API key input
4. BEHAVIOUR — wake word toggle switch, history limit number input
5. WHAT I REMEMBER — vertical list of remembered facts with ✕ delete buttons per item

Style: dark glassmorphism, cyan accents, generous padding. Section titles uppercase 12px letter-spaced. Save button bottom-right, gradient cyan.

Mood: clean, premium settings panel — like macOS System Settings meets Iron Man HUD.
```

### D. Dashboard
```
Design a dashboard page for JARVIS desktop AI assistant.

Grid of glass cards:
1. Top row (3 cards): "Today's cost" with $ amount, "API calls today" with count, "Total messages" count
2. Spend sparkline — 7-day mini line chart in cyan, with $ total this week
3. Recent activity feed — last 5 conversations as small rows (avatar dot, snippet, timestamp)
4. World clock row — 3 timezones (local, India, Toronto) in mini cards

Background: dark navy. Each stat card has subtle backdrop blur, cyan accent number, dim label.

Mood: command center / mission control feel. Data-dense but elegant.
```

### E. Chat View (conversation in progress)
```
Design the active chat view of an AI assistant named JARVIS.

Layout:
- Top: minimal title bar with model selector pill ("GPT-4o Mini" with dot), window controls right
- Left: 60px slim sidebar with vertical nav icons (Chat selected/highlighted)
- Main: scrollable message list
  - User messages: right-aligned, cyan-tinted glass bubble
  - JARVIS messages: left-aligned, "JARVIS" label + avatar dot, markdown body with code-block syntax highlighting
- Bottom: input box (glass card) with: attach 📎, textarea, mic 🎙, send arrow (or red pulsing STOP square when JARVIS is replying)
- Tiny status bar above input: mini 24px orb + status label + waveform animation when listening

Mood: focused conversation. Calm. The orb in the corner pulses showing JARVIS is alive even between turns.
```

### F. History / Conversations Sidebar
```
Design a slide-out history panel inside an AI assistant app.

- Header: "Conversations" + search input + clear-all button
- List of past conversations as compact cards: title (first user message snippet), timestamp, message count
- Active conversation highlighted with cyan left-border + tinted background
- Hover state: subtle cyan glow
- Bottom: "New conversation" button (cyan gradient)

Mood: ChatGPT-style history but with the JARVIS dark/cyan aesthetic.
```

---

## 7. Aesthetic rules — do / don't

### Always
- Dark backgrounds (`#030810`)
- Glass cards with backdrop blur
- Cyan as the primary accent, not blue
- Generous spacing, large click targets
- Subtle animations everywhere (hover glows, pulse states)
- HUD corner brackets to feel "computery"
- Orb is alive — never static

### Never
- White backgrounds
- Flat material design — no
- Pastel colors
- Loud red/yellow alerts (use cyan/teal even for warnings, red only for destructive)
- Cluttered layouts
- Static UI — JARVIS feels alive, even idle

---

## 8. Workflow recommendation

1. Take screenshots of your current overlay + welcome screen
2. Upload them to Stitch as **style reference**
3. For each new screen: paste sections 1-4 + the matching screen prompt from section 6
4. Iterate one specific element at a time ("redesign the dashboard stat cards") rather than whole pages
5. Export designs as PNG / SVG, then ask Claude Code to implement
6. Keep what already works (the metaball orb, the overlay rim glow) — only redesign what feels weak
