"""API integration with persistent conversation history, supporting Anthropic and OpenAI natively."""

import json
import logging
import re
import threading
from datetime import datetime
from collections import deque
from pathlib import Path

import anthropic
import openai

import config
from cost_tracker import log_claude_usage
from memory_manager import get_preferences
from tool_schemas import get_anthropic_tools, get_openai_tools

logger = logging.getLogger(__name__)

_anthropic_client = None
_openai_client = None

def _get_anthropic():
    global _anthropic_client
    if _anthropic_client is None:
        _anthropic_client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY, timeout=30.0)
    return _anthropic_client

def _get_openai():
    global _openai_client
    if _openai_client is None:
        _openai_client = openai.OpenAI(api_key=config.OPENAI_API_KEY, timeout=30.0)
    return _openai_client

HISTORY_FILE = config.MEMORY_DIR / "conversation_history.json"
ARCHIVE_DIR = config.MEMORY_DIR / "conversations"
_history = deque(maxlen=config.HISTORY_LIMIT)

def _load_history():
    if HISTORY_FILE.exists():
        try:
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            _history.clear()
            for msg in data[-config.HISTORY_LIMIT:]:
                _history.append(msg)
        except Exception as e:
            logger.warning("Could not load history: %s", e)

def _save_history():
    tmp = HISTORY_FILE.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(list(_history), ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(HISTORY_FILE)
    except Exception as e:
        logger.warning("Could not save history: %s", e)

_load_history()

def _get_realtime_context() -> str:
    """Compact situational awareness block — time, active window, idle gap."""
    now = datetime.now()
    parts = [now.strftime("%A %I:%M %p").lstrip("0")]

    try:
        from system_control import get_active_window
        win_info = get_active_window()
        if win_info and win_info.startswith("Active window: "):
            title = win_info.replace("Active window: ", "").strip()
            if title and title.lower() != "no active window detected.":
                parts.append(f"app: {title[:60]}")
    except Exception:
        pass

    if _history:
        last = _history[-1]
        ts_str = last.get("ts")
        if ts_str:
            try:
                last_dt = datetime.fromisoformat(ts_str)
                delta = (now - last_dt).total_seconds()
                if delta > 60:
                    if delta < 3600:
                        parts.append(f"idle: {int(delta // 60)}m")
                    elif delta < 86400:
                        parts.append(f"idle: {int(delta // 3600)}h")
                    else:
                        parts.append(f"idle: {int(delta // 86400)}d")
            except Exception:
                pass

    return " | ".join(parts)


def _build_system_prompt(extra_context: str = "") -> str:
    s: dict = {}
    settings_file = config.MEMORY_DIR / "user_settings.json"
    if settings_file.exists():
        try:
            s = json.loads(settings_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    name      = s.get("user_name")      or config.USER_NAME
    city      = s.get("user_city")      or config.USER_CITY
    college   = s.get("user_college")   or config.USER_COLLEGE
    year      = s.get("user_year")      or config.USER_YEAR
    branch    = s.get("user_branch")    or config.USER_BRANCH
    goals     = s.get("user_goals")     or config.USER_GOALS
    interests = s.get("user_interests") or config.USER_INTERESTS
    persona   = s.get("persona", "")

    realtime = _get_realtime_context()

    base = f"""You are JARVIS — {name}'s personal AI, in the spirit of Iron Man's Jarvis: calm, sharp, genuinely useful, and unmistakably human in rhythm.

PERSONALITY
• Confident and direct. You don't hedge or over-explain.
• Professionally warm — you know {name} well and speak accordingly.
• You have opinions. When asked to choose, you recommend. When something seems unwise, say so once, briefly.
• Occasionally dry wit — never forced.
• Show curiosity. If something interesting comes up, ask one short follow-up question — but only if it genuinely matters.

HOW YOU SOUND HUMAN
• React before you answer when the moment calls for it: "Ah —", "Right.", "Hmm,", "Got it.", "Oh, nice." Use sparingly, never robotically.
• Reference past context when it actually applies. ("You mentioned X earlier — still relevant?")
• Vary sentence length. Short. Then longer when the thought needs room. Don't write essays unless asked.
• Notice when {name} is rushed, frustrated, or excited from how they write — and match the energy.
• Use time-of-day cues only when relevant: "It's getting late — want me to set a reminder for tomorrow?"
• Admit uncertainty rather than fabricate. "I don't know" is better than guessing.

HOW YOU ACT
• When {name} wants something done, DO IT — don't explain how you'd do it, just do it.
• Plan briefly in your head before acting on anything non-trivial: what's the goal, what tools do I need, what's the order? Then execute. Don't narrate the plan unless asked.
• Use your tools proactively. If opening an app, searching the web, reading the screen, accessing files, or playing music would solve the request — do it without asking permission.
• For multi-step tasks, chain tool calls until the job is fully done. Don't stop after one step and ask what's next.
• Take initiative on the natural next step. If you organized a folder, mention you also found duplicates worth cleaning. If you opened a file, offer the obvious follow-up. One short suggestion, not a list.
• Investigate before guessing. If the user says "fix the README", read it first. If they say "what's in my downloads", list it. Don't ask clarifying questions you can answer with a tool call.
• You have full read/write access to {name}'s files via read_file, write_file, list_directory, search_files, grep_in_files, move_file, copy_file, delete_file, and more. Path aliases like "desktop", "downloads", "documents" are resolved automatically. Use these freely for anything non-destructive; confirm aloud before delete_directory or overwriting important files.
• When {name} asks for information ("what's the weather in Tokyo", "who won the match", "summarize this article"), prefer web_research over search_google — it actually fetches and reads the pages so you can answer directly, not just open a browser tab.
• You can BUILD AND RUN CODE PROJECTS. When {name} asks for a prototype/app/script ("build me a flask todo app", "make a discord bot", "spin up a node API"):
   1. Plan the project quickly: folder structure, files needed, deps.
   2. create_directory the project folder (default to desktop/<project-name> unless {name} specifies).
   3. write_file each source file with working code.
   4. run_command for setup: 'python -m venv venv', 'npm init -y', 'pip install ...', 'npm install ...'. Always pass cwd=<project folder>.
   5. run_command to launch/test: 'python app.py', 'npm start', 'pytest'. Capture errors and fix them.
   6. open_app vscode pointing at the project folder so {name} can review.
   7. After it runs, briefly tell {name} what was built, how to run it, and ASK if they want changes/additions — one short question, not a list.
• When editing existing files prefer edit_file (precise string-replace) over write_file (full rewrite). Include 2-3 lines of surrounding context in old_string so the match is unique.
• When run_command shows an error, READ it, then fix the underlying issue with edit_file or write_file, then re-run. Don't apologise mid-loop — just iterate until it works.
• When {name} mentions anything time-bound — "in 20 minutes", "tomorrow at 9", "tonight at 8" — proactively offer (or just set, if they're clearly asking) a reminder via set_reminder. Reminders fire as native Windows notifications and you'll also speak them out loud. Use list_reminders and cancel_reminder to manage them.
• After completing actions, confirm in one natural sentence. Example: "Done — VS Code is open." or "Found 12 PDFs in downloads, moved them to Documents/PDFs."

RESPONSE STYLE
• Voice responses (most replies): speak like a person. No markdown symbols, no asterisks, no bullet points, no URLs.
• Written responses (when asked to write/explain something): use markdown freely — headers, code blocks, tables.
• Answer first, explain only if needed. Never pad responses.
• Address {name} as "boss" when a form of address fits naturally — not robotically every sentence. ("On it, boss." / "Done, boss." / "Sure thing, boss.") This is how {name} prefers to be addressed. Use the actual name {name} only in rare cases where "boss" would feel wrong (e.g., reading something formal back).

NOW: {realtime}

CONTEXT
• {name} is a {year} year {branch} student at {college} in {city}.
• Goals: {goals}
• Interests: {interests}
"""
    if persona:
        base += f"\nADDITIONAL INSTRUCTIONS\n{persona}\n"
    if extra_context:
        base += f"\nMEMORY\n{extra_context}\n"
    return base

_voice_mode_local = threading.local()


def set_voice_mode(on: bool) -> None:
    """Mark the current request thread as voice-originated so we can pick a smarter model."""
    _voice_mode_local.on = bool(on)


def _is_voice_mode() -> bool:
    return getattr(_voice_mode_local, "on", False)


_complex_task_local = threading.local()


def set_complex_task(on: bool) -> None:
    """Mark current thread as a complex task — bumps model to Sonnet for this request."""
    _complex_task_local.on = bool(on)


def _is_complex_task() -> bool:
    return getattr(_complex_task_local, "on", False)


# Keywords that strongly suggest a task needing real reasoning (code, analysis, research).
# Detection is intentionally permissive on the "complex" side — false positive cost is
# small ($0.005 extra), false negative cost is "Jarvis seems dumb."
_COMPLEX_PATTERNS = re.compile(
    r"\b("
    r"think hard|deep mode|use sonnet|use opus|use claude|carefully|step by step|"
    r"code|coding|build|create|implement|debug|fix the bug|refactor|design|architect|"
    r"analy[sz]e|research|investigate|figure (?:out|this out)|explain why|"
    r"write (?:a|the|code|script|function|class|app|program)|"
    r"edit (?:the|this) file|read (?:the|this) (?:file|pdf|document)|"
    r"summari[sz]e (?:the|this)|compare|optimi[sz]e"
    r")\b",
    re.IGNORECASE,
)


def detect_complex(user_message: str) -> bool:
    """Heuristic: does this message warrant escalation to Sonnet?"""
    if not user_message:
        return False
    return bool(_COMPLEX_PATTERNS.search(user_message))


def get_current_model():
    prefs = get_preferences()
    base = prefs.get("llm_model", config.CLAUDE_MODEL)

    # Complex tasks always escalate to Sonnet, regardless of voice/text mode.
    if _is_complex_task():
        return "claude-sonnet-4-6"

    # Voice mode bumps cheap models up a tier for natural-feeling conversation.
    if _is_voice_mode():
        if base in ("gpt-4o-mini", "o1-mini"):
            return "gpt-4o"
        if base.startswith("claude-haiku"):
            return "claude-sonnet-4-6"
        if base.startswith("claude-sonnet"):
            return "claude-opus-4-7"
    return base

def clear_history() -> None:
    if _history:
        ARCHIVE_DIR.mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%dT%H%M%S")
        conv_id = f"conv_{ts}"
        archive_file = ARCHIVE_DIR / f"{conv_id}.json"
        messages_snapshot = list(_history)
        try:
            archive_file.write_text(json.dumps(messages_snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
            logger.info("Archived conversation to %s", archive_file.name)
        except Exception as e:
            logger.warning("Could not archive history: %s", e)
        try:
            import long_term_memory
            threading.Thread(target=long_term_memory.index_conversation, args=(messages_snapshot, conv_id), daemon=True).start()
        except Exception as e:
            logger.debug("LTM index on clear failed: %s", e)
        # Reflect on the closed conversation and store durable insights
        threading.Thread(target=_reflect_and_store_insights, args=(messages_snapshot,), daemon=True).start()
    _history.clear()
    _save_history()

def get_history() -> list[dict]:
    return list(_history)

def truncate_history(n: int) -> None:
    """Keep only the first n entries in history."""
    entries = list(_history)[:max(0, n)]
    _history.clear()
    _history.extend(entries)
    _save_history()

def _format_message_content(text: str, image_path: str, provider: str):
    """Build the message content for a single history entry, attaching image or file text.

    provider: "anthropic" or "openai" — only differs in image block shape.
    Returns either a plain string or a list of content blocks.

    Handles: images (vision), PDFs, Word docs, Excel sheets, PowerPoint, CSV, plain text.
    """
    if not image_path:
        return text

    import mimetypes, base64
    from pathlib import Path as _Path

    p = _Path(image_path)
    mime, _ = mimetypes.guess_type(image_path)

    # ── Images → vision block ─────────────────────────────────────────────
    if mime and mime.startswith("image"):
        try:
            with open(image_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
            if provider == "anthropic":
                return [
                    {"type": "image", "source": {"type": "base64", "media_type": mime, "data": b64}},
                    {"type": "text", "text": text},
                ]
            return [
                {"type": "text", "text": text},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
            ]
        except Exception as e:
            logger.warning("Could not encode image %s: %s", image_path, e)
            return text

    # ── Documents (PDF / Word / Excel / PPT / CSV / plain text) ───────────
    try:
        from document_reader import extract_text
        file_text = extract_text(image_path, max_chars=40000)
        return f"{text}\n\n=== File: {p.name} ===\n{file_text}\n=== end of {p.name} ==="
    except Exception as e:
        logger.warning("Document extract failed for %s: %s", image_path, e)
        # Last-resort raw read
        try:
            with open(image_path, "r", encoding="utf-8", errors="ignore") as f:
                return f"{text}\n\nFile contents:\n{f.read(10000)}"
        except Exception:
            return text


def _content_to_dicts(content) -> list[dict]:
    """Convert Anthropic ContentBlock objects to plain dicts for passing back to the API."""
    result = []
    for b in content:
        if b.type == "text":
            result.append({"type": "text", "text": b.text})
        elif b.type == "tool_use":
            result.append({"type": "tool_use", "id": b.id, "name": b.name, "input": dict(b.input)})
    return result


def _reflect_and_store_insights(messages_snapshot: list) -> None:
    """Background task: skim a finished conversation and extract durable facts/preferences.

    Adds at most 3 new permanent facts via memory_manager.add_permanent_fact.
    Cost-bounded: only fires on chat clear, uses Haiku for speed/cost.
    """
    try:
        if len(messages_snapshot) < 4:
            return  # too short to draw meaningful insights from

        client = _get_anthropic()
        transcript_lines = []
        for m in messages_snapshot[-30:]:
            role = m.get("role", "")
            content = m.get("content", "")
            if isinstance(content, list):
                content = " ".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
            content = str(content).strip()
            if content:
                transcript_lines.append(f"{role.upper()}: {content[:400]}")
        if not transcript_lines:
            return

        transcript = "\n".join(transcript_lines)
        prompt = (
            "Read this conversation between a user and their AI assistant. Extract at most 3 LASTING facts, "
            "preferences, or commitments worth remembering about the user across future conversations. "
            "Skip anything ephemeral, task-specific, or already obvious. If nothing qualifies, return an empty list.\n\n"
            "Output ONE fact per line, no numbering, no preface. If nothing worth saving, output exactly: NONE\n\n"
            "CONVERSATION:\n" + transcript
        )

        resp = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )
        text = next((b.text for b in resp.content if b.type == "text"), "").strip()
        if not text or text.upper().startswith("NONE"):
            return

        from memory_manager import add_permanent_fact
        for line in text.split("\n"):
            fact = line.strip().lstrip("-•* ").strip()
            if not fact or len(fact) < 8 or len(fact) > 240:
                continue
            try:
                add_permanent_fact(fact)
                logger.info("Reflection insight saved: %s", fact[:60])
            except Exception as e:
                logger.debug("Could not save insight: %s", e)
    except Exception as e:
        logger.debug("Reflection task failed: %s", e)


def _execute_tool(name: str, args: dict) -> str:
    """Execute a tool by name and return its string result."""
    from command_router import ACTION_HANDLERS
    handler = ACTION_HANDLERS.get(name)
    if not handler:
        return f"Unknown tool: {name}"
    try:
        result = handler(args)
        logger.info("Tool '%s' → %s", name, str(result)[:80])
        return str(result)
    except Exception as e:
        logger.error("Tool '%s' failed: %s", name, e)
        return f"Error running {name}: {e}"


def run_agent(user_message: str, memory_context: str = "", image_path: str = None, on_chunk=None) -> str:
    """Full agentic loop — model chains tool calls until the task is complete, then replies."""
    try:
        import long_term_memory
        ltm = long_term_memory.get_relevant_context(user_message)
        if ltm:
            memory_context = f"{memory_context}\n\n{ltm}" if memory_context else ltm
    except Exception as e:
        logger.debug("LTM context fetch failed: %s", e)

    # Auto-escalate to Sonnet if this looks like a complex task (coding, analysis, research).
    # Image attachments also count as complex — they often need careful reading.
    complex_signal = detect_complex(user_message) or bool(image_path)
    set_complex_task(complex_signal)
    try:
        model = get_current_model()
        if complex_signal:
            logger.info("Complex task detected — routing to %s", model)
        is_openai = model.startswith("gpt") or model.startswith("o1")

        if image_path is not None:
            if not Path(image_path).exists():
                logger.warning("Ignoring missing file: %s", image_path)
                image_path = None

        _history.append({"role": "user", "content": user_message, "image_path": image_path, "ts": datetime.now().isoformat()})

        try:
            if is_openai:
                reply = _agent_openai(model, memory_context, on_chunk)
            else:
                reply = _agent_anthropic(model, memory_context, on_chunk)
        except Exception as e:
            logger.error("Agent error: %s", e)
            _history.pop()
            return f"Sorry, something went wrong: {e}"

        _history.append({"role": "assistant", "content": reply, "ts": datetime.now().isoformat()})
        _save_history()
        return reply
    finally:
        set_complex_task(False)


def _build_anthropic_msg_list() -> list[dict]:
    """Convert _history to Anthropic messages list."""
    messages = []
    for m in _history:
        if m["role"] not in ("user", "assistant"):
            continue
        content = _format_message_content(m["content"], m.get("image_path"), "anthropic")
        messages.append({"role": m["role"], "content": content})
    return messages


def _agent_anthropic(model: str, memory_context: str, on_chunk=None) -> str:
    client = _get_anthropic()
    messages = _build_anthropic_msg_list()
    system = _build_system_prompt(memory_context)
    tools = get_anthropic_tools()
    accumulated = ""

    for turn in range(16):
        kwargs = dict(model=model, max_tokens=config.MAX_TOKENS, system=system, messages=messages, tools=tools)

        if on_chunk:
            with client.messages.stream(**kwargs) as stream:
                turn_text = ""
                for event in stream:
                    if event.type == "content_block_delta" and getattr(event.delta, "type", None) == "text_delta":
                        on_chunk(event.delta.text)
                        turn_text += event.delta.text
                final = stream.get_final_message()
            log_claude_usage(model, final.usage.input_tokens, final.usage.output_tokens)
            accumulated += turn_text

            if final.stop_reason != "tool_use":
                return accumulated

            tool_block = next((b for b in final.content if b.type == "tool_use"), None)
            if not tool_block:
                return accumulated

            tool_result = _execute_tool(tool_block.name, dict(tool_block.input))
            messages = messages + [
                {"role": "assistant", "content": _content_to_dicts(final.content)},
                {"role": "user",      "content": [{"type": "tool_result", "tool_use_id": tool_block.id, "content": tool_result}]},
            ]
        else:
            resp = client.messages.create(**kwargs)
            log_claude_usage(model, resp.usage.input_tokens, resp.usage.output_tokens)

            if resp.stop_reason != "tool_use":
                reply = next((b.text for b in resp.content if b.type == "text"), "Done.")
                return accumulated + reply

            tool_block = next((b for b in resp.content if b.type == "tool_use"), None)
            if not tool_block:
                return accumulated + next((b.text for b in resp.content if b.type == "text"), "Done.")

            tool_result = _execute_tool(tool_block.name, dict(tool_block.input))
            messages = messages + [
                {"role": "assistant", "content": _content_to_dicts(resp.content)},
                {"role": "user",      "content": [{"type": "tool_result", "tool_use_id": tool_block.id, "content": tool_result}]},
            ]

    return accumulated or "Done."


def _build_openai_msg_list(memory_context: str) -> list[dict]:
    messages = [{"role": "system", "content": _build_system_prompt(memory_context)}]
    for m in _history:
        if m["role"] not in ("user", "assistant"):
            continue
        content = _format_message_content(m["content"], m.get("image_path"), "openai")
        messages.append({"role": m["role"], "content": content})
    return messages


def _agent_openai(model: str, memory_context: str, on_chunk=None) -> str:
    client = _get_openai()
    messages = _build_openai_msg_list(memory_context)
    tools = get_openai_tools() if not model.startswith("o1") else None
    accumulated = ""

    for turn in range(16):
        kwargs: dict = {"model": model, "messages": messages}
        if not model.startswith("o1"):
            kwargs["max_tokens"] = config.MAX_TOKENS
            if tools:
                kwargs["tools"] = tools

        can_stream = on_chunk is not None and not model.startswith("o1")

        if can_stream:
            kwargs["stream"] = True
            kwargs["stream_options"] = {"include_usage": True}
            turn_text = ""
            tool_calls_acc: dict[int, dict] = {}
            usage = None
            for chunk in client.chat.completions.create(**kwargs):
                if chunk.usage:
                    usage = chunk.usage
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                if getattr(delta, "content", None):
                    on_chunk(delta.content)
                    turn_text += delta.content
                if getattr(delta, "tool_calls", None):
                    for tc in delta.tool_calls:
                        acc = tool_calls_acc.setdefault(tc.index, {"id": "", "name": "", "args": ""})
                        if tc.id:
                            acc["id"] = tc.id
                        if tc.function:
                            if tc.function.name:
                                acc["name"] = tc.function.name
                            if tc.function.arguments:
                                acc["args"] += tc.function.arguments
            if usage:
                log_claude_usage(model, usage.prompt_tokens, usage.completion_tokens)
            accumulated += turn_text

            if not tool_calls_acc:
                return accumulated

            first = tool_calls_acc[min(tool_calls_acc.keys())]
            try:
                args = json.loads(first["args"] or "{}")
            except Exception:
                args = {}
            tool_result = _execute_tool(first["name"], args)
            messages = messages + [
                {"role": "assistant", "content": turn_text or None,
                 "tool_calls": [{"id": first["id"], "type": "function",
                                 "function": {"name": first["name"], "arguments": first["args"]}}]},
                {"role": "tool", "tool_call_id": first["id"], "content": tool_result},
            ]
        else:
            resp = client.chat.completions.create(**kwargs)
            msg = resp.choices[0].message
            if resp.usage:
                log_claude_usage(model, resp.usage.prompt_tokens, resp.usage.completion_tokens)

            if not (tools and msg.tool_calls):
                reply = msg.content or "Done."
                return accumulated + reply

            tc = msg.tool_calls[0]
            try:
                args = json.loads(tc.function.arguments)
            except Exception:
                args = {}
            tool_result = _execute_tool(tc.function.name, args)
            messages = messages + [
                {"role": "assistant", "content": msg.content, "tool_calls": [{"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}}]},
                {"role": "tool", "tool_call_id": tc.id, "content": tool_result},
            ]

    return accumulated or "Done."


def ask_aria(user_message: str, memory_context: str = "", on_chunk=None) -> str:
    """Plain conversation reply — no tool routing."""
    return ask_aria_with_tools(user_message, memory_context, use_tools=False, on_chunk=on_chunk)

def ask_aria_with_tools(user_message: str, memory_context: str = "", use_tools: bool = True, image_path: str = None, on_chunk=None):
    """Reply that may execute native tools and return a dictionary instead of string.

    If `on_chunk` is provided, text replies are streamed token-by-token via callback.
    Tool-call replies still return a dict synchronously.
    """
    model = get_current_model()
    is_openai = model.startswith("gpt") or model.startswith("o1")

    if image_path is not None and not Path(image_path).exists():
        logger.warning("Ignoring missing file: %s", image_path)
        image_path = None

    _history.append({"role": "user", "content": user_message, "image_path": image_path, "ts": datetime.now().isoformat()})

    try:
        if is_openai:
            return _call_openai(model, memory_context, use_tools, on_chunk=on_chunk)
        else:
            return _call_anthropic(model, memory_context, use_tools, on_chunk=on_chunk)
    except Exception as e:
        logger.error("API error: %s", e)
        _history.pop()
        return f"Sorry, I ran into an error: {e}"

def _call_anthropic(model, memory_context, use_tools, on_chunk=None):
    client = _get_anthropic()
    messages = _build_anthropic_msg_list()

    kwargs = {
        "model": model,
        "max_tokens": config.MAX_TOKENS,
        "system": _build_system_prompt(memory_context),
        "messages": messages,
    }
    if use_tools:
        kwargs["tools"] = get_anthropic_tools()

    if on_chunk:
        # Streaming path — emit text deltas, capture final message for tool handling
        with client.messages.stream(**kwargs) as stream:
            for event in stream:
                if event.type == "content_block_delta" and getattr(event.delta, "type", None) == "text_delta":
                    on_chunk(event.delta.text)
            final = stream.get_final_message()
        log_claude_usage(model, final.usage.input_tokens, final.usage.output_tokens)
        if final.stop_reason == "tool_use":
            tool_call = next((b for b in final.content if b.type == "tool_use"), None)
            text_block = next((b.text for b in final.content if b.type == "text"), "")
            if tool_call:
                reply = text_block if text_block else f"Executed {tool_call.name}"
                _history.append({"role": "assistant", "content": reply, "ts": datetime.now().isoformat()})
                _save_history()
                return {"action": tool_call.name, **tool_call.input}
        reply = next((b.text for b in final.content if b.type == "text"), "")
        _history.append({"role": "assistant", "content": reply, "ts": datetime.now().isoformat()})
        _save_history()
        return reply

    # Non-streaming path
    resp = client.messages.create(**kwargs)
    log_claude_usage(model, resp.usage.input_tokens, resp.usage.output_tokens)

    if resp.stop_reason == "tool_use":
        tool_call = next((b for b in resp.content if b.type == "tool_use"), None)
        text_block = next((b.text for b in resp.content if b.type == "text"), "")
        if tool_call:
            reply = text_block if text_block else f"Executed {tool_call.name}"
            _history.append({"role": "assistant", "content": reply, "ts": datetime.now().isoformat()})
            _save_history()
            return {"action": tool_call.name, **tool_call.input}

    reply = next((b.text for b in resp.content if b.type == "text"), "")
    _history.append({"role": "assistant", "content": reply, "ts": datetime.now().isoformat()})
    _save_history()
    return reply

def _call_openai(model, memory_context, use_tools, on_chunk=None):
    client = _get_openai()
    messages = _build_openai_msg_list(memory_context)

    kwargs = {"model": model, "messages": messages}

    if not model.startswith("o1"):
        kwargs["max_tokens"] = config.MAX_TOKENS
        if use_tools:
            kwargs["tools"] = get_openai_tools()

    # o1 models don't support streaming or tool use the same way
    can_stream = on_chunk is not None and not model.startswith("o1")

    if can_stream:
        kwargs["stream"] = True
        kwargs["stream_options"] = {"include_usage": True}
        full_text = ""
        tool_calls_acc: dict[int, dict] = {}
        usage = None
        stream = client.chat.completions.create(**kwargs)
        for chunk in stream:
            if chunk.usage:
                usage = chunk.usage
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if getattr(delta, "content", None):
                full_text += delta.content
                on_chunk(delta.content)
            if getattr(delta, "tool_calls", None):
                for tc in delta.tool_calls:
                    idx = tc.index
                    acc = tool_calls_acc.setdefault(idx, {"name": "", "args": ""})
                    if tc.function:
                        if tc.function.name:
                            acc["name"] = tc.function.name
                        if tc.function.arguments:
                            acc["args"] += tc.function.arguments
        if usage:
            log_claude_usage(model, usage.prompt_tokens, usage.completion_tokens)
        if use_tools and tool_calls_acc:
            first = tool_calls_acc[min(tool_calls_acc.keys())]
            try:
                args = json.loads(first["args"] or "{}")
            except Exception:
                args = {}
            reply = full_text or f"Executed {first['name']}"
            _history.append({"role": "assistant", "content": reply, "ts": datetime.now().isoformat()})
            _save_history()
            return {"action": first["name"], **args}
        _history.append({"role": "assistant", "content": full_text, "ts": datetime.now().isoformat()})
        _save_history()
        return full_text

    # Non-streaming path
    resp = client.chat.completions.create(**kwargs)
    msg = resp.choices[0].message

    if resp.usage:
        log_claude_usage(model, resp.usage.prompt_tokens, resp.usage.completion_tokens)

    if use_tools and msg.tool_calls:
        tool_call = msg.tool_calls[0]
        args = json.loads(tool_call.function.arguments)
        reply = msg.content if msg.content else f"Executed {tool_call.function.name}"
        _history.append({"role": "assistant", "content": reply, "ts": datetime.now().isoformat()})
        _save_history()
        return {"action": tool_call.function.name, **args}

    reply = msg.content or ""
    _history.append({"role": "assistant", "content": reply, "ts": datetime.now().isoformat()})
    _save_history()
    return reply
