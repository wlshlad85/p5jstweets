# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Unity 2D slot machine game tutorial implementation (Part 1). The project follows a structured PRD approach to build a 5x3 slot machine board with colored icon prefabs as the foundation for a complete slot game.

## Essential Unity Commands

### Unity MCP Server Connection
```bash
# Connect to Unity Editor via MCP (required for Unity operations)
# Ensure Unity Editor is running first
# Unity Bridge runs on port 6401, MCP server on port 6500
```

### Unity Project Setup
```bash
# Create new 2D Unity project
Unity -createProject "SlotMachine" -2D

# Open existing project
Unity -projectPath "C:\path\to\project"

# Build for different platforms
Unity -batchmode -quit -projectPath "." -buildTarget Android -executeMethod BuildPipeline.BuildAndroid
Unity -batchmode -quit -projectPath "." -buildTarget iOS -executeMethod BuildPipeline.BuildIOS
Unity -batchmode -quit -projectPath "." -buildTarget WebGL -executeMethod BuildPipeline.BuildWebGL
```

### Testing Commands
```bash
# Run Unity tests from command line
Unity -runTests -testPlatform EditMode
Unity -runTests -testPlatform PlayMode

# From Unity Editor:
# Window → General → Test Runner → PlayMode/EditMode
```

## Architecture & Implementation Requirements

### Part 1 Deliverables (Current Scope)

**Core Requirements:**
1. **Unity 2D Project** - Use 2D Core template with orthographic camera
2. **GameBoard Parent** - Empty GameObject at scene root named "GameBoard"
3. **5x3 Slot Grid** - 15 slot objects (5 columns × 3 rows)
4. **Slot Specifications:**
   - Sprite: Square shape
   - Color: Gray
   - Scale: 1.5 × 1.5
   - Spacing: 2 units between slot centers
   - Naming: "row col" (zero-indexed, e.g., "0 0" to "2 4")

5. **Icon Prefabs** (4 total):
   - Blue Circle (origin at 0,0)
   - Red Circle
   - Green Circle  
   - Yellow Circle
   - All with scale 1.2 × 1.2

6. **Camera Settings:**
   - Background: Black (verify in Game tab)
   - Type: Orthographic (2D)

### Project Structure
```
SlotMachine/
├── Assets/
│   ├── Scenes/
│   │   └── Main.unity          # Main game scene
│   ├── Prefabs/
│   │   ├── Slot.prefab         # Gray square slot prefab
│   │   ├── Blue.prefab         # Blue circle icon
│   │   ├── Red.prefab          # Red circle icon
│   │   ├── Green.prefab        # Green circle icon
│   │   └── Yellow.prefab       # Yellow circle icon
│   └── Scripts/                # Optional for Part 1
│       ├── BoardBuilder.cs     # Grid generation logic
│       ├── IconLibrary.cs      # Icon management
│       └── Slot.cs             # Slot behavior
├── docs/
│   ├── prd_slot_part1.md      # Product requirements
│   └── screenshot_grid.png     # Visual documentation
└── README.md                    # Setup and usage guide
```

### Implementation Notes

**Creating Slots:**
1. Create 2D Object → Sprites → Square
2. Set SpriteRenderer color to gray
3. Set Transform scale to (1.5, 1.5, 1)
4. Duplicate and position with 2-unit spacing
5. Name each slot as "row col" (zero-indexed)

**Creating Icon Prefabs:**
1. Create 2D Object → Sprites → Circle
2. Name it "Blue"
3. Position at (0, 0, 0)
4. Set scale to (1.2, 1.2, 1)
5. Set SpriteRenderer color to blue
6. Drag to Assets folder to create prefab
7. Use Ctrl+D to duplicate for other colors
8. Rename and recolor each duplicate

### Quality Checklist (FR1-FR8)

- [ ] **FR1**: Unity 2D template used (orthographic camera present)
- [ ] **FR2**: GameBoard GameObject exists at scene root
- [ ] **FR3**: Exactly 15 slot objects visible (3 rows × 5 columns)
- [ ] **FR4**: All slots are gray Square sprites at scale ~1.5
- [ ] **FR5**: Slots named "0 0" through "2 4" (zero-indexed)
- [ ] **FR6**: 2-unit spacing between adjacent slot centers
- [ ] **FR7**: Four icon prefabs exist and can be instantiated
- [ ] **FR8**: Camera background is black (verify in Game view)

### Non-Functional Requirements

- **Determinism**: Grid generation should be reproducible
- **Simplicity**: ≤1 scene, ≤4 prefabs, ≤3 scripts for Part 1
- **Performance**: Must maintain ≥60 FPS in editor
- **Readability**: No magic numbers; use constants for rows, columns, spacing

## Agent Team Structure

The project uses a multi-agent architecture for development:

- **Manager Orchestrator**: Routes tasks, approves tools, ensures PRD compliance
- **Unity Build Agent**: Creates scenes, GameBoard, grid, prefabs
- **C# Gameplay Agent**: Implements BoardBuilder, IconLibrary, Slot scripts
- **QA Agent**: Runs acceptance tests (FR1-FR8)
- **Documentation Agent**: Maintains README and captures screenshots

## Development Workflow

### Phase Progression
1. **Setup**: Initialize Unity 2D project
2. **Scene Creation**: Build GameBoard and camera settings
3. **Grid Layout**: Create 5×3 slot arrangement
4. **Prefab Creation**: Build colored icon prefabs
5. **Script Scaffolding**: Optional gameplay scripts
6. **QA Validation**: Run FR1-FR8 tests
7. **Documentation**: Screenshot and README
8. **Release**: Tag as "part1"

### Success Criteria
- 5×3 grid renders with correct spacing and naming
- Four colored icon prefabs instantiate without errors
- Camera background is black
- Zero console errors on Play
- All FR1-FR8 tests pass

## Out of Scope (Part 1)
- Spin/rotation mechanics
- Scoring system
- Visual/audio effects
- Economy/credits system
- Multiplayer features
- Save/load functionality

## Common Issues & Solutions

**Unity MCP Connection Failed:**
- Ensure Unity Editor is running
- Check port 6401 (Unity Bridge) and 6500 (MCP server)
- Verify `~/.unity-mcp/unity-mcp-port.json` exists

**Slot Spacing Issues:**
- Use Transform position, not local position
- Calculate as: `position.x = column * 2.0f`
- Calculate as: `position.y = row * 2.0f`

**Prefab Creation:**
- Create object in scene first
- Configure all properties
- Drag to Assets/Prefabs folder
- Delete scene instance after prefab creation

## Testing Approach

```csharp
// Example test for grid validation
[Test]
public void ValidateSlotGrid()
{
    var slots = GameObject.Find("GameBoard").GetComponentsInChildren<Transform>();
    Assert.AreEqual(16, slots.Length); // 15 slots + 1 parent
    
    // Verify naming convention
    foreach (var slot in slots)
    {
        if (slot.name != "GameBoard")
        {
            Assert.IsTrue(System.Text.RegularExpressions.Regex.IsMatch(
                slot.name, @"^[0-2] [0-4]$"
            ));
        }
    }
}
```

## Key Files Reference

- `prd.md`: Complete product requirements document
- `task_list.md`: Detailed task breakdown and deliverables
- `build_rules.md`: Build constraints and invariants
- `agent_team.md`: Team structure and RACI matrix
- `tutorial_claude.md`: Implementation tutorial and examples