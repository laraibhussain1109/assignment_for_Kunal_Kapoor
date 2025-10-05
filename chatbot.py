
import os
import time
import random
import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="Laraib's Chatbot", layout="wide")


def get_token_from_sources(sidebar_value: str = None):
    if sidebar_value and sidebar_value.strip():
        return sidebar_value.strip()
    try:
        tok = st.secrets.get("HF_API_TOKEN") if hasattr(st, "secrets") else None
        if tok:
            return tok
    except Exception:
        pass
    tok = os.getenv("HF_API_TOKEN") or os.getenv("HUGGINGFACE_API_TOKEN") or os.getenv("HUGGINGFACE_API_KEY")
    return tok

def safe_sleep(seconds):
    time.sleep(seconds)

def call_hf_via_openai_sdk(hf_token: str, model: str, messages: list,
                          max_retries: int = 4, backoff_base: float = 1.0, debug: bool = False):
    if not hf_token:
        return False, {"error": "No HF token provided."}
    client = OpenAI(base_url="https://router.huggingface.co/v1", api_key=hf_token)
    backoff = backoff_base
    for attempt in range(1, max_retries + 1):
        try:
            if debug:
                st.write(f"[debug] calling model={model}, attempt {attempt}")
           
            completion = client.chat.completions.create(model=model, messages=messages)
            choice = completion.choices[0]
            msg = None
            if hasattr(choice, "message") and getattr(choice.message, "content", None) is not None:
                msg = choice.message.content
                if isinstance(msg, dict) and "content" in msg:
                    msg = str(msg["content"])
            else:
                msg = str(choice)
            return True, {"content": msg, "raw": completion}
        except Exception as e:
            errstr = str(e)
            if debug:
                st.write(f"[debug] caught exception: {errstr}")
            if "rate limit" in errstr.lower() or "429" in errstr:
                wait = backoff + random.uniform(0, 0.5)
                wait = min(wait, 60.0)
                if debug:
                    st.write(f"[debug] rate-limited; sleeping {wait:.1f}s (attempt {attempt})")
                safe_sleep(wait)
                backoff = min(backoff * 2, 60.0)
                continue
            return False, {"error": errstr}
    return False, {"error": "max retries exceeded (rate-limited or failing)"}

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "system", "content": "You are a helpful assistant. Keep answers concise."}
    ]
if "model_id" not in st.session_state:
    st.session_state.model_id = "deepseek-ai/DeepSeek-V3.2-Exp:novita"
if "debug" not in st.session_state:
    st.session_state.debug = False

with st.sidebar:
    st.title("Settings")
    st.markdown("**Hugging Face token** (Please use your own token).")
    sidebar_token = st.text_input("HF Token (paste here or leave blank to use env/st.secrets)",
                                 value="", type="password")
    token = get_token_from_sources(sidebar_token)
    if token:
        st.success("Token loaded from input / secrets / env")
    else:
        st.warning("No HF token found. Add token in sidebar, env var HF_API_TOKEN, or Streamlit secrets.")
    st.markdown("---")
    st.markdown("**Model / generation**")
    model_id = st.text_input("Model id (HF format)", value=st.session_state.model_id,
                             help="Example: deepseek-ai/DeepSeek-V3.2-Exp:novita or gpt2")
    st.session_state.model_id = model_id.strip()
    temperature = st.slider("Temperature", 0.0, 1.2, 0.7, 0.05)
    max_tokens = st.slider("Max tokens (approx)", 16, 1024, 256, 16)
    st.session_state.debug = st.checkbox("Show debug logs (in-app)", value=st.session_state.debug)
    st.markdown("---")
    st.caption("Remove token if exposed anywhere.")


st.header("Laraib's Chatbot")
cols = st.columns([3, 1])

with cols[0]:
    def render_chat():
        for m in st.session_state.messages:
            if m["role"] == "system":
                continue
            if hasattr(st, "chat_message"):
                with st.chat_message(m["role"]):
                    st.markdown(m["content"])
            else:
                if m["role"] == "user":
                    st.markdown(f"**You:** {m['content']}")
                else:
                    st.markdown(f"**Assistant:** {m['content']}")
    render_chat()

    with st.form("message_form", clear_on_submit=True):
        user_text = st.text_area("Your message", placeholder="Say something...", height=120)
        submitted = st.form_submit_button("Send")
        if submitted and user_text.strip():
            st.session_state.messages.append({"role": "user", "content": user_text.strip()})

            token = get_token_from_sources(sidebar_token)
            if not token:
                st.error("No HF token found. Add it in the sidebar or set HF_API_TOKEN in the environment / Streamlit secrets.")
            else:
                placeholder = st.empty()
                placeholder.info("Generating response...")

                ok, result = call_hf_via_openai_sdk(
                    hf_token=token,
                    model=st.session_state.model_id,
                    messages=st.session_state.messages,
                    max_retries=4,
                    debug=st.session_state.debug,
                )

                placeholder.empty()
                if ok:
                    resp_text = result.get("content") if isinstance(result, dict) else str(result)
                    st.session_state.messages.append({"role": "assistant", "content": resp_text})
                else:
                    err = result.get("error") if isinstance(result, dict) else str(result)
                    st.session_state.messages.append({"role": "assistant", "content": f"! Error: {err}"})

            st.rerun()

with cols[1]:
    st.markdown("### Controls")
    if st.button("Regenerate last reply"):
        msgs = st.session_state.messages
  
        if len(msgs) >= 2 and msgs[-1]["role"] == "assistant":
            msgs.pop()
  
        if len(msgs) >= 1 and msgs[-1]["role"] == "user":
            # Lauda padhoge tum code
            token = get_token_from_sources(sidebar_token)
            if not token:
                st.error("No HF token found.")
            else:
                placeholder = st.empty()
                placeholder.info("Regenerating response...")
                ok, result = call_hf_via_openai_sdk(hf_token=token, model=st.session_state.model_id,
                                                   messages=msgs, debug=st.session_state.debug)
                placeholder.empty()
                if ok:
                    st.session_state.messages.append({"role": "assistant", "content": result.get("content")})
                else:
                    st.session_state.messages.append({"role": "assistant", "content": f" ! Error: {result.get('error')}"})
            st.rerun()

    if st.button("Clear chat"):
        st.session_state.messages = [st.session_state.messages[0]]  
        st.rerun()

    st.markdown("---")
    st.markdown("### Debug")
    if st.session_state.debug:
        st.write("Model:", st.session_state.model_id)
        st.write("Messages:", len(st.session_state.messages) - 1)
        st.write("Token loaded:", bool(get_token_from_sources(sidebar_token)))

st.markdown("---")
st.caption("This app is just a demo and is made only for educational purposes by Laraib Hussain.")