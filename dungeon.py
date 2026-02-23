    import streamlit as st
from openai import OpenAI

# Initialize OpenAI client (You may want to securely manage your key in production)
client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

st.set_page_config(page_title="Sarcastic Dungeon Adventure", page_icon=":crystal_ball:")
st.title("🧙 Sarcastic Dungeon Master Adventure")
st.write("Survive the dungeon, if you can. Or don't. The world's not waiting for *you*.")

# Initialize game state
if 'health' not in st.session_state:
    st.session_state.health = 100
if 'inventory' not in st.session_state:
    st.session_state.inventory = []
if 'history' not in st.session_state:
    st.session_state.history = [
        {"role": "system", "content": ("You are a sarcastic, witty Dungeon Master narrating a text adventure game. "
                                       "Keep things fun and mock the player when appropriate. "
                                       "Always narrate what happens, tell the player's current health and list inventory after events. "
                                       "Always **END** your response with a brief, bulleted list of 2-4 specific move OPTIONS (with short descriptions for each) "
                                       "the player can type as their next action, each on its own line starting with '-', and state clearly: 'Choose your next move:'. "
                                       "Begin the game by describing the opening scene and giving the player one simple initial choice.")}
    ]
if 'last_response' not in st.session_state:
    st.session_state.last_response = ""
if 'last_options' not in st.session_state:
    st.session_state.last_options = []

st.subheader("Player Stats")
st.write(f"**Health:** {st.session_state.health}")
st.write(f"**Inventory:** {', '.join(st.session_state.inventory) if st.session_state.inventory else 'Empty'}")

st.divider()

# Show history so far
if st.session_state.last_response:
    st.markdown(f"**Dungeon Master:**\n{st.session_state.last_response}")

# Extract possible move options from the last Dungeon Master response
import re
def extract_options(dm_text):
    # Looks for a chunk starting with 'Choose your next move:' and then lines starting with '-'
    option_list = []
    choose_marker = re.search(r"Choose your next move:\s*((?:\n- .*)+)", dm_text, re.IGNORECASE)
    if choose_marker:
        options_chunk = choose_marker.group(1)
        lines = options_chunk.strip().split("\n")
        option_list = [line[2:].strip() for line in lines if line.strip().startswith("-")]
    return option_list

# Always try to show move options before input
move_options = extract_options(st.session_state.last_response) if st.session_state.last_response else []
if move_options:
    st.markdown("**Move Options:**")
    for idx, opt in enumerate(move_options, 1):
        st.write(f"{idx}. {opt}")

# Input for player action
player_action = st.text_input("Your move (type an action):", key="player_input")

if st.button("Submit", key="submit"):
    if player_action.strip():
        # Prepare chat history for context, plus player action
        messages = st.session_state.history + [
            {"role": "user", "content": (
                f"Player action: {player_action}\n"
                f"Player health: {st.session_state.health}\n"
                f"Player inventory: {st.session_state.inventory}"
            )}
        ]

        # Send to OpenAI (sarcastic DM narrates the results and provides updates)
        with st.spinner("Dungeon Master is plotting your misfortune..."):
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.9,
                max_tokens=350
            )
            dm_text = response.choices[0].message.content.strip()

        # Attempt to extract new health and inventory from the DM response (if present)
        import re

        # Look for health and inventory updates in the DM's response using regex
        health_pattern = r"Health:\s*([0-9]+)"
        inventory_pattern = r"Inventory:\s*(.*)"

        new_health = st.session_state.health
        new_inventory = st.session_state.inventory.copy()

        # Try to match health
        health_match = re.search(health_pattern, dm_text)
        if health_match:
            try:
                new_health = int(health_match.group(1))
            except ValueError:
                pass  # Keep previous health

        # Try to match inventory
        inventory_match = re.search(inventory_pattern, dm_text)
        if inventory_match:
            inv_raw = inventory_match.group(1)
            if inv_raw.strip().lower() == 'empty':
                new_inventory = []
            elif inv_raw.strip():
                new_inventory = [item.strip() for item in inv_raw.split(",") if item.strip()]

        st.session_state.health = new_health
        st.session_state.inventory = new_inventory

        # Update conversation history
        st.session_state.history.append({"role": "user", "content": player_action})
        st.session_state.history.append({"role": "assistant", "content": dm_text})
        st.session_state.last_response = dm_text

        # Save extracted move options for convenience (optional, not strictly used)
        st.session_state.last_options = extract_options(dm_text)

        st.rerun()

# If just loading, give the opening DM narration
if not st.session_state.last_response:
    with st.spinner("Dungeon Master is preparing your doom..."):
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=st.session_state.history,
            temperature=0.9,
            max_tokens=350
        )
        opening = response.choices[0].message.content.strip()
    st.session_state.last_response = opening
    st.session_state.history.append({"role": "assistant", "content": opening})
    st.session_state.last_options = extract_options(opening)
    st.rerun()
