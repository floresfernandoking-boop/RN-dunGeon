# RN dunGeon

**RN dunGeon** is a procedural 2D dungeon-crawler maze game built in Python. Navigate through dark, randomly generated mazes, collect point boosters, avoid traps, and outsmart an AI hunter before your score runs out.

## How to Install & Play

### Option 1: Standalone Windows App (Recommended)
1. Go to the **[Releases](https://github.com)** section on the right side of this page.
2. Download **`RN_dunGeon.exe`**.
3. Double-click the file to play *(if Windows Defender pops up, click **More info -> Run anyway**)*.

### Option 2: Run from Source Code
1. Download or clone this repository (make sure to keep the `Music` folder in the same folder as `main.py`).
2. Install the required libraries:
   ```bash
   pip install pygame pathfinding
   ```
3. Run the game:
   ```bash
   python main.py
   ```

## Controls & Mechanics
* **Select Difficulty:** Press `1` (Easy), `2` (Medium), `3` (Hard), or `4` (Hell) on the main menu.
* **RNG Movement:** Choose a direction, and the game rolls random step distances for you to pick from.
* **Score & Hunter Rage:** You start with `1,000` points. Taking too many turns drains your score—if it drops below `300`, the hunter becomes **Enraged (+1 move)**, and below `100` it enters **Frenzy (2x speed)**.

## Python Libraries Used
* **`pygame`:** Powers the entire game window, grid rendering, fog-of-war lighting, keyboard controls, and multi-channel audio (background music, footsteps, and proximity alerts when the chaser is near).
* **`pathfinding`:** Uses the **A\* (`AStarFinder`)** algorithm on a grid map so the purple hunter dynamically calculates the shortest route around walls to chase the player.
* **`random`:** Carves a brand-new maze every run (with extra loops so you don't get stuck in dead ends), rolls your movement step options, and scatters traps and boosters across the map.
