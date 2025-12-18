# Minecraft AI Agent with Ollama

An intelligent Minecraft agent powered by Ollama LLM that can understand natural language commands and execute complex multi-step tasks like building structures, killing entities, and manipulating the game environment.

## Features

- **Build structures** (houses, towers, bridges)
- **Combat actions** (kill specific entities, clear hostile mobs)
- **Environment control** (time, weather, teleportation)
- **Item management** (give items, spawn entities)
- **Natural language understanding** via Ollama LLM

---

## Prerequisites

Before starting, ensure you have:

- **Python 3.6** installed
- **Java JDK 1.8** installed at `C:\Program Files\Java\jdk1.8.0_131`
- **Malmo Platform** downloaded and extracted
- **Ollama** installed and running

---

## Quick Start Guide

Follow these steps in order to get the AI agent running:

### Step 1: Activate Virtual Environment

Open PowerShell in the project directory and run:

```powershell
.\venv36\Scripts\activate
```

You should see `(venv36)` appear in your terminal prompt.

---

### Step 2: Set Environment Variables

Set the required Java and Malmo paths:

```powershell
$env:JAVA_HOME="C:\Program Files\Java\jdk1.8.0_131"
$env:MALMO_XSD_PATH="C:\Users\KANDARP\Downloads\Making stuff that I don't like\MalmoPlatform\Schemas"
```

> **Important:** Update `MALMO_XSD_PATH` to match your actual Malmo installation directory!

---

### Step 3: Install Python Dependencies

Install all required packages from requirements.txt:

```powershell
pip install -r requirements.txt
```

This will install:
- `malmo` - Minecraft AI framework
- `requests` - HTTP library for Ollama API calls
- And their dependencies

---

### Step 4: Launch Minecraft with Malmo

Start Minecraft with Malmo integration:

```powershell
python -c 'import malmo.minecraftbootstrap; malmo.minecraftbootstrap.launch_minecraft()'
```

**Wait for Minecraft to fully load to the main menu before continuing!**

The Minecraft window should open and you'll see "Malmo mod loaded" messages.

---

### Step 5: Start Ollama Server

In a **new terminal window**, start the Ollama server:

```bash
ollama serve
```

If you haven't pulled the llama3 model yet:

```bash
ollama pull llama3
```

Leave this terminal running.

---

### Step 6: Run the AI Agent

Back in your original PowerShell window (with venv activated), run:

```powershell
python minecraft_ai_agent.py
```

You should see:

```
Mission started!
Building command allow-list from /help ...
Allow-list loaded with X commands.
============================================================
ENHANCED AI AGENT READY!
============================================================
```

---

## Usage

Once the agent is running, **open Minecraft chat** (press `T`) and type your commands:

### Building Commands:
```
build a small house
create a tower 10 blocks high
make a bridge
construct a wall around me
create a floor beneath me
```

### Combat Commands:
```
kill all zombies nearby
eliminate creepers
remove all hostile mobs
kill chickens
attack skeleton
```

### Environment Commands:
```
make it day
make it night
change weather to rain
clear the weather
teleport me up 50 blocks
```

### Item & Spawn Commands:
```
give me a diamond sword
give me 64 stone blocks
spawn 5 pigs
summon a zombie in front of me
give me building materials
```

The agent will:
1. Analyze your request
2. Generate a multi-step plan
3. Execute each step
4. Confirm completion in chat

---

## Complete Setup (First Time)

If this is your first time setting up the project:

### 1. Install Prerequisites

**Python 3.6:**
- Download from [python.org](https://www.python.org/downloads/)
- During installation, check "Add Python to PATH"

**Java JDK 1.8:**
- Download from Oracle or use OpenJDK 8
- Install to `C:\Program Files\Java\jdk1.8.0_131` (or update path in Step 2)

**Malmo Platform:**
- Download from [Microsoft Malmo GitHub](https://github.com/microsoft/malmo/releases)
- Extract to a location you can remember
- Note the path to the `Schemas` folder

**Ollama:**
- Download from [ollama.ai](https://ollama.ai)
- Install and run: `ollama pull llama3`

### 2. Create Virtual Environment

```powershell
python -m venv venv36
```

### 3. Follow Quick Start Guide

Now follow Steps 1-6 from the Quick Start Guide above.

---

## Troubleshooting

### "venv36 not found"
**Solution:** Create the virtual environment first:
```powershell
python -m venv venv36
```

### "JAVA_HOME not set" or Java errors
**Solution:** Verify Java is installed:
```powershell
java -version
```
Update the JAVA_HOME path in Step 2 to match your installation.

### "Malmo schemas not found"
**Solution:** Update `MALMO_XSD_PATH` to point to your Malmo `Schemas` folder:
```powershell
$env:MALMO_XSD_PATH="C:\your\path\to\MalmoPlatform\Schemas"
```

### "Could not find a Malmo client"
**Solution:** 
- Ensure Minecraft launched successfully from Step 4
- Wait for Minecraft to reach the main menu
- Check that ports 10000-10003 aren't blocked by firewall

### "Connection refused" or Ollama errors
**Solution:**
- Start Ollama server: `ollama serve`
- Verify it's running: `curl http://localhost:11434`
- Check Ollama is using port 11434 (default)

### Agent doesn't respond to chat
**Solution:**
- Press `T` to open chat in Minecraft
- Make sure you're typing in the game, not the terminal
- Check the Python script terminal for errors
- Verify Ollama server is running

### "Invalid command" errors in Minecraft
**Solution:**
- Enable cheats when creating the world
- Run in Minecraft chat: `/gamerule sendCommandFeedback true`
- Try simpler commands first like "make it day"

---

## Configuration

You can customize the agent by editing `minecraft_ai_agent.py`:

```python
# Change Ollama model
OLLAMA_MODEL = "llama3:latest"  # or "llama2", "codellama", etc.

# Change Ollama server URL
OLLAMA_URL = "http://localhost:11434/api/generate"

# Modify game settings in mission_xml
# - Change game mode: Creative/Survival
# - Change time: StartTime value
# - Change weather: clear/rain
```

---

## Project Structure

```
minecraft-ai-agent/
├── minecraft_ai_agent.py    # Main agent script
├── README.md                 # This file
├── requirements.txt          # Python dependencies
└── venv36/                   # Python virtual environment
```

---

## System Requirements

```
Operating System: Windows 10/11 (PowerShell commands shown)
Python: 3.6
Java: JDK 1.8
RAM: Minimum 4GB (8GB recommended)
Disk Space: ~2GB (for Minecraft + Malmo + Ollama models)

Python Packages:
- malmo==0.37.0
- requests==2.26.0
- certifi==2021.5.30
- charset-normalizer==2.0.4
- idna==3.2
- urllib3==1.26.6
```

---

## How It Works

1. **User types natural language** in Minecraft chat
2. **Malmo captures the message** via ObservationFromChat
3. **Python script sends request** to Ollama LLM
4. **Ollama generates a task plan** with multiple steps
5. **Each step converts to Minecraft command** (/fill, /kill, /summon, etc.)
6. **Commands execute sequentially** with delays
7. **Agent confirms completion** in chat

---

## Environment Variables Reference

These must be set every time you open a new PowerShell session:

```powershell
# Activate virtual environment
.\venv36\Scripts\activate

# Set Java home
$env:JAVA_HOME="C:\Program Files\Java\jdk1.8.0_131"

# Set Malmo schemas path (UPDATE THIS TO YOUR PATH!)
$env:MALMO_XSD_PATH="C:\Users\KANDARP\Downloads\Making stuff that I don't like\MalmoPlatform\Schemas"
```

**Tip:** Create a `setup.ps1` file with these commands to run them all at once:

```powershell
# setup.ps1
.\venv36\Scripts\activate
$env:JAVA_HOME="C:\Program Files\Java\jdk1.8.0_131"
$env:MALMO_XSD_PATH="C:\Users\KANDARP\Downloads\Making stuff that I don't like\MalmoPlatform\Schemas"
Write-Host "Environment ready! Now run: python -c 'import malmo.minecraftbootstrap; malmo.minecraftbootstrap.launch_minecraft()'"
```

Then just run: `.\setup.ps1`

---

## Credits & Resources

- **Malmo Platform:** [Microsoft Research](https://github.com/microsoft/malmo)
- **Ollama:** [ollama.ai](https://ollama.ai)
- **Llama 3:** Meta AI

## License

This project is for educational purposes. Malmo and Minecraft are property of their respective owners.

---

## Support

For issues:
1. Check the Troubleshooting section
2. Verify all prerequisites are installed
3. Ensure environment variables are set correctly
4. Check that both Minecraft and Ollama are running

