# Enhanced Robot Framework

Modular Python framework for **tasks, games, crypto operations, and multi-AI** integration. Designed for Raspberry Pi (GPIO, camera) but runs on Windows/desktop with optional features.

## Features

- **Tasks** – AI-generated code for robot actions (e.g. “blink LED”, “move forward”) via Ollama
- **Games** – AI-generated game logic (e.g. number guessing) via Ollama
- **Crypto** – Solana minting/transfer; Monero-style CPU mining (xmrig)
- **Multi-AI** – Ollama (CodeLlama, Mistral) for local, unrestricted use
- **Self-funding** – Optional `wallet_earn(token, amount, source)` callback to feed PeaceHouse Money Engine

## Optional Dependencies

| Dependency     | Purpose              | Install                          |
|----------------|----------------------|----------------------------------|
| **RPi.GPIO**   | Raspberry Pi GPIO    | `pip install RPi.GPIO` (on Pi)   |
| **ollama**     | Local LLMs (CodeLlama, Mistral) | `pip install ollama`      |
| **solana**     | Solana RPC / minting | `pip install solana`            |
| **opencv-python** | Camera             | `pip install opencv-python`     |
| **xmrig**      | Monero mining        | Build/install separately on Pi  |

All of these are optional. The framework still runs if they are missing.

## Integration with PeaceHouse Money Engine

1. Put `RobotFramework.py` in the same folder as `PeaceHouseMoneyEngine_COMPLETE.py`.
2. Run the **Complete** edition: `LaunchCOMPLETE.bat` or `python PeaceHouseMoneyEngine_COMPLETE.py`.
3. Open the **🔧 Robot Framework** tab to:
   - **Perform Task** – e.g. “blink LED” → AI generates code (no `exec` in production).
   - **Get Game Code** – e.g. guess_number → AI generates game code.
   - **Mint Token** – Solana transfer/mint (when `solana` is installed and configured).
   - **Run AI** – Send any prompt to Ollama.

Earnings from mint/earn callbacks go into the PeaceHouse wallet when `wallet_earn` is set.

## Standalone Use

```python
from RobotFramework import RobotBase

def my_earn(token, amount, source):
    print(f"Earned: {token} {amount} from {source}")
    return 0.0

robot = RobotBase(wallet_earn=my_earn)
robot.perform_task("blink LED")
robot.play_game("guess_number")
robot.run_unrestricted_ai("Write a Python hello world.")
# robot.mine_crypto("monero")   # needs xmrig + config
# robot.mint_token("MyToken")   # needs solana + RPC/keypair
```

Or run the module as a script:

```bash
python RobotFramework.py
```

## Raspberry Pi

- Install GPIO: `pip install RPi.GPIO`
- Set `MOTOR_PINS` in `RobotFramework.py` to your hardware.
- For Ollama: install [Ollama](https://ollama.ai) and run e.g. `ollama run codellama`, `ollama run mistral`.
- For mining: build/install xmrig and set your Monero wallet in `mine_crypto()`.

## Notes

- **Ollama**: default host `http://localhost:11434`. Use `ollama_host` in `RobotBase(...)` to override.
- **Solana**: default RPC `https://api.mainnet-beta.solana.com`. Use `solana_rpc` in `RobotBase(...)` to override. Mint/transfer uses a new keypair by default; in production load a real keypair and secure it.
- **Mining** on a Pi is very low yield; use for learning. Minting costs real SOL and must comply with local laws and platform rules.

---

## Ultimate Robot / AR-like Desktop

**UltimateRobotFramework.py** adds an **AR-like desktop** on top of the Enhanced Robot Framework (nothing is removed):

- **Pygame + OpenCV** – Interactive “world” window: optional camera overlay, clickable elements from your code.
- **Auto-adjust** – Parses a `.py` file with Python’s AST: top-level **functions** and **classes** become clickable “tasks/games” in the world.
- **Click-to-earn** – Click an element → small simulated crypto reward via `wallet_earn` (PeaceHouse balance when used from COMPLETE).
- **Reuses RobotBase** – Tasks/games/Ollama/Solana are still handled by `RobotFramework.RobotBase` when you pass `robot_base=...`.

### Optional deps for AR Desktop

| Dependency   | Purpose                    | Install                    |
|-------------|----------------------------|----------------------------|
| **pygame**  | AR-like window and UI      | `pip install pygame`       |
| **numpy**   | Camera → Pygame surface     | `pip install numpy`        |
| **opencv-python** | Camera overlay        | `pip install opencv-python` |

### From PeaceHouse COMPLETE

1. Put **UltimateRobotFramework.py** next to **PeaceHouseMoneyEngine_COMPLETE.py** and **RobotFramework.py**.
2. Run **Complete** and open the **🔧 Robot Framework** tab.
3. Click **“Launch AR Desktop”** – a Pygame window opens (camera overlay if OpenCV is available).
4. World elements are built from **RobotFramework.py** (or COMPLETE if that file is missing). Click elements to earn; close the window or press **Esc** to exit.

### Standalone

```bash
python UltimateRobotFramework.py
```

Uses `RobotFramework.py` in the same folder as the code file to parse; earnings go to a dummy callback unless you pass `wallet_earn=...`.
