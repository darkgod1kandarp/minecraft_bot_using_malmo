from malmo import MalmoPython
import time
import json
import re
import requests
import threading

# ---------------------------
# Ollama settings
# ---------------------------
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3:latest"

# ---------------------------
# Mission XML with enhanced capabilities
# ---------------------------
mission_xml = r'''<?xml version="1.0" encoding="UTF-8" standalone="no" ?>
<Mission xmlns="http://ProjectMalmo.microsoft.com">

  <About>
    <Summary>Enhanced Ollama Command Bot with Multi-Step Actions</Summary>
  </About>

  <ServerSection>
    <ServerInitialConditions>
      <Time>
        <StartTime>6000</StartTime>
        <AllowPassageOfTime>true</AllowPassageOfTime>
      </Time>
      <Weather>clear</Weather>
    </ServerInitialConditions>

    <ServerHandlers>
      <DefaultWorldGenerator seed="12345"/>
      <ServerQuitFromTimeUp timeLimitMs="3600000"/>
    </ServerHandlers>
  </ServerSection>

  <AgentSection mode="Creative">
    <Name>AI_Agent</Name>
    <AgentStart/>

    <AgentHandlers>
      <ObservationFromFullStats/>
      <ObservationFromChat/>
      <ObservationFromNearbyEntities>
        <Range name="entities" xrange="40" yrange="40" zrange="40" />
      </ObservationFromNearbyEntities>
      <ObservationFromGrid>
        <Grid name="blocks">
          <min x="-5" y="-1" z="-5"/>
          <max x="5" y="5" z="5"/>
        </Grid>
      </ObservationFromGrid>
      <ChatCommands/>
      <ContinuousMovementCommands/>
      <AbsoluteMovementCommands/>
    </AgentHandlers>
  </AgentSection>

</Mission>
'''


# ---------------------------
# Task execution queue
# ---------------------------
class TaskExecutor:
    def __init__(self, agent_host):
        self.agent_host = agent_host
        self.current_task = None
        self.task_queue = []
        self.is_executing = False
        
    def add_task(self, task_description, obs):
        """Add a complex task to the queue."""
        self.task_queue.append((task_description, obs))
        
    def execute_next_task(self):
        """Execute the next task in queue."""
        if self.task_queue and not self.is_executing:
            self.is_executing = True
            task_desc, obs = self.task_queue.pop(0)
            self.current_task = task_desc
            
            # Generate multi-step plan from Ollama
            steps = generate_task_plan(task_desc, obs)
            
            # Execute each step
            for i, step in enumerate(steps):
                self.agent_host.sendCommand("chat " + f"/say Step {i+1}: {step}")
                time.sleep(0.5)
                execute_command_sequence(self.agent_host, step, obs)
                time.sleep(1)
            
            self.agent_host.sendCommand("chat /say Task completed!")
            self.is_executing = False
            self.current_task = None


# ---------------------------
# Helpers: observations + chat
# ---------------------------
def get_chat_lines(world_state):
    """Collect chat lines from ALL observations since last state."""
    lines = []
    for o in world_state.observations:
        try:
            obs = json.loads(o.text)
        except Exception:
            continue
        chat = obs.get("Chat")
        if isinstance(chat, list):
            lines.extend(chat)
    return lines


def extract_latest_observation(world_state):
    """Return the latest observation dict, or {} if none."""
    if world_state.number_of_observations_since_last_state > 0:
        try:
            return json.loads(world_state.observations[-1].text)
        except Exception:
            return {}
    return {}


def get_nearby_entities(obs):
    """Extract nearby entities from observations."""
    entities = []
    if "entities" in obs:
        for entity in obs["entities"]:
            entities.append({
                "name": entity.get("name", "unknown"),
                "x": entity.get("x", 0),
                "y": entity.get("y", 0),
                "z": entity.get("z", 0),
                "id": entity.get("id", "")
            })
    return entities


# ---------------------------
# Build allowlist from /help
# ---------------------------
def build_command_allowlist_from_help(agent_host, timeout_per_page=1.2, max_pages=25):
    """
    Sends /help commands and parses chat output for available commands.
    """
    allow = set()

    # Try to enable feedback
    agent_host.sendCommand("chat /gamerule sendCommandFeedback true")
    time.sleep(0.3)

    for page in range(1, 8):
        help_cmd = "/help" if page == 1 else f"/help {page}"
        agent_host.sendCommand("chat " + help_cmd)

        end = time.time() + timeout_per_page
        page_new_lines = []

        while time.time() < end:
            ws = agent_host.getWorldState()
            for line in get_chat_lines(ws):
                page_new_lines.append(line)

        for line in page_new_lines:
            if line.startswith("/"):
                allow.add(line.split()[0])

    return allow


# ---------------------------
# Enhanced Ollama: Generate task plan
# ---------------------------
def generate_task_plan(user_text: str, obs: dict) -> list:
    """Generate a multi-step plan for complex tasks."""
    
    entities = get_nearby_entities(obs)
    
    small_obs = {
        "XPos": round(obs.get("XPos", 0), 2),
        "YPos": round(obs.get("YPos", 0), 2),
        "ZPos": round(obs.get("ZPos", 0), 2),
        "Yaw": round(obs.get("Yaw", 0), 2),
        "Pitch": round(obs.get("Pitch", 0), 2),
        "Life": obs.get("Life", 20),
        "Food": obs.get("Food", 20),
        "NearbyEntities": [e["name"] for e in entities[:5]]
    }

    prompt = f"""
You are a Minecraft task planner. Break down the user's request into executable steps.

User request: {user_text}

Agent state: {json.dumps(small_obs)}

Available Minecraft commands:
- /setblock x y z block_type (place blocks)
- /fill x1 y1 z1 x2 y2 z2 block_type (fill area with blocks)
- /tp @p x y z (teleport player)
- /kill @e[type=entity_type,r=10] (kill entities within radius, use r not distance)
- /summon entity_type x y z (spawn entities, coordinates must be valid)
- /give @p item_name count (give items to nearest player)
- /time set day/night/0-24000 (change time)
- /weather clear/rain (change weather)
- /gamemode creative/survival @p (change mode for player)

TASK BREAKDOWN RULES:
1. For building: Use /fill or /setblock commands with coordinates relative to agent position
2. For killing: Use /kill @e[type=entity_type,distance=..range]
3. For spawning: Use /summon with entity type and coordinates
4. Break complex tasks into 3-10 simple steps
5. Each step should be ONE clear action

Return a JSON array of steps like this:
["step 1 description", "step 2 description", "step 3 description"]

Example for "build a small house":
[
"Use /fill to create floor at current position",
"Use /fill to create walls around the floor", 
"Use /fill to create roof on top",
"Add door and windows with /setblock"
]

Example for "kill all zombies nearby":
[
"Use /kill @e[type=zombie,r=20] to eliminate nearby zombies"
]

Example for "kill chickens":
[
"Use /kill @e[type=chicken,r=15] to remove chickens"
]

Example for "spawn a pig":
[
"Use /summon pig near current position with valid coordinates"
]

Return ONLY the JSON array, no other text.
""".strip()

    try:
        r = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.3, "num_predict": 300}
            },
            timeout=120
        )
        r.raise_for_status()

        response = (r.json().get("response") or "").strip()
        
        # Extract JSON array from response
        json_match = re.search(r'\[.*\]', response, re.DOTALL)
        if json_match:
            steps = json.loads(json_match.group())
            return steps if isinstance(steps, list) else [response]
        
        return [response]
        
    except Exception as e:
        print(f"Error generating plan: {e}")
        return [f"Execute: {user_text}"]


# ---------------------------
# Execute command for a step
# ---------------------------
def execute_command_sequence(agent_host, step_description: str, obs: dict):
    """Convert a step description into actual Minecraft commands."""
    
    x = round(obs.get("XPos", 0))
    y = round(obs.get("YPos", 0))
    z = round(obs.get("ZPos", 0))
    
    prompt = f"""
Convert this step into ONE Minecraft command.

Step: {step_description}
Agent position: x={x}, y={y}, z={z}

Rules:
1. Use agent's current position as reference
2. For building, calculate coordinates relative to agent
3. Output ONLY the command starting with /
4. No explanations

CRITICAL COMMAND SYNTAX RULES:
- Entity selectors: Use @e[type=mob_type,r=radius] NOT @a or distance=..X
- Kill command: /kill @e[type=zombie,r=20] (r means radius)
- Summon: Coordinates must be integers and near player (within -30000000 to 30000000)
- Teleport: Always use /tp @p x y z (with @p for player)
- Time: Use /time set day or /time set 0 (not just numbers alone)

Examples:
- "create floor" -> /fill {x-3} {y-1} {z-3} {x+3} {y-1} {z+3} stone
- "kill zombies" -> /kill @e[type=zombie,r=20]
- "kill chickens" -> /kill @e[type=chicken,r=15]
- "spawn pig" -> /summon pig {x+2} {y} {z+2}
- "give sword" -> /give @p diamond_sword 1
- "teleport up" -> /tp @p {x} {y+10} {z}

Return ONLY the command:
""".strip()

    try:
        r = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": 100}
            },
            timeout=60
        )
        r.raise_for_status()

        cmd = (r.json().get("response") or "").strip()
        
        # Extract command if wrapped in text
        if '/' in cmd:
            cmd = '/' + cmd.split('/', 1)[1].split('\n')[0].strip()
        
        # Validate coordinates are integers
        if '/summon' in cmd or '/setblock' in cmd or '/fill' in cmd or '/tp' in cmd:
            parts = cmd.split()
            # Ensure coordinates are reasonable integers
            try:
                for i, part in enumerate(parts):
                    if part.replace('-', '').isdigit():
                        val = int(float(part))
                        # Clamp to reasonable range
                        if abs(val) > 1000:
                            val = max(-1000, min(1000, val))
                        parts[i] = str(val)
                cmd = ' '.join(parts)
            except:
                pass
        
        if cmd.startswith("/"):
            agent_host.sendCommand("chat " + cmd)
            print(f"Executing: {cmd}")
        else:
            print(f"Invalid command generated: {cmd}")
            
    except Exception as e:
        print(f"Error executing step: {e}")


# ---------------------------
# Mission start / restart
# ---------------------------
def start_mission(agent_host):
    mission = MalmoPython.MissionSpec(mission_xml, False)

    client_pool = MalmoPython.ClientPool()
    for p in [10000, 10001, 10002, 10003]:
        client_pool.add(MalmoPython.ClientInfo("127.0.0.1", p))

    for attempt in range(5):
        try:
            agent_host.startMission(mission, client_pool, MalmoPython.MissionRecordSpec(), 0, "enhanced-ai-agent")
            break
        except RuntimeError as e:
            print(f"startMission failed ({attempt+1}/5): {e}")
            time.sleep(2)
    else:
        raise RuntimeError("Could not find a Malmo client. Is the Malmo Minecraft client running?")

    ws = agent_host.getWorldState()
    while not ws.has_mission_begun:
        if ws.errors:
            for err in ws.errors:
                print("Mission start error:", err.text)
            raise RuntimeError("Mission failed to start.")
        time.sleep(0.1)
        ws = agent_host.getWorldState()

    print("Mission started!")


# ---------------------------
# Main
# ---------------------------
def main():
    agent_host = MalmoPython.AgentHost()
    start_mission(agent_host)

    print("Building command allow-list from /help ...")
    allowlist = build_command_allowlist_from_help(agent_host)

    if allowlist:
        print(f"Allow-list loaded with {len(allowlist)} commands.")
    else:
        print("WARNING: allow-list is empty. Proceeding anyway...")

    print("\n" + "="*60)
    print("ENHANCED AI AGENT READY!")
    print("="*60)
    print("You can now:")
    print("- Build structures: 'build a house', 'create a tower'")
    print("- Kill entities: 'kill all zombies', 'eliminate creepers nearby'")
    print("- Spawn things: 'spawn 5 pigs', 'summon a zombie'")
    print("- Change environment: 'make it night', 'clear weather'")
    print("- Give items: 'give me diamond sword'")
    print("Type in Minecraft chat to control the agent!")
    print("="*60 + "\n")

    task_executor = TaskExecutor(agent_host)
    seen_chat = set()
    processed_requests = set()

    while True:
        ws = agent_host.getWorldState()

        if not ws.is_mission_running:
            print("Mission ended. Restarting...")
            time.sleep(2)
            start_mission(agent_host)
            allowlist = build_command_allowlist_from_help(agent_host)
            seen_chat.clear()
            processed_requests.clear()
            continue

        if ws.errors:
            for err in ws.errors:
                print("WorldState error:", err.text)

        chat_lines = get_chat_lines(ws)
        chat_lines = [line for line in chat_lines if line not in seen_chat]
        seen_chat.update(chat_lines)

        if chat_lines and not task_executor.is_executing:
            latest = chat_lines[-1]
            
            # Skip if already processed
            if latest in processed_requests:
                continue
                
            processed_requests.add(latest)
            print(f"\n[USER REQUEST]: {latest}")

            obs = extract_latest_observation(ws)

            # Handle direct slash commands
            if latest.strip().startswith("/"):
                agent_host.sendCommand("chat " + latest.strip())
                print(f"[DIRECT COMMAND]: {latest.strip()}")
            else:
                # Generate and execute task plan
                agent_host.sendCommand("chat /say Processing your request...")
                steps = generate_task_plan(latest, obs)
                
                print(f"[TASK PLAN]: {len(steps)} steps generated")
                for i, step in enumerate(steps):
                    print(f"  Step {i+1}: {step}")
                    agent_host.sendCommand("chat " + f"/say Step {i+1}/{len(steps)}")
                    time.sleep(0.5)
                    execute_command_sequence(agent_host, step, obs)
                    time.sleep(1.5)
                
                agent_host.sendCommand("chat /say Task completed!")
                print("[COMPLETED]\n")



if __name__ == "__main__":
    main()